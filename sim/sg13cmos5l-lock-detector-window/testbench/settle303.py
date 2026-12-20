#!/usr/bin/env python3
"""sg13g2-pll :: sim/sg13cmos5l-lock-detector-window/testbench/settle303.py (issue #303, Part of #296)

Settling checks for the two 3.5 MHz discharged-start samples target-spec row 16
cites (both `mos_tt`/`res_bcs`/3.3 V):

  * RECORD-011 bodyfix, 27 C, 7x the comparator delay (46.6766 ns, 16.3 % of T_ref): LOCK -0.046..3.109 V (`TOG`)
  * RECORD-003 hystfix, 125 C, 10x the delay (79.5914 ns): LOCK -0.093..3.300 V

The 125 C bodyfix deck from the first run remains as a control. Build with
--historical-only to run just the missing RECORD-003 sample.

The committed bench caps every ladder transient at 16 us (batch_grid.py
TSTOP_MAX) and observes the last two periods of up to four RC.
Here the same template (`tb_hyst_diag.sp.tmpl`), DUT snapshot, stimulus and
solver options run to 60 us and report a two-period window every 2 us, so the
VWIN average's trajectory and the flag rail in each window show whether the
sample was still settling or chatters near its trip.

Models are the pinned closure staged beside the decks (batch_grid_pinned303.py).

    PINNED_PDK=<pinned ihp-sg13cmos5l tree> python3 -I settle303.py build  WORKDIR
    python3 -I settle303.py reduce WORKDIR OUT.csv
"""
import csv
import json
import math
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))                      # runs under `python3 -I`
import batch_grid_pinned303 as pinned  # noqa: E402  (stages the pinned closure in write_request)
import batch_grid as bg  # noqa: E402

FREF = 3.5e6
TSTOP = 60e-6
WINDOW = 2 / FREF
STEP = 2e-6
SAMPLES = [  # temperature, comparator delay (s), multiple, snapshot
    (27, 6.668090e-09, 7.0, "bodyfix"),
    (125, 7.959140e-09, 10.0, "bodyfix"),
    (125, 7.959140e-09, 10.0, "hystfix"),
]
COLS = ["sample", "temp_c", "tau_ns", "tau_over_tref", "window", "from_s", "to_s", "copy", "start",
        "vwin_avg_v", "lock_min_v", "lock_max_v", "state", "dut"]


def windows(variant):
    out = []
    k = 0
    while (k + 1) * STEP <= TSTOP + 1e-15:
        t2 = (k + 1) * STEP
        out.append((t2 - WINDOW, t2))
        k += 1
    if variant == "hystfix":
        # RECORD-003 used the last two of 32 cycles. Also observe every cycle
        # in the late interval, including the gaps between the short windows.
        out.extend([(30 / FREF, 32 / FREF), (20e-6, TSTOP)])
    return out


def uid_of(temp):
    return "settle303_mos_tt_res_bcs_%sc_3.3v_3p5MHz" % temp


def build(work, historical_only=False):
    work = pathlib.Path(work).resolve()
    decks = work / "settle"
    units, meta = [], {}
    for temp, twin, mult, variant in SAMPLES:
        if historical_only and variant != "hystfix":
            continue
        dut = bg.SNAP.with_name(f"lock_detector_{variant}.spice")
        tau = mult * twin
        tref = 1 / FREF
        subs = {"@CORNER_MOS@": "mos_tt", "@CORNER_RES@": "res_bcs", "@TEMP@": temp, "@VSUP@": bg.VSUP_NOM,
                "@TREF@": repr(tref), "@TRST@": bg.TRST, "@TAU@": repr(tau), "@TSTEP@": repr(tref / bg.TSTEP_DIV),
                "@TSTOP@": repr(TSTOP), "@TSETTLE@": repr(TSTOP - 2 * tref), "@DUT@": dut.name}
        text = bg.render("tb_hyst_diag.sp.tmpl", subs)
        head = text.rsplit(".control", 1)[0]      # keep the pre_osdi block, drop the template's single window
        meas = ["save lka lkb xa.vwin xb.vwin", "run"]
        for k, (t1, t2) in enumerate(windows(variant)):
            meas += ["meas tran %s%d avg v(%s) from=%r to=%r" % (n, k, node, t1, t2)
                     for n, node in (("va", "xa.vwin"), ("vb", "xb.vwin"))]
            meas += ["meas tran %s%d_%s %s v(%s) from=%r to=%r" % (n, k, s, s, node, t1, t2)
                     for n, node in (("la", "lka"), ("lb", "lkb")) for s in ("min", "max")]
        deck = head + ".control\n" + "\n".join(meas) + "\n.endc\n.end\n"
        uid = uid_of(temp) + ("_hystfix" if variant == "hystfix" else "")
        units.append((uid, deck, [dut]))
        meta[uid] = dict(temp_c=temp, tau_ns=tau * 1e9, tau_over_tref=tau * FREF, twin_s=twin, multiple=mult,
                         windows=windows(variant), tstop=TSTOP, dut=dut.name)
    bg.write_request(decks, units, 1800)
    (decks / "meta.json").write_text(json.dumps(meta) + "\n")
    print("wrote %s (%d decks)" % (decks / "request.json", len(units)))


