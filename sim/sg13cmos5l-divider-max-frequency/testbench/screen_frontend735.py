#!/usr/bin/env python3
"""Screen front-end change candidates on the extracted DR-019 divider (#735).

Follows diag_parasitics.py (same base deck, same single failing point: N=127,
mos_tt, 27 C, 2.97 V, 1562 MHz), but varies gate length, the width of one
sub-block or one device polarity, and adds a keeper on a modulus-flop node.
These are NETLIST EDITS with the extracted wiring parasitics unchanged: a
passing variant is a lead for a decision record, never qualification evidence.

    python3 -I screen_frontend735.py render BASE
    klt sim BASE/diag.request.json --backend batch --wait-for-capacity 600 \\
        -o BASE/run --report-out BASE/report.json --format json
    python3 -I screen_frontend735.py collect BASE RESULTS.csv

BASE is rendered as for diag_parasitics.py.
"""
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))  # python3 -I: no script dir
import diag_parasitics as diag  # noqa: E402

# HV minimum gate lengths, DRC Gat.a3 (NFET) and Gat.a4 (PFET), in um.
LMIN = {"nmos": 0.45, "pmos": 0.40}
CELLS = ("XD0", "XD1", "XD2")


def rule(cells=CELLS, block="", pol="", w=1, lmin=False):
    """One edit: devices with an internal net matching <cell>_<block>."""
    return (cells, block, pol, w, lmin)


L012 = rule(lmin=True)
# name -> ([rules], keeper nodes, capacitor scale)
VARIANTS = {
    "base": ([], (), 1),
    "lmin_xd0": ([rule(("XD0",), lmin=True)], (), 1),
    "lmin_xd012": ([L012], (), 1),
    "lmin_all": ([rule(("XD0", "XD1", "XD2", "XD3", "XD4", "XD5", "XFRT"), lmin=True)], (), 1),
    "lmin_halfC": ([L012], (), 0.5),
}
for _w0, _w1 in ((1.25, 1), (1.5, 1), (2, 1), (1.5, 1.25), (1.5, 1.5), (2, 1.25),
                 (2, 1.5), (2, 2), (3, 2)):
    VARIANTS[f"lmin_w0_{_w0}_w1_{_w1}".replace(".", "p")] = (
        [rule(("XD0",), w=_w0), rule(("XD1",), w=_w1), L012], (), 1)
for _block in ("XSW|dq", "XDFFQ", "XDFFM", "pb|dmodout"):
    _name = {"XSW|dq": "swallow", "XDFFQ": "toggle", "XDFFM": "modflop",
             "pb|dmodout": "launch"}[_block]
    VARIANTS[f"xd0_{_name}_x2"] = ([rule(("XD0",), _block, w=2)], (), 1)
    VARIANTS[f"lmin_xd0_{_name}_x2"] = ([rule(("XD0",), _block, w=2), L012], (), 1)
for _pol in ("nmos", "pmos"):
    for _w in (1.5, 2):
        VARIANTS[f"lmin_xd0_{_pol}_{_w}".replace(".", "p")] = (
            [rule(("XD0",), pol=_pol, w=_w), L012], (), 1)
for _name, _nodes in {"keeper_m": ("XD0_XDFFM_M",),
                      "keeper_ms": ("XD0_XDFFM_M", "XD0_XDFFM_S")}.items():
    VARIANTS[_name] = ([], _nodes, 1)
    VARIANTS[f"lmin_{_name}"] = ([L012], _nodes, 1)
    VARIANTS[f"lmin_w0_2_w1_1p5_{_name}"] = (
        [rule(("XD0",), w=2), rule(("XD1",), w=1.5), L012], _nodes, 1)

PARAM = re.compile(r"\b(L|W|AS|AD|PS|PD)=([0-9.]+)([UP])")


def edit_device(line, rules):
    p = line.split()
    pol = "nmos" if "_nmos" in line else "pmos"
    nets = [diag.net_of(n) for n in p[1:5]]
    widths, short = {}, False
    for cells, block, want, w, lmin in rules:
        hit = any(re.match(rf"{cell}_({block})", n) for cell in cells for n in nets) if block \
            else any(n.startswith(f"{cell}_") for cell in cells for n in nets)
        if not hit or (want and want != pol):
            continue
        short |= lmin
        if w != 1:
            widths[block] = w

    factor = 1
    for w in widths.values():
        factor *= w

    def sub(m):
        key, value = m[1], float(m[2])
        if key == "L":
            value = LMIN[pol] if short else value
        else:
            value *= factor
        return f"{key}={value:.4g}{m[3]}"

    return PARAM.sub(sub, line)


def keeper(node, tag):
    """A weak (W=0.6u, L=1u) back-to-back inverter pair holding `node`."""
    hi, lo, k = "VDD_DIV__t0", "VSS__t0", f"kp{tag}"
    n = f"{node}__t0"
    return [f"X$kp{tag}a {k} {n} {hi} {hi} sg13_hv_pmos L=0.5U W=1U",
            f"X$kp{tag}b {k} {n} {lo} {lo} sg13_hv_nmos L=0.5U W=0.6U",
            f"X$kp{tag}c {n} {k} {hi} {hi} sg13_hv_pmos L=1.5U W=0.5U",
            f"X$kp{tag}d {n} {k} {lo} {lo} sg13_hv_nmos L=2U W=0.3U"]


_cap_edit = diag.edit


def edit(netlist, rules, keepers, cscale):
    netlist = _cap_edit(netlist, diag.every if cscale != 1 else None, cscale, {})
    out = []
    for line in netlist.splitlines():
        if line.startswith("X$"):
            line = edit_device(line, rules)
        if line.startswith(".ENDS"):
            for i, node in enumerate(keepers):
                if f"{node}__t0" not in netlist:
                    raise SystemExit(f"keeper node {node} absent")
                out.extend(keeper(node, i))
        out.append(line)
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    diag.VARIANTS, diag.edit = VARIANTS, edit  # reuse its render and collect
    if sys.argv[1:2] == ["render"] and len(sys.argv) == 3:
        diag.render(pathlib.Path(sys.argv[2]))
    elif sys.argv[1:2] == ["collect"] and len(sys.argv) == 4:
        diag.collect(pathlib.Path(sys.argv[2]), pathlib.Path(sys.argv[3]))
    else:
        raise SystemExit(__doc__)
