#!/usr/bin/env python3
"""Present the retained `pll_divider_chain` PEX netlist as the max-frequency
bench's DUT, and emit the `.ic` map that goes with it (issue #519).

    python3 -I build-extracted-dut.py --pex PLL_DIVIDER_CHAIN.pex.spice \
        --out divider_chain.pex-wrapped.spice --ic-map ic-map.json \
        [--layout-gds sha256:...] [--source-gds PATH]

The deck in ../sg13cmos5l-divider-max-frequency/testbench/tb_div_maxfreq.sp.tmpl
instantiates `divider_chain` and breaks the 13 latch symmetries with `.ic` lines
on the schematic hierarchy (`xdiv.xd0.xdffq.m`). A PEX netlist is flat inside
`.SUBCKT pll_divider_chain`, so the snapshot written here is that netlist with
its subcircuit renamed to the bench's `divider_chain` and its formal port list
reordered to the bench's order (`.subckt divider_chain` in
design/sg13cmos5l/netlist): two header lines change, every device and
parasitic card is byte-identical to the retained netlist, and the file is
self-contained because `gen_maxfreq_requests.py --dut-snapshot` stages exactly
this one file beside the decks. The PEX global `vsubs` is tied to 0 V at the
deck's top level, the bias the deck applies to `sub!`.

Every `.ic` node the template uses is mapped to the PEX net of the same latch
state (`xdiv.xd0.xdffq.m` -> `xdiv.XD0_XDFFQ_M`), the form the nominal klt pex
testbench already drives this netlist with (dut/tb_divider_chain.sp). A wrapper
subcircuit around the PEX netlist was tried first and must NOT be used: with
the latch nodes one instance deeper (`xdiv.pex.XD0_XDFFQ_M`) ngspice-47 reports
"IC on non-existent node" for every `.ic` and drops the symmetry break, while
the same netlist instantiated directly resolves all 26. Each mapped net must be
drawn in the PEX netlist (the star point of that net's resistance segments), and
the extraction's ports must be exactly the declared set, or the build fails.
Pass the map to the generator with `--ic-map`; nothing else in the deck differs
between the two legs.
"""
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

BENCH_PINS = ["CKIN", "CKIN_VCO", "P0", "P1", "P2", "P3", "P4", "P5", "FB", "DIVOUT",
              "VDD_DIV", "VSS"]          # .subckt divider_chain in design/sg13cmos5l
PEX_PINS = ["CKIN", "CKIN_VCO", "DIVOUT", "FB", "P0", "P1", "P2", "P3", "P4", "P5",
            "VDD_DIV", "VSS"]            # the extraction's declared --pins order
PEX_TOP = "pll_divider_chain"
DUT_TOP = "divider_chain"
SUBCKT_RE = re.compile(r"(?im)^\.subckt\s+(\S+)\s+([^\n]+)$")
ENDS_RE = re.compile(r"(?im)^\.ends\s+\S+\s*$")


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def template_ic_nodes():
    """The `.ic` nodes of the committed template, in file order."""
    tmpl = (Path(__file__).resolve().parents[2]
            / "sg13cmos5l-divider-max-frequency/testbench/tb_div_maxfreq.sp.tmpl")
    nodes = []
    for line in tmpl.read_text().splitlines():
        if line.lower().startswith(".ic "):
            nodes += re.findall(r"v\(([^)]+)\)", line)
    return nodes


def ic_map():
    """{template node: PEX node} for every template `.ic` node."""
    out = {}
    for node in template_ic_nodes():
        parts = node.lower().split(".")
        if len(parts) == 4 and parts[0] == "xdiv" and parts[1].startswith("xd") \
                and parts[2] in ("xdffq", "xdffm") and parts[3] in ("m", "s"):
            pex = f"{parts[1]}_{parts[2]}_{parts[3]}".upper()
        elif len(parts) == 3 and parts[:2] == ["xdiv", "xfrt"] and parts[2] in ("m", "s"):
            pex = f"XFRT_{parts[2]}".upper()
        else:
            raise SystemExit(f"template .ic node {node!r} is not a latch state this builder knows")
        out[node.lower()] = f"xdiv.{pex}"
    return out


