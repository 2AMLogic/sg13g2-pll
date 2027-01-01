#!/usr/bin/env python3
"""How close to a trip can the RECORD-004 settling rule confirm the side that does not switch?

A copy that has not switched settles only by the bounded margin test of
run_tbr.copy_state: VWIN must sit further from the Schmitt threshold than
travel + ripple + GUARD. This screen reads saved checkpoints, fits the slope of
the converged VWIN mean against width, and divides the required margin by it.
It grades no trip and runs no simulator.

  settle_reach.py <checkpoints.csv> <reach.csv> [--checkpoint-drift]

--checkpoint-drift takes the travel floor of the RECORD-014 bounded call, one
checkpoint of drift, in place of the floor between adjacent two-cycle means.

Per corner, f_ref and trip with two or more converged, non-switching widths:
  reach_frac        required margin / |slope|: distance in T_ref from the width
                    at which the VWIN mean meets the threshold
  reach_low_frac    the same after subtracting the observed VWIN peak-to-peak
                    ripple, which allows LOCK to switch before the mean arrives
"""
import argparse
import csv
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_tbr as bench  # noqa: E402
import sustained  # noqa: E402

# The rail that a copy holds when it has not switched, by start.
UNSWITCHED = {"discharged": "OUT", "charged": "IN"}
CONVERGED_V = 3e-3      # V: last change of the two-period VWIN mean
MIN_SPAN = 0.004        # of T_ref: width span needed to fit a slope
COLUMNS = ["corner_tag", "fref_hz", "trip", "widths", "width_lo", "width_hi", "slope_v_per_t",
           "required_margin_v", "ripple_pp_v", "reach_frac", "reach_low_frac"]


def required_margin(imax, frac, freq, checkpoint_drift=False):
    """The smallest margin copy_state can accept: travel at its DRIFT_RES floor.
    With checkpoint_drift the floor spans one checkpoint block (sustained.checkpoint_margin)."""
    span = max(4, round(freq * sustained.CHECKPOINT_S)) if checkpoint_drift else 2
    return bench.DRIFT_RES * bench.TAU_MAX * freq / span + imax * (frac / freq) / bench.C_WIN_MIN + bench.GUARD


def converged(rows):
    """(tag, freq, start) -> {width: (VWIN mean, peak-to-peak)} from completed, unswitched traces.
    Pool signs, repeats and solver settings at each width. Select the longest
    completed trace (first in input order for ties), then check its rail and convergence."""
    best = {}
    for r in rows:
        if r["run_status"] != "pass" or r["vwin_final_avg_v"] == "NA":
            continue
        freq = float(r["fref_hz"])
        if int(r["end_cycle"]) < round(float(r["tstop_s"]) * freq):
            continue
        key = (r["corner_tag"], freq, r["start"], round(float(r["tau_frac"]), 5))
        if key not in best or float(r["tstop_s"]) > float(best[key]["tstop_s"]):
            best[key] = r
    out = defaultdict(dict)
    for (tag, freq, start, width), r in best.items():
        low, high, v = float(r["lock_min_v"]), float(r["lock_max_v"]), float(r["vwin_final_avg_v"])
        vsup = float(tag.rsplit("_", 1)[1].rstrip("V").replace("p", "."))
        rail = bench.d.ladder_state({"x_min": low, "x_max": high}, "x", vsup)
        if rail == UNSWITCHED[start] and abs(v - float(r["vwin_prev_avg_v"])) < CONVERGED_V:
            out[tag, freq, start][width] = (v, float(r["vwin_max_v"]) - float(r["vwin_min_v"]))
    return out


def reach(points, vth, imax, freq, start, checkpoint_drift=False):
    """One fit, or None. The slope comes from the extreme widths."""
    widths = sorted(points)
    if len(widths) < 2 or widths[-1] - widths[0] < MIN_SPAN:
        return None
    slope = (points[widths[-1]][0] - points[widths[0]][0]) / (widths[-1] - widths[0])
    if slope >= 0:      # VWIN must fall as the error pulse widens
        return None
    # the width nearest the trip: widest while still locked, narrowest while unlocked
    near = widths[-1] if start == "charged" else widths[0]
    threshold = vth[1] if start == "charged" else vth[0]
    trip = near + (threshold - points[near][0]) / slope
    margin = required_margin(imax, trip, freq, checkpoint_drift)
    ripple = points[near][1]
    return [len(widths), widths[0], widths[-1], "%.4g" % slope, "%.4g" % margin, "%.4g" % ripple,
            "%.5f" % (margin / -slope), "%.5f" % (max(0., margin - ripple) / -slope)]


def table(rows, checkpoint_drift=False):
    thresholds, imax = bench.load_thresholds(), bench.load_imax()
    out = []
    for (tag, freq, start), points in sorted(converged(rows).items()):
        fit = reach(points, thresholds[tag], imax[tag], freq, start, checkpoint_drift)
        if fit:
            out.append([tag, "%g" % freq, "assertion" if start == "discharged" else "release", *fit])
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trace", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--checkpoint-drift", action="store_true",
                        help="use the travel floor of the RECORD-014 checkpoint-drift bounded call")
    args = parser.parse_args()
    with args.trace.open() as fh:
        rows = table(csv.DictReader(fh), args.checkpoint_drift)
    bench.r3.write_csv(args.out, COLUMNS, rows)
    for freq in bench.FREFS:
        for trip in ("assertion", "release"):
            sub = [r for r in rows if float(r[1]) == freq and r[2] == trip]
            over = sum(float(r[-1]) > bench.MAX_BRACKET for r in sub)
            print("%g %s: %d fits, reach_low above %g T_ref in %d" % (freq, trip, len(sub), bench.MAX_BRACKET, over))


if __name__ == "__main__":
    main()
