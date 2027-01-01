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
    grid-reconciliation.json  per grid: the units and measurement rows its `.pinned`
                          request defines against the rows the report carries (missing,
                          duplicated, unexpected), and the report header's unit totals
                          against the rows counted
    staged-pdk-check.json per report: every staged model/OSDI file's source sha256 against
                          pinned-closure.csv, and the runner's complete model-input list
                          against what was staged (names both ways, then sha256)
    nominal-crosscheck.json  probe vs RECORD-005's nominal reports, and the grids'
                          mos_tt/27 C units against the same

Exits 1 if any self-check fails: a grid that was not supplied, was supplied
twice or is not one of the five; a unit or a measurement row that its request
defines and the report lacks, or that the report repeats or carries without the
request defining it; report header totals that disagree with the rows
collected; a staged byte that is not the pinned one; a runner model-input list
that is not exactly the staged one (a name on either side only, a repeated
name, or a different sha256); an extremum that disagrees with klt's own
per-measurement `worst_case`; or a nominal unit that does not reproduce
RECORD-005 to the last digit.  A failed limit or an errored unit is a result,
not a self-check failure: it stays in every table and is counted.
"""
import argparse
import collections
import csv
import json
import math
import pathlib
import sys

BENCH = pathlib.Path(__file__).resolve().parent.parent
LIMIT_KEYS = ("min", "max")
#: grid id -> the `.pinned` request that defines the grid.  Its corner axes are the
#: expected units and its `measurements` the expected rows per unit: a report is
#: reconciled against the request that was submitted, never against its own header.
REQUESTS = {
    "probe": "testbench/otabuf_probe.pinned.request.json",
    "dc_pvt": "testbench/otabuf_pvt.pinned.request.json",
    "supply": "testbench/otabuf_supply.pinned.request.json",
    "cin_pvt": "testbench/otabuf_cin_pvt.pinned.request.json",
    "lg_pvt": "testbench/otabuf_lg_pvt.pinned.request.json",
}
#: report header total -> the per-unit `status` it counts (klt's own rollup rule)
HEADER_COUNTS = {"passed": "pass", "failed": "fail", "errored": "error",
                 "inconclusive": "inconclusive"}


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


def repeated(names):
    """The names that occur more than once, sorted."""
    return sorted(n for n, k in collections.Counter(names).items() if k > 1)


def expected_units(req):
    """The units a request's `corners` block defines: {corner_id: (process, supply_v, temp)}.

    klt spells a unit `<process>/<supply>V/<temp>C`, with `novdd` for a request that
    declares no supply axis.  Only the axes RECORD-008's requests use are expanded
    (process, temperature_c, one supply rail); any other axis raises instead of
    being guessed, and an id spelled differently from klt's fails the reconciliation.
    """
    spec = req["corners"]
    rails = spec.get("supply_v") or {}
    unknown = sorted(set(spec) - {"process", "temperature_c", "supply_v"})
    if unknown or len(rails) > 1:
        raise ValueError(f"corner axes this collector cannot expand: {unknown or sorted(rails)}")
    supplies = [{rail: v} for rail, values in rails.items() for v in values] or [{}]
    units = {}
    for process in spec["process"]:
        for supply in supplies:
            for temp in spec["temperature_c"]:
                rail = "".join(f"{v:.3f}V" for v in supply.values()) or "novdd"
                t = int(temp) if float(temp).is_integer() else temp
                units[f"{process}/{rail}/{t}C"] = (process, supply, temp)
    return units


def reconcile(gid, req_rel, req, r):
    """Reconcile one report with the request that defines its grid.

    Returns (entry, problems); `entry` is the grid's part of grid-reconciliation.json.
    Every list in it names evidence that is missing, repeated or not the request's.
    """
    return reconcile_units(gid, req_rel, req, r, expected_units(req))


def reconcile_units(gid, req_rel, req, r, units, require_pass=False):
    """`reconcile` for a corner expansion the caller has already made: `units` is
    {corner_id: (process, supply_v, temp)}.

    A failed limit or an errored unit is a result by default.  With `require_pass`
    every measurement value must also be a finite number and every unit must pass,
    and the entry names the ones that do not.
    """
    declared = [m["name"] for m in req["measurements"]]
    rollup = [m["name"] for m in r["measurements"]]
    rows = r["corners"]
    ids = [c["corner_id"] for c in rows]
    missing, twice, undeclared, identity, unknown, graded = [], [], [], [], [], []
    invalid_values, not_passed = [], []
    for c in rows:
        cid = c["corner_id"]
        names = [m["name"] for m in c["measurements"]]
        if require_pass:
            invalid_values += [f"{cid}:{m['name']}" for m in c["measurements"]
                               if not is_num(m.get("value"))]
            if c["status"] != "pass":
                not_passed.append(cid)
        missing += [f"{cid}:{n}" for n in declared if n not in names]
        twice += [f"{cid}:{n}" for n in repeated(names)]
        undeclared += [f"{cid}:{n}" for n in sorted(set(names) - set(declared))]
        if cid in units and (c["process"], c.get("supply_v") or {}, c["temperature_c"]) != units[cid]:
            identity.append(cid)
        got = {m["status"] for m in c["measurements"]}
        if c["status"] not in HEADER_COUNTS.values():
            unknown.append(cid)
        elif (c["status"] == "pass" and got - {"pass"}) or (c["status"] == "fail" and "fail" not in got):
            graded.append(cid)
    header = {"corner_count": r["corner_count"], **{k: r[k] for k in HEADER_COUNTS}}
    counted = {"corner_count": len(rows),
               **{k: sum(1 for c in rows if c["status"] == s) for k, s in HEADER_COUNTS.items()}}
    report_netlist = pathlib.PurePosixPath(r["netlist"]["path"]).name
    entry = {
        "request": req_rel, "request_netlist": req["netlist"], "report_netlist": report_netlist,
        "units_expected": len(units), "units_collected": len(rows),
        "units_missing": [u for u in units if u not in ids],
        "units_duplicated": repeated(ids),
        "units_unexpected": sorted(set(ids) - set(units)),
        "units_identity_differs_from_request": identity,
        "measurements_declared": len(declared),
        "measurements_declared_twice": repeated(declared),
        "measurements_rollup_differs_from_request": sorted(set(rollup) ^ set(declared)) + repeated(rollup),
        "measurement_rows_expected": len(units) * len(declared),
        "measurement_rows_collected": sum(len(c["measurements"]) for c in rows),
        "measurement_rows_missing": missing,
        **({"measurement_values_invalid": invalid_values} if require_pass else {}),
        "measurement_rows_duplicated": twice,
        "measurement_rows_undeclared": undeclared,
        "header_totals": header, "counted_totals": counted,
        "units_status_unknown": unknown,
        "units_status_differs_from_measurements": graded,
        **({"units_not_passed": not_passed} if require_pass else {}),
    }
    problems = [f"{gid}: {key}: {', '.join(val)}" for key, val in entry.items()
                if isinstance(val, list) and val]
    if header != counted:
        problems.append(f"{gid}: report header totals {header} != rows collected {counted}")
    if report_netlist != req["netlist"]:
        problems.append(f"{gid}: report is of {report_netlist}, {req_rel} names {req['netlist']}")
    entry["ok"] = not problems
    return entry, problems


def staged_pdk_check(rel, r, pinned):
    """One report's entry of staged-pdk-check.json.

    Every staged model/OSDI file's source sha256 against `pinned` ({file name:
    sha256} of the closure manifest), then the runner's complete model-input
    list against what was staged: names both ways, repeats, then sha256.  Every
    list names a fault; `ok` says the report staged exactly the pinned closure
    and the runner ran exactly that.
    """
    staged_rows = r["environment"]["staged_model_inputs"]
    runner_rows = r["environment"]["remote"].get("runner_model_inputs") or []
    staged = {e["name"]: e for e in staged_rows}
    runner = {e["name"]: e["sha256"] for e in runner_rows}
    missing = sorted(n for n in pinned if n not in staged)
    extra = sorted(n for n in staged if n not in pinned)
    mismatch = sorted(n for n in staged if n in pinned and staged[n]["source_sha256"] != pinned[n])
    # the runner's list is compared whole: names both ways, repeats, then sha256
    runner_only = sorted(n for n in runner if n not in staged)
    staged_only = sorted(n for n in staged if n not in runner)
    runner_diff = sorted(n for n in staged if n in runner and runner[n] != staged[n]["sha256"])
    staged_twice = repeated(e["name"] for e in staged_rows)
    runner_twice = repeated(e["name"] for e in runner_rows)
    return {
        "report": rel, "job_id": r["environment"]["remote"]["job_id"],
        "pinned_files": len(pinned), "staged_files": len(staged_rows),
        "source_sha256_missing": missing, "staged_not_pinned": extra,
        "source_sha256_mismatch": mismatch, "staged_name_repeated": staged_twice,
        "rewritten_by_staging": sorted(n for n in staged if staged[n].get("rewritten")),
        "runner_inputs": len(runner_rows),
        "runner_not_staged": runner_only, "staged_not_on_runner": staged_only,
        "runner_name_repeated": runner_twice,
        "runner_input_sha256_differs_from_staged": runner_diff,
        "models_lib_sha256": r["environment"]["models_lib_sha256"],
        "runner_models_lib_sha256": r["environment"]["remote"].get("runner_models_lib_sha256"),
        "ok": not (missing or extra or mismatch or staged_twice or runner_only or staged_only
                   or runner_twice or runner_diff),
    }


def report_tables(gid, rel, r, request_limits=None, leg=None):
    """One report's rows of units.csv, extrema.csv and batch-jobs.csv.

    Returns (units, extrema, job, problems): a unit row per corner x measurement
    in report order; an extrema row per measurement in first-seen order (min, max
    and the BINDING value, each with its corner -- the first corner wins a tie);
    the report's job row; and the faults of the worst-case self-check.

    By default the limits are the report's own (its `measurements` rollup), and
    klt's `worst_case` is compared with the binding value of a limited
    measurement wherever the report carries one (RECORD-008's rule).  With
    `request_limits`, the {measurement name: limits} of the request that defines
    the grid, the limits are the request's instead: report limits that are
    missing or different are a fault, and so is a limited measurement with a
    binding value whose `worst_case` is missing or different.  `leg` adds a `leg`
    column after `grid` to every row.
    """
    rem = r["environment"]["remote"]
    top = {m["name"]: m for m in r["measurements"]}
    limits = request_limits
    if limits is None:
        limits = {name: m.get("limits") or {} for name, m in top.items()}
    ident = {"grid": gid} if leg is None else {"grid": gid, "leg": leg}
    job = {
        **ident, "report": rel, "netlist": r["netlist"]["path"],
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
    units, extrema, problems, by_name = [], [], [], {}
    for c in r["corners"]:
        for m in c["measurements"]:
            lim = limits.get(m["name"], {})
            units.append({
                **ident, "corner_id": c["corner_id"], "corner": corner_label(c),
                "mos": c["process"], "temp_c": int(c["temperature_c"]),
                "vdd_v": vdd_of(c), "name": m["name"], "unit": m["unit"],
                "value": fmt(m["value"]), "status": m["status"],
                "margin": fmt(m.get("margin")),
                "limit_min": fmt(lim.get("min")), "limit_max": fmt(lim.get("max")),
                "runtime_s": c["runtime_s"], "job_id": rem["job_id"],
            })
            by_name.setdefault(m["name"], []).append((c, m))
    for name, items in by_name.items():
        lim = limits.get(name, {})
        nums = [(c, m) for c, m in items if is_num(m["value"])]
        statuses = [m["status"] for _, m in items]
        lo = min(nums, key=lambda t: t[1]["value"]) if nums else None
        hi = max(nums, key=lambda t: t[1]["value"]) if nums else None
        if "max" in lim:
            bind = hi
        elif "min" in lim:
            bind = lo
        else:
            bind = max(nums, key=lambda t: abs(t[1]["value"])) if nums else None
        margins = [m["margin"] for _, m in items if is_num(m.get("margin"))]
        extrema.append({
            **ident, "name": name, "unit": items[0][1]["unit"],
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
            "fail_corners": ";".join(corner_label(c) for c, m in items if m["status"] == "fail"),
        })
        # klt's own worst case must agree with the binding value for limited measurements
        reported = top.get(name, {})
        wc = reported.get("worst_case")
        if request_limits is None:
            if lim and wc and bind and (wc["corner_id"] != bind[0]["corner_id"]
                                        or wc["value"] != bind[1]["value"]):
                problems.append(f"{gid}/{name}: binding {bind[1]['value']} at {bind[0]['corner_id']} "
                                f"!= klt worst_case {wc['value']} at {wc['corner_id']}")
        else:
            wc = wc or {}
            if (reported.get("limits") or {}) != lim:
                problems.append(f"{gid}/{name}: report limits {reported.get('limits')} differ from request {lim}")
            if lim and bind and (wc.get("corner_id") != bind[0]["corner_id"]
                                 or wc.get("value") != bind[1]["value"]):
                problems.append(f"{gid}/{name}: expected klt worst_case {bind[1]['value']} at "
                                f"{bind[0]['corner_id']}, got {wc}")
    return units, extrema, job, problems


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
    closure = list(csv.DictReader(open(BENCH / a.pinned_closure, newline="")))
    pinned = {pathlib.PurePosixPath(r["staged_name"]).name: r["sha256"] for r in closure}
    if len(pinned) != len(closure):
        problems.append(f"{a.pinned_closure}: {len(closure)} rows but {len(pinned)} distinct file names")
    grids = []
    for spec in a.grids:
        gid, _, rel = spec.partition("=")
        grids.append((gid, rel, load(rel)))
    supplied = [gid for gid, _, _ in grids]
    for gid in repeated(supplied):
        problems.append(f"{gid}: supplied {supplied.count(gid)} times; its rows repeat in every table")
    for gid in sorted(set(supplied) - set(REQUESTS)):
        problems.append(f"{gid}: not a RECORD-008 grid ({', '.join(REQUESTS)}); "
                        "no request to reconcile it against")

    # --- grid-reconciliation.json: what each request defines vs what was collected --
    recon = {}
    for gid, rel, r in grids:
        if gid not in REQUESTS or gid in recon:
            continue
        entry, faults = reconcile(gid, REQUESTS[gid], load(REQUESTS[gid]), r)
        recon[gid] = {"report": rel, "job_id": r["environment"]["remote"]["job_id"], **entry}
        problems += faults
    for gid, req_rel in REQUESTS.items():
        if gid not in recon:
            owed = expected_units(load(req_rel))
            recon[gid] = {"report": None, "request": req_rel, "units_expected": len(owed),
                          "units_collected": 0, "units_missing": list(owed), "ok": False}
            problems.append(f"{gid}: grid not supplied; its {len(owed)} units are missing from "
                            f"every table: {', '.join(owed)}")
    recon = {gid: recon[gid] for gid in REQUESTS}
    (out / "grid-reconciliation.json").write_text(json.dumps(recon, indent=1) + "\n")

    # --- units.csv + extrema.csv + batch-jobs.csv ----------------------------------
    units, extrema, jobs = [], [], []
    for gid, rel, r in grids:
        rows, ext, job, faults = report_tables(gid, rel, r)
        units += rows
        extrema += ext
        jobs.append(job)
        problems += faults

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
        checks[gid] = staged_pdk_check(rel, r, pinned)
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
    for gid, c in recon.items():
        if c["report"] is None:
            print(f"reconcile {gid}: not supplied, {c['units_expected']} units missing")
            continue
        t = c["counted_totals"]
        print(f"reconcile {gid}: {c['units_collected']}/{c['units_expected']} units, "
              f"{c['measurement_rows_collected']}/{c['measurement_rows_expected']} measurement rows, "
              f"counted {t['passed']} pass / {t['failed']} fail / {t['errored']} error / "
              f"{t['inconclusive']} inconclusive: {'ok' if c['ok'] else 'NOT RECONCILED'}")
    for gid, c in checks.items():
        print(f"staged-pdk {gid}: {c['staged_files']}/{c['pinned_files']} pinned source sha256 matched, "
              f"runner inputs {c['runner_inputs']}: not staged {len(c['runner_not_staged'])}, "
              f"staged but absent {len(c['staged_not_on_runner'])}, "
              f"sha256 differing from staged {len(c['runner_input_sha256_differs_from_staged'])}")
    for k, v in xc.items():
        print(f"crosscheck {k}: {v['identical']}/{v['measurements']} identical")
    if problems:
        print("\n".join("PROBLEM: " + p for p in problems), file=sys.stderr)
        return 1
    print(f"wrote units.csv ({len(units)} rows), extrema.csv ({len(extrema)} rows), "
          f"batch-jobs.csv ({len(jobs)} rows), grid-reconciliation.json, staged-pdk-check.json, "
          f"nominal-crosscheck.json to {a.out_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
