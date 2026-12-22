#!/usr/bin/env python3
"""sg13g2-pll :: sim/sg13cmos5l-cp-icp-trim/testbench/collect_pulse_r2.py
(issue #672, RECORD-010 of this slug).  DR-010 Amendment 1 charge per pulse.

Collects the batch reports of RECORD-010 (the open-loop charge-per-pulse bench
of `gen_pulse_charge_r2.py`: two one-unit probes and the `actual` / `ideal0` /
`matched` grids) into flat tables, fits every unit's charge per pulse, grades
the provenance the record claims, and normalizes the error charge by the
measured plateau current times a reference period.  Run from the bench
directory; stdlib only, no klt:

    python3 -I testbench/collect_pulse_r2.py \\
        --pinned-closure testbench/pinned-closure.pulse-r2.csv \\
        --out-dir corners/pulse-r2 \\
        probe_actual=reports/sim.pulse_r2_probe_actual.json \\
        probe_ideal0=reports/sim.pulse_r2_probe_ideal0.json \\
        actual=reports/sim.pulse_r2_actual.json ideal0=reports/sim.pulse_r2_ideal0.json \\
        matched=reports/sim.pulse_r2_matched.json

(`offsets.csv`, which phase B's generator reads, is written from the `actual`
grid alone, so the collector can be run before the `matched` grid exists; a
grid not supplied is reported as owed and is not an error unless `--complete`
is given.)

Writes, all under --out-dir:
    units.csv           one row per unit: corner identity, control, idle levels
                        (VDUMP, VOUT, the signed offset, both sw nodes, supply
                        current), settling and baseline figures, job id
    pulses.csv          one row per applied pulse: raw charge q, the remainder qt
                        after the window, the pre-pulse baseline, the plateau
    fits.csv            one row per unit x mode: Q(w) = I w + Q0 (OLS over the
                        six pulses of a mode, baseline-corrected), Q0 per
                        repetition, the direct plateau current, the fit residual
    offsets.csv         the actual buffer's signed idle VDUMP - VOUT per
                        condition (the matched control's input)
    per-cycle.csv       one row per unit x reference-frequency endpoint: the
                        charge and signed phase at the correcting leg current
                        (UP for a deficit, DN for an excess)
                        (RECORD-006's "predicted phase error" form), normalized
                        twice: by that leg's fit slope dQ/dw and, in the
                        `*_pl_*` columns, by its direct 6.4 ns plateau average
    decomposition.csv   one row per condition: Q0 of the three controls and the
                        level term (matched - ideal0) and buffer-dynamics term
                        (actual - matched) they separate
    batch-jobs.csv, grid-reconciliation.json, staged-pdk-check.json,
    dut-closure-check.json, probe-consistency.json, settling-check.json,
    matched-check.json, summary.json

Exits 1 if any self-check fails: a grid not supplied (`--complete`), supplied
twice or unknown; a unit or measurement row its request defines and the report
lacks, repeats or carries undeclared; a corner identity that differs from the
request's; header totals that disagree with the rows; a unit that did not pass;
a staged byte that is not the pinned one; a runner model-input list that is not
the staged one; a deck or snapshot hash that is not the committed one (the deck
re-derived from the generator); a probe any of whose measurements differs from
its grid's unit at the same condition (each one named with both values); a
pulse whose post-window remainder exceeds QT_MAX_C (the window did not reach
the settled baseline); an ideal control whose idle VDUMP is not its commanded
level; a matched unit whose scaled FOFS rail differs from the signed actual
offset or whose measured idle VDUMP differs from the actual measurement; a
correcting current whose charge per cycle is zero or non-finite. A large
error charge is a result, never a self-check failure.
"""
import argparse
import csv
import fcntl
import hashlib
import json
import os
import pathlib
import re
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))  # python3 -I: no script dir
import collect_otabuf_pvt as base  # noqa: E402
import gen_pulse_charge_r2 as gen  # noqa: E402

BENCH = base.BENCH
#: grid id -> (control, the request that defines the grid)
GRIDS = {
    "probe_actual": ("actual", "testbench/pulse_r2_probe_actual.request.json"),
    "probe_ideal0": ("ideal0", "testbench/pulse_r2_probe_ideal0.request.json"),
    "actual": ("actual", "testbench/pulse_r2_actual.request.json"),
    "ideal0": ("ideal0", "testbench/pulse_r2_ideal0.request.json"),
    "matched": ("matched", "testbench/pulse_r2_matched.request.json"),
}
#: the reference-frequency endpoints the error charge is normalized at
#: (MHz): DR-014's corner union and PVT intersection, and the real-divider
#: loop's own 600 MHz / N = 64 tuple (RECORD-003).
FREF_MHZ = {"union_floor": 3.5060, "intersection_floor": 4.3167, "lock_point": 9.3750,
            "intersection_ceiling": 17.4029, "union_ceiling": 24.4058}
#: self-check bounds (a breach is a method failure, not a result)
QT_MAX_C = 0.02e-15        # |remainder after the integration window| per pulse
LEVEL_TOL_V = 2e-5         # an ideal control's idle VDUMP vs its commanded level
RAIL_TOL_V = 1e-4 * 1e-6   # the matched FOFS rail vs the signed offset (in output volts)
MODES = gen.MODES


