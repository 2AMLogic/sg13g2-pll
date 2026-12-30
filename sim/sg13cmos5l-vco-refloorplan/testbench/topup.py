#!/usr/bin/env python3
"""Write `klt sim` requests for the grid units that have no result yet (#759).

Usage: topup.py <workdir>

The units are those `reduce.py` marks `incomplete` in the committed reports.
Decks, netlists, measurements and options come from `gen.py`; only the corner
lists are narrowed, so `reduce.py` can fill each unit from its new report.
Needs PDK_ROOT, as `gen.py` does.
"""
import json
import sys
from collections import defaultdict
from pathlib import Path

import gen
import reduce

UNITS_PER_HOST = 105  # the shard size of the first submission


def cells(rows):
    """[(processes, temps, params rows)] covering exactly the given units."""
    missing = defaultdict(list)
    for r in rows:
        band = r["band"]
        missing[r["process"], r["temp_c"]].append(
            (r["vdd"], r["vctrl"], int(band[1]), int(band[0])))
    temps = defaultdict(list)  # (process, params rows) -> temperatures
    for (process, temp), params in missing.items():
        temps[process, tuple(sorted(params))].append(int(temp))
    groups = defaultdict(list)  # (temperatures, params rows) -> processes
    for (process, params), at in temps.items():
        groups[tuple(sorted(at)), params].append(process)
    return [(sorted(processes), list(at), list(params))
            for (at, params), processes in sorted(groups.items())]


def bundles():
    """Every process bundle of the first submission, by name."""
    reports = (reduce.REPORTS / f"{kind}_sch.request.json" for kind in ("main", "fill"))
    return {p["name"]: p for path in reports
            for p in json.loads(path.read_text())["corners"]["process"]}


def main():
    work = Path(sys.argv[1])
    work.mkdir(parents=True, exist_ok=True)
    rows = reduce.load()
    known = bundles()
    for arm, variant in gen.ARMS.items():
        for kind in ("main", "fill"):
            want = [r for r in rows if r["verdict"] == "incomplete"
                    and r["arm"] == arm and r["kind"] == kind]
            # Number past earlier rounds, so no collected report is overwritten.
            done = len(list(reduce.REPORTS.glob(f"topup*_{kind}_{arm}.request.json")))
            for n, (processes, temps, params) in enumerate(cells(want), done):
                units = len(processes) * len(temps) * len(params)
                gen.request(
                    work, f"topup{n:02d}_{kind}_{arm}",
                    {"": (variant, gen.netlist_text(variant))},
                    [known[p] for p in processes], temps,
                    {name: [row[i] for row in params]
                     for i, name in enumerate(("vsup", "vc", "b0on", "b1on"))},
                    hosts=-(-units // UNITS_PER_HOST))
                print(f"topup{n:02d}_{kind}_{arm}: {units} units")


if __name__ == "__main__":
    main()