def pex_nets(text):
    """Every net the PEX netlist draws: device terminals, R/C nodes, ports."""
    nets = set()
    for line in text.splitlines():
        t = line.split()
        if not t or t[0].startswith("*") or t[0].lower().startswith("."):
            continue
        kind = t[0][0].upper()
        if kind in "RC":
            nets.update(x.upper() for x in t[1:3])
        elif kind in "XM":
            nets.update(x.upper() for x in t[1:5])
    return nets


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--pex", required=True, help="retained klt pex netlist of pll_divider_chain")
    ap.add_argument("--out", required=True, help="self-contained DUT snapshot to write")
    ap.add_argument("--ic-map", required=True, help="JSON {template node: PEX node} to write")
    ap.add_argument("--layout-gds", default=None, help="sha256:<hex> of the extracted GDS (header)")
    ap.add_argument("--source-gds", default=None,
                    help="repo-relative GDS path the PEX netlist was extracted from (header)")
    a = ap.parse_args(argv)

    pex = Path(a.pex)
    text = pex.read_text()
    heads = [(m.group(1).lower(), m.group(2).split()) for m in SUBCKT_RE.finditer(text)]
    tops = [pins for name, pins in heads if name.lower() == PEX_TOP]
    if len(tops) != 1:
        raise SystemExit(f"{pex}: expected one .SUBCKT {PEX_TOP}, found {len(tops)}")
    if [p.upper() for p in tops[0]] != PEX_PINS:
        raise SystemExit(f"{pex}: ports {tops[0]} != declared {PEX_PINS}")
    if len(heads) != 1:
        raise SystemExit(f"{pex}: {len(heads)} .subckt definitions; the PEX netlist must be flat")
    if not re.search(r"(?im)^\.global\s+vsubs\s*$", text):
        raise SystemExit(f"{pex}: no `.GLOBAL vsubs` to tie")
    if not text.startswith("*"):
        # A non-comment first line is ngspice's title only at the head of a deck;
        # inlined after the header it would be parsed as an element.
        raise SystemExit(f"{pex}: first line is not a comment; cannot inline safely")

    mapping = ic_map()
    nets = pex_nets(text)
    missing = sorted(v.rsplit(".", 1)[1] for v in mapping.values() if v.rsplit(".", 1)[1] not in nets)
    if missing:
        raise SystemExit(f"{pex}: no PEX net for latch state(s) {missing}")

    # The retained netlist, verbatim except the two subcircuit-name lines: the
    # top is renamed to the bench's and its formal ports reordered to the
    # bench's order. Positional card lines are untouched, so the connectivity
    # the extraction produced is the connectivity the deck drives.
    body, n_sub = SUBCKT_RE.subn(f".SUBCKT {DUT_TOP} {' '.join(BENCH_PINS)}", text, count=0)
    body, n_ends = ENDS_RE.subn(f".ENDS {DUT_TOP}", body)
    if (n_sub, n_ends) != (1, 1) or len(SUBCKT_RE.findall(body)) != 1:
        raise SystemExit(f"{pex}: expected exactly one .SUBCKT/.ENDS pair to rename")
    changed = [i for i, (x, y) in enumerate(zip(text.splitlines(), body.splitlines()), 1) if x != y]
    if len(changed) != 2 or len(text.splitlines()) != len(body.splitlines()):
        raise SystemExit(f"{pex}: renaming touched lines {changed}; expected exactly the header and .ends")

    order = ", ".join(f"{BENCH_PINS.index(p)}:{p}" for p in PEX_PINS)
    header = "\n".join([
        "* sg13g2-pll :: sim/sg13cmos5l-klt-pex-signoff/compare640 (issue #519): the",
        "* divider_chain PEX netlist presented as the max-frequency bench's DUT.",
        f"* PEX netlist: {pex.name} (sha256:{sha256(pex)}), klt pex extraction of",
        f"* {a.source_gds or '<gds>'} ({a.layout_gds or '<sha256>'}), inlined below",
        f"* verbatim except its .SUBCKT/.ENDS lines: top {PEX_TOP} -> {DUT_TOP}, ports",
        f"* reordered from the extraction's declared order {order} to the bench's",
        f"* {' '.join(BENCH_PINS)}. vsubs tied to 0 V like the deck's sub!.",
    ])
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(header + "\nVsubspex vsubs 0 dc 0\n" + body)
    Path(a.ic_map).write_text(json.dumps(mapping, indent=2) + "\n")
    print(f"wrote {out} ({len(body.splitlines())} PEX lines, renamed lines {changed}, "
          f"sha256:{sha256(out)})")
    print(f"wrote {a.ic_map} ({len(mapping)} .ic nodes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
