#!/usr/bin/env python3
"""Net-affinity floorplan passes for one composed block.

The following describes the original single-row locality pass (issue #101).
The weighted VCO pass (#759) searches the signal row before the composer
places the capacitor above the channel.

**Why this module exists.** `cmos5l_route.py`'s per-net-track channel router
is correct by construction -- risers never share a column, trunks never share
a track -- but its *cost* is set almost entirely by the floorplan it is handed.
The single-row pack this flow has used since issue #29 places matched device
groups in type-sorted order, which scatters one logical structure across the
whole row: on ``vco``, the five ring stages share device *types* with each
other and with the buffer, so every stage's devices land in four different
type-group cells spread across the block, and the nets that only connect
neighbours (``ring1``..``ring5``, the per-stage ``nh``/``nt`` nets) run 60-290
um to do a job a few microns of wire could.  RECORD-001
(``sim/sg13cmos5l-postlayout-pex-pvt``) measured the consequence this pass
exists to shrink: 7 178 um of routed wire on a 45-device block, ~99% of whose
~2x frequency loss is parasitic *capacitance*.

**What this pass changes, and what it refuses to change.** It permutes three
things and nothing else:

1. the **left-to-right order of the group cells** on the row,
2. which **member device occupies which unit slot inside each matched group
   cell** (a matched array draws every unit identically, so a member
   permutation is a relabelling of the port->net map, not a geometry change),
3. the **Metal3 track order** the router assigns nets (handed to
   :func:`cmos5l_route.route` as ``track_order``).

It never adds, removes, splits or merges a net; never touches a device's
W/L/flavour/count; never changes a group cell's drawn geometry; never
introduces a second row (the router's straight-up-to-the-channel scheme
cannot reach a second row); never changes any inter-group spacing.  The
router's structural-correctness invariants are therefore untouched: the
terminal set -- one riser column per terminal, unique by construction -- is
exactly the set the single-row pack would produce, in the same y band, only
at different x.

**The cost model is the router's own arithmetic, re-derived, not
approximated.** For a net with drawn terminals at ``(x_i, y_i)`` on track
``k`` above channel base ``y0``, :func:`cmos5l_route.route` draws

* one riser per terminal: ``abs(y0 + k*pitch - y_i)`` of Metal2, and
* one trunk segment spanning the net's leftmost to rightmost riser:

so the model here sums exactly those two terms over the same terminals that
``collect_terminals`` produces from the same ``groups[].members[].ports``
map -- and the unit test pins the model to the router by running both on the
same block and asserting the sums agree to 1e-6.  Two baselines are reported,
both derived from these same drawn groups rather than quoted from a prior
record, so the reduction the pass claims is self-contained:

* ``baseline_wire_length_um`` -- the identity (plan-order) placement with the
  **by-name** track order every pre-#101 composition assigned: exactly what
  the prior flow would have drawn, directly comparable to a committed
  record's own ``routing.wire_length_um``.
* ``single_row_optimal_tracks_wire_length_um`` -- the identity placement with
  the pin-count track order: what the *track axis alone* is worth, so the
  record can state how much of the reduction came from each axis.

**Track order is closed-form, placement order is searched.** The two axes
are independent: a net's riser term depends only on its track index and its
terminals' y; its span term depends only on its terminals' x.  For the track
axis the total cost is ``sum(net) p_net * (y0 + k_net*pitch)``, which the
rearrangement inequality minimises exactly by assigning tracks in descending
drawn-pin order (name as the deterministic tie-break) -- the supply rails,
with the most terminals, ride the lowest, shortest-riser tracks instead of
tracks 8 and 23 as the alphabetical assignment gave them.

For the placement axis no closed form exists (it is a quadratic assignment
problem on the nets' terminal spreads), so the pass runs a deterministic
first-improvement descent over two move families on each axis --

* group swaps and group reinsertions, and
* the same two moves applied to the member->slot permutation inside each
  group,

-- scanning moves in a fixed lexicographic order and repeating passes until
one full pass adopts no move or ``MAX_PASSES`` is hit.  First-improvement
with a fixed scan order is fully deterministic: the same plan, the same
drawn groups and the same geometries always reach the same floorplan, which
the unit test asserts by running the pass twice.  It is a local optimum, not
a global one, and the module says so rather than claiming optimality.

**Ring circles do not fit a straight line, and the pass does not pretend they
do.** A five-stage ring has five stage-to-stage adjacencies and one of them
wraps; a linear row can make at most four of them cell-adjacent.  The descent
knows nothing about "the ring" -- it only sees net spread -- but on this
block it discovers the same trick a hand floorplan would: rotate the member
order inside two of the stage groups so the wrap edge lands where the buffer
is, keeping every ring net's span inside the stage cluster instead of across
the block.  The result on ``vco`` is ~45% less wire in total and ~69% less on
``ring1`` (see the module section in the committed record's compose JSON or
``RECORD-002``); a *representative* analog floorplan it is not -- no
common-centroid matching, no supply grid, no folding -- and no claim in this
module should be read as one.  What it measurably is: the same circuit, DRC
clean, extracted and LVS-compared identically, on materially less wire.

Scope: applied per block by name (``pll_cmos5l_layout.FLOORPLAN_STRATEGIES``);
every block not named there keeps byte-for-byte the single-row composition
and by-name track assignment that its committed record and PEX netlist were
produced from.
"""

from __future__ import annotations

import math
import random
import re
from collections import Counter
from typing import Any, Callable, Sequence

import cmos5l_devices as dev
import cmos5l_route as route

#: Descent pass cap. The vco block converges in a handful of passes; the cap
#: exists so a pathological block cannot loop forever, not because any known
#: block needs more than a few.
MAX_PASSES = 64

#: Floating-point improvement threshold (um). Anything smaller is rounding
#: noise, and adopting it would make the pass order sensitive to last-bit
#: jitter that carries no physical meaning.
IMPROVEMENT_EPS_UM = 1e-9

#: Terminal-kind prefix of a member port key: ``U<d>_S`` (MOS) and
#: ``R<d>_A``/``R<d>_B``/``R<d>_BULK`` (poly resistor), as
#: ``pll_layout.plan_block`` writes them and ``collect_terminals``/the drawing
#: halves consume them.
_PORT_KEY_RE = re.compile(r"^([UR])(\d+)_(.+)$")

#: What :func:`locality_floorplan` returns to its caller and to the committed
#: compose JSON. ``ordered_groups`` carries relabelled member copies in
#: floorplan order; every other key is reporting.
#
# (Annotation lives here because the recursive dict type is painful inline.)
FloorplanResult = dict[str, Any]

#: ``collect_terminals``-shaped callback: (ordered_groups, geometries,
#: origins) -> (terminals, notes).  Passed in by the caller (rather than
#: imported from ``pll_cmos5l_layout``) so this module cannot import the
#: module that drives it -- the dependency stays one-directional, matching
#: how ``cmos5l_route`` is wired.
CollectFn = Callable[
    [Sequence[dict[str, Any]], dict[str, dict[str, Any]], dict[str, dict[str, float]]],
    tuple[list[Any], list[dict[str, Any]]],
]


def _rekey_port(port: str, slot: int) -> str:
    """Rewrite a member port key's unit index, keeping its suffix.

    ``U2_D`` at slot 0 becomes ``U0_D``; ``R1_BULK`` becomes ``R0_BULK``.
    A key that does not match the plan's own ``[UR]<n>_<suffix>`` convention
    is a caller-side (plan-format) bug and fails loudly rather than being
    silently re-labelled -- a mis-keyed port would strand a net pin.
    """
    match = _PORT_KEY_RE.match(port)
    if match is None:
        raise route.RouteError(f"unparseable member port key {port!r}")
    kind, _unit, suffix = match.groups()
    return f"{kind}{slot}_{suffix}"


