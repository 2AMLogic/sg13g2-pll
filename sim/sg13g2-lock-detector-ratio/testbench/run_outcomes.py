#!/usr/bin/env python3
"""Tabulate what each saved sign-trace shows under the grid's calls and under the measured-extreme candidate.

One row per sign-trace, in corner order. The grid's calls are the RECORD-004 rule with the
RECORD-013 cycle-boundary call and the RECORD-014 checkpoint-drift call; the candidate adds
RECORD-017's measured-extreme margin. The table grades no trip and runs no simulator.

  run_outcomes.py <checkpoints.csv> <outcomes.csv> [--decay-refusals]

  grid_settled, grid_evidence, candidate_settled, candidate_evidence
                    sustained.point under each set of calls
  max_tau_us        largest resolved decay time of the trace
  call_us           end of the checkpoint or cycle that supports the candidate's settled grade
  after_us          recorded time after it
  projected_mv      travel that a bounded call projects; NA for a moving-away call
  approach_mv       largest later approach of a checkpoint mean to the flipping threshold; NA likewise
  end_margin_mv     distance of the last checkpoint mean from the flipping threshold of the final rail
  prefix_calls, prefix_contradicted
                    candidate prefix calls (prefix_check.prefixes), and those whose continuation leaves the rail
  first_prefix_us   end of the earliest prefix the candidate settles
  unguarded_calls, unguarded_contradicted
                    the same two counts with the candidate's 50 mV guard removed
  left_rail_us      end of the first checkpoint that is not wholly on the rail the trace started on, NA if none

--decay-refusals writes another table instead: the sign-traces that the candidate refuses because a
resolved decay time on the final rail exceeds TAU_MAX, and when in the run that happened.
  over_bound        resolved decay times above TAU_MAX, of `resolved` on the final rail
  first_over_us, last_over_us
                    end of the first and of the last checkpoint triple that gave one
  last_over_drift_mv
                    VWIN change over the last interval of that last triple
  max_within_us     largest resolved decay time that is within TAU_MAX
  final_tau_us      last resolved decay time of the trace
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import prefix_check  # noqa: E402
import run_tbr as bench  # noqa: E402
import sustained  # noqa: E402

COLUMNS = ["corner_tag", "fref_hz", "sign", "start", "tau_frac", "ran_us", "run_status", "cycles_observed",
           "bad_drive_cycles", "state", "rail_switches", "grid_settled", "grid_evidence", "candidate_settled",
           "candidate_evidence", "max_tau_us", "call_us", "after_us", "projected_mv", "approach_mv", "end_margin_mv",
           "prefix_calls", "prefix_contradicted", "first_prefix_us", "unguarded_calls", "unguarded_contradicted",
           "left_rail_us"]
STARTED = {"charged": "IN", "discharged": "OUT"}


def outcome(blocks, vsup, thresholds, imax):
    how = dict(cycle_calls=True, checkpoint_drift=True)
    grid, cand = (dict(zip(sustained.POINT, sustained.point(blocks, vsup, thresholds, imax, extreme_margin=e, **how)))
                  for e in (False, True))
    first = blocks[0]
    freq = float(first["fref_hz"])
    us = 1e6 / freq
    seen = [b for b in blocks if b["vwin_final_avg_v"] != "NA"]
    ends, means = [int(b["end_cycle"]) for b in seen], [float(b["vwin_final_avg_v"]) for b in seen]
    call = after = projected = approach = margin = "NA"
    state = cand["state"]
    if means and state in ("IN", "OUT"):
        # IN flips where VWIN falls to the lower threshold, OUT where it rises to the upper one.
        toward, limit = (-1, thresholds[1]) if state == "IN" else (1, thresholds[0])
        margin = "%.1f" % (toward * (limit - means[-1]) * 1e3)
        if cand["settled"]:
            held = float(cand["confirmed_for_us"])
            call, after = "%.1f" % (ends[-1] * us - held), "%.1f" % held
            k = min(range(len(ends)), key=lambda i: abs((ends[-1] - ends[i]) * us - held))
            if "bounded" in cand["evidence"] and k:
                # Both opt-in bounded calls take the drift over the checkpoint, the RECORD-004 call over two cycles.
                plain = cand["evidence"].startswith("bounded call")
                earlier, span = ((float(seen[k]["vwin_prev_avg_v"]), 2) if plain else
                                 (means[k - 1], ends[k] - ends[k - 1]))
                drift = max(abs(means[k] - earlier), bench.DRIFT_RES)
                projected = "%.2f" % (drift * bench.TAU_MAX * freq / span * 1e3)
                approach = "%.2f" % (max(toward * (m - means[k]) for m in means[k:]) * 1e3)
    counts, earliest = [], "NA"
    for guard in (None, 0.0):
        calls = [(held, left) for made, held, left in prefix_check.prefixes(
            blocks, vsup, thresholds, imax, True, True, guard) if made]
        counts += [len(calls), sum(not held for held, _ in calls)]
        if guard is None and calls:
            earliest = "%.1f" % ((int(blocks[-1]["end_cycle"]) - max(left for _, left in calls)) * us)
    off = [int(b["end_cycle"]) for b in seen if sustained.block_rail(b, vsup) != STARTED[first["start"]]]
    return [first[c] for c in COLUMNS[:5]] + [
        "%.6g" % (float(first["tstop_s"]) * 1e6), grid["run_status"], grid["cycles_observed"],
        grid["bad_drive_cycles"], state, grid["rail_switches"], grid["settled"], grid["evidence"], cand["settled"],
        cand["evidence"], cand["max_effective_tau_us"], call, after, projected, approach, margin,
        counts[0], counts[1], earliest, counts[2], counts[3], "%.1f" % (off[0] * us) if off else "NA"]


DECAY_COLUMNS = ["corner_tag", "fref_hz", "sign", "start", "tau_frac", "ran_us", "max_tau_us", "resolved", "over_bound",
                 "first_over_us", "last_over_us", "last_over_drift_mv", "max_within_us", "final_tau_us"]
DECAY_REFUSED = "40 us decay bound unsupported on final rail"


def decay_refusals(path):
    grid = {bench.d.tag_of(c): c for c in bench.corners()}
    thresholds, imax = bench.load_thresholds(), bench.load_imax()
    rows = []
    for blocks in sustained.read_traces(path):
        first = blocks[0]
        tag, freq = first["corner_tag"], float(first["fref_hz"])
        vsup = grid[tag][4]
        obs = dict(zip(sustained.POINT, sustained.point(blocks, vsup, thresholds[tag], imax[tag], cycle_calls=True,
                                                        checkpoint_drift=True, extreme_margin=True)))
        if obs["evidence"] != DECAY_REFUSED:
            continue
        calls = [sustained.CheckpointCall(int(b["end_cycle"]), sustained.block_rail(b, vsup), "", "",
                                          float(b["vwin_final_avg_v"]), 0., 0)
                 for b in blocks if b["vwin_final_avg_v"] != "NA"]
        # As in confirm_final_rail: only triples that lie wholly on the final rail.
        since = 1 + max((i for i, c in enumerate(calls) if c.rail != calls[-1].rail), default=-1)
        taus = {i: tau for i, tau in sustained.decay_times(calls, freq).items() if i >= since + 2}
        over = [i for i, tau in taus.items() if tau > bench.TAU_MAX]
        within = [tau for tau in taus.values() if tau <= bench.TAU_MAX]
        rows.append([first[c] for c in DECAY_COLUMNS[:5]] + [
            "%.6g" % (float(first["tstop_s"]) * 1e6), obs["max_effective_tau_us"], len(taus), len(over),
            "%.1f" % (calls[over[0]].stop / freq * 1e6), "%.1f" % (calls[over[-1]].stop / freq * 1e6),
            "%.2f" % (abs(calls[over[-1]].mean - calls[over[-1] - 1].mean) * 1e3),
            "%.1f" % (max(within) * 1e6) if within else "NA", "%.1f" % (taus[max(taus)] * 1e6)])
    return sorted(rows, key=lambda r: (float(r[1]), *map(str, r)))


def table(path):
    grid = {bench.d.tag_of(c): c for c in bench.corners()}
    thresholds, imax = bench.load_thresholds(), bench.load_imax()
    rows = []
    for blocks in sustained.read_traces(path):
        tag = blocks[0]["corner_tag"]
        rows.append(outcome(blocks, grid[tag][4], thresholds[tag], imax[tag]))
    # Two solver settings of one width stay apart through their run status and length.
    return sorted(rows, key=lambda r: (float(r[1]), *map(str, r)))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("checkpoints", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--decay-refusals", action="store_true",
                        help="tabulate the traces that the candidate refuses for their resolved decay time")
    args = parser.parse_args()
    if args.decay_refusals:
        with sustained.screen_output(args.checkpoints, args.out) as out:
            rows = decay_refusals(args.checkpoints)
            bench.r3.write_csv(out, DECAY_COLUMNS, rows)
        print("%d sign-traces refused for a resolved decay time above %g us" % (len(rows), bench.TAU_MAX * 1e6))
        return
    with sustained.screen_output(args.checkpoints, args.out) as out:
        rows = table(args.checkpoints)
        bench.r3.write_csv(out, COLUMNS, rows)
    print("%d sign-traces, %d completed, %d settled by the grid's calls, %d by the candidate" % (
        len(rows), sum(r[6] == "pass" for r in rows), sum(r[11] for r in rows), sum(r[13] for r in rows)))


if __name__ == "__main__":
    main()
