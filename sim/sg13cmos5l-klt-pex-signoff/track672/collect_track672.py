#!/usr/bin/env python3
"""sg13g2-pll :: sim/sg13cmos5l-klt-pex-signoff/track672/collect_track672.py
(issue #672, RECORD-013 of this slug).  DR-010 Amendment 1, both cp legs.

Collects the six pinned batch reports of RECORD-013 (RECORD-009's idle DC
grid -- probe, 15-corner PVT, 2-point supply -- on the flattened schematic
leg and on the matched extraction) into flat tables with corner identity, and
grades the provenance the record claims.  Run from this directory; stdlib
only, no klt:

    python3 -I collect_track672.py --out-dir results/collected \
        sch_probe=results/schematic/probe.report.json \
        sch_pvt=results/schematic/pvt.report.json \
        sch_supply=results/schematic/supply.report.json \
        pex_probe=results/extracted/probe.report.json \
        pex_pvt=results/extracted/pvt.report.json \
        pex_supply=results/extracted/supply.report.json

Same reconciliation, staged-PDK and extrema checks as RECORD-009's collector
(sg13cmos5l-cp-icp-trim's collect_otabuf_r2.py, whose helpers this imports
and whose logic is not re-derived), plus the checks this record owes:

    bench-hashes.json      the two legs and the two RECORD-012 cp testbenches
                           hash to what reports/pex.cp.json records
    dut-closure-check.json per leg: the report's client and runner closures
                           carry THAT leg's netlist at its recorded sha256 and
                           the requested deck at its committed sha256
    verdicts.csv           17 units x 6 trim codes per leg against the 100 mV
                           bound, with the margin and the verdict
    leg-delta.csv          extracted minus schematic, per unit x measurement
    record9-delta.json     the schematic leg's binding value and corner per
                           code against RECORD-009's own (same devices,
                           flattened: the two must agree)
    probe-consistency.json each leg's probe equals that leg's mos_tt/27 C unit

Exits 1 if any self-check fails: the RECORD-009 set (a grid not supplied,
supplied twice or unknown; a unit or measurement row its request defines and
the report lacks, repeats or carries undeclared; header totals that disagree
with the rows; a staged byte that is not the pinned one; a runner model-input
list that is not the staged one; an extremum that disagrees with klt's own
worst_case), or this record's: a committed input that does not hash to its
recorded value; a leg whose closure is not its own netlist; a probe that is
not its grid's unit; a schematic-leg binding value that differs from
RECORD-009's.  A failed limit on either leg is a result and stays in every
table.
"""
import argparse
import csv
import hashlib
import json
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
SLUG = HERE.parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "sim" / "sg13cmos5l-cp-icp-trim" / "testbench"))  # python3 -I
import collect_otabuf_pvt as base  # noqa: E402

ENVELOPE = SLUG / "reports" / "pex.cp.json"
GRIDS = {  # grid id -> (request, leg)
    "sch_probe": ("schematic/track_probe.request.json", "schematic"),
    "sch_pvt": ("schematic/track_pvt.request.json", "schematic"),
    "sch_supply": ("schematic/track_supply.request.json", "schematic"),
    "pex_probe": ("extracted/track_probe.request.json", "extracted"),
    "pex_pvt": ("extracted/track_pvt.request.json", "extracted"),
    "pex_supply": ("extracted/track_supply.request.json", "extracted"),
}
LEG_NETLIST = {"schematic": "dut/pll_cp.schematic.sp", "extracted": "reports/refresh683/pll_cp.pex.spice"}
#: the four committed inputs whose sha256 RECORD-012's envelope records
BENCH_HASHES = {
    "dut/pll_cp.schematic.sp": "/reference_netlist_sha256",
    "reports/refresh683/pll_cp.pex.spice": "/extraction/netlist_sha256",
    "dut/tb_cp_up.sp": "/testbenches/0/netlist_sha256",
    "dut/tb_cp_dn.sp": "/testbenches/1/netlist_sha256",
}
RECORD9_UNITS = ROOT / "sim" / "sg13cmos5l-cp-icp-trim" / "corners" / "otabuf-pvt-r2" / "units.csv"
RECORD9_GRIDS = {"sch_pvt": "dc_pvt", "sch_supply": "supply", "pex_pvt": "dc_pvt", "pex_supply": "supply"}
OFFSET_LIMITS = [f"ofs_off_max_mv_{t}" for t in ("2p5", "5", "10", "20", "40", "80")]
BOUND_MV = 100.0