def sha256_file(path):
    return hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()


def corner_id(unit):
    """klt's spelling of a `corners.units` record: rails sorted by name, three
    decimals each, the last suffixed with V."""
    rails = unit["supply_v"]
    return (f"{unit['process']}/" + "_".join(f"{k}={rails[k]:.3f}" for k in sorted(rails))
            + f"V/{int(unit['temperature_c'])}C")


def condition(c):
    """(mos, temp_c, vdd_v, code_ua, vout_v) of a report corner."""
    s = c["supply_v"]
    return (c["process"], int(c["temperature_c"]), float(s["Vdd"]), float(s["Vbias"]), float(s["Vout"]))


def expected_units(req):
    return {corner_id(u): u for u in req["corners"]["units"]}


def reconcile(gid, req_rel, req, r):
    """RECORD-008's reconciliation (`collect_otabuf_pvt.reconcile`), for an
    explicit unit list: every unit and measurement row the request defines
    against the rows the report carries, and the header totals against the
    rows counted."""
    units = expected_units(req)
    declared = [m["name"] for m in req["measurements"]]
    rollup = [m["name"] for m in r["measurements"]]
    rows = r["corners"]
    ids = [c["corner_id"] for c in rows]
    missing, twice, undeclared, identity, unknown, graded, failed = [], [], [], [], [], [], []
    invalid_values = []
    for c in rows:
        cid = c["corner_id"]
        names = [m["name"] for m in c["measurements"]]
        invalid_values.extend(f"{cid}:{m['name']}" for m in c["measurements"]
                              if not base.is_num(m.get("value")))
        missing += [f"{cid}:{n}" for n in declared if n not in names]
        twice += [f"{cid}:{n}" for n in base.repeated(names)]
        undeclared += [f"{cid}:{n}" for n in sorted(set(names) - set(declared))]
        if cid in units:
            u = units[cid]
            got = (c["process"], c["temperature_c"], c["supply_v"])
            want = (u["process"], u["temperature_c"], u["supply_v"])
            if got != want:
                identity.append(cid)
        got = {m["status"] for m in c["measurements"]}
        if c["status"] not in base.HEADER_COUNTS.values():
            unknown.append(cid)
        elif (c["status"] == "pass" and got - {"pass"}) or (c["status"] == "fail" and "fail" not in got):
            graded.append(cid)
        if c["status"] != "pass":
            failed.append(cid)
    header = {"corner_count": r["corner_count"], **{k: r[k] for k in base.HEADER_COUNTS}}
    counted = {"corner_count": len(rows),
               **{k: sum(1 for c in rows if c["status"] == s) for k, s in base.HEADER_COUNTS.items()}}
    report_netlist = pathlib.PurePosixPath(r["netlist"]["path"]).name
    entry = {
        "request": req_rel, "request_netlist": req["netlist"], "report_netlist": report_netlist,
        "units_expected": len(units), "units_collected": len(rows),
        "units_missing": [u for u in units if u not in ids],
        "units_duplicated": base.repeated(ids),
        "units_unexpected": sorted(set(ids) - set(units)),
        "units_identity_differs_from_request": identity,
        "measurements_declared": len(declared),
        "measurements_declared_twice": base.repeated(declared),
        "measurements_rollup_differs_from_request": sorted(set(rollup) ^ set(declared)) + base.repeated(rollup),
        "measurement_rows_expected": len(units) * len(declared),
        "measurement_rows_collected": sum(len(c["measurements"]) for c in rows),
        "measurement_rows_missing": missing,
        "measurement_values_invalid": invalid_values,
        "measurement_rows_duplicated": twice,
        "measurement_rows_undeclared": undeclared,
        "header_totals": header, "counted_totals": counted,
        "units_status_unknown": unknown,
        "units_status_differs_from_measurements": graded,
        "units_not_passed": failed,
    }
    problems = [f"{gid}: {key}: {', '.join(val)}" for key, val in entry.items()
                if isinstance(val, list) and val]
    if header != counted:
        problems.append(f"{gid}: report header totals {header} != rows collected {counted}")
    if report_netlist != req["netlist"]:
        problems.append(f"{gid}: report is of {report_netlist}, {req_rel} names {req['netlist']}")
    entry["ok"] = not problems
    return entry, problems


def fleet_blocks(rep):
    """One block per batch job: `remote.fleet[]` for a split run, else `remote`."""
    rem = rep["environment"]["remote"]
    return rem["fleet"] if isinstance(rem.get("fleet"), list) else [rem]


def as_staged(text):
    """The top deck as the worker runs it: klt stages the closure flat and rewrites
    each relative `.include` to the quoted bare file name (RECORD-009's rule)."""
    return re.sub(r'(?m)^\.include \.\./netlist-snapshots/(\S+)$', r'.include "\1"', text)


def ols(xs, ys):
    """(slope, intercept, max |residual|) of a least-squares line."""
    n = len(xs)
    mx, my = sum(xs) / n, sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs)
    slope = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sxx
    icpt = my - slope * mx
    resid = max(abs(y - (slope * x + icpt)) for x, y in zip(xs, ys))
    return slope, icpt, resid


