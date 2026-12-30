"""Unit tests for the SG13CMOS5L device-level layout flow (issue #24).

Split the same way `test_pll_layout_plan.py` splits the SG13G2 side:

* The **plan** half needs no PDK, no `klt` and no `klayout` -- it is
  `pll_layout`'s own parser/flattener pointed at `design/sg13cmos5l/netlist`.
* The **draw** half needs `klayout.db` (the pinned `klt` install brings it in)
  but still no PDK and no `klt` subprocess: it checks the geometry
  `cmos5l_devices.py` emits, and the packer/drawer agreement that the composed
  floorplan depends on.
* The **LVS reference** half (issue #646) pins the encoding the pinned
  reader expects and proves it with the reader itself: `klayout_tools`' own
  reference reader decodes each card, and `klt lvs`'s in-process `run_lvs`
  compares the committed `loop_filter` GDS against the derived reference --
  still no PDK and no `klt` subprocess.

What is deliberately *not* covered here: `klt drc`/`klt extract` results and
the six-block `klt lvs` sweep. Those are real tool output, not something a
unit test should simulate -- they live in the committed record under
`layout/sg13cmos5l-pll/reports/` and are produced by
`layout/bin/run-pll-cmos5l-layout-flow.sh`.
"""

from __future__ import annotations

import copy
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "bin"))

import pll_layout  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[2]
CMOS5L_NETLIST_DIR = REPO_ROOT / "design" / "sg13cmos5l" / "netlist"

kdb = pytest.importorskip("klayout.db", reason="needs the pinned klt install")

import cmos5l_devices as dev  # noqa: E402
import cmos5l_floorplan  # noqa: E402
import cmos5l_probes as probes  # noqa: E402
import cmos5l_route as route  # noqa: E402
import pll_cmos5l_layout as flow  # noqa: E402


@pytest.fixture(scope="module")
def cmos5l_plan():
    return pll_layout.build_plan(CMOS5L_NETLIST_DIR)


# --- Plan half (shared with the SG13G2 flow) --------------------------------


def test_every_cmos5l_block_netlist_plans(cmos5l_plan):
    """All six blocks parse, flatten and group from the CMOS5L netlists."""
    assert [b["name"] for b in cmos5l_plan["blocks"]] == pll_layout.BLOCK_ORDER
    assert all(b["device_count"] > 0 for b in cmos5l_plan["blocks"])


def test_cmos5l_plan_totals_are_mos_resistor_and_mom_capacitor(cmos5l_plan):
    """The port's device set is MOS + poly resistors + MoM capacitors only.

    Guards the MIM->MoM swap (#22/DR-004): a regression that reintroduced
    `cap_cmim` on the CMOS5L side -- a device that family forbids outright --
    would show up here as an unexpected model rather than as a silently
    different layout.
    """
    totals = pll_layout.plan_totals(cmos5l_plan)
    assert set(totals) == {"mos_array", "res_array", "capacitor"}
    assert sum(totals.values()) == sum(
        b["device_count"] for b in cmos5l_plan["blocks"]
    )

    models = set()
    for block_name in pll_layout.BLOCK_ORDER:
        cards = pll_layout.read_cards(
            (CMOS5L_NETLIST_DIR / f"{block_name}.spice").read_text()
        )
        for device in pll_layout.flatten_block(cards, block_name):
            models.add(device["model"])
    assert models == {"sg13_hv_nmos", "sg13_hv_pmos", "rppd", "rhigh", "cap_cmomi"}


def test_cmos5l_capacitors_are_recorded_with_their_own_blocked_reason(cmos5l_plan):
    """A MoM capacitor is never silently dropped, and never attributed to the
    SG13G2 side's MIM gap -- it carries its own tracked upstream issues.

    The numbers matter and are checked, and *which* numbers is what moved:
    the recognition half of the gap closed upstream with issue #114/PR #119
    (klayout-tools#1466 merged as #1475 for extraction, #1942/#1944 for the
    reference-side `X ... PARAMS:` card), so the reason now cites those as
    the closed half and names the drawing side -- no `klt gen` generator --
    as the part that is actually left. klayout-tools#1463 was the old
    "extracts no capacitor at all" framing and is deliberately gone with it.
    #1454/#1455 are the SG13G2 MIM chain and must still never appear here:
    the two ports' capacitors are physically different devices with
    separately-tracked histories, and this is the assertion that keeps one
    port's gap from being misattributed to the other.

    This is the *planner's* reason. `pll_cmos5l_layout.promote_local_mom_caps`
    clears it on this flow's own plan (see
    `test_promote_local_mom_caps_promotes_exactly_the_cap_cmomi_groups`), so a
    group still carrying it at the build step means the promotion did not run.
    """
    cap_groups = [
        group
        for block in cmos5l_plan["blocks"]
        for group in block["groups"]
        if group["kind"] == "capacitor"
    ]
    assert cap_groups, "the CMOS5L netlists do declare capacitors"
    for group in cap_groups:
        assert group["params"]["model"] == "cap_cmomi"
        reason = group["blocked_reason"]
        assert "1466" in reason and "1475" in reason
        assert "1455" not in reason and "1454" not in reason
        # the live gap is the drawing side, and the reason says whose job it is
        assert "cap_array" in reason
        assert "promote" in reason


def test_ratified_device_flavor_holds_on_the_cmos5l_netlists():
    """DR-002 Decision 0: thick-oxide (HV) CMOS throughout, on this port too."""
    for block_name in pll_layout.BLOCK_ORDER:
        cards = pll_layout.read_cards(
            (CMOS5L_NETLIST_DIR / f"{block_name}.spice").read_text()
        )
        pll_layout.assert_ratified_device_flavor(
            pll_layout.flatten_block(cards, block_name)
        )


# --- Device geometry --------------------------------------------------------


def test_mos_active_size_puts_width_on_x_and_length_on_y():
    act_w, act_h = dev.mos_active_size(4.0, 0.5)
    assert act_w == 4.0
    assert act_h == pytest.approx(0.5 + 2 * dev.SD_EXT_UM)


def test_mos_margin_covers_every_marker_each_flavour_actually_draws():
    """The packer sizes groups from `mos_margins`, so it must bound the widest
    thing each flavour hangs off its active box -- the PFET's own `pSD` reach
    past the gate endcap (`Gat_c + pSD_i1`), and, since issue #29 added a
    contacted gate, the `GatPoly` landing pad (`Gat_c + GATE_PAD_W_UM`) on
    both. The pad is currently the binding constraint on both flavours, which
    is why this checks coverage rather than a pfet-wider-than-nfet ordering.
    """
    gate_pad_reach = dev.GAT_C + dev.GATE_PAD_W_UM
    assert dev.mos_margins("pfet")[0] >= max(
        dev.PSD_C, dev.GAT_C + dev.PSD_I1, gate_pad_reach
    )
    assert dev.mos_margins("nfet")[0] >= max(dev.TGO_A, gate_pad_reach)


def test_rhigh_carries_nsd_and_rppd_does_not():
    """The one layer that physically distinguishes the two poly-resistor
    flavours, and the one the curated deck's `requires`/`excludes` sets key
    on (klayout-tools#1415)."""
    assert dev.L_NSD in dev.RES_MARKERS["rhigh"]
    assert dev.L_NSD not in dev.RES_MARKERS["rppd"]
    assert set(dev.RES_MARKERS["rppd"]) < set(dev.RES_MARKERS["rhigh"])


def test_unknown_flavors_raise_rather_than_drawing_something_else():
    builder = dev.Builder()
    builder.open_cell("t")
    with pytest.raises(ValueError):
        dev.draw_hv_mos(builder, "bjt", 0.0, 0.0, 1.0, 0.5)
    with pytest.raises(ValueError):
        dev.draw_poly_res(builder, "rsil", 0.0, 0.0, 1.0, 5.0)


def test_metal1_terminal_pad_clears_the_decks_min_width():
    """`PAD_H_UM` is the narrowest Metal1 dimension this flow ever draws; the
    curated deck's `metal1.width.1` floor is 0.16 um."""
    assert dev.PAD_H_UM >= 0.16


# --- Group drawing / packing ------------------------------------------------


def _group(kind: str, **params):
    count = params.pop("count")
    body_net = params.pop("body_net", None)
    base: dict = {"id": "g", "kind": kind, "count": count, "params": params}
    if kind == "mos_array":
        base["members"] = [
            {
                "device": f"X{index}",
                "unit": index,
                "ports": {
                    f"U{index}_D": f"d{index}",
                    f"U{index}_G": f"g{index}",
                    f"U{index}_S": f"s{index}",
                    f"U{index}_B": body_net or "VSS",
                },
            }
            for index in range(count)
        ]
    else:
        base["members"] = [
            {
                "device": f"R{index}",
                "unit": index,
                "ports": {
                    f"R{index}_A": f"a{index}",
                    f"R{index}_B": f"b{index}",
                    f"R{index}_BULK": "sub!",
                },
            }
            for index in range(count)
        ]
    return base


def test_drawn_mos_group_has_one_active_per_planned_device():
    builder = dev.Builder()
    group = _group(
        "mos_array", count=6, flavor="nfet", w_um=2.0, l_um=0.5, rows=2, cols=3
    )
    flow.draw_mos_group(builder, group)
    cell = builder.layout.cell("g")
    active_index = builder.layout.layer(*dev.L_ACTIV)
    # One box per unit device, plus exactly one substrate-tap strip.
    assert cell.shapes(active_index).size() == 6 + 1


def test_drawn_pfet_group_gets_one_shared_well_and_one_well_label():
    """Three separate wells would extract as three unrelated body nets; the
    label is what keeps `klt extract` from reporting `unbiased_pmos_body_nets`.

    Since issue #29 the label is the *schematic's* own body net, not an
    invented `<group>_B`: an NWell named after the group extracts as a net the
    reference netlist has never heard of, which is a mismatch this flow would
    have manufactured itself.
    """
    builder = dev.Builder()
    group = _group(
        "mos_array",
        count=4,
        flavor="pfet",
        w_um=5.0,
        l_um=0.5,
        rows=1,
        cols=4,
        body_net="VDD",
    )
    geometry = flow.draw_mos_group(builder, group)
    cell = builder.layout.cell("g")
    assert cell.shapes(builder.layout.layer(*dev.L_NWELL)).size() == 1
    assert cell.shapes(builder.layout.layer(*dev.L_NWELL_PIN)).size() == 1
    assert geometry["body_tie"]["kind"] == "nwell_tap"
    assert geometry["body_tie"]["net"] == "VDD"


def test_group_body_net_refuses_to_pick_when_members_disagree():
    """A group whose devices tie their bodies to two different nets cannot be
    given one well label; returning `None` is what surfaces that rather than
    silently naming the well after whichever member sorted first."""
    group = _group("mos_array", count=2, flavor="pfet", w_um=5.0, l_um=0.5)
    group["members"][1]["ports"]["U1_B"] = "VDD_OTHER"
    assert flow.group_body_net(group) is None


def test_every_planned_mos_group_has_exactly_one_body_net(cmos5l_plan):
    """Groups are keyed by (class, W, L), not by body net. A group that mixed
    two body nets would be drawn in one well under an invented `<group>_B`
    label (see `group_body_net`). So every group the committed netlists
    produce must agree on one body net, including the DR-010 source-tied pair
    (issue #195)."""
    for block in cmos5l_plan["blocks"]:
        for group in block["groups"]:
            if group["generator"] == "mos_array":
                assert flow.group_body_net(group) is not None, (block["name"], group["id"])


