#!/usr/bin/env python3
"""sg13g2-pll :: sim/sg13cmos5l-cp-icp-trim/testbench/collect_otabuf_r2.py
(issue #671, RECORD-009 of this slug).  DR-010 Amendment 1.

Collects the six pinned batch reports of RECORD-009 (RECORD-008's five grids
re-run on the re-sized cp_dumpbuf, plus the pre-#165 source-follower control)
into flat tables with corner identity, and grades the provenance the record
claims.  Run from the bench directory; stdlib only, no klt:

    python3 -I testbench/collect_otabuf_r2.py \
        --pinned-closure testbench/pinned-closure.r2.csv \
        --baseline corners/otabuf-pvt/extrema.csv \
        --out-dir corners/otabuf-pvt-r2 \
        probe=reports/sim.otabuf_probe.r2.pinned-batch.json \
        dc_pvt=reports/sim.otabuf_pvt.r2.pinned-batch.json \
        supply=reports/sim.otabuf_supply.r2.pinned-batch.json \
        cin_pvt=reports/sim.otabuf_cin_pvt.r2.pinned-batch.json \
        lg_pvt=reports/sim.otabuf_lg_pvt.r2.pinned-batch.json \
        control=reports/sim.otabuf_control.r2.pinned-batch.json

Same reconciliation, staged-PDK and extrema checks as RECORD-008's collector
(`collect_otabuf_pvt.py`, whose helpers this imports and whose logic is not
re-derived), plus the checks this record owes:

    baseline-delta.json   per grid x measurement: RECORD-008's binding value and
                          corner against this run's, and the signed change
    control-check.json    the source-follower control FAILS condition 1 at every
                          trim code and reproduces RECORD-005's control figures
    probe-consistency.json  the probe unit equals the DC grid's mos_tt/27 C unit

Exits 1 if any self-check fails: the RECORD-008 set (a grid not supplied,
supplied twice or unknown; a unit or measurement row its request defines and
the report lacks, repeats or carries undeclared; header totals that disagree
with the rows; a staged byte that is not the pinned one; a runner model-input
list that is not the staged one; an extremum that disagrees with klt's own
worst_case), or this record's: a control that passes any offset limit or
differs from RECORD-005's figures; a probe that is not the grid's own unit; a
re-sized report whose netlist closure is not the r2 snapshot.  A failed limit
on a re-sized grid is a result and stays in every table.
"""
import argparse
import csv
import hashlib
import json
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))  # python3 -I: no script dir
import collect_otabuf_pvt as base  # noqa: E402

BENCH = base.BENCH
REQUESTS = {
    "probe": "testbench/otabuf_probe.r2.pinned.request.json",
    "dc_pvt": "testbench/otabuf_pvt.r2.pinned.request.json",
    "supply": "testbench/otabuf_supply.r2.pinned.request.json",
    "cin_pvt": "testbench/otabuf_cin_pvt.r2.pinned.request.json",
    "lg_pvt": "testbench/otabuf_lg_pvt.r2.pinned.request.json",
    "control": "testbench/otabuf_control.pinned.request.json",
}
R2_SNAPSHOT = "netlist-snapshots/cp_otabuf_r2.spice"
CONTROL_SNAPSHOT = "netlist-snapshots/cp.spice"
RECORD5_CONTROL = "reports/sim.otabuf_control_nominal.json"
OFFSET_LIMITS = [f"ofs_off_max_mv_{t}" for t in ("2p5", "5", "10", "20", "40", "80")]


def sha256(rel):
    return hashlib.sha256((BENCH / rel).read_bytes()).hexdigest()


def closures(rep):
    """(client {basename: sha256}, runner [sha256]) of a report's netlist closure.  The
    worker's own list carries hashes only (--portable-paths), so the runner side is
    checked by membership and the client side by name."""
    env = rep["environment"]
    client = {pathlib.PurePosixPath(c["path"]).name: c["sha256"] for c in env.get("netlist_closure") or []}
    runner = [c["sha256"] for c in env["remote"].get("runner_netlist_closure") or []]
    return client, runner


