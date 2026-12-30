#!/usr/bin/env python3
"""Reduce the four historical close-gap operating points in the #320 batch grid."""
import argparse
import csv
import hashlib
import io
import json
import math
from pathlib import Path

BENCH = Path(__file__).resolve().parent.parent
REPORTS = BENCH / "reports"
CORNERS = BENCH / "corners"
TEMPERATURE = {"fast": -40, "typ": 27, "slow": 125}
# The historical DUT of RECORD-003/004, as named in a report's netlist closure.
DUT_PATH = "sim/sg13cmos5l-loop-bandwidth-pm/netlist-snapshots/loop_filter_resized.spice"
DUT_SHA256 = "5c8293087b5867fbeec32552a57ce54aa4e5a1b3572e7da86cacc874f921843a"


def input_hashes(report):
    env = report["environment"]
    staged = env["staged_model_inputs"]
    remote = env["remote"]
    worker = remote["worker_environment"]["model_inputs"]
    staged_hashes = {m["name"]: m["sha256"] for m in staged}
    if len(staged_hashes) != len(staged):
        raise ValueError("duplicate staged model name")
    if staged_hashes != {m["name"]: m["sha256"] for m in worker}:
        raise ValueError("staged model digests differ from worker digests")
    if staged_hashes != {m["name"]: m["sha256"] for m in remote["runner_model_inputs"]}:
        raise ValueError("staged model digests differ from runner digests")
    sources = {m["name"]: m["source_sha256"] for m in staged}
    # The MOM card and historical DUT are included by the deck.
    includes = sorted(m["sha256"] for m in env["netlist_closure"]
                      if m["path"] != report["netlist"]["path"])
    return sources, staged_hashes, includes


def batch_inputs(report, campaign):
    env = report["environment"]
    remote = env["remote"]
    if (env["backend"]["resolved"] != "batch" or remote["state"] != "done"
            or int(remote["exit_code"]) != 0 or report["status"] != "pass"):
        raise ValueError("expected a completed batch job")
    deck = BENCH / f"testbench/tb_loop_ac_{campaign}.sp"
    if hashlib.sha256(deck.read_bytes()).hexdigest() != env["netlist_sha256"]:
        raise ValueError("batch netlist differs from the rendered historical deck")
    # Agreement between probe and grid cannot catch a shared wrong snapshot.
    if [m["sha256"] for m in env["netlist_closure"] if m["path"] == DUT_PATH] != [DUT_SHA256]:
        raise ValueError("batch DUT differs from the frozen resized loop filter")
    sources, staged, includes = input_hashes(report)
    if campaign == "rerun320_pinned":
        with (deck.parent / "staged_pdk_rerun320_pinned.sha256.csv").open() as manifest:
            expected = {Path(row["staged_name"]).name: row["sha256"]
                        for row in csv.DictReader(manifest)}
        cap_card, = [m for m in env["netlist_closure"] if m["scope"] == "external"]
        if {**sources, "cap_cmomi.lib": cap_card["sha256"]} != expected:
            raise ValueError("batch sources differ from the pinned manifest")
    return sources, staged, includes


def probe_inputs(probe, campaign):
    inputs = batch_inputs(probe, campaign)
    corners = probe["corners"]
    if len(corners) != 1 or (corners[0]["process"], corners[0]["temperature_c"],
                             corners[0]["status"]) != ("slow", 125, "pass"):
        raise ValueError("expected a successful slow/125 probe")
    return inputs


def grid_measurements(report, probe=None, campaign="rerun320"):
    if probe is None:
        probe = json.loads((REPORTS / "sim.rerun320_probe.json").read_text())
    if batch_inputs(report, campaign) != probe_inputs(probe, campaign):
        raise ValueError("grid inputs differ from the single-corner probe")
    finished = probe["environment"]["remote"]["client_status_terminal_at"]
    submitted = report["environment"]["remote"]["client_submitted_at"]
    if finished > submitted:
        raise ValueError("grid submitted before the probe finished")
    corners = report["corners"]
    if sorted((c["process"], c["temperature_c"]) for c in corners) != sorted(TEMPERATURE.items()):
        raise ValueError("expected one fast/-40, typ/27 and slow/125 corner")
    values = {}
    for corner in corners:
        bundle = corner["process"]
        if corner["status"] != "pass":
            raise ValueError(f"{bundle}: incomplete corner")
        for measurement in corner["measurements"]:
            key = (bundle, measurement["name"])
            value = measurement["value"]
            if key in values or measurement["status"] != "pass" or not math.isfinite(value):
                raise ValueError(f"{key}: invalid or duplicate measurement")
            values[key] = value
    return values


def render(issue, loops, values, campaign):
    stem = f"results_resized_issue{issue}_finetrim"
    with (CORNERS / f"{stem}.csv").open(newline="") as fh:
        reader = csv.DictReader(fh)
        rows = list(reader)
        header = reader.fieldnames

    if sorted(r["pvt_bundle"] for r in rows) != sorted(loops):
        raise ValueError(f"{stem}: unexpected historical operating points")
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=header, lineterminator="\n")
    writer.writeheader()
    for row in rows:
        bundle = row["pvt_bundle"]
        tag = loops[bundle]
        fc = values[bundle, f"fc_hz_{tag}"]
        pm = values[bundle, f"pm_deg_{tag}"]
        ceiling = float(row["fref_hz"]) / 10
        row.update(fc_hz=f"{fc:.6e}", pm_deg=f"{pm:.3f}", fc_ceiling_hz=f"{ceiling:.6e}",
                   meets_ceiling="yes" if fc < ceiling else "no",
                   meets_pm45="yes" if pm >= 45 else "no")
        writer.writerow(row)
    return CORNERS / f"{stem}_{campaign}.csv", buf.getvalue().encode()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="compare CSV bytes without writing")
    parser.add_argument("--pinned", action="store_true", help="use the pinned deck and manifest")
    parser.add_argument("--probe", type=Path)
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    campaign = "rerun320_pinned" if args.pinned else "rerun320"
    if args.pinned and not args.probe:
        parser.error("--pinned requires --probe")
    if args.pinned and args.check and not args.report:
        parser.error("--pinned --check requires --report")
    probe = json.loads(args.probe.read_text()) if args.probe else None
    if args.pinned and not args.report:
        probe_inputs(probe, campaign)
        print("Pinned probe verified")
        return
    grid = args.report or REPORTS / "sim.rerun320_bundles.batch.json"
    values = grid_measurements(json.loads(grid.read_text()), probe, campaign)
    outputs = [
        render(83, {"slow": "dr007_slow"}, values, campaign),
        render(79, {b: f"dr008_{b}" for b in TEMPERATURE}, values, campaign),
    ]
    for path, data in outputs:
        if args.check:
            if path.read_bytes() != data:
                raise SystemExit(f"{path.name}: differs from batch reduction")
            print(f"{path.name}: matches batch reduction")
        else:
            path.write_bytes(data)


if __name__ == "__main__":
    main()
