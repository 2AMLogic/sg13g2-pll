#!/usr/bin/env python3
"""Reduce the VCO grid's `klt sim` reports to per-point results and windows.

    reduce.py --collect <workdir>   # copy run.sh's reports into reports/grid-34262859/
    reduce.py                       # rewrite corners/ from the committed reports

Units the first submission did not return are filled from the `topup*`
reports; the partial reduction of RECORD-003 stays in corners/grid-34262859/.
A report whose recorded DUT, model or OSDI hashes are not those of its arm and
of this campaign (`model-inputs.json`) stops the reduction.

The swing and period-agreement rules and the three readings of a common window
are those of the sibling reference bench, 2AMLogic/sg13cmos5l-pll
`sim/sg13cmos5l-vco-range/testbench/analyze.py` at d399bc44. Two differences:
every declared PVT point and band takes part (one with no usable result empties
the intersection instead of dropping out of it), and a point with no result is
split into `no-oscillation` (the simulator finished) and `incomplete` (it did
not, or the unit is missing). No simulation.
"""
import csv
import gzip
import hashlib
import json
import shutil
import sys
from collections import Counter, defaultdict
from pathlib import Path

import gen

BENCH = Path(__file__).resolve().parent.parent
REPORTS = BENCH / "reports/grid-34262859"
OUT = BENCH / "corners/grid-34262859-complete"
MODEL_INPUTS = BENCH / "testbench/model-inputs.json"
ARMS = ("sch", "ext")
BANDS = ("00", "01", "10", "11")
PAIRED = {"tt": "typ", "ss": "wcs", "ff": "bcs", "sf": "typ", "fs": "typ"}
EVERYTHING = [[0.0, 1e9]]


def collect(work):
    REPORTS.mkdir(parents=True, exist_ok=True)
    for request in sorted(work.glob("*.request.json")):
        name = request.name.removesuffix(".request.json")
        shutil.copy(request, REPORTS / request.name)
        # `--attach ... --collect-partial` output wins: a client stopped mid-run
        # can leave a truncated report under out/.
        report = work / "collect" / name / "report.json"
        if not report.is_file():
            report = work / "out" / name / "report.json"
        if report.is_file():
            data = gzip.compress(report.read_bytes(), compresslevel=9, mtime=0)
            (REPORTS / f"{name}.sim.json.gz").write_bytes(data)
            print("collected", name)
        else:
            print("NO REPORT", name)


def point_key(process, temp, params):
    return (process, float(temp), float(params["vsup"]), float(params["vc"]),
            f"{int(params['b1on'])}{int(params['b0on'])}")


def declared(name):
    """Every unit a committed request asks for."""
    req = json.loads((REPORTS / f"{name}.request.json").read_text())
    corners = req["corners"]
    names = corners["params"]
    rows = [dict(zip(names, values)) for values in zip(*names.values())]
    return [point_key(p["name"], t, row)
            for p in corners["process"] for t in corners["temperature_c"] for row in rows]


def judge(values, unit, vdd):
    """(verdict, MHz). Only `ok` is a settled, full-swing oscillation."""
    if unit is None:
        return "incomplete", None
    per, late = values.get("per4_s"), values.get("late4_s")
    finished = unit.get("engine_exit_code") == 0 and not unit.get("engine_killed_by_signal")
    if values.get("vhi_v") is None or values.get("vlo_v") is None:
        return "incomplete", None
    if not per or not late:
        return ("no-oscillation" if finished else "incomplete"), None
    freq = 4e-6 / late
    if values["vhi_v"] < 0.9 * vdd or values["vlo_v"] > 0.1 * vdd:
        return "partial-swing", freq
    if abs(per / late - 1) > 0.005:
        return "unsettled", freq
    return "ok", freq