def sha256(path: pathlib.Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def envelope_at(key: str) -> str:
    node = json.loads(ENVELOPE.read_text())
    for part in key.strip("/").split("/"):
        node = node[int(part)] if isinstance(node, list) else node[part]
    return str(node).removeprefix("sha256:")


def as_staged(text: str) -> str:
    """The top deck as the worker runs it: klt stages the closure flat and rewrites
    each relative `.include` to the quoted bare file name."""
    return re.sub(r'(?m)^\.include \S*/(\S+)$', r'.include "\1"', text)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--pinned-closure", default="pinned-closure.csv")
    ap.add_argument("--out-dir", default="results/collected")
    ap.add_argument("grids", nargs="+", metavar="GRID=REPORT")
    a = ap.parse_args()
    out = (HERE / a.out_dir).resolve()
    out.mkdir(parents=True, exist_ok=True)
    problems = []

    # --- the committed inputs hash to what RECORD-012's envelope records ---
    bench = {}
    for rel, key in BENCH_HASHES.items():
        got, want = sha256(SLUG / rel), envelope_at(key)
        bench[rel] = {"envelope_key": key, "recorded": want, "tree": got, "ok": got == want}
        if got != want:
            problems.append(f"{rel}: pex.cp.json records {want}, the tree holds {got}")
    (out / "bench-hashes.json").write_text(json.dumps(bench, indent=1) + "\n")

    closure = list(csv.DictReader(open(HERE / a.pinned_closure, newline="")))
    pinned = {pathlib.PurePosixPath(r["staged_name"]).name: r["sha256"] for r in closure}
    if len(pinned) != len(closure):
        problems.append(f"{a.pinned_closure}: {len(closure)} rows but {len(pinned)} distinct file names")
    grids = []
    for spec in a.grids:
        gid, _, rel = spec.partition("=")
        grids.append((gid, rel, json.loads((HERE / rel).read_text())))
    supplied = [gid for gid, _, _ in grids]
    for gid in base.repeated(supplied):
        problems.append(f"{gid}: supplied {supplied.count(gid)} times; its rows repeat in every table")
    for gid in sorted(set(supplied) - set(GRIDS)):
        problems.append(f"{gid}: not a RECORD-013 grid ({', '.join(GRIDS)}); no request to reconcile it against")

    # --- reconciliation against each request (RECORD-009's reconcile, verbatim) ---
    requests = {gid: json.loads((HERE / path).read_text()) for gid, (path, _) in GRIDS.items()}
    recon = {}
    for gid, rel, r in grids:
        if gid not in GRIDS or gid in recon:
            continue
        req_rel = GRIDS[gid][0]
        entry, faults = base.reconcile(gid, req_rel, requests[gid], r)
        recon[gid] = {"report": rel, "job_id": r["environment"]["remote"]["job_id"], **entry}
        problems += faults
    for gid, (req_rel, _) in GRIDS.items():
        if gid not in recon:
            owed = base.expected_units(requests[gid])
            recon[gid] = {"report": None, "request": req_rel, "units_expected": len(owed),
                          "units_collected": 0, "units_missing": list(owed), "ok": False}
            problems.append(f"{gid}: grid not supplied; its {len(owed)} units are missing: {', '.join(owed)}")
    recon = {gid: recon[gid] for gid in GRIDS}
    (out / "grid-reconciliation.json").write_text(json.dumps(recon, indent=1) + "\n")

    # --- DUT closure: each leg ran its own netlist and the committed deck ---
    dut = {}
    for gid, rel, r in grids:
        if gid not in GRIDS:
            continue
        leg = GRIDS[gid][1]
        env = r["environment"]
        client = {pathlib.PurePosixPath(c["path"]).name: c["sha256"] for c in env.get("netlist_closure") or []}
        runner = [c["sha256"] for c in env["remote"].get("runner_netlist_closure") or []]
        want = LEG_NETLIST[leg]
        digest = sha256(SLUG / want)
        deck = requests[gid]["netlist"]
        deck_path = HERE / leg / deck
        deck_sha = sha256(deck_path)
        staged_sha = hashlib.sha256(as_staged(deck_path.read_text()).encode()).hexdigest()
        deck_ok = env.get("netlist_sha256") == deck_sha and client.get(deck_path.name) == deck_sha and staged_sha in runner
        ok = deck_ok and digest in runner and client.get(pathlib.PurePosixPath(want).name) == digest
        dut[gid] = {"report": rel, "leg": leg, "expected_netlist": want, "expected_sha256": digest,
                    "requested_deck": f"{leg}/{deck}", "requested_deck_sha256": deck_sha,
                    "staged_deck_sha256": staged_sha, "report_netlist_sha256": env.get("netlist_sha256"),
                    "client_netlist_closure": client, "runner_netlist_closure": runner,
                    "runner_models_lib_sha256": env["remote"].get("runner_models_lib_sha256"),
                    "ok": ok}
        if not ok:
            problems.append(f"{gid}: closure does not carry {want} at {digest} and {leg}/{deck} at {deck_sha} "
                            f"(staged {staged_sha}): report {env.get('netlist_sha256')}, client {client}, runner {runner}")
    (out / "dut-closure-check.json").write_text(json.dumps(dut, indent=1) + "\n")

    # --- units.csv + extrema.csv + batch-jobs.csv (RECORD-009's rules, verbatim) ---
    units, extrema, jobs = [], [], []
    for gid, rel, r in grids:
        if gid not in GRIDS:
            continue
        rem, leg = r["environment"]["remote"], GRIDS[gid][1]
        top = {m["name"]: m for m in r["measurements"]}
        limits = {m["name"]: m.get("limits") or {} for m in requests[gid]["measurements"]}
        jobs.append({
            "grid": gid, "leg": leg, "report": rel, "netlist": r["netlist"]["path"], "status": r["status"],
            "job_id": rem["job_id"], "provider": rem["provider"], "region": rem["region"],
            "instance_type": rem["instance_type"], "lifecycle": rem["lifecycle"], "job_state": rem["state"],
            "exit_code": rem["exit_code"], "elapsed_seconds": rem["elapsed_seconds"],
            "concurrency": rem["concurrency"], "physical_cores": rem["physical_cores"],
            "engine_version": r["environment"]["engine_version"],
            "runner_klt_version": rem["runner_klt_version"], "client_klt_version": rem["client_klt_version"],
            "runner_compatibility": rem["runner_compatibility"],
            "capacity_wait_requested_s": rem["capacity_wait"]["requested_s"],
            "capacity_waited_s": rem["capacity_wait"]["waited_s"], "capacity_attempts": rem["capacity_wait"]["attempts"],
            "client_submitted_at": rem["client_submitted_at"], "client_launched_at": rem["client_launched_at"],
            "client_collected_at": rem["client_collected_at"], "corners": r["corner_count"],
            "passed": r["passed"], "failed": r["failed"], "errored": r["errored"], "inconclusive": r["inconclusive"],
            "models_lib_sha256": r["environment"]["models_lib_sha256"], "netlist_sha256": r["environment"]["netlist_sha256"],
        })
        by_name = {}
        for c in r["corners"]:
            for m in c["measurements"]:
                lim = limits.get(m["name"], {})
                units.append({
                    "grid": gid, "leg": leg, "corner_id": c["corner_id"], "corner": base.corner_label(c),
                    "mos": c["process"], "temp_c": int(c["temperature_c"]), "vdd_v": base.vdd_of(c),
                    "name": m["name"], "unit": m["unit"], "value": base.fmt(m["value"]), "status": m["status"],
                    "margin": base.fmt(m.get("margin")), "limit_min": base.fmt(lim.get("min")),
                    "limit_max": base.fmt(lim.get("max")), "runtime_s": c["runtime_s"], "job_id": rem["job_id"],
                })
                by_name.setdefault(m["name"], []).append((c, m, lim))
        for name, items in by_name.items():
            unit, lim = items[0][1]["unit"], items[0][2]
            nums = [(c, m) for c, m, _ in items if base.is_num(m["value"])]
            statuses = [m["status"] for _, m, _ in items]
            lo = min(nums, key=lambda t: t[1]["value"]) if nums else None
            hi = max(nums, key=lambda t: t[1]["value"]) if nums else None
            bind = hi if "max" in lim else lo if "min" in lim else (
                max(nums, key=lambda t: abs(t[1]["value"])) if nums else None)
            margins = [m["margin"] for _, m, _ in items if base.is_num(m.get("margin"))]
            extrema.append({
                "grid": gid, "leg": leg, "name": name, "unit": unit, "limit_min": base.fmt(lim.get("min")),
                "limit_max": base.fmt(lim.get("max")), "rows": len(items), "numeric": len(nums),
                "pass": statuses.count("pass"), "fail": statuses.count("fail"),
                "other": len(items) - statuses.count("pass") - statuses.count("fail"),
                "min": base.fmt(lo[1]["value"]) if lo else "", "min_corner": base.corner_label(lo[0]) if lo else "",
                "max": base.fmt(hi[1]["value"]) if hi else "", "max_corner": base.corner_label(hi[0]) if hi else "",
                "binding": base.fmt(bind[1]["value"]) if bind else "",
                "binding_corner": base.corner_label(bind[0]) if bind else "",
                "worst_margin": base.fmt(min(margins)) if margins else "",
                "fail_corners": ";".join(base.corner_label(c) for c, m, _ in items if m["status"] == "fail"),
            })
            reported = top.get(name, {})
            if (reported.get("limits") or {}) != lim:
                problems.append(f"{gid}/{name}: report limits {reported.get('limits')} differ from request {lim}")
            if lim and bind:
                wc = reported.get("worst_case") or {}
                if wc.get("corner_id") != bind[0]["corner_id"] or wc.get("value") != bind[1]["value"]:
                    problems.append(f"{gid}/{name}: expected klt worst_case {bind[1]['value']} at "
                                    f"{bind[0]['corner_id']}, got {wc}")

    def write_csv(name, rows, cols):
        with open(out / name, "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore")
            w.writeheader()
            w.writerows(rows)

    cols = ["grid", "leg", "corner_id", "corner", "mos", "temp_c", "vdd_v", "name", "unit", "value",
            "status", "margin", "limit_min", "limit_max", "runtime_s", "job_id"]
    write_csv("units.csv", units, cols)
    write_csv("extrema.csv", extrema, ["grid", "leg", "name", "unit", "limit_min", "limit_max", "rows", "numeric", "pass",
                                       "fail", "other", "min", "min_corner", "max", "max_corner", "binding", "binding_corner",
                                       "worst_margin", "fail_corners"])
    write_csv("batch-jobs.csv", jobs, list(jobs[0].keys()))

    # --- staged-pdk-check.json (RECORD-008/009's rules, verbatim) ---
    checks = {}
    for gid, rel, r in grids:
        if gid not in GRIDS:
            continue
        staged_rows = r["environment"]["staged_model_inputs"]
        runner_rows = r["environment"]["remote"].get("runner_model_inputs") or []
        staged = {e["name"]: e for e in staged_rows}
        runner = {e["name"]: e["sha256"] for e in runner_rows}
        missing = sorted(n for n in pinned if n not in staged)
        extra = sorted(n for n in staged if n not in pinned)
        mismatch = sorted(n for n in staged if n in pinned and staged[n]["source_sha256"] != pinned[n])
        runner_only = sorted(n for n in runner if n not in staged)
        staged_only = sorted(n for n in staged if n not in runner)
        runner_diff = sorted(n for n in staged if n in runner and runner[n] != staged[n]["sha256"])
        staged_twice = base.repeated(e["name"] for e in staged_rows)
        runner_twice = base.repeated(e["name"] for e in runner_rows)
        checks[gid] = {
            "report": rel, "job_id": r["environment"]["remote"]["job_id"], "pinned_files": len(pinned),
            "staged_files": len(staged_rows), "source_sha256_missing": missing, "staged_not_pinned": extra,
            "source_sha256_mismatch": mismatch, "staged_name_repeated": staged_twice,
            "rewritten_by_staging": sorted(n for n in staged if staged[n].get("rewritten")),
            "runner_inputs": len(runner_rows), "runner_not_staged": runner_only, "staged_not_on_runner": staged_only,
            "runner_name_repeated": runner_twice, "runner_input_sha256_differs_from_staged": runner_diff,
            "models_lib_sha256": r["environment"]["models_lib_sha256"],
            "runner_models_lib_sha256": r["environment"]["remote"].get("runner_models_lib_sha256"),
            "ok": not (missing or extra or mismatch or staged_twice or runner_only or staged_only or runner_twice or runner_diff),
        }
        if not checks[gid]["ok"]:
            problems.append(f"{gid}: staged/runner model inputs do not match the pinned closure")
    (out / "staged-pdk-check.json").write_text(json.dumps(checks, indent=1) + "\n")

    # --- verdicts.csv: every idle unit x trim code against the 100 mV bound, per leg ---
    verdicts = []
    reports = {gid: r for gid, _, r in grids}
    for leg, (pvt, supply) in (("schematic", ("sch_pvt", "sch_supply")), ("extracted", ("pex_pvt", "pex_supply"))):
        for gid in (pvt, supply):
            for c in (reports.get(gid) or {}).get("corners", []):
                vals = {m["name"]: m for m in c["measurements"]}
                worst = max(vals[n]["value"] for n in OFFSET_LIMITS if n in vals)
                for n in OFFSET_LIMITS:
                    m = vals.get(n)
                    verdicts.append({
                        "leg": leg, "grid": gid, "corner": base.corner_label(c), "code": n.removeprefix("ofs_off_max_mv_"),
                        "max_abs_offset_mv": base.fmt(m["value"]) if m else "", "bound_mv": base.fmt(BOUND_MV),
                        "margin_mv": base.fmt(m["margin"]) if m else "", "klt_status": m["status"] if m else "",
                        "verdict": ("pass" if m["value"] <= BOUND_MV else "FAIL") if m and base.is_num(m["value"]) else "no-value",
                        "unit_max_over_codes_mv": base.fmt(worst) if worst is not None else "",
                    })
    write_csv("verdicts.csv", verdicts, ["leg", "grid", "corner", "code", "max_abs_offset_mv", "bound_mv", "margin_mv",
                                         "klt_status", "verdict", "unit_max_over_codes_mv"])

    # --- leg-delta.csv: extracted minus schematic, per unit x measurement ---
    def by_corner(gids):
        d = {}
        for gid in gids:
            for c in (reports.get(gid) or {}).get("corners", []):
                d[c["corner_id"]] = c
        return d
    sch, pex = by_corner(("sch_pvt", "sch_supply")), by_corner(("pex_pvt", "pex_supply"))
    deltas = []
    for cid in sorted(set(sch) & set(pex)):
        corner = sch[cid]
        extracted = {m["name"]: m["value"] for m in pex[cid]["measurements"]}
        for m in corner["measurements"]:
            s, p = m["value"], extracted[m["name"]]
            deltas.append({"corner_id": cid, "mos": corner["process"], "temp_c": int(corner["temperature_c"]),
                           "vdd_v": base.vdd_of(corner), "name": m["name"], "unit": m["unit"],
                           "schematic": base.fmt(s), "extracted": base.fmt(p),
                           "extracted_minus_schematic": base.fmt(p - s),
                           "ratio_extracted_over_schematic": base.fmt(p / s) if s else ""})
    write_csv("leg-delta.csv", deltas, ["corner_id", "mos", "temp_c", "vdd_v", "name", "unit", "schematic", "extracted",
                                        "extracted_minus_schematic", "ratio_extracted_over_schematic"])

    # --- record9-delta.json: the schematic leg IS RECORD-009's DUT, flattened ---
    record9 = {}
    r9 = {(r["corner_id"], r["name"]): r for r in csv.DictReader(open(RECORD9_UNITS, newline=""))
          if r["grid"] in ("dc_pvt", "supply")}
    worst_abs = 0.0
    for cid, corner in sch.items():
        for m in corner["measurements"]:
            name = m["name"]
            ref = r9.get((cid, name))
            if ref is None or not base.is_num(m["value"]):
                continue
            d = m["value"] - float(ref["value"])
            worst_abs = max(worst_abs, abs(d))
            record9[f"{cid}|{name}"] = {"schematic_leg": m["value"], "record9": float(ref["value"]),
                                        "schematic_minus_record9": d, "unit": m["unit"]}
    # The flattened leg and the hierarchical snapshot are the same circuit, so the
    # GRADED quantities must agree exactly; the report-only 0.30-2.90 V diagnostic
    # runs the buffer further out of range and may land on a different homotopy
    # path (the VDD = 3.0 V unit recovers via gmin stepping), so it is held to a
    # relative tolerance instead.
    limited = {r["name"] for r in csv.DictReader(open(RECORD9_UNITS, newline="")) if r["limit_max"]}
    graded = [abs(v["schematic_minus_record9"]) for k, v in record9.items() if k.split("|")[1] in limited]
    report_only = [abs(v["schematic_minus_record9"] / v["record9"]) for k, v in record9.items()
                   if k.split("|")[1] not in limited and v["record9"]]
    TOL_GRADED, TOL_REPORT_ONLY = 1e-4, 3e-3
    record9_summary = {"rows": len(record9), "worst_abs_delta": worst_abs,
                       "graded_rows": len(graded), "graded_worst_abs_delta": max(graded) if graded else 0.0,
                       "graded_tolerance_abs": TOL_GRADED, "report_only_rows": len(report_only),
                       "report_only_worst_relative_delta": max(report_only) if report_only else 0.0,
                       "report_only_tolerance_rel": TOL_REPORT_ONLY,
                       "ok": (max(graded) <= TOL_GRADED if graded else True)
                             and (max(report_only) <= TOL_REPORT_ONLY if report_only else True)}
    if not record9_summary["ok"]:
        problems.append(f"schematic leg differs from RECORD-009: graded {record9_summary['graded_worst_abs_delta']} "
                        f"(tol {TOL_GRADED}), report-only {record9_summary['report_only_worst_relative_delta']} "
                        f"(tol {TOL_REPORT_ONLY})")
    (out / "record9-delta.json").write_text(json.dumps({"_summary": record9_summary, **record9}, indent=1) + "\n")

    # --- probe-consistency.json: each leg's probe is that leg's mos_tt/27 C unit ---
    cons = {}
    for leg, (probe, pvt) in (("schematic", ("sch_probe", "sch_pvt")), ("extracted", ("pex_probe", "pex_pvt"))):
        if probe in reports and pvt in reports:
            p = reports[probe]["corners"][0]["measurements"]
            unit = [c for c in reports[pvt]["corners"] if c["corner_id"] == "mos_tt/novdd/27C"]
            if len(unit) != 1:
                problems.append(f"{pvt}: expected exactly one mos_tt/novdd/27C unit, found {len(unit)}")
            else:
                g = unit[0]["measurements"]
                same = sum(1 for x, y in zip(p, g) if x["name"] == y["name"] and x["value"] == y["value"])
                cons[leg] = {"probe_corner": reports[probe]["corners"][0]["corner_id"], "grid_corner": unit[0]["corner_id"],
                             "measurements": len(p), "identical": same}
                if same != len(p) or len(g) != len(p):
                    problems.append(f"{leg} probe: {same}/{len(p)} measurements identical to its grid's nominal unit")
    (out / "probe-consistency.json").write_text(json.dumps(cons, indent=1) + "\n")

    for e in extrema:
        if e["limit_max"]:
            print(f"{e['leg']:9s} {e['grid']:10s} {e['name']:20s} rows {e['rows']:2d} pass {e['pass']:2d} fail {e['fail']:2d} "
                  f"binding {e['binding']:>20s} at {e['binding_corner']:26s} margin {e['worst_margin']}"
                  + (f"  FAILS: {e['fail_corners']}" if e["fail_corners"] else ""))
    for leg in ("schematic", "extracted"):
        v = [r for r in verdicts if r["leg"] == leg]
        print(f"verdicts {leg}: {sum(1 for r in v if r['verdict'] == 'pass')} pass / {sum(1 for r in v if r['verdict'] == 'FAIL')} FAIL "
              f"of {len(v)} unit x code checks")
    print(f"schematic leg vs RECORD-009: {record9_summary['rows']} rows; graded worst |delta| "
          f"{record9_summary['graded_worst_abs_delta']:.3g} (tol {TOL_GRADED}); report-only worst rel "
          f"{record9_summary['report_only_worst_relative_delta']:.3g} (tol {TOL_REPORT_ONLY})")
    for gid, c in recon.items():
        if c["report"] is None:
            print(f"reconcile {gid}: not supplied, {c['units_expected']} units missing")
            continue
        t = c["counted_totals"]
        print(f"reconcile {gid}: {c['units_collected']}/{c['units_expected']} units, "
              f"{c['measurement_rows_collected']}/{c['measurement_rows_expected']} measurement rows, "
              f"counted {t['passed']} pass / {t['failed']} fail / {t['errored']} error / "
              f"{t['inconclusive']} inconclusive: {'ok' if c['ok'] else 'NOT RECONCILED'}")

    if problems:
        print(f"\n{len(problems)} problem(s):")
        for p in problems:
            print("  -", p)
        sys.exit(1)
    where = out.relative_to(HERE) if out.is_relative_to(HERE) else out
    print(f"\nall self-checks passed; tables in {where}")


if __name__ == "__main__":
    main()
