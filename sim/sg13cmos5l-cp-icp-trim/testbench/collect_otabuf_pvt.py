#!/usr/bin/env python3
"""sg13g2-pll :: sim/sg13cmos5l-cp-icp-trim/testbench/collect_otabuf_pvt.py
(issue #517, RECORD-008 of this slug).

Collects the five pinned batch reports of RECORD-008 into flat tables with
corner identity, and grades the provenance the record claims.  Run from the
bench directory (`sim/sg13cmos5l-cp-icp-trim`); stdlib only, no klt:

    python3 -I testbench/collect_otabuf_pvt.py \
        --pinned-closure testbench/pinned-closure.csv \
        --out-dir corners/otabuf-pvt \
        probe=reports/sim.otabuf_probe.pinned-batch.json \
        dc_pvt=reports/sim.otabuf_pvt.pinned-batch.json \
        supply=reports/sim.otabuf_supply.pinned-batch.json \
        cin_pvt=reports/sim.otabuf_cin_pvt.pinned-batch.json \
        lg_pvt=reports/sim.otabuf_lg_pvt.pinned-batch.json

Writes, all under --out-dir:
    units.csv             one row per (grid, corner, measurement), corner identity kept
    extrema.csv           one row per (grid, measurement): min/max and the BINDING value
                          (the value closest to violating its limit; the largest |value|
                          when there is no limit), each with its corner
    batch-jobs.csv        one row per grid: job id, instance, runner/client, engine, timing
    staged-pdk-check.json per report: every staged model/OSDI file's source sha256 against
                          pinned-closure.csv, and what the runner saw against what was staged
    nominal-crosscheck.json  probe vs RECORD-005's nominal reports, and the grids'
                          mos_tt/27 C units against the same

Exits 1 if any self-check fails: a staged byte that is not the pinned one, a
runner input that differs from what was staged, an extremum that disagrees with
klt's own per-measurement `worst_case`, or a nominal unit that does not
reproduce RECORD-005 to the last digit.
"""
import argparse
import csv
import json
import math
import pathlib
import sys

BENCH = pathlib.Path(__file__).resolve().parent.parent
LIMIT_KEYS = ("min", "max")


def load(rel):
    return json.loads((BENCH / rel).read_text())


def corner_label(c):
    vdd = c.get("supply_v", {}).get("Vdd", 3.3)
    return f"{c['process']}/{int(c['temperature_c'])}C/{vdd:.1f}V"


def vdd_of(c):
    return f"{c.get('supply_v', {}).get('Vdd', 3.3):.1f}"