def check_inputs(name, arm, environment):
    """Refuse a report that did not simulate this arm with the campaign's inputs.

    Corner coordinates alone cannot tell the arms, or two PDK installations,
    apart. The deck (`netlist_sha256`) differs between requests; every other
    entry of the netlist closure is the DUT.
    """
    dut = hashlib.sha256((gen.SNAP / f"{gen.ARMS[arm]}.spice").read_bytes()).hexdigest()
    models = json.loads(MODEL_INPUTS.read_text())
    deck = environment.get("netlist_sha256")
    recorded = {
        "DUT netlist": ([c["sha256"] for c in environment.get("netlist_closure", [])
                         if c["sha256"] != deck], [dut]),
        "staged model/OSDI inputs": (
            {m["name"]: m["sha256"] for m in environment.get("staged_model_inputs", [])},
            models),
        "preloaded OSDI objects": (
            {m["name"]: m["sha256"] for m in environment.get("osdi_preload", [])},
            {k: v for k, v in models.items() if k.endswith(".osdi")}),
    }
    wrong = [what for what, (got, want) in recorded.items() if got != want]
    if wrong:
        raise ValueError(f"{name}: not the {arm} arm's inputs: {', '.join(wrong)}")


def report_units(name, arm):
    """{point key: unit} of one collected report (empty if there is none)."""
    path = REPORTS / f"{name}.sim.json.gz"
    if not path.is_file():
        return {}
    report = json.loads(gzip.decompress(path.read_bytes()))
    check_inputs(name, arm, report.get("environment", {}))
    return {point_key(u["process"], u["temperature_c"], u["params"]): u
            for u in report["corners"]}


def measured(unit):
    return {m["name"]: m.get("value") for m in unit["measurements"]} if unit else {}


def load():
    """One row per declared unit.

    A `topup*` report (`topup.py`) supplies a unit only where the first
    submission has no result, so a measured failure is never replaced.
    """
    rows = []
    for arm in ARMS:
        for kind in ("main", "fill"):
            name = f"{kind}_{arm}"
            units = {key: (name, unit) for key, unit in report_units(name, arm).items()}
            for path in sorted(REPORTS.glob(f"topup*_{name}.sim.json.gz")):
                top = path.name.removesuffix(".sim.json.gz")
                for key, unit in report_units(top, arm).items():
                    old = units.get(key, (None, None))[1]
                    if judge(measured(old), old, key[2])[0] == "incomplete":
                        units[key] = (top, unit)
            for key in declared(name):
                source, unit = units.get(key, (None, None))
                values = measured(unit)
                process, temp, vdd, vctrl, band = key
                verdict, freq = judge(values, unit, vdd)
                rows.append({"arm": arm, "kind": kind, "process": process, "temp_c": temp,
                             "vdd": vdd, "vctrl": vctrl, "band": band, "verdict": verdict,
                             "freq_mhz": freq,
                             "sim_status": unit["status"] if unit else "missing",
                             "report": source,
                             **{k: values.get(k) for k in ("per4_s", "late4_s", "vhi_v", "vlo_v")}})
    return rows


def merge(intervals):
    out = []
    for lo, hi in sorted(intervals):
        if out and lo <= out[-1][1]:
            out[-1][1] = max(out[-1][1], hi)
        else:
            out.append([lo, hi])
    return out


def intersect(a, b):
    return merge([[max(x, u), min(y, v)] for x, y in a for u, v in b if max(x, u) <= min(y, v)])


def band_table(rows):
    """{(process, temp, vdd): {band: (lo, hi)}} over every point, plus notes."""
    groups = defaultdict(list)
    for r in rows:
        groups[(r["process"], r["temp_c"], r["vdd"]), r["band"]].append(r)
    table, notes = {}, []
    for (point, band), members in sorted(groups.items()):
        bands = table.setdefault(point, {})
        members.sort(key=lambda r: r["vctrl"])
        if any(r["verdict"] != "ok" for r in members):
            continue  # a band with any failed point offers nothing at that PVT point
        freqs = [r["freq_mhz"] for r in members]
        if freqs != sorted(freqs):
            notes.append((point, band))
        bands[band] = (min(freqs), max(freqs))
    return table, notes


def die(process):
    mos, _, res = process.partition("-res")
    return mos, res or PAIRED[mos]


def held(table, points, band):
    one = EVERYTHING
    for p in points:
        one = intersect(one, [list(table[p][band])] if band in table[p] else [])
    return one