def _relabeled_copy(group: dict[str, Any], perm: list[int]) -> dict[str, Any]:
    """A shallow copy of ``group`` whose members occupy ``perm``'s unit slots.

    ``perm[slot] = <index into group["members"]>``, so ``perm`` reads as
    "the member now drawn at unit slot ``slot``".  The identity permutation
    returns the group itself, un-copied -- relabelling is a no-op there and
    the record's group JSON then stays the plan's own object.
    """
    members = group["members"]
    if perm == list(range(len(members))):
        return group
    placed: list[dict[str, Any]] = []
    for slot, member_index in enumerate(perm):
        source = members[member_index]
        placed.append(
            {
                "device": source["device"],
                "unit": slot,
                "ports": {
                    _rekey_port(port, slot): net
                    for port, net in source["ports"].items()
                },
            }
        )
    placed_group = dict(group)
    placed_group["members"] = placed
    return placed_group


def _track_order_by_pin_count(terminals: Sequence[Any]) -> list[str]:
    """Nets in descending drawn-pin-count order, name as tie-break.

    The exact rearrangement optimum for the router's per-pin riser term
    (see the module docstring): the net with the most terminals rides the
    lowest, shortest-riser track.
    """
    counts: dict[str, int] = {}
    for terminal in terminals:
        counts[terminal.net] = counts.get(terminal.net, 0) + 1
    return sorted(counts, key=lambda net: (-counts[net], net))


def _wire_cost(
    channel_y0_um: float,
    terminals: Sequence[Any],
    track_order: list[str],
) -> tuple[float, dict[str, float]]:
    """The router's own span + riser arithmetic over drawn terminals, with
    the tracks assigned in ``track_order``.

    The descent always hands this the pin-count optimum
    (:func:`_track_order_by_pin_count`), so the cost it minimises and the
    cost it reports are the same function.  The baseline evaluation hands it
    the by-name order instead -- :func:`cmos5l_route.route`'s assignment for
    every pre-#101 caller -- so ``baseline_wire_length_um`` is what the
    prior flow would have drawn from these same groups, byte-comparable to
    the committed record's own ``routing.wire_length_um``.  See the module
    docstring for why this arithmetic must not drift from
    :func:`cmos5l_route.route`.
    """
    by_net: dict[str, list[Any]] = {}
    for terminal in terminals:
        by_net.setdefault(terminal.net, []).append(terminal)

    track_index = {net: index for index, net in enumerate(track_order)}

    total = 0.0
    per_net: dict[str, float] = {}
    for net, pins in by_net.items():
        trunk_y = channel_y0_um + track_index[net] * dev.ROUTE_PITCH_UM
        span = max(p.x_um for p in pins) - min(p.x_um for p in pins)
        risers = sum(abs(trunk_y - p.y_um) for p in pins)
        per_net[net] = span + risers
        total += per_net[net]
    return total, per_net


def wire_metrics(
    channel_y0_um: float,
    terminals: Sequence[route.Terminal],
    track_order: list[str],
) -> dict[str, Any]:
    """Predict routed lengths and pin counts for a fixed placement and tracks."""
    total, per_net = _wire_cost(channel_y0_um, terminals, track_order)
    pins = Counter(t.net for t in terminals)
    return {
        "wire_length_um": round(total, 3),
        "per_net_wire_length_um": {n: round(v, 3) for n, v in sorted(per_net.items())},
        "per_net_pin_count": dict(sorted(pins.items())),
    }


