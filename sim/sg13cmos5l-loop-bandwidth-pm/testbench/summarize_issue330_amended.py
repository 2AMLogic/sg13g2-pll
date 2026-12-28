#!/usr/bin/env python3
"""sg13g2-pll :: sim/sg13cmos5l-loop-bandwidth-pm (issue #330, RECORD-011).

Reduces the two RECORD-011 batch reports and the two archived RECORD-009 batch
reports to ../corners/issue330-amended.csv (one row per tuple and VCTRL, 42
rows) and prints the per-tuple controls, input-hash check and extrema.
Exits non-zero if an input hash differs from RECORD-009's or a control misses.

    python3 summarize_issue330_amended.py [--check]

--check compares the reduction with the committed CSV instead of writing it.
"""
import csv
import io
import json
import pathlib
import sys

slug = pathlib.Path(__file__).resolve().parent.parent
new = slug / "reports" / "issue330-amended"
old = slug / "reports" / "issue203"
VOUTS = [round(0.3 + 0.2 * i, 2) for i in range(14)]
# tuple, bundle, cp code, own interval, broker anchor PM (issue #330)
TUPLES = [("dr008_fast", "fast", "c11", (0.3, 0.9), 44.345),
          ("dr008_slow", "slow", "c11", (0.3, 0.9), 54.953),
          ("dr007_slow", "slow", "c375", (0.9, 1.5), 51.751)]


def vtag(v):
    return f"{v:.1f}".replace(".", "p")


def load(p):
    return json.loads(p.read_text())


def values(rep):
    assert rep["status"] == "pass"
    return {c["process"]: {m["name"]: m["value"] for m in c["measurements"]}
            for c in rep["corners"]}


def hashes(rep):
    env = rep["environment"]
    staged = {m["name"]: (m["sha256"], m["source_sha256"])
              for m in env["staged_model_inputs"]}
    worker = {m["name"]: m["sha256"]
              for m in env["remote"]["worker_environment"]["model_inputs"]}
    assert len(staged) == 18 and set(staged) == set(worker)
    assert all(staged[n][0] == worker[n] for n in staged)
    return staged


pm_new, pm_old = load(new / "sim.pm_amended.batch.json"), load(old / "sim.pm_ccp_bundles.batch.json")
co_new, co_old = load(new / "sim.cout_amended.batch.json"), load(old / "sim.cout_bundles.batch.json")
for n, o, label in [(pm_new, pm_old, "pm"), (co_new, co_old, "cout")]:
    assert hashes(n) == hashes(o), label
    print(f"{label}: 18/18 staged and worker hashes equal RECORD-009's")

pm, pm9 = values(pm_new), values(pm_old)
co, co9 = values(co_new), values(co_old)
rows = []
ok = True
for tid, b, code, (lo, hi), anchor in TUPLES:
    m, m9 = pm[b], pm9[b]
    nocp, lonly = m[f"pm_deg_{tid}_nocp"], m[f"pm_deg_{tid}_lonly"]
    d_anchor = round(nocp, 3) - anchor
    d_bias = round(lonly, 3) - round(nocp, 3)
    ok &= abs(d_anchor) <= 0.0011 and abs(d_bias) <= 0.0011
    print(f"{tid}: unloaded {nocp:.6f} deg / {m[f'fc_hz_{tid}_nocp']:.1f} Hz "
          f"(anchor {anchor}, d {d_anchor:+.3f}); bias-only {lonly:.6f} deg / "
          f"{m[f'fc_hz_{tid}_lonly']:.1f} Hz (d {d_bias:+.3f})")
    for v in VOUTS:
        t = vtag(v)
        p, f = m[f"pm_deg_{tid}_v{t}"], m[f"fc_hz_{tid}_v{t}"]
        rows.append({
            "tuple": tid, "pvt_bundle": b, "vctrl_v": f"{v:.1f}",
            "own_interval": int(lo - 1e-9 <= v <= hi + 1e-9),
            "cp_cout_ff_1mhz": f"{co[b][f'cout_ff_{code}_{t}']:.3f}",
            "cp_cout_ff_400khz": f"{co[b][f'cout400k_ff_{code}_{t}']:.3f}",
            "cp_gout_ns_1mhz": f"{co[b][f'gout_ns_{code}_{t}']:.3f}",
            "record009_cp_cout_ff_1mhz": f"{co9[b][f'cout_ff_{code}_{t}']:.3f}",
            "pm_deg": f"{p:.3f}", "fc_hz": f"{f:.1f}",
            "record009_pm_deg": f"{m9[f'pm_deg_{tid}_v{t}']:.3f}",
            "record009_fc_hz": f"{m9[f'fc_hz_{tid}_v{t}']:.1f}",
            "row6_pass": int(p >= 45.0 and f < 450e3),
        })
    for name, sel in [("own", [r for r in rows if r["tuple"] == tid and r["own_interval"]]),
                      ("full", [r for r in rows if r["tuple"] == tid])]:
        for key, fn in [("pm_deg", min), ("fc_hz", max), ("cp_cout_ff_1mhz", max)]:
            a = fn(sel, key=lambda r: float(r[key]))
            line = f"  {name:4} {fn.__name__} {key} {a[key]} @ {a['vctrl_v']} V"
            k9 = "record009_" + key
            z = fn(sel, key=lambda r: float(r[k9]))
            line += (f" | RECORD-009 {z[k9]} @ {z['vctrl_v']} V"
                     f" | delta {float(a[key]) - float(z[k9]):+.3f}")
            print(line)
        good = (min(float(r["pm_deg"]) for r in sel) >= 45.0
                and max(float(r["fc_hz"]) for r in sel) < 450e3)
        print(f"  {name:4} row 6/6a: {'pass' if good else 'FAIL'}")

assert len(rows) == 42
buf = io.StringIO()
w = csv.DictWriter(buf, fieldnames=list(rows[0]), lineterminator="\n")
w.writeheader()
w.writerows(rows)
out = slug / "corners" / "issue330-amended.csv"
if "--check" in sys.argv:
    assert out.read_text() == buf.getvalue(), "committed CSV differs"
else:
    out.write_text(buf.getvalue())
sys.exit(0 if ok else 1)
