#!/usr/bin/env python3
"""How much longer must a copy that holds its rail run before the settling rule confirms it?

A completed, drive-verified copy can end with enough VWIN margin, a measured decay and
no call that has 40 us of recorded continuation (sustained.point: "settling call lacks
confirming continuation"). This screen asks the settling rule itself what a repeat of
that width would need. Where a width has several completed runs it screens the longest,
the one the grid grades. It appends whole checkpoints in which VWIN and LOCK stay exactly
where the last recorded checkpoint left them, and reports the shortest run that the
rule (with the RECORD-013 cycle-boundary call and the RECORD-014 checkpoint-drift call)
then settles. It also regrades the grid with every such assumed continuation in place.

The assumed continuation is a forecast for placing reruns. The screen reads saved
checkpoints, writes no observation or trip grid, grades no trip and runs no simulator.
The regraded grid is never saved: it has the columns of a measured one, so its forecast
passes could be counted as measured. Only its verdicts are reported, as row_if_confirmed.

  continuation_screen.py <checkpoints.csv> <screen.csv>

One output row per screened sign-trace:
  ran_us            recorded run length
  needed_us         shortest run the rule would settle if the copy stays where it ended;
                    NA when no flat continuation up to 44 us settles it
  row_verdict       the grid verdict of this f_ref, corner and sign
  row_if_confirmed  that verdict with every screened copy continued as assumed
"""
import argparse
import csv
import math
import shutil
import sys
import tempfile
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_tbr as bench  # noqa: E402
import sustained  # noqa: E402

OPEN = "settling call lacks confirming continuation"
ASSUMED = "+assumed-flat-continuation"      # marks the deck and trace digests of an assumed trace
COLUMNS = ["corner_tag", "fref_hz", "sign", "start", "tau_frac", "ran_us", "needed_us", "row_verdict",
           "row_if_confirmed"]
CALLS = dict(cycle_calls=True, checkpoint_drift=True)
WIDTH = ("corner_tag", "fref_hz", "sign", "start", "tau_frac")


def stride(freq):
    return max(4, round(freq * sustained.CHECKPOINT_S))


def extended(blocks, checkpoints):
    """The trace with `checkpoints` more blocks that repeat the last two-cycle VWIN mean and LOCK rail."""
    last = blocks[-1]
    freq, count = float(last["fref_hz"]), stride(float(last["fref_hz"]))
    mean, rail = last["vwin_final_avg_v"], last["cycle_lock_rails"][-1]
    if mean == "NA" or rail not in ("I", "O"):
        raise ValueError("no clean final rail to continue for " + last["unit_id"])
    stop = int(last["end_cycle"]) + checkpoints * count
    rows = [dict(row) for row in blocks]
    for k in range(checkpoints):
        first = int(last["end_cycle"]) + k * count
        rows.append(dict(last, first_cycle=str(first), end_cycle=str(first + count), vwin_prev_avg_v=mean,
                         vwin_final_avg_v=mean, cycle_vwin_avg_v=" ".join([mean] * count),
                         cycle_lock_rails=rail * count))
    for row in rows:
        row.update(tstop_s=repr(stop / freq), deck_sha256=last["deck_sha256"] + ASSUMED,
                   trace_sha256=last["trace_sha256"] + ASSUMED)
    return rows


def needed(blocks, vsup, thresholds, imax, calls=CALLS):
    """Return (the shortest assumed trace that settles, or None) for a copy open only for continuation."""
    freq = float(blocks[0]["fref_hz"])
    # One block beyond TAU_MAX lets even the last recorded checkpoint serve as the call.
    for k in range(1, math.ceil(bench.TAU_MAX * freq / stride(freq)) + 2):
        rows = extended(blocks, k)
        if dict(zip(sustained.POINT, sustained.point(rows, vsup, thresholds, imax, **calls)))["settled"]:
            return rows
    return None


def verdicts(path):
    with path.open() as fh:
        return {(r["corner_tag"], float(r["fref_hz"]), r["sign"]): r["verdict"] for r in csv.DictReader(fh)}


def screen(path, extreme_margin=False):
    """`extreme_margin` screens under the RECORD-017 candidate margin as well, which no grid of record uses."""
    calls = dict(CALLS, extreme_margin=extreme_margin)
    grid = {bench.d.tag_of(c): c for c in bench.corners()}
    thresholds, imax = bench.load_thresholds(), bench.load_imax()
    found, assumed = [], []
    graded, longest = [], {}
    for blocks in sustained.read_traces(path):
        tag = blocks[0]["corner_tag"]
        p = dict(zip(sustained.POINT, sustained.point(blocks, grid[tag][4], thresholds[tag], imax[tag], **calls)))
        graded.append((blocks, p))
        # As in the grid, the longest completed, drive-verified run speaks for its width.
        if p["run_status"] == "pass" and not p["bad_drive_cycles"]:
            key = tuple(p[k] for k in WIDTH)
            longest[key] = max(longest.get(key, 0.), float(p["tstop_s"]))
    for blocks, p in graded:
        tag = p["corner_tag"]
        if p["evidence"] != OPEN or float(p["tstop_s"]) < longest[tuple(p[k] for k in WIDTH)]:
            continue
        rows = needed(blocks, grid[tag][4], thresholds[tag], imax[tag], calls)
        freq = float(p["fref_hz"])
        found.append([tag, freq, p["sign"], p["start"], p["tau_frac"], "%.6g" % (float(p["tstop_s"]) * 1e6),
                      "%.6g" % (float(rows[0]["tstop_s"]) * 1e6) if rows else "NA"])
        assumed.extend(rows or [])
    with tempfile.TemporaryDirectory() as tmp:
        merged, points, now, then = (Path(tmp) / n for n in ("all.csv", "p.csv", "now.csv", "then.csv"))
        sustained.replay(path, points, now, **calls)
        shutil.copyfile(path, merged)
        with path.open(newline="") as fh:
            header = next(csv.reader(fh))
        with merged.open("a", newline="") as fh:
            fh.write("\n")     # ends a last record saved without a newline; the reader skips a blank line
            csv.writer(fh, lineterminator="\n").writerows([row[c] for c in header] for row in assumed)
        sustained.replay(merged, points, then, **calls)
        before, after = verdicts(now), verdicts(then)
    return sorted([tag, "%g" % freq, *rest, before[tag, freq, rest[0]], after[tag, freq, rest[0]]]
                  for tag, freq, *rest in found), before, after


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("checkpoints", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--measured-extreme", action="store_true",
                        help="screen under the RECORD-017 candidate margin as well; row_verdict is then the "
                             "candidate grid's verdict, which is no grid of record")
    args = parser.parse_args()
    with sustained.screen_output(args.checkpoints, args.out) as out:
        rows, before, after = screen(args.checkpoints, args.measured_extreme)
        bench.r3.write_csv(out, COLUMNS, rows)
    traces = Counter(r[1] for r in rows)
    for freq in bench.FREFS:
        passes = [sum(v == "pass" for (_, f, _), v in grid.items() if f == freq) for grid in (before, after)]
        print("%g Hz: %d copies open for continuation, %d would settle; %d rows pass, %d if confirmed" % (
            freq, traces["%g" % freq], sum(r[1] == "%g" % freq and r[6] != "NA" for r in rows), *passes))


if __name__ == "__main__":
    main()
