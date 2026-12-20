#!/usr/bin/env python3
"""Local probes for RECORD-006 §5: where the extracted divider stops toggling.

    python3 -I make_probes.py --compare640 <cmp> --out <probe-dir> [--device-only <spice>]

Renders, from the committed N=64 `mos_tt`/27 C/640 MHz deck of each leg, deck
variants whose transient stops at 64 ns and that dump sixteen nodes at 20 ps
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
  waves-e1-deviceonly.txt      with --device-only: the layout record's LVS
                               extraction renamed to divider_chain

`summarize.py <probe-dir>/waves-*.txt` counts each node's VDD/2 up-crossings.
The deck variants other than the drive line, the stop time, the model paths
and the DUT file are the submitted deck, unedited.
"""
import argparse
import pathlib
import re
import sys

NODES = ["v(ck)", "v(xdiv.ck1)", "v(xdiv.ck2)", "v(xdiv.ck3)", "v(xdiv.ck4)", "v(xdiv.ck5)",
         "v(xdiv.mod0)", "v(xdiv.mod1)", "v(xdiv.net1)", "v(xdiv.xd0_nt)", "v(xdiv.xd0_t1)",
         "v(xdiv.xd0_dq)", "v(xdiv.xd0_xdffq_m)", "v(fb)", "v(divout)"]
PINS = "CKIN CKIN_VCO P0 P1 P2 P3 P4 P5 FB DIVOUT VDD_DIV VSS"


def wave_deck(text, decks, dut, waves):
    text = re.sub(r"(?m)^\.tran .*$", "", text)
    text = re.sub(r"(?m)^\.save .*$", ".save " + " ".join(NODES), text)
    text = text.replace("set num_threads=2",
                        "set num_threads=2\ntran 2e-11 64n 0 2e-11\nlinearize " + " ".join(NODES)
                        + "\nwrdata " + waves + " " + " ".join(NODES))
    text = re.sub(r"(?m)^\.meas tran .*$", "", text)
    text = text.replace(".include divider_chain.spice", ".include " + str(dut))
    text = text.replace("models/", str(decks / "models") + "/")
    text = re.sub(r"(?m)^(pre_osdi )osdi/", r"\1" + str(decks / "osdi") + "/", text)
    return text


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--compare640", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--device-only", default=None,
                    help="the layout record's pll_divider_chain.extracted.spice")
    ap.add_argument("--share-pdk", default="/home/ubuntu/share/pdk/ihp-sg13cmos5l/libs.tech/ngspice")
    a = ap.parse_args(argv)
    cmp = pathlib.Path(a.compare640).resolve()
    out = pathlib.Path(a.out).resolve()
    out.mkdir(parents=True, exist_ok=True)

    def render(leg, name, dut=None, models=None, drive=None, stop=None):
        decks = cmp / leg / "decks"
        text = (decks / "n64_mos_tt_27c_3v3_f0640.sp").read_text()
        text = wave_deck(text, decks, dut or decks / "divider_chain.spice", name)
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
    if a.device_only:
        t = pathlib.Path(a.device_only).read_text()
        t, n1 = re.subn(r"(?im)^\.SUBCKT\s+pll_divider_chain[^\n]*$", ".SUBCKT divider_chain " + PINS, t)
        t, n2 = re.subn(r"(?im)^\.ENDS\s+pll_divider_chain\s*$", ".ENDS divider_chain", t)
        if (n1, n2) != (1, 1):
            raise SystemExit(f"{a.device_only}: expected one .SUBCKT/.ENDS pair")
        dev = out / "dut-deviceonly.spice"
        dev.write_text("* the layout record's LVS extraction, renamed to divider_chain\n" + t)
        render("extracted", "waves-e1-deviceonly", dut=dev)
    return 0


if __name__ == "__main__":
    sys.exit(main())
