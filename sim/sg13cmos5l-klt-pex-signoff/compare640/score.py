#!/usr/bin/env python3
"""Score the issue-#519 640 MHz schematic-vs-PEX divider comparison.

    python3 -I score.py [--root COMPARE640_DIR]

For each leg (`schematic`, `extracted`) and each of the four matched operating
points (N in {64, 127} at mos_tt/27 C/3.3 V and mos_tt/125 C/3.3 V, 640 MHz)
this reads what `collect_maxfreq.py` wrote into results/<leg>/maxfreq-coarse.csv,
each unit's archived ngspice stdout (results/<leg>/stdout-<unit>.txt) and the
`klt sim` deck reports, and requires all of:

  * the unit ran: report status `pass`, one deck report per leg with four
    units, and the fleet ran the deck this leg staged (`deck_sha256` equal to
    the generator's manifest, the staged file and the collector row). The
    included DUT must match the intended source for this leg byte for byte;
  * ngspice reports the point's analysis temperature in stdout. Its
    initial transient solution records all 26 latch voltages
    requested by this deck, and the counts and verdict recalculated from its
    CKIN/FB measurements agree with the collector row;
  * the collector's verdict is `exact` on at least SCORE_PERIODS = 4 settled
    FB periods, each holding exactly N rising CKIN edges in its half-open
    `[FB rise, next FB rise)` interval -- a hot N=127 period with 126 counts
    fails even if both legs agree;
  * both legs saw the same verdict at every point.

Exit 0 only when all eight leg/point results pass; prints one line per result
and writes results/summary.json. Stdlib only.
"""
import argparse
import csv
import hashlib
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[1] / "sg13cmos5l-divider-max-frequency"
sys.path.insert(0, str(BENCH / "testbench"))
import collect_maxfreq as collector

#: The two legs' DUT sources. `extracted` and `IC_MAP` are the defaults for
#: this directory's own (RECORD-006) comparison; `--extracted-dut` and
#: `--ic-map` point them at a successor's (issue #519), whose root then holds
#: its own `pex/`, `dut/`, `schematic/`, `extracted/` and `results/`. The
#: schematic leg is RECORD-003's repaired chain unless `--schematic-dut` names
#: the snapshot a design change regenerated (the sized first stage).
DUT_SOURCES = {
    "schematic": BENCH / "netlist-snapshots/divider_chain_repaired.spice",
    "extracted": HERE / "dut/divider_chain.pex.spice",
}
IC_MAP = HERE / "dut/ic-map.json"
POINTS = ((64, "mos_tt", 27, 640), (127, "mos_tt", 27, 640),
          (64, "mos_tt", 125, 640), (127, "mos_tt", 125, 640))
SCORE_PERIODS = collector.SCORE_PERIODS
IC_WARNING = "IC on non-existent node"


def uid(n, mos, temp, fmhz):
    return f"n{n}_{mos}_{temp}c_3v3_f{fmhz:04d}"


def load_csv(path):
    """Rows of a CSV keyed by unit id (`unit` in the collector's CSV, `id` in
    the generator's deck list)."""
    with open(path, newline="") as fh:
        rows = list(csv.DictReader(fh))
    return {(r.get("unit") or r.get("id")): r for r in rows}


def verify_initial_voltages(deck, log, dut_nodes, problems):
    """Check this deck's latch nodes against ngspice's initial transient table."""
    expected = {}
    for line in deck.lower().splitlines():
        if line.startswith(".ic "):
            for node, value in re.findall(r"v\(([^)]+)\)=(\S+)", line):
                expected[node] = float(value)
    if len(expected) != 26 or any(expected.values()):
        problems.append("expected 26 zero-volt latch initial conditions in the deck")
    if expected.keys() != dut_nodes:
        problems.append("deck latch nodes differ from the intended DUT hierarchy")

    table = re.search(r"^Initial Transient Solution\n-+\n\nNode +Voltage\n-+ +-+\n((?:[^\n]+\n)+)",
                      log, re.M)
    voltages = {}
    if table:
        for line in table[1].splitlines():
            fields = line.lower().split()
            if len(fields) == 2 and fields[0] in expected:
                voltages[fields[0]] = float(fields[1])
    unverified = [node for node, value in expected.items() if voltages.get(node) != value]
    if unverified:
        problems.append("initial voltage missing or incorrect for " + ", ".join(unverified))
    return len(expected) - len(unverified)