def test_cp_source_tied_pmos_pair_gets_its_own_well_on_its_source_net(cmos5l_plan):
    """DR-010 (#165): cp_dumpbuf's PMOS OTA input pair ties its bulk to its own
    source `PSRC`. Its group must be the only pfet group on that body net, and
    it must be drawn as a separate well labelled with that net rather than
    `VDD`. The #195 layout record's LVS `match` and ERC `psrc_nwell_tap` rest
    on this."""
    cp = next(b for b in cmos5l_plan["blocks"] if b["name"] == "cp")
    pfet = {g["id"]: g for g in cp["groups"]
            if g["generator"] == "mos_array" and g["params"]["flavor"] == "pfet"}
    bodies = {gid: flow.group_body_net(g) for gid, g in pfet.items()}
    psrc = [gid for gid, net in bodies.items() if net != "VDD"]
    assert psrc == ["cp_pfet_w9_l0p5"], bodies
    group = pfet["cp_pfet_w9_l0p5"]
    assert bodies["cp_pfet_w9_l0p5"] == "XBUF.PSRC"
    assert all(m["ports"][f"U{m['unit']}_S"] == "XBUF.PSRC" for m in group["members"])

    builder = dev.Builder()
    geometry = flow.draw_mos_group(builder, group)
    cell = builder.layout.cell(group["id"])
    assert cell.shapes(builder.layout.layer(*dev.L_NWELL)).size() == 1
    labels = [s.text.string for s in cell.shapes(builder.layout.layer(*dev.L_NWELL_PIN)).each()
              if s.is_text()]
    assert labels == ["XBUF.PSRC"]
    assert geometry["body_tie"] == {"kind": "nwell_tap", "net": "XBUF.PSRC", "well_labelled": True}


def test_nfet_group_draws_no_well_at_all():
    """An NMOS body is the p-substrate: a well here would be wrong against the
    PCell *and* would flip the deck's `active - nwell` NMOS derivation."""
    builder = dev.Builder()
    group = _group(
        "mos_array", count=2, flavor="nfet", w_um=2.0, l_um=0.5, rows=1, cols=2
    )
    flow.draw_mos_group(builder, group)
    cell = builder.layout.cell("g")
    assert cell.shapes(builder.layout.layer(*dev.L_NWELL)).size() == 0


@pytest.mark.parametrize(
    "group",
    [
        _group("mos_array", count=7, flavor="nfet", w_um=4.0, l_um=0.5, rows=1, cols=7),
        _group("mos_array", count=6, flavor="pfet", w_um=5.0, l_um=1.0, rows=2, cols=3),
        _group("mos_array", count=1, flavor="pfet", w_um=24.0, l_um=1.0, rows=1, cols=1),
        _group("res_array", count=3, flavor="rppd", width_um=1.0, length_um=60.0),
        _group("res_array", count=1, flavor="rhigh", width_um=0.5, length_um=8.0),
    ],
)
def test_group_size_um_bounds_the_geometry_actually_drawn(group):
    """The shelf-packer sizes groups from constants rather than from the
    layout, so the two must not drift: a group that draws wider than
    `group_size_um` reports would overlap its neighbour in the composed cell
    and only surface as a DRC violation much later.
    """
    builder = dev.Builder()
    if group["kind"] == "mos_array":
        flow.draw_mos_group(builder, group)
    else:
        flow.draw_res_group(builder, group)
    bbox = builder.layout.cell("g").dbbox()
    width, height = flow.group_size_um(group)
    assert bbox.left >= -1e-6
    assert bbox.bottom >= -1e-6
    assert bbox.right <= width + 1e-6
    assert bbox.top <= height + 1e-6


# The two tests below replace `test_reference_device_map_covers_the_resistors_
# and_not_the_capacitor` and `test_capacitor_probe_map_is_a_strict_superset_of_
# the_primary_map`, which read `flow.REFERENCE_DEVICE_MAP` /
# `flow.CAPACITOR_PROBE_DEVICE_MAP`. Issue #114/PR #119 retired both constants
# on purpose: the deck's own curated table resolves `rppd`/`rhigh` at this
# pin, so no caller-side resistor map is needed, and the capacitor is no
# longer "left out of the primary run" pending a secondary probe -- it is
# drawn locally and carried into the compare. What is tested here is what
# replaced them: the promotion that puts the capacitor into the primary run,
# and the caller-side reference rewrite that makes it comparable.


def test_promote_local_mom_caps_promotes_exactly_the_cap_cmomi_groups(cmos5l_plan):
    """The capacitor is no longer excluded from the primary run: every
    `cap_cmomi` group is promoted to a locally drawn one, gains the
    `(class, w_um, l_um)` device the marker is expected to extract as, and
    loses its planner `blocked_reason` -- leaving it in place would misreport
    a drawn device as blocked.

    "Exactly" is the other half, and is what the retired strict-superset
    assertion was protecting: the promotion must be the *only* difference
    between the shared plan and this flow's plan. MOS and resistor groups are
    untouched (the deck resolves `rppd`/`rhigh` itself at this pin, which is
    why the old caller-side resistor map went away rather than being renamed).
    """
    plan = copy.deepcopy(cmos5l_plan)
    before = {
        group["id"]: copy.deepcopy(group)
        for block in plan["blocks"]
        for group in block["groups"]
    }

    promoted = flow.promote_local_mom_caps(plan)

    after = {
        group["id"]: group for block in plan["blocks"] for group in block["groups"]
    }
    assert set(after) == set(before), "promotion must not add or drop groups"
    cap_ids = {
        gid
        for gid, group in before.items()
        if group["kind"] == "capacitor" and group["params"]["model"] == "cap_cmomi"
    }
    assert cap_ids, "the CMOS5L netlists do declare cap_cmomi capacitors"
    assert set(promoted) == cap_ids
    # ...and nothing else moved.
    for gid, group in after.items():
        if gid not in cap_ids:
            assert group == before[gid]
            continue
        assert group["generator"] == "local_mom_cap"
        assert "blocked_reason" not in group
        assert group["expected"] == {
            "class": "cap_cmomi",
            "w_um": before[gid]["params"]["w_um"],
            "l_um": before[gid]["params"]["l_um"],
            "count": 1,
        }


def test_mom_cap_reference_rewrites_only_the_capacitor_cards():
    """`mom_cap_reference` is the caller-side rewrite that replaced the
    capacitor probe: it emits the `X <name> <a> <b> cap_cmomi W=<um>U
    L=<um>U` card shape `klt lvs`'s custom-device-class reader recognises --
    the same unit-suffixed card `klt extract` writes for a drawn MoM device
    -- with `m=` expanded one card per drawn marker.

    The suffix is the point (issue #646): the reader SI-scales every value
    it reads and converts `W`/`L` to microns, so `40U` is the marker's own
    40 um and the bare `40` this flow used to emit reads back as 40,000,000
    um -- compared equal at `klt 0.6.0`, a mismatch on every MoM device at
    the 0.8.0 pin.

    Everything that is not a `cap_cmomi` card is left to the normalizer's own
    `subckt-call` conversion -- which is the modern form of "differs in
    exactly one thing": the capacitor is the only device this flow has to
    hand-write a card for.
    """
    text = (
        ".subckt probe A B VSS\n"
        "XR1 A B sub! rppd w=0.6u l=810u m=1 b=0\n"
        "XC1 A VSS cap_cmomi w=40u l=40u mmin=1 mmax=4 feed=double"
        " subblock=0 m=1 mm_ok=1\n"
        "XC2 B VSS cap_cmomi w=10u l=20u mmin=1 mmax=4 feed=double"
        " subblock=0 m=3 mm_ok=1\n"
        ".ends\n"
    )
    lines = [
        line.strip()
        for line in flow.mom_cap_reference(text).splitlines()
        if line.strip()
    ]

    cap_cards = [line for line in lines if "cap_cmomi" in line]
    assert cap_cards == [
        "XC1 A VSS cap_cmomi W=40U L=40U",
        "XC2__0 B VSS cap_cmomi W=10U L=20U",
        "XC2__1 B VSS cap_cmomi W=10U L=20U",
        "XC2__2 B VSS cap_cmomi W=10U L=20U",
    ]
    # The resistor needs no caller-side device map any more: the normalizer
    # converts it to plain-element form and the deck's own resistance model
    # fills a real value in, so the compare verifies resistance rather than
    # skipping it on the `0` placeholder.
    resistor = next(line for line in lines if line.startswith("R1 ")).split()
    assert "rppd" in resistor
    value = resistor[resistor.index("rppd") - 1]  # the token right before the class
    assert float(value) > 0
    # The hierarchy itself rides through untouched.
    assert lines[0] == ".subckt probe A B VSS"
    assert lines[-1] == ".ends"


def test_mom_cap_reference_rejects_a_card_it_cannot_carry_faithfully():
    """A cap card with no readable geometry, or a non-positive multiplier,
    must raise rather than silently emit a reference the layout cannot match
    -- a wrong reference reads as an LVS mismatch in the drawn device."""
    with pytest.raises(ValueError):
        flow.mom_cap_reference("XC1 A B cap_cmomi w=40u m=1\n")
    with pytest.raises(ValueError):
        flow.mom_cap_reference("XC1 A B cap_cmomi w=40u l=40u m=0\n")


# --- LVS reference encoding (issue #646) ------------------------------------

#: The record `manifests/sg13g2-pll.json`'s `4.analog` citation resolves to.
#: Its `pll_loop_filter.gds` is a committed plain file whose sha256 is bound
#: into its own LVS envelope, so the compares below run against exactly the
#: layout the authoritative evidence names.
AUTHORITATIVE_RECORD = (
    REPO_ROOT / "layout" / "sg13cmos5l-pll" / "reports" / "20261010-012952-a4ca1b8"
)


def _reference(block: str) -> str:
    return flow.mom_cap_reference((CMOS5L_NETLIST_DIR / f"{block}.spice").read_text())


def _deck_resistor(name: str):
    from klayout_tools.decks import get_extraction_deck

    return next(
        r for r in get_extraction_deck(flow.DEFAULT_DECK).resistors if r.name == name
    )


def _reference_resistor_cards(block: str) -> dict[str, list[tuple[float, ...]]]:
    """`{class: [(l_um, w_um, r_ohm, a_um2, p_um)]}` -- every plain-element
    resistor card of `block`'s derived reference, decoded."""
    cards: dict[str, list[tuple[float, ...]]] = {}
    for raw in _reference(block).splitlines():
        match = flow._RESISTOR_CARD_RE.match(raw.strip())
        if match is None:
            continue
        params = dict(t.split("=", 1) for t in match.group("params").split())
        a_token, p_token = raw.split()[-2:]
        assert a_token.startswith("A=") and a_token.endswith("P"), a_token
        assert p_token.startswith("P=") and p_token.endswith("U"), p_token
        cards.setdefault(match.group("model"), []).append(
            (
                flow._parse_mom_cap_um(params["L"]),
                flow._parse_mom_cap_um(params["W"]),
                float(match.group("value")),
                float(a_token[2:-1]),  # `<n>P` square metres is `<n>` um^2
                float(p_token[2:-1]),  # `<n>U` metres is `<n>` um
            )
        )
    return cards


@pytest.mark.parametrize("block", ["vco", "loop_filter", "lock_detector"])
def test_reference_resistor_values_follow_the_extractors_own_model(block):
    """Every reference resistor carries the resistance `klt extract` reports
    for the card's own `L`/`W`, through the extractor's own function.

    The PDK's closed-form model is `end_term / W + sheet * L / (W + lwd)`,
    and `klt extract` evaluates it through
    `klayout_tools.extract.resistor_r_ohm_for_geometry`. This flow used to
    evaluate a bare `sheet * L / W` of its own -- the deck's whole model
    until klayout-tools#2660 added the end term and the line-width delta --
    so at the 0.8.0 pin every reference sat off the extracted device: by
    0.3 % on `rppd` and by 8-9 % on the narrow `rhigh`, which the compare
    graded as a `device.property` error on `r` (issue #646).
    """
    from klayout_tools.extract import resistor_r_ohm_for_geometry

    cards = _reference_resistor_cards(block)
    assert cards, f"{block} commits drawn resistors"
    for name, devices in cards.items():
        resistor = _deck_resistor(name)
        for l_um, w_um, r_ohm, a_um2, p_um in devices:
            # `_format_reference_number` writes 15 significant digits: no
            # digit a compare at KLayout's 1e-6 parameter tolerance reads is
            # rounded away.
            assert r_ohm == pytest.approx(
                resistor_r_ohm_for_geometry(resistor, l_um, w_um), rel=1e-12
            )
            assert abs(r_ohm - resistor.sheet_rho_ohm_sq * l_um / w_um) > 1e-6 * r_ohm, (
                f"{name} {l_um}x{w_um}: the bare sheet-rho product is the "
                "pre-#646 reference, 0.3-10 % off the extracted device"
            )
            # `A`/`P` are the plain `L*W` / `2(L+W)` rectangle the extractor
            # reports for a straight bar, stated in the reader's own units.
            assert a_um2 == pytest.approx(l_um * w_um)
            assert p_um == pytest.approx(2.0 * (l_um + w_um))


