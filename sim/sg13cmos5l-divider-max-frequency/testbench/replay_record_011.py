#!/usr/bin/env python3
"""Rebuild RECORD-011's cumulative bounds (RECORD-010 plus new runs) offline.

    python3 -IB replay_record_011.py

Each design's `record-011/` holds only what RECORD-010 lacks: one report and
receipt (or shard map) per new launch, named `<phase>-<tag>.*`, the edge
artifacts and phase rows of the newly measured units, and the cumulative unit
manifest and deck hashes. Check every new row against its launch and worker
report, overlay it on the unchanged RECORD-010 archive, re-merge under the
common worker-input manifest and require the archived bounds byte for byte.
Prints one CSV row per design/corner/code, as replay_record_010.py does.
"""

import csv
import json
import shutil
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))  # python3 -I: no script dir
import replay_record_010 as r010  # noqa: E402
from collect_maxfreq import CSV_COLS, comparison_verdict, do_merge  # noqa: E402
from comparison_evidence import ComparisonInputs, batch_jobs, worker_evidence  # noqa: E402
from frontends.swallow_evidence import first_departing_stages  # noqa: E402

PHASES = ("coarse", "refine", "firstfail")
MERGED = ("max-freq-by-corner.csv", "maxfreq.csv", "brackets.json")


def read_rows(path):
    if not path.is_file():
        return {}
    with path.open(newline="") as stream:
        return {row["unit"]: row for row in csv.DictReader(stream)}


def verify_new_rows(archive, phase):
    """Bind each new row to exactly one of the phase's new launches."""
    rows = read_rows(archive / "corners" / f"maxfreq-{phase}.csv")
    proven = set()
    for path in sorted(archive.glob(f"{phase}-*.report.json")):
        report = json.loads(path.read_bytes())
        jobs = batch_jobs(report, archive, receipt_prefix=path.name.removesuffix("report.json"))
        for unit in report["units"]:
            uid = unit["id"]
            if uid not in rows or uid not in jobs:
                continue
            art = json.loads((archive / "corners" / f"edges_{uid}.json").read_bytes())
            proof = art.get("worker_inputs", {})
            if proof.get("job_id") != jobs[uid]:
                continue
            if (uid in proven or unit["status"] != "pass" or rows[uid]["unit_status"] != "pass"
                    or proof != worker_evidence(unit, jobs[uid], archive)
                    or any(art[k] != unit[k]
                           for k in ("deck_sha256", "engine_version", "duration_s"))):
                raise ValueError(f"{uid}: new row disagrees with {path.name}")
            proven.add(uid)
    if proven != set(rows):
        raise ValueError(f"{archive}: {phase} rows without a launch: {sorted(set(rows) - proven)}")
    return rows


def overlay(design, out, *, frontends=HERE / "frontends"):
    """Write RECORD-010's corners with RECORD-011's new measurements on top."""
    archive = frontends / design / "record-011"
    shutil.copytree(frontends / design / "record-010" / "corners", out)
    for path in (archive / "corners").glob("edges_*.json"):
        target = out / path.name
        if target.is_file() and json.loads(target.read_bytes())["unit_status"] == "pass":
            raise ValueError(f"{design}/{path.name}: would replace a RECORD-010 measurement")
        shutil.copyfile(path, target)
    for phase in PHASES:
        new = verify_new_rows(archive, phase)
        if not new:
            continue
        rows = read_rows(out / f"maxfreq-{phase}.csv")
        rows.update(new)
        cols = CSV_COLS.split(",")
        lines = [CSV_COLS, *(",".join(row[c] for c in cols) for row in rows.values())]
        (out / f"maxfreq-{phase}.csv").write_text("\n".join(lines) + "\n")


def replay(design, scratch, *, frontends=HERE / "frontends"):
    # RECORD-010's own checks first: the overlay must start from an intact archive.
    list(r010.replay(design, scratch / "record-010", frontends=frontends))
    archive = frontends / design / "record-011"
    corners = scratch / f"{design}-overlay"
    overlay(design, corners, frontends=frontends)
    results = scratch / design
    results.mkdir()
    snapshot = "swallow_sized" if design == "committed" else design
    expected = ComparisonInputs(archive, r010.MANIFEST,
                                dut_path=r010.SNAPSHOTS / f"divider_chain_{snapshot}.spice")
    do_merge(results, corners, archive, expected, output_corners=results)
    for name in MERGED:
        if (results / name).read_bytes() != (archive / "corners" / name).read_bytes():
            raise ValueError(f"{design}: replayed {name} differs from the archive")

    stages = {}
    for uid, row in read_rows(corners / "maxfreq-firstfail.csv").items():
        if row["unit_status"] != "pass":
            continue
        art = json.loads((corners / f"edges_{uid}.json").read_bytes())
        expected.verify("firstfail", uid, row["deck_sha256"], art.get("worker_inputs", {}))
        if comparison_verdict(art, expected.units[uid]) != art["verdict"]:
            raise ValueError(f"{design}/{uid}: verdict differs from archived crossings")
        departing = first_departing_stages(art["stage_counts"], art["n_nominal"])
        if departing != art["first_departing_stage_per_period"]:
            raise ValueError(f"{design}/{uid}: first departing stage differs")
        key = (art["mos_corner"], float(art["temp_c"]), float(art["vdd_v"]),
               art["n_nominal"], art["fin_mhz"])
        stages[key] = departing

    for cell in json.loads((results / "brackets.json").read_text())["cells"]:
        first = cell["first_fail_mhz"]
        key = (cell["mos"], float(cell["temp"]), float(cell["vdd"]), cell["n_nominal"], first)
        departing = sorted({s for s in stages.get(key, ()) if s})
        yield (design, cell["mos"], cell["temp"], cell["vdd"], cell["n_nominal"],
               cell["last_exact_mhz"], first, cell.get("observed_fail_mhz"),
               cell.get("resolution_mhz"),
               " ".join(f"{f:g}" for f in cell.get("recovered_exact_mhz", [])),
               len(cell["missing_coarse_mhz"]), len(cell["refine_mhz"]), " ".join(departing))


def main():
    with tempfile.TemporaryDirectory() as scratch:
        rows = [row for design in r010.DESIGNS for row in replay(design, Path(scratch))]
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(("design", "mos_corner", "temp_c", "vdd_v", "n_nominal", "last_exact_mhz",
                     "first_fail_mhz", "observed_fail_mhz", "resolution_mhz",
                     "recovered_exact_mhz", "missing_coarse", "pending_refine",
                     "first_departing_stage"))
    writer.writerows(rows)


if __name__ == "__main__":
    main()