def locality_floorplan(
    drawn_groups: Sequence[dict[str, Any]],
    geometries: dict[str, dict[str, Any]],
    sizes: Sequence[tuple[str, float, float]],
    spacing_um: float,
    collect: CollectFn,
    max_pin_count: int = 4096,
) -> FloorplanResult:
    """Floorplan one block's drawn groups for the channel router.

    Args:
        drawn_groups: the block's drawable groups in plan order (the same
            list ``build_block`` would hand ``single_row_pack``).
        geometries: per-group drawing geometry, exactly as ``draw_mos_group``
            / ``draw_res_group`` returned it -- the source of every terminal
            coordinate, so the model can never disagree with the drawing.
        sizes: ``(group_id, width_um, height_um)`` per drawn group, in the
            same length as ``drawn_groups`` (the caller already computes
            these for the packer).
        spacing_um: inter-group spacing on the row (the caller's
            ``GROUP_SPACING_UM``); held constant through the search.
        collect: ``collect_terminals`` itself, passed by the caller so the
            pass and the real composition use one terminal-derivation path.
        max_pin_count: descent guard, never reached on this design: refuse to
            search a block whose terminal count is absurd rather than spend
            unbounded time in the move loop.

    Returns a dict (never a claim about DRC/LVS -- those stay ``klt``'s):

    * ``strategy``: ``"locality"``.
    * ``group_order``: placed group ids, left to right.
    * ``ordered_groups``: group objects in the same order; every group whose
      member->slot assignment changed is a shallow copy with relabelled
      member ports, otherwise the plan's own group object.
    * ``member_slots``: group id -> the member device names in slot order
      (the audit trail for the relabelling).
    * ``track_order``: net names in assigned Metal3 track order, handable
      straight to :func:`cmos5l_route.route`.
    * ``per_net_pin_count``: drawn terminals per net (placement-invariant;
      reported so the record can show rails got the low tracks).
    * ``baseline_wire_length_um`` / ``baseline_per_net_wire_length_um``:
      what the pre-101 flow would have drawn from these same groups --
      identity placement, by-name tracks (the router's default).
    * ``single_row_optimal_tracks_wire_length_um``: identity placement with
      the pin-count track order -- the track axis's contribution alone.
    * ``wire_length_um`` / ``per_net_wire_length_um``: the final cost.
    * ``passes``: descent passes actually run.
    """
    if len(drawn_groups) != len(sizes):
        raise route.RouteError(
            f"floorplan: {len(drawn_groups)} groups but {len(sizes)} sizes"
        )
    total_pins = sum(len(g["members"]) * 5 for g in drawn_groups)
    if total_pins > max_pin_count:
        raise route.RouteError(
            f"floorplan: ~{total_pins} terminals exceeds the {max_pin_count} "
            "descent guard; raise the guard deliberately, not silently"
        )

    group_count = len(drawn_groups)
    widths = {gid: width for gid, width, _height in sizes}
    heights = [height for _gid, _width, height in sizes]
    channel_y0 = max(heights) + route.CHANNEL_GAP_UM

    order = list(range(group_count))  # index into drawn_groups, left to right
    perms = {
        group["id"]: list(range(len(group["members"])))
        for group in drawn_groups
    }

    def evaluate(order: list[int], perms: dict[str, list[int]]):
        # The descent reaches for the caller's own collect() on every
        # evaluation, so the cost model and the real terminal derivation can
        # never be two implementations.
        ordered = [
            _relabeled_copy(drawn_groups[g], perms[drawn_groups[g]["id"]])
            for g in order
        ]
        origins: dict[str, dict[str, float]] = {}
        x = 0.0
        for group in ordered:
            gid = group["id"]
            origins[gid] = {"x": round(x, 4), "y": 0.0}
            x += widths[gid] + spacing_um
        terminals, _notes = collect(ordered, geometries, origins)
        total, per_net = _wire_cost(
            channel_y0, terminals, _track_order_by_pin_count(terminals)
        )
        pins: dict[str, int] = {}
        for terminal in terminals:
            pins[terminal.net] = pins.get(terminal.net, 0) + 1
        return total, per_net, pins, ordered, terminals

    def cost_of(order: list[int], perms: dict[str, list[int]]) -> float:
        return evaluate(order, perms)[0]

    (
        best_total,
        best_per_net,
        pin_counts,
        best_ordered,
        identity_terminals,
    ) = evaluate(order, perms)
    # The decomposition the record reports, evaluated once up front:
    #
    # * ``single_row_optimal_tracks`` -- the identity (plan-order) placement
    #   with the pin-count track order: what the *track axis alone* is worth.
    # * ``baseline`` -- the identity placement with the by-name track order
    #   the prior flow assigned: exactly what the pre-#101 composition of
    #   these same drawn groups would draw, comparable to the committed
    #   record's own routing.wire_length_um.
    identity_optimal_tracks_total, _ = _wire_cost(
        channel_y0, identity_terminals, _track_order_by_pin_count(identity_terminals)
    )
    identity_nets = {terminal.net for terminal in identity_terminals}
    baseline_total, baseline_per_net = _wire_cost(
        channel_y0, identity_terminals, sorted(identity_nets)
    )

    passes = 0
    while passes < MAX_PASSES:
        improved = False
        passes += 1

        # -- group swaps, lexicographic first-improvement ------------------ #
        for i in range(group_count - 1):
            for j in range(i + 1, group_count):
                candidate = list(order)
                candidate[i], candidate[j] = candidate[j], candidate[i]
                total = cost_of(candidate, perms)
                if total < best_total - IMPROVEMENT_EPS_UM:
                    order, best_total = candidate, total

                    improved = True

        # -- group reinsertions (remove one, insert elsewhere) ------------- #
        for i in range(group_count):
            for j in range(group_count):
                if i == j:
                    continue
                candidate = list(order)
                gid = candidate.pop(i)
                candidate.insert(j, gid)
                total = cost_of(candidate, perms)
                if total < best_total - IMPROVEMENT_EPS_UM:
                    order, best_total = candidate, total

                    improved = True

        # -- member swaps + reinsertions, groups in placement order -------- #
        for position in range(group_count):
            gid = drawn_groups[order[position]]["id"]
            member_count = len(perms[gid])
            for i in range(member_count - 1):
                for j in range(i + 1, member_count):
                    candidate = {
                        key: list(value) for key, value in perms.items()
                    }
                    candidate[gid][i], candidate[gid][j] = (
                        candidate[gid][j],
                        candidate[gid][i],
                    )
                    total = cost_of(order, candidate)
                    if total < best_total - IMPROVEMENT_EPS_UM:
                        perms, best_total = candidate, total

                        improved = True
            for i in range(member_count):
                for j in range(member_count):
                    if i == j:
                        continue
                    candidate = {
                        key: list(value) for key, value in perms.items()
                    }
                    moved = candidate[gid].pop(i)
                    candidate[gid].insert(j, moved)
                    total = cost_of(order, candidate)
                    if total < best_total - IMPROVEMENT_EPS_UM:
                        perms, best_total = candidate, total

                        improved = True
        if not improved:
            break

    best_total, best_per_net, pin_counts, best_ordered, _final = evaluate(
        order, perms
    )
    track_order = sorted(pin_counts, key=lambda net: (-pin_counts[net], net))

    return {
        "strategy": "locality",
        "group_order": [drawn_groups[g]["id"] for g in order],
        "ordered_groups": best_ordered,
        "member_slots": {
            group["id"]: [m["device"] for m in group["members"]]
            for group in best_ordered
        },
        "track_order": track_order,
        "per_net_pin_count": dict(sorted(pin_counts.items())),
        "baseline_wire_length_um": round(baseline_total, 3),
        "baseline_per_net_wire_length_um": {
            net: round(length, 3) for net, length in sorted(baseline_per_net.items())
        },
        "single_row_optimal_tracks_wire_length_um": round(
            identity_optimal_tracks_total, 3
        ),
        "wire_length_um": round(best_total, 3),
        "per_net_wire_length_um": {
            net: round(length, 3) for net, length in sorted(best_per_net.items())
        },
        "passes": passes,
    }


# --- Cell-locality floorplan (issue #519) -------------------------------------
#
# `locality_floorplan` permutes whole group cells, and a group cell is one
# device *type* (every NMOS of a block in one cell, every PMOS in another).
# On a fully complementary block that leaves every net that joins an n- and a
# p-device -- every gate output, every latch node, every clock -- spanning the
# distance between the two type cells, however well the members inside each
# cell are ordered: on `divider_chain` the NMOS and PMOS rows sit 0.8 mm
# apart, so a two-terminal NAND internal node carries more wire than the
# 640 MHz gate tolerates (RECORD-006). The remedy is structural and is what
# a standard-cell floorplan does: put the n- and the p-devices of the *same
# schematic cell* next to each other. That needs the type cell split into one
# placement group per schematic cell (:func:`split_group_by_cell`); the
# router, its invariants, every device and every net are unchanged.
#
# The second difference is a *weighted* objective. The locality pass
# minimises total wire, which values a 300 um span on the 640 MHz stage's
# clock exactly like 300 um anywhere else. Here every net carries a weight
# (a floorplan priority -- the caller says which cells are fast; it is not a
# timing model) and the objective is the weighted trunk-span sum. The riser
# term is invariant under everything this pass permutes except the track
# order, which is assigned afterwards from pin counts and weights that no
# permutation changes, so minimising the weighted span is exact for the
# weighted wire length under that track order.
#
# Search: the member->slot assignment is a quadratic assignment problem per
# pair of adjacent groups, and a first-improvement descent from the plan
# order converges to a local optimum in which every repeated cell gets the
# *same* member order (measured on `divider_chain`: ck1 at 637 um). So the
# slots are seeded by a deterministic simulated-annealing pass (fixed
# iteration count, fixed RNG seed) before a weighted descent polishes it.
# RECORD-008 found the *group* order just as stuck: from the brick seed the
# descent alone kept every cell's chunks together and the first stage's clock
# 510 um long, whatever the weights. So slot rounds now alternate with
# group-order rounds (`_anneal_order`: swaps, reversals and reinsertions
# within a window of positions, each evaluated incrementally), and the
# descent polishes both. All run on :class:`_SpanModel`, whose bookkeeping is
# checked against the router's own terminal derivation at the end.

#: Member->slot annealing: iterations and RNG seed. Fixed, so the same plan
#: and geometry always reach the same floorplan (the unit test asserts it).
ANNEAL_ITERATIONS = 1_500_000
ANNEAL_SEED = 0x5EED0519
#: Annealing temperature schedule, in um of weighted span: start and end
#: (geometric in between).
ANNEAL_T0_UM = 150.0
ANNEAL_T1_UM = 1.0
#: Descent pass cap for the weighted polish.
WEIGHTED_MAX_PASSES = 64


def _chunks_by_subblock(
    members: Sequence[dict[str, Any]], max_devices: int | None
) -> list[list[dict[str, Any]]]:
    """Consecutive sub-blocks of one cell's members, packed up to
    `max_devices` devices each.

    A member's sub-block is the second `.`-separated component of its device
    path (`XD0.XDFFQ.XBQ.XMN` -> `XDFFQ`), in first-appearance order. A
    sub-block is never cut: one larger than `max_devices` becomes a chunk of
    its own. `None` returns the members as a single chunk.
    """
    if max_devices is None:
        return [list(members)]
    blocks: dict[str, list[dict[str, Any]]] = {}
    for member in members:
        path = member["device"].split(".")
        blocks.setdefault(path[1] if len(path) > 1 else "", []).append(member)
    chunks: list[list[dict[str, Any]]] = []
    current: list[dict[str, Any]] = []
    for block in blocks.values():
        if current and len(current) + len(block) > max_devices:
            chunks.append(current)
            current = []
        current.extend(block)
    if current:
        chunks.append(current)
    return chunks


