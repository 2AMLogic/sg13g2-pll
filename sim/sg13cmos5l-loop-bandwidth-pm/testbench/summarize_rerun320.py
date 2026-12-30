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


def input_hashes(report):
    env = report["environment"]
    staged = env["staged_model_inputs"]
    worker = env["remote"]["worker_environment"]["model_inputs"]
    if {m["name"]: m["sha256"] for m in staged} != {m["name"]: m["sha256"] for m in worker}:
        raise ValueError("staged model digests differ from worker digests")
    sources = {m["name"]: m["source_sha256"] for m in staged}
    # The MOM card and historical DUT are included by the deck.
    includes = sorted(m["sha256"] for m in env["netlist_closure"]
                      if m["path"] != report["netlist"]["path"])
    return sources, includes


def grid_measurements(report):
    env = report["environment"]
    remote = env["remote"]
    if (env["backend"]["resolved"] != "batch" or remote["state"] != "done"
            or int(remote["exit_code"]) != 0 or report["status"] != "pass"):
        raise ValueError("expected a completed batch grid")
    deck = BENCH / "testbench/tb_loop_ac_rerun320.sp"
    if hashlib.sha256(deck.read_bytes()).hexdigest() != env["netlist_sha256"]:
        raise ValueError("grid netlist differs from the rendered historical deck")
    probe = json.loads((REPORTS / "sim.rerun320_probe.json").read_text())
    if input_hashes(report) != input_hashes(probe):
        raise ValueError("grid inputs differ from the single-corner probe")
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


def render(issue, loops, values):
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
    return CORNERS / f"{stem}_rerun320.csv", buf.getvalue().encode()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="compare CSV bytes without writing")
    parser.add_argument("--report", type=Path, default=REPORTS / "sim.rerun320_bundles.batch.json")
    args = parser.parse_args()
    values = grid_measurements(json.loads(args.report.read_text()))
    outputs = [
        render(83, {"slow": "dr007_slow"}, values),
        render(79, {b: f"dr008_{b}" for b in TEMPERATURE}, values),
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
