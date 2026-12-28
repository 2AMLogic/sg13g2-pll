#!/usr/bin/env python3
"""sg13g2-pll :: sim/sg13cmos5l-cp-icp-trim-mc/testbench/collect_otabuf_mc.py
(issue #672) -- the VDUMP-observing idle-state Monte Carlo of RECORD-005.

Folds the three committed `klt sim` Monte Carlo reports of the dump-buffer
offset campaign into flat tables under ../corners/otabuf-mc/, and grades the
provenance the record claims.  Run from the bench directory; stdlib only:

    python3 -I testbench/collect_otabuf_mc.py \
        --pinned-closure testbench/pinned-closure.otabuf-mc.csv \
        --out-dir corners/otabuf-mc \
        probe=reports/sim.otabuf_mc_positive_probe.json \
        control=reports/sim.otabuf_mc_negative_control.json \
        grid=reports/sim.otabuf_mc.json

Writes:
    samples.csv          one row per sample: corner, section, temperature, sample
                         index, the three derived seeds, the 25 measurements and
                         each one's own pass/fail against the 100 mV bound.  This is
                         the raw evidence; every statistic below is recomputable
                         from it.
    per-corner.csv       one row per measurement x expanded corner: n, mean,
                         stddev, min, max and the report's own quantiles, from
                         klt's `measurements[].monte_carlo.by_corner[]` reduction.
    excursions.csv       per expanded corner x trim code, the idle max |VDUMP-VOUT|
                         population against the 100 mV bound: mean, sigma, max,
                         p99.5, the count of samples over the bound, RECORD-009's
                         systematic value for that corner and code, and
                         mean - systematic.  No yield target is graded.
    control-check.json   the negative control's spread is exactly 0 on every
                         measurement (and klt itself raised mc_no_spread); the
                         positive probe's spread is non-zero on every measurement
                         (and klt raised no mc_no_spread); the control's single
                         value equals RECORD-009's systematic mos_tt/27 C value.
    dut-closure-check.json  every report's client and runner closures carry the
                         Amendment 1 snapshot at d251fd5e... and the committed deck.
    staged-pdk-check.json   every staged model input is the pinned byte (RECORD-009's rule).
    stats-crosscheck.json   klt's per-population mean/stddev recomputed from the raw
                         samples to 1e-9 relative.
    batch-jobs.csv       the 13 grid shard jobs + the two control jobs.
    summary.json         seed, N, unit totals, the worst population per code.

Exits 1 if any self-check fails: a grid not supplied; a unit its request defines
and the report lacks, repeats or carries undeclared; a dead positive probe or a
live negative control; a closure that is not the Amendment 1 snapshot; a staged
byte that is not the pinned one; a klt statistic the samples do not reproduce.
A sample over the bound is a result and stays in every table.
"""
import argparse
import csv
import hashlib
import json
import math
import pathlib
import re
import sys
from collections import Counter, defaultdict

HERE = pathlib.Path(__file__).resolve().parent
BENCH = HERE.parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))  # python3 -I
import gen_otabuf_mc as gen  # noqa: E402

REQUESTS = {"probe": "otabuf_mc_positive_probe.request.json",
            "control": "otabuf_mc_negative_control.request.json",
            "grid": "otabuf_mc.request.json"}
BOUND_MV = 100.0
CODES = list(gen.CODES)
MAX_MEAS = [f"ofs_off_max_mv_{c}" for c in CODES]
RECORD9_GRID = "dc_pvt"
RECORD9_UNITS = ROOT / "sim" / "sg13cmos5l-cp-icp-trim" / "corners" / "otabuf-pvt-r2" / "units.csv"