def split_group_by_cell(
    group: dict[str, Any],
    max_devices_per_group: int | None = None,
    shared_chunks: dict[str, list[frozenset[str]]] | None = None,
) -> list[dict[str, Any]]:
    """Split one matched MOS group into placement groups per schematic cell.

    A member's cell is the first `.`-separated component of its device path
    (`XD0.XN3.XMN1` -> `XD0`), i.e. the schematic instance that owns the
    device; cells keep their first-appearance order, which is the netlist's
    own. With `max_devices_per_group`, each cell's members are further cut
    into chunks of consecutive sub-blocks (:func:`_chunks_by_subblock`), so a
    cell's flip-flop sits next to its own logic rather than a whole cell
    width away. Each placement group is the source group with a relabelled
    member list (slot indices `0..n-1` via :func:`_rekey_port`), its own
    `id`, `count` and `expected.count`, and the audit keys `cell` and
    `split_of`. Nothing else moves: flavour, W/L, body net, every member's
    nets and the total device count are the source group's.

    A group whose members all belong to one cell and one chunk is returned
    as it was planned -- same members, same slot keys -- but carrying its
    `cell` and `split_of`, so the floorplan seeds and weights it with that
    cell's other groups instead of leaving it loose at the end of the row
    (a width variant only one cell instantiates, issue #519). With
    `shared_chunks` (:func:`cell_subblock_chunks`), every group of a cell is
    cut on that cell's boundaries, so a width variant's pieces are matched
    to the unit-width pieces of the same sub-blocks and each has one
    sibling to sit beside (RECORD-010 section 7: a packed piece holding
    `XI2` with `XDFFM`'s sized inverters is pulled two groups apart from
    `XN2`, and `XD0.nm` grows from 28 to 322 um of trunk). Every placement
    group carries its `chunk` index. Any non-MOS group is returned
    unchanged in a one-element list.
    """
    if group["kind"] != "mos_array":
        return [group]
    by_cell: dict[str, list[dict[str, Any]]] = {}
    for member in group["members"]:
        by_cell.setdefault(member["device"].split(".")[0], []).append(member)
    boundaries_of = shared_chunks or {}
    if len(by_cell) <= 1 and not (set(by_cell) & set(boundaries_of)) and (
        max_devices_per_group is None or len(group["members"]) <= max_devices_per_group
    ):
        single = dict(group)
        single["cell"] = next(iter(by_cell))
        single["split_of"] = group.get("split_of", group["id"])
        return [single]
    placement_groups: list[dict[str, Any]] = []
    for cell, members in by_cell.items():
        boundaries = boundaries_of.get(cell)
        if boundaries is None:
            chunks = _chunks_by_subblock(members, max_devices_per_group)
        else:
            chunks = [[] for _ in boundaries]
            for member in members:
                chunks[_chunk_of(member, boundaries)].append(member)
        for index, chunk in enumerate(chunks):
            if not chunk:
                continue
            placed = [
                {
                    "device": source["device"],
                    "unit": slot,
                    "ports": {
                        _rekey_port(port, slot): net
                        for port, net in source["ports"].items()
                    },
                }
                for slot, source in enumerate(chunk)
            ]
            placement_group = dict(group)
            placement_group.update(
                {
                    "id": f"{group['id']}_{cell}" + (f"_{index}" if len(chunks) > 1 else ""),
                    "count": len(chunk),
                    "params": {**group["params"], "rows": 1, "cols": len(chunk)},
                    "expected": {**group["expected"], "count": len(chunk)},
                    "members": placed,
                    "cell": cell,
                    "split_of": group["id"],
                    "chunk": index,
                }
            )
            placement_groups.append(placement_group)
    return placement_groups


def _subblock(device: str) -> str:
    """The sub-block of a device path (`XD0.XDFFQ.XBQ.XMN` -> `XDFFQ`)."""
    path = device.split(".")
    return path[1] if len(path) > 1 else ""


def _chunk_of(member: dict[str, Any], boundaries: Sequence[frozenset[str]]) -> int:
    sub = _subblock(member["device"])
    for index, subblocks in enumerate(boundaries):
        if sub in subblocks:
            return index
    raise ValueError(f"{member['device']}: sub-block {sub!r} is in no chunk")


def cell_subblock_chunks(
    groups: Sequence[dict[str, Any]], max_devices: int | None
) -> dict[str, list[frozenset[str]]]:
    """Per schematic cell, the sub-block chunks all of its groups are cut on.

    A cell's sub-blocks are listed in first-appearance order over the MOS
    groups, each with the largest count it has in any one group, and packed
    into chunks of consecutive sub-blocks up to `max_devices` devices (a
    larger sub-block is a chunk of its own; `None` is one chunk). Taking the
    largest count rather than the sum keeps a cell's unit-width group cut as
    :func:`_chunks_by_subblock` would cut it alone, and lets a width variant
    of the same cell take the same boundaries: its pieces then hold the same
    sub-blocks as the unit-width pieces of the matching index.
    """
    counts: dict[str, dict[str, int]] = {}
    sequences: dict[str, list[list[str]]] = {}
    for group in groups:
        if group["kind"] != "mos_array":
            continue
        per_cell: dict[str, dict[str, int]] = {}
        for member in group["members"]:
            path = member["device"].split(".")
            sub = _subblock(member["device"])
            per = per_cell.setdefault(path[0], {})
            per[sub] = per.get(sub, 0) + 1
        for cell, per in per_cell.items():
            target = counts.setdefault(cell, {})
            sequences.setdefault(cell, []).append(list(per))
            for sub, count in per.items():
                target[sub] = max(target.get(sub, 0), count)
    shared: dict[str, list[frozenset[str]]] = {}
    for cell, per in counts.items():
        members = [
            {"device": f"{cell}.{sub}.X"} for sub in _netlist_order(sequences[cell]) for _ in range(per[sub])
        ]
        shared[cell] = [
            frozenset(_subblock(member["device"]) for member in chunk)
            for chunk in _chunks_by_subblock(members, max_devices)
        ]
    return shared


def _netlist_order(sequences: Sequence[Sequence[str]]) -> list[str]:
    """The sub-block order every group's own order agrees on.

    Each group lists a cell's sub-blocks in first-appearance order, which is
    the netlist's; a group names only the sub-blocks it has devices in, so
    the orders are merged: a sub-block follows every one that precedes it in
    any sequence, and ties keep first appearance.
    """
    first: dict[str, int] = {}
    before: dict[str, set[str]] = {}
    for sequence in sequences:
        for index, sub in enumerate(sequence):
            first.setdefault(sub, len(first))
            before.setdefault(sub, set())
            if index:
                before[sub].add(sequence[index - 1])
    order: list[str] = []
    while len(order) < len(before):
        ready = [sub for sub in before if sub not in order and before[sub] <= set(order)]
        if not ready:
            raise ValueError("the groups' sub-block orders disagree")
        order.append(min(ready, key=first.__getitem__))
    return order


