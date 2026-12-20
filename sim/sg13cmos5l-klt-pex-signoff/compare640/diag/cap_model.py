#!/usr/bin/env python3
"""Reproduce the PEX netlist's per-net wire capacitance from the drawn geometry.

    python3 -I cap_model.py COMPOSE_JSON PEX_NETLIST [--deck-module klayout_tools.decks.sg13cmos5l]

RECORD-006 found 16.3 pF to `vsubs` on 181 nets and left open whether that is
the route or the extraction model. This script settles the arithmetic half:
for every routed net it takes the geometry the router itself recorded
(`compose.<block>.json`: one Metal3 trunk of the recorded span, one Metal2
riser per terminal of the recorded length, both `wire_width_um` wide) and
prices it with the deck's own `PARASITICS` coefficients -- the PDK's Magic
`defaultareacap` (aF/um^2) and `defaultperimeter` (aF/um) for Metal2 and
Metal3, transcribed into fF -- as

    C = sum over the net's Metal3 of (w * cap_area + 2 * cap_perim)
      + sum over the net's Metal2 of (w * cap_area + 2 * cap_perim),

and prints it beside the PEX netlist's own `C<net> <net> vsubs` card. The
coefficients are read from the deck module when it is importable (the klt
venv) and otherwise from the constants below, which must agree with it.
Stdlib only.
"""
import argparse
import json
import re
import sys
from pathlib import Path

#: Deck `PARASITICS.metals[1]` (Metal2) and `[2]` (Metal3) of `sg13cmos5l`
#: (sha256 5a43b8eb...), themselves the PDK's Magic values from
#: `ihp-sg13cmos5l-extract.tech` lines 220/221 and 251/252.
FALLBACK_F_PER_UM2 = {"Metal2": 0.018180e-15, "Metal3": 0.011994e-15}
FALLBACK_F_PER_UM = {"Metal2": 0.035540e-15, "Metal3": 0.030657e-15}


def deck_coefficients(module: str | None) -> tuple[dict, dict]:
    if module is None:
        return FALLBACK_F_PER_UM2, FALLBACK_F_PER_UM
    parasitics = __import__(module, fromlist=["PARASITICS"]).PARASITICS
    metals = parasitics.metals  # Metal1..Metal5 in stack order
    area = {"Metal2": metals[1].cap_area_ff_um2 * 1e-15,
            "Metal3": metals[2].cap_area_ff_um2 * 1e-15}
    perim = {"Metal2": metals[1].cap_perim_ff_um * 1e-15,
             "Metal3": metals[2].cap_perim_ff_um * 1e-15}
    for name in area:
        if abs(area[name] - FALLBACK_F_PER_UM2[name]) > 1e-18 or abs(
            perim[name] - FALLBACK_F_PER_UM[name]
        ) > 1e-18:
            raise SystemExit(
                f"{module}: {name} coefficients {area[name]:e}/{perim[name]:e} "
                "differ from this script's transcription "
                f"{FALLBACK_F_PER_UM2[name]:e}/{FALLBACK_F_PER_UM[name]:e}"
            )
    return area, perim


def per_um(width_um: float, area: float, perim: float) -> float:
    """F per um of a strip `width_um` wide: bottom-plate area plus both edges."""
    return width_um * area + 2.0 * perim


def pex_ground_caps(path: Path) -> dict[str, float]:
    caps: dict[str, float] = {}
    for line in path.read_text().splitlines():
        if line.startswith("C"):
            parts = line.split()
            if len(parts) == 4 and parts[2] == "vsubs":
                caps[parts[1]] = float(parts[3])
    return caps


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("compose", type=Path)
    parser.add_argument("pex", type=Path)
    parser.add_argument("--deck-module", default=None)
    parser.add_argument("--json", type=Path, default=None, help="write the rows here")
    args = parser.parse_args(argv)
    area, perim = deck_coefficients(args.deck_module)
    routing = json.loads(args.compose.read_text())["routing"]
    width = routing["wire_width_um"]
    c3 = per_um(width, area["Metal3"], perim["Metal3"])
    c2 = per_um(width, area["Metal2"], perim["Metal2"])
    ground = pex_ground_caps(args.pex)
    rows = []
    for net in routing["nets"]:
        span = net["trunk_x_um"][1] - net["trunk_x_um"][0]
        risers = net["route_length_um"] - span
        model = span * c3 + risers * c2
        pex = ground.get(net["net"].replace(".", "_"))
        rows.append({
            "net": net["net"], "pins": net["pin_count"], "track": net["track"],
            "trunk_um": round(span, 2), "risers_um": round(risers, 2),
            "model_fF": round(model * 1e15, 2),
            "pex_fF": None if pex is None else round(pex * 1e15, 2),
        })
    print(f"Metal3 {c3 * 1e15:.3f} fF/um, Metal2 {c2 * 1e15:.3f} fF/um at w={width} um "
          f"(deck sg13cmos5l PARASITICS)")
    print(f"{'net':22s} {'pins':>4s} {'track':>5s} {'trunk um':>9s} {'riser um':>9s} "
          f"{'model fF':>9s} {'pex fF':>8s}")
    for row in sorted(rows, key=lambda r: -(r["model_fF"])):
        pex = "-" if row["pex_fF"] is None else f"{row['pex_fF']:.1f}"
        print(f"{row['net']:22s} {row['pins']:4d} {row['track']:5d} {row['trunk_um']:9.1f} "
              f"{row['risers_um']:9.1f} {row['model_fF']:9.2f} {pex:>8s}")
    modelled = sum(r["model_fF"] for r in rows if r["pex_fF"] is not None)
    extracted = sum(r["pex_fF"] for r in rows if r["pex_fF"] is not None)
    print(f"total over the {sum(1 for r in rows if r['pex_fF'] is not None)} matched nets: "
          f"model {modelled / 1000:.3f} pF, PEX {extracted / 1000:.3f} pF "
          f"(ratio {extracted / modelled:.4f}); trunk {sum(r['trunk_um'] for r in rows):.0f} um, "
          f"risers {sum(r['risers_um'] for r in rows):.0f} um")
    if args.json:
        args.json.write_text(json.dumps({
            "f_per_um": {"Metal3": c3, "Metal2": c2}, "width_um": width, "nets": rows,
        }, indent=1) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
