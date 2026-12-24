#!/usr/bin/env python3
"""Render an issue-514 experimental chain from the committed DR-018 DUT.

`divider_chain_swallow_sized.spice` is byte-identical to the committed
`design/sg13cmos5l/netlist/divider_chain.spice`: the DR-017 sized toggle
flop plus DR-018's 1.25x swallow path. Only XD0's swallow path and its two
flops are replaced. The launch path DR-018 sized (`XN2`, `XI2`) and every
other stage keep the committed circuits.

RECORD-005 reads RECORD-004's band-top wave dumps as an XD1 limit: once
XD0 is replaced, XD1 is the first stage to miss its programmed swallow.
With the committed flops `mod1` (XD2's modulus register) reaches XD1's
modulus register `(clk->Q of ck2) + (clk->Q of mod1)` = 1232 to 1414 ps
after the ck1 edge that opened its window, against the 1280 ps ck1 period.
A `_xd2` topology (`dynamic_tg_xd2`, `tspc_xd2`) extends the candidate
flop and the AOI31 to XD1 and XD2 as `div23_cell_fast`; their launch
paths (`XN2`, `XI2`) keep the committed unit widths, and XD3 to XD5 and
`XFRT` keep the committed cells.

The `tg_static_xd2` topology is the third step, aimed at the 125 C point
the extended candidates still miss: `dff_tg_static` gives the dynamic
transmission-gate flop quarter-strength keepers, the first cell's AOI31
is 2x wide, and its modulus launch (`XN2`, `XI2`) becomes `and_tg`, one
transmission gate between Q and the modulus flop.
"""
import argparse
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
SNAPSHOT = HERE.parent / "netlist-snapshots" / "divider_chain_swallow_sized.spice"
SWALLOW = """XN3 MODIN P MODOUT nt VDD VSS nand3_hv_first
XI1 nt t1 VDD VSS inv1p25x_hv
XNOR Q t1 dq VDD VSS nor2_hv_first"""
FLOPS = ("XDFFQ dq CKIN Q VDD VSS dff_tg_hv_first",
         "XDFFM dmodout CKIN MODOUT VDD VSS dff_tg_hv_first")
LAUNCH = """XN2 P Q nm VDD VSS nand2_hv_first
XI2 nm dmodout VDD VSS inv1p25x_hv"""
LAUNCH_TG = """XPB P pb VDD VSS inv_hv
XLAND Q P pb dmodout VDD VSS and_tg"""
SWALLOW_LATER = """XN3 MODIN P MODOUT nt VDD VSS nand3_hv
XI1 nt t1 VDD VSS inv_hv
XNOR Q t1 dq VDD VSS nor2_hv"""
FLOPS_LATER = ("XDFFQ dq CKIN Q VDD VSS dff_tg_hv",
               "XDFFM dmodout CKIN MODOUT VDD VSS dff_tg_hv")
AOI31 = "XSW MODIN P MODOUT Q dq VDD VSS swallow_aoi31"
# topology -> (flop, swallow gate, last stage converted to div23_cell_fast, models)
TOPOLOGIES = {
    "dynamic_tg": ("dynamic_tg", "swallow", 0, ()),
    "tspc": ("tspc", "swallow", 0, ()),
    "dynamic_tg_sized": ("dynamic_tg", "swallow_1p25x", 0, ()),
    "dynamic_tg_xd2": ("dynamic_tg", "swallow", 2, ()),
    "tspc_xd2": ("tspc", "swallow", 2, ()),
    "tspc_tgl_xd2": ("tspc", "swallow", 2, ("launch_tg",)),
    "tg_static_xd2": ("tg_static", "swallow_2x", 2, ("launch_tg",)),
    # XD0's modulus flop alone is the keeper-less transmission-gate flop: its
    # D must be valid one transmission gate before CK, where the TSPC input
    # needs most of the CK-low phase to precharge after a late D fall.
    "tspc_mstg_xd2": ("tspc", "swallow", 2, ("launch_tg", "dynamic_tg"), "dynamic_tg"),
}
# the subckt each swallow gate file defines: XD0's instance; the later fast
# cells always take the unit-width AOI31
GATE_NAME = {"swallow": "swallow_aoi31", "swallow_1p25x": "swallow_aoi31",
             "swallow_2x": "swallow_aoi31_2x"}


def convert(cell, swallow, flops, gate, flop):
    """Replace one cell's swallow path and both flops (checked exact lines)."""
    if cell.count(swallow) != 1 or not all(f in cell.splitlines() for f in flops):
        raise ValueError("unexpected cell topology in DR-018 snapshot")
    cell = cell.replace(swallow, gate)
    for inst in flops:
        pins, _ = inst.rsplit(" ", 1)
        cell = cell.replace(inst, f"{pins} dff_{flop}")
    return cell


def subckt(base, name):
    start = base.index(f".subckt {name} ")
    return start, base.index("\n.ends", start)


def render(topology):
    flop, swallow, depth, extra = TOPOLOGIES[topology][:4]
    flop_m = TOPOLOGIES[topology][4] if len(TOPOLOGIES[topology]) > 4 else flop
    base = SNAPSHOT.read_text()
    start, end = subckt(base, "div23_cell_first")
    gate = AOI31.replace("swallow_aoi31", GATE_NAME[swallow])
    cell = convert(base[start:end], SWALLOW, FLOPS, gate, flop)
    if flop_m != flop:
        pins, _ = FLOPS[1].rsplit(" ", 1)
        inst = f"{pins} dff_{flop}"
        if cell.count(inst) != 1:
            raise ValueError("unexpected first-cell modulus flop in DR-018 snapshot")
        cell = cell.replace(inst, f"{pins} dff_{flop_m}")
    if extra:
        if cell.count(LAUNCH) != 1:
            raise ValueError("unexpected first-cell launch path in DR-018 snapshot")
        cell = cell.replace(LAUNCH, LAUNCH_TG)
    out = base[:start] + cell + base[end:]
    stages = "XD0"
    if depth:
        lstart, lend = subckt(base, "div23_cell")
        fast = (convert(base[lstart:lend], SWALLOW_LATER, FLOPS_LATER, AOI31, flop)
                .replace(".subckt div23_cell ", ".subckt div23_cell_fast ", 1))
        # offset of div23_cell's .ends in `out` (the first cell kept its length)
        _, ends_later = subckt(out, "div23_cell")
        out = out[:ends_later] + "\n.ends\n\n\n" + fast + out[ends_later:]
        for stage in range(1, depth + 1):
            out, n = re.subn(rf"(?m)^(XD{stage} .*) div23_cell$",
                             r"\1 div23_cell_fast", out)
            if n != 1:
                raise ValueError(f"XD{stage} is not one div23_cell instance")
        stages += f"..XD{depth}"
    models = HERE / "frontends"
    gates = [swallow] + (["swallow"] if depth and swallow != "swallow" else [])
    text = (f"* Experimental {stages} {topology} + AOI31, derived from {SNAPSHOT.name}\n"
            + out + "\n" + "\n".join((models / f"{name}.spice").read_text() for name in gates)
            + "\n" + (models / f"{flop}.spice").read_text())
    for name in extra:
        text += "\n" + (models / f"{name}.spice").read_text()
    return text


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("topology", choices=sorted(TOPOLOGIES))
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.write_text(render(args.topology))