def split_block_groups_by_cell(
    block: dict[str, Any], max_devices_per_group: int | None = None
) -> dict[str, list[str]]:
    """Apply :func:`split_group_by_cell` to every group of `block`, in place.

    Returns `plan group id -> placement group ids`. Blocks are only split,
    never merged: the group count grows and the device count does not change.
    All of a cell's groups are cut on the cell's shared boundaries
    (:func:`cell_subblock_chunks`), and the placement groups are emitted cell
    by cell, chunk by chunk, each unit-width piece followed by the width
    variant's piece of the same sub-blocks, so the seed order keeps them
    together. Groups without a cell follow.
    """
    shared = cell_subblock_chunks(block["groups"], max_devices_per_group)
    split: list[dict[str, Any]] = []
    lineage: dict[str, list[str]] = {}
    for group in block["groups"]:
        parts = split_group_by_cell(group, max_devices_per_group, shared)
        split.extend(parts)
        lineage[group["id"]] = [part["id"] for part in parts]
    ordered: list[dict[str, Any]] = []
    loose = [part for part in split if part.get("cell") is None]
    for cell in cell_order(split):
        sources: list[str] = []
        mine = []
        for part in split:
            if part.get("cell") != cell:
                continue
            mine.append(part)
            if part["split_of"] not in sources:
                sources.append(part["split_of"])
        ordered.extend(sorted(mine, key=lambda p: (p["chunk"], sources.index(p["split_of"]))))
    block["groups"] = ordered + loose
    return lineage


def cell_order(drawn_groups: Sequence[dict[str, Any]]) -> list[str]:
    """The schematic cells of these placement groups, in netlist order."""
    order: list[str] = []
    for group in drawn_groups:
        cell = group.get("cell")
        if cell is not None and cell not in order:
            order.append(cell)
    return order


def net_weights(
    drawn_groups: Sequence[dict[str, Any]],
    cell_weights: dict[str, float],
    net_weight_overrides: dict[str, float],
) -> dict[str, float]:
    """Per-net floorplan weight: the largest cell weight the net touches,
    times its own override; `1.0` when neither names it."""
    weights: dict[str, float] = {}
    for group in drawn_groups:
        cell_weight = cell_weights.get(group.get("cell"), 1.0)
        for member in group["members"]:
            for net in member["ports"].values():
                weights[net] = max(weights.get(net, 1.0), cell_weight)
    for net, override in net_weight_overrides.items():
        weights[net] = weights.get(net, 1.0) * override
    return weights


def net_cell_ranks(
    drawn_groups: Sequence[dict[str, Any]], cells: Sequence[str]
) -> dict[str, int]:
    """Per net, the earliest cell (in `cells` order) whose devices it joins.

    A net that joins no cell (a port's own net) ranks last. This is what puts
    the fast cell's nets, and the stage clock it drives into the next cell,
    on the lowest -- shortest-riser -- tracks.
    """
    rank = {cell: index for index, cell in enumerate(cells)}
    ranks: dict[str, int] = {}
    for group in drawn_groups:
        group_rank = rank.get(group.get("cell"), len(cells))
        for member in group["members"]:
            for net in member["ports"].values():
                ranks[net] = min(ranks.get(net, group_rank), group_rank)
    return ranks


def _brick_seed_order(
    drawn_groups: Sequence[dict[str, Any]], cells: Sequence[str]
) -> list[int]:
    """Group indices with each cell's groups adjacent and consecutive cells'
    same-flavour groups adjacent at every second boundary, cells in netlist
    order.

    Within a cell the groups are in flavour order (`nfet` before `pfet`),
    reversed on alternate cells: `P0 N0 | N1 P1 | P2 N2`, so the clock a cell
    drives into the next one has its n-terminals adjacent at one boundary and
    its p-terminals at the next. It is a seed, not a result: the group-order
    descent refines it.
    """
    by_cell: dict[str, list[int]] = {cell: [] for cell in cells}
    loose: list[int] = []
    for index, group in enumerate(drawn_groups):
        cell = group.get("cell")
        if cell in by_cell:
            by_cell[cell].append(index)
        else:
            loose.append(index)
    order: list[int] = []
    for position, cell in enumerate(cells):
        indices = sorted(
            by_cell[cell], key=lambda i: (drawn_groups[i]["params"]["flavor"], i)
        )
        order.extend(indices if position % 2 == 0 else reversed(indices))
    return order + loose
