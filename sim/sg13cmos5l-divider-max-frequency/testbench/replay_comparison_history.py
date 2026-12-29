#!/usr/bin/env python3
"""Replay the historical comparison observations in RECORD-009, one row per attempt."""

import csv
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))  # python -I
from collect_maxfreq import comparison_verdict  # noqa: E402
from comparison_evidence import (  # noqa: E402
    ComparisonInputs, WorkerHashesUnavailable, batch_jobs, worker_evidence,
)

FRONTENDS = HERE / "frontends"
REFERENCE = HERE / "maxfreq/staged_pdk.sha256.csv"


def replay(design, archive, inputs, edges, phase):
    """Read the job identity, check the deck and recount at the requested point."""
    expected = ComparisonInputs(FRONTENDS / design, REFERENCE)
    staged = ComparisonInputs(inputs, REFERENCE)
    if staged.includes != expected.includes:
        raise ValueError(f"{inputs}: staged DUT or PDK differs from {design}")
    request = json.loads((inputs / f"{phase}.request.json").read_text())
    report = json.loads((inputs / f"{phase}.report.json").read_text())
    run = inputs / f"run-{phase}"
    jobs = batch_jobs(report, run)
    if sorted(jobs) != sorted(deck["id"] for deck in request["decks"]):
        raise ValueError(f"{inputs}: report differs from the requested units")
    for unit in report["units"]:
        uid = unit["id"]
        art = json.loads((edges / f"edges_{uid}.json").read_text())
        if (art["unit"], art["deck_sha256"], art["duration_s"], art["unit_status"]) != (
                uid, unit["deck_sha256"], unit["duration_s"], unit["status"]):
            raise ValueError(f"{archive}/{uid}: edge artifact disagrees with the batch report")
        expected.verify_deck(phase, uid, unit["deck_sha256"])
        if inputs != expected.inputs:
            staged.verify_deck(phase, uid, unit["deck_sha256"])
        try:
            evidence = worker_evidence(unit, jobs[uid], run)
        except WorkerHashesUnavailable:
            closure = "provisional"
        else:
            expected.verify(phase, uid, unit["deck_sha256"], evidence)
            closure = "verified"
        verdict = comparison_verdict(art, expected.units[uid])
        yield (design, archive, jobs[uid], phase, uid, art["mos_corner"], art["temp_c"],
               art["vdd_v"], art["fin_mhz"], art["n_nominal"], len(art["counts"]),
               " ".join(map(str, art["counts"])), verdict, unit["deck_sha256"],
               expected.includes["divider_chain.spice"], closure)


def main():
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(("design", "archive", "job_id", "phase", "unit", "mos_corner", "temp_c",
                     "vdd_v", "fin_mhz", "n_nominal", "scored_periods", "counts", "verdict",
                     "deck_sha256", "staged_dut_sha256", "worker_closure"))
    for design in ("dynamic_tg", "tspc", "dynamic_tg_xd2", "tspc_xd2", "committed"):
        inputs = FRONTENDS / design
        writer.writerows(replay(design, "frontends/" + design, inputs, inputs / "corners", "detail"))
    for archive in ("compare640-r10", "compare640-r11"):
        base = HERE.parents[1] / "sg13cmos5l-klt-pex-signoff" / archive
        writer.writerows(replay("committed", archive, base / "schematic",
                                base / "results/schematic", "coarse"))


if __name__ == "__main__":
    main()
