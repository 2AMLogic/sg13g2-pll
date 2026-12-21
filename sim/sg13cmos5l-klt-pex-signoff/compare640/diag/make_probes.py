#!/usr/bin/env python3
"""Local probes for RECORD-006 §5: where the extracted divider stops toggling.

    python3 -I make_probes.py --compare640 <cmp> --out <probe-dir>

Renders, from the committed N=64 `mos_tt`/27 C/640 MHz deck of each leg, deck
variants whose transient stops at 64 ns and that dump fifteen nodes at 20 ps
(`linearize` + `wrdata`, as the bench's wave units do); the `.meas` cards are
dropped. Run each with `ngspice -b` from anywhere (every path is absolute):

  waves-schematic.txt          the schematic leg, as submitted
  waves-extracted.txt          the extracted (PEX) leg, as submitted
  waves-e5-nocap.txt           the extracted leg with every capacitor card of
                               the PEX netlist removed (resistances kept)
  waves-e4-sharemodels.txt     the extracted leg with the install's model files
                               (what the nominal envelope ran) instead of the
                               staged pin
  waves-e3-100mhz.txt          the extracted leg at a 100 MHz CKIN, 128 ns

`summarize.py <probe-dir>/waves-*.txt` counts each node's VDD/2 up-crossings.
The deck variants other than the drive line, the stop time, the model paths
and the DUT include (with its SHA-256 comment) are the submitted deck, unedited.
"""
import argparse
import hashlib
import pathlib
import re
import sys

STAGE_NODES = ["ck", "xdiv.ck1", "xdiv.ck2", "xdiv.ck3", "xdiv.ck4", "xdiv.ck5",
               "xdiv.mod0", "xdiv.mod1", "xdiv.net1"]
LATCH_NODES = {
    "schematic": ["xdiv.xd0.nt", "xdiv.xd0.t1", "xdiv.xd0.dq", "xdiv.xd0.xdffq.m"],
    "extracted": ["xdiv.xd0_nt", "xdiv.xd0_t1", "xdiv.xd0_dq", "xdiv.xd0_xdffq_m"],
}


def wave_deck(text, leg, decks, dut, waves, nodes=None, tran=None):
    """The deck with its transient replaced by one wave block: `nodes` (the
    leg's fifteen by default) saved, run over `tran` (the 64 ns window by
    default), linearized and written to `waves`, all from the control block."""
    vectors = " ".join(f"v({node})" for node in nodes or STAGE_NODES + LATCH_NODES[leg] + ["fb", "divout"])
    text = re.sub(r"(?m)^\.tran .*$", "", text)
    text = re.sub(r"(?m)^\.save .*$", ".save " + vectors, text)
    text = text.replace("set num_threads=2",
                        "set num_threads=2\n" + (tran or "tran 2e-11 64n 0 2e-11") + "\nlinearize " + vectors
                        + f"\nwrdata '{waves}' {vectors}\nquit")
    cards = [len(re.findall(rf"(?m)^{card} ", text)) for card in ("tran", "linearize", "wrdata")]
    if cards != [1, 1, 1]:
        raise SystemExit(f"the deck's control block cannot take the wave block: "
                         f"{cards} (tran, linearize, wrdata)")
    text = re.sub(r"(?m)^\.meas tran .*$", "", text)
    text = text.replace("models/", str(decks / "models") + "/")
    text = re.sub(r"(?m)^(pre_osdi )osdi/", r"\1" + str(decks / "osdi") + "/", text)
    dut = pathlib.Path(dut).resolve()
    digest = hashlib.sha256(dut.read_bytes()).hexdigest()
    # Only DUTs inside the comparison tree have a known archive-relative path.
    root = decks.resolve().parents[1]
    relative = f" {dut.relative_to(root)}" if dut.is_relative_to(root) else ""
    text = text.replace(".include divider_chain.spice",
                        f"* probe-dut-sha256: {digest}{relative}\n.include {dut}")
    return text


def _scaled_card(line: str, alpha: float) -> str:
    """A PEX netlist line with its capacitor value multiplied by `alpha`
    (every other line, device and resistor card verbatim)."""
    if not line.startswith("C"):
        return line
    parts = line.split()
    if len(parts) != 4:
        return line
    return f"{parts[0]} {parts[1]} {parts[2]} {float(parts[3]) * alpha:.8e}"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--compare640", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--share-pdk", default="/home/ubuntu/share/pdk/ihp-sg13cmos5l/libs.tech/ngspice")
    ap.add_argument("--cap-scale", action="append", default=[], metavar="A:NAME")
    ap.add_argument("--dut", action="append", default=[], metavar="NAME=PATH")
    a = ap.parse_args(argv)
    cmp = pathlib.Path(a.compare640).resolve()
    out = pathlib.Path(a.out).resolve()
    out.mkdir(parents=True, exist_ok=True)

    def render(leg, name, dut=None, models=None, drive=None, stop=None):
        decks = cmp / leg / "decks"
        text = (decks / "n64_mos_tt_27c_3v3_f0640.sp").read_text()
        text = wave_deck(text, leg, decks, dut or decks / "divider_chain.spice", out / f"{name}.txt")
        if models:
            text = text.replace(str(decks / "models" / "cornerMOShv.lib"), models + "/models/cornerMOShv.lib")
            text = re.sub(re.escape(str(decks / "osdi")) + r"/(\S+)", models + r"/osdi/\1", text)
        if drive:
            text = re.sub(r"(?m)^Vck ck 0 pulse\(.*$", drive, text)
        if stop:
            text = text.replace("tran 2e-11 64n 0 2e-11", f"tran 2e-11 {stop} 0 2e-11")
        (out / f"{name}.sp").write_text(text)
        print("wrote", out / f"{name}.sp")

    render("schematic", "waves-schematic")
    render("extracted", "waves-extracted")
    nocap = out / "dut-nocap.spice"
    keep = [ln for ln in (cmp / "extracted" / "decks" / "divider_chain.spice").read_text().splitlines()
            if not re.match(r"(?i)^C\S+\s", ln)]
    nocap.write_text("\n".join(keep) + "\n")
    render("extracted", "waves-e5-nocap", dut=nocap)
    render("extracted", "waves-e4-sharemodels", models=a.share_pdk)
    render("extracted", "waves-e3-100mhz", drive="Vck ck 0 pulse(0 3.3 0 80p 80p 4.4n 10n)", stop="128n")
    source = (cmp / "extracted" / "decks" / "divider_chain.spice").read_text().splitlines()
    for spec in a.cap_scale:
        alpha, name = spec.split(":", 1)
        alpha = float(alpha)
        scaled = out / f"dut-scale-{name}.spice"
        scaled.write_text(
            "".join(
                _scaled_card(line, alpha) + "\n" for line in source
            )
        )
        render("extracted", f"waves-{name}", dut=scaled)
    for spec in a.dut:
        name, path = spec.split("=", 1)
        render("extracted", f"waves-{name}", dut=pathlib.Path(path).resolve())
    return 0


if __name__ == "__main__":
    sys.exit(main())
