#!/usr/bin/env python3
"""Write the `klt sim` requests for the re-floorplanned VCO (issue #759).

Usage: gen.py <workdir>

The grid, testbench, measurements and pass rules are those of the sibling
reference bench, 2AMLogic/sg13cmos5l-pll `sim/sg13cmos5l-vco-range` at
d399bc44 (its `testbench/gen.py`), so the windows compare directly. Two
differences: the only netlists are this repository's schematic export and
the extraction of the new layout, and no extractor-era card respelling is
needed (the pinned klt 0.8.0 netlists parse as written).
"""
import json
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SNAP = HERE.parent / "netlist-snapshots"

VCTRL = [0.3, 0.9, 1.5, 2.1, 2.7]
TEMPS = [-40, 27, 125]
SUPPLIES = [2.97, 3.3, 3.63]  # 3.63 V is above the PDK's HV rating

# MOS corner -> (resistor section, capacitor section), declared pairing.
PAIR = {"tt": ("typ", "typ"), "ss": ("wcs", "wcs"), "ff": ("bcs", "bcs"),
        "sf": ("typ", "typ"), "fs": ("typ", "typ")}
CROSS = {"ss": ("bcs", "wcs"), "ff": ("wcs", "bcs")}
HOSTS = {"main": 12, "fill": 6, "attr": 1}
VTH = 1.5  # crossing level; inside the swing at every supply
ARMS = {"sch": "sch", "ext": "layout-full"}
# Nominal-point diagnostics, reported separately from the grid.
DIAG = ["sch", "layout-full", "layout-nodecap", "layout-full-noRrail",
        "layout-full-noR", "layout-full-devonly"]


def bundle(name, mos, res, cap):
    base = "libs.tech/ngspice/models/"
    return {"name": name, "sections": [
        f"mos_{mos}",
        {"lib": base + "cornerRES.lib", "section": f"res_{res}"},
        {"lib": base + "cornerCAP.lib", "section": f"cap_{cap}"}]}


def pins(netlist, top):
    lines = netlist.read_text().splitlines()
    for i, line in enumerate(lines):
        if line.lower().startswith(f".subckt {top} "):
            card = line
            for more in lines[i + 1:]:
                if not more.startswith("+"):
                    break
                card += more[1:]
            return card.split()[2:]
    raise SystemExit(f"no .subckt {top} in {netlist}")


def stripped(text):
    """{tag: netlist text} with one class of parasitic removed (R -> 1 mohm,
    C -> 1 aF; deleting the capacitors outright stalls the solver)."""
    lines = text.splitlines()
    rails = re.compile(r"^R(VDD_VCO|GND_VCO)_t\d+ (\S+) (\S+) \S+$")
    star = re.compile(r"^R(?!vsubs)[A-Za-z]\w*_t\d+ (\S+) (\S+) \S+$")
    out = {
        "noRrail": [rails.sub(r"R\1\2_x \2 \3 1m", ln) for ln in lines],
        "noR": [star.sub(lambda m: f"R{m[1]}_x {m[1]} {m[2]} 1m", ln) for ln in lines],
        "noC": [re.sub(r"^(C\S+ \S+ \S+) \S+$", r"\1 1e-18", ln) for ln in lines],
    }
    out["devonly"] = [re.sub(r"^(C\S+ \S+ \S+) \S+$", r"\1 1e-18", ln) for ln in out["noR"]]
    return {tag: "\n".join(v) + "\n" for tag, v in out.items()}


