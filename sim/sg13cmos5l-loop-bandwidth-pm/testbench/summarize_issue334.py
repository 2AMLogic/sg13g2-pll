#!/usr/bin/env python3
"""sg13g2-pll :: sim/sg13cmos5l-loop-bandwidth-pm (issue #334, RECORD-012).

Reduces the RECORD-012 batch reports to ../corners/issue334-{scan,confirm}.csv
(and -tuples.csv, if that stage's report exists) and prints controls, input-hash check, extrema and row 6/6a
pass/fail. Exits non-zero on a hash mismatch or a missed control.

    python3 summarize_issue334.py [--check]

--check compares the reductions with the committed CSVs instead of writing.
"""
import csv
import io
from itertools import groupby
import json
import pathlib
import sys

import gen_issue334_retune_requests as gen

slug = pathlib.Path(__file__).resolve().parent.parent
rep = slug / "reports" / "issue334"
ORIG, NEW = gen.ORIGINAL, gen.CHOSEN
VOUTS = gen.g["VOUTS"]
vtag = gen.g["vtag"]
OWN = {"dr008_fast": (0.3, 0.9), "dr008_typ": (0.3, 0.9), "dr008_slow": (0.3, 0.9),
       "dr007_slow": (0.9, 1.5)}
# RECORD-010's replacement-tree unloaded anchors (deg, Hz).
ANCHOR = {"dr008_fast": (44.345, 362845.0), "dr008_slow": (54.953, 451930.7),
          "dr007_slow": (51.751, 371172.5)}
PM_TOL_DEG = 0.0011  # RECORD-011's PM control tolerance
UNLOADED_FC_TOL_HZ = 1.5  # local trace interpolation vs batch .meas, RECORD-010
LOADED_FC_TOL_HZ = 0.1  # one digit in RECORD-011's batch CSV
CEIL = 450e3


def hashes(r):
    env = r["environment"]
    staged = {m["name"]: (m["sha256"], m["source_sha256"]) for m in env["staged_model_inputs"]}
    worker = {m["name"]: m["sha256"] for m in env["remote"]["worker_environment"]["model_inputs"]}
    assert set(staged) == set(worker) and all(staged[n][0] == worker[n] for n in staged)
    return staged


ref = hashes(json.loads((slug / "reports/issue330-amended/sim.pm_amended.batch.json").read_text()))


def load(stage):
    r = json.loads((rep / f"sim.{stage}.batch.json").read_text())
    assert r["status"] == "pass", stage
    h = hashes(r)
    diff = sorted(n for n in set(h) | set(ref) if h.get(n) != ref.get(n))
    assert not diff, (stage, diff)
    print(f"{stage}: {len(h)}/{len(ref)} staged and worker model hashes equal RECORD-011's")
    return {c["process"]: {m["name"]: m["value"] for m in c["measurements"]} for c in r["corners"]}


def write(name, rows, prefixes=("",)):
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=list(rows[0]), lineterminator="\n")
    w.writeheader()
    for row in rows:
        formatted = row.copy()
        for prefix in prefixes:
            formatted[prefix + "pm_deg"] = f"{row[prefix + 'pm_deg']:.3f}"
            formatted[prefix + "fc_hz"] = f"{row[prefix + 'fc_hz']:.1f}"
        w.writerow(formatted)
    out = slug / "corners" / name
    if "--check" in sys.argv:
        assert out.read_text() == buf.getvalue(), f"committed {name} differs"
    else:
        out.write_text(buf.getvalue())


def ok(pm, fc):
    return int(pm >= 45.0 and fc < CEIL)


def geometry(row):
    return row["r1_l_um"], row["c1_l_um"], row["c2_l_um"]


# --- stage 1: scan ---------------------------------------------------------
v = load("scan")
rows = []
for geo in gen.SCAN:
    for t, (b, _, _) in gen.DR.items():
        for k in ("nocp", "v2p7"):
            tag = f"{t}_{gen.gtag(geo)}_{k}"
            pm, fc = v[b][f"pm_deg_{tag}"], v[b][f"fc_hz_{tag}"]
            rows.append({"r1_l_um": geo[0], "c1_l_um": geo[1], "c2_l_um": geo[2], "tuple": t,
                         "pvt_bundle": b, "load": k, "pm_deg": pm, "fc_hz": fc,
                         "row6_pass": ok(pm, fc)})
write("issue334-scan.csv", rows)
print("\nscan: geometries passing all 4 tuples (r1_l, c1_l, c2_l, min PM, max f_c)")
passing = 0
for geo, group in groupby(rows, key=geometry):
    points = list(group)
    pm = min(r["pm_deg"] for r in points)
    fc = max(r["fc_hz"] for r in points)
    good = all(r["row6_pass"] for r in points)
    passing += good
    if good or geo == ORIG:
        print(f"  {geo} {pm:.3f} {fc:.0f} {'pass' if good else 'FAIL'}")
print(f"  {passing} of {len(gen.SCAN)} pass")

# --- stage 3: confirm ------------------------------------------------------
v = load("confirm")
with open(slug / "corners" / "issue330-amended.csv") as f:
    r11 = {(r["tuple"], r["vctrl_v"]): r for r in csv.DictReader(f)}