def is_num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def fmt(v):
    return "" if v is None else repr(v)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--pinned-closure", default="testbench/pinned-closure.csv")
    ap.add_argument("--out-dir", default="corners/otabuf-pvt")
    ap.add_argument("--nominal-dir", default="reports",
                    help="where RECORD-005's sim.otabuf_*_nominal.json reports live")
    ap.add_argument("grids", nargs="+", metavar="GRID=REPORT")
    a = ap.parse_args()
    out = (BENCH / a.out_dir).resolve()
    out.mkdir(parents=True, exist_ok=True)
    problems = []

    # the report names staged files by basename; the closure manifest by staged path
    pinned = {pathlib.PurePosixPath(r["staged_name"]).name: r["sha256"]
              for r in csv.DictReader(open(BENCH / a.pinned_closure, newline=""))}
    grids = []
    for spec in a.grids:
        gid, _, rel = spec.partition("=")
        grids.append((gid, rel, load(rel)))

    # --- units.csv + extrema.csv -------------------------------------------------
    units, extrema, jobs = [], [], []
    for gid, rel, r in grids:
        rem = r["environment"]["remote"]
        top = {m["name"]: m for m in r["measurements"]}
        job = {
            "grid": gid, "report": rel, "netlist": r["netlist"]["path"],
            "status": r["status"], "job_id": rem["job_id"], "provider": rem["provider"],
            "region": rem["region"], "instance_type": rem["instance_type"],
            "lifecycle": rem["lifecycle"], "job_state": rem["state"],
            "exit_code": rem["exit_code"], "elapsed_seconds": rem["elapsed_seconds"],
            "concurrency": rem["concurrency"], "physical_cores": rem["physical_cores"],
            "engine_version": r["environment"]["engine_version"],
            "runner_klt_version": rem["runner_klt_version"],
            "client_klt_version": rem["client_klt_version"],
            "runner_compatibility": rem["runner_compatibility"],
            "capacity_wait_requested_s": rem["capacity_wait"]["requested_s"],
            "capacity_waited_s": rem["capacity_wait"]["waited_s"],
            "capacity_attempts": rem["capacity_wait"]["attempts"],
            "client_submitted_at": rem["client_submitted_at"],
            "client_launched_at": rem["client_launched_at"],
            "client_collected_at": rem["client_collected_at"],
            "corners": r["corner_count"], "passed": r["passed"], "failed": r["failed"],
            "errored": r["errored"], "inconclusive": r["inconclusive"],
            "models_lib_sha256": r["environment"]["models_lib_sha256"],
            "netlist_sha256": r["environment"]["netlist_sha256"],
        }
        jobs.append(job)
        by_name = {}
        for c in r["corners"]:
            for m in c["measurements"]:
                lim = top[m["name"]].get("limits") or {}
                row = {
                    "grid": gid, "corner_id": c["corner_id"], "corner": corner_label(c),
                    "mos": c["process"], "temp_c": int(c["temperature_c"]),
                    "vdd_v": vdd_of(c), "name": m["name"], "unit": m["unit"],
                    "value": fmt(m["value"]), "status": m["status"],
                    "margin": fmt(m.get("margin")),
                    "limit_min": fmt(lim.get("min")), "limit_max": fmt(lim.get("max")),
                    "runtime_s": c["runtime_s"], "job_id": rem["job_id"],
                }
                units.append(row)
                by_name.setdefault(m["name"], []).append((c, m, lim))
        for name, items in by_name.items():
            unit = items[0][1]["unit"]
            lim = items[0][2]
            nums = [(c, m) for c, m, _ in items if is_num(m["value"])]
            statuses = [m["status"] for _, m, _ in items]
            lo = min(nums, key=lambda t: t[1]["value"]) if nums else None
            hi = max(nums, key=lambda t: t[1]["value"]) if nums else None
            if "max" in lim:
                bind = hi
            elif "min" in lim:
                bind = lo
            else:
                bind = max(nums, key=lambda t: abs(t[1]["value"])) if nums else None
            margins = [m["margin"] for _, m, _ in items if is_num(m.get("margin"))]
            extrema.append({
                "grid": gid, "name": name, "unit": unit,
                "limit_min": fmt(lim.get("min")), "limit_max": fmt(lim.get("max")),
                "rows": len(items), "numeric": len(nums),
                "pass": statuses.count("pass"), "fail": statuses.count("fail"),
                "other": len(items) - statuses.count("pass") - statuses.count("fail"),
                "min": fmt(lo[1]["value"]) if lo else "",
                "min_corner": corner_label(lo[0]) if lo else "",
                "max": fmt(hi[1]["value"]) if hi else "",
                "max_corner": corner_label(hi[0]) if hi else "",
                "binding": fmt(bind[1]["value"]) if bind else "",
                "binding_corner": corner_label(bind[0]) if bind else "",
                "worst_margin": fmt(min(margins)) if margins else "",
                "fail_corners": ";".join(corner_label(c) for c, m, _ in items if m["status"] == "fail"),
            })
            # klt's own worst case must agree with the binding value for limited measurements
            wc = top[name].get("worst_case")
            if lim and wc and bind:
                if wc["corner_id"] != bind[0]["corner_id"] or wc["value"] != bind[1]["value"]:
                    problems.append(f"{gid}/{name}: binding {bind[1]['value']} at {bind[0]['corner_id']} "
                                    f"!= klt worst_case {wc['value']} at {wc['corner_id']}")

    def write_csv(name, rows, cols):
        with open(out / name, "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore")
            w.writeheader()
            w.writerows(rows)

    write_csv("units.csv", units, ["grid", "corner_id", "corner", "mos", "temp_c", "vdd_v", "name",
                                   "unit", "value", "status", "margin", "limit_min", "limit_max",
                                   "runtime_s", "job_id"])
    write_csv("extrema.csv", extrema, ["grid", "name", "unit", "limit_min", "limit_max", "rows",
                                       "numeric", "pass", "fail", "other", "min", "min_corner", "max",
                                       "max_corner", "binding", "binding_corner", "worst_margin",
                                       "fail_corners"])
    write_csv("batch-jobs.csv", jobs, list(jobs[0].keys()))

    # --- staged-pdk-check.json ----------------------------------------------------
    checks = {}
    for gid, rel, r in grids:
        staged = {e["name"]: e for e in r["environment"]["staged_model_inputs"]}
        runner = {e["name"]: e["sha256"] for e in r["environment"]["remote"].get("runner_model_inputs", [])}
        missing = sorted(n for n in pinned if n not in staged)
        extra = sorted(n for n in staged if n not in pinned)
        mismatch = sorted(n for n in staged if n in pinned and staged[n]["source_sha256"] != pinned[n])
        runner_diff = sorted(n for n in staged if runner.get(n) != staged[n]["sha256"])
        checks[gid] = {
            "report": rel, "job_id": r["environment"]["remote"]["job_id"],
            "pinned_files": len(pinned), "staged_files": len(staged),
            "source_sha256_missing": missing, "staged_not_pinned": extra,
            "source_sha256_mismatch": mismatch,
            "rewritten_by_staging": sorted(n for n in staged if staged[n].get("rewritten")),
            "runner_inputs": len(runner), "runner_input_sha256_differs_from_staged": runner_diff,
            "models_lib_sha256": r["environment"]["models_lib_sha256"],
            "runner_models_lib_sha256": r["environment"]["remote"].get("runner_models_lib_sha256"),
            "ok": not (missing or extra or mismatch or runner_diff),
        }
        if not checks[gid]["ok"]:
            problems.append(f"{gid}: staged/runner model inputs do not match the pinned closure: "
                            f"{json.dumps({k: v for k, v in checks[gid].items() if k not in ('ok', 'report', 'job_id')})}")
    (out / "staged-pdk-check.json").write_text(json.dumps(checks, indent=1) + "\n")

    # --- nominal-crosscheck.json --------------------------------------------------
    nominal_names = {"dc_pvt": "sim.otabuf_nominal.json", "cin_pvt": "sim.otabuf_cin_nominal.json",
                     "lg_pvt": "sim.otabuf_lg_nominal.json"}
    xc = {}
    reports = {gid: r for gid, _, r in grids}
    nom5 = {gid: load(f"{a.nominal_dir}/{fn}") for gid, fn in nominal_names.items()}
    if "probe" in reports:
        ref = nom5["dc_pvt"]["corners"][0]["measurements"]
        got = reports["probe"]["corners"][0]["measurements"]
        same = sum(1 for x, y in zip(ref, got) if x["name"] == y["name"] and x["value"] == y["value"])
        xc["probe_vs_RECORD-005_sim.otabuf_nominal.json"] = {"measurements": len(ref), "identical": same}
        if same != len(ref) or len(got) != len(ref):
            problems.append(f"probe: {same}/{len(ref)} measurements identical to RECORD-005 nominal")
    for gid, r in reports.items():
        if gid not in nominal_names:
            continue
        ref = nom5[gid]["corners"][0]["measurements"]
        unit = [c for c in r["corners"] if c["corner_id"] == "mos_tt/novdd/27C"]
        if len(unit) != 1:
            problems.append(f"{gid}: expected exactly one mos_tt/novdd/27C unit, found {len(unit)}")
            continue
        got = unit[0]["measurements"]
        same = sum(1 for x, y in zip(ref, got) if x["name"] == y["name"] and x["value"] == y["value"])
        xc[f"{gid}_mos_tt_27C_vs_RECORD-005_{nominal_names[gid]}"] = {"measurements": len(ref), "identical": same}
        if same != len(ref) or len(got) != len(ref):
            problems.append(f"{gid}: nominal unit {same}/{len(ref)} identical to RECORD-005")
    (out / "nominal-crosscheck.json").write_text(json.dumps(xc, indent=1) + "\n")

    for e in extrema:
        print(f"{e['grid']:8s} {e['name']:26s} rows {e['rows']:2d} pass {e['pass']:2d} fail {e['fail']:2d} "
              f"binding {e['binding']:>22s} at {e['binding_corner']}"
              + (f"  FAILS: {e['fail_corners']}" if e["fail_corners"] else ""))
    for gid, c in checks.items():
        print(f"staged-pdk {gid}: {c['staged_files']}/{c['pinned_files']} pinned source sha256 matched, "
              f"runner inputs differing from staged: {len(c['runner_input_sha256_differs_from_staged'])}")
    for k, v in xc.items():
        print(f"crosscheck {k}: {v['identical']}/{v['measurements']} identical")
    if problems:
        print("\n".join("PROBLEM: " + p for p in problems), file=sys.stderr)
        return 1
    print(f"wrote units.csv ({len(units)} rows), extrema.csv ({len(extrema)} rows), "
          f"batch-jobs.csv ({len(jobs)} rows), staged-pdk-check.json, nominal-crosscheck.json to {a.out_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
