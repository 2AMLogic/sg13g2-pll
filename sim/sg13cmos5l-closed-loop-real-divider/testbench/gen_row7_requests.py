#!/usr/bin/env python3
"""Generate the real-divider row-7 campaign for DR-010 Amendment 1 and DR-018.

Run with python3 -I gen_row7_requests.py --pinned-pdk DIR OUTDIR.
The models and requests are portable together. See row7.md for submission.
"""
import argparse
import csv
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import gen_pvt_requests as pvt
from stage_pinned_pdk import pinned_closure, stage_pinned_pdk, write_staged_manifest

CP = "cp-dr010-amendment1.spice"
DIVIDER = "divider_chain-dr018.spice"


def generate(out, pdk):
    # Compare every MOS, resistor and OSDI input to the bytes RECORD-003 used.
    # Both PDK pins are needed: the CMOS5L tree links these files into SG13G2.
    with (HERE / "pvt/pinned-closure.csv").open() as f:
        expected = {r["staged_name"]: r["sha256"] for r in csv.DictReader(f)}
    libraries = ["cornerMOShv.lib", "cornerRES.lib"]
    rows = pinned_closure(pdk, libraries, pvt.OSDI)
    actual = {name: digest for name, _, digest in rows}
    if actual != expected:
        bad = sorted(n for n in actual.keys() | expected.keys()
                     if actual.get(n) != expected.get(n))
        raise SystemExit(f"RECORD-003 pinned closure mismatch: {', '.join(bad)}")
    staged = stage_pinned_pdk(pdk, out, libraries, pvt.OSDI)
    if staged != rows:
        raise SystemExit("PDK inputs changed while staging")
    write_staged_manifest(out / "pinned-closure.csv", staged)

    # All sections resolve relative to the request folder after staging.
    (out / "corner_pvt.lib").write_text(pvt.corner_wrapper(Path("."), pvt.MOS_CORNERS))
    units = pvt.units_for("real")
    with (out / "units.csv").open("w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["unit_id", "arm", "mos_corner", "temp_c", "vdd_v"])
        for uid, mos, temp, vdd in units:
            writer.writerow([uid, "real", mos, temp, vdd])

    # One body per supply: the PULSE high level as well as the rails follow VDD.
    for vdd in sorted({u[3] for u in units}):
        rail = str(vdd).replace(".", "v")
        body = pvt.body_for("real", vdd, cp_snap=CP, divider_snap=DIVIDER)
        (out / f"pll_{rail}.cir").write_text(body)

    # The probe repeats ss/125 on the same body as the grid. Give each grid
    # unit its own job so a stiff transient cannot time out a shard-mate.
    groups = {}
    for unit in units:
        _, mos, temp, vdd = unit
        group = str(vdd).replace(".", "v")
        if mos in pvt.UIC_COLD_MOS and temp == -40:
            group = "cold-uic"
        groups.setdefault(group, []).append(unit)
        if (mos, temp, vdd) == ("mos_ss", 125, 3.3):
            groups["probe"] = [unit]
    for group, points in groups.items():
        source = "real_cold_ss_-40c" if group == "cold-uic" else "probe"
        req = json.loads((HERE / "pvt" / source / "request.json").read_text())
        rail = str(points[0][3]).replace(".", "v")
        req["netlist"] = f"pll_{rail}.cir"
        req["options"]["osdi_preload"] = [f"osdi/{n}.osdi" for n in pvt.OSDI]
        req["corners"]["units"] = [
            {"process": mos, "temperature_c": temp,
             "supply_v": {r: vdd for r in pvt.RAILS}}
            for _, mos, temp, vdd in points
        ]
        (out / f"{group}.request.json").write_text(json.dumps(req, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pinned-pdk", required=True, type=Path,
                        help="CMOS5L tree or its SG13G2 model provider at the recorded pins")
    parser.add_argument("outdir", type=Path)
    args = parser.parse_args()
    generate(args.outdir, args.pinned_pdk.resolve())