class _SpanModel:
    """Weighted trunk-span arithmetic over one block's MOS placement groups.

    Terminal x positions come from the geometry dicts `collect_terminals`
    reads: slot `s`'s terminal of kind `pt` sits at `x_origin + U0_<pt>.x +
    s * pitch_x_um`, and the body tie at `x_origin + tie_point.x`. The model
    keeps, per net, the x of every terminal under the current member->slot
    assignment, so a slot swap is scored from the handful of nets whose
    terminals moved instead of the whole block. :meth:`check` proves the
    bookkeeping against the caller's own terminal derivation.
    """

    PORTS = ("S", "D", "G")

    def __init__(
        self,
        groups: Sequence[dict[str, Any]],
        geometries: dict[str, dict[str, Any]],
        sizes: Sequence[tuple[str, float, float]],
        spacing_um: float,
        weights: dict[str, float],
    ):
        self.groups = list(groups)
        for group in self.groups:
            if group["kind"] != "mos_array":
                raise route.RouteError(
                    f"cell-locality floorplan: group {group['id']!r} is a "
                    f"{group['kind']}, not a mos_array; only MOS placement "
                    "groups can be permuted by slot"
                )
        self.widths = {gid: width for gid, width, _height in sizes}
        self.spacing = spacing_um
        self.weights = weights
        # member_nets[gid][member index] = the member's (S, D, G) nets, read
        # by the member's own unit index the way the plan writes them.
        self.member_nets = {
            group["id"]: [
                tuple(member["ports"][f"U{member['unit']}_{p}"] for p in self.PORTS)
                for member in group["members"]
            ]
            for group in self.groups
        }
        self.body_net = {
            group["id"]: geometries[group["id"]]["body_tie"]["net"]
            for group in self.groups
        }
        self.slot_dx: dict[str, list[tuple[float, ...]]] = {}
        self.tie_dx: dict[str, float] = {}
        for group in self.groups:
            geometry = geometries[group["id"]]
            pitch = geometry["pitch_x_um"]
            base = [geometry["terminals"][f"U0_{p}"][0] for p in self.PORTS]
            self.slot_dx[group["id"]] = [
                tuple(b + slot * pitch for b in base)
                for slot in range(len(group["members"]))
            ]
            self.tie_dx[group["id"]] = geometry["tie_point"][0]
        self.order = list(range(len(self.groups)))
        self.perms = {
            group["id"]: list(range(len(group["members"]))) for group in self.groups
        }
        self.origins: dict[str, float] = {}
        self.place(self.order)
        self.rebuild()
        self._undo: list[tuple[str, tuple[str, int, str], float]] = []
        self._old_spans: dict[str, float] = {}
        self._touched: set[str] = set()
        self._reorder_undo: tuple | None = None

    # -- bookkeeping ------------------------------------------------------

    def place(self, order: Sequence[int]) -> None:
        x = 0.0
        self.origins = {}
        for index in order:
            gid = self.groups[index]["id"]
            self.origins[gid] = round(x, 4)
            x += self.widths[gid] + self.spacing

    def rebuild(self) -> None:
        net_x: dict[str, dict[tuple[str, int, str], float]] = {}
        for group in self.groups:
            gid = group["id"]
            for slot, member_index in enumerate(self.perms[gid]):
                for entry in self._slot_entries(gid, slot):
                    net, key, x = entry
                    net_x.setdefault(net, {})[key] = x
            net, key, x = self._tie_entry(gid)
            net_x.setdefault(net, {})[key] = x
        self.net_x = net_x
        self.spans = {
            net: max(x.values()) - min(x.values()) for net, x in net_x.items()
        }

    def _slot_entries(self, gid: str, slot: int) -> list[tuple[str, tuple, float]]:
        member_index = self.perms[gid][slot]
        return [
            (
                self.member_nets[gid][member_index][port_index],
                (gid, slot, port),
                self.origins[gid] + self.slot_dx[gid][slot][port_index],
            )
            for port_index, port in enumerate(self.PORTS)
        ]

    def _tie_entry(self, gid: str) -> tuple[str, tuple, float]:
        return (self.body_net[gid], (gid, -1, "B"), self.origins[gid] + self.tie_dx[gid])

    def cost(self) -> float:
        weights = self.weights
        return sum(
            weights.get(net, 1.0) * span for net, span in self.spans.items()
        )

    def check(self, terminals: Sequence[Any]) -> None:
        """Every net's span must equal what the caller's terminals give."""
        spans: dict[str, tuple[float, float]] = {}
        for terminal in terminals:
            lo, hi = spans.get(terminal.net, (terminal.x_um, terminal.x_um))
            spans[terminal.net] = (min(lo, terminal.x_um), max(hi, terminal.x_um))
        if set(spans) != set(self.spans):
            raise route.RouteError(
                "cell-locality floorplan: the span model and the terminals "
                "name different nets"
            )
        for net, (lo, hi) in spans.items():
            if abs((hi - lo) - self.spans[net]) > 1e-6:
                raise route.RouteError(
                    f"cell-locality floorplan: span model disagrees with the "
                    f"terminals on {net!r}: {self.spans[net]:.6f} vs "
                    f"{hi - lo:.6f} um"
                )

    # -- moves ------------------------------------------------------------

    def swap(self, index: int, i: int, j: int) -> float:
        """Swap slots `i` and `j` of group `index`; return the weighted cost
        delta. :meth:`unswap` restores the previous assignment exactly."""
        gid = self.groups[index]["id"]
        perm = self.perms[gid]
        self._touched = set(self.member_nets[gid][perm[i]]) | set(
            self.member_nets[gid][perm[j]]
        )
        self._old_spans = {net: self.spans[net] for net in self._touched}
        self._undo = []
        for slot in (i, j):
            for net, key, x in self._slot_entries(gid, slot):
                del self.net_x[net][key]
                self._undo.append((net, key, x))
        perm[i], perm[j] = perm[j], perm[i]
        for slot in (i, j):
            self._put(self._slot_entries(gid, slot))
        return self._delta()

    def unswap(self, index: int, i: int, j: int) -> None:
        gid = self.groups[index]["id"]
        perm = self.perms[gid]
        for slot in (i, j):
            for net, key, _x in self._slot_entries(gid, slot):
                del self.net_x[net][key]
        perm[i], perm[j] = perm[j], perm[i]
        self._put(self._undo)
        self.spans.update(self._old_spans)

    def _put(self, entries: list[tuple[str, tuple, float]]) -> None:
        for net, key, x in entries:
            self.net_x.setdefault(net, {})[key] = x
            values = self.net_x[net].values()
            self.spans[net] = max(values) - min(values)

    def _delta(self) -> float:
        weights = self.weights
        old = self._old_spans
        return sum(
            weights.get(net, 1.0) * (self.spans[net] - old[net])
            for net in self._touched
        )

    def set_perm(self, gid: str, perm: Sequence[int]) -> None:
        self.perms[gid] = list(perm)

    def reorder(self, order: Sequence[int]) -> float:
        """Re-place the groups in `order` (a permutation of the current
        one); return the weighted cost delta. :meth:`unreorder` restores the
        previous placement exactly.

        Only the groups whose origin moved have their terminals shifted, and
        only the nets those terminals belong to have their span recomputed,
        so an adjacent swap costs a handful of nets and a long reversal the
        nets of the groups it moves.
        """
        previous_order = self.order
        previous_origins = dict(self.origins)
        self.place(order)
        self.order = list(order)
        moved: list[tuple[str, tuple, float]] = []
        dirty: set[str] = set()
        for gid, x in self.origins.items():
            if abs(x - previous_origins[gid]) < 1e-12:
                continue
            entries = [
                entry
                for slot in range(len(self.perms[gid]))
                for entry in self._slot_entries(gid, slot)
            ]
            entries.append(self._tie_entry(gid))
            for net, key, new_x in entries:
                moved.append((net, key, self.net_x[net][key]))
                self.net_x[net][key] = new_x
                dirty.add(net)
        old_spans = {net: self.spans[net] for net in dirty}
        for net in dirty:
            values = self.net_x[net].values()
            self.spans[net] = max(values) - min(values)
        self._reorder_undo = (previous_order, previous_origins, moved, old_spans)
        weights = self.weights
        return sum(
            weights.get(net, 1.0) * (self.spans[net] - old_spans[net])
            for net in dirty
        )

    def unreorder(self) -> None:
        previous_order, previous_origins, moved, old_spans = self._reorder_undo
        for net, key, old_x in moved:
            self.net_x[net][key] = old_x
        self.spans.update(old_spans)
        self.origins = previous_origins
        self.order = previous_order


#: Group-order annealing (RECORD-008): the share of each round's iterations
#: spent on group moves, the position window a swap or reinsertion spans, the
#: number of slot/order rounds, and the schedule's start (um of weighted
#: span). A group move changes the cost by hundreds of um where a slot swap
#: changes it by tens, so it starts hotter than the slot schedule.
ORDER_MOVE_FRACTION = 0.5
ORDER_SWAP_WINDOW = 8
ORDER_ANNEAL_ROUNDS = 3
ORDER_ANNEAL_T0_UM = 2000.0


def _anneal_members(
    model: _SpanModel,
    order: Sequence[int],
    iterations: int,
    seed: int,
) -> float:
    """Simulated annealing over slot swaps, in place; returns the final
    weighted cost. Deterministic: fixed iteration count and RNG seed."""
    rng = random.Random(seed)
    model.place(order)
    model.order = list(order)
    model.rebuild()
    current = model.cost()
    t0, t1 = ANNEAL_T0_UM, ANNEAL_T1_UM
    for iteration in range(iterations):
        temperature = t0 * (t1 / t0) ** (iteration / iterations)
        index = order[rng.randrange(len(order))]
        count = len(model.perms[model.groups[index]["id"]])
        i, j = rng.randrange(count), rng.randrange(count)
        if i == j:
            continue
        delta = model.swap(index, i, j)
        if delta > 0 and rng.random() >= math.exp(-delta / temperature):
            model.unswap(index, i, j)
        else:
            current += delta
    return current


def _anneal_order(
    model: _SpanModel,
    order: list[int],
    iterations: int,
    seed: int,
    t0: float = ORDER_ANNEAL_T0_UM,
    t1: float = ANNEAL_T1_UM,
) -> float:
    """Simulated annealing over the group order, in place; returns the final
    weighted cost. Deterministic: fixed iteration count and RNG seed.

    Three move families, all evaluated incrementally through
    :meth:`_SpanModel.reorder`: a swap of two groups within
    :data:`ORDER_SWAP_WINDOW` positions, a reversal of such a segment (which
    keeps the segment's width, so no group outside it moves), and a
    reinsertion of one group into a nearby slot. Each accepted move updates
    `order` in place.
    """
    rng = random.Random(seed)
    count = len(order)
    current = model.cost()
    for iteration in range(iterations):
        temperature = t0 * (t1 / t0) ** (iteration / iterations)
        i = rng.randrange(count)
        j = min(count - 1, i + rng.randrange(ORDER_SWAP_WINDOW))
        if i == j:
            continue
        kind = rng.random()
        candidate = list(order)
        if kind < 0.4:
            candidate[i], candidate[j] = candidate[j], candidate[i]
        elif kind < 0.7:
            candidate[i : j + 1] = reversed(candidate[i : j + 1])
        else:
            candidate.insert(j + 1, candidate.pop(i))
        delta = model.reorder(candidate)
        if delta > 0 and rng.random() >= math.exp(-delta / temperature):
            model.unreorder()
        else:
            order[:] = candidate
            current += delta
    model.place(order)
    model.rebuild()
    return model.cost()