def reduce(work, out):
    decks = pathlib.Path(work).resolve() / "settle"
    meta = json.loads((decks / "meta.json").read_text())
    rows = []
    for uid, m in sorted(meta.items(), key=lambda kv: kv[1]["temp_c"]):
        status = "missing"
        g = None
        for d in (decks / "retry/out", decks / "out"):
            p = d / uid / "stdout.bin"
            if not p.exists():
                continue
            txt = p.read_text(errors="replace")
            if re.search(r"timestep too small|simulation\s+aborted", txt, re.I):
                status = "aborted"
                continue
            g = txt
            break
        for k, (t1, t2) in enumerate(m["windows"]):
            for copy, start, v, l in (("a", "discharged", "va", "la"), ("b", "charged", "vb", "lb")):
                row = [uid, m["temp_c"], "%.4f" % m["tau_ns"], "%.4f" % m["tau_over_tref"], k, "%.6g" % t1, "%.6g" % t2,
                       copy, start]
                vals = {}
                if g is not None:
                    for name in (f"{v}{k}", f"{l}{k}_min", f"{l}{k}_max"):
                        mm = re.search(r"^%s\s*=\s*([-+0-9.eE]+)" % name, g, re.M)
                        if mm and math.isfinite(float(mm[1])):
                            vals[name] = float(mm[1])
                if len(vals) == 3:
                    va, lo, hi = vals[f"{v}{k}"], vals[f"{l}{k}_min"], vals[f"{l}{k}_max"]
                    state = "OUT" if lo > 0.7 * 3.3 else ("IN" if hi < 0.3 * 3.3 else "TOG")
                    rows.append(row + ["%.6g" % va, "%.6g" % lo, "%.6g" % hi, state])
                else:
                    rows.append(row + ["NA", "NA", "NA", status])
    for row in rows:
        # The original settle303 meta.json predates the DUT field and used only bodyfix.
        row.append(meta[row[0]].get("dut", "lock_detector_bodyfix.spice"))
    with open(out, "w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(COLS)
        w.writerows(rows)
    print("wrote %s: %d window rows" % (out, len(rows)))
    for uid, m in sorted(meta.items(), key=lambda kv: kv[1]["temp_c"]):
        sub = [r for r in rows if r[0] == uid and r[7] == "a"]
        print("  %s, %d C, tau %.4g ns (%.3g x T_ref), discharged start:" %
              (sub[0][-1], m["temp_c"], m["tau_ns"], m["tau_over_tref"]))
        for r in sub:
            if r[4] % 2 == 0:
                print("    %5.1f-%5.1f us  VWIN %s V  LOCK %s..%s  %s" % (float(r[5]) * 1e6, float(r[6]) * 1e6, r[9], r[10], r[11], r[12]))


if __name__ == "__main__":
    if sys.argv[1:2] == ["build"] and (len(sys.argv) == 3 or sys.argv[3:] == ["--historical-only"]):
        build(sys.argv[2], historical_only=len(sys.argv) == 4)
    elif len(sys.argv) == 4 and sys.argv[1] == "reduce":
        reduce(sys.argv[2], sys.argv[3])
    else:
        raise SystemExit(__doc__)