def sha256(path: pathlib.Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def as_staged(text: str) -> str:
    """The top deck as the worker runs it: klt stages the closure flat and rewrites
    each relative `.include` to the quoted bare file name (RECORD-009's rule)."""
    return re.sub(r'(?m)^\.include \.\./netlist-snapshots/(\S+)$', r'.include "\1"', text)


def runner_sides(r: dict) -> list[dict]:
    """The per-job `remote` blocks a report carries: one for a single-job run, one
    per shard under `remote.fleet[]` for a split run (whose top-level `remote`
    has no runner closure of its own)."""
    rem = r["environment"]["remote"]
    return list(rem["fleet"]) if rem.get("fleet") else [rem]


def input_faults(rows, expected, digest_key):
    """Match staged or runner files to one digest per expected basename."""
    seen = set()
    faults = []
    for row in rows:
        name = row["name"]
        if name in seen:
            faults.append(f"duplicate:{name}")
        seen.add(name)
        if name not in expected:
            faults.append(f"extra:{name}")
        elif row[digest_key] != expected[name]:
            faults.append(f"sha:{name}")
    faults.extend(f"missing:{name}" for name in expected.keys() - seen)
    return sorted(faults)


def summary_membership(label, expected, actual):
    """Each requested measurement or corner must have exactly one summary."""
    expected, actual = Counter(expected), Counter(actual)
    if expected == actual:
        return []
    missing = sorted((expected - actual).elements())
    extra = sorted((actual - expected).elements())
    return [f"{label}: missing {missing}, extra or repeated {extra}"]


def summary_faults(report, declared, corners):
    summaries = report.get("measurements") or []
    faults = summary_membership("measurement summaries", declared, [m["name"] for m in summaries])
    raw = defaultdict(list)
    for sample in report["corners"]:
        cid = sample["corner_id"].rsplit("/mc", 1)[0]
        for row in sample["measurements"]:
            raw[cid, row["name"]].append(row["value"])

    for measurement in summaries:
        name = measurement["name"]
        mc = measurement.get("monte_carlo") or {}
        populations = mc.get("by_corner") or []
        faults += summary_membership(f"{name} corner summaries", corners, [p["corner_id"] for p in populations])
        for population in populations:
            cid = population["corner_id"]
            values = raw.get((cid, name), [])
            if not values or not all(isinstance(v, (int, float)) and math.isfinite(v) for v in values):
                faults.append(f"{name}/{cid}: missing numeric samples for extrema")
                continue
            extrema = min(values), max(values)
            reported = population.get("min"), population.get("max")
            if reported != extrema:
                faults.append(f"{name}/{cid}: reported min/max {reported} differ from raw samples {extrema}")
        # The probe and control use the overall spread of their single corner.
        if len(corners) == len(populations) == 1 and mc.get("stddev") != populations[0].get("stddev"):
            faults.append(f"{name}: overall stddev differs from its single corner summary")
    return faults


def mean(xs):
    return sum(xs) / len(xs)


def sample_stddev(xs):
    m = mean(xs)
    return math.sqrt(sum((x - m) ** 2 for x in xs) / (len(xs) - 1)) if len(xs) > 1 else 0.0


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--pinned-closure", default="testbench/pinned-closure.otabuf-mc.csv")
    ap.add_argument("--record9-units", default=str(RECORD9_UNITS.relative_to(ROOT)))
    ap.add_argument("--out-dir", default="corners/otabuf-mc")
    ap.add_argument("reports", nargs="+", metavar="GRID=REPORT")
    a = ap.parse_args()
    out = (BENCH / a.out_dir).resolve()
    out.mkdir(parents=True, exist_ok=True)
    problems = []

    closure = list(csv.DictReader(open(BENCH / a.pinned_closure, newline="")))
    pinned = {pathlib.PurePosixPath(r["staged_name"]).name: r["sha256"] for r in closure}
    if len(pinned) != len(closure):
        sys.exit(f"{a.pinned_closure}: {len(closure)} rows but {len(pinned)} distinct file names")
    reports, supplied = {}, []
    for spec in a.reports:
        gid, _, rel = spec.partition("=")
        reports[gid] = (rel, json.loads((BENCH / rel).read_text()))
        supplied.append(gid)
    for gid in sorted(set(supplied) - set(REQUESTS)):
        problems.append(f"{gid}: not a campaign of this record ({', '.join(REQUESTS)})")
    for gid in [g for g in supplied if supplied.count(g) > 1]:
        problems.append(f"{gid}: supplied {supplied.count(gid)} times")
    for gid in REQUESTS:
        if gid not in reports:
            problems.append(f"{gid}: report not supplied")

    # --- units vs the request that defines each grid ---
    recon = {}
    for gid, (rel, r) in reports.items():
        if gid not in REQUESTS:
            continue
        req = json.loads((HERE / REQUESTS[gid]).read_text())
        requested_mc = req["monte_carlo"]
        reported_mc = {k: v for k, v in (r["environment"].get("monte_carlo") or {}).items()
                       if k in ("n", "seed", "vary", "quantiles")}
        sections, temps, n = req["corners"]["process"], req["corners"]["temperature_c"], requested_mc["n"]
        # klt spells each sample's id <section>/novdd/<t>C/mc<k> (the sign is kept: -40C)
        owed = [f"{s}/novdd/{t}C" for s in sections for t in temps]
        got_pop = sorted({c["corner_id"].rsplit("/mc", 1)[0] for c in r["corners"]})
        ids = [c["corner_id"] for c in r["corners"]]
        dup = sorted({i for i in ids if ids.count(i) > 1})
        missing = sorted(p for p in owed for k in range(n) if f"{p}/mc{k}" not in ids)
        unexpected = sorted(set(ids) - {f"{p}/mc{k}" for p in owed for k in range(n)})
        declared = [m["name"] for m in req["measurements"]]
        rows_ok = all([m["name"] for m in c["measurements"]] == declared for c in r["corners"])
        faults = summary_faults(r, declared, owed)
        counts = {"pass": sum(c["status"] == "pass" for c in r["corners"]),
                  "fail": sum(c["status"] == "fail" for c in r["corners"]),
                  "error": sum(c["status"] == "error" for c in r["corners"]),
                  "inconclusive": sum(c["status"] == "inconclusive" for c in r["corners"])}
        header = {"pass": r["passed"], "fail": r["failed"], "error": r["errored"], "inconclusive": r["inconclusive"]}
        ok = (not dup and not missing and not unexpected and rows_ok and not faults and counts == header
              and pathlib.PurePosixPath(r["netlist"]["path"]).name == req["netlist"]
              and got_pop == sorted(owed) and reported_mc == requested_mc)
        recon[gid] = {"report": rel, "request": REQUESTS[gid], "job_ids": r["environment"]["remote"].get("job_ids")
                      or [r["environment"]["remote"].get("job_id")], "populations_expected": len(owed),
                      "populations_collected": len(got_pop), "units_expected": len(owed) * n,
                      "units_collected": len(ids), "units_missing": len(missing), "units_duplicated": dup,
                      "units_unexpected": len(unexpected), "measurement_rows_ok": rows_ok,
                      "measurements_declared": len(declared), "counted_totals": counts, "header_totals": header,
                      "requested_mc": requested_mc, "reported_mc": reported_mc, "ok": ok}
        if faults:
            recon[gid]["summary_faults"] = faults
            problems.extend(f"{gid}: {fault}" for fault in faults)
        if reported_mc != requested_mc:
            problems.append(f"{gid}: Monte Carlo settings {reported_mc} differ from request {requested_mc}")
        elif not ok and not faults:
            problems.append(f"{gid}: report does not reconcile with {REQUESTS[gid]}: {json.dumps(recon[gid])[:600]}")
    (out / "grid-reconciliation.json").write_text(json.dumps(recon, indent=1) + "\n")

    # --- DUT closure + staged PDK (RECORD-009's rules) ---
    deck_sha, snap_sha = sha256(HERE / gen.DECK), sha256(BENCH / gen.SNAPSHOT)
    staged_deck = hashlib.sha256(as_staged((HERE / gen.DECK).read_text()).encode()).hexdigest()
    dut, pdk = {}, {}
    for gid, (rel, r) in reports.items():
        if gid not in REQUESTS:
            continue
        env = r["environment"]
        client = {pathlib.PurePosixPath(c["path"]).name: c["sha256"] for c in env.get("netlist_closure") or []}
        sides = runner_sides(r)
        runners = [[c["sha256"] for c in s.get("runner_netlist_closure") or []] for s in sides]
        client_ok = (snap_sha == gen.SNAPSHOT_SHA256 and env.get("netlist_sha256") == deck_sha
                     and client.get(gen.DECK) == deck_sha and client.get("cp_otabuf_r2.spice") == snap_sha)
        runner_ok = [staged_deck in rn and snap_sha in rn for rn in runners]
        ok = client_ok and bool(runner_ok) and all(runner_ok)
        dut[gid] = {"report": rel, "snapshot": gen.SNAPSHOT, "snapshot_sha256": snap_sha,
                    "snapshot_is_record9": snap_sha == gen.SNAPSHOT_SHA256, "deck": gen.DECK,
                    "deck_sha256": deck_sha, "staged_deck_sha256": staged_deck,
                    "report_netlist_sha256": env.get("netlist_sha256"), "client_netlist_closure": client,
                    "runner_jobs": len(sides), "runner_netlist_closures": runners,
                    "runner_sides_ok": runner_ok, "ok": ok}
        if not ok:
            problems.append(f"{gid}: closure does not carry {gen.SNAPSHOT} at {gen.SNAPSHOT_SHA256} and "
                            f"{gen.DECK} at {deck_sha} on client and every runner side: {dut[gid]}")
        staged_rows = env["staged_model_inputs"]
        staged = {e["name"]: e["sha256"] for e in staged_rows}
        bad = input_faults(staged_rows, pinned, "source_sha256")
        per_runner = []
        for s in sides:
            rows = s.get("runner_model_inputs") or []
            faults = input_faults(rows, staged, "sha256")
            per_runner.append({"job_id": s.get("job_id"), "runner_inputs": len(rows), "faults": faults})
            bad += [f"{s.get('job_id')}:{f}" for f in faults]
        pdk[gid] = {"report": rel, "pinned_files": len(pinned), "staged_files": len(staged_rows),
                    "runner_jobs": len(sides), "runner_sides": per_runner, "faults": bad,
                    "runner_models_lib_sha256": sorted({str(s.get("runner_models_lib_sha256")) for s in sides}),
                    "ok": not bad}
        if bad:
            problems.append(f"{gid}: staged/runner model inputs do not match the pinned closure: {bad[:6]}")
    (out / "dut-closure-check.json").write_text(json.dumps(dut, indent=1) + "\n")
    (out / "staged-pdk-check.json").write_text(json.dumps(pdk, indent=1) + "\n")

    if problems:
        sys.exit("\n".join(problems))

    # --- control-check.json: the draw is live on the probe and dead on the control ---
    ctrl = {}
    if "control" in reports and "probe" in reports:
        cr, pr = reports["control"][1], reports["probe"][1]
        r9 = {(row["corner_id"], row["name"]): float(row["value"])
              for row in csv.DictReader(open(ROOT / a.record9_units, newline="")) if row["grid"] == RECORD9_GRID}
        neg_code = "mc_no_spread" in {d.get("code") for d in cr.get("diagnostics") or []}
        pos_code = "mc_no_spread" in {d.get("code") for d in pr.get("diagnostics") or []}
        dead = [m["name"] for m in cr["measurements"] if (m["monte_carlo"]["stddev"] or 0) != 0]
        live = [m["name"] for m in pr["measurements"] if (m["monte_carlo"]["stddev"] or 0) > 0]
        ctrl["negative_control"] = {"report": reports["control"][0], "section": cr["corners"][0]["process"],
                                    "n": cr["corner_count"], "measurements": len(cr["measurements"]),
                                    "klt_mc_no_spread": neg_code, "spread_nonzero": dead,
                                    "ok": neg_code and not dead}
        ctrl["positive_probe"] = {"report": reports["probe"][0], "section": pr["corners"][0]["process"],
                                  "n": pr["corner_count"], "measurements": len(pr["measurements"]),
                                  "klt_mc_no_spread": pos_code, "spread_zero": sorted(set(m["name"] for m in pr["measurements"]) - set(live)),
                                  "min_probe_stddev_mv": min((m["monte_carlo"]["stddev"] for m in pr["measurements"]
                                                              if m["unit"] == "mV"), default=None),
                                  "ok": (not pos_code) and len(live) == len(pr["measurements"])}
        # the control is the systematic grid: its single value IS RECORD-009's mos_tt/27 C value
        got = {m["name"]: m["value"] for m in cr["corners"][0]["measurements"]}
        ref = {n: v for (cid, n), v in r9.items() if cid == "mos_tt/novdd/27C"}
        ctrl["control_equals_record9"] = {n: {"control": got[n], "record9": ref[n], "delta": got[n] - ref[n]}
                                          for n in ref if n in got}
        worst = max(abs(v["delta"]) for v in ctrl["control_equals_record9"].values())
        ctrl["control_equals_record9_worst_abs_delta"] = worst
        if worst > 1e-4:
            problems.append(f"negative control differs from RECORD-009's mos_tt/27 C unit by up to {worst}")
        if not ctrl["negative_control"]["ok"]:
            problems.append(f"negative control is not dead: {ctrl['negative_control']}")
        if not ctrl["positive_probe"]["ok"]:
            problems.append(f"positive probe is not live: {ctrl['positive_probe']}")
    (out / "control-check.json").write_text(json.dumps(ctrl, indent=1) + "\n")

    # --- samples.csv / per-corner.csv / batch-jobs.csv ---
    samples, per, jobs = [], [], []
    for gid, (rel, r) in reports.items():
        if gid not in REQUESTS or r is None:
            continue
        cw = lambda s, k: (s.get("capacity_wait") or {}).get(k)  # noqa: E731
        for s in runner_sides(r):
            jobs.append({"grid": gid, "report": rel, "job_id": s["job_id"], "provider": s["provider"], "region": s["region"],
                         "instance_type": s["instance_type"], "lifecycle": s["lifecycle"], "job_state": s["state"],
                         "exit_code": s["exit_code"], "elapsed_seconds": s.get("elapsed_seconds"),
                         "concurrency": s["concurrency"], "physical_cores": s["physical_cores"],
                         "engine_version": r["environment"]["engine_version"], "runner_klt_version": s["runner_klt_version"],
                         "client_klt_version": s["client_klt_version"], "runner_compatibility": s["runner_compatibility"],
                         "capacity_wait_requested_s": cw(s, "requested_s"), "capacity_waited_s": cw(s, "waited_s"),
                         "capacity_attempts": cw(s, "attempts"),
                         "units": r["corner_count"] if len(runner_sides(r)) == 1 else None,
                         "passed": r["passed"] if len(runner_sides(r)) == 1 else None,
                         "failed": r["failed"] if len(runner_sides(r)) == 1 else None,
                         "errored": r["errored"] if len(runner_sides(r)) == 1 else None})
        if gid != "grid":
            continue
        for c in r["corners"]:
            mc = c.get("monte_carlo") or {}
            vals = {m["name"]: m for m in c["measurements"]}
            row = {"corner_id": c["corner_id"], "process": c["process"], "temperature_c": c["temperature_c"],
                   "sample_index": mc.get("sample_index"), "rndseed": mc.get("seed"),
                   "process_seed": mc.get("process_seed"), "mismatch_seed": mc.get("mismatch_seed"), "status": c["status"]}
            for name in vals:
                row[name] = vals[name]["value"]
                row[f"{name}_status"] = vals[name]["status"]
            samples.append(row)
        for m in r["measurements"]:
            for bc in (m.get("monte_carlo") or {}).get("by_corner") or []:
                rec = {"measurement": m["name"], "unit": m["unit"], "limit_max": (m.get("limits") or {}).get("max"),
                       "corner_id": bc["corner_id"], "n": bc["n"], "errored": bc["errored"], "inconclusive": bc["inconclusive"],
                       "mean": bc["mean"], "stddev": bc["stddev"], "min": bc["min"], "max": bc["max"]}
                for q, v in (bc.get("quantiles") or {}).items():
                    rec[q] = v
                per.append(rec)
    samples.sort(key=lambda s: (s["process"], s["temperature_c"], s["sample_index"]))
    with open(out / "samples.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(samples[0]))
        w.writeheader()
        w.writerows(samples)
    keys = []
    for rec in per:
        for k in rec:
            if k not in keys:
                keys.append(k)
    with open(out / "per-corner.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=keys, restval="")
        w.writeheader()
        w.writerows(per)
    if jobs:
        with open(out / "batch-jobs.csv", "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(jobs[0]))
            w.writeheader()
            w.writerows(jobs)

    # --- stats-crosscheck.json: klt's reduction recomputed from the raw samples ---
    xc, worst_rel = {"populations": len(per)}, 0.0
    for rec in per:
        xs = [s[rec["measurement"]] for s in samples if s["corner_id"].startswith(rec["corner_id"] + "/mc")
              and isinstance(s[rec["measurement"]], (int, float))]
        m, sd = mean(xs), sample_stddev(xs)
        rel = max(abs(m - rec["mean"]) / max(abs(rec["mean"]), 1e-300), abs(sd - rec["stddev"]) / max(rec["stddev"], 1e-300))
        worst_rel = max(worst_rel, rel)
        if len(xs) != rec["n"] or rel > 1e-9:
            xc.setdefault("faults", []).append({"measurement": rec["measurement"], "corner_id": rec["corner_id"],
                                                "n": len(xs), "klt_n": rec["n"], "rel": rel})
    xc["worst_relative_delta"] = worst_rel
    xc["ok"] = not xc.get("faults")
    if not xc["ok"]:
        problems.append(f"klt statistics do not reproduce from the samples: {xc['faults'][:3]}")
    (out / "stats-crosscheck.json").write_text(json.dumps(xc, indent=1) + "\n")

    # --- excursions.csv + summary.json: each idle population against the bound ---
    r9 = {(row["corner_id"], row["name"]): float(row["value"])
          for row in csv.DictReader(open(ROOT / a.record9_units, newline="")) if row["grid"] == RECORD9_GRID}
    grid_mc = recon["grid"]["reported_mc"]
    exc, summary = [], {"seed": grid_mc["seed"], "n_per_corner": grid_mc["n"], "bound_mv": BOUND_MV,
                        "unit_count": len(samples), "populations": 0, "by_code": {}}
    for rec in per:
        if rec["measurement"] not in MAX_MEAS:
            continue
        cid = rec["corner_id"]
        r9_cid = cid.replace("_mismatch", "")
        xs = [s[rec["measurement"]] for s in samples if s["corner_id"].startswith(cid + "/mc")]
        over = sum(1 for x in xs if x > BOUND_MV)
        sysval = r9.get((r9_cid, rec["measurement"]))
        code = rec["measurement"].removeprefix("ofs_off_max_mv_")
        exc.append({"corner_id": cid, "mos": cid.split("/")[0].replace("mos_", "").replace("_mismatch", ""),
                    "temp_c": int(cid.rstrip("C").rsplit("/", 1)[1]), "code": code, "n": rec["n"],
                    "mean_mv": rec["mean"], "sigma_mv": rec["stddev"], "min_mv": rec["min"], "max_mv": rec["max"],
                    "p99p5_mv": rec.get("p99.5"), "mean_plus_3sigma_mv": rec["mean"] + 3 * rec["stddev"],
                    "samples_over_bound": over, "bound_mv": BOUND_MV, "record9_systematic_mv": sysval,
                    "mean_minus_systematic_mv": (rec["mean"] - sysval) if sysval is not None else None,
                    "max_over_systematic_mv": (rec["max"] - sysval) if sysval is not None else None})
        b = summary["by_code"].setdefault(code, {"worst_mean": None, "worst_max": None, "over_bound": 0, "populations": 0})
        b["populations"] += 1
        b["over_bound"] += over
        if b["worst_mean"] is None or rec["mean"] > b["worst_mean"][0]:
            b["worst_mean"] = (rec["mean"], cid)
        if b["worst_max"] is None or rec["max"] > b["worst_max"][0]:
            b["worst_max"] = (rec["max"], cid)
    with open(out / "excursions.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(exc[0]))
        w.writeheader()
        w.writerows(exc)
    summary["populations"] = len(exc)
    summary["samples_over_bound_total"] = sum(e["samples_over_bound"] for e in exc)
    summary["max_sample_mv"] = max(e["max_mv"] for e in exc) if exc else None
    (out / "summary.json").write_text(json.dumps(summary, indent=1) + "\n")

    print(f"samples: {len(samples)} rows, {summary['populations']} idle populations across {len(CODES)} codes, "
          f"{summary['samples_over_bound_total']} samples over {BOUND_MV:g} mV in total; max sample "
          f"{summary['max_sample_mv']:.2f} mV")
    for code, b in summary["by_code"].items():
        print(f"  {code:>4s} uA: worst mean {b['worst_mean'][0]:6.2f} mV at {b['worst_mean'][1]:28s} "
              f"worst max {b['worst_max'][0]:6.2f} mV at {b['worst_max'][1]:28s} over bound: {b['over_bound']}")
    if ctrl:
        print(f"controls: negative {'dead' if ctrl['negative_control']['ok'] else 'LIVE'}, "
              f"positive {'live' if ctrl['positive_probe']['ok'] else 'DEAD'}, control == RECORD-009 within "
              f"{ctrl['control_equals_record9_worst_abs_delta']:.2e}")
    print(f"klt statistics reproduce from samples to {worst_rel:.2e} relative")
    for gid, rec in recon.items():
        if rec.get("ok") is None:
            continue
        t = rec["counted_totals"]
        print(f"reconcile {gid}: {rec['units_collected']}/{rec['units_expected']} units, counted {t['pass']} pass / "
              f"{t['fail']} fail / {t['error']} error / {t['inconclusive']} inconclusive: {'ok' if rec['ok'] else 'NOT RECONCILED'}")
    if problems:
        print(f"\n{len(problems)} problem(s):")
        for p in problems:
            print("  -", str(p)[:800])
        sys.exit(1)
    where = out.relative_to(BENCH) if out.is_relative_to(BENCH) else out
    print(f"\nall self-checks passed; tables in {where}")


if __name__ == "__main__":
    main()