def _weighted_descent(
    model: _SpanModel, order: list[int], max_passes: int
) -> tuple[float, int]:
    """First-improvement descent on the weighted span: group swaps and
    reinsertions (fixed scan order), then slot swaps inside each group.

    Returns `(weighted cost, passes)`; `order` is updated in place and the
    model's perms with it.
    """
    group_count = len(order)

    def cost_of(candidate: list[int]) -> float:
        model.place(candidate)
        model.rebuild()
        return model.cost()

    best = cost_of(order)
    passes = 0
    while passes < max_passes:
        passes += 1
        improved = False
        for i in range(group_count - 1):
            for j in range(i + 1, group_count):
                candidate = list(order)
                candidate[i], candidate[j] = candidate[j], candidate[i]
                total = cost_of(candidate)
                if total < best - IMPROVEMENT_EPS_UM:
                    order[:] = candidate
                    best = total
                    improved = True
        for i in range(group_count):
            for j in range(group_count):
                if i == j:
                    continue
                candidate = list(order)
                moved = candidate.pop(i)
                candidate.insert(j, moved)
                total = cost_of(candidate)
                if total < best - IMPROVEMENT_EPS_UM:
                    order[:] = candidate
                    best = total
                    improved = True
        model.place(order)
        model.rebuild()
        best = model.cost()
        for index in order:
            count = len(model.perms[model.groups[index]["id"]])
            for i in range(count - 1):
                for j in range(i + 1, count):
                    delta = model.swap(index, i, j)
                    if delta < -IMPROVEMENT_EPS_UM:
                        best += delta
                        improved = True
                    else:
                        model.unswap(index, i, j)
        if not improved:
            break
    model.place(order)
    model.rebuild()
    return model.cost(), passes


def cell_locality_floorplan(
    drawn_groups: Sequence[dict[str, Any]],
    geometries: dict[str, dict[str, Any]],
    sizes: Sequence[tuple[str, float, float]],
    spacing_um: float,
    collect: CollectFn,
    *,
    cell_weights: dict[str, float],
    net_weight_overrides: dict[str, float],
    iterations: int = ANNEAL_ITERATIONS,
    seed: int = ANNEAL_SEED,
) -> FloorplanResult:
    """Floorplan one block's per-cell placement groups for the channel router.

    Args:
        drawn_groups: the block's MOS placement groups, already split per
            schematic cell (:func:`split_block_groups_by_cell`), in plan
            order; every one must carry a `cell` key.
        geometries: per-group drawing geometry exactly as `draw_mos_group`
            returned it.
        sizes: ``(group_id, width_um, height_um)`` per drawn group, in the
            same length.
        spacing_um: the caller's inter-group spacing, held constant.
        collect: ``collect_terminals`` itself, for the same one-terminal-
            derivation-path reason :func:`locality_floorplan` takes it.
        cell_weights: floorplan priority per schematic cell (`1.0` unnamed).
            A net's weight is the largest weight of the cells it joins.
        net_weight_overrides: multipliers on named nets, applied on top.
        iterations, seed: the member->slot annealing's budget and RNG seed.

    Returns the same reporting keys as :func:`locality_floorplan` (read its
    docstring; ``wire_length_um`` and ``per_net_wire_length_um`` are the
    router's arithmetic under the returned track order) plus:

    * ``strategy``: ``"cell_locality"``.
    * ``cells`` / ``cell_weights`` / ``net_weight_overrides``: the inputs.
    * ``net_weights``: the effective per-net weight.
    * ``anneal``: ``iterations``, ``seed`` and the weighted span at the seed
      order, after the annealing and after the descent.
    * ``baseline_*`` here means these same placement groups in plan order
      with by-name tracks -- comparable to, but not byte-identical with, the
      unsplit composition the committed record was produced from (the
      split adds one cell margin and one spacing per cell).
    """
    if len(drawn_groups) != len(sizes):
        raise route.RouteError(
            f"cell-locality floorplan: {len(drawn_groups)} groups but {len(sizes)} sizes"
        )
    cells = cell_order(drawn_groups)
    if not cells:
        raise route.RouteError(
            "cell-locality floorplan: no placement group carries a `cell`; "
            "split the block's groups by cell first"
        )
    weights = net_weights(drawn_groups, cell_weights, net_weight_overrides)
    ranks = net_cell_ranks(drawn_groups, cells)
    channel_y0 = max(height for _gid, _width, height in sizes) + route.CHANNEL_GAP_UM
    model = _SpanModel(drawn_groups, geometries, sizes, spacing_um, weights)

    def origins_of(order: Sequence[int]) -> dict[str, dict[str, float]]:
        model.place(order)
        return {gid: {"x": x, "y": 0.0} for gid, x in model.origins.items()}

    identity = list(range(len(drawn_groups)))
    identity_terminals, _notes = collect(
        list(drawn_groups), geometries, origins_of(identity)
    )
    identity_nets = sorted({terminal.net for terminal in identity_terminals})
    baseline_total, baseline_per_net = _wire_cost(
        channel_y0, identity_terminals, identity_nets
    )
    identity_optimal_total, _ = _wire_cost(
        channel_y0, identity_terminals, _track_order_by_pin_count(identity_terminals)
    )

    seed_order = _brick_seed_order(drawn_groups, cells)
    model.place(seed_order)
    model.rebuild()
    weighted_seed = model.cost()
    order = list(seed_order)
    # Slot and group-order searches alternate: a slot round from the seed,
    # then ORDER_ANNEAL_ROUNDS times an order round and a slot round, so the
    # member order is re-optimised for each new group order and vice versa.
    # The slot rounds share `iterations` evenly; each order round spends
    # ORDER_MOVE_FRACTION of its paired slot round's moves.
    slot_round = iterations // (ORDER_ANNEAL_ROUNDS + 1)
    move_round = int(slot_round * ORDER_MOVE_FRACTION / (1 - ORDER_MOVE_FRACTION))
    weighted_annealed = _anneal_members(model, order, slot_round, seed)
    for round_index in range(ORDER_ANNEAL_ROUNDS):
        weighted_annealed = _anneal_order(
            model, order, move_round, seed + 1 + round_index
        )
        weighted_annealed = _anneal_members(
            model, order, slot_round, seed + 101 + round_index
        )
    weighted_descended, passes = _weighted_descent(model, order, WEIGHTED_MAX_PASSES)
    model.place(order)
    ordered = [
        _relabeled_copy(drawn_groups[index], model.perms[drawn_groups[index]["id"]])
        for index in order
    ]
    terminals, _notes = collect(ordered, geometries, origins_of(order))
    model.check(terminals)
    pins: dict[str, int] = {}
    for terminal in terminals:
        pins[terminal.net] = pins.get(terminal.net, 0) + 1
    # Tracks: the earliest cell a net joins first (the fast cell's nets and
    # the stage clock it drives into the next cell ride the lowest tracks),
    # then descending net weight, so within a cell the forward-path nodes
    # ride below the keeper nodes whatever their pin count, then descending
    # pin count, name as the deterministic tie-break.
    track_order = sorted(
        pins, key=lambda net: (ranks[net], -weights[net], -pins[net], net)
    )
    total, per_net = _wire_cost(channel_y0, terminals, track_order)

    return {
        "strategy": "cell_locality",
        "cells": cells,
        "cell_weights": dict(cell_weights),
        "net_weight_overrides": dict(net_weight_overrides),
        "net_weights": {net: weights[net] for net in sorted(weights)},
        "group_order": [drawn_groups[index]["id"] for index in order],
        "ordered_groups": ordered,
        "member_slots": {
            group["id"]: [m["device"] for m in group["members"]] for group in ordered
        },
        "track_order": track_order,
        "track_order_source": "cell rank, then descending net weight, then descending pin count",
        "per_net_pin_count": dict(sorted(pins.items())),
        "baseline_wire_length_um": round(baseline_total, 3),
        "baseline_per_net_wire_length_um": {
            net: round(length, 3) for net, length in sorted(baseline_per_net.items())
        },
        "single_row_optimal_tracks_wire_length_um": round(
            identity_optimal_total, 3
        ),
        "wire_length_um": round(total, 3),
        "per_net_wire_length_um": {
            net: round(length, 3) for net, length in sorted(per_net.items())
        },
        "passes": passes,
        "anneal": {
            "iterations": iterations,
            "seed": seed,
            "slot_moves_per_round": slot_round,
            "order_rounds": ORDER_ANNEAL_ROUNDS,
            "order_moves_per_round": move_round,
            "order_window": ORDER_SWAP_WINDOW,
            "order_t0_um": ORDER_ANNEAL_T0_UM,
            "weighted_span_um": {
                "seed": round(weighted_seed, 3),
                "annealed": round(weighted_annealed, 3),
                "descended": round(weighted_descended, 3),
            },
        },
    }


