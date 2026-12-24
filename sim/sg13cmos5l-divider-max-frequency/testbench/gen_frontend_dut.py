#!/usr/bin/env python3
"""Render an issue-514 experimental chain from the committed DR-018 DUT.

`divider_chain_swallow_sized.spice` is byte-identical to the committed
`design/sg13cmos5l/netlist/divider_chain.spice`: the DR-017 sized toggle
flop plus DR-018's 1.25x swallow path. Only XD0's swallow path and its two
flops are replaced. The launch path DR-018 sized (`XN2`, `XI2`) and every
other stage keep the committed circuits.
"""
import argparse
from pathlib import Path

HERE = Path(__file__).resolve().parent
SNAPSHOT = HERE.parent / "netlist-snapshots" / "divider_chain_swallow_sized.spice"
SWALLOW = """XN3 MODIN P MODOUT nt VDD VSS nand3_hv_first
XI1 nt t1 VDD VSS inv1p25x_hv
XNOR Q t1 dq VDD VSS nor2_hv_first"""
FLOPS = ("XDFFQ dq CKIN Q VDD VSS dff_tg_hv_first",
         "XDFFM dmodout CKIN MODOUT VDD VSS dff_tg_hv_first")
TOPOLOGIES = {
    "dynamic_tg": ("dynamic_tg", "swallow"),
    "tspc": ("tspc", "swallow"),
    "dynamic_tg_sized": ("dynamic_tg", "swallow_1p25x"),
}


def render(topology):
    flop, swallow = TOPOLOGIES[topology]
    base = SNAPSHOT.read_text()
    start = base.index(".subckt div23_cell_first ")
    end = base.index("\n.ends", start)
    cell = base[start:end]
    if cell.count(SWALLOW) != 1 or not all(flop in cell.splitlines() for flop in FLOPS):
        raise ValueError("unexpected first-cell topology in DR-018 snapshot")
    cell = cell.replace(SWALLOW, "XSW MODIN P MODOUT Q dq VDD VSS swallow_aoi31")
    for inst in FLOPS:
        pins, _ = inst.rsplit(" ", 1)
        cell = cell.replace(inst, f"{pins} dff_{flop}")
    models = HERE / "frontends"
    return (f"* Experimental XD0 {topology} + AOI31, derived from {SNAPSHOT.name}\n"
            + base[:start] + cell + base[end:] + "\n" + (models / f"{swallow}.spice").read_text()
            + "\n" + (models / f"{flop}.spice").read_text())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("topology", choices=sorted(TOPOLOGIES))
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.write_text(render(args.topology))