def score_leg(root, leg):
    out = root / leg
    report = json.loads((out / "coarse.report.json").read_text())
    if report.get("mode") != "decks" or report.get("backend") != "batch":
        raise SystemExit(f"{leg}: not a batch deck report")
    units = {u["id"]: u for u in report.get("units", [])}
    rows = load_csv(root / "results" / leg / "maxfreq-coarse.csv")
    manifest = json.loads((out / "manifest.json").read_text())
    staged = load_csv(out / "coarse.decks.sha256.csv")
    dut = out / "decks/divider_chain.spice"
    expected_dut = DUT_SOURCES[leg]
    dut_matches = dut.is_file() and dut.read_bytes() == expected_dut.read_bytes()
    ic_map = json.loads(IC_MAP.read_text())
    dut_nodes = {node.lower() for node in (ic_map.keys() if leg == "schematic" else ic_map.values())}
    results, ok = [], True
    for n, mos, temp, fmhz in POINTS:
        u = uid(n, mos, temp, fmhz)
        r, unit = rows.get(u), units.get(u)
        if r is None or unit is None or u not in staged:
            raise SystemExit(f"{leg}: {u} missing from the report, deck list or collector CSV")
        problems = []
        if unit.get("status") != "pass":
            problems.append(f"unit status {unit.get('status')!r}")
        deck = (out / "decks" / f"{u}.sp").read_bytes()
        if not dut_matches:
            problems.append(f"staged DUT missing or different from {expected_dut.name}")
        if b".include divider_chain.spice" not in deck.splitlines():
            problems.append("deck does not include the staged DUT")
        deck_hash = hashlib.sha256(deck).hexdigest()
        if unit.get("deck_sha256") != deck_hash:
            problems.append("fleet deck sha256 differs from the staged deck")
        if staged[u]["deck_sha256"] != deck_hash:
            problems.append("deck list sha256 differs from the staged deck")
        if r["deck_sha256"] != deck_hash:
            problems.append("collector deck sha256 differs from the staged deck")
        stdout = root / "results" / leg / f"stdout-{u}.txt"
        if not stdout.is_file():
            raise SystemExit(f"{leg}: {stdout.name} missing (archive the unit's ngspice stdout with the counts)")
        log = stdout.read_text(errors="replace")
        temperatures = re.findall(r"^Doing analysis at TEMP = ([-+]?\d+(?:\.\d+)?) and TNOM =", log, re.M)
        if len(temperatures) != 1 or float(temperatures[0]) != temp:
            problems.append(f"expected one analysis temperature of {temp} C in stdout, found {temperatures}")
        if IC_WARNING in log:
            problems.append("ngspice reported an IC on a non-existent node")
        verified = verify_initial_voltages(deck.decode(), log, dut_nodes, problems)

        # Recompute the settled periods from the measurements this unit actually printed.
        m = manifest[u]
        measurements, _ = collector.parse_stdout(log)
        clk = collector.edges(measurements, "tck", m["k_ck"])
        fb = collector.edges(measurements, "tfb", m["k_fb"])
        _, scored = collector.bucket(clk, fb, n, m["t_settle_s"], m["t_score_end_s"])
        counts = [period["count"] for period in scored]
        verdict = collector.verdict_of(unit.get("status"), scored, n)
        csv_counts = [int(c) for c in r["counts"].split()] if r["counts"] not in ("", "NA") else []
        if (csv_counts, r["verdict"]) != (counts, verdict):
            problems.append("collector counts or verdict differ from archived stdout")
        if verdict != "exact":
            problems.append(f"verdict {verdict}")
        if len(counts) < SCORE_PERIODS:
            problems.append(f"{len(counts)} scored periods < {SCORE_PERIODS}")
        if any(c != n for c in counts):
            problems.append(f"counts {counts} != {n}")
        ok = ok and not problems
        results.append({"leg": leg, "unit": u, "n": n, "mos": mos, "temp_c": temp, "fin_mhz": fmhz,
                        "verdict": verdict, "scored_periods": len(counts), "counts": counts,
                        "duration_s": unit.get("duration_s"), "deck_sha256": unit.get("deck_sha256"),
                        "ic_nodes_verified": verified, "pass": not problems, "problems": problems})
    return results, ok, report


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--root", default=str(HERE))
    ap.add_argument("--extracted-dut", default=None,
                    help="the extracted leg's DUT snapshot (default: this directory's)")
    ap.add_argument("--ic-map", default=None,
                    help="the extracted leg's .ic map (default: this directory's)")
    ap.add_argument("--schematic-dut", default=None,
                    help="the schematic leg's DUT snapshot (default: the repaired chain's)")
    a = ap.parse_args(argv)
    global IC_MAP
    root = Path(a.root).resolve()
    if a.extracted_dut:
        DUT_SOURCES["extracted"] = Path(a.extracted_dut).resolve()
    if a.schematic_dut:
        DUT_SOURCES["schematic"] = Path(a.schematic_dut).resolve()
    if a.ic_map:
        IC_MAP = Path(a.ic_map).resolve()
    results, ok, jobs = [], True, {}
    for leg in DUT_SOURCES:
        r, leg_ok, report = score_leg(root, leg)
        results += r
        ok = ok and leg_ok
        jobs[leg] = {k: report.get(k) for k in ("status", "backend", "passed", "errored")}
    for n, mos, temp, fmhz in POINTS:
        pair = [r for r in results if r["unit"] == uid(n, mos, temp, fmhz)]
        if len(pair) != 2 or len({r["verdict"] for r in pair}) != 1 or any(not r["pass"] for r in pair):
            ok = False
    for r in results:
        print(f"{'PASS' if r['pass'] else 'FAIL'} {r['leg']:9} {r['unit']:26} "
              f"verdict={r['verdict']:9} periods={r['scored_periods']} counts={r['counts']}"
              + (f"  <- {'; '.join(r['problems'])}" if r["problems"] else ""))
    summary = {"pass": ok, "score_periods": SCORE_PERIODS, "legs": jobs, "results": results}
    (root / "results").mkdir(exist_ok=True)
    (root / "results" / "summary.json").write_text(json.dumps(summary, indent=1) + "\n")
    print("COMPARISON PASS" if ok else "COMPARISON FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
