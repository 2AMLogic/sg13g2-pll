#!/usr/bin/env python3
"""Rebuild RECORD-007's all-code CSV on stdout from archived edge crossings."""

import csv
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))  # python3 -I: no script dir
from collect_maxfreq import CSV_COLS, bucket, csv_row, verdict_of  # noqa: E402

DUT = HERE / "frontends/tspc_mstg_xd2"


def archived_edges():
    """Use RECORD-006 order, then the four remainder reports in collection order."""
    edges = {}
    for name in ("corners", "corners-hot"):
        corner = DUT / name
        with (corner / "maxfreq-alln.csv").open() as f:
            for row in csv.DictReader(f):
                if row["verdict"] != "engine-error":
                    uid = row["unit"]
                    edges.setdefault(uid, corner / f"edges_{uid}.json")
    for shard in ("ff", "sf", "fs", "m40"):
        report = json.loads((DUT / f"alln_rest_{shard}.report.json").read_text())
        for unit in report["units"]:
            uid = unit["id"]
            if uid in edges:
                raise ValueError(f"{uid}: duplicate all-code result")
            edges[uid] = DUT / "corners-record-007" / f"edges_{uid}.json"

    request = json.loads((DUT / "alln.request.json").read_text())
    requested = {deck["id"] for deck in request["decks"]}
    if edges.keys() != requested:
        raise ValueError("archived all-code units differ from the requested grid")
    return edges


def main():
    rows = [CSV_COLS]
    for uid, path in archived_edges().items():
        art = json.loads(path.read_text())
        if art["unit"] != uid or art["phase"] != "alln":
            raise ValueError(f"{path}: expected archived all-code unit {uid}")
        _, scored = bucket(art["clk_edge_times_s"], art["fb_edge_times_s"],
                           art["n_nominal"], art["t_settle_s"], art["t_score_end_s"])
        verdict = verdict_of(art["unit_status"], scored, art["n_nominal"])
        if verdict != "exact" or len(scored) != 5:
            raise ValueError(f"{uid}: expected five exact periods, got {len(scored)} and {verdict}")
        art.update(verdict=verdict, scored_periods=scored,
                   counts=[period["count"] for period in scored], first_bad_period=None)
        rows.append(csv_row(art))
    print("\n".join(rows))


if __name__ == "__main__":
    main()