def as_staged(text):
    """The top deck as the worker runs it: klt stages the closure flat and rewrites
    each relative `.include` to the quoted bare file name."""
    return re.sub(r'(?m)^\.include \.\./netlist-snapshots/(\S+)$', r'.include "\1"', text)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--pinned-closure", default="testbench/pinned-closure.r2.csv")
    ap.add_argument("--baseline", default="corners/otabuf-pvt/extrema.csv")
    ap.add_argument("--out-dir", default="corners/otabuf-pvt-r2")
    ap.add_argument("grids", nargs="+", metavar="GRID=REPORT")
    a = ap.parse_args()
    out = (BENCH / a.out_dir).resolve()
    out.mkdir(parents=True, exist_ok=True)
    problems = []

    closure = list(csv.DictReader(open(BENCH / a.pinned_closure, newline="")))
    pinned = {pathlib.PurePosixPath(r["staged_name"]).name: r["sha256"] for r in closure}
    if len(pinned) != len(closure):
        problems.append(f"{a.pinned_closure}: {len(closure)} rows but {len(pinned)} distinct file names")
    grids = []
    for spec in a.grids:
        gid, _, rel = spec.partition("=")
        grids.append((gid, rel, base.load(rel)))
    supplied = [gid for gid, _, _ in grids]
    for gid in base.repeated(supplied):
        problems.append(f"{gid}: supplied {supplied.count(gid)} times; its rows repeat in every table")
    for gid in sorted(set(supplied) - set(REQUESTS)):
        problems.append(f"{gid}: not a RECORD-009 grid ({', '.join(REQUESTS)}); no request to reconcile it against")

    # --- reconciliation against each request (RECORD-008's reconcile, verbatim) ---
    recon = {}
    for gid, rel, r in grids:
        if gid not in REQUESTS or gid in recon:
            continue
        entry, faults = base.reconcile(gid, REQUESTS[gid], base.load(REQUESTS[gid]), r)
        recon[gid] = {"report": rel, "job_id": r["environment"]["remote"]["job_id"], **entry}
        problems += faults
    for gid, req_rel in REQUESTS.items():
        if gid not in recon:
            owed = base.expected_units(base.load(req_rel))
            recon[gid] = {"report": None, "request": req_rel, "units_expected": len(owed),
                          "units_collected": 0, "units_missing": list(owed), "ok": False}
            problems.append(f"{gid}: grid not supplied; its {len(owed)} units are missing: {', '.join(owed)}")
    recon = {gid: recon[gid] for gid in REQUESTS}
    (out / "grid-reconciliation.json").write_text(json.dumps(recon, indent=1) + "\n")

    # --- DUT closure: the re-sized grids ran the r2 snapshot, the control the follower ---
    dut = {}
    want = {gid: R2_SNAPSHOT for gid in REQUESTS}
    want["control"] = CONTROL_SNAPSHOT
    for gid, rel, r in grids:
        if gid not in REQUESTS:
            continue
        client, runner = closures(r)
        digest = sha256(want[gid])
        # The include alone does not fix the circuit (the loop-gain deck carries the
        # buffer's device lines inline), so bind the requested top deck as well.
        deck = f"testbench/{base.load(REQUESTS[gid])['netlist']}"
        deck_name, deck_sha = pathlib.PurePosixPath(deck).name, sha256(deck)
        staged_sha = hashlib.sha256(as_staged((BENCH / deck).read_text()).encode()).hexdigest()
        deck_ok = (rep_sha := r["environment"].get("netlist_sha256")) == deck_sha \
            and client.get(deck_name) == deck_sha and staged_sha in runner
        ok = deck_ok and digest in runner and client.get(pathlib.PurePosixPath(want[gid]).name) == digest
        dut[gid] = {"report": rel, "expected_snapshot": want[gid], "expected_sha256": digest,
                    "requested_deck": deck, "requested_deck_sha256": deck_sha,
                    "staged_deck_sha256": staged_sha, "report_netlist_sha256": rep_sha,
                    "client_netlist_closure": client, "runner_netlist_closure": runner,
                    "runner_models_lib_sha256": r["environment"]["remote"].get("runner_models_lib_sha256"),
                    "ok": ok}
        if not ok:
            problems.append(f"{gid}: closure does not carry {want[gid]} at {digest} and {deck} at "
                            f"{deck_sha} (staged {staged_sha}): report {rep_sha}, client {client}, runner {runner}")
    (out / "dut-closure-check.json").write_text(json.dumps(dut, indent=1) + "\n")

    # --- units.csv + extrema.csv + batch-jobs.csv (RECORD-008's rules, verbatim) ---
    units, extrema, jobs = [], [], []
    for gid, rel, r in grids:
        rem = r["environment"]["remote"]
        top = {m["name"]: m for m in r["measurements"]}
        jobs.append({
            "grid": gid, "report": rel, "netlist": r["netlist"]["path"], "status": r["status"],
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
                lim = top.get(m["name"], {}).get("limits") or {}
                units.append({
                    "grid": gid, "corner_id": c["corner_id"], "corner": base.corner_label(c),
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
            if "max" in lim:
                bind = hi
            elif "min" in lim:
                bind = lo
            else:
                bind = max(nums, key=lambda t: abs(t[1]["value"])) if nums else None
            margins = [m["margin"] for _, m, _ in items if base.is_num(m.get("margin"))]
            extrema.append({
                "grid": gid, "name": name, "unit": unit, "limit_min": base.fmt(lim.get("min")),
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
            wc = top.get(name, {}).get("worst_case")
            if lim and wc and bind and (wc["corner_id"] != bind[0]["corner_id"] or wc["value"] != bind[1]["value"]):
                problems.append(f"{gid}/{name}: binding {bind[1]['value']} at {bind[0]['corner_id']} "
                                f"!= klt worst_case {wc['value']} at {wc['corner_id']}")

    def write_csv(name, rows, cols):
        with open(out / name, "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore")
            w.writeheader()
            w.writerows(rows)

    write_csv("units.csv", units, ["grid", "corner_id", "corner", "mos", "temp_c", "vdd_v", "name", "unit", "value",
                                   "status", "margin", "limit_min", "limit_max", "runtime_s", "job_id"])
    write_csv("extrema.csv", extrema, ["grid", "name", "unit", "limit_min", "limit_max", "rows", "numeric", "pass", "fail",
                                       "other", "min", "min_corner", "max", "max_corner", "binding", "binding_corner",
                                       "worst_margin", "fail_corners"])
    write_csv("batch-jobs.csv", jobs, list(jobs[0].keys()))

    # --- staged-pdk-check.json (RECORD-008's rules, verbatim) ---
    checks = {}
    for gid, rel, r in grids:
        if gid not in REQUESTS:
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

    # --- baseline-delta.json: RECORD-008's binding values against this run's ---
    baseline = {(r["grid"], r["name"]): r for r in csv.DictReader(open(BENCH / a.baseline, newline=""))}
    delta = []
    for e in extrema:
        b = baseline.get((e["grid"], e["name"]))
        if not b or not (base.is_num(float(e["binding"])) and base.is_num(float(b["binding"]))):
            continue
        delta.append({
            "grid": e["grid"], "name": e["name"], "unit": e["unit"], "limit_min": e["limit_min"], "limit_max": e["limit_max"],
            "record8_binding": b["binding"], "record8_corner": b["binding_corner"],
            "record9_binding": e["binding"], "record9_corner": e["binding_corner"],
            "record9_minus_record8": base.fmt(float(e["binding"]) - float(b["binding"])),
            "record8_worst_margin": b["worst_margin"], "record9_worst_margin": e["worst_margin"],
            "record8_fail_corners": b["fail_corners"], "record9_fail_corners": e["fail_corners"],
        })
    (out / "baseline-delta.json").write_text(json.dumps(delta, indent=1) + "\n")

    # --- control-check.json: the follower still fails condition 1, as in RECORD-005 ---
    reports = {gid: r for gid, _, r in grids}
    ctrl = {}
    if "control" not in reports:
        problems.append("control: the source-follower control report was not supplied")
    else:
        got = {m["name"]: m for m in reports["control"]["corners"][0]["measurements"]}
        ref = {m["name"]: m for m in base.load(RECORD5_CONTROL)["corners"][0]["measurements"]}
        for n in OFFSET_LIMITS:
            same = got[n]["value"] == ref[n]["value"]
            ctrl[n] = {"value": got[n]["value"], "status": got[n]["status"], "record5_value": ref[n]["value"],
                       "equals_record5": same}
            if got[n]["status"] != "fail":
                problems.append(f"control/{n}: {got[n]['status']}; the negative control must fail condition 1")
            if not same:
                problems.append(f"control/{n}: {got[n]['value']} != RECORD-005's {ref[n]['value']}")
        ctrl["_corner"] = reports["control"]["corners"][0]["corner_id"]
    (out / "control-check.json").write_text(json.dumps(ctrl, indent=1) + "\n")

    # --- probe-consistency.json: the probe is the DC grid's own mos_tt/27 C unit ---
    cons = {}
    if "probe" in reports and "dc_pvt" in reports:
        p = reports["probe"]["corners"][0]["measurements"]
        unit = [c for c in reports["dc_pvt"]["corners"] if c["corner_id"] == "mos_tt/novdd/27C"]
        if len(unit) != 1:
            problems.append(f"dc_pvt: expected exactly one mos_tt/novdd/27C unit, found {len(unit)}")
        else:
            g = unit[0]["measurements"]
            same = sum(1 for x, y in zip(p, g) if x["name"] == y["name"] and x["value"] == y["value"])
            cons = {"probe_corner": reports["probe"]["corners"][0]["corner_id"], "grid_corner": unit[0]["corner_id"],
                    "measurements": len(p), "identical": same}
            if same != len(p) or len(g) != len(p):
                problems.append(f"probe: {same}/{len(p)} measurements identical to the DC grid's nominal unit")
    (out / "probe-consistency.json").write_text(json.dumps(cons, indent=1) + "\n")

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
    if problems:
        print("\nPROBLEMS:")
        for p in problems:
            print("  " + p)
        return 1
    print(f"\nall checks passed; tables in {a.out_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
