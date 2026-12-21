#!/usr/bin/env python3
"""Render an issue-514 experimental chain from the DR-017 sized DUT."""
import argparse
from pathlib import Path

HERE = Path(__file__).resolve().parent
SNAPSHOT = HERE.parent / "netlist-snapshots" / "divider_chain_sized.spice"
SWALLOW = """XN3 MODIN P MODOUT nt VDD VSS nand3_hv
XI1 nt t1 VDD VSS inv_hv
XNOR Q t1 dq VDD VSS nor2_hv"""


def render(topology):
    base = SNAPSHOT.read_text()
    start = base.index(".subckt div23_cell_first ")
    end = base.index("\n.ends", start)
    cell = base[start:end]
    flops = ["XDFFQ dq CKIN Q VDD VSS dff_tg_hv_first",
             "XDFFM dmodout CKIN MODOUT VDD VSS dff_tg_hv"]
    if cell.count(SWALLOW) != 1 or not all(flop in cell.splitlines() for flop in flops):
        raise ValueError("unexpected first-cell topology in DR-017 snapshot")
    cell = cell.replace(SWALLOW, "XSW MODIN P MODOUT Q dq VDD VSS swallow_aoi31")
    for flop in flops:
        pins, _ = flop.rsplit(" ", 1)
        cell = cell.replace(flop, f"{pins} dff_{topology}")
    models = HERE / "frontends"
    return (f"* Experimental XD0 {topology} + AOI31, derived from {SNAPSHOT.name}\n"
            + base[:start] + cell + base[end:] + "\n" + (models / "swallow.spice").read_text()
            + "\n" + (models / f"{topology}.spice").read_text())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("topology", choices=("dynamic_tg", "tspc"))
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.write_text(render(args.topology))
