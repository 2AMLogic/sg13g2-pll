#!/usr/bin/env python3
"""Replay a comparison root's archived probe decks (RECORD-008 on) with local DUTs and pinned IHP models."""
import argparse
import csv
import re
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "tools"))
from stage_pinned_pdk import stage_pinned_pdk, write_staged_manifest


def stage_models(pdk: Path, out: Path, archive: Path) -> None:
    """Match the archived model cards and record the local OSDI builds."""
    rows = stage_pinned_pdk(pdk, out / "pdk", ["cornerMOShv.lib"],
                            ["mosvar", "psp103", "psp103_nqs"], label="probe replay")
    write_staged_manifest(out / "staged_pdk.sha256.csv", rows, sort_rows=True)
    manifest = archive / "extracted" / "staged_pdk.sha256.csv"
    with manifest.open(newline="") as stream:
        expected = {r["staged_name"]: r["sha256"] for r in csv.DictReader(stream)}
    for name, _, digest in rows:
        if digest == expected[name]:
            continue
        if name.startswith("models/"):
            raise SystemExit(f"{name}: SHA-256 differs from the RECORD-008 model card")
        print(f"{name}: local OSDI build differs from the archived binary hash", file=sys.stderr)


def resolve_dut(deck: Path, text: str, include: Path, archive: Path) -> Path:
    dut = deck.parent / include
    if dut.is_file():
        return dut

    if include.is_absolute():
        # A committed include can point into its original checkout. Retain
        # the full path beneath the comparison root when rebasing it.
        for parent in include.parents:
            if parent.name == archive.name:
                relative = include.relative_to(parent)
                dut = archive / relative
                if ".." not in relative.parts and dut.is_file():
                    return dut
                break

        # RECORD-008's sized controls were generated in a scratch r8/size
        # directory. Use the archive's copy only for the recorded deck.
        if include.parts[-3:-1] == ("r8", "size"):
            series = archive / "diag" / "size"
            archived_deck = series / deck.name
            dut = series / include.name
            if dut.is_file() and archived_deck.is_file() and archived_deck.read_text() == text:
                return dut

    raise SystemExit(f"{deck}: cannot resolve DUT include {include} from {archive}")


def replay(deck: Path, out: Path, archive: Path) -> None:
    # one output series per archive subdirectory; RECORD-008's own bracket
    # decks sit directly in diag/ and replay into bracket/
    series = deck.parent.name
    dest = out / (series if series not in ("diag", "") else "bracket")
    text = deck.read_text()
    include = re.search(r"^\.include[ \t]+(.+)$", text, re.M)
    if include is None:
        raise SystemExit(f"{deck}: missing DUT include")
    dut = resolve_dut(deck, text, Path(include[1].strip().strip("\"'")), archive)
    # Keep the rendered deck's DUT intact if another probe uses a different
    # netlist with the same basename.
    dut_name = f"{deck.stem}-dut.spice"
    dest.mkdir(exist_ok=True)
    shutil.copyfile(dut, dest / dut_name)

    waves = dest / deck.with_suffix(".txt").name
    text = text[:include.start()] + f".include {dut_name}" + text[include.end():]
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
    parser.add_argument("--root", type=Path, default=None,
                        help="the comparison root the decks were rendered from "
                             "(default: compare640-r8)")
    parser.add_argument("decks", type=Path, nargs="+", help="archived wave decks")
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    root = args.root
    archive = (root if root is not None else Path(__file__).resolve().parents[2] / "compare640-r8")
    archive = archive.resolve()
    stage_models(args.pinned_pdk, out, archive)
    for deck in args.decks:
        replay(deck, out, archive)


if __name__ == "__main__":
    main()
