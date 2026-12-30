#!/usr/bin/env python3
"""Rebuild RECORD-010's per-design bounds and first-failure stages offline.

    python3 -IB replay_record_010.py

For each comparison design, the archived phase CSVs are re-merged in scratch
with `collect_maxfreq.do_merge` under the common worker-input manifest (every
row is recounted from its archived crossings and checked against the worker's
DUT, model, OSDI and deck hashes). The rebuilt bounds and brackets must equal
the archived bytes. Each first-failure unit is recounted the same way and its
first departing stage recomputed. Prints one CSV row per design/corner/code, including unfinished cells:
`missing_coarse` counts coarse frequencies without a measurement and
`pending_refine` counts refinement points without one.
"""

import csv
import json
import shutil
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))  # python3 -I: no script dir
from collect_maxfreq import comparison_verdict, do_merge  # noqa: E402
from comparison_evidence import ComparisonInputs  # noqa: E402
from frontends.swallow_evidence import first_departing_stages  # noqa: E402

MANIFEST = HERE / "maxfreq/staged_pdk.sha256.csv"
SNAPSHOTS = HERE.parent / "netlist-snapshots"
DESIGNS = ("dynamic_tg", "tspc", "dynamic_tg_xd2", "tspc_xd2", "committed")


def replay(design, scratch):
    archive = HERE / "frontends" / design / "record-010"
    inputs, results = scratch / design / "inputs", scratch / design / "results"
    corners = results / "corners"
    (inputs / "decks").mkdir(parents=True)
    corners.mkdir(parents=True)
    snapshot = "swallow_sized" if design == "committed" else design
    shutil.copyfile(SNAPSHOTS / f"divider_chain_{snapshot}.spice",
                    inputs / "decks/divider_chain.spice")
    for path in archive.iterdir():
        if path.is_file():
            shutil.copyfile(path, inputs / path.name)
    for path in (archive / "corners").glob("maxfreq-*.csv"):
        shutil.copyfile(path, corners / path.name)
    for path in (archive / "corners").glob("edges_*.json"):
        shutil.copyfile(path, corners / path.name)
    expected = ComparisonInputs(inputs, MANIFEST)
    do_merge(results, corners, inputs, expected)
    for name in ("max-freq-by-corner.csv", "maxfreq.csv"):
        if (corners / name).read_bytes() != (archive / "corners" / name).read_bytes():
            raise ValueError(f"{design}: replayed {name} differs from the archive")
    if (results / "brackets.json").read_bytes() != (archive / "corners/brackets.json").read_bytes():
        raise ValueError(f"{design}: replayed brackets.json differs from the archive")

    stages = {}
    path = archive / "corners/maxfreq-firstfail.csv"
    if path.is_file():
        with path.open(newline="") as stream:
            for row in csv.DictReader(stream):
                uid = row["unit"]
                art = json.loads((corners / f"edges_{uid}.json").read_text())
                expected.verify("firstfail", uid, row["deck_sha256"], art.get("worker_inputs", {}))
                if comparison_verdict(art, expected.units[uid]) != art["verdict"]:
                    raise ValueError(f"{design}/{uid}: verdict differs from archived crossings")
                departing = first_departing_stages(art["stage_counts"], art["n_nominal"])
                if departing != art["first_departing_stage_per_period"]:
                    raise ValueError(f"{design}/{uid}: first departing stage differs")
                key = (art["mos_corner"], float(art["temp_c"]), float(art["vdd_v"]),
                       art["n_nominal"], art["fin_mhz"])
                stages[key] = departing

    cells = json.loads((results / "brackets.json").read_text())["cells"]
    for cell in cells:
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


def main():
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(("design", "mos_corner", "temp_c", "vdd_v", "n_nominal", "last_exact_mhz",
                     "first_fail_mhz", "observed_fail_mhz", "resolution_mhz",
                     "recovered_exact_mhz", "missing_coarse", "pending_refine",
                     "first_departing_stage"))
    with tempfile.TemporaryDirectory() as scratch:
        for design in DESIGNS:
            writer.writerows(replay(design, Path(scratch)))


if __name__ == "__main__":
    main()
