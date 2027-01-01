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

import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))  # python3 -I: no script dir
import replay_record_010 as r010  # noqa: E402
from collect_maxfreq import CSV_COLS  # noqa: E402
from comparison_evidence import batch_jobs, worker_evidence  # noqa: E402


def verify_new_rows(archive, phase):
    """Bind each new row to exactly one of the phase's new launches."""
    rows = r010.read_rows(archive / "corners" / f"maxfreq-{phase}.csv")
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
    for phase in r010.PHASES:
        new = verify_new_rows(archive, phase)
        if not new:
            continue
        rows = r010.read_rows(out / f"maxfreq-{phase}.csv")
        rows.update(new)
        cols = CSV_COLS.split(",")
        lines = [CSV_COLS, *(",".join(row[c] for c in cols) for row in rows.values())]
        (out / f"maxfreq-{phase}.csv").write_text("\n".join(lines) + "\n")


def replay(design, scratch, *, frontends=HERE / "frontends"):
    # RECORD-010's own checks first: the overlay must start from an intact archive.
    list(r010.replay(design, scratch / "record-010", frontends=frontends))
    corners = scratch / f"{design}-overlay"
    overlay(design, corners, frontends=frontends)
    yield from r010.merged_cells(design, scratch, corners, frontends / design / "record-011")


def main():
    r010.write_cells(replay)


if __name__ == "__main__":
    main()