def test_pinned_reader_decodes_every_reference_in_microns(tmp_path):
    """Read the three regressed blocks' references back with the reader `klt
    lvs` builds for a `reference.deck` plain-element netlist, and check every
    device parameter lands on the schematic's own micrometre numbers.

    This is the reader-level statement of issue #646's unit convention: a
    `cap_cmomi` card's `W`/`L` and a resistor card's `L`/`W` arrive SI-scaled
    by the reader's parameter parsing and are converted to microns; a
    resistor's `A` arrives in square metres (x1e12) and its `P` in metres
    (x1e6). The bare numbers this flow once wrote read back as 70,000,000 um,
    3e13 um^2 and 62,000,000 um -- each a `device.property` error against
    the extracted device. The negative controls at the end re-encode the
    pre-#646 cards and show the reader doing exactly that.
    """
    import klayout.db as kdb
    from klayout_tools.decks import get_extraction_deck
    from klayout_tools.netlist_capacitor_recovery import (
        custom_device_classes_for_deck,
        make_capacitor_class_recovery_reader,
        parse_capacitor_class_comments,
        resistor_classes_for_deck,
    )

    deck = get_extraction_deck(flow.DEFAULT_DECK)

    def read(reference: str) -> list[tuple[str, dict[str, float]]]:
        path = tmp_path / "reference.spice"
        path.write_text(reference)
        reader = make_capacitor_class_recovery_reader(
            parse_capacitor_class_comments(reference),
            custom_device_classes=custom_device_classes_for_deck(deck),
            resistor_classes=resistor_classes_for_deck(deck),
        )
        netlist = kdb.Netlist()
        netlist.read(str(path), reader)
        return [
            (
                device.device_class().name.lower(),
                {
                    p.name: device.parameter(p.name)
                    for p in device.device_class().parameter_definitions()
                },
            )
            for circuit in netlist.each_circuit()
            for device in circuit.each_device()
        ]

    def caps(devices: list[tuple[str, dict[str, float]]]) -> set[tuple[float, float]]:
        return {(p["W"], p["L"]) for name, p in devices if name == flow.MOM_CAP_MODEL}

    for block, want_caps in (
        ("vco", {(70.0, 70.0)}),
        ("loop_filter", {(40.0, 40.0), (10.0, 10.0)}),
        ("lock_detector", {(40.0, 40.0)}),  # `CW` plus the two `C1__k` units
    ):
        devices = read(_reference(block))
        assert caps(devices) == want_caps, block
        cards = _reference_resistor_cards(block)
        resistors = [(n, p) for n, p in devices if n in cards]
        assert len(resistors) == sum(len(v) for v in cards.values()), block
        for name, params in resistors:
            card = next(
                c
                for c in cards[name]
                if c[0] == pytest.approx(params["L"]) and c[1] == pytest.approx(params["W"])
            )
            l_um, w_um, r_ohm, a_um2, p_um = card
            assert params == {
                "R": pytest.approx(r_ohm),
                "L": pytest.approx(l_um),
                "W": pytest.approx(w_um),
                "A": pytest.approx(a_um2),
                "P": pytest.approx(p_um),
            }

    # Negative controls: the pre-#646 encodings, read by the same reader.
    assert caps(
        read(".subckt t A VSS\nXA A VSS cap_cmomi PARAMS: W=40 L=40\n.ends\n")
    ) == {(40.0e6, 40.0e6)}
    bare = read(
        ".subckt t A B VSS\nR1 A B VSS 7800 rppd L=30U W=1U A=30 P=62\n.ends\n"
    )[0][1]
    assert (bare["L"], bare["W"]) == (30.0, 1.0)
    assert (bare["A"], bare["P"]) == (30.0e12, 62.0e6)


def test_resistor_compare_parameters_covers_exactly_the_reference_resistors():
    """`options.compare_parameters` is scoped to the drawn-resistor classes a
    reference actually carries -- the option rejects a class present on
    neither side, so a block without resistors must produce no entry -- and
    names every parameter the class declares, so no dimension of the drawn
    device is left in the `device.geometry_not_compared` gap."""
    for block, want in (
        ("vco", {"rppd", "rhigh"}),
        ("loop_filter", {"rppd"}),
        ("lock_detector", {"rhigh"}),
        ("pfd", set()),
        ("cp", set()),
        ("divider_chain", set()),
    ):
        spec = flow.resistor_compare_parameters(_reference(block))
        assert set(spec) == want, block
        for params in spec.values():
            assert params == ["R", "L", "W", "A", "P"]
    # A card that already carries a real value is recognised too; one naming
    # a class this deck does not draw is nobody's to compare.
    assert flow.resistor_compare_parameters("R1 A B W 10 rppd L=1U W=1U\n") == {
        "rppd": ["R", "L", "W", "A", "P"]
    }
    assert flow.resistor_compare_parameters("R1 A B 10 rnet L=1U W=1U\n") == {}


