"""Generate fleet decks and extract duty-cycle measurements for RECORD-002 and RECORD-003."""

import csv
import hashlib
import json
import re
from pathlib import Path


HERE = Path(__file__).resolve().parent
PDK = "$PDK_ROOT/ihp-sg13cmos5l"
PAIRS = [("mos_tt", "res_typ"), ("mos_ss", "res_wcs"), ("mos_ff", "res_bcs"),
         ("mos_sf", "res_typ"), ("mos_fs", "res_typ")]
TEMPS = [-40, 27, 125]
BANDS = [("00", "0.0", "0.0"), ("10", "3.3", "0.0"),
         ("01", "0.0", "3.3"), ("11", "3.3", "3.3")]
VCTRL = ["0.3", "0.9", "1.5", "2.1", "2.7"]


def replay_units():
    """Yield the 300 grid points followed by the eight timestep-convergence points."""
    for mos, res in PAIRS:
        for temp in TEMPS:
            for band, b0, b1 in BANDS:
                for vctrl in VCTRL:
                    uid = f"grid_{mos}_{temp}_{band}_{vctrl}"
                    yield uid, mos, res, temp, band, b0, b1, vctrl, "20p"
    for tstep in ("20p", "5p"):
        for mos, res, temp, band, b0, b1, vctrl in (
                ("mos_tt", "res_typ", 27, "00", "0.0", "0.0", "1.5"),
                ("mos_sf", "res_typ", 27, "11", "3.3", "3.3", "2.7"),
                ("mos_fs", "res_typ", 27, "11", "3.3", "3.3", "2.7"),
                ("mos_ss", "res_wcs", 125, "00", "0.0", "0.0", "0.9")):
            uid = f"conv_{tstep}_{mos}_{temp}_{band}_{vctrl}"
            yield uid, mos, res, temp, band, b0, b1, vctrl, tstep


def generate_requests(snapshot_name, out):
    out = out.resolve()
    deck_dir = out / "decks"
    deck_dir.mkdir(parents=True, exist_ok=True)
    snapshot = HERE.parent / "netlist-snapshots" / snapshot_name
    (deck_dir / "vco_open.spice").write_text(
        re.sub(r"^(XCDECAP)", r"*\1", snapshot.read_text(), flags=re.M))

    template = (HERE / "tb_vco_duty.sp.tmpl").read_text()
    osdi = [f"pre_osdi {PDK}/libs.tech/ngspice/osdi/{name}.osdi"
            for name in ("psp103", "psp103_nqs", "mosvar", "r3_cmc")]

    decks, rows = [], []
    for uid, mos, res, temp, band, b0, b1, vctrl, tstep in replay_units():
        deck = template
        for key, value in (("@CORNER_MOS@", mos), ("@CORNER_RES@", res), ("@TEMP@", str(temp)),
                           ("@VCTRL@", vctrl), ("@B0V@", b0), ("@B1V@", b1), ("@TSTEP@", tstep),
                           ("@PDK_ROOT@/@PDK@", PDK)):
            deck = deck.replace(key, value)
        title, rest = deck.split("\n", 1)
        deck = title + "\n.control\n" + "\n".join(osdi) + "\n.endc\n" + rest
        (deck_dir / f"{uid}.sp").write_text(deck)
        rows.append((uid, mos, res, temp, band, vctrl, tstep, hashlib.sha256(deck.encode()).hexdigest()))
        decks.append({"id": uid, "deck": f"decks/{uid}.sp", "timeout_s": 900})

    request = {"backend": "batch", "engine": "ngspice",
               "models": {"pdk": "ihp-sg13cmos5l"},
               "decks": decks,
               "batch": {"capacity_wait_s": 600},
               "options": {"timeout_s": 900}}
    (out / "request.json").write_text(json.dumps(request, indent=2) + "\n")
    with (out / "decks.sha256.csv").open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["id", "mos_corner", "res_corner", "temp_c", "band_code", "vctrl_v",
                         "tstep", "deck_sha256"])
        writer.writerows(rows)
    print(f"wrote {len(decks)} decks to {out}")


def measurements(stdout):
    values = {}
    for key in ("rise1", "fall1", "rise2", "rise3", "fall3", "rise4", "idd_avg"):
        match = re.search(rf"^{key}\s*=\s*(\S+)\s*$", stdout, re.M)
        values[key] = float(match.group(1)) if match else None
    if any(value is None for value in values.values()):
        return ["NA"] * 7
    period = values["rise2"] - values["rise1"]
    high = values["fall1"] - values["rise1"]
    period2 = values["rise4"] - values["rise3"]
    high2 = values["fall3"] - values["rise3"]
    if min(period, high, period2, high2) <= 0:
        return ["NA"] * 7
    return [f"{period:.6e}", f"{high:.6e}", f"{100 * high / period:.4f}",
            f"{period2:.6e}", f"{high2:.6e}", f"{100 * high2 / period2:.4f}",
            f"{abs(values['idd_avg']):.6e}"]


def extract_results(outdir, shacsv, out_res, out_tstep):
    with shacsv.open() as f:
        rows = list(csv.DictReader(f))
    with out_res.open("w") as results, out_tstep.open("w") as timestep:
        results.write("mos_corner,res_corner,temp_c,band_code,vctrl_v,period_s,thigh_s,duty_pct,"
                      "period2_s,thigh2_s,duty2_pct,idd_avg_a\n")
        timestep.write("mos_corner,res_corner,temp_c,band_code,vctrl_v,tstep,duty_pct\n")
        for row in rows:
            stdout = (outdir / row["id"] / "stdout.bin").read_text(errors="replace")
            metrics = measurements(stdout)
            point = [row["mos_corner"], row["res_corner"], row["temp_c"], row["band_code"], row["vctrl_v"]]
            if row["id"].startswith("grid_"):
                results.write(",".join(point + metrics) + "\n")
            else:
                timestep.write(",".join(point + [row["tstep"], metrics[2]]) + "\n")
