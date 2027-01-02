#!/usr/bin/env python3
"""Place runs that start VWIN between the flipping threshold and the level where a held copy rests.

  inside_start.py place <checkpoints.csv> <inside_points.csv> [--fref HZ ...] [--control]
  inside_start.py outcomes <checkpoints.csv> <inside_checkpoints.csv> <outcomes.csv>

A copy that holds LOCK from the ladder's start approaches its resting VWIN from the far side
of the flipping threshold. A second copy of the same width that starts nearer the threshold
and moves away from it approaches the same level from the other side (sustained.enclosure).

`place` lists one deck per sign for every width at which a completed, drive-verified copy held
its starting rail for the whole run and the grid's calls leave it unsettled. VWIN starts
closer to the threshold than the extreme of the far copy's last checkpoint by half the
distance that is left, at most DISPLACE_MAX. LOCK starts to lift off its rail, and to
regenerate, up to about 12 mV before the static Schmitt threshold of the balance decks (two
local probes), so the distance is counted from DYNAMIC_TRIP inside it. Widths with less than
twice DISPLACE_MIN left are not run. These numbers only place the start; no grade reads them.

`--control` lists the opposite case: widths at which a copy held its starting rail for at least
CONTROL_HOLD_S and then left it, with the start taken from the checkpoint halfway through that
hold. A run from inside there must never support a settling call for the time the far copy held.

`outcomes` writes one row per inside start: what it did, how the far copies of its width were
called before, and the enclosure test against each of them. It also cuts both copies at every
checkpoint (the inside start at TAU_MAX or later), grades the cut pair, and counts calls that
either copy's recorded continuation contradicts by leaving the rail. It grades no trip."""
import argparse
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_tbr as bench  # noqa: E402
import sustained  # noqa: E402

COLUMNS = ["corner_tag", "start", "tau_frac", "fref_hz", "sign", "tstop_s", "v0_v", "room_v", "far_trace_sha256"]
RUN_S = {3.5e6: 60e-6, 24.4e6: 50e-6, 50e6: 45e-6}
DISPLACE_MIN, DISPLACE_MAX = 0.003, 0.06        # V
DYNAMIC_TRIP = 0.015        # V
LIFT = 0.02                 # of the ripple: rise of VWIN between the release of the hold and the first pulse
CONTROL_HOLD_S = 20e-6


def start_level(row, thresholds):
    """(VWIN start, distance left between flipping threshold and VWIN extreme) from a far checkpoint."""
    low, high = float(row["vwin_min_v"]), float(row["vwin_max_v"])
    direction, room = (1, low - thresholds[1]) if row["start"] == "charged" else (-1, thresholds[0] - high)
    displace = min((room - DYNAMIC_TRIP) / 2, DISPLACE_MAX)
    # A cycle starts at the top of the ripple: the pulse discharges VWIN, the gap recharges it.
    return None if displace < DISPLACE_MIN else high - direction * displace - LIFT * (high - low), room


