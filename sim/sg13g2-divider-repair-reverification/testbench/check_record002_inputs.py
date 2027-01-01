#!/usr/bin/env python3
"""Compare archived divider RECORD-002 jobs with the SG13G2 pin and #801."""
import argparse
import hashlib
import json
import re
import subprocess
import sys
from collections import Counter
from itertools import product
from pathlib import Path

BENCH = Path(__file__).resolve().parents[1]
SIM = BENCH.parent
REPORTS = BENCH / "corners/reports"
RECORD = BENCH / "records/RECORD-002-divider-repair-reverification-rerun-pinned.md"
PIN = "5cccb161f7492697cfa52eb14dc03beb00bdca9e"
AMI = "ami-095c25ae241a4d360"
ROOT = "ihp-sg13g2/libs.tech/ngspice/"
LIB = "models/cornerMOShv.lib"
OSDI = [f"osdi/{m}.osdi" for m in ("psp103", "psp103_nqs", "mosvar", "r3_cmc")]
SECTIONS = {"mos_tt": 25, "mos_ss": 6, "mos_ff": 3, "mos_sf": 2, "mos_fs": 2}

sys.path.insert(0, str(SIM / "tools"))
from stage_pinned_pdk import INCLUDE_RE, read_staged_manifest, sha256


def check(actual, expected, label):
    if actual != expected:
        raise SystemExit(f"{label}: expected {expected}, got {actual}")


def check_image(repo, ledger):
    # Read the pinned blobs, independent of the caller's working tree.
    def model(name):
        path = "models/" + name
        data = subprocess.check_output(["git", "-C", repo, "cat-file", "blob", f"{PIN}:{ROOT}{path}"])
        check(hashlib.sha256(data).hexdigest(), ledger[path], path)
        print(ledger[path], path, "(Git pin)")
        return data.decode()

    lib = model("cornerMOShv.lib")
    direct = ["sg13g2_moshv_mod.lib", "sg13g2_svaricaphv_mod.lib"]
    for section in SECTIONS:
        bodies = re.findall(rf"^\.LIB {section}$(.*?)^\.ENDL {section}$", lib, re.M | re.S)
        check([INCLUDE_RE.findall(body) for body in bodies], [direct], section)
    nested = "sg13g2_moshv_parm.lib"
    check(INCLUDE_RE.findall(model(direct[0])), [nested, nested], direct[0])
    for leaf in (nested, direct[1]):
        check(INCLUDE_RE.findall(model(leaf)), [], leaf)

    for rerun, job in (("325", "klt-sim-11b2a47361c4"), ("326", "klt-sim-9777fe1427c3")):
        probe = SIM / f"sg13cmos5l-postlayout-pex-pvt/rerun{rerun}/pdk-probe"
        report = json.loads((probe / "report.json").read_text())
        remote = report["environment"]["remote"]
        check((remote["job_id"], remote["ami_id"], remote["region"]), (job, AMI, "us-east-1"), job)
        check((report["passed"], report["units"][0]["outputs"]), (1, ["probe.out"]), job)
        lines = (probe / "probe.out").read_text().splitlines()
        for path in [LIB, *OSDI]:
            check(lines.count(f"{ledger[path]}  /opt/pdk/{ROOT}{path}"), 1, f"{job} {path}")
            print(ledger[path], path, f"({job})")


def check_inputs(req, env, ledger, job):
    remote = env["remote"]
    worker = remote["worker_environment"]
    pdk = worker["pdk"]
    check((remote["ami_id"], remote["region"], remote["runner_klt_version"]),
          (AMI, "us-east-1", "0.9.0"), job)
    check(remote["client_klt_version"], "0.9.2.dev661+g1de5c0432aad", job)
    check("ngspice-46 :" in worker["simulator"]["version_banner"], True, job)
    check((pdk["root"], pdk["variant"], pdk["models_staged"]), ("/opt/pdk", "ihp-sg13g2", False), job)
    check(worker["pdk_stamp_comparison"]["reason"], "worker_stamp_unavailable", job)
    check((remote["runner_model_inputs"], worker["model_inputs"]), (None, None), job)
    check(req["options"].get("stage_model_inputs", False), False, job)
    check(req["models"], {"pdk": "ihp-sg13g2", "lib": "libs.tech/ngspice/" + LIB}, job)
    check((env["models_lib_sha256_scope"], env["models_lib_sha256"]), ("client", ledger[LIB]), job)
    preload = ["$PDK_ROOT/" + ROOT + path for path in OSDI]
    check(req["options"]["osdi_preload"], preload, job)
    check(env["osdi_preload_runner_resolved"], [{"entry": p, "reason": "env_var"} for p in preload], job)

    deck = (BENCH / "requests" / req["netlist"]).resolve()
    dut = BENCH / "netlist-snapshots/divider_chain_repaired.spice"
    closure = [{"path": str(p.relative_to(SIM.parent)), "scope": "repo", "sha256": sha256(p)}
               for p in (deck, dut)]
    check(env["netlist_sha256"], closure[0]["sha256"], f"{job} body")
    check(env["netlist_closure"], closure, f"{job} netlist")
    return deck.name