def dut(work, variant, text, tag):
    """One device under test with private names. Returns (cards, ring nodes).

    `tag` is "" for a single-DUT deck, else a suffix for subcircuits and nodes.
    """
    if variant == "sch":
        for name in ("vco_bias", "vco_stage", "inv2x_hv", "vco"):
            text = re.sub(rf"(?m)^(\.subckt\s+){name}(?=\s)", rf"\g<1>{name}{tag}", text)
            text = re.sub(rf"(?m)^(X.*\s){name}(\s*)$", rf"\g<1>{name}{tag}\2", text)
        inst = f"Xdut VCTRL B0 B1 CLK VDD_VCO GND_VCO vco{tag}"
        ring = [f"v(xdut.ring{i})" for i in range(1, 6)]
    else:
        path = work / "pins.tmp"
        path.write_text(text)
        nodes = pins(path, "pll_vco")
        path.unlink()
        text = re.sub(r"(?mi)^(\.(?:subckt|ends)\s+)pll_vco\b", rf"\g<1>pll_vco{tag}", text)
        inst = "Xdut " + " ".join(nodes) + f" pll_vco{tag}"
        ring = [f"v(xdut.ring{i})" for i in range(1, 6)]
    (work / f"{variant}{tag}.sp").write_text(text)
    return f".include {variant}{tag}.sp", inst, ring


def deck(work, name, variants):
    """One testbench over the netlists in `variants` ({tag: (variant, text)}).

    With several, the `sel` parameter instantiates exactly one of them per
    point, so they share no matrix and all drive the same CLK node.
    """
    lines = [f"* VCO open loop: {name}",
             ".param vsup=3.3 vc=1.5 b0on=0 b1on=0 sel=0",
             "Vdd VDD_VCO 0 dc {vsup}",
             "Vgnd GND_VCO 0 dc 0",
             "Vc VCTRL 0 dc {vc}",
             "Vb0 B0 0 dc {b0on*vsup}",
             "Vb1 B1 0 dc {b1on*vsup}",
             "Vsubs vsubs 0 dc 0",
             "Vsub sub! 0 dc 0",
             ".global sub! vsubs"]
    chosen = []
    for index, (tag, (variant, text)) in enumerate(variants.items()):
        include, inst, ring = dut(work, variant, text, tag)
        ic = ".ic " + " ".join(f"{n}={v}" for n, v in zip(ring, [3.0, 0, 3.0, 0, 0]))
        lines.append(include)
        chosen.append((index, [inst, ic]))
    for index, cards in chosen:
        lines += cards if len(chosen) == 1 else [f".if (sel == {index})", *cards, ".endif"]
    (work / f"tb_{name}.sp").write_text("\n".join(lines) + "\n")
    return f"tb_{name}.sp"


def meas():
    edge = f"trig v(clk) val={VTH} rise={{a}} td=15n targ v(clk) val={VTH} rise={{b}} td=15n"
    cards = {"per4_s": edge.format(a=3, b=7), "late4_s": edge.format(a=7, b=11),
             "vhi_v": "max v(clk) from=20n to=300n", "vlo_v": "min v(clk) from=20n to=300n"}
    return [{"name": k, "spice": f".meas tran {k} {v}"} for k, v in cards.items()]


def request(work, name, variants, process, temps, params, step="20p", timeout=600):
    req = {
        "engine": "ngspice",
        "netlist": deck(work, name, variants),
        "models": {"pdk": "ihp-sg13cmos5l",
                   "lib": "libs.tech/ngspice/models/cornerMOShv.lib"},
        "corners": {"process": process, "temperature_c": temps, "params": params},
        "analysis": {"kind": "tran", "args": f"{step} 300n"},
        "measurements": meas(),
        # One job per shard, so each stays inside the fleet's 3600 s job ceiling.
        "remote": {"hosts": HOSTS[name.split("_")[0]]},
        "options": {
            "stage_model_inputs": True,
            "osdi_preload": [
                os.environ["PDK_ROOT"] + "/ihp-sg13cmos5l/libs.tech/ngspice/osdi/" + o
                for o in ("psp103.osdi", "psp103_nqs.osdi", "mosvar.osdi",
                          "r3_cmc.osdi", "cap_cmomi.osdi")],
            "timeout_s": timeout,
            "threads_per_worker": 1,
        },
    }
    (work / f"{name}.request.json").write_text(json.dumps(req, indent=1) + "\n")