def test_verifier_keeps_repo_relative_gds_paths(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    out = Path("layout/reports/run")
    verifier = flow.Verifier("klt", flow.DEFAULT_DECK, flow.DEFAULT_PDK, None, out)
    gds = out / "pll_divider_chain.gds"
    assert verifier._relativise(str(gds)) == str(gds)
    assert verifier._relativise(str(tmp_path / gds)) == "./pll_divider_chain.gds"


class _InProcessVerifier(flow.Verifier):
    """`Verifier` whose `klt lvs` is the CLI's own in-process `run_lvs` --
    the request-building under test is the flow's real code, and no `klt`
    binary is needed."""

    def _run(self, args):
        from klayout_tools.lvs import run_lvs

        # The CLI runs with the record directory as its cwd; `run_lvs` takes
        # an explicit path instead, so anchor the request the same way.
        report = run_lvs(str(Path(self.out_dir, args[1])))
        return {"returncode": 0, "ok": True, "response": report, "stderr": ""}


def _committed_loop_filter_lvs(reference: str, tmp_path: Path) -> dict:
    """The committed `pll_loop_filter.gds` compared against `reference`,
    through `Verifier.lvs` exactly as the flow runs it."""
    gds = AUTHORITATIVE_RECORD / "pll_loop_filter.gds"
    if not gds.exists():  # pragma: no cover - record is committed
        pytest.skip(f"no committed record at {gds}")
    # `build_block` commits the derived reference beside the request; the
    # request resolves its relative paths against its own directory.
    (tmp_path / "loop_filter.reference.spice").write_text(reference)
    verifier = _InProcessVerifier("klt", flow.DEFAULT_DECK, flow.DEFAULT_PDK, None, tmp_path)
    return verifier.lvs(
        str(gds),
        "pll_loop_filter",
        "loop_filter.reference.spice",
        "lvs.loop_filter.request.json",
        "lvs.loop_filter.json",
        compare_parameters=flow.resistor_compare_parameters(reference),
    )["response"]


def _property_errors(response: dict) -> set[tuple[str, str]]:
    """`{(class, parameter)}` of every `device.property` error."""
    return {
        (m["device"]["class"], m["property"]["name"])
        for m in response["mismatches"]
        if m["category"] == "device.property" and m["severity"] == "error"
    }


def test_committed_loop_filter_lvs_matches_the_derived_reference(tmp_path):
    """The pinned reader's full compare on the committed layout: the derived
    reference pairs every device and every net, with the resistor's whole
    geometry inside the compare rather than disclosed as skipped.

    The full November reference paired 0 of 3 devices and 0 of 4 nets.
    Restoring only its capacitor cards pairs 0 of 3 devices and 1 of 4 nets.
    `klt lvs` extracts through the curated deck without a PDK root.
    """
    response = _committed_loop_filter_lvs(_reference("loop_filter"), tmp_path)
    assert response["status"] == "match"
    assert response["counts"]["devices"] == {"layout": 3, "reference": 3, "matched": 3}
    assert response["counts"]["nets"] == {"layout": 4, "reference": 4, "matched": 4}
    categories = response["category_counts"]
    assert "device.geometry_not_compared" not in categories
    assert "device.parameter_excluded" not in categories
    request = json.loads((tmp_path / "lvs.loop_filter.request.json").read_text())
    assert request["options"]["compare_parameters"] == {
        "rppd": ["R", "L", "W", "A", "P"]
    }


@pytest.mark.parametrize(
    ("label", "edit", "expected"),
    [
        # A materially wrong resistance (1 % off): the compare still reads `r`.
        (
            "resistance",
            ("347641.419141914 rppd", "351000 rppd"),
            {("rppd", "r")},
        ),
        # A wrong resistor width: caught on `w_um` itself, not only on `r`.
        ("width", ("W=0.6U", "W=0.5U"), {("rppd", "w_um")}),
        # A wrong capacitor dimension.
        ("capacitor", ("cap_cmomi W=10U L=10U", "cap_cmomi W=9U L=10U"), {("cap_cmomi", "w_um")}),
    ],
)
def test_committed_loop_filter_lvs_rejects_a_wrong_value_or_dimension(
    tmp_path, label, edit, expected
):
    """Negative controls for the compare the scoping put in place: a wrong
    value or a wrong dimension in the reference is a mismatch naming the
    parameter it differs on."""
    reference = _reference("loop_filter")
    assert edit[0] in reference, label
    response = _committed_loop_filter_lvs(reference.replace(*edit), tmp_path)
    assert response["status"] == "mismatch", label
    assert _property_errors(response) == expected, label


@pytest.mark.parametrize(
    ("label", "edit"),
    [
        ("swapped-capacitor-net", ("XC1 NZ VSS", "XC1 VCTRL VSS")),
        ("resistor-on-the-wrong-net", ("R1 VCTRL NZ", "R1 VSS NZ")),
    ],
)
def test_committed_loop_filter_lvs_rejects_a_connectivity_error(tmp_path, label, edit):
    """No renaming is accepted anywhere in the fix, so a real connectivity
    error must still fail: moving either capacitor or the resistor onto a
    different net leaves the two sides' graphs non-isomorphic."""
    reference = _reference("loop_filter")
    assert edit[0] in reference, label
    response = _committed_loop_filter_lvs(reference.replace(*edit), tmp_path)
    assert response["status"] == "mismatch", label
    assert response["counts"]["devices"]["matched"] < 3, label
    assert any(
        m["category"] in {"device.unmatched", "net.unmatched"} and m["severity"] == "error"
        for m in response["mismatches"]
    ), label


def test_committed_loop_filter_lvs_rejects_the_bare_micron_cap_card(tmp_path):
    """The pre-#646 cap encoding, compared for real: the pinned reader scales
    a bare `W=40` to 40,000,000 um and the compare fails on `w_um`/`l_um`."""
    reference = _reference("loop_filter").replace("W=40U L=40U", "PARAMS: W=40 L=40")
    response = _committed_loop_filter_lvs(reference, tmp_path)
    assert response["status"] == "mismatch"
    assert _property_errors(response) == {("cap_cmomi", "w_um"), ("cap_cmomi", "l_um")}


def test_committed_loop_filter_lvs_pairs_one_net_with_both_bare_micron_caps(tmp_path):
    """Revert both capacitor cards while keeping the corrected resistor."""
    reference = _reference("loop_filter")
    for dimension in (40, 10):
        suffixed = f"cap_cmomi W={dimension}U L={dimension}U"
        assert suffixed in reference
        reference = reference.replace(
            suffixed, f"cap_cmomi PARAMS: W={dimension} L={dimension}"
        )
    response = _committed_loop_filter_lvs(reference, tmp_path)
    assert response["status"] == "mismatch"
    assert response["counts"]["devices"] == {"layout": 3, "reference": 3, "matched": 0}
    assert response["counts"]["nets"] == {"layout": 4, "reference": 4, "matched": 1}


# --- Routing ----------------------------------------------------------------


def test_every_mos_terminal_including_the_gate_is_routable():
    """A gate with no Metal1 landing has nowhere for a Via1 to drop, which is
    why `draw_hv_mos` grew a gate pad for issue #29."""
    builder = dev.Builder()
    group = _group("mos_array", count=3, flavor="nfet", w_um=2.0, l_um=0.5)
    geometry = flow.draw_mos_group(builder, group)
    assert set(geometry["terminals"]) == {
        f"U{i}_{t}" for i in range(3) for t in ("S", "G", "D")
    }
    assert geometry["tie_point"]


def test_narrow_mos_terminals_are_contacted_and_reach_their_riser_columns():
    """Issue #136: `lock_detector`'s `w=0.25u` XMPD is narrower than one
    contact row (`Cnt_a + 2*Cnt_c` = 0.30 um), and the source/drain riser
    columns sit 0.45/1.05 um from the active edge. Before the fix the device
    drew no source/drain contact and both Via1s landed on no Metal1 -- DRC
    clean, both diffusion terminals open. Every source/drain/gate Via1 landing
    must now sit inside a Metal1 shape that carries a contact, and the
    substrate tap must carry one too."""
    builder = dev.Builder()
    group = _group("mos_array", count=1, flavor="nfet", w_um=0.25, l_um=16.0)
    geometry = flow.draw_mos_group(builder, group)
    cell = builder.layout.cell("g")
    layout = builder.layout

    def region(layer):
        return kdb.Region(cell.begin_shapes_rec(layout.layer(*layer)))

    metal1 = region(dev.L_METAL1).merged()
    cont = region(dev.L_CONT)
    activ = region(dev.L_ACTIV).merged()
    gatpoly = region(dev.L_GATPOLY).merged()
    half = dev.VIA1_SIZE_UM / 2 + dev.M1_ENC_VIA1_UM

    def u(value):
        return int(round(value / layout.dbu))

    for port in ("U0_S", "U0_D", "U0_G"):
        x, y = geometry["terminals"][port]
        via = kdb.Region(kdb.Box(u(x - half), u(y - half), u(x + half), u(y + half)))
        landing = metal1.interacting(via)
        assert not (via - landing), f"{port}: Via1 landing not inside Metal1"
        contacts = cont.interacting(landing)
        assert contacts.count() >= 1, f"{port}: Metal1 pad carries no contact"
        lower = gatpoly if port == "U0_G" else activ
        assert not (contacts - lower), f"{port}: contact not on its diffusion/poly"
    # Source and drain land on two different Metal1 shapes.
    s_x, s_y = geometry["terminals"]["U0_S"]
    d_x, d_y = geometry["terminals"]["U0_D"]
    s_pad = metal1.interacting(kdb.Region(kdb.Box(u(s_x), u(s_y), u(s_x) + 1, u(s_y) + 1)))
    d_pad = metal1.interacting(kdb.Region(kdb.Box(u(d_x), u(d_y), u(d_x) + 1, u(d_y) + 1)))
    assert not (s_pad & d_pad)
    # The tap strip under a narrow group still holds a contact.
    tap = geometry["tap"]["tap_active"]
    tap_region = kdb.Region(kdb.Box(*(u(v) for v in tap)))
    assert cont.interacting(tap_region).count() >= 1
    # The gate width the extractor measures is still the schematic's own w.
    channel = (activ & gatpoly).bbox()
    assert channel.width() * layout.dbu == pytest.approx(0.25)


def test_wide_mos_footprint_is_unchanged_by_the_narrow_device_fix():
    """The #136 dog-bone/tab path must be a no-op at or above 1.2 um: one
    `Activ` box per device and source/drain pads exactly the active width."""
    builder = dev.Builder()
    builder.open_cell("t")
    drawn = dev.draw_hv_mos(
        builder,
        "nfet",
        0.0,
        0.0,
        2.0,
        0.5,
        source_reach_um=flow.SOURCE_RISER_DX_UM + dev.ROUTE_W_UM / 2,
        drain_reach_um=flow.DRAIN_RISER_DX_UM + dev.ROUTE_W_UM / 2,
    )
    assert drawn["active"] == (0.0, 0.0, 2.0, 0.5 + 2 * dev.SD_EXT_UM)
    assert drawn["source_pad"][0] == 0.0 and drawn["source_pad"][2] == 2.0
    assert drawn["drain_pad"][0] == 0.0 and drawn["drain_pad"][2] == 2.0
    assert builder.cell.shapes(builder.layout.layer(*dev.L_ACTIV)).size() == 1


def test_riser_columns_are_pitch_apart_within_and_across_unit_devices():
    """The router's whole no-short claim rests on this: no two terminals of
    different nets may share (or crowd) a Metal2 riser column."""
    builder = dev.Builder()
    group = _group("mos_array", count=4, flavor="nfet", w_um=2.0, l_um=0.5)
    geometry = flow.draw_mos_group(builder, group)
    columns = sorted(x for x, _y in geometry["terminals"].values())
    columns.append(geometry["tie_point"][0])
    columns.sort()
    gaps = [b - a for a, b in zip(columns, columns[1:])]
    assert min(gaps) >= dev.ROUTE_PITCH_UM - 1e-9


def test_stacked_resistor_bars_do_not_share_a_riser_column():
    """Two bars stacked in y at the same x would put two different nets'
    end pads in one column; `RES_STAGGER_UM` is what separates them."""
    builder = dev.Builder()
    group = _group("res_array", count=3, flavor="rppd", width_um=1.0, length_um=30.0)
    geometry = flow.draw_res_group(builder, group)
    columns = sorted(x for x, _y in geometry["terminals"].values())
    gaps = [b - a for a, b in zip(columns, columns[1:])]
    assert min(gaps) >= dev.ROUTE_PITCH_UM - 1e-9


def test_check_riser_columns_rejects_a_shared_column():
    """The invariant is enforced, not merely intended: two different nets in
    one column is a fatal error, never a quietly-dropped net."""
    terminals = [
        route.Terminal(net="A", x_um=1.0, y_um=0.0, label="g.U0_D"),
        route.Terminal(net="B", x_um=1.05, y_um=0.0, label="g.U1_D"),
    ]
    with pytest.raises(route.RouteError):
        route.check_riser_columns(terminals)
    # ...but two terminals of the *same* net may share one, since merging them
    # is exactly what the net wants.
    same = [
        route.Terminal(net="A", x_um=1.0, y_um=0.0, label="g.U0_D"),
        route.Terminal(net="A", x_um=1.05, y_um=0.0, label="g.U1_D"),
    ]
    route.check_riser_columns(same)


def test_route_wire_width_can_actually_carry_a_via2():
    """`ROUTE_W_UM` is set by the via enclosure rule, not by the metal width
    floor -- a wire at `metal2.width.1` (0.20 um) cannot hold a Via2."""
    assert dev.ROUTE_W_UM >= dev.VIA2_SIZE_UM + 2 * dev.M2_ENC_VIA2_UM
    assert dev.ROUTE_PITCH_UM >= dev.ROUTE_W_UM + max(dev.M2_SPACE_UM, dev.M3_SPACE_UM)


def test_routed_nets_come_from_the_plans_own_port_map(cmos5l_plan):
    """No net in the routed layout is typed in: every one is a net the
    schematic-derived plan already names for that block."""
    block = next(b for b in cmos5l_plan["blocks"] if b["name"] == "cp")
    builder = dev.Builder()
    groups, geometries = [], {}
    for group in block["groups"]:
        if group.get("generator") is None:
            continue
        geometries[group["id"]] = flow.draw_mos_group(builder, group)
        groups.append(group)
    sizes = [(g["id"], *flow.group_size_um(g)) for g in groups]
    origins = flow.single_row_pack(sizes, flow.GROUP_SPACING_UM)
    terminals, notes = flow.collect_terminals(groups, geometries, origins)
    assert not notes  # cp is MOS-only: no resistor bulk to leave unrouted

    planned = {
        net
        for group in block["groups"]
        for member in group["members"]
        for net in member["ports"].values()
    }
    assert {t.net for t in terminals} == planned
    route.check_riser_columns(terminals)


def test_single_row_pack_never_stacks_two_groups_in_y():
    """A shelf pack would put a lower group's risers underneath an upper
    group; the router's straight-up-to-the-channel scheme cannot do that."""
    origins = flow.single_row_pack(
        [("a", 10.0, 4.0), ("b", 20.0, 9.0), ("c", 5.0, 2.0)], 6.0
    )
    assert [o["y"] for o in origins.values()] == [0.0, 0.0, 0.0]
    assert origins["b"]["x"] == pytest.approx(16.0)
    assert origins["c"]["x"] == pytest.approx(42.0)


# --- Generator-vs-local footprint probe helpers (issue #35) ----------------
#
# `cmos5l_probes.py` since issue #372. The probes themselves run `klt` and are
# recorded as evidence, not simulated here (same split as everywhere else in
# this file). What *is* unit-testable is the two pure reducers the probe's
# verdict is computed from -- if either is wrong, the record would report a
# compatible footprint that is not one.


def test_port_column_pitch_finds_the_tightest_pair_not_the_average():
    """The riser-column invariant is decided by the *closest* two columns."""
    ports = [
        {"name": "U0_S", "x_um": 0.21},
        {"name": "U0_G", "x_um": 0.67},
        {"name": "U0_D", "x_um": 1.13},
        {"name": "U1_S", "x_um": 10.0},
    ]
    assert probes._port_column_pitch(ports) == pytest.approx(0.46)


def test_port_column_pitch_ignores_terminals_sharing_one_column():
    """Two ports at the same x are one column, not a zero-width gap: a shared
    column is `check_riser_columns`'s own fatal error, and reporting 0.0 here
    would conflate "too tight" with "identical"."""
    ports = [
        {"name": "R0_A", "x_um": 0.21},
        {"name": "R0_B", "x_um": 0.21},
        {"name": "R1_A", "x_um": 1.11},
    ]
    assert probes._port_column_pitch(ports) == pytest.approx(0.90)
    assert probes._port_column_pitch([{"name": "P", "x_um": 1.0}]) is None


def test_extracted_models_reads_the_pdk_binding_not_the_deck_class(tmp_path):
    """`sg13_hv_*` vs `sg13_lv_*` is the whole generator-vs-local question on
    the MOS side, and it appears only on the emitted `X` cards -- the JSON
    response reports the deck class (`nfet`/`pfet`) for both."""
    (tmp_path / "probe.extracted.spice").write_text(
        "* extracted by klt extract --deck sg13cmos5l\n"
        ".SUBCKT probe vsubs\n"
        "X$1 \\$3 \\$1 \\$4 vsubs sg13_hv_nmos L=0.5U W=2U\n"
        "X$2 \\$5 \\$2 \\$6 vsubs sg13_hv_nmos L=0.5U W=2U\n"
        ".ENDS probe\n"
    )
    assert probes._extracted_models(tmp_path, "probe") == ["sg13_hv_nmos"]
    assert probes._extracted_models(tmp_path, "absent") == []


# --- Locality floorplan pass (issue #101) -----------------------------------
#
# `pll_vco` is composed through a net-affinity floorplan pass before the
# per-net-track router draws it: the group order, the member->unit assignment
# inside every group cell, and the Metal3 track order are chosen to shorten
# the nets the ring topology makes local (ring1..ring5, the per-stage nh/nt
# nets), instead of the type-sorted left-to-right row the other five blocks
# keep.  The three correctness invariants that matter are unit-tested here:
#
# * the pass never invents or drops connectivity -- every group keeps exactly
#   its own members, every member keeps exactly its own nets, and the multiset
#   of per-net pin counts over the whole block is unchanged;
# * the predicted wire length the pass optimises is the *router's* arithmetic
#   (the same collect_terminals -> span + riser sum `route()` draws), so the
#   number the record reports as "predicted" cannot drift from the drawn one;
# * the pass is deterministic -- the same plan, groups and geometries produce
#   the same floorplan and the same track order on every run.


@pytest.fixture(scope="module")
def vco_composed(cmos5l_plan):
    """The plan's vco block with every drawable group drawn once (geometry
    exactly as `build_block` gets it), for floorplan tests to reuse.

    `main()` runs `promote_local_mom_caps` over the plan before it builds any
    block, so the fixture does too -- on a deep copy, because the shared
    `cmos5l_plan` fixture is what the planner-side tests assert the *unpromoted*
    state on. Without it the vco block's `XCDECAP` `cap_cmomi` group still
    carries `generator=None` and would be dispatched to `draw_res_group`,
    which is neither what `build_block` does nor something the capacitor's
    params dict can satisfy.
    """
    plan = copy.deepcopy(cmos5l_plan)
    flow.promote_local_mom_caps(plan)
    block = next(b for b in plan["blocks"] if b["name"] == "vco")
    builder = dev.Builder()
    groups, geometries = [], {}
    for group in block["groups"]:
        # Same gate `build_block` applies.
        if group.get("generator") is None:
            continue
        if group["kind"] == "mos_array":
            geometries[group["id"]] = flow.draw_mos_group(builder, group)
        elif group["kind"] == "capacitor":
            geometries[group["id"]] = flow.draw_cap_group(builder, group)
        else:
            geometries[group["id"]] = flow.draw_res_group(builder, group)
        groups.append(group)
    sizes = [(g["id"], *flow.group_size_um(g)) for g in groups]
    return block, builder, groups, geometries, sizes


def test_floorplan_strategies_are_opted_in_per_block():
    """Each floorplan pass is opted in per block name: `vco` (issue #759)
    takes the declared-row pass, `divider_chain` (issue #519) the cell-locality
    pass, and every other block keeps the single-row composition its
    committed record and PEX evidence were produced from."""
    assert flow.FLOORPLAN_STRATEGIES == {
        "vco": "fixed_row",
        "divider_chain": "cell_locality",
    }
    assert flow.DEFAULT_FLOORPLAN_STRATEGY == "single_row"
    # every cell-locality block states its priorities
    assert set(flow.CELL_WEIGHTS) == set(flow.NET_WEIGHT_OVERRIDES) == {
        name for name, strategy in flow.FLOORPLAN_STRATEGIES.items()
        if strategy == "cell_locality"
    }


def test_locality_floorplan_shortens_vco_wire_and_keeps_connectivity(
    vco_composed,
):
    """The pass must measurably reduce total routed wire vs the single_row
    order of the same drawn groups -- including on `ring1`, the net issue
    #101 names -- while conserving every net and pin."""
    block, builder, groups, geometries, sizes = vco_composed
    result = cmos5l_floorplan.locality_floorplan(
        groups,
        geometries,
        sizes,
        flow.GROUP_SPACING_UM,
        collect=flow.collect_terminals,
    )
    assert result["wire_length_um"] < result["baseline_wire_length_um"]
    # Connectivity conservation: same groups, same members per group, same
    # per-net pin multiset over the whole block.
    assert {g["id"] for g in result["ordered_groups"]} == {g["id"] for g in groups}
    for placed in result["ordered_groups"]:
        source = next(g for g in groups if g["id"] == placed["id"])
        assert [m["device"] for m in placed["members"]] == [
            m["device"] for m in source["members"]
        ] or sorted(m["device"] for m in placed["members"]) == sorted(
            m["device"] for m in source["members"]
        )
        # a member keeps its own nets; only the unit slot it occupies moves
        assert sorted(
            tuple(sorted(m["ports"].values())) for m in placed["members"]
        ) == sorted(tuple(sorted(m["ports"].values())) for m in source["members"])

    def pin_counts(ordered, origins):
        terminals, _notes = flow.collect_terminals(
            ordered, geometries, origins
        )
        counts: dict[str, int] = {}
        for terminal in terminals:
            counts[terminal.net] = counts.get(terminal.net, 0) + 1
        return counts

    sizes_ordered = [
        (g["id"], *flow.group_size_um(g)) for g in result["ordered_groups"]
    ]
    assert pin_counts(
        result["ordered_groups"], flow.single_row_pack(sizes_ordered, flow.GROUP_SPACING_UM)
    ) == pin_counts(groups, flow.single_row_pack(sizes, flow.GROUP_SPACING_UM))
    # ring1 -- the net the issue asks to see improve -- must be shorter.
    per_net = dict(result["per_net_wire_length_um"])
    assert per_net["ring1"] < result["baseline_per_net_wire_length_um"]["ring1"]


def test_locality_floorplan_prediction_matches_the_router(vco_composed):
    """The number the pass reports must be the number `route()` draws: same
    terminals, same track order, same span+riser arithmetic -- so the
    record's "predicted" and "drawn" wire lengths can never drift apart."""
    block, builder, groups, geometries, sizes = vco_composed
    result = cmos5l_floorplan.locality_floorplan(
        groups,
        geometries,
        sizes,
        flow.GROUP_SPACING_UM,
        collect=flow.collect_terminals,
    )
    # compose into the fixture's own builder: the group cells that the
    # floorplan order instantiates already live in that layout.
    cell = builder.open_cell("pll_vco_floorplan_probe")
    origins = flow.single_row_pack(
        [(g["id"], *flow.group_size_um(g)) for g in result["ordered_groups"]],
        flow.GROUP_SPACING_UM,
    )
    for placed in result["ordered_groups"]:
        builder.instantiate(
            cell, builder.layout.cell(placed["id"]), origins[placed["id"]]["x"], 0.0
        )
    terminals, _notes = flow.collect_terminals(
        result["ordered_groups"], geometries, origins
    )
    channel_y0 = max(h for _id, _w, h in sizes) + route.CHANNEL_GAP_UM
    drawn = route.route(
        builder, cell, terminals, channel_y0, track_order=result["track_order"]
    )
    assert drawn.wire_length_um == pytest.approx(
        result["wire_length_um"], abs=1e-6
    )

    # And the same for the baseline: composing the identity (single-row,
    # by-name tracks) order of the same groups with no track_order argument
    # -- the pre-#101 flow, live -- must reproduce the pass's
    # baseline_wire_length_um, so the reported baseline is the router's own
    # output rather than a parallel arithmetic that can drift.
    legacy_cell = builder.open_cell("pll_vco_single_row_probe")
    legacy_origins = flow.single_row_pack(
        [(g["id"], *flow.group_size_um(g)) for g in groups], flow.GROUP_SPACING_UM
    )
    for group in groups:
        builder.instantiate(
            legacy_cell,
            builder.layout.cell(group["id"]),
            legacy_origins[group["id"]]["x"],
            0.0,
        )
    legacy_terminals, _legacy_notes = flow.collect_terminals(
        groups, geometries, legacy_origins
    )
    legacy_drawn = route.route(
        builder, legacy_cell, legacy_terminals, channel_y0
    )
    assert legacy_drawn.wire_length_um == pytest.approx(
        result["baseline_wire_length_um"], abs=1e-6
    )


def test_locality_floorplan_track_order_puts_widest_net_lowest(vco_composed):
    """Tracks are assigned by descending drawn-pin count (the rearrangement
    optimum for one-riser-per-pin channel routing), so the supply rails ride
    the lowest -- shortest-riser -- tracks."""
    block, builder, groups, geometries, sizes = vco_composed
    result = cmos5l_floorplan.locality_floorplan(
        groups,
        geometries,
        sizes,
        flow.GROUP_SPACING_UM,
        collect=flow.collect_terminals,
    )
    ordered = list(result["track_order"])
    assert ordered.index("GND_VCO") == 0
    assert ordered.index("VDD_VCO") == 1
    # descending pin count, name as the deterministic tie-break
    counts = result["per_net_pin_count"]
    pairs = [(-counts[n], n) for n in ordered]
    assert pairs == sorted(pairs)


def test_locality_floorplan_is_deterministic(vco_composed):
    """Same plan, same groups, same geometries: byte-identical floorplan."""
    block, builder, groups, geometries, sizes = vco_composed
    one = cmos5l_floorplan.locality_floorplan(
        groups, geometries, sizes, flow.GROUP_SPACING_UM,
        collect=flow.collect_terminals,
    )
    two = cmos5l_floorplan.locality_floorplan(
        groups, geometries, sizes, flow.GROUP_SPACING_UM,
        collect=flow.collect_terminals,
    )
    assert one["group_order"] == two["group_order"]
    assert one["track_order"] == two["track_order"]
    assert one["wire_length_um"] == two["wire_length_um"]
    assert one["member_slots"] == two["member_slots"]


def test_locality_floorplan_never_worsens_a_single_group_block(vco_composed):
    """On a block of one group the pass has no choices to make: it must
    return the identity order, the identity member assignment and the
    by-name track order's own cost, never a worse arrangement."""
    block, builder, groups, geometries, sizes = vco_composed
    only = groups[:1]
    result = cmos5l_floorplan.locality_floorplan(
        only,
        {groups[0]["id"]: geometries[groups[0]["id"]]},
        sizes[:1],
        flow.GROUP_SPACING_UM,
        collect=flow.collect_terminals,
    )
    assert result["group_order"] == [groups[0]["id"]]
    assert result["member_slots"][groups[0]["id"]] == [
        m["device"] for m in groups[0]["members"]
    ]
    assert result["wire_length_um"] <= result["baseline_wire_length_um"]


# --- Declared row floorplan and off-row capacitor (issue #759) ---------------


@pytest.fixture
def vco_row(cmos5l_plan):
    """The drawn `vco` row groups after the per-cell split `main` applies."""
    plan = copy.deepcopy(cmos5l_plan)
    flow.promote_local_mom_caps(plan)
    block = next(b for b in plan["blocks"] if b["name"] == "vco")
    cmos5l_floorplan.split_block_groups_by_cell(block, None)
    builder = dev.Builder()
    row, geometries = [], {}
    for group in block["groups"]:
        if group.get("generator") is None or group["kind"] == "capacitor":
            continue
        draw = flow.draw_mos_group if group["kind"] == "mos_array" else flow.draw_res_group
        geometries[group["id"]] = draw(builder, group)
        row.append(group)
    sizes = [(g["id"], *flow.group_size_um(g)) for g in row]
    return row, geometries, sizes


def _fixed_row(vco_row, order):
    row, geometries, sizes = vco_row
    return cmos5l_floorplan.fixed_row_floorplan(
        row, geometries, sizes, 1.0, flow.collect_terminals, order, flow.vco_net_weight
    )


def test_fixed_row_places_the_declared_order_and_keeps_connectivity(vco_row):
    row, _geometries, _sizes = vco_row
    order = flow.FIXED_ROW_ORDERS["vco"]
    result = _fixed_row(vco_row, order)
    assert result["group_order"] == list(order)
    assert [g["id"] for g in result["ordered_groups"]] == list(order)
    assert result["track_order"][0].startswith("ring")
    # The row is ordered for the ring nets, not for total wire.
    ring = [f"ring{i}" for i in range(1, 6)]
    assert sum(result["per_net_wire_length_um"][n] for n in ring) < sum(
        result["baseline_per_net_wire_length_um"][n] for n in ring
    )
    for placed in result["ordered_groups"]:
        assert placed is next(g for g in row if g["id"] == placed["id"])


def test_vco_row_keeps_the_ring_core_contiguous():
    """The five switching pairs abut, stage by stage, in ring order."""
    order = flow.FIXED_ROW_ORDERS["vco"]
    start = order.index("vco_nfet_w2_l0p28_XS1")
    assert list(order[start : start + 10]) == [
        name.format(i)
        for i in range(1, 6)
        for name in ("vco_nfet_w2_l0p28_XS{}", "vco_pfet_w5_l0p28_XS{}")
    ]
    assert len(order) == len(set(order))


@pytest.mark.parametrize("edit", [lambda o: o[1:], lambda o: o + o[:1]])
def test_fixed_row_rejects_an_order_that_misses_or_repeats_a_group(vco_row, edit):
    with pytest.raises(route.RouteError, match="does not name every group"):
        _fixed_row(vco_row, edit(list(flow.FIXED_ROW_ORDERS["vco"])))


def test_off_row_capacitor_sits_above_the_channel_on_clear_columns(vco_composed):
    _block, _builder, groups, geometries, sizes = vco_composed
    row = [g for g in groups if g["kind"] != "capacitor"]
    caps = [g for g in groups if g["kind"] == "capacitor"]
    assert [g["id"] for g in caps] == ["vco_XCDECAP"]
    origins = flow.single_row_pack(
        [(g["id"], *flow.group_size_um(g)) for g in row], 1.0
    )
    terminals, _ = flow.collect_terminals(row, geometries, origins)
    channel_y0, tracks = 7.4, len({t.net for t in terminals})
    origins.update(
        flow.place_above_channel(caps, geometries, terminals, channel_y0, 1.0)
    )
    cap_terminals, _ = flow.collect_terminals(caps, geometries, origins)
    assert {t.net for t in cap_terminals} == {"VDD_VCO", "GND_VCO"}
    top_track = channel_y0 + (tracks - 1) * dev.ROUTE_PITCH_UM
    assert origins["vco_XCDECAP"]["y"] > top_track
    route.check_riser_columns(terminals + cap_terminals)


def test_off_row_groups_use_block_spacing(vco_composed):
    _block, _builder, groups, geometries, _sizes = vco_composed
    cap, = [g for g in groups if g["kind"] == "capacitor"]
    other = dict(cap, id="second_cap")
    geometries = {**geometries, other["id"]: geometries[cap["id"]]}
    row = [
        route.Terminal("VDD_VCO", -2.0, 0.0, "supply"),
        route.Terminal("GND_VCO", -1.0, 0.0, "ground"),
    ]
    spacing = 1.0
    origins = flow.place_above_channel([cap, other], geometries, row, 7.4, spacing)
    gap = origins[other["id"]]["x"] - origins[cap["id"]]["x"] - flow.group_size_um(cap)[0]
    assert gap == pytest.approx(spacing)


def test_off_row_net_requires_a_row_track(vco_composed):
    _block, _builder, groups, geometries, _sizes = vco_composed
    caps = [g for g in groups if g["kind"] == "capacitor"]
    row = [route.Terminal("VDD_VCO", 0.0, 0.0, "supply")]
    with pytest.raises(route.RouteError, match="vco_XCDECAP: off-row nets have no row track: .*GND_VCO"):
        flow.place_above_channel(caps, geometries, row, 7.4, 1.0)


def _draw_nominal_pex_input(name, tmp_path, monkeypatch):
    assert flow.main(["--block", name, "--out-dir", str(tmp_path), "--plan-only"]) == 0
    block, = json.loads((tmp_path / "plan.json").read_text())["blocks"]
    verifier = flow.Verifier("klt", flow.DEFAULT_DECK, flow.DEFAULT_PDK, None, tmp_path)
    # Only the external checks are stubbed. The real router draws the GDS.
    monkeypatch.setattr(verifier, "_run", lambda args: {"ok": False, "response": {}})
    result = flow.build_block(block, verifier, tmp_path, CMOS5L_NETLIST_DIR)
    compose = json.loads((tmp_path / f"compose.{name}.json").read_text())
    assert compose == result["compose"]
    # A passing PEX report and manifest pin can agree on a superseded GDS.
    # Bind the measurement to the bytes the default generator draws.
    report = REPO_ROOT / "sim/sg13cmos5l-klt-pex-signoff/reports" / f"pex.{name}.json"
    measured_input = json.loads(report.read_text())["provenance"]["input"]["content_hash"]
    gds = (tmp_path / compose["gds"]).read_bytes()
    assert measured_input == "sha256:" + hashlib.sha256(gds).hexdigest()
    return compose


def test_compact_divider_draws_the_measured_gds(tmp_path, monkeypatch):
    compose = _draw_nominal_pex_input("divider_chain", tmp_path, monkeypatch)
    assert compose["spacing_um"] == 1.0


def test_split_vco_floorplan_predicts_the_full_route(tmp_path, monkeypatch):
    """Exercise the production split, declared row and off-row placement."""
    compose = _draw_nominal_pex_input("vco", tmp_path, monkeypatch)
    floorplan, routing = compose["floorplan"], compose["routing"]
    assert floorplan["group_order"] == list(flow.FIXED_ROW_ORDERS["vco"])
    assert floorplan["wire_length_um"] == routing["wire_length_um"] == 5553.87
    assert sum(floorplan["per_net_pin_count"].values()) == compose["terminal_count"] == 159
    assert floorplan["per_net_pin_count"] == {
        net["net"]: net["pin_count"] for net in routing["nets"]
    }
    assert floorplan["per_net_wire_length_um"] == {
        net["net"]: net["route_length_um"] for net in routing["nets"]
    }


# --- Cell-locality floorplan pass (issue #519) --------------------------------
#
# `divider_chain` is the block whose extracted netlist stopped toggling at
# 640 MHz because every net that joins an NMOS and a PMOS spanned the two
# type-sorted group cells (RECORD-006). The cell-locality pass splits each
# type group per schematic cell, searches the member->slot and group orders
# under a weighted span objective, and orders the tracks by cell rank. The
# invariants unit-tested here:
#
# * the split invents and drops nothing -- same devices, same nets per
#   member, same per-net pin multiset -- and keeps the netlist's cell order;
# * the reported wire length is the router's arithmetic for the returned
#   order and track order (the span model is checked against `collect`);
# * the fast cell's nets ride lower tracks than the slow cells' nets;
# * the pass is deterministic and never worse than its own seed order.


@pytest.fixture(scope="module")
def sized_divider():
    """The DR-017/018 schematic implemented by the GDS pending the #735 redraw."""
    snapshot = (REPO_ROOT / "sim" / "sg13cmos5l-divider-max-frequency" / "netlist-snapshots"
                / "divider_chain_swallow_sized.spice")
    devices = pll_layout.flatten_block(pll_layout.read_cards(snapshot.read_text()), "divider_chain")
    return pll_layout.plan_block("divider_chain", devices)


@pytest.fixture(scope="module")
def sized_divider_split(sized_divider):
    return _draw_split_divider(sized_divider)


@pytest.fixture(scope="module")
def divider_split(cmos5l_plan):
    block = next(b for b in cmos5l_plan["blocks"] if b["name"] == "divider_chain")
    return _draw_split_divider(block)


def _draw_split_divider(plan_block):
    block = copy.deepcopy(plan_block)
    lineage = cmos5l_floorplan.split_block_groups_by_cell(
        block, flow.CELL_GROUP_MAX_DEVICES
    )
    builder = dev.Builder()
    groups, geometries = [], {}
    for group in block["groups"]:
        geometries[group["id"]] = flow.draw_mos_group(builder, group)
        groups.append(group)
    sizes = [(g["id"], *flow.group_size_um(g)) for g in groups]
    return block, builder, groups, geometries, sizes, lineage


def _cell_floorplan(groups, geometries, sizes, **overrides):
    kwargs = dict(
        cell_weights=flow.CELL_WEIGHTS["divider_chain"],
        net_weight_overrides=flow.NET_WEIGHT_OVERRIDES["divider_chain"],
        iterations=20000,
    )
    kwargs.update(overrides)
    return cmos5l_floorplan.cell_locality_floorplan(
        groups,
        geometries,
        sizes,
        flow.GROUP_SPACING_UM,
        collect=flow.collect_terminals,
        **kwargs,
    )


def test_split_by_cell_conserves_devices_nets_and_pin_counts(sized_divider_split, sized_divider):
    """Two type groups become one placement group per schematic cell: every
    device, every member's nets and every net's pin count survive, each
    placement group holds exactly one cell's devices, and the cells keep
    their netlist order."""
    block, builder, groups, geometries, sizes, lineage = sized_divider_split
    # 7 cells; the six divider cells cut into four sub-block chunks each
    # (RECORD-008: the logic, `XDFFQ`, `XN2` with `XI2`, `XDFFM`) and the
    # retime flip-flop, eleven sub-blocks of one device, into two. The first
    # stage's 1.25x width variants (issue #519, DR-017 and DR-018) are
    # instantiated by XD0 alone, twelve devices per flavour, cut on the
    # cell's shared boundaries into the same four chunks, each carrying
    # their cell.
    assert {k: len(v) for k, v in lineage.items()} == {
        "divider_chain_nfet_w2_l0p5": 26,
        "divider_chain_nfet_w2p5_l0p5": 4,
        "divider_chain_pfet_w5_l0p5": 26,
        "divider_chain_pfet_w6p25_l0p5": 4,
    }
    assert sum(g["count"] for g in groups) == block["device_count"] == 394
    for group in groups:
        cells = {m["device"].split(".")[0] for m in group["members"]}
        assert cells == {group["cell"]}
        assert group["id"] in lineage[group["split_of"]]
        # a chunk is named for its cell and index
        assert group["id"] == group["split_of"] or group["id"].startswith(
            f"{group['split_of']}_{group['cell']}"
        )
        assert group["count"] == group["expected"]["count"] == len(group["members"])
        assert [m["unit"] for m in group["members"]] == list(range(group["count"]))
        # ports are keyed by the slot the member now occupies
        for member in group["members"]:
            assert set(member["ports"]) == {
                f"U{member['unit']}_{suffix}" for suffix in ("D", "G", "S", "B")
            }
    plan_pins = sorted(
        net
        for g in sized_divider["groups"]
        for m in g["members"]
        for net in m["ports"].values()
    )
    split_pins = sorted(
        net for g in groups for m in g["members"] for net in m["ports"].values()
    )
    assert plan_pins == split_pins
    assert cmos5l_floorplan.cell_order(groups) == [
        "XD0", "XD1", "XD2", "XD3", "XD4", "XD5", "XFRT",
    ]


def test_split_chunks_keep_every_sub_block_whole_and_matched_across_flavours(
    sized_divider_split,
):
    """A sub-block is never cut, and the n- and the p-group of a chunk hold
    the same sub-blocks: `XDFFQ`'s latch and gate NMOS and PMOS land in the
    same chunk index, and the first stage's 1.25x devices (issue #519, DR-017
    and DR-018: a width variant only XD0 instantiates) in four matched pairs
    of their own, each cut on the same sub-blocks as the unit-width pair of
    its index, so the flip-flop's and the swallow path's nodes stay inside
    one group pair each."""
    block, builder, groups, geometries, sizes, lineage = sized_divider_split
    by_chunk = {}
    for group in groups:
        chunk = group["id"][len(group["split_of"]) + 1 :]
        # a chunk is a run of whole sub-blocks, never more than the cap
        # unless a single sub-block is larger than it
        subblocks = Counter(m["device"].split(".")[1] for m in group["members"])
        assert group["count"] <= flow.CELL_GROUP_MAX_DEVICES or (
            len(subblocks) == 1 and group["count"] == max(subblocks.values())
        )
        # the n- and the p-group of a chunk: same cell, same index, same
        # width variant or both unit-width
        variant = "sized" if ("w2p5" in group["id"] or "w6p25" in group["id"]) else "unit"
        by_chunk.setdefault((group["cell"], variant, chunk), []).append(
            (group["id"], frozenset(subblocks))
        )
    for chunks in by_chunk.values():
        assert len(chunks) == 2 and chunks[0][1] == chunks[1][1]
        assert {c[0].split("_")[2] for c in chunks} == {"nfet", "pfet"}
    # the first stage's unit-width devices: `XN3`'s P branch with `XNOR`'s
    # t1 branch, `XDFFQ`'s gates and latch inverters, `XN2`'s P branch and
    # the MODOUT flop's latch inverters
    expected = {
        "XD0_0": ({"XN3", "XNOR"}, 2),
        "XD0_1": ({"XDFFQ"}, 8),
        "XD0_2": ({"XN2"}, 1),
        "XD0_3": ({"XDFFM"}, 8),
    }
    for suffix, (subblocks, count) in expected.items():
        chunk = next(
            g
            for g in groups
            if g["id"].endswith(suffix) and "w2_l0p5" in g["id"]
        )
        assert {m["device"].split(".")[1] for m in chunk["members"]} == subblocks
        assert chunk["count"] == count
    # its 1.25x devices per flavour, on the same boundaries: the swallow
    # term with the toggle flop's sized branches, the toggle flop's alone,
    # Q's launch into the MODOUT flop, and the MODOUT flop's alone
    sized = [g for g in groups if ("w2p5" in g["id"] or "w6p25" in g["id"]) and "XD0" in g["id"]]
    assert len(sized) == 8
    sized_expected = {
        "XD0_0": ({"XN3", "XI1", "XNOR"}, 4),
        "XD0_1": ({"XDFFQ"}, 3),
        "XD0_2": ({"XN2", "XI2"}, 2),
        "XD0_3": ({"XDFFM"}, 3),
    }
    for group in sized:
        assert group["split_of"] in (
            "divider_chain_nfet_w2p5_l0p5",
            "divider_chain_pfet_w6p25_l0p5",
        )
        assert group["cell"] == "XD0"
        suffix = group["id"][-len("XD0_0") :]
        subblocks, count = sized_expected[suffix]
        assert {m["device"].split(".")[1] for m in group["members"]} == subblocks
        assert group["count"] == count
        assert group["params"]["w_um"] == (2.5 if "w2p5" in group["id"] else 6.25)
        # the piece of this index widens devices of the unit-width piece's
        # sub-blocks, and of the inverters that sit between them
        unit = next(
            g for g in groups
            if g["id"].endswith(suffix) and "w2_l0p5" in g["id"]
        )
        unit_subblocks = {m["device"].split(".")[1] for m in unit["members"]}
        assert unit_subblocks <= subblocks
        assert group["chunk"] == unit["chunk"]
    # every one of XDFFQ's 22 devices is in its chunk or in a sized chunk
    xdffq = Counter(
        m["device"]
        for g in groups
        if g["cell"] == "XD0"
        for m in g["members"]
        if m["device"].split(".")[1] == "XDFFQ"
    )
    assert sum(xdffq.values()) == 22 and len(xdffq) == 22
    # and exactly the twenty-four devices DR-017 and DR-018 widen
    widened = sorted(
        m["device"] for g in sized if "nfet" in g["id"] for m in g["members"]
    )
    assert widened == sorted(
        f"XD0.{path}.{leaf}"
        for path, leaf in (
            ("XDFFQ.XICLK", "XMN"), ("XDFFQ.XICKBB", "XMN"), ("XDFFQ.XBQ", "XMN"),
            ("XDFFM.XICLK", "XMN"), ("XDFFM.XICKBB", "XMN"), ("XDFFM.XBQ", "XMN"),
            ("XN2", "XMN2"), ("XI2", "XMN"),
            ("XN3", "XMN1"), ("XN3", "XMN3"),
            ("XI1", "XMN"), ("XNOR", "XMN1"),
        )
    )


def test_split_by_cell_leaves_a_single_cell_group_and_non_mos_groups_alone(sized_divider_split, sized_divider):
    """Nothing to interleave: a group whose members share one cell and one
    chunk keeps its members and slot keys, but carries its cell so the
    floorplan seeds it with that cell (a width variant one cell instantiates,
    issue #519); a resistor group comes back unchanged."""
    block, builder, groups, geometries, sizes, lineage = sized_divider_split
    one = groups[0]
    assert cmos5l_floorplan.split_group_by_cell(one, flow.CELL_GROUP_MAX_DEVICES) == [one]
    # the first stage's twelve 1.25x NMOS are one cell's but two chunks; the
    # chunk with the swallow term is one cell and one chunk, so it comes back
    # as it was planned, still tagged with the plan group it split from
    planned = next(
        g for g in sized_divider["groups"] if g["id"] == "divider_chain_nfet_w2p5_l0p5"
    )
    (first, second) = cmos5l_floorplan.split_group_by_cell(
        planned, flow.CELL_GROUP_MAX_DEVICES
    )
    assert [g["count"] for g in (first, second)] == [8, 4]
    chunk = next(g for g in groups if g["id"] == first["id"])
    (single,) = cmos5l_floorplan.split_group_by_cell(
        chunk, flow.CELL_GROUP_MAX_DEVICES
    )
    assert single["cell"] == "XD0" and single["split_of"] == planned["id"]
    for key in ("id", "count", "members", "params", "expected"):
        assert single[key] == chunk[key]
    resistor = {"id": "x_res", "kind": "res_array", "members": [{"device": "R.A", "unit": 0, "ports": {}}]}
    assert cmos5l_floorplan.split_group_by_cell(resistor) == [resistor]


def test_cell_locality_floorplan_shortens_the_fast_cells_nets_and_keeps_connectivity(
    sized_divider_split,
):
    """Against the same placement groups in plan order with by-name tracks,
    the pass must cut the total wire, cut the 640 MHz stage's clock and
    latch nodes many-fold, and conserve every device, net and pin."""
    block, builder, groups, geometries, sizes, lineage = sized_divider_split
    result = _cell_floorplan(groups, geometries, sizes)
    assert result["wire_length_um"] < result["baseline_wire_length_um"]
    assert result["strategy"] == "cell_locality"
    assert {g["id"] for g in result["ordered_groups"]} == {g["id"] for g in groups}
    for placed in result["ordered_groups"]:
        source = next(g for g in groups if g["id"] == placed["id"])
        assert sorted(m["device"] for m in placed["members"]) == sorted(
            m["device"] for m in source["members"]
        )
        assert sorted(
            tuple(sorted(m["ports"].values())) for m in placed["members"]
        ) == sorted(tuple(sorted(m["ports"].values())) for m in source["members"])
    per_net = result["per_net_wire_length_um"]
    baseline = result["baseline_per_net_wire_length_um"]
    # the baseline is the plan order -- itself the sibling-interleaved order
    # since the matched chunks -- under by-name tracks; the search still
    # has to cut the first stage's clock and latch nodes well below it
    for net in ("ck1", "XD0.XDFFQ.CLKB", "XD0.XDFFQ.M", "XD0.XDFFQ.S", "XD0.dq"):
        assert per_net[net] < baseline[net] / 1.5, net
    # the members actually moved (the plan order is not already optimal)
    assert result["anneal"]["weighted_span_um"]["descended"] < result[
        "anneal"
    ]["weighted_span_um"]["seed"]


def test_cell_locality_floorplan_keeps_the_sized_devices_with_their_cells(
    sized_divider_split,
):
    """The width variants' eight placement groups are seeded and weighted as the
    first stage's, not left loose at the end of the row: all land inside XD0's
    run of groups, each beside the unit-width piece of its own sub-blocks, and
    the toggle flop's clock nodes, the launch into the MODOUT flop and the
    swallow's return path all stay far shorter than the plan-order baseline."""
    block, builder, groups, geometries, sizes, lineage = sized_divider_split
    result = _cell_floorplan(groups, geometries, sizes)
    order = result["group_order"]
    cell_of = {g["id"]: g["cell"] for g in groups}
    xd0 = [i for i, gid in enumerate(order) if cell_of[gid] == "XD0"]
    assert len(xd0) == 16
    assert xd0 == list(range(xd0[0], xd0[0] + 16))  # one run, no other cell inside
    sized = [gid for gid in order if "w2p5" in gid or "w6p25" in gid]
    assert len(sized) == 8
    for gid in sized:
        at = order.index(gid)
        assert xd0[0] < at < xd0[-1]
    # each sized pair sits right beside the unit-width pair of its own
    # chunk -- the four form one run of groups -- so `XDFFQ`'s sized clock
    # inverters are beside its latch, `XDFFM`'s beside its own, the swallow
    # term's beside `XN3`/`XNOR`'s other branch and `XI2` beside `XN2`'s
    by_id = {g["id"]: g for g in groups}
    for chunk in range(4):
        run = sorted(
            order.index(gid) for gid in order
            if cell_of[gid] == "XD0" and by_id[gid]["chunk"] == chunk
        )
        assert len(run) == 4 and run == list(range(run[0], run[0] + 4)), chunk
    per_net = result["per_net_wire_length_um"]
    baseline = result["baseline_per_net_wire_length_um"]
    # the launch into the MODOUT flop, the swallow's return path and the
    # toggle flop's input all come out well under the plan-order baseline,
    # which is itself the sibling-interleaved order under by-name tracks
    for net in ("XD0.nm", "XD0.dmodout", "net1", "XD0.dq"):
        assert per_net[net] < baseline[net] / 1.4, net


def test_track_reuse_requires_clearance_from_every_trunk():
    spans = {"left": [0, 3], "right": [6, 8], "gap": [4, 5],
             "close": [5.5], "cross": [2, 7], "touch": [8]}
    pins = {net: [route.Terminal(net, x, 0, net) for x in xs] for net, xs in spans.items()}
    assert route.track_indices(pins, list(pins), True) == {
        "left": 0, "right": 0, "gap": 0, "close": 1, "cross": 2, "touch": 1,
    }


@pytest.mark.parametrize("reuse_tracks", [False, True])
def test_cell_locality_floorplan_prediction_matches_the_router(divider_split, reuse_tracks):
    """The reported wire length is what `route()` draws from the returned
    order and track order: same terminals, same span + riser arithmetic."""
    block, builder, groups, geometries, sizes, lineage = divider_split
    result = _cell_floorplan(groups, geometries, sizes, reuse_tracks=reuse_tracks)
    cell = builder.open_cell(f"pll_divider_chain_cell_probe_{reuse_tracks}")
    origins = flow.single_row_pack(
        [(g["id"], *flow.group_size_um(g)) for g in result["ordered_groups"]],
        flow.GROUP_SPACING_UM,
    )
    for placed in result["ordered_groups"]:
        builder.instantiate(
            cell, builder.layout.cell(placed["id"]), origins[placed["id"]]["x"], 0.0
        )
    terminals, _notes = flow.collect_terminals(
        result["ordered_groups"], geometries, origins
    )
    channel_y0 = max(h for _id, _w, h in sizes) + route.CHANNEL_GAP_UM
    drawn = route.route(
        builder, cell, terminals, channel_y0, track_order=result["track_order"], reuse_tracks=reuse_tracks
    )
    assert drawn.wire_length_um == pytest.approx(result["wire_length_um"], abs=1e-6)
    # every riser column still unique: the structural no-short invariant
    route.check_riser_columns(terminals)


def test_cell_locality_track_order_ranks_nets_by_the_earliest_cell_they_join(
    sized_divider_split,
):
    """Tracks go to the earliest cell a net joins first -- so the 640 MHz
    stage's nets, and the clock it drives into the next stage, ride below
    every later cell's nets -- then by descending net weight, so within a
    cell the forward-path nodes ride below its keeper nodes whatever their
    pin count, then by descending pin count within a weight."""
    block, builder, groups, geometries, sizes, lineage = sized_divider_split
    result = _cell_floorplan(groups, geometries, sizes)
    cells = cmos5l_floorplan.cell_order(groups)
    ranks = cmos5l_floorplan.net_cell_ranks(groups, cells)
    weights = cmos5l_floorplan.net_weights(
        groups, flow.CELL_WEIGHTS["divider_chain"], flow.NET_WEIGHT_OVERRIDES["divider_chain"]
    )
    ordered = list(result["track_order"])
    counts = result["per_net_pin_count"]
    keys = [(ranks[net], -weights[net], -counts[net], net) for net in ordered]
    assert keys == sorted(keys)
    assert ranks["ck1"] == 0  # XD0's output is XD1's clock
    assert ranks["ck2"] == 1
    assert ranks["P0"] == 0  # XD0's NAND3 takes the program bit directly
    xd0_tracks = [ordered.index(net) for net in ordered if net.startswith("XD0.")]
    assert max(xd0_tracks) < min(
        ordered.index(net) for net in ordered if net.startswith("XD5.")
    )
    # the first stage's forward nodes ride below its keeper nodes: both have
    # four pins, so only the weight separates them
    keepers = [f"XD0.{net}" for net in flow.DIVIDER_KEEPER_NETS]
    forward = [f"XD0.{net}" for net in flow.DIVIDER_FORWARD_NETS] + ["XD0.dq"]
    assert max(ordered.index(net) for net in forward) < min(
        ordered.index(net) for net in keepers
    )
    assert result["track_order_source"] == (
        "cell rank, then descending net weight, then descending pin count"
    )


def test_cell_locality_floorplan_is_deterministic(divider_split):
    """Same plan, same groups, same geometry, same seed: same floorplan."""
    block, builder, groups, geometries, sizes, lineage = divider_split
    one = _cell_floorplan(groups, geometries, sizes)
    two = _cell_floorplan(groups, geometries, sizes)
    assert one["group_order"] == two["group_order"]
    assert one["member_slots"] == two["member_slots"]
    assert one["track_order"] == two["track_order"]
    assert one["wire_length_um"] == two["wire_length_um"]
    assert one["anneal"] == two["anneal"]


def test_span_model_reorder_bookkeeping_is_exact(divider_split):
    """A scored-and-undone group order leaves the model byte-identical, and
    a kept one agrees with a full recomputation of every net's span -- for
    every one of `_anneal_order`'s three move families."""
    block, builder, groups, geometries, sizes, lineage = divider_split
    weights = cmos5l_floorplan.net_weights(
        groups, flow.CELL_WEIGHTS["divider_chain"], flow.NET_WEIGHT_OVERRIDES["divider_chain"]
    )
    model = cmos5l_floorplan._SpanModel(
        groups, geometries, sizes, flow.GROUP_SPACING_UM, weights
    )
    count = len(groups)
    i, j = 1, min(count - 1, 1 + cmos5l_floorplan.ORDER_SWAP_WINDOW)
    swaps, reversal, reinsertion = list(range(count)), list(range(count)), list(range(count))
    swaps[i], swaps[j] = swaps[j], swaps[i]
    reversal[i : j + 1] = reversed(reversal[i : j + 1])
    reinsertion.insert(j + 1, reinsertion.pop(i))
    for candidate in (swaps, reversal, reinsertion):
        before = (model.cost(), dict(model.spans), {k: dict(v) for k, v in model.net_x.items()})
        delta = model.reorder(candidate)
        assert model.cost() == pytest.approx(before[0] + delta)
        model.unreorder()
        assert model.cost() == before[0]
        assert model.spans == before[1]
        assert model.net_x == before[2]
        assert model.order == list(range(count))
        delta = model.reorder(candidate)
        model.rebuild()
        assert model.cost() == pytest.approx(before[0] + delta)
        assert model.order == candidate
        model.reorder(list(range(count)))
    # and the model still agrees with the router's own terminal derivation
    model.reorder(reversal)
    origins = {g["id"]: {"x": model.origins[g["id"]], "y": 0.0} for g in groups}
    ordered = [
        cmos5l_floorplan._relabeled_copy(g, model.perms[g["id"]]) for g in groups
    ]
    terminals, _notes = flow.collect_terminals(ordered, geometries, origins)
    model.check(terminals)


def test_span_model_swap_bookkeeping_is_exact(divider_split):
    """A scored-and-undone swap leaves the model byte-identical, and a kept
    one agrees with a full recomputation of every net's span."""
    block, builder, groups, geometries, sizes, lineage = divider_split
    weights = cmos5l_floorplan.net_weights(
        groups, flow.CELL_WEIGHTS["divider_chain"], flow.NET_WEIGHT_OVERRIDES["divider_chain"]
    )
    model = cmos5l_floorplan._SpanModel(
        groups, geometries, sizes, flow.GROUP_SPACING_UM, weights
    )
    gid = groups[0]["id"]
    count = len(groups[0]["members"])
    before = (model.cost(), dict(model.spans), {k: dict(v) for k, v in model.net_x.items()})
    delta = model.swap(0, 0, count - 1)
    model.unswap(0, 0, count - 1)
    assert model.cost() == before[0]
    assert model.spans == before[1]
    assert model.net_x == before[2]
    delta = model.swap(0, 0, count - 1)
    model.rebuild()
    assert model.cost() == pytest.approx(before[0] + delta)
    assert model.perms[gid][0] == count - 1 and model.perms[gid][count - 1] == 0
    # and the model agrees with the router's own terminal derivation
    origins = {g["id"]: {"x": model.origins[g["id"]], "y": 0.0} for g in groups}
    ordered = [
        cmos5l_floorplan._relabeled_copy(g, model.perms[g["id"]])
        if model.origins[g["id"]] is not None
        else g
        for g in groups
    ]
    terminals, _notes = flow.collect_terminals(ordered, geometries, origins)
    model.check(terminals)


def test_route_honours_an_explicit_track_order():
    """`route()` keeps its by-name track assignment for every existing
    caller, and draws a caller-supplied net -> track order when given one."""
    builder = dev.Builder()
    cell = builder.open_cell("track_order_probe")
    terminals = [
        route.Terminal(net="B", x_um=1.0, y_um=0.0, label="t.B"),
        route.Terminal(net="B", x_um=3.0, y_um=0.0, label="t.B2"),
        route.Terminal(net="A", x_um=5.0, y_um=0.0, label="t.A"),
    ]
    by_name = route.route(builder, cell, terminals, 10.0)
    assert [n["track"] for n in by_name.nets] == [0, 1]  # A then B
    assert "track_order_source" not in by_name.as_dict()

    builder_two = dev.Builder()
    cell_two = builder_two.open_cell("track_order_probe_two")
    custom = route.route(
        builder_two, cell_two, list(terminals), 10.0, track_order=["B", "A"]
    )
    tracks = {n["net"]: n["track"] for n in custom.as_dict()["nets"]}
    assert tracks == {"B": 0, "A": 1}
    assert custom.as_dict()["track_order_source"] == "floorplan"


def test_route_rejects_a_track_order_that_disagrees_with_the_terminals():
    """A track order naming a net the terminals don't carry (or missing one
    they do) is a caller bug: fail loudly, never silently re-sort."""
    builder = dev.Builder()
    cell = builder.open_cell("track_order_bad_probe")
    terminals = [
        route.Terminal(net="A", x_um=1.0, y_um=0.0, label="t.A"),
        route.Terminal(net="B", x_um=2.0, y_um=0.0, label="t.B"),
    ]
    with pytest.raises(route.RouteError):
        route.route(
            builder, cell, list(terminals), 10.0, track_order=["A", "B", "ghosts"]
        )
    with pytest.raises(route.RouteError):
        route.route(builder, cell, list(terminals), 10.0, track_order=["A"])


# --- gen-compose block-routing layer tally (issue #383) ---------------------
#
# The `cross_block_layer_role` half of `probe_gen_compose_block_routing` rests
# entirely on `_top_cell_layer_shapes`: the `gen-compose` response reports
# per-leg `routed`/`route_length_um` but no per-leg *layer*, so whether the
# second routing plane is genuinely drawn or merely accepted is read back off
# the composed GDS. The probe itself runs `klt` and is recorded as evidence,
# not simulated here -- what is unit-testable is that the reducer counts the
# composed top cell's own geometry and nothing an instance brings with it.


def _write_tally_fixture(path, *, with_router_geometry=True):
    """A composed cell over one child, shaped like `gen-compose`'s output.

    The child draws Metal1 terminal pads the way every block cell this probe
    composes already does; the top cell draws what a two-layer router would
    add on top of them.
    """
    builder = dev.Builder()
    child = builder.open_cell("tally_child")
    builder.box(dev.L_METAL1, 0.0, 0.0, 1.0, 0.3)
    builder.box(dev.L_METAL1, 2.0, 0.0, 3.0, 0.3)
    builder.box(dev.L_METAL1, 4.0, 0.0, 5.0, 0.3)
    top = builder.open_cell("tally_top")
    builder.instantiate(top, child, 0.0, 0.0)
    if with_router_geometry:
        builder.box(dev.L_METAL1, 0.0, 1.0, 5.0, 1.3)
        builder.box(dev.L_METAL2, 0.0, 2.0, 5.0, 2.3)
        builder.box(dev.L_METAL2, 0.0, 3.0, 5.0, 3.3)
        builder.box(dev.L_VIA1, 0.2, 2.0, 0.4, 2.2)
    dev.write_cell(builder, "tally_top", path)


def test_layer_tally_counts_the_top_cells_own_shapes_not_its_children(tmp_path):
    """The router's geometry is what the top cell itself draws.

    The composed cell instantiates block cells that already carry their own
    Metal1 pads -- three of them here. A flattened tally would report 4 on
    Metal1 and credit the router with the blocks' own pads; the probe must
    report the 1 shape `gen-compose` added.
    """
    gds = tmp_path / "tally_top.gds"
    _write_tally_fixture(gds)
    tally = probes._top_cell_layer_shapes(gds, "tally_top")
    assert tally["counted"] is True
    assert tally["reason"] is None
    assert tally["shapes"] == {"metal1": 1, "via1": 1, "metal2": 2}


def test_layer_tally_reports_zero_for_a_plane_nothing_was_drawn_on(tmp_path):
    """A single-plane route is `metal2`/`via1` of 0, not a missing key.

    This is the measurement that decides klayout-tools#1474: a second plane
    that resolves but draws nothing has to come back as an explicit zero, or
    the record cannot tell it from a plane that was never tallied.
    """
    gds = tmp_path / "flat.gds"
    _write_tally_fixture(gds, with_router_geometry=False)
    tally = probes._top_cell_layer_shapes(gds, "tally_top")
    assert tally["counted"] is True
    assert tally["shapes"] == {"metal1": 0, "via1": 0, "metal2": 0}


def test_layer_tally_records_an_attempt_that_wrote_no_gds(tmp_path):
    """A rejected attempt leaves no output; the probe records that, not a
    traceback -- the run it is measuring must still finish and be committed."""
    tally = probes._top_cell_layer_shapes(tmp_path / "absent.gds", "tally_top")
    assert tally["counted"] is False
    assert tally["shapes"] is None
    assert tally["reason"] == "no GDS written"
    assert tally["gds"] == "absent.gds"


def test_layer_tally_records_a_gds_without_the_composed_cell(tmp_path):
    """Same for output whose top cell is not the one that was asked for."""
    gds = tmp_path / "tally_top.gds"
    _write_tally_fixture(gds)
    tally = probes._top_cell_layer_shapes(gds, "gencompose_other_probe")
    assert tally["counted"] is False
    assert tally["shapes"] is None
    assert "gencompose_other_probe" in tally["reason"]


def test_layer_tally_matches_klt_layers_on_the_committed_probe_record():
    """The reducer agrees with `klt layers` on the record this repo ships.

    `layout/sg13cmos5l-pll/reports/<record>/gencompose_cp_probe.gds` is the
    two-layer attempt's own output, and the README's #1474 row is written from
    it. Pinning the agreement here means the figure the prose cites and the
    figure a future run reports cannot drift apart silently.
    """
    record = (
        REPO_ROOT
        / "layout"
        / "sg13cmos5l-pll"
        / "reports"
        / "20261027-175228-74cf8d0-dirty"
        / "gencompose_cp_probe.gds"
    )
    if not record.exists():  # pragma: no cover - record is committed
        pytest.skip(f"no committed probe record at {record}")
    tally = probes._top_cell_layer_shapes(record, "gencompose_cp_probe")
    # `klt layers --top gencompose_cp_probe --flattened --format json` on this
    # file reports the top cell as the sole contributor on 10/0 and 19/0.
    assert tally["shapes"] == {"metal1": 76, "via1": 50, "metal2": 75}
