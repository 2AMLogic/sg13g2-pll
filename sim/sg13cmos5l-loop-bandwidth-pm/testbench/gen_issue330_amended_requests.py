#!/usr/bin/env python3
"""sg13g2-pll :: sim/sg13cmos5l-loop-bandwidth-pm/testbench/gen_issue330_amended_requests.py
(issue #330) -- RECORD-011 of this slug.

Same bench as gen_issue196_ccp_requests.py (RECORD-005/009), with the cp taken
from the DR-010 Amendment 1 (#671) snapshot, the three fast/slow tuples only,
and fast + slow bundles only. That generator is imported for its loop,
corner and measurement definitions, so the operating points and filter cannot
drift from RECORD-009. Importing it would rewrite its committed outputs, so
its source is executed with file writes disabled.

    python3 gen_issue330_amended_requests.py
"""
import json
import pathlib

here = pathlib.Path(__file__).resolve().parent
OLD_SNAP = ".include ../netlist-snapshots/cp_otabuf.spice\n"
NEW_SNAP = ".include ../../sg13cmos5l-cp-icp-trim/netlist-snapshots/cp_otabuf_r2.spice\n"
TUPLE_IDS = ("dr008_fast", "dr008_slow", "dr007_slow")

src = here / "gen_issue196_ccp_requests.py"
g = {"__file__": str(src), "__name__": "gen196"}
real_write = pathlib.Path.write_text
pathlib.Path.write_text = lambda *a, **k: 0
try:
    exec(compile(src.read_text(), str(src), "exec"), g)
finally:
    pathlib.Path.write_text = real_write

g["TUPLES"] = {t: g["TUPLES"][t] for t in TUPLE_IDS}


def swap(body, deck_note):
    assert body.count(OLD_SNAP) == 1
    body = body.replace(OLD_SNAP, NEW_SNAP)
    body = body.replace("(issue #196, RECORD-005)", "(issue #330, RECORD-011)")
    body = body.replace("gen_issue196_ccp_requests.py", "gen_issue330_amended_requests.py")
    return body.replace("* Circuit body", f"* {deck_note}\n* Circuit body")


NOTE = "cp: DR-010 Amendment 1 snapshot cp_otabuf_r2.spice."
(here / "tb_loop_ac_ccp_issue330.sp").write_text(swap(g["pm_body"](), NOTE))

# Loading bench: only the two trim codes these tuples use (no 10 uA reference,
# no buffer-less baseline).
g["COUT_KINDS"] = [("c375", "cp", "3.75u"), ("c11", "cp", "11u")]
cout = g["cout_body"]()
start = cout.index("* buffer-less baseline")
end = cout.index("Vdd VDD 0 dc 3.3")
cout = cout[:start] + cout[end:]
(here / "tb_cp_cout_issue330.sp").write_text(swap(cout, NOTE))


def cout_measurements():
    m = []
    for k, v in enumerate(g["VOUTS"]):
        t = g["vtag"](v)
        for kind, _, _ in g["COUT_KINDS"]:
            i = f"i(Vm_{kind}_{k})"
            m.append({"name": f"cout_ff_{kind}_{t}", "unit": "fF",
                      "expr": f"imag({i})[2] / (2 * pi * 1e6) * 1e15"})
            m.append({"name": f"cout400k_ff_{kind}_{t}", "unit": "fF",
                      "expr": f"imag({i})[0] / (2 * pi * 4e5) * 1e15"})
            m.append({"name": f"gout_ns_{kind}_{t}", "unit": "nS",
                      "expr": f"real({i})[2] * 1e9"})
    return m


g["emit"]("pm_amended.request.json", "tb_loop_ac_ccp_issue330.sp", g["PM_AC"],
          g["pm_measurements"](), ["fast", "slow"], "batch")
g["emit"]("cout_amended.request.json", "tb_cp_cout_issue330.sp", g["COUT_AC"],
          cout_measurements(), ["fast", "slow"], "batch")
