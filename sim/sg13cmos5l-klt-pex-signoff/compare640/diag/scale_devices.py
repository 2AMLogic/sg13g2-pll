#!/usr/bin/env python3
"""Scale the width of named XD0 devices in the extracted DUT (a diagnostic control).

    python3 -I scale_devices.py DUT --alpha 1.25 --out OUT.spice

RECORD-008 §7 sized the first stage's bottleneck on the extracted netlist
without touching the design: every `sg13_hv_nmos`/`sg13_hv_pmos` card of
`XD0.XDFFQ`'s clock inverters (`XICLK`, `XICKBB`) and Q driver (`XBQ`) --
six devices, found by the nets they join -- with W, AS, AD, PS and PD
multiplied by a constant. Other logical cards retain their content. The
output drops blank lines and rewraps continuations. The result is an
extracted-DUT diagnostic to guide design-level sizing. Stdlib only.
"""
import argparse
import re
import sys
from pathlib import Path
from typing import Sequence

#: target -> (drain-net prefix, gate-net prefix) of each device class, in the
#: PEX netlist's naming (`XD0_XDFFQ_CLKB__t4`, `CKIN__t3`); the source is
#: VSS or VDD_DIV and is not matched. `XDFFQ.*` are RECORD-008's control; the
#: others are XD0's swallow path, which the 64 ns probe cannot see because
#: the modulus chain has not settled inside it (RECORD-009).
TARGETS: dict[str, tuple[str, str]] = {
    "XDFFQ.XICLK": ("XD0_XDFFQ_CLKB__", "CKIN__"),
    "XDFFQ.XICKBB": ("XD0_XDFFQ_CKBB__", "XD0_XDFFQ_CLKB__"),
    "XDFFQ.XBQ": ("ck1__", "XD0_XDFFQ_SB__"),
    "XDFFM.XICLK": ("XD0_XDFFM_CLKB__", "CKIN__"),
    "XDFFM.XICKBB": ("XD0_XDFFM_CKBB__", "XD0_XDFFM_CLKB__"),
    "XDFFM.XBQ": ("net1__", "XD0_XDFFM_SB__"),
    "XN2.QN": ("XD0_XN2_mid1__", "ck1__"),
    "XN2.QP": ("XD0_nm__", "ck1__"),
    "XI2": ("XD0_dmodout__", "XD0_nm__"),
    "XN3.MODOUT_N": ("XD0_XN3_mid2__", "net1__"),
    "XN3.MODOUT_P": ("XD0_nt__", "net1__"),
    "XN3.MODIN_N": ("XD0_XN3_mid1__", "mod0__"),
    "XN3.MODIN_P": ("XD0_nt__", "mod0__"),
    "XI1": ("XD0_t1__", "XD0_nt__"),
    "XNOR.Q_N": ("XD0_dq__", "ck1__"),
    "XNOR.Q_P": ("XD0_XNOR_midp__", "ck1__"),
    # RECORD-010's controls: the branch of `XNOR` that `t1` drives (its NMOS
    # alone pulls `dq` down when the swallow asserts; its PMOS is in series
    # with the Q branch's when `dq` releases), the P branch of `XN2`, and
    # the P branch of `XN3` (the middle of its NMOS stack and its parallel
    # PMOS). The drain and gate nets name a device pair when both flavours
    # of a branch join the same two nets.
    "XNOR.T": ("XD0_dq__", "XD0_t1__"),
    "XN2.P": ("XD0_nm__", "P0__"),
    "XN3.P_P": ("XD0_nt__", "P0__"),
    "XN3.P_N": ("XD0_XN3_mid2__", "P0__"),
}

#: Named groups of targets, as `--targets` names them. `xdffq` is the toggle
#: flop's clock chain and Q driver (the default); `xdffm` the same three
#: inverters of the MODOUT flop; `launch` the path from Q to the MODOUT
#: flop's D (`XN2`'s Q branch and `XI2`); `term` the swallow term's gates
#: (`XN3`'s MODOUT and MODIN branches and `XI1`); `xnor` the XOR input of
#: the toggle flop's D (`XNOR`'s Q branch). RECORD-010 adds the pieces the
#: launch and release controls scale on their own: `qb` both flops' Q
#: drivers and `xdffq_qb` the toggle flop's alone, `xn2_q` `XN2`'s Q branch
#: alone, `xnor_t` `XNOR`'s t1 branch, `xn2_p` and `xn3_p` the P branches of
#: the two NANDs.
GROUPS: dict[str, tuple[str, ...]] = {
    "xdffq": ("XDFFQ.XICLK", "XDFFQ.XICKBB", "XDFFQ.XBQ"),
    "xdffm": ("XDFFM.XICLK", "XDFFM.XICKBB", "XDFFM.XBQ"),
    "launch": ("XN2.QN", "XN2.QP", "XI2"),
    "term": ("XN3.MODOUT_N", "XN3.MODOUT_P", "XN3.MODIN_N", "XN3.MODIN_P", "XI1"),
    "xnor": ("XNOR.Q_N", "XNOR.Q_P"),
    "qb": ("XDFFQ.XBQ", "XDFFM.XBQ"),
    "xdffq_qb": ("XDFFQ.XBQ",),
    "xn2_q": ("XN2.QN", "XN2.QP"),
    "xnor_t": ("XNOR.T",),
    "xn2_p": ("XN2.P",),
    "xn3_p": ("XN3.P_P", "XN3.P_N"),
}

#: The groups RECORD-009's swallow-path controls are built from; together
#: with `xdffq` they partition the twenty-four 1.25x devices of XD0.
PATH_GROUPS: tuple[str, ...] = ("xdffq", "xdffm", "launch", "term", "xnor")


def targets_of(groups: Sequence[str]) -> dict[str, tuple[str, str]]:
    """The target table of the named `groups`, in a fixed order."""
    return {name: TARGETS[name] for group in groups for name in GROUPS[group]}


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
    """Return (netlist, scaled card count) with normalized card layout."""
    targets = targets_of(["xdffq"]) if targets is None else targets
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
    parser.add_argument("--targets", default="xdffq",
                        help="comma-separated device groups (default: xdffq)")
    args = parser.parse_args(argv)
    text, count = scale_dut(args.dut.read_text(), args.alpha, targets_of(args.targets.split(",")))
    args.out.write_text(text)
    print(f"wrote {args.out} ({count} device(s) scaled x{args.alpha:g})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