def common(table):
    """The three readings of 'a range every corner supports'."""
    points = list(table)
    any_band = EVERYTHING
    for p in points:
        any_band = intersect(any_band, merge([list(v) for v in table[p].values()]))
    per_die = EVERYTHING
    for d in sorted({die(p[0]) for p in points}):
        mine = [p for p in points if die(p[0]) == d]
        per_die = intersect(per_die, merge([i for b in BANDS for i in held(table, mine, b)]))
    return {"band code re-chosen at every PVT point": any_band,
            "per frequency, one code per die held over T and VDD": per_die,
            "per frequency, one code for all dies, T and VDD":
                merge([i for b in BANDS for i in held(table, points, b)])}


def fmt(intervals):
    return ", ".join(f"{a:.2f} to {b:.2f}" for a, b in intervals) or "EMPTY"


def window_lines(rows):
    """Window statements for one arm and supply set.

    A common window needs every unit. With units missing, only the points that
    are fully simulated take part, and their intersection is an outer bound:
    adding the other points can only narrow it. So EMPTY is already final and
    anything else is "at most", never a supported range.
    """
    point = lambda r: (r["process"], r["temp_c"], r["vdd"])
    missing = {point(r) for r in rows if r["verdict"] == "incomplete"}
    total = len({point(r) for r in rows})
    used = [r for r in rows if point(r) not in missing]
    table, notes = band_table(used)
    lines = [f"PVT points: {total}, fully simulated: {len(table)}. Incomplete units: "
             f"{sum(r['verdict'] == 'incomplete' for r in rows)}."]
    if not table:
        return lines + ["", "No fully simulated point: **window not established**."]
    lines.append(f"Fully simulated points with no usable band: "
                 f"{sum(not v for v in table.values())}.")
    tops = {p: max(v[1] for v in b.values()) for p, b in table.items() if b}
    bottoms = {p: min(v[0] for v in b.values()) for p, b in table.items() if b}
    if tops:
        top, bottom = min(tops, key=tops.get), max(bottoms, key=bottoms.get)
        lines.append(f"Lowest band-top: {tops[top]:.2f} at {top}. "
                     f"Highest band-bottom: {bottoms[bottom]:.2f} at {bottom}.")
    lines.append("")
    for reading, window in common(table).items():
        if not missing:
            lines.append(f"- {reading}: **{fmt(window)}**")
        elif not window:
            lines.append(f"- {reading}: **EMPTY** (already empty over the fully simulated points)")
        else:
            lines.append(f"- {reading}: **not established**; at most {fmt(window)}")
    return lines + [f"- not monotonic in VCTRL: {p} band {b}" for p, b in notes]


def summarize(rows):
    out = ["# VCO open-loop range, GDS 34262859: computed summary", "",
           "Generated by `testbench/reduce.py`. Frequencies in MHz.", "",
           "## Units", "", "| arm | verdict | units |", "|---|---|---:|"]
    counts = Counter((r["arm"], r["verdict"]) for r in rows)
    out += [f"| {a} | {v} | {n} |" for (a, v), n in sorted(counts.items())]
    for arm in ARMS:
        for label, supplies in (("all supplies", None), ("3.3 V only", [3.3]),
                                ("2.97 and 3.3 V", [2.97, 3.3])):
            sel = [r for r in rows if r["arm"] == arm and (not supplies or r["vdd"] in supplies)]
            out += ["", f"## {arm}, {label}", ""] + window_lines(sel)
    by = {(r["arm"], r["process"], r["temp_c"], r["vdd"], r["vctrl"], r["band"]): r for r in rows}
    ratios = [r["freq_mhz"] / by[("sch",) + k[1:]]["freq_mhz"] for k, r in by.items()
              if k[0] == "ext" and r["verdict"] == "ok" and by[("sch",) + k[1:]]["verdict"] == "ok"]
    if ratios:
        out += ["", "## Extracted / schematic frequency, points `ok` in both arms", "",
                f"{len(ratios)} points: min {min(ratios):.3f}, mean "
                f"{sum(ratios) / len(ratios):.3f}, max {max(ratios):.3f}."]
    return "\n".join(out) + "\n"


def main():
    if sys.argv[1:2] == ["--collect"]:
        collect(Path(sys.argv[2]))
    rows = load()
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / "results.csv", "w", newline="") as fh:
        writer = csv.DictWriter(fh, list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    (OUT / "summary.md").write_text(summarize(rows))


if __name__ == "__main__":
    main()
