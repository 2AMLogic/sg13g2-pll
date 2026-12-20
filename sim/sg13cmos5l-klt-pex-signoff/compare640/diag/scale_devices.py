#!/usr/bin/env python3
"""Scale the width of named XD0 devices in the extracted DUT (a diagnostic control).

    python3 -I scale_devices.py DUT --alpha 1.25 --out OUT.spice

RECORD-008 §7 sized the first stage's bottleneck on the extracted netlist
without touching the design: every `sg13_hv_nmos`/`sg13_hv_pmos` card of
`XD0.XDFFQ`'s clock inverters (`XICLK`, `XICKBB`) and Q driver (`XBQ`) --
six devices, found by the nets they join -- with W, AS, AD, PS and PD
multiplied by a constant, every other line verbatim. The result is a control,
not an extraction and not a design: it qualifies nothing, and says what the
next (design-level) remedy has to be sized like. Stdlib only.
"""
import argparse
import re
import sys
from pathlib import Path

#: target -> (drain-net prefix, gate-net prefix) of each device class, in the
#: PEX netlist's naming (`XD0_XDFFQ_CLKB__t4`, `CKIN__t3`); the source is
#: VSS or VDD_DIV and is not matched.
TARGETS: dict[str, tuple[str, str]] = {
    "XDFFQ.XICLK": ("XD0_XDFFQ_CLKB__", "CKIN__"),
    "XDFFQ.XICKBB": ("XD0_XDFFQ_CKBB__", "XD0_XDFFQ_CLKB__"),
    "XDFFQ.XBQ": ("ck1__", "XD0_XDFFQ_SB__"),
}


def logical_cards(text: str) -> list[str]:
    """Netlist lines with `+` continuations joined into one card each."""
    cards: list[str] = []
    buffer = ""
    for line in text.splitlines():
        if line.startswith("+"):
            buffer += " " + line[1:].strip()
        else:
            if buffer:
                cards.append(buffer)
            buffer = line
    if buffer:
        cards.append(buffer)
    return cards


def _is_target(card: str, targets: dict[str, tuple[str, str]]) -> bool:
    if not card.startswith("X$"):
        return False
    nets = card.split()[1:5]
    if len(nets) < 4:
        return False
    return any(
        any(n.startswith(drain) for n in nets) and any(n.startswith(gate) for n in nets)
        for drain, gate in targets.values()
    )


def scale_card(card: str, alpha: float) -> str:
    out = card
    for key in ("W", "AS", "AD", "PS", "PD"):
        match = re.search(rf"{key}=([0-9.]+)([A-Z])", out)
        if match is None:
            raise SystemExit(f"scale_devices: card has no {key}=: {card[:80]}")
        out = out[: match.start()] + f"{key}={float(match.group(1)) * alpha:.4g}{match.group(2)}" + out[match.end() :]
    return out


def scale_dut(text: str, alpha: float, targets: dict[str, tuple[str, str]] | None = None) -> tuple[str, int]:
    """Return `(netlist, scaled card count)`: every target card's geometry
    scaled by `alpha`, the rest of the netlist byte-identical."""
    targets = TARGETS if targets is None else targets
    out: list[str] = []
    count = 0
    for card in logical_cards(text):
        if _is_target(card, targets):
            card = scale_card(card, alpha)
            count += 1
        match = re.match(r"(X\$\S+ \S+ \S+ \S+ \S+ \S+) (L=.*)$", card)
        out.append(f"{match.group(1)}\n+ {match.group(2)}" if match else card)
    return "\n".join(out) + "\n", count


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("dut", type=Path, help="the extracted DUT (build-extracted-dut.py output)")
    parser.add_argument("--alpha", type=float, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    text, count = scale_dut(args.dut.read_text(), args.alpha)
    args.out.write_text(text)
    print(f"wrote {args.out} ({count} device(s) scaled x{args.alpha:g})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