def grid(vsup, vctrl, b0, b1):
    """The cross product, row by row: klt zips `corners.params` by index."""
    rows = [(s, v, x, y) for s in vsup for y in b1 for x in b0 for v in vctrl]
    return {name: [row[i] for row in rows]
            for i, name in enumerate(("vsup", "vc", "b0on", "b1on"))}


def meas():
    edge = f"trig v(clk) val={VTH} rise={{a}} td=15n targ v(clk) val={VTH} rise={{b}} td=15n"
    cards = {"per4_s": edge.format(a=3, b=7), "late4_s": edge.format(a=7, b=11),
             "vhi_v": "max v(clk) from=20n to=300n", "vlo_v": "min v(clk) from=20n to=300n"}
    return [{"name": k, "spice": f".meas tran {k} {v}"} for k, v in cards.items()]


def request(work, name, variants, process, temps, params, step="20p", timeout=600):
    req = {
        "engine": "ngspice",
        "netlist": deck(work, name, variants),
        "models": {"pdk": "ihp-sg13cmos5l",
                   "lib": "libs.tech/ngspice/models/cornerMOShv.lib"},
        "corners": {"process": process, "temperature_c": temps, "params": params},
        "analysis": {"kind": "tran", "args": f"{step} 300n"},
        "measurements": meas(),
        # One job per shard, so each stays inside the fleet's 3600 s job ceiling.
        "remote": {"hosts": HOSTS[name.split("_")[0]]},
        "options": {
            "stage_model_inputs": True,
            "osdi_preload": [
                os.environ["PDK_ROOT"] + "/ihp-sg13cmos5l/libs.tech/ngspice/osdi/" + o
                for o in ("psp103.osdi", "psp103_nqs.osdi", "mosvar.osdi",
                          "r3_cmc.osdi", "cap_cmomi.osdi")],
            "timeout_s": timeout,
            "threads_per_worker": 1,
        },
    }
    (work / f"{name}.request.json").write_text(json.dumps(req, indent=1) + "\n")


def grid(vsup, vctrl, b0, b1):
    """The cross product, row by row: klt zips `corners.params` by index."""
    rows = [(s, v, x, y) for s in vsup for y in b1 for x in b0 for v in vctrl]
    return {name: [row[i] for row in rows]
            for i, name in enumerate(("vsup", "vc", "b0on", "b1on"))}


def netlist_text(variant):
    for suffix in ("noRrail", "noR", "devonly"):
        if variant.endswith("-" + suffix):
            return stripped(netlist_text(variant[: -len(suffix) - 1]))[suffix]
    return (SNAP / f"{variant}.spice").read_text()


def main():
    work = Path(sys.argv[1])
    work.mkdir(parents=True, exist_ok=True)
    full = [bundle(c, c, *PAIR[c]) for c in PAIR]
    full += [bundle(f"{c}-res{r}", c, r, cap) for c, (r, cap) in CROSS.items()]
    for arm, variant in ARMS.items():
        request(work, f"main_{arm}", {"": (variant, netlist_text(variant))}, full, TEMPS,
                grid(SUPPLIES, VCTRL, [0, 1], [0, 1]))
    done = {(c, PAIR[c][0]) for c in PAIR} | {(c, r) for c, (r, _) in CROSS.items()}
    rest = [bundle(f"{c}-res{r}", c, r, r) for c in PAIR for r in ("typ", "bcs", "wcs")
            if (c, r) not in done]
    for arm, variant in ARMS.items():
        request(work, f"fill_{arm}", {"": (variant, netlist_text(variant))}, rest, TEMPS,
                grid(SUPPLIES, [VCTRL[0], VCTRL[-1]], [0, 1], [0, 1]))
    point = grid([3.3], [1.65], [0], [0])
    point = {k: v * len(DIAG) for k, v in point.items()}
    point["sel"] = list(range(len(DIAG)))
    request(work, "attr", {f"_{i}": (v, netlist_text(v)) for i, v in enumerate(DIAG)},
            [bundle("tt", "tt", "typ", "typ")], [27], point)
    (work / "attr.names.json").write_text(json.dumps(DIAG, indent=1) + "\n")


if __name__ == "__main__":
    main()