def place(path, out, freqs, control=False):
    grid = {bench.d.tag_of(c): c for c in bench.corners()}
    thresholds, imax = bench.load_thresholds(), bench.load_imax()
    best = {}
    for blocks in sustained.read_traces(path):
        first = blocks[0]
        tag, freq = first["corner_tag"], float(first["fref_hz"])
        if freq not in freqs or first["run_status"] != "pass":
            continue
        vsup = grid[tag][4]
        p = dict(zip(sustained.POINT, sustained.point(blocks, vsup, thresholds[tag], imax[tag],
                                                      cycle_calls=True, checkpoint_drift=True)))
        held = "IN" if first["start"] == "charged" else "OUT"
        if p["bad_drive_cycles"]:
            continue
        rails = [sustained.block_rail(r, vsup) for r in blocks]
        kept = next((i for i, rail in enumerate(rails) if rail != held), len(rails))
        if control:
            if kept == len(rails) or not kept or int(blocks[kept - 1]["end_cycle"]) < CONTROL_HOLD_S * freq:
                continue
            row = blocks[(kept - 1) // 2]
        else:
            if kept != len(rails) or p["settled"] or p["rail_switches"] != 0:
                continue
            row = blocks[-1]
        v0, room = start_level(row, thresholds[tag])
        key = freq, tag, first["start"], first["tau_frac"], first["sign"]
        # Of several far copies at one width, start from the longest.
        if key not in best or float(first["tstop_s"]) > best[key][0]:
            best[key] = float(first["tstop_s"]), v0, room, first["trace_sha256"]
    rows = [[tag, "d" if start == "charged" else "a", frac, "%g" % freq, sign, repr(RUN_S[freq]),
             "%.5f" % v0, "%.5f" % room, trace]
            for (freq, tag, start, frac, sign), (_, v0, room, trace) in sorted(best.items()) if v0 is not None]
    bench.r3.write_csv(out, COLUMNS, rows)
    print("%d decks; %d widths too close to the trip left out" % (len(rows), len(best) - len(rows)))


OUTCOMES = ["corner_tag", "fref_hz", "sign", "start", "tau_frac", "run_status", "tstop_s", "deck_sha256",
            "inside_rail", "inside_left_after_us", "far_copies", "far_left_rail", "far_settled_before", "enclosure",
            "moved_mv", "gap_mv", "nearest_mv", "prefix_calls", "contradicted_prefix_calls"]


def prefixes(far, near, vsup, horizon):
    """(calls, contradicted calls) over every pair of checkpoint cuts."""
    mark = "I" if far[0]["start"] == "charged" else "O"
    left = any((sustained.cycle_history(blocks, vsup)[1] or "T").strip(mark) for blocks in (far, near))
    near_cuts = [near[:n] for n in range(2, len(near) + 1) if int(near[n - 1]["end_cycle"]) - 1 >= horizon]
    calls = 0
    for n in range(1, len(far) + 1):
        # Once a cut contains the departure, every longer cut does as well.
        if sustained.block_rail(far[n - 1], vsup) != ("IN" if mark == "I" else "OUT"):
            break
        calls += sum(not sustained.enclosure(far[:n], cut, vsup).why for cut in near_cuts)
    return calls, calls if left else 0


def outcomes(path, inside_path, out):
    grid = {bench.d.tag_of(c): c for c in bench.corners()}
    thresholds, imax = bench.load_thresholds(), bench.load_imax()
    near = sustained.read_traces(inside_path)
    wanted = {sustained.trace_key(blocks) for blocks in near}
    far = defaultdict(list)
    for blocks in sustained.read_traces(path):
        if sustained.trace_key(blocks) in wanted and sustained.drive_verified(blocks):
            far[sustained.trace_key(blocks)].append(blocks)
    rows = []
    for blocks in near:
        first = blocks[0]
        key = tag, freq, sign, frac, start = sustained.trace_key(blocks)
        vsup, held = grid[tag][4], "IN" if start == "charged" else "OUT"
        copies = far[key]
        settled = [sustained.point(c, vsup, thresholds[tag], imax[tag], cycle_calls=True, checkpoint_drift=True)
                   [sustained.POINT.index("settled")] for c in copies]
        row = [tag, freq, sign, start, frac, first["run_status"], first["tstop_s"], first["deck_sha256"]]
        if not sustained.drive_verified(blocks):
            rows.append(row + ["NA"] * 2 + [len(copies), "NA", sum(settled), "inside run incomplete"] + ["NA"] * 5)
            continue
        rails = sustained.cycle_history(blocks, vsup)[1]
        kept = len(rails) - len(rails.lstrip(held[0]))
        left = "NA" if kept == len(rails) else "%.4g" % (kept / float(freq) * 1e6)
        tests = [sustained.enclosure(c, blocks, vsup) for c in copies]
        best = min(tests, key=lambda t: bool(t.why), default=sustained.Enclosure("no completed far copy"))
        horizon = round(bench.TAU_MAX * float(freq))
        counts = [prefixes(c, blocks, vsup, horizon) for c in copies]
        rows.append(row + [sustained.block_rail(blocks[-1], vsup), left, len(copies),
                           sum(t.why == "far start left the rail" or
                               (sustained.cycle_history(c, vsup)[1] or "T").strip(held[0]) != ""
                               for t, c in zip(tests, copies)),
                           sum(settled), best.why or "encloses",
                           *("NA" if v is None else "%.3f" % (v * 1e3) for v in best[1:]),
                           sum(c for c, _ in counts), sum(c for _, c in counts)])
    bench.r3.write_csv(out, OUTCOMES, sorted(rows))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    subs = parser.add_subparsers(dest="cmd", required=True)
    p = subs.add_parser("place", help="list inside starts for the held copies that the grid leaves open")
    p.add_argument("checkpoints", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--fref", type=float, nargs="+", default=bench.FREFS)
    p.add_argument("--control", action="store_true", help="list the widths whose copy left its rail late instead")
    p = subs.add_parser("outcomes", help="test every inside start against the far copies of its width")
    p.add_argument("checkpoints", type=Path)
    p.add_argument("inside", type=Path)
    p.add_argument("out", type=Path)
    a = parser.parse_args()
    if a.cmd == "outcomes":
        outcomes(a.checkpoints, a.inside, a.out)
    else:
        place(a.checkpoints, a.out, a.fref, a.control)


if __name__ == "__main__":
    main()
