#!/usr/bin/env python3
"""Verify RECORD-002 and prepare its probe and grid in a new scratch directory."""
import argparse
import csv
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
CORNERS = HERE.parent / "corners"
ARCHIVE = HERE / "rerun"
PIN = "5cccb161f7492697cfa52eb14dc03beb00bdca9e"
PDK_PATH = "ihp-sg13g2/libs.tech/ngspice/"
MODELS = ("cornerMOShv.lib", "cornerRES.lib", "cornerCAP.lib")
OSDI = ("psp103", "psp103_nqs", "mosvar", "r3_cmc")
AMI = "ami-095c25ae241a4d360"
HASH_PROBE = HERE.parents[1] / "sg13cmos5l-postlayout-pex-pvt/rerun325/pdk-probe"
MANIFEST = CORNERS / "record002-inputs.csv"

sys.path.insert(0, str(HERE.parents[1] / "tools"))
from stage_pinned_pdk import read_staged_manifest, sha256, stage_pinned_pdk


def require(condition, message):
    if not condition:
        raise SystemExit(message)


def read_json(path):
    return json.loads(path.read_text())


def verify_image_inputs(pin_repo):
    manifest = read_staged_manifest(MANIFEST)
    probe = read_json(HASH_PROBE / "report.json")
    remote = probe["environment"]["remote"]
    require(remote["ami_id"] == AMI and remote["job_id"] == "klt-sim-11b2a47361c4"
            and probe["passed"] == 1 and probe["units"][0]["outputs"] == ["probe.out"],
            "unexpected image hash probe")
    observations = (HASH_PROBE / "probe.out").read_text().splitlines()
    for name, digest in manifest.items():
        if name.startswith("models/"):
            blob = subprocess.check_output(["git", "-C", pin_repo, "cat-file", "blob",
                                            f"{PIN}:{PDK_PATH}{name}"])
            require(hashlib.sha256(blob).hexdigest() == digest, f"{name}: differs from Git pin")
        if name.startswith("osdi/") or name in ("models/cornerMOShv.lib", "models/cornerRES.lib"):
            require(f"{digest}  /opt/pdk/{PDK_PATH}{name}" in observations,
                    f"{name}: differs from same-image hash probe")


def replay_job(work, pdk, *, probe):
    extra_args = ["--probe"] if probe else []
    subprocess.run([sys.executable, "-I", HERE / "gen_rerun.py", "--outdir", work, *extra_args],
                   check=True)
    request = "probe.request.json" if probe else "rerun.request.json"
    require((work / request).read_bytes() == (ARCHIVE / request).read_bytes(),
            f"{request}: regenerated request differs")
    out = ARCHIVE / ("out-probe" if probe else "out")
    report = read_json(out / "report.json")
    remote = report["environment"]["remote"]
    job = "klt-sim-b0522cef1561" if probe else "klt-sim-a102ccafc592"
    require(remote["job_id"] == job and remote["ami_id"] == AMI, f"{out}: wrong job or AMI")
    expected = {entry["id"]: work / entry["deck"] for entry in read_json(work / request)["decks"]}
    units = report["units"]
    count = 1 if probe else 60
    require(report["unit_count"] == report["passed"] == count
            and report["errored"] == report["timed_out"] == 0, f"{job}: failed or missing units")
    require(len(units) == len(expected) == count and {u["id"] for u in units} == expected.keys(),
            f"{job}: unexpected or duplicate unit IDs")

    prefix = "$PDK_ROOT/" + PDK_PATH
    roots = {prefix + "models/" + model for model in MODELS}
    roots.update(prefix + f"osdi/{name}.osdi" for name in OSDI)
    decks = work / ("probe-decks" if probe else "decks")
    dut = sha256(HERE.parent / "netlist-snapshots/vco.spice")
    require(sha256(decks / "vco.spice") == dut, "staged DUT differs from frozen snapshot")
    periods = {}
    for unit in units:
        uid = unit["id"]
        deck = expected[uid]
        key = read_json(out / uid / "unit.json")["key"]
        require(unit["status"] == "pass" and unit["exit_code"] == 0
                and not unit["timed_out"] and unit["engine_version"] == "46",
                f"{job}/{uid}: expected a successful ngspice-46 measurement")
        require(set(unit["host_resolved"]) == roots and key["includes"] == {"vco.spice": dut}
                and key["inputs"] == {}, f"{job}/{uid}: unexpected model or DUT inputs")
        source = deck.read_bytes()
        require(unit["deck_sha256"] == key["deck_sha256"] == hashlib.sha256(source).hexdigest(),
                f"{job}/{uid}: regenerated deck differs")
        expanded = (out / uid / (".klt-expanded-" + deck.name)).read_bytes()
        require(expanded == source.replace(prefix.encode(), ("/opt/pdk/" + PDK_PATH).encode()),
                f"{job}/{uid}: worker expansion differs")
        values = re.findall(rb"^per1 = (\S+)$", (out / unit["stdout"]).read_bytes(), re.M)
        require(len(values) == 1, f"{job}/{uid}: expected one printed period")
        periods[uid] = values[0].decode()
        # Only the new scratch deck changes. klt stages these relative paths with the job.
        deck.write_bytes(source.replace(prefix.encode(), b""))
    stage_pinned_pdk(pdk, decks, MODELS, OSDI, expected_manifests=[MANIFEST])
    print(f"{job}: verified {count} archived unit(s)")
    return periods


def compare_periods(periods, decks, path):
    with path.open(newline="") as stream:
        rows = list(csv.DictReader(stream))
    require(len(rows) == len(periods), f"{path}: wrong row count")
    seen = set()
    for row in rows:
        uid = f"{row['pvt_bundle']}_b{row['band_code']}_v{row['vctrl_v'].replace('.', 'p')}"
        require(uid not in seen and uid in periods and row["period_s"] == periods[uid]
                and float(row["freq_hz"]) == 1 / float(periods[uid]), f"{path}: mismatch at {uid}")
        cards = (decks / f"{uid}.sp").read_text().splitlines()
        for model, column in zip(MODELS, ("mos_corner", "res_corner", "cap_corner")):
            require(f".lib models/{model} {row[column]}" in cards, f"{uid}: {column} differs")
        require(f".option scale=1 temp={row['temp_c']}" in cards, f"{uid}: temperature differs")
        seen.add(uid)
    print(f"{path.name}: {len(seen)} distinct periods and frequencies match raw stdout")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pin_repo", type=Path, help="IHP-Open-PDK Git repo containing the pin")
    parser.add_argument("pdk", type=Path, help="extracted ihp-sg13g2 tree with the four OSDIs")
    parser.add_argument("output", type=Path, help="new directory under an existing scratch parent")
    args = parser.parse_args()
    require(not args.output.exists(), f"{args.output} already exists")
    verify_image_inputs(args.pin_repo)
    with TemporaryDirectory(dir=args.output.parent) as temp:
        work = Path(temp) / "replay"
        probe = replay_job(work, args.pdk, probe=True)
        grid = replay_job(work, args.pdk, probe=False)
        require(probe == {"typ_b00_v1p5": grid["typ_b00_v1p5"]}, "probe period differs from grid")
        for filename in ("results.csv", "results-rerun.csv"):
            compare_periods(grid, work / "decks", CORNERS / filename)
        work.rename(args.output)
    print(f"Verified inputs and prepared batch requests in {args.output}")


if __name__ == "__main__":
    main()