def requested_corners(request):
    axes = request["corners"]
    params = axes.get("params", {})
    # klt zips the parameter columns and crosses those rows with process and temperature.
    rows = zip(*params.values(), strict=True) if params else [()]
    for p, t, row in product(axes["process"], axes["temperature_c"], rows):
        if {"process": p, "temperature_c": t} not in request.get("exclude", []):
            yield p, t, tuple(sorted(zip(params, row)))


def check_jobs(ledger):
    batch = json.loads((REPORTS / "batch-set-summary.json").read_text())
    jobs = {r["request"]: (r["job_id"], r["status"]) for r in batch["requests"]}
    check((len(jobs), len(batch["requests"]), batch["submitted"]), (22, 22, 22), "batch")
    jobs["probe_func_tt27.request.json"] = ("klt-sim-1bf42451d437", "pass")
    check({p.name for p in (BENCH / "requests").glob("*.request.json")}, jobs.keys(), "requests")
    check(len(list(REPORTS.glob("*.klt-report.json"))), 23, "reports")
    # Grouped rows in the frozen table abbreviate later IDs to just the suffix.
    table = RECORD.read_text().split("## Jobs (23)")[1].split("## Results")[0]
    listed = {"klt-sim-" + suffix for suffix in re.findall(r"\b[0-9a-f]{12}\b", table)}
    check(len(listed), 23, "distinct RECORD-002 jobs")
    check({job for job, _ in jobs.values()}, listed, "job IDs")
    sections, outcomes = Counter(), Counter()
    for name, (job, status) in sorted(jobs.items()):
        req = json.loads((BENCH / "requests" / name).read_text())
        report = json.loads((REPORTS / name.replace(".request.", ".klt-report.")).read_text())
        check((report["environment"]["remote"]["job_id"], report["status"]), (job, status), name)
        check(status, "error" if name.startswith(("hold_", "func_tol_0.005.")) else "pass", job)
        deck = check_inputs(req, report["environment"], ledger, job)
        observed = Counter((c["process"], c["temperature_c"], tuple(sorted(c.get("params", {}).items())))
                           for c in report["corners"])
        check(observed, Counter(requested_corners(req)), f"{job} corners")
        for c in report["corners"]:
            sections[c["process"]] += 1
            check(c["status"], status, job)  # Each archived job has a single outcome.
            if status == "pass":
                outcomes["pass"] += 1
            elif name.startswith("hold_"):
                values = {m["name"]: m["value"] for m in c["measurements"]}
                vdd = c["params"]["vdd_p"]
                check(values, {"q_end": vdd, "s_end": vdd, "t_decay": None}, job)
                check(c["diagnostics"][0]["message"].endswith("out of interval"), True, job)
                outcomes["no t_decay crossing"] += 1
            else:
                check(req["options"]["ngspice_options"]["reltol"], 0.005, job)
                check(c["diagnostics"][0]["code"], "timestep_too_small", job)
                outcomes["timestep abort"] += 1
        print(name, job, deck, observed.total(), status)
    check(sections, SECTIONS, "process counts")
    check(outcomes, {"pass": 27, "no t_decay crossing": 9, "timestep abort": 2}, "corner outcomes")
    print(f"{len(jobs)} jobs, {sections.total()} executions, {dict(outcomes)}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pin_repo", type=Path, help="IHP-Open-PDK Git repository containing the pin")
    args = parser.parse_args()
    hashes = read_staged_manifest(SIM / "sg13g2-vco-kvco-table/corners/record002-inputs.csv")
    check_image(args.pin_repo, hashes)
    check_jobs(hashes)
