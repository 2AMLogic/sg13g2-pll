#!/usr/bin/env python3
"""Render the hot short probes of a matched-comparison root (issue #519).

    python3 -I make_hot_probes.py --compare640 <root> --out <dir> [--tag r9]
        [--legs extracted,schematic] [--words 64,127] [--freqs-mhz 640]
        [--dut LEG=PATH ...]

One deck per leg, programming word and frequency, each rendered from that
leg's own committed 125 C / 640 MHz deck (`<leg>/decks/
n<N>_mos_tt_125c_3v3_f0640.sp`): the same deck with the transient stopped at
64 ns, fifteen nodes dumped at 20 ps (`make_probes.wave_deck`) and, away from
640 MHz, the drive line's period and high time moved (high time half a period
less 80 ps, as the generator writes it). The DUT is the one the deck already
includes (`<leg>/decks/divider_chain.spice`: the leg's staged snapshot, or
its extracted DUT) unless `--dut` names another for a leg (a diagnostic
control). Decks are named as RECORD-008's, so `replay_probes.py --root` runs
them: `waves-<leg>-125c[-n<N>][-f<FFFF>]-<tag>.sp`. Integer frequencies retain
the original names; fractional frequencies include the fractional MHz value.
Stdlib only.
"""
import argparse
import math
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from make_probes import wave_deck  # noqa: E402

DRIVE = re.compile(r"^(Vck ck 0 pulse\()(\S+) (\S+) (\S+) (\S+) (\S+) \S+ \S+(\))$", re.M)
EDGE_S = 80e-12


def drive_at(text, fmhz):
    """The deck's drive line moved to `fmhz`, its edges and levels kept."""
    match = DRIVE.search(text)
    if match is None:
        raise SystemExit("no `Vck ck 0 pulse(...)` drive line in the deck")
    period = 1.0 / (fmhz * 1e6)
    return text[: match.start()] + (
        f"{match[1]}{match[2]} {match[3]} {match[4]} {match[5]} {match[6]} "
        f"{period / 2 - EDGE_S:.7e} {period:.7e}{match[7]}"
    ) + text[match.end():]


def probe_name(leg, n, fmhz, tag):
    word = "" if n == 64 else f"-n{n}"
    freq_label = f"{int(fmhz):04d}" if fmhz == int(fmhz) else str(fmhz)
    freq = "" if fmhz == 640 else f"-f{freq_label}"
    return f"waves-{leg}-125c{word}{freq}-{tag}"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--compare640", required=True, help="a comparison root (compare640-rN)")
    ap.add_argument("--out", required=True)
    ap.add_argument("--tag", required=True)
    ap.add_argument("--legs", default="extracted,schematic")
    ap.add_argument("--words", default="64,127")
    ap.add_argument("--freqs-mhz", default="640")
    ap.add_argument("--dut", action="append", default=[], metavar="LEG=PATH")
    a = ap.parse_args(argv)
    try:
        frequencies = [float(f) for f in a.freqs_mhz.split(",")]
    except ValueError:
        ap.error("--freqs-mhz must be a comma-separated list of frequencies")
    if any(not math.isfinite(f) or f <= 0 for f in frequencies):
        ap.error("--freqs-mhz values must be finite and positive")
    root = pathlib.Path(a.compare640).resolve()
    out = pathlib.Path(a.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    duts = dict(spec.split("=", 1) for spec in a.dut)
    for leg in a.legs.split(","):
        decks = root / leg / "decks"
        dut = pathlib.Path(duts[leg]).resolve() if leg in duts else decks / "divider_chain.spice"
        for n in (int(w) for w in a.words.split(",")):
            text = (decks / f"n{n}_mos_tt_125c_3v3_f0640.sp").read_text()
            for fmhz in frequencies:
                name = probe_name(leg, n, fmhz, a.tag)
                deck = wave_deck(text, leg, decks, dut, out / f"{name}.txt")
                if fmhz != 640:
                    deck = drive_at(deck, fmhz)
                (out / f"{name}.sp").write_text(deck)
                print("wrote", out / f"{name}.sp")
    return 0


if __name__ == "__main__":
    sys.exit(main())
