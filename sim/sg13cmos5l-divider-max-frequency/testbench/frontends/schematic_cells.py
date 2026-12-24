#!/usr/bin/env python3
"""Read the label-driven xschem cells of design/ as SPICE, without xschem.

    python3 -I schematic_cells.py CELL.sch [SYMBOL_DIR ...]

Every cell under design/ and design/sg13cmos5l/ connects its instances by
label: each instance pin carries a `lab_pin` stub at the pin's own position
(design/README.md, "Connectivity is label-driven"). That is enough to read a
cell's SPICE from its text: an instance line is `X<name> <node of each pin, in
the symbol's pin order> <symbol>`, the subckt header lists the `ipin`s, then
the `opin`s, then the `iopin`s, in schematic order, and a PDK device (sg13_hv_pmos, sg13_hv_nmos) has gate (-20, 0), drain
(20, +-30), source (20, -+30) and bulk (20, 0) about its origin, as the
committed leaf cells place them. Rotated or mirrored instances are refused:
nothing under design/ uses one, and this reader does not guess their pins. An
unlabelled pin reads as xschem's auto name `net<k>`, k its ordinal among the
unlabelled pins.

The output is in the form `compare_schematic_export.py` reads, so the issue-514
candidate cells can be compared with the netlist the batch fleet simulated
(netlist-snapshots/divider_chain_tspc_mstg_xd2.spice) by the stdlib test suite,
which has no xschem (test_frontend_tools.py).
"""
import pathlib
import re
import sys

INST_RE = re.compile(r"^C \{([^}]+)\} (-?\d+) (-?\d+) (\d) (\d) \{(.*)\}$")
ATTR_RE = re.compile(r"(\w+)=(\S+)")
PIN_RE = re.compile(r"(?m)^B 5 (-?[\d.]+) (-?[\d.]+) (-?[\d.]+) (-?[\d.]+) \{name=(\w+)")
# PDK devices: pin order D G S B and each pin's offset about the instance origin
# (the committed leaf cells' placement); the NMOS mirror swaps drain and source.
DEVICE = {
    "sg13_hv_pmos": (("D", 20, 30), ("G", -20, 0), ("S", 20, -30), ("B", 20, 0)),
    "sg13_hv_nmos": (("D", 20, -30), ("G", -20, 0), ("S", 20, 30), ("B", 20, 0)),
}
KIND = ("ipin.sym", "opin.sym", "iopin.sym")


def sym_pins(text):
    """[(name, x, y)] in the symbol's pin order (its `B 5` lines)."""
    pins = []
    for m in PIN_RE.finditer(text):
        x1, y1, x2, y2 = (float(v) for v in m.groups()[:4])
        pins.append((m.group(5), round((x1 + x2) / 2), round((y1 + y2) / 2)))
    return pins


def find_symbol(sym, symdirs):
    for d in symdirs:
        if (pathlib.Path(d) / sym).is_file():
            return sym_pins((pathlib.Path(d) / sym).read_text())
    raise SystemExit(f"symbol {sym} not found under {list(symdirs)}")


def read_cell(sch, symdirs=()):
    """(ports, instance lines) of one schematic; `symdirs` resolve its symbols."""
    sch = pathlib.Path(sch)
    labels, ports, instances, auto = {}, [], [], [0]
    for line in sch.read_text().splitlines():
        m = INST_RE.match(line)
        if not m:
            continue
        sym, x, y = m.group(1), int(m.group(2)), int(m.group(3))
        rot, flip, attrs = int(m.group(4)), int(m.group(5)), dict(ATTR_RE.findall(m.group(6)))
        if rot or flip:
            raise SystemExit(f"{sch}:{line}: rotated or mirrored instances are not read")
        if sym == "lab_pin.sym":
            labels[(x, y)] = attrs["lab"]
        elif sym in KIND:
            ports.append((KIND.index(sym), len(ports), attrs["lab"]))
        else:
            instances.append((attrs["name"], x, y, sym, attrs))
    # xschem lists the inputs, then the outputs, then the inout pins, in schematic order
    ports = [lab for _, _, lab in sorted(ports)]
    lines = []
    for name, x, y, sym, attrs in instances:
        model = attrs.get("model")
        pins = DEVICE[model] if model in DEVICE else find_symbol(sym, symdirs)
        nodes = []
        for pin, dx, dy in pins:
            if (x + dx, y + dy) in labels:
                nodes.append(labels[(x + dx, y + dy)])
            else:
                # an unlabelled pin is xschem's auto-named net (XD0's MODOUT in
                # divider_chain is `net1`); numbered in schematic order
                auto[0] += 1
                nodes.append(f"net{auto[0]}")
        tail = (f"{model} w={attrs['w']} l={attrs['l']} ng={attrs['ng']} m={attrs['m']}"
                if model else sym[:-4])
        # a PDK device is X<name>; a subcircuit instance keeps the name it was given
        lines.append(" ".join(["X" + name if model else name, *nodes, tail]))
    return ports, lines


def spice(sch, symdirs=()):
    """The cell as one `.subckt ... .ends` block."""
    ports, lines = read_cell(sch, symdirs)
    return "\n".join([f".subckt {pathlib.Path(sch).stem} " + " ".join(ports), *lines, ".ends"]) + "\n"


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    sys.stdout.write(spice(argv[0], argv[1:]))


if __name__ == "__main__":
    main()
