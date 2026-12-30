#!/usr/bin/env python3
"""Recount local PEX diagnostics against their campaign decks and staged inputs."""

import argparse
import csv
import gzip
import hashlib
import json
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from collect_maxfreq import COMPARISON_PERIODS, collect_unit  # noqa: E402
from comparison_evidence import read_staged_manifest, sha256  # noqa: E402
from gen_maxfreq_requests import frontend_units, render_deck, timing  # noqa: E402

ARCHIVE = HERE.parent / "corners/pex-dr019"
DUT = HERE.parents[1] / "sg13cmos5l-klt-pex-signoff/reports/refresh735/pll_divider_chain.pex.spice"


def recount(directory, meta, report, includes, deck_hash):
    unit = report["units"][0]
    uid = meta["unit"]
    if (report["backend"] != "local" or report["unit_count"] != 1 or unit["id"] != uid
            or unit["include_sha256"] != includes or unit["deck_sha256"] != deck_hash):
        raise ValueError(f"{uid}: wrong diagnostic inputs")
    with tempfile.TemporaryDirectory() as tmp:
        run = Path(tmp)
        (run / uid).mkdir()
        for stream in ("stdout", "stderr"):
            data = gzip.decompress((directory / f"{stream}-{uid}.gz").read_bytes())
            if hashlib.sha256(data).hexdigest() != unit[f"{stream}_sha256"]:
                raise ValueError(f"{uid}: {stream} hash differs from the klt report")
            (run / uid / f"{stream}.bin").write_bytes(data)
        art = collect_unit(run, unit, meta, COMPARISON_PERIODS)
    archived = json.loads((directory / f"edges_{uid}.json").read_text())
    if any(archived[key] != value for key, value in art.items()):
        raise ValueError(f"{uid}: archived measurements differ from the raw engine output")
    return art


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--local-dir", type=Path, default=ARCHIVE / "compact",
                        help="local reports and logs, one directory below the campaign manifests")
    parser.add_argument("--dut", type=Path, default=DUT, help="raw extracted SPICE file")
    args = parser.parse_args()
    directory = args.local_dir
    archive = directory.parent
    reports = {}
    for path in sorted(directory.glob("local-*.report.json")):
        report = json.loads(path.read_text())
        uid = report["units"][0]["id"]
        if uid in reports:
            raise ValueError(f"{uid}: duplicate diagnostic")
        reports[uid] = report
    includes = read_staged_manifest(archive / "staged_pdk.sha256.csv")
    includes["divider_chain.spice"] = sha256(args.dut)
    if includes["divider_chain.spice"] != (archive / "staged_dut.sha256").read_text().split()[0]:
        raise ValueError("divider extraction differs from the staged DUT")
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(("phase", "unit", "mos", "temp_c", "vdd_v", "n", "fin_mhz", "fleet_status",
                     "local_verdict", "counts", "vdd_div_draw_a", "vdd_div_power_w"))
    for phase in ("detail", "alln"):
        with (archive / f"{phase}.decks.sha256.csv").open(newline="") as f:
            digests = {row["id"]: row["deck_sha256"] for row in csv.DictReader(f)}
        for meta in frontend_units(phase, None):
            uid = meta["unit"]
            t = timing(meta["n_nominal"], meta["fin_mhz"], meta["tstep_ps"] * 1e-12)
            t.update(edge="80p", vdd50=meta["vdd"] / 2)
            meta.update(phase=phase, pex=True)
            deck_hash = hashlib.sha256(render_deck(meta, t).encode()).hexdigest()
            if deck_hash != digests.pop(uid):
                raise ValueError(f"{uid}: rendered deck differs from campaign")
            measurements = ["unmeasured", "", "", ""]
            if uid in reports:
                meta.update(tstop_s=t["tstop"], t_settle_s=t["t_settle"], t_score_end_s=t["t_score_end"],
                            reltol="0.001", k_ck=t["k_ck"], k_fb=t["k_fb"])
                art = recount(directory, meta, reports.pop(uid), includes, deck_hash)
                power = [art["vdd_div_draw_a"], art["vdd_div_power_w"]] if phase == "detail" else ["", ""]
                measurements = [art["verdict"], " ".join(map(str, art["counts"])), *power]
            writer.writerow([phase, uid, meta["mos"], meta["temp"], meta["vdd"], meta["n_nominal"],
                             meta["fin_mhz"], "unmeasured", *measurements])
        if digests:
            raise ValueError(f"{phase}: unknown units in deck manifest")
    if reports:
        raise ValueError(f"unknown measured units: {sorted(reports)}")


if __name__ == "__main__":
    main()