def pulse_rows(m):
    """Per-pulse dicts of one unit, baseline-corrected charge included."""
    out = []
    for k, (mode, w, s) in enumerate(gen.EVENTS):
        length = w + gen.PRE_S + gen.POST_S
        q, qt, ip = m[f"q{k}"], m[f"qt{k}"], m[f"ip{k}"]
        out.append({"k": k, "mode": mode, "rep": k // (len(gen.WIDTHS_S) * len(MODES)),
                    "width_s": w, "start_s": s, "q_c": q, "q_corr_c": q - ip * length,
                    "qt_c": qt, "ip_a": ip, "ipl_a": m.get(f"ipl{k}"),
                    "vdon_v": m.get(f"vdon{k}"), "vswpon_v": m.get(f"vswpon{k}"),
                    "vswnon_v": m.get(f"vswnon{k}")})
    return out


def fit(prs, mode, rep=None):
    """Q(w) = I w + Q0 over the pulses of `mode` (optionally one repetition)."""
    sel = [p for p in prs if p["mode"] == mode and (rep is None or p["rep"] == rep)]
    xs = [p["width_s"] for p in sel]
    if rep is None:
        ys = [p["q_corr_c"] for p in sel]
        raw = [p["q_c"] for p in sel]
        slope, icpt, resid = ols(xs, ys)
        slope_r, icpt_r, resid_r = ols(xs, raw)
        return {"n": len(xs), "i_fit_a": slope, "q0_c": icpt, "max_resid_c": resid,
                "q0_raw_c": icpt_r, "i_fit_raw_a": slope_r, "max_resid_raw_c": resid_r,
                "q0_rep0_c": fit(prs, mode, 0)["q0_c"], "q0_rep1_c": fit(prs, mode, 1)["q0_c"],
                "i_plateau_a": next((p["ipl_a"] for p in sel if p["ipl_a"] is not None
                                     and p["width_s"] == gen.WIDTHS_S[-1]), None)}
    ys = [p["q_corr_c"] for p in sel]
    slope, icpt, resid = ols(xs, ys)
    return {"n": len(xs), "i_fit_a": slope, "q0_c": icpt, "max_resid_c": resid}


def fmt(v):
    return "" if v is None else repr(v)


# Only these files belong to this collector in the user-selected output directory.
OUTPUTS = ("grid-reconciliation.json", "dut-closure-check.json", "staged-pdk-check.json",
           "settling-check.json", "matched-check.json", "probe-consistency.json", "units.csv",
           "pulses.csv", "fits.csv", "offsets.csv", "per-cycle.csv", "decomposition.csv", "batch-jobs.csv")


def matched_errors(actual, matched):
    """Compare the commanded offset and measured idle voltage independently."""
    rail = gen.OFS_SCALE * matched["vofs_v"]
    return abs(rail - actual["ofs_v"]), abs(matched["vdump_quiet_v"] - actual["vdump_quiet_v"])


def probe_differences(probe, grid):
    """(names compared, names whose values differ) between a probe and its grid's
    unit: every measurement either carries, in the probe's order. The plateau
    currents and node voltages decide the per-cycle figures as much as the
    integrated charges do, so a name on one side only also differs."""
    names = list(probe) + [n for n in grid if n not in probe]
    return names, [n for n in names if n not in probe or n not in grid or probe[n] != grid[n]]


def charge_per_cycle(current, period, row, leg, source):
    charge = current * period
    if charge == 0 or not base.is_num(charge):
        raise ValueError(f"{row['grid']}/{row['corner_id']}: {leg.upper()} {source} current "
                         f"{current} A gives {charge} C per cycle")
    return charge


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--pinned-closure", default="testbench/pinned-closure.pulse-r2.csv")
    ap.add_argument("--out-dir", default="corners/pulse-r2")
    ap.add_argument("--complete", action="store_true",
                    help="every grid, matched included, must be supplied")
    ap.add_argument("grids", nargs="+", metavar="GRID=REPORT")
    a = ap.parse_args()
    out = (BENCH / a.out_dir).resolve()
    out.mkdir(parents=True, exist_ok=True)
    # Stage the replay before replacing the previous results. Serialize publication
    # and invalidate the old success marker before changing any public table.
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        stage = pathlib.Path(tmp)
        try:
            status = collect(a, stage)
        except (OSError, ValueError, KeyError, TypeError) as exc:
            error = f"invalid or unreadable input: {exc}"
            (stage / "summary.json").write_text(json.dumps({"ok": False, "problems": [error]}, indent=1) + "\n")
            print(error, file=sys.stderr)
            status = 1
        lock = os.open(out, os.O_RDONLY)
        try:
            fcntl.flock(lock, fcntl.LOCK_EX)
            (out / "summary.json").unlink(missing_ok=True)
            for name in OUTPUTS:
                if (stage / name).exists():
                    (stage / name).replace(out / name)
                else:
                    (out / name).unlink(missing_ok=True)
            (stage / "summary.json").replace(out / "summary.json")
        finally:
            os.close(lock)
    return status


