#!/usr/bin/env python3
"""Rebuild RECORD-010's per-design bounds and first-failure stages offline.

    python3 -IB replay_record_010.py

For each comparison design, check the measurements against their batch
reports and launch assignments. The committed coarse phase retains only its
shard map and collected edge evidence. Re-merge the phase CSVs in scratch
with `collect_maxfreq.do_merge` under the common worker-input manifest,
recounting the archived crossings. The rebuilt bounds and brackets must equal
the archived bytes. Each first-failure unit is recounted the same way and its
first departing stage recomputed. Prints one CSV row per design/corner/code, including unfinished cells:
`missing_coarse` counts coarse frequencies without a measurement and
`pending_refine` counts refinement points without one.
"""

import csv
import json
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))  # python3 -I: no script dir
from collect_maxfreq import do_merge, verify_comparison_row  # noqa: E402
from comparison_evidence import ComparisonInputs, batch_jobs, shard_jobs, worker_evidence  # noqa: E402
from frontends.swallow_evidence import first_departing_stages  # noqa: E402

MANIFEST = HERE / "maxfreq/staged_pdk.sha256.csv"
SNAPSHOTS = HERE.parent / "netlist-snapshots"
DESIGNS = ("dynamic_tg", "tspc", "dynamic_tg_xd2", "tspc_xd2", "committed")
PHASES = ("coarse", "refine", "firstfail")
MERGED = ("max-freq-by-corner.csv", "maxfreq.csv", "brackets.json")
CELL_COLS = ("design", "mos_corner", "temp_c", "vdd_v", "n_nominal", "last_exact_mhz",
             "first_fail_mhz", "observed_fail_mhz", "resolution_mhz", "recovered_exact_mhz",
             "missing_coarse", "pending_refine", "first_departing_stage")


def read_rows(path):
    """A phase table's rows by unit. A missing table has none."""
    if not path.is_file():
        return {}
    rows = {}
    with path.open(newline="") as stream:
        for row in csv.DictReader(stream):
            if row["unit"] in rows:
                raise ValueError(f"{path}: duplicate unit {row['unit']}")
            rows[row["unit"]] = row
    return rows


def verify_archive_jobs(design, archive, phase, table):
    """Bind each measured row to its launch and any retained worker report."""
    report_path = archive / f"{phase}.report.json"
    if (design, phase) == ("committed", "coarse") and not report_path.exists():
        jobs = shard_jobs(archive / "coarse.batch-shards.json")
        units = None
    else:
        report = json.loads(report_path.read_bytes())
        jobs = batch_jobs(report, archive, receipt_prefix=f"{phase}.")
        units = {unit["id"]: unit for unit in report["units"]}

    with table.open(newline="") as stream:
        rows = list(csv.DictReader(stream))
    if len(rows) != len(jobs) or {row["unit"] for row in rows} != jobs.keys():
        raise ValueError(f"{table}: phase units differ from the batch assignments")
    for row in rows:
        uid = row["unit"]
        unit = units[uid] if units is not None else None
        if unit is not None and row["unit_status"] != unit["status"]:
            raise ValueError(f"{uid}: collected status disagrees with the batch report")
        if row["unit_status"] != "pass":
            continue
        art = json.loads((table.parent / f"edges_{uid}.json").read_bytes())
        proof = art.get("worker_inputs", {})
        if not jobs[uid] or proof.get("job_id") != jobs[uid]:
            raise ValueError(f"{uid}: collected job ID disagrees with the launch assignment")
        if unit is not None:
            if proof != worker_evidence(unit, jobs[uid], archive):
                raise ValueError(f"{uid}: collected worker inputs disagree with the batch report")
            if any(art[key] != unit[key] for key in ("deck_sha256", "engine_version", "duration_s")):
                raise ValueError(f"{uid}: collected result disagrees with the batch report")


def first_failure_stages(design, corners, expected, rows):
    """Verify each first-failure row like a bound row; key its departing stages."""
    stages = {}
    for row in rows:
        verify_comparison_row(expected, corners, row, "firstfail")
        if row["unit_status"] != "pass":
            continue
        uid = row["unit"]
        art = json.loads((corners / f"edges_{uid}.json").read_bytes())
        departing = first_departing_stages(art["stage_counts"], art["n_nominal"])
        if departing != art["first_departing_stage_per_period"]:
            raise ValueError(f"{design}/{uid}: first departing stage differs")
        key = (art["mos_corner"], float(art["temp_c"]), float(art["vdd_v"]),
               art["n_nominal"], art["fin_mhz"])
        stages[key] = departing
    return stages


def merged_cells(design, scratch, corners, archive):
    """Re-merge `corners` in scratch and yield one row per cell of `archive`.

    The path every comparison replay ends in. `corners` holds the phase tables
    and edge evidence to merge. `archive` holds the generated manifest and
    deck hashes, and in its own `corners/` the merged bytes to reproduce.
    """
    results = scratch / design
    results.mkdir(parents=True)
    snapshot = "swallow_sized" if design == "committed" else design
    expected = ComparisonInputs(archive, MANIFEST,
                                dut_path=SNAPSHOTS / f"divider_chain_{snapshot}.spice")
    do_merge(results, corners, archive, expected, output_corners=results)
    for name in MERGED:
        if (results / name).read_bytes() != (archive / "corners" / name).read_bytes():
            raise ValueError(f"{design}: replayed {name} differs from the archive")

    stages = first_failure_stages(
        design, corners, expected, read_rows(corners / "maxfreq-firstfail.csv").values())

    for cell in json.loads((results / "brackets.json").read_text())["cells"]:
        first = cell["first_fail_mhz"]
        departing = []
        if first is not None:
            key = (cell["mos"], float(cell["temp"]), float(cell["vdd"]), cell["n_nominal"], first)
            departing = sorted({s for s in stages.get(key, ()) if s})
        yield (design, cell["mos"], cell["temp"], cell["vdd"], cell["n_nominal"],
               cell["last_exact_mhz"], first, cell.get("observed_fail_mhz"),
               cell.get("resolution_mhz"),
               " ".join(f"{f:g}" for f in cell.get("recovered_exact_mhz", [])),
               len(cell["missing_coarse_mhz"]), len(cell["refine_mhz"]), " ".join(departing))


def replay(design, scratch, *, frontends=HERE / "frontends"):
    archive = frontends / design / "record-010"
    corners = archive / "corners"
    for phase in PHASES:
        table = corners / f"maxfreq-{phase}.csv"
        if table.is_file():
            verify_archive_jobs(design, archive, phase, table)
    yield from merged_cells(design, scratch, corners, archive)


def write_cells(replay_design):
    """Replay every design in one scratch directory, then print the cell table."""
    with tempfile.TemporaryDirectory() as scratch:
        rows = [row for design in DESIGNS for row in replay_design(design, Path(scratch))]
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(CELL_COLS)
    writer.writerows(rows)


def main():
    write_cells(replay)


if __name__ == "__main__":
    main()
