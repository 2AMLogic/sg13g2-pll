#!/usr/bin/env python3
"""How close does a copy that later leaves its rail come to passing the checkpoint-drift margin test?

The RECORD-014 call (sustained.checkpoint_margin) accepts a copy that has not
switched when its VWIN mean sits further from the flipping threshold than the
travel projected from one checkpoint of drift, plus ripple and GUARD. This screen
applies that test alone, without the 40 us confirmation, to every checkpoint of a
completed, drive-verified trace that is still on its starting rail and whose
adjacent two-cycle means show no resolved change. It then looks at the recorded
continuation: a passing checkpoint that is followed by a rail change would
contradict the bound. The screen reads saved checkpoints, grades no trip and runs
no simulator.

  margin_screen.py <checkpoints.csv> <summary.csv> [--measured-extreme]

--measured-extreme screens a candidate margin, which no grade uses. The test above takes
the two-cycle VWIN mean and allows for a worst-case ripple, i_max * t_ERR / C_WIN_MIN. The
candidate takes the extreme that VWIN itself reached during the checkpoint, on the side of
the flipping threshold, and allows the same projected travel and GUARD. The recorded
bounds must be finite and enclose both two-cycle means and any per-cycle means.
A checkpoint missing the extreme on the threshold side is left out.

One output row per f_ref, corner class and continuation (holds or leaves the rail):
  flat_checkpoints  checkpoints screened, on `traces` sign-traces
  pass_margin       checkpoints that pass the margin test
  max_slack_v       largest margin left after travel, ripple and GUARD; negative
                    when no checkpoint of the row passes
  min_mean_margin_v, max_mean_margin_v
                    range of the VWIN mean's distance from the flipping threshold
  *_pass_continuation_us
                    recorded time after the passing checkpoints
"""
import argparse
import math
import statistics
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_tbr as bench  # noqa: E402
import sustained  # noqa: E402
from prefix_check import corner_class  # noqa: E402

COLUMNS = ["fref_hz", "corner_class", "continuation", "traces", "flat_checkpoints", "pass_margin", "max_slack_v",
           "min_mean_margin_v", "max_mean_margin_v", "min_pass_continuation_us", "median_pass_continuation_us",
           "max_pass_continuation_us"]


def measured_extreme(row, rail, v1, v2):
    """Check both recorded bounds and return the one nearest the flipping threshold."""
    low, high = (None if row[k] == "NA" else float(row[k]) for k in ("vwin_min_v", "vwin_max_v"))
    means = [v1, v2]
    cycles = row.get("cycle_vwin_avg_v", "NA")
    if cycles != "NA":
        means.extend(map(float, cycles.split()))
    if not (all(map(math.isfinite, means))
            and (low is None or -math.inf < low <= min(means))
            and (high is None or max(means) <= high < math.inf)):
        raise ValueError(f"inconsistent VWIN extrema for {row['unit_id']} at cycle {row['first_cycle']}")
    return low if rail == "IN" else high


def checkpoints(blocks, vsup, thresholds, imax, measured=False):
    """Yield (leaves the rail later, slack, mean margin, cycles recorded after) per screened checkpoint."""
    first = blocks[0]
    freq, frac = float(first["fref_hz"]), float(first["tau_frac"])
    start = bench.STARTS["a" if first["start"] == "discharged" else "d"][0]
    if start != first["start"]:
        raise ValueError("unexpected start for " + first["unit_id"])
    rail = "OUT" if start == "discharged" else "IN"     # the rail of a copy that has not switched
    rails = [sustained.block_rail(row, vsup) for row in blocks]
    stop = int(blocks[-1]["end_cycle"])
    previous = None
    for k, row in enumerate(blocks):
        if rails[k] != rail:
            return
        if row["vwin_final_avg_v"] == "NA":
            previous = None
            continue
        v1, v2 = float(row["vwin_prev_avg_v"]), float(row["vwin_final_avg_v"])
        call = sustained.CheckpointCall(int(row["end_cycle"]), rail, rail, rail, v2, v2 - v1, 0)
        test = sustained.checkpoint_margin(previous, call, frac, freq, thresholds, imax)
        previous = call
        extreme = measured_extreme(row, rail, v1, v2) if measured else None
        if test is None or (measured and extreme is None):
            continue
        travel, slack = test
        margin = v2 - thresholds[1] if rail == "IN" else thresholds[0] - v2
        if measured:
            reached = extreme - thresholds[1] if rail == "IN" else thresholds[0] - extreme
            slack = reached - (travel + bench.GUARD)
        yield any(r != rail for r in rails[k + 1:]), slack, margin, stop - call.stop


def screen(path, measured=False):
    grid = {bench.d.tag_of(c): c for c in bench.corners()}
    thresholds, imax = bench.load_thresholds(), bench.load_imax()
    found = defaultdict(lambda: [0, []])
    for blocks in sustained.read_traces(path):
        tag, freq = blocks[0]["corner_tag"], float(blocks[0]["fref_hz"])
        cor = grid[tag]
        # As in prefix_check: a short, conflicting or inconsistent completed trace is an error.
        whole = dict(zip(sustained.POINT, sustained.point(blocks, cor[4], thresholds[tag], imax[tag])))
        if whole["run_status"] != "pass" or whole["bad_drive_cycles"]:
            continue
        seen = set()
        for leaves, slack, margin, cycles in checkpoints(blocks, cor[4], thresholds[tag], imax[tag], measured):
            key = freq, corner_class(cor), "leaves the rail" if leaves else "holds the rail"
            found[key][0] += key not in seen
            seen.add(key)
            found[key][1].append((slack, margin, cycles / freq * 1e6))
    rows = []
    for (freq, kind, continuation), (traces, points) in sorted(found.items()):
        spans = [us for slack, _, us in points if slack > 0]
        rows.append(["%g" % freq, kind, continuation, traces, len(points), len(spans),
                     "%.4f" % max(p[0] for p in points), "%.4f" % min(p[1] for p in points),
                     "%.4f" % max(p[1] for p in points),
                     *(["%.6g" % f(spans) for f in (min, statistics.median, max)] if spans else ["NA"] * 3)])
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("checkpoints", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--measured-extreme", action="store_true",
                        help="screen the candidate margin taken from the measured VWIN extreme of each checkpoint")
    args = parser.parse_args()
    with sustained.screen_output(args.checkpoints, args.out) as out:
        rows = screen(args.checkpoints, args.measured_extreme)
        bench.r3.write_csv(out, COLUMNS, rows)
    for continuation in ("holds the rail", "leaves the rail"):
        sub = [r for r in rows if r[2] == continuation]
        print("%s: %d flat checkpoints, %d pass the margin test" % (
            continuation, sum(r[4] for r in sub), sum(r[5] for r in sub)))


if __name__ == "__main__":
    main()