# --- Weighted annealed floorplan (issue #759) ---------------------------------
#
# `cell_locality_floorplan` cannot place `vco`: its slot model permutes MOS
# groups only, and `vco` carries poly-resistor groups. This pass keeps
# `locality_floorplan`'s two move families and its one terminal-derivation
# path, but searches them by seeded simulated annealing under per-net
# weights, over placement groups already split per schematic cell.

#: Annealing budget, RNG seed and temperature schedule (um of weighted span).
WEIGHTED_ANNEAL_ITERATIONS = 40_000
WEIGHTED_ANNEAL_SEED = 759
WEIGHTED_ANNEAL_T0_UM = 300.0
WEIGHTED_ANNEAL_T1_UM = 1.0


def weighted_anneal_floorplan(
    drawn_groups: Sequence[dict[str, Any]],
    geometries: dict[str, dict[str, Any]],
    sizes: Sequence[tuple[str, float, float]],
    spacing_um: float,
    collect: CollectFn,
    weight_of: Callable[[str], float],
    iterations: int = WEIGHTED_ANNEAL_ITERATIONS,
    seed: int = WEIGHTED_ANNEAL_SEED,
) -> FloorplanResult:
    """Order the groups (and the members inside each) to minimise the sum of
    `weight_of(net) * trunk span`.

    Tracks are assigned by descending weight, then descending row pin count,
    then name. The search and both baselines cover only the supplied row.
    The composer measures the full placement after adding off-row groups. Returns
    :func:`locality_floorplan`'s reporting keys plus `strategy`,
    `net_weights` and `anneal`. Deterministic for a given seed and budget.
    """
    if len(drawn_groups) != len(sizes):
        raise route.RouteError(
            f"floorplan: {len(drawn_groups)} groups but {len(sizes)} sizes"
        )
    widths = {gid: width for gid, width, _height in sizes}
    channel_y0 = max(height for _gid, _width, height in sizes) + route.CHANNEL_GAP_UM
    by_id = {group["id"]: group for group in drawn_groups}

    def place(order: list[str], perms: dict[str, list[int]]):
        ordered = [_relabeled_copy(by_id[gid], perms[gid]) for gid in order]
        origins: dict[str, dict[str, float]] = {}
        x = 0.0
        for gid in order:
            origins[gid] = {"x": round(x, 4), "y": 0.0}
            x += widths[gid] + spacing_um
        terminals, _notes = collect(ordered, geometries, origins)
        return ordered, terminals

    def cost_of(order: list[str], perms: dict[str, list[int]]) -> float:
        span: dict[str, list[float]] = {}
        for terminal in place(order, perms)[1]:
            span.setdefault(terminal.net, []).append(terminal.x_um)
        # Built-in float summation changed in Python 3.12. Rounding a cost
        # differently can change which moves the seeded annealer accepts.
        return math.fsum(weight_of(net) * (max(x) - min(x)) for net, x in span.items())

    order = [group["id"] for group in drawn_groups]
    perms = {g["id"]: list(range(len(g["members"]))) for g in drawn_groups}
    multi = [g["id"] for g in drawn_groups if len(g["members"]) > 1]
    identity_terminals = place(order, perms)[1]
    nets = sorted({t.net for t in identity_terminals})
    baseline_total, baseline_per_net = _wire_cost(channel_y0, identity_terminals, nets)
    optimal_total, _ = _wire_cost(
        channel_y0, identity_terminals, _track_order_by_pin_count(identity_terminals)
    )

    rng = random.Random(seed)
    current = cost_of(order, perms)
    seed_cost = current
    best = (current, order, perms)
    ratio = WEIGHTED_ANNEAL_T1_UM / WEIGHTED_ANNEAL_T0_UM
    for step in range(iterations):
        temperature = WEIGHTED_ANNEAL_T0_UM * ratio ** (step / iterations)
        next_order, next_perms = list(order), perms
        kind = rng.random()
        if kind < 0.4:
            i, j = rng.sample(range(len(order)), 2)
            next_order[i], next_order[j] = next_order[j], next_order[i]
        elif kind < 0.7 or not multi:
            i, j = rng.sample(range(len(order)), 2)
            next_order.insert(j, next_order.pop(i))
        else:
            gid = rng.choice(multi)
            perm = list(perms[gid])
            i, j = rng.sample(range(len(perm)), 2)
            perm[i], perm[j] = perm[j], perm[i]
            next_perms = {**perms, gid: perm}
        cost = cost_of(next_order, next_perms)
        if cost < current or rng.random() < math.exp((current - cost) / temperature):
            order, perms, current = next_order, next_perms, cost
            if cost < best[0]:
                best = (cost, order, perms)

    best_cost, order, perms = best
    ordered, terminals = place(order, perms)
    pins = Counter(t.net for t in terminals)
    track_order = sorted(pins, key=lambda n: (-weight_of(n), -pins[n], n))
    metrics = wire_metrics(channel_y0, terminals, track_order)
    return {
        "strategy": "weighted_anneal",
        "group_order": order,
        "ordered_groups": ordered,
        "member_slots": {g["id"]: [m["device"] for m in g["members"]] for g in ordered},
        "track_order": track_order,
        "track_order_source": "descending net weight, then descending row pin count",
        "net_weights": {net: weight_of(net) for net in sorted(pins)},
        "baseline_wire_length_um": round(baseline_total, 3),
        "baseline_per_net_wire_length_um": {
            n: round(v, 3) for n, v in sorted(baseline_per_net.items())
        },
        "single_row_optimal_tracks_wire_length_um": round(optimal_total, 3),
        **metrics,
        "passes": 1,
        "anneal": {
            "iterations": iterations,
            "seed": seed,
            "row_wire_length_um": metrics["wire_length_um"],
            "weighted_span_um": {
                "seed": round(seed_cost, 3),
                "best": round(best_cost, 3),
            },
        },
    }