def collect(a, out):
    problems = []

    with open(BENCH / a.pinned_closure, newline="") as fh:
        closure = list(csv.DictReader(fh))
    pinned = {pathlib.PurePosixPath(r["staged_name"]).name: r["sha256"] for r in closure}
    if len(pinned) != len(closure):
        problems.append(f"{a.pinned_closure}: {len(closure)} rows but {len(pinned)} distinct file names")

    grids, supplied = [], []
    for spec in a.grids:
        gid, _, rel = spec.partition("=")
        supplied.append(gid)
        if gid in GRIDS and gid not in [g for g, _, _ in grids]:
            grids.append((gid, rel, base.load(rel)))
    for gid in base.repeated(supplied):
        problems.append(f"{gid}: supplied {supplied.count(gid)} times; its rows repeat in every table")
    for gid in sorted(set(supplied) - set(GRIDS)):
        problems.append(f"{gid}: not a RECORD-010 grid ({', '.join(GRIDS)}); no request to reconcile it against")
    have = {gid for gid, _, _ in grids}

    # --- reconciliation against each request ---
    recon = {}
    for gid, rel, r in grids:
        entry, faults = reconcile(gid, GRIDS[gid][1], base.load(GRIDS[gid][1]), r)
        recon[gid] = {"report": rel, **entry}
        problems += faults
    for gid in GRIDS:
        if gid not in have:
            req_path = BENCH / GRIDS[gid][1]
            if req_path.is_file():
                owed = sorted(expected_units(base.load(GRIDS[gid][1])))
                recon[gid] = {"report": None, "request": GRIDS[gid][1], "units_expected": len(owed),
                              "units_collected": 0, "units_missing": owed, "ok": False}
                if a.complete:
                    problems.append(f"{gid}: grid not supplied under --complete; {len(owed)} units are missing")
            else:
                recon[gid] = {"report": None, "request": GRIDS[gid][1], "units_expected": None,
                              "units_collected": 0, "units_missing": None, "ok": False,
                              "note": "request not generated yet (phase B waits on offsets.csv)"}
                if a.complete:
                    problems.append(f"{gid}: grid not supplied under --complete and its request does not exist")
    recon = {gid: recon[gid] for gid in GRIDS}
    (out / "grid-reconciliation.json").write_text(json.dumps(recon, indent=1) + "\n")

    if problems:
        summary = {"grids_supplied": sorted(have), "grids_owed": sorted(set(GRIDS) - have),
                   "units_collected": {gid: recon[gid]["units_collected"] for gid in sorted(have)},
                   "problems": problems, "ok": False}
        (out / "summary.json").write_text(json.dumps(summary, indent=1) + "\n")
        print("\n".join(problems), file=sys.stderr)
        return 1

    # --- DUT and deck closure: the committed deck (re-derived from the generator)
    # and the r2 snapshot, on the client side by name and on every runner side ---
    raw = (BENCH / gen.SNAPSHOT).read_bytes()
    snap_sha = hashlib.sha256(raw).hexdigest()
    if snap_sha != gen.SNAPSHOT_SHA256:
        problems.append(f"{gen.SNAPSHOT} hashes to {snap_sha}, not RECORD-009's {gen.SNAPSHOT_SHA256}")
    dut = {}
    for gid, rel, r in grids:
        control = GRIDS[gid][0]
        deck = f"testbench/{gen.DECK_OF[control]}"
        want = gen.deck_text(control, raw.decode())
        if (BENCH / deck).read_text() != want:
            problems.append(f"{gid}: {deck} differs from what gen_pulse_charge_r2.py derives; re-run the generator")
        deck_sha = sha256_file(BENCH / deck)
        staged_sha = hashlib.sha256(as_staged(want).encode()).hexdigest()
        env = r["environment"]
        client = {pathlib.PurePosixPath(c["path"]).name: c["sha256"] for c in env.get("netlist_closure") or []}
        runners = [[c["sha256"] for c in f.get("runner_netlist_closure") or []] for f in fleet_blocks(r)]
        ok = (env.get("netlist_sha256") == deck_sha and client.get(pathlib.PurePosixPath(deck).name) == deck_sha
              and client.get(pathlib.PurePosixPath(gen.SNAPSHOT).name) == snap_sha
              and runners and all(staged_sha in rn and snap_sha in rn for rn in runners))
        dut[gid] = {"report": rel, "control": control, "deck": deck, "deck_sha256": deck_sha,
                    "staged_deck_sha256": staged_sha, "snapshot": gen.SNAPSHOT, "snapshot_sha256": snap_sha,
                    "report_netlist_sha256": env.get("netlist_sha256"),
                    "client_netlist_closure": client, "runner_netlist_closures": runners, "ok": ok}
        if not ok:
            problems.append(f"{gid}: closure does not carry {deck} at {deck_sha} (staged {staged_sha}) and "
                            f"{gen.SNAPSHOT} at {snap_sha}: report {env.get('netlist_sha256')}, client {client}, "
                            f"runner {runners}")
    (out / "dut-closure-check.json").write_text(json.dumps(dut, indent=1) + "\n")

    # --- staged PDK (RECORD-008's rules) and the batch job table ---
    checks, jobs = {}, []
    receipts = BENCH / "reports" / "pulse-r2-batch-receipts"
    unit_counts = {}
    for path in receipts.glob("*.batch-receipt*.json"):
        receipt = json.loads(path.read_text())
        unit_counts[receipt["job_id"]] = receipt["unit_count"]
    for gid, rel, r in grids:
        staged_rows = r["environment"]["staged_model_inputs"]
        staged = {e["name"]: e for e in staged_rows}
        missing = sorted(n for n in pinned if n not in staged)
        extra = sorted(n for n in staged if n not in pinned)
        mismatch = sorted(n for n in staged if n in pinned and staged[n]["source_sha256"] != pinned[n])
        twice = base.repeated(e["name"] for e in staged_rows)
        per_job = []
        for f in fleet_blocks(r):
            runner_rows = f.get("runner_model_inputs") or []
            runner = {e["name"]: e["sha256"] for e in runner_rows}
            j = {"runner_not_staged": sorted(n for n in runner if n not in staged),
                 "staged_not_on_runner": sorted(n for n in staged if n not in runner),
                 "runner_name_repeated": base.repeated(e["name"] for e in runner_rows),
                 "runner_sha256_differs": sorted(n for n in staged if n in runner and runner[n] != staged[n]["sha256"]),
                 "models_staged": ((f.get("worker_environment") or {}).get("pdk") or {}).get("models_staged")}
            j["ok"] = not (j["runner_not_staged"] or j["staged_not_on_runner"] or j["runner_name_repeated"]
                           or j["runner_sha256_differs"])
            per_job.append({"job_id": f.get("job_id"), **j})
        checks[gid] = {"report": rel, "pinned_files": len(pinned), "staged_files": len(staged_rows),
                       "source_sha256_missing": missing, "staged_not_pinned": extra,
                       "source_sha256_mismatch": mismatch, "staged_name_repeated": twice,
                       "rewritten_by_staging": sorted(n for n in staged if staged[n].get("rewritten")),
                       "jobs": per_job, "models_lib_sha256": r["environment"].get("models_lib_sha256")}
        checks[gid]["ok"] = not (missing or extra or mismatch or twice) and all(j["ok"] for j in per_job)
        if not checks[gid]["ok"]:
            problems.append(f"{gid}: staged model inputs are not exactly the pinned closure: {checks[gid]}")
        shard_counts = {f["job_id"]: unit_counts.get(f["job_id"], f.get("unit_count"))
                        for f in fleet_blocks(r)}
        unknown = [job for job, count in shard_counts.items() if count is None]
        if len(unknown) == 1:
            known = sum(count for count in shard_counts.values() if count is not None)
            shard_counts[unknown[0]] = r["corner_count"] - known
        for f in fleet_blocks(r):
            cw = f.get("capacity_wait") or {}
            jobs.append({
                "grid": gid, "report": rel, "control": GRIDS[gid][0], "netlist": r["netlist"]["path"],
                "grid_status": r["status"], "job_id": f.get("job_id"), "provider": f.get("provider"),
                "region": f.get("region"), "instance_type": f.get("instance_type"),
                "lifecycle": f.get("lifecycle"), "job_state": f.get("state"), "exit_code": f.get("exit_code"),
                "elapsed_seconds": f.get("elapsed_seconds"), "concurrency": f.get("concurrency"),
                "physical_cores": f.get("physical_cores"), "engine_version": r["environment"].get("engine_version"),
                "runner_klt_version": f.get("runner_klt_version"), "client_klt_version": f.get("client_klt_version"),
                "runner_compatibility": f.get("runner_compatibility"),
                "capacity_wait_requested_s": cw.get("requested_s"), "capacity_waited_s": cw.get("waited_s"),
                "capacity_attempts": cw.get("attempts"), "client_submitted_at": f.get("client_submitted_at"),
                "client_launched_at": f.get("client_launched_at"), "client_collected_at": f.get("client_collected_at"),
                "unit_count": shard_counts[f["job_id"]],
                "netlist_sha256": r["environment"].get("netlist_sha256"),
            })
    (out / "staged-pdk-check.json").write_text(json.dumps(checks, indent=1) + "\n")

    # --- per-unit and per-pulse tables ---
    units, pulses, fits = [], [], []
    by_key = {}   # (gid, condition) -> (unit row, measurements)
    for gid, rel, r in grids:
        control = GRIDS[gid][0]
        job_of = {}
        for f in fleet_blocks(r):
            job_of[f.get("job_id")] = f
        for c in r["corners"]:
            m = {x["name"]: x["value"] for x in c["measurements"]}
            mos, temp, vdd, code, vout = condition(c)
            key = (mos, temp, vdd, code, vout)
            prs = pulse_rows(m)
            urow = {
                "grid": gid, "corner_id": c["corner_id"], "control": control, "mos": mos, "temp_c": temp,
                "vdd_v": vdd, "code_ua": code, "vout_v": vout, "vofs_v": float(c["supply_v"]["Vofs"]),
                "job_ids": ";".join(sorted(j for j in job_of if j)), "runtime_s": c["runtime_s"],
                "status": c["status"], "i_quiet_a": m["i_quiet"], "vdump_quiet_v": m["vdump_quiet"],
                "vout_quiet_v": m["vout_quiet"], "ofs_v": m["vdump_quiet"] - m["vout_quiet"],
                "vswp_quiet_v": m["vswp_quiet"], "vswn_quiet_v": m["vswn_quiet"],
                "idd_quiet_a": m["idd_quiet"], "vdump_late_v": m["vdump_late"], "i_late_a": m["i_late"],
                "qt_max_c": max(abs(p["qt_c"]) for p in prs),
                "ip_dev_max_a": max(abs(p["ip_a"] - m["i_quiet"]) for p in prs),
                "report": rel,
            }
            units.append(urow)
            by_key[(gid, key)] = (urow, m)
            for p in prs:
                pulses.append({"grid": gid, "corner_id": c["corner_id"], "control": control, "mos": mos,
                               "temp_c": temp, "vdd_v": vdd, "code_ua": code, "vout_v": vout, **p})
            for mode in MODES:
                f = fit(prs, mode)
                fits.append({"grid": gid, "corner_id": c["corner_id"], "control": control, "mos": mos,
                             "temp_c": temp, "vdd_v": vdd, "code_ua": code, "vout_v": vout, "mode": mode,
                             **{k: v for k, v in f.items()}})

    # --- settling check: the window reached the baseline in every pulse ---
    settle = {}
    for gid, _, _ in grids:
        rows = [u for u in units if u["grid"] == gid]
        worst = max(rows, key=lambda u: u["qt_max_c"])
        vdev = max(abs(u["vdump_late_v"] - u["vdump_quiet_v"]) for u in rows)
        bmax = max(u["ip_dev_max_a"] for u in rows)
        rmax = max(f["max_resid_c"] for f in fits if f["grid"] == gid)
        rmax_raw = max(f["max_resid_raw_c"] for f in fits if f["grid"] == gid)
        over = [u["corner_id"] for u in rows if u["qt_max_c"] > QT_MAX_C]
        settle[gid] = {"units": len(rows), "qt_max_c": worst["qt_max_c"], "qt_max_unit": worst["corner_id"],
                       "qt_bound_c": QT_MAX_C, "units_over_bound": over,
                       "vdump_late_vs_quiet_max_v": vdev,
                       "baseline_dev_max_a": bmax, "fit_resid_max_c": rmax, "fit_resid_raw_max_c": rmax_raw,
                       "ok": not over}
        if over:
            problems.append(f"{gid}: {len(over)} pulses keep more than {QT_MAX_C} C after the window "
                            f"(first {over[0]}): the window does not reach the settled baseline")
    (out / "settling-check.json").write_text(json.dumps(settle, indent=1) + "\n")

    # --- ideal controls: idle VDUMP is the commanded level ---
    offsets = {}
    for (gid, key), (urow, _) in by_key.items():
        if GRIDS[gid][0] == "actual" and gid == "actual":
            offsets[key] = urow["ofs_v"]
    for (gid, key), (urow, _) in sorted(by_key.items()):
        control = GRIDS[gid][0]
        if control == "actual":
            continue
        want = urow["vout_v"] + gen.OFS_SCALE * urow["vofs_v"]
        if abs(urow["vdump_quiet_v"] - want) > LEVEL_TOL_V:
            problems.append(f"{gid}/{urow['corner_id']}: idle VDUMP {urow['vdump_quiet_v']} != commanded {want}")
        if control == "ideal0" and urow["vofs_v"] != 0.0:
            problems.append(f"{gid}/{urow['corner_id']}: ideal0 carries a non-zero FOFS rail {urow['vofs_v']}")

    # Compare measured idle voltages at the same process, temperature, supply, code and VOUT.
    mcheck = {"units": 0, "offset_sources": len(offsets), "max_rail_error_v": 0.0,
              "max_idle_difference_v": 0.0, "ok": None}
    if "matched" in have:
        mcheck["ok"] = True
        for (gid, key), (urow, _) in by_key.items():
            if gid != "matched":
                continue
            if key not in offsets:
                problems.append(f"{gid}/{urow['corner_id']}: no actual-grid offset for this condition")
                mcheck["ok"] = False
                continue
            rail_err, idle_diff = matched_errors(by_key[("actual", key)][0], urow)
            mcheck["units"] += 1
            mcheck["max_rail_error_v"] = max(mcheck["max_rail_error_v"], rail_err)
            mcheck["max_idle_difference_v"] = max(mcheck["max_idle_difference_v"], idle_diff)
            if rail_err > RAIL_TOL_V or idle_diff > LEVEL_TOL_V:
                problems.append(f"{gid}/{urow['corner_id']}: offset error {rail_err} V, "
                                f"measured idle VDUMP differs from actual by {idle_diff} V")
                mcheck["ok"] = False
    if mcheck["units"] == 0:
        mcheck["max_rail_error_v"] = mcheck["max_idle_difference_v"] = None
    (out / "matched-check.json").write_text(json.dumps(mcheck, indent=1) + "\n")

    # --- probe = grid unit ---
    probe = {}
    for pgid, ggid in (("probe_actual", "actual"), ("probe_ideal0", "ideal0")):
        if pgid not in have:
            probe[pgid] = {"grid": ggid, "supplied": False, "ok": None}
            continue
        prow = next(u for u in units if u["grid"] == pgid)
        key = (prow["mos"], prow["temp_c"], prow["vdd_v"], prow["code_ua"], prow["vout_v"])
        mate = by_key.get((ggid, key))
        if mate is None:
            probe[pgid] = {"grid": ggid, "supplied": True, "grid_unit_present": False, "ok": False}
            if ggid in have:
                problems.append(f"{pgid}: the grid {ggid} lacks the probe's own condition {key}")
            continue
        pm, gm = by_key[(pgid, key)][1], mate[1]
        names, differing = probe_differences(pm, gm)
        diffs = {n: abs(pm[n] - gm[n]) for n in names if n in pm and n in gm}
        worst = max(diffs, key=diffs.get)
        q_same = all(pm[f"q{k}"] == gm[f"q{k}"] for k in range(len(gen.EVENTS)))
        probe[pgid] = {"grid": ggid, "supplied": True, "grid_unit_present": True, "condition": list(key),
                       "measurements_compared": len(names), "measurements_differing": differing,
                       "max_abs_diff": diffs[worst], "at": worst if diffs[worst] else None,
                       "q_identical": q_same, "ok": not differing}
        if differing:
            problems.append(f"{pgid}: {len(differing)} of {len(names)} measurements differ from the {ggid} "
                            "grid's unit at the same condition: "
                            + ", ".join(f"{n} (probe {pm.get(n)}, grid {gm.get(n)})" for n in differing))
    (out / "probe-consistency.json").write_text(json.dumps(probe, indent=1) + "\n")

    # --- per-cycle normalization (RECORD-006's "predicted phase error" form) ---
    per_cycle = []
    for f in fits:
        if f["mode"] != "both":
            continue
        up = next(x for x in fits if x["grid"] == f["grid"] and x["corner_id"] == f["corner_id"] and x["mode"] == "up")
        dn = next(x for x in fits if x["grid"] == f["grid"] and x["corner_id"] == f["corner_id"] and x["mode"] == "dn")
        i_up, i_dn = up["i_fit_a"], -dn["i_fit_a"]
        p_up, p_dn = up["i_plateau_a"], -dn["i_plateau_a"]
        leg = "dn" if f["q0_c"] > 0 else "up"
        i_fit, i_plateau = (i_dn, p_dn) if leg == "dn" else (i_up, p_up)
        for name, mhz in FREF_MHZ.items():
            t_ref = 1.0 / (mhz * 1e6)
            q_cyc = charge_per_cycle(i_fit, t_ref, f, leg, "fit slope")
            q_pl = charge_per_cycle(i_plateau, t_ref, f, leg, "6.4 ns plateau")
            per_cycle.append({
                "grid": f["grid"], "corner_id": f["corner_id"], "control": f["control"], "mos": f["mos"],
                "temp_c": f["temp_c"], "vdd_v": f["vdd_v"], "code_ua": f["code_ua"], "vout_v": f["vout_v"],
                "fref_name": name, "fref_mhz": mhz, "t_ref_s": t_ref, "i_up_a": i_up, "i_dn_a": i_dn,
                "correcting_leg": leg, "q_cycle_c": q_cyc, "q0_both_c": f["q0_c"], "q0_up_c": up["q0_c"], "q0_dn_c": dn["q0_c"],
                "phase_err_pct": -f["q0_c"] / q_cyc * 100.0, "err_up_pct": up["q0_c"] / q_cyc * 100.0,
                "err_dn_pct": dn["q0_c"] / q_cyc * 100.0, "err_sum_pct": (up["q0_c"] + dn["q0_c"]) / q_cyc * 100.0,
                "mismatch_pct": (i_up - i_dn) / (0.5 * (i_up + i_dn)) * 100.0 if i_up + i_dn else "",
                # the same with the direct 6.4 ns plateau average instead of the fit slope
                "i_up_pl_a": p_up, "i_dn_pl_a": p_dn, "q_cycle_pl_c": q_pl,
                "phase_err_pl_pct": -f["q0_c"] / q_pl * 100.0, "err_up_pl_pct": up["q0_c"] / q_pl * 100.0,
                "err_dn_pl_pct": dn["q0_c"] / q_pl * 100.0,
                "err_sum_pl_pct": (up["q0_c"] + dn["q0_c"]) / q_pl * 100.0,
                "mismatch_pl_pct": (p_up - p_dn) / (0.5 * (p_up + p_dn)) * 100.0 if p_up + p_dn else "",
            })

    # --- control decomposition per condition ---
    decomp = []
    cond_keys = sorted({k for (gid, k) in by_key if gid in ("actual", "ideal0", "matched")})
    for key in cond_keys:
        mos, temp, vdd, code, vout = key
        row = {"mos": mos, "temp_c": temp, "vdd_v": vdd, "code_ua": code, "vout_v": vout}
        got = {}
        for control in gen.CONTROLS:
            mate = by_key.get((control, key))
            if mate is None:
                continue
            fr = {x["mode"]: x for x in fits if x["grid"] == control and x["corner_id"] == mate[0]["corner_id"]}
            got[control] = fr
            for mode in MODES:
                row[f"q0_{mode}_{control}_c"] = fr[mode]["q0_c"]
                row[f"i_{mode}_{control}_a"] = fr[mode]["i_fit_a"]
            row[f"ofs_{control}_v"] = mate[0]["ofs_v"]
            row[f"idd_{control}_a"] = mate[0]["idd_quiet_a"]
            row[f"vswp_{control}_v"] = mate[0]["vswp_quiet_v"]
            row[f"vswn_{control}_v"] = mate[0]["vswn_quiet_v"]
        if "matched" in got and "ideal0" in got:
            for mode in MODES:
                row[f"level_{mode}_c"] = row[f"q0_{mode}_matched_c"] - row[f"q0_{mode}_ideal0_c"]
        if "actual" in got and "matched" in got:
            for mode in MODES:
                row[f"buffer_{mode}_c"] = row[f"q0_{mode}_actual_c"] - row[f"q0_{mode}_matched_c"]
        decomp.append(row)

    def write_csv(name, rows, cols):
        cols = list(cols) + sorted({k for r in rows for k in r} - set(cols))
        with open(out / name, "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore")
            w.writeheader()
            for r in rows:
                w.writerow({k: (base.fmt(v) if base.is_num(v) else v) for k, v in r.items()})

    write_csv("units.csv", units, ["grid", "corner_id", "control", "mos", "temp_c", "vdd_v", "code_ua", "vout_v",
                                   "vofs_v", "job_ids", "runtime_s", "status", "ofs_v", "vdump_quiet_v", "vout_quiet_v",
                                   "i_quiet_a", "idd_quiet_a", "vswp_quiet_v", "vswn_quiet_v", "vdump_late_v",
                                   "i_late_a", "qt_max_c", "ip_dev_max_a"])
    write_csv("pulses.csv", pulses, ["grid", "corner_id", "control", "mos", "temp_c", "vdd_v", "code_ua", "vout_v",
                                     "k", "mode", "rep", "width_s", "start_s", "q_c", "q_corr_c", "qt_c", "ip_a",
                                     "ipl_a", "vdon_v", "vswpon_v", "vswnon_v"])
    write_csv("fits.csv", fits, ["grid", "corner_id", "control", "mos", "temp_c", "vdd_v", "code_ua", "vout_v", "mode",
                                 "n", "i_fit_a", "q0_c", "max_resid_c", "q0_raw_c", "i_fit_raw_a",
                                 "max_resid_raw_c", "q0_rep0_c", "q0_rep1_c", "i_plateau_a"])
    write_csv("offsets.csv", [{"mos": k[0], "temp_c": k[1], "vdd_v": k[2], "code_ua": k[3], "vout_v": k[4],
                               "ofs_v": v} for k, v in sorted(offsets.items())],
              ["mos", "temp_c", "vdd_v", "code_ua", "vout_v", "ofs_v"])
    write_csv("per-cycle.csv", per_cycle, ["grid", "corner_id", "control", "mos", "temp_c", "vdd_v", "code_ua",
                                           "vout_v", "fref_name", "fref_mhz", "t_ref_s", "i_up_a", "i_dn_a",
                                           "correcting_leg", "q_cycle_c", "q0_both_c", "q0_up_c", "q0_dn_c", "phase_err_pct",
                                           "err_up_pct", "err_dn_pct", "err_sum_pct", "mismatch_pct",
                                           "i_up_pl_a", "i_dn_pl_a", "q_cycle_pl_c", "phase_err_pl_pct",
                                           "err_up_pl_pct", "err_dn_pl_pct", "err_sum_pl_pct", "mismatch_pl_pct"])
    write_csv("decomposition.csv", decomp, ["mos", "temp_c", "vdd_v", "code_ua", "vout_v"]
              + [f"{q}_{mode}_{c}_{unit}" for c in gen.CONTROLS for mode in MODES for q, unit in (("q0", "c"), ("i", "a"))]
              + [f"{q}_{c}_{unit}" for c in gen.CONTROLS for q, unit in (("ofs", "v"), ("idd", "a"), ("vswp", "v"), ("vswn", "v"))]
              + [f"{t}_{mode}_c" for t in ("level", "buffer") for mode in MODES])
    if jobs:
        write_csv("batch-jobs.csv", jobs, list(jobs[0].keys()))

    summary = {
        "grids_supplied": sorted(have), "grids_owed": sorted(set(GRIDS) - have),
        "units_collected": {gid: sum(1 for u in units if u["grid"] == gid) for gid in sorted(have)},
        "problems": problems, "ok": not problems,
    }
    (out / "summary.json").write_text(json.dumps(summary, indent=1) + "\n")
    for gid in sorted(have):
        s = settle[gid]
        print(f"{gid}: {s['units']} units; max |qt| {s['qt_max_c'] * 1e15:.4f} fC at {s['qt_max_unit']}; "
              f"max fit resid {s['fit_resid_max_c'] * 1e15:.3f} fC; baseline dev max {s['baseline_dev_max_a'] * 1e12:.1f} pA")
    if problems:
        print("FAIL: RECORD-010 self-checks", file=sys.stderr)
        for p in problems:
            print("  - " + p, file=sys.stderr)
        return 1
    print(f"OK: {len(units)} units, {len(fits)} fits, {len(offsets)} offsets, {len(per_cycle)} per-cycle rows; "
          f"owed grids: {summary['grids_owed'] or 'none'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