rows, good_all = [], True
for geo in (ORIG, NEW):
    for t, (b, _, _) in gen.DR.items():
        for vc in [None] + VOUTS:
            tag = f"{t}_{gen.gtag(geo)}_" + ("nocp" if vc is None else f"v{vtag(vc)}")
            pm, fc = v[b][f"pm_deg_{tag}"], v[b][f"fc_hz_{tag}"]
            lo, hi = OWN[t]
            rows.append({"r1_l_um": geo[0], "c1_l_um": geo[1], "c2_l_um": geo[2], "tuple": t,
                         "pvt_bundle": b, "vctrl_v": "unloaded" if vc is None else f"{vc:.1f}",
                         "own_interval": "" if vc is None else int(lo - 1e-9 <= vc <= hi + 1e-9),
                         "pm_deg": pm, "fc_hz": fc, "row6_pass": ok(pm, fc)})
write("issue334-confirm.csv", rows)

print("\ncontrols, original geometry")
loaded_deltas = []
for r in rows:
    t = r["tuple"]
    if geometry(r) != ORIG or t not in ANCHOR:
        continue
    if r["vctrl_v"] == "unloaded":
        ref_pm, ref_fc = ANCHOR[t]
        fc_tol = UNLOADED_FC_TOL_HZ
    else:
        ref_row = r11[t, r["vctrl_v"]]
        ref_pm, ref_fc = float(ref_row["pm_deg"]), float(ref_row["fc_hz"])
        fc_tol = LOADED_FC_TOL_HZ
    d_pm, d_fc = r["pm_deg"] - ref_pm, r["fc_hz"] - ref_fc
    good_all &= abs(d_pm) <= PM_TOL_DEG and abs(d_fc) <= fc_tol
    if r["vctrl_v"] == "unloaded":
        print(f"  {t} unloaded vs RECORD-010: dPM {d_pm:+.4f} deg, df_c {d_fc:+.1f} Hz")
    else:
        loaded_deltas.append((abs(d_pm), abs(d_fc)))
assert len(loaded_deltas) == len(r11) == 42
print(f"  loaded, 42 rows vs RECORD-011: max |dPM| {max(pm for pm, _ in loaded_deltas):.4f} deg, "
      f"max |df_c| {max(fc for _, fc in loaded_deltas):.1f} Hz")

print("\nconfirm: loaded extrema")
for (geo, t), group in groupby(rows, key=lambda r: (geometry(r), r["tuple"])):
    full = [r for r in group if r["vctrl_v"] != "unloaded"]
    for name, sel in (("own", [r for r in full if r["own_interval"]]), ("full", full)):
        p = min(sel, key=lambda r: r["pm_deg"])
        f = max(sel, key=lambda r: r["fc_hz"])
        verdict = "pass" if ok(p["pm_deg"], f["fc_hz"]) else "FAIL"
        print(f"  {geo} {t} {name:4} min PM {p['pm_deg']:.3f} @ {p['vctrl_v']} V, "
              f"max f_c {f['fc_hz']:.1f} @ {f['vctrl_v']} V {verdict}")

# --- stage 2: every RECORD-002 tuple, unloaded ------------------------------
if (rep / "sim.tuples.batch.json").exists():
    v = load("tuples")
    rows = []
    for r in gen.rows002():
        b, band, iv, fref = gen.key002(r)
        out = {"pvt_bundle": b, "band_code": band, "kvco_interval": iv, "fref_mhz": fref,
               "trim_code": r["trim_code"], "record002_pm_deg": r["pm_deg"], "record002_fc_hz": r["fc_hz"]}
        for name, geo in (("orig", ORIG), ("new", NEW)):
            tag = gen.tag002(r, geo)
            pm, fc = v[b][f"pm_deg_{tag}"], v[b][f"fc_hz_{tag}"]
            out.update({f"{name}_pm_deg": pm, f"{name}_fc_hz": fc,
                        f"{name}_pass": int(pm >= 45.0 and fc < float(fref) * 1e5)})
        rows.append(out)
    write("issue334-tuples.csv", rows, prefixes=("orig_", "new_"))

    tuples = {}
    for r in rows:
        tuples.setdefault((r["band_code"], r["kvco_interval"], float(r["fref_mhz"])), []).append(r)
    print(f"\ntuples: {len(rows)} rows, {len(tuples)} (band, interval, f_ref) tuples, unloaded")
    print("  band iv f_ref | bundles | single trim code passing all bundles, original -> new (best min PM)")
    for k, sel in sorted(tuples.items()):
        bundles = sorted({r["pvt_bundle"] for r in sel})
        cells = []
        for name in ("orig", "new"):
            best = []
            for code in {r["trim_code"] for r in sel}:
                s = [r for r in sel if r["trim_code"] == code]
                if len(s) == len(bundles) and all(r[f"{name}_pass"] for r in s):
                    best.append((min(r[f"{name}_pm_deg"] for r in s), code,
                                 max(r[f"{name}_fc_hz"] for r in s)))
            cells.append("{1} {0:.2f} deg {2:.0f} Hz".format(*max(best)) if best else "NONE")
        print(f"  {k[0]} {k[1]} {k[2]:g} | {','.join(bundles)} | {cells[0]} -> {cells[1]}")
    d = [r["orig_pm_deg"] - float(r["record002_pm_deg"]) for r in rows]
    print(f"  original geometry, replacement tree minus RECORD-002: PM {min(d):+.3f} .. {max(d):+.3f} deg")
else:
    print("\ntuples: no report (RECORD-012 did not run this stage)")
if not good_all:
    sys.exit("a control missed")
