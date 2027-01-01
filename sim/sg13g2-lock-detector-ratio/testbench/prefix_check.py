#!/usr/bin/env python3
"""Test every early settling call of a sustained trace against its recorded continuation.

A completed trace is cut at each checkpoint boundary. The settling rule of
sustained.point (with the RECORD-013 cycle-boundary call) grades each prefix as if
the run had stopped there. --checkpoint-drift adds the RECORD-014 bounded call to
the rule under test, and --measured-extreme the RECORD-017 candidate margin on top
of it. --candidate-guard replaces the 50 mV GUARD in that candidate margin only, to
ask whether an uncontradicted result rests on the guard. A prefix that the rule calls
settled predicts that LOCK holds that rail for good; the cycles recorded after the cut
test the prediction.
Each trace must first pass the replay's own checks against its requested stop:
a completed trace with missing, conflicting or inconsistent checkpoints is an error.
The screen reads saved checkpoints, grades no trip and runs no simulator.

  prefix_check.py <checkpoints.csv> <summary.csv> [--checkpoint-drift [--measured-extreme [--candidate-guard V]]]

One output row per f_ref, corner class and kind of call:
  prefixes          prefixes graded (all kinds of call share this count)
  left_rail         prefixes on a clean rail whose continuation leaves it: a settled
                    call on any of them would be wrong (shared like prefixes)
  calls             prefixes the rule calls settled
  held              calls whose whole continuation stays on the called rail
  contradicted      calls followed by any cycle off that rail
  min_continuation_us, median_continuation_us
                    recorded time after the cut, over the calls
"""
import argparse
import statistics
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_tbr as bench  # noqa: E402
import sustained  # noqa: E402

COLUMNS = ["fref_hz", "corner_class", "call", "prefixes", "left_rail", "calls", "held", "contradicted",
           "min_continuation_us", "median_continuation_us"]


def corner_class(cor):
    """The issue asks for the rule to be validated at cold, high-resistance corners."""
    if cor[3] != -40:
        return "other"
    return "cold res_wcs" if cor[1] == "res_wcs" else "cold other"


def prefixes(blocks, vsup, thresholds, imax, checkpoint_drift=False, extreme_margin=False, candidate_guard=None):
    """Yield (call or None, continuation holds the rail at the cut, its length in cycles).

    Aborted traces and traces with a wrong PFD drive yield nothing."""
    # A cut replaces the requested stop, so a prefix cannot show that the trace is
    # short or inconsistent. Grade the whole trace first; point() raises on either.
    rule = dict(cycle_calls=True, checkpoint_drift=checkpoint_drift, extreme_margin=extreme_margin,
                candidate_guard=candidate_guard)
    whole = dict(zip(sustained.POINT, sustained.point(blocks, vsup, thresholds, imax, **rule)))
    if whole["run_status"] != "pass" or whole["bad_drive_cycles"]:
        return
    freq = float(blocks[0]["fref_hz"])
    # Cuts fall between blocks. A mixed block disproves either rail even when
    # per-cycle flags are unavailable and we cannot locate the transition.
    rails = [sustained.block_rail(row, vsup) for row in blocks]
    stop = int(blocks[-1]["end_cycle"])
    # The rule needs one block of continuation, so the first graded prefix has two.
    for k in range(2, len(blocks)):
        end = int(blocks[k - 1]["end_cycle"])
        cut = [dict(row, tstop_s=repr(end / freq)) for row in blocks[:k]]
        obs = dict(zip(sustained.POINT, sustained.point(cut, vsup, thresholds, imax, **rule)))
        rail = obs["state"]
        held = rail not in ("IN", "OUT") or all(r == rail for r in rails[k:])
        yield obs["evidence"] if obs["settled"] else None, held, stop - end


def check(path, checkpoint_drift=False, extreme_margin=False, candidate_guard=None):
    grid = {bench.d.tag_of(c): c for c in bench.corners()}
    thresholds, imax = bench.load_thresholds(), bench.load_imax()
    count = defaultdict(lambda: [0, 0, 0, [], 0])   # prefixes, calls, contradicted, continuations, left_rail
    failures = []
    for blocks in sustained.read_traces(path):
        tag, freq = blocks[0]["corner_tag"], float(blocks[0]["fref_hz"])
        cor = grid[tag]
        base = freq, corner_class(cor)
        for call, held, cycles in prefixes(blocks, cor[4], thresholds[tag], imax[tag], checkpoint_drift,
                                           extreme_margin, candidate_guard):
            count[base][0] += 1
            count[base][4] += not held
            if call is None:
                continue
            tally = count[base + (call,)]
            tally[1] += 1
            tally[2] += not held
            tally[3].append(cycles / freq * 1e6)
            if not held:
                failures.append((blocks[0]["unit_id"], blocks[0]["sign"], call))
    rows = []
    for key in sorted(k for k in count if len(k) == 3):
        _, calls, bad, spans, _ = count[key]
        rows.append(["%g" % key[0], key[1], key[2], count[key[:2]][0], count[key[:2]][4], calls, calls - bad, bad,
                     "%.6g" % min(spans), "%.6g" % statistics.median(spans)])
    return rows, failures


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("checkpoints", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--checkpoint-drift", action="store_true",
                        help="also grade the prefixes with the RECORD-014 checkpoint-drift bounded call")
    parser.add_argument("--measured-extreme", action="store_true",
                        help="with --checkpoint-drift, also grade the prefixes with the RECORD-017 candidate margin")
    parser.add_argument("--candidate-guard", type=float, metavar="V",
                        help="with --measured-extreme, the guard of the candidate margin in volts (default GUARD)")
    args = parser.parse_args()
    if args.measured_extreme and not args.checkpoint_drift:
        parser.error("--measured-extreme extends --checkpoint-drift")
    if args.candidate_guard is not None and not (args.measured_extreme and args.candidate_guard >= 0):
        parser.error("--candidate-guard needs --measured-extreme and a guard of at least 0 V")
    rows, failures = check(args.checkpoints, args.checkpoint_drift, args.measured_extreme, args.candidate_guard)
    bench.r3.write_csv(args.out, COLUMNS, rows)
    for unit, sign, call in failures:
        print("contradicted: %s %s (%s)" % (unit, sign, call))
    print("%d calls, %d contradicted" % (sum(r[5] for r in rows), len(failures)))


if __name__ == "__main__":
    main()
