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
# RECORD-010 unloaded anchors (deg)
ANCHOR = {"dr008_fast": 44.345, "dr008_slow": 54.953, "dr007_slow": 51.751}
TOL = 0.0011  # RECORD-011's 0.001 deg bound plus 3-decimal rounding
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


def write(name, rows):
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=list(rows[0]), lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    out = slug / "corners" / name
    if "--check" in sys.argv:
        assert out.read_text() == buf.getvalue(), f"committed {name} differs"
    else:
        out.write_text(buf.getvalue())


def ok(pm, fc):
    return int(pm >= 45.0 and fc < CEIL)


# --- stage 1: scan ---------------------------------------------------------
v = load("scan")
rows = []
for geo in gen.SCAN:
    for t, (b, _, _) in gen.DR.items():
        for k in ("nocp", "v2p7"):
            tag = f"{t}_{gen.gtag(geo)}_{k}"
            pm, fc = v[b][f"pm_deg_{tag}"], v[b][f"fc_hz_{tag}"]
            rows.append({"r1_l_um": geo[0], "c1_l_um": geo[1], "c2_l_um": geo[2], "tuple": t,
                         "pvt_bundle": b, "load": k, "pm_deg": f"{pm:.3f}", "fc_hz": f"{fc:.1f}",
                         "row6_pass": ok(pm, fc)})
write("issue334-scan.csv", rows)
print("\nscan: geometries passing all 4 tuples (r1_l, c1_l, c2_l, min PM, max f_c)")
summary = []
for geo in gen.SCAN:
    sel = [r for r in rows if (r["r1_l_um"], r["c1_l_um"], r["c2_l_um"]) == geo]
    summary.append((geo, min(float(r["pm_deg"]) for r in sel), max(float(r["fc_hz"]) for r in sel),
                    all(r["row6_pass"] for r in sel)))
for geo, pm, fc, good in summary:
    if good or geo == ORIG:
        print(f"  {geo} {pm:.3f} {fc:.0f} {'pass' if good else 'FAIL'}")
print(f"  {sum(s[3] for s in summary)} of {len(summary)} pass")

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
                         "pm_deg": f"{pm:.3f}", "fc_hz": f"{fc:.1f}", "row6_pass": ok(pm, fc)})
write("issue334-confirm.csv", rows)

print("\ncontrols, original geometry")
for r in [r for r in rows if (r["r1_l_um"], r["c1_l_um"], r["c2_l_um"]) == ORIG]:
    t = r["tuple"]
    if r["vctrl_v"] == "unloaded":
        if t in ANCHOR:
            d = float(r["pm_deg"]) - ANCHOR[t]
            good_all &= abs(d) <= TOL
            print(f"  {t} unloaded {r['pm_deg']} vs RECORD-010 {ANCHOR[t]} d {d:+.3f}")
    elif (t, r["vctrl_v"]) in r11:
        o = r11[(t, r["vctrl_v"])]
        d, df = float(r["pm_deg"]) - float(o["pm_deg"]), float(r["fc_hz"]) - float(o["fc_hz"])
        good_all &= abs(d) <= TOL
        r11[(t, r["vctrl_v"])] = (d, df)
done = [x for x in r11.values() if isinstance(x, tuple)]
assert len(done) == 42
print(f"  loaded, 42 rows vs RECORD-011: max |dPM| {max(abs(d) for d, _ in done):.3f} deg, "
      f"max |df_c| {max(abs(f) for _, f in done):.1f} Hz")

print("\nconfirm: loaded extrema")
for geo in (ORIG, NEW):
    for t in gen.DR:
        for name, sel in (("own", [r for r in rows if r["own_interval"] == 1]),
                          ("full", [r for r in rows if r["own_interval"] != ""])):
            sel = [r for r in sel if r["tuple"] == t and (r["r1_l_um"], r["c1_l_um"], r["c2_l_um"]) == geo]
            p = min(sel, key=lambda r: float(r["pm_deg"]))
            f = max(sel, key=lambda r: float(r["fc_hz"]))
            print(f"  {geo} {t} {name:4} min PM {p['pm_deg']} @ {p['vctrl_v']} V, max f_c {f['fc_hz']} "
                  f"@ {f['vctrl_v']} V {'pass' if ok(float(p['pm_deg']), float(f['fc_hz'])) else 'FAIL'}")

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
            out.update({f"{name}_pm_deg": f"{pm:.3f}", f"{name}_fc_hz": f"{fc:.1f}",
                        f"{name}_pass": int(pm >= 45.0 and fc < float(fref) * 1e5)})
        rows.append(out)
    write("issue334-tuples.csv", rows)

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
                    best.append((min(float(r[f"{name}_pm_deg"]) for r in s), code,
                                 max(float(r[f"{name}_fc_hz"]) for r in s)))
            cells.append("{1} {0:.2f} deg {2:.0f} Hz".format(*max(best)) if best else "NONE")
        print(f"  {k[0]} {k[1]} {k[2]:g} | {','.join(bundles)} | {cells[0]} -> {cells[1]}")
    d = [float(r["orig_pm_deg"]) - float(r["record002_pm_deg"]) for r in rows]
    print(f"  original geometry, replacement tree minus RECORD-002: PM {min(d):+.3f} .. {max(d):+.3f} deg")
else:
    print("\ntuples: no report (RECORD-012 did not run this stage)")
if not good_all:
    sys.exit("a control missed")
