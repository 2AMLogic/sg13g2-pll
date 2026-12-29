#!/usr/bin/env python3
"""Rebuild RECORD-008's coarse or endpoint CSV from archived evidence."""

import argparse
import csv
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))  # python3 -I: no script dir
from collect_maxfreq import CSV_COLS, bucket, csv_row, verdict_of  # noqa: E402

FRONTENDS = HERE / "frontends"
LANDED = FRONTENDS / "tspc_mstg_xd2"
COARSE = LANDED / "record-008"
SIZED = FRONTENDS / "dynamic_tg_sized"
PERIODS_PER_UNIT = 5


def requested_units(request):
    return {deck["id"] for deck in json.loads(request.read_text())["decks"]}


def replay_job(inputs, archive, name, phase):
    request = inputs / f"{name}.request.json"
    report = json.loads((archive / f"{name}.report.json").read_text())
    receipt = json.loads((archive / f"run-{name}/batch-receipt.json").read_text())
    report_job = report["environment"]["remote"]["job_id"]
    receipt_job = receipt["job_id"]
    if not receipt_job or report_job != receipt_job:
        raise ValueError(f"{name}: report job ID {report_job!r} does not match "
                         f"receipt job ID {receipt_job!r}")

    units = report["units"]
    requested = requested_units(request)
    if len(units) != len(requested) or {unit["id"] for unit in units} != requested:
        raise ValueError(f"{name}: report units differ from the requested grid")

    for unit in units:
        uid = unit["id"]
        path = archive / "corners" / f"edges_{uid}.json"
        art = json.loads(path.read_text())
        if (art["unit"], art["phase"], art["deck_sha256"], art["unit_status"], art["duration_s"]) != (
                uid, phase, unit["deck_sha256"], unit["status"], unit["duration_s"]):
            raise ValueError(f"{path}: edge artifact disagrees with the job report")
        n = art["n_nominal"]
        _, scored = bucket(art["clk_edge_times_s"], art["fb_edge_times_s"], n,
                           art["t_settle_s"], art["t_score_end_s"])
        verdict = verdict_of(unit["status"], scored, n)
        if len(scored) != PERIODS_PER_UNIT or verdict not in {"exact", "miscount"}:
            raise ValueError(f"{uid}: expected {PERIODS_PER_UNIT} scored periods, got "
                             f"{len(scored)} and {verdict}")
        art.update(verdict=verdict, scored_periods=scored,
                   counts=[period["count"] for period in scored],
                   first_bad_period=next((p["j"] for p in scored if p["count"] != n), None))
        yield art


def coarse_replay():
    # Keep RECORD-007's row order. A retry supersedes only its interrupted
    # rows here, and the three previously absent corners append in collection order.
    with (LANDED / "corners/maxfreq-coarse.csv").open(newline="") as f:
        rows = {row["unit"]: (",".join(row.values()), row["verdict"]) for row in csv.DictReader(f)}
    for corner in ("tt27c", "tt2v97", "fs27c", "ss27c"):
        for art in replay_job(LANDED, COARSE, f"coarse_{corner}", "coarse"):
            uid = art["unit"]
            if uid in rows and rows[uid][1] != "engine-error":
                raise ValueError(f"{uid}: retry would replace a scored coarse result")
            rows[uid] = csv_row(art), art["verdict"]
    if rows.keys() != requested_units(LANDED / "coarse.request.json"):
        raise ValueError("coarse archive units differ from the full request")
    return [line for line, _ in rows.values()], Counter(verdict for _, verdict in rows.values())


def detail_replay():
    units = list(replay_job(SIZED, SIZED, "detail", "detail"))
    return map(csv_row, units), Counter(art["verdict"] for art in units)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=("coarse", "detail"))
    args = parser.parse_args()
    rows, verdicts = coarse_replay() if args.phase == "coarse" else detail_replay()
    print("\n".join([CSV_COLS, *rows]))
    counts = ", ".join(f"{count} {verdict}" for verdict, count in sorted(verdicts.items()))
    print(f"{args.phase}: {sum(verdicts.values())} units ({counts})", file=sys.stderr)


if __name__ == "__main__":
    main()
