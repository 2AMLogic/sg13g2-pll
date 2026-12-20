#!/usr/bin/env python3
"""Replay RECORD-008 probe decks with local DUTs and pinned IHP models."""
import argparse
import csv
import re
import shutil
import subprocess
import sys
from pathlib import Path

ARCHIVE = Path(__file__).resolve().parents[2] / "compare640-r8"
sys.path.insert(0, str(ARCHIVE.parents[1] / "tools"))
from stage_pinned_pdk import stage_pinned_pdk, write_staged_manifest


def stage_models(pdk: Path, out: Path) -> None:
    """Match the archived model cards and record the local OSDI builds."""
    rows = stage_pinned_pdk(pdk, out / "pdk", ["cornerMOShv.lib"],
                            ["mosvar", "psp103", "psp103_nqs"], label="probe replay")
    write_staged_manifest(out / "staged_pdk.sha256.csv", rows, sort_rows=True)
    manifest = ARCHIVE / "extracted" / "staged_pdk.sha256.csv"
    with manifest.open(newline="") as stream:
        expected = {r["staged_name"]: r["sha256"] for r in csv.DictReader(stream)}
    for name, _, digest in rows:
        if digest == expected[name]:
            continue
        if name.startswith("models/"):
            raise SystemExit(f"{name}: SHA-256 differs from the RECORD-008 model card")
        print(f"{name}: local OSDI build differs from the archived binary hash", file=sys.stderr)


def replay(deck: Path, out: Path) -> None:
    leg = deck.stem.split("-")[1]
    dest = out / ("size" if deck.parent.name == "size" else "bracket")
    dest.mkdir(exist_ok=True)
    text = deck.read_text()
    include = re.search(r"^\.include (\S+)$", text, re.M)
    if include is None:
        raise SystemExit(f"{deck}: missing DUT include")
    dut_name = Path(include[1]).name
    if dut_name == "divider_chain.spice":
        dut = ARCHIVE / leg / "decks" / dut_name
        dut_name = f"divider_chain-{leg}.spice"
    else:
        dut = ARCHIVE / "diag" / "size" / dut_name
    shutil.copyfile(dut, dest / dut_name)

    waves = dest / deck.with_suffix(".txt").name
    text = text.replace(include[0], f".include {dut_name}", 1)
    text = re.sub(r"^(\.lib |pre_osdi )\S*/(models|osdi)/", r"\1../pdk/\2/", text, flags=re.M)
    text = re.sub(r"^wrdata '\S+' ", f"wrdata '{waves.name}' ", text, flags=re.M)
    rendered = dest / deck.name
    rendered.write_text(text)

    # ngspice can exit successfully after a failed control command.
    waves.unlink(missing_ok=True)
    log = rendered.with_suffix(".log")
    with log.open("w") as stream:
        result = subprocess.run(["ngspice", "-n", "-b", rendered.name], cwd=dest,
                                stdout=stream, stderr=subprocess.STDOUT)
    if result.returncode or not waves.is_file() or not waves.stat().st_size:
        raise SystemExit(f"{deck.name}: no successful waveform replay, see {log}")
    print(waves, flush=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pinned-pdk", type=Path, required=True,
                        help="PDK tree providing the archived model cards and host-built OSDI")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("decks", type=Path, nargs="+", help="archived RECORD-008 wave decks")
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    stage_models(args.pinned_pdk, out)
    for deck in args.decks:
        replay(deck, out)


if __name__ == "__main__":
    main()
