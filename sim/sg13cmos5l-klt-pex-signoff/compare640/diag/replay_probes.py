#!/usr/bin/env python3
"""Replay archived and generated probes with verified DUTs and pinned IHP models.

New decks carry their DUT's SHA-256 and, for DUTs inside the comparison tree,
its archive-relative path. RECORD-008/009 decks predate that metadata: the
committed archived_probe_duts.csv binds each original deck to its archived
DUT and both hashes, independent of checkout or archive directory name.
"""
import argparse
import csv
import hashlib
import re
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


def verified_dut(dut: Path, digest: str) -> bytes:
    if not dut.is_file():
        raise SystemExit(f"cannot resolve DUT include {dut}")
    data = dut.read_bytes()
    actual = hashlib.sha256(data).hexdigest()
    if actual != digest:
        raise SystemExit(f"{dut}: DUT SHA-256 differs from the probe's recorded hash "
                         f"(expected {digest}, got {actual})")
    return data


def resolve_dut(deck: Path, text: str, include: Path, archive: Path) -> bytes:
    identity = re.search(r"^\* probe-dut-sha256: ([0-9a-f]{64})(?: (.+))?$", text, re.M)
    if identity:
        digest, relative = identity.groups()
        dut = deck.parent / include
        if not dut.is_file() and relative is not None:
            path = Path(relative)
            if path.is_absolute() or ".." in path.parts:
                raise SystemExit(f"{deck}: invalid archive-relative DUT path {relative}")
            dut = archive / path
        return verified_dut(dut, digest)

    # Historical decks have no embedded digest. Use only an exact recorded
    # deck and its matching archive, even if the original include still exists.
    deck_bytes = text.encode()
    deck_digest = hashlib.sha256(deck_bytes).hexdigest()
    manifest = Path(__file__).with_name("archived_probe_duts.csv")
    with manifest.open(newline="") as stream:
        for row in csv.DictReader(stream):
            if row["deck_sha256"] != deck_digest:
                continue
            archived_deck = archive / row["deck"]
            if not archived_deck.is_file() or archived_deck.read_bytes() != deck_bytes:
                raise SystemExit(f"{deck}: archived deck {archived_deck} is missing or differs")
            return verified_dut(archive / row["dut"], row["dut_sha256"])

    raise SystemExit(f"{deck}: cannot resolve DUT include {include}: "
                     "no recorded DUT identity; regenerate the probe")


def replay(deck: Path, out: Path, archive: Path) -> None:
    # one output series per archive subdirectory; RECORD-008's own bracket
    # decks sit directly in diag/ and replay into bracket/
    series = deck.parent.name
    dest = out / (series if series not in ("diag", "") else "bracket")
    text = deck.read_bytes().decode()
    include = re.search(r"^\.include[ \t]+(.+)$", text, re.M)
    if include is None:
        raise SystemExit(f"{deck}: missing DUT include")
    dut_data = resolve_dut(deck, text, Path(include[1].strip().strip("\"'")), archive)
    # Keep the rendered deck's DUT intact if another probe uses a different
    # netlist with the same basename.
    dut_name = f"{deck.stem}-dut.spice"
    dest.mkdir(exist_ok=True)
    (dest / dut_name).write_bytes(dut_data)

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
