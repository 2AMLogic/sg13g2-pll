#!/usr/bin/env python3
"""Recount the compact DR-024 extracted fleet campaign (RECORD-017).

    python3 -IB replay_record_017.py [--archive DIR]

Writes the 612-unit ledger to stdout. Every unit's deck is re-rendered and
compared with the campaign digest, its worker input hashes and job ID are
checked against the staged manifest and shard map, and its verdict is recounted
from the archived CKIN and FB crossings. Fails unless every unit is present.
The archive holds crossing times, not the raw engine logs or waveforms.
"""
import argparse
import csv
import gzip
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from collect_maxfreq import comparison_verdict  # noqa: E402
from comparison_evidence import read_staged_manifest, shard_jobs  # noqa: E402
from gen_maxfreq_requests import frontend_units, render_deck, timing  # noqa: E402

ARCHIVE = HERE.parent / "corners/pex-dr024-compact-fleet"
COLUMNS = ("phase", "unit", "mos", "temp_c", "vdd_v", "n", "fin_mhz", "job_id", "verdict",
           "counts", "vdd_div_draw_a", "vdd_div_power_w")


def load_gz(path):
    return json.loads(gzip.decompress(path.read_bytes()))


def recount(archive):
    includes = read_staged_manifest(archive / "staged_pdk.sha256.csv")
    includes["divider_chain.spice"] = (archive / "staged_dut.sha256").read_text().split()[0]
    rows = []
    for phase in ("detail", "alln"):
        with (archive / f"{phase}.decks.sha256.csv").open(newline="") as stream:
            digests = {row["id"]: row["deck_sha256"] for row in csv.DictReader(stream)}
        arts = load_gz(archive / f"{phase}.edges.json.gz")
        jobs = shard_jobs(archive / f"{phase}.batch-shards.json")
        units = {u["id"]: u for u in load_gz(archive / f"{phase}.report.json.gz")["units"]}
        metas = frontend_units(phase, None)
        expected = {meta["unit"] for meta in metas}
        for name, found in (("deck digests", digests), ("edges", arts), ("jobs", jobs),
                            ("report units", units)):
            if set(found) != expected:
                raise ValueError(f"{phase}: {name} do not cover the matrix exactly")
        for meta in metas:
            uid, art, unit = meta["unit"], arts[meta["unit"]], units[meta["unit"]]
            t = timing(meta["n_nominal"], meta["fin_mhz"], meta["tstep_ps"] * 1e-12)
            t.update(edge="80p", vdd50=meta["vdd"] / 2)
            meta.update(phase=phase, pex=True)
            deck_hash = hashlib.sha256(render_deck(meta, t).encode()).hexdigest()
            if {deck_hash} != {digests[uid], art["deck_sha256"], unit["deck_sha256"]}:
                raise ValueError(f"{uid}: deck differs from the rendered campaign deck")
            proof = art["worker_inputs"]
            if proof["include_sha256"] != includes or proof["job_id"] != jobs[uid]:
                raise ValueError(f"{uid}: worker inputs or job ID differ from the campaign")
            if unit["status"] != art["unit_status"]:
                raise ValueError(f"{uid}: unit status differs from the batch report")
            meta.update(t_settle_s=t["t_settle"], t_score_end_s=t["t_score_end"])
            if art["verdict"] != comparison_verdict(art, meta):
                raise ValueError(f"{uid}: archived verdict differs from the recount")
            current = art.get("vdd_div_draw_a") if phase == "detail" else None
            power = None if current is None else meta["vdd"] * current
            if phase == "detail" and (current is None or power != art["vdd_div_power_w"]):
                raise ValueError(f"{uid}: missing or inconsistent supply current and power")
            rows.append([phase, uid, meta["mos"], meta["temp"], meta["vdd"], meta["n_nominal"],
                         meta["fin_mhz"], jobs[uid], art["verdict"],
                         " ".join(map(str, art["counts"])),
                         "" if current is None else current, "" if power is None else power])
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--archive", type=Path, default=ARCHIVE)
    args = parser.parse_args()
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(COLUMNS)
    writer.writerows(recount(args.archive))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError) as exc:
        raise SystemExit(str(exc)) from exc
