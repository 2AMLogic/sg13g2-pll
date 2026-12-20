#!/usr/bin/env python3
"""sg13g2-pll :: sim/sg13g2-lock-detector-window/testbench/tb50_decks.py (issue #302)

Deck generators and stdout parsers for the 50 MHz trip-band rework
measurement of the SG13G2 `lock_detector` (Part of #296).  Three deck kinds,
all rendered from one parameterized copy of the cell whose logic leaves are
byte-for-byte the cards `design/netlist/lock_detector.spice` netlists; only
the four free devices (XRPU, XCW, XDW.XC1, XMPD) and the Schmitt feedback
ratio are parameters.

char     one deck per PVT corner, for a GRID of candidate sizings at once:
         t_bare (isolated delaywin_hv) and t_loaded (ERR->ERRD inside the
         whole cell, XNW connected) per XDW.XC1 candidate; the Schmitt ramp
         trip points per feedback-ratio candidate; I_RPU(V) and I_MPD(V) DC
         curves per XRPU / XMPD candidate.  These are separable, so the
         first-order trip model
             a = t_loaded + T_ref * g(V_TH+)   (assertion, LOCK goes low)
             d = t_loaded + T_ref * g(V_TH-)   (de-assertion, LOCK goes high)
             g(V) = I_RPU(V) / I_MPD(V)  (XRPU conducts for the whole period)
         is evaluated for every sizing x corner x frequency offline
         (run_tb50.py char-reduce).
balance  one deck per PVT corner for ONE candidate sizing: a complete cell
         per (tau, VWIN target) point with VWIN held at the target by an
         ideal source, driven by the slug's own PFD-style UP/DN stimulus at
         f_ref, reporting the cycle-averaged hold current.  The trip for a
         target is the tau where that average crosses zero.  Unlike the DC
         model this includes the real NAND+INV drive of XMPD (RECORD-001's
         narrow-pulse knee).  The readout Schmitt is omitted from these
         copies: it draws no DC current from VWIN, and held exactly at a
         trip point it chatters and stalls the solver.
ladder   the slug's own tb_hyst_diag.sp.tmpl (two copies, discharged and
         charged start, final-window VWIN and LOCK) against the COMMITTED
         netlist at f_ref, with the DUT inlined for a deck-list request.
"""
import csv
import itertools
import math
import os
import re
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
PDKV_LOCAL = os.path.join(os.environ.get("PDK_ROOT", str(Path.home() / "share" / "pdk")), "ihp-sg13g2")
PDKV_BATCH = "$PDK_ROOT/ihp-sg13g2"

MOS = ["mos_tt", "mos_ss", "mos_ff", "mos_sf", "mos_fs"]
RES = ["res_typ", "res_wcs", "res_bcs"]
CAP = ["cap_typ", "cap_wcs", "cap_bcs"]
TEMP = [-40, 27, 125]
VSUP = [3.3, 3.0, 3.6]

XC1 = ["16u", "20u", "24u", "28u", "32u", "36u", "40u", "45u"]
FP = ["0.5", "0.7", "1", "1.4", "2"]
XW = ["0.15u", "0.25u", "0.5u", "1u", "2u"]
XL = ["1u", "2u", "4u", "6u", "8u", "12u", "16u"]
RL = ["200u", "300u", "500u", "700u", "1000u", "1500u"]
RW = "0.5u"
XM = list(itertools.product(XW, XL))
DC_STEP = 0.02
DC_CURRENTS = [f"ir{r}" for r in range(len(RL))] + [f"im{m}" for m in range(len(XM))]

BASE = {"rw": "0.5u", "rl": "500u", "xw": "0.25u", "xl": "12u", "cw": "45u", "cl": "45u"}

SPICEINIT = "".join(
    "osdi %s/libs.tech/ngspice/osdi/%s\n" % (PDKV_BATCH, f)
    for f in ("psp103.osdi", "psp103_nqs.osdi", "mosvar.osdi", "r3_cmc.osdi")
) + "set num_threads=1\n"

CELLS = r"""
.subckt inv_hv A Y VDD VSS
XMP Y A VDD VDD sg13_hv_pmos w=5u l=0.5u ng=1 m=1
XMN Y A VSS VSS sg13_hv_nmos w=2u l=0.5u ng=1 m=1
.ends
.subckt nand2_hv A1 A2 Y VDD VSS
XMP1 Y A1 VDD VDD sg13_hv_pmos w=5u l=0.5u ng=1 m=1
XMP2 Y A2 VDD VDD sg13_hv_pmos w=5u l=0.5u ng=1 m=1
XMN1 Y A1 mid1 VSS sg13_hv_nmos w=2u l=0.5u ng=1 m=1
XMN2 mid1 A2 VSS VSS sg13_hv_nmos w=2u l=0.5u ng=1 m=1
.ends
.subckt xor2_hv A B Y VDD VSS
XN1 A B n1 VDD VSS nand2_hv
XN2 A n1 n2 VDD VSS nand2_hv
XN3 B n1 n3 VDD VSS nand2_hv
XN4 n2 n3 Y VDD VSS nand2_hv
.ends
.subckt delaywin_p IN OUT VDD VSS
.param CW=45u
XI1 IN d1 VDD VSS inv_hv
XI2 d1 d2 VDD VSS inv_hv
XI3 d2 d3 VDD VSS inv_hv
XI4 d3 OUT VDD VSS inv_hv
XC1 OUT VSS cap_cmim w={CW} l={CW} m=1
.ends
.subckt schmitt_p IN OUT VDD VSS
.param FP=1
XMP1 np IN VDD VDD sg13_hv_pmos w=5u l=2u ng=1 m=1
XMP2 OUT IN np VDD sg13_hv_pmos w=5u l=2u ng=1 m=1
XMP3 VSS OUT np VDD sg13_hv_pmos w='5u*FP' l=2u ng=1 m=1
XMN1 OUT IN nn VSS sg13_hv_nmos w=2u l=2u ng=1 m=1
XMN2 nn IN VSS VSS sg13_hv_nmos w=2u l=2u ng=1 m=1
XMN3 VDD OUT nn VSS sg13_hv_nmos w='2u*FP' l=2u ng=1 m=1
.ends
.subckt lock_detector_p UP DN LOCK VDD VSS
.param RW=0.5u RL=500u XW=0.25u XL=12u CW=45u CL=45u XC1=45u FP=1
XXOR UP DN ERR VDD VSS xor2_hv
XDW ERR ERRD VDD VSS delaywin_p CW={XC1}
XNW ERR ERRD nwide VDD VSS nand2_hv
XIW nwide WIDE VDD VSS inv_hv
XRPU VDD VWIN sub! rhigh w={RW} l={RL} m=1 b=0
XMPD VWIN WIDE VSS VSS sg13_hv_nmos w={XW} l={XL} ng=1 m=1
XCW VWIN VSS cap_cmim w={CW} l={CL} m=1
XSCH VWIN LOCK VDD VSS schmitt_p FP={FP}
.ends
"""

CELL_NB = r"""
.subckt lock_detector_nb UP DN VDD VSS
.param RW=0.5u RL=500u XW=0.25u XL=12u CW=45u CL=45u XC1=45u
XXOR UP DN ERR VDD VSS xor2_hv
XDW ERR ERRD VDD VSS delaywin_p CW={XC1}
XNW ERR ERRD nwide VDD VSS nand2_hv
XIW nwide WIDE VDD VSS inv_hv
XRPU VDD VWIN sub! rhigh w={RW} l={RL} m=1 b=0
XMPD VWIN WIDE VSS VSS sg13_hv_nmos w={XW} l={XL} ng=1 m=1
XCW VWIN VSS cap_cmim w={CW} l={CL} m=1
.ends
"""

BAL_TAUS = [2.0 + 0.5 * i for i in range(15)]     # ns, 2.0 .. 9.0
BAL_FREF = 50e6
BAL_NCYC = 5
BAL_TRST = "0.5n"
BAL_TSTEP = "200p"


def tag_of(corner):
    mos, res, cap, temp, vsup = corner
    return "%s_%s_%s_%s_%sV" % (mos, res, cap, str(temp).replace("-", "m"), ("%g" % vsup).replace(".", "p"))


def parse_corner(s):
    f = s.split(",")
    return (f[0], f[1], f[2], f[3], float(f[4]))


def corners(grid):
    if grid == "full405":
        return list(itertools.product(MOS, RES, CAP, TEMP, VSUP))
    if grid == "pvt45":
        return [(m, "res_typ", "cap_typ", t, v) for m, t, v in itertools.product(MOS, TEMP, VSUP)]
    if grid == "red135":
        return [(m, r, "cap_typ", t, v) for m, r, t, v in itertools.product(MOS, RES, TEMP, VSUP)]
    if grid == "consumer45":
        return [(m, r, c, t, 3.3) for m in MOS for r, c in zip(RES, CAP) for t in TEMP]
    if grid == "model45":
        return [(m, r, cp, 27, 3.3) for m, r, cp in itertools.product(MOS, RES, CAP)]
    if grid == "consumer135":  # the 45 consumer corners at each supply (issue #303)
        return [(m, r, c, t, v) for (m, r, c, t, _), v in itertools.product(corners("consumer45"), VSUP)]
    if grid == "valid82":      # model45 + pvt45 without duplicates
        seen, out = set(), []
        for cor in corners("model45") + corners("pvt45"):
            if cor not in seen:
                seen.add(cor)
                out.append(cor)
        return out
    raise SystemExit("unknown grid " + grid)


def _header(corner, title, pdkv, issue="#302"):
    mos, res, cap, temp, vsup = corner
    return [
        "* sg13g2-pll :: sim/sg13g2-lock-detector-window (issue %s) -- %s: %s" % (issue, title, tag_of(corner)),
        ".lib %s/libs.tech/ngspice/models/cornerMOShv.lib %s" % (pdkv, mos),
        ".lib %s/libs.tech/ngspice/models/cornerRES.lib %s" % (pdkv, res),
        ".lib %s/libs.tech/ngspice/models/cornerCAP.lib %s" % (pdkv, cap),
        ".option scale=1 temp=%s" % temp,
        ".global sub!",
    ]


SOLVER = ".options reltol=1e-3 abstol=1e-10 vntol=1e-5 chgtol=1e-13 itl4=5000 gmin=1e-11"


# ---------------------------------------------------------------- char ------
def char_deck(corner, base=BASE, pdkv=PDKV_LOCAL):
    mos, res, cap, temp, vsup = corner
    vmid = vsup / 2
    L = _header(corner, "trip-model characterization", pdkv) + [CELLS, "Vsub sub! 0 0", "Vdd vdd 0 dc %s" % vsup]
    L.append("Vstep wstep 0 pulse(0 %s 10n 100p 100p 20n 1000n)" % vsup)
    for k, cw in enumerate(XC1):
        L.append("Xb%d wstep wb%d vdd 0 delaywin_p CW=%s" % (k, k, cw))
    L.append("Vup up 0 pulse(0 %s 10n 100p 100p 15n 1000n)" % vsup)
    L.append("Vdn dn 0 pulse(0 %s 24n 100p 100p 1n 1000n)" % vsup)
    for k, cw in enumerate(XC1):
        L.append("Xl%d up dn lk%d vdd 0 lock_detector_p RW=%s RL=%s XW=%s XL=%s CW=%s CL=%s XC1=%s FP=1"
                 % (k, k, base["rw"], base["rl"], base["xw"], base["xl"], base["cw"], base["cl"], cw))
    L.append("Vin vin 0 pwl(0 0 2u %s 4u 0)" % vsup)
    for s, fp in enumerate(FP):
        L.append("Xs%d vin so%d vdd 0 schmitt_p FP=%s" % (s, s, fp))
    L += ["Vdc vdc 0 dc %s" % vsup, "Vgate wgate 0 dc %s" % vsup, "Vvin vwin 0 dc 0"]
    for r, rl in enumerate(RL):
        L.append("Vsr%d vwin nr%d 0" % (r, r))
        L.append("Xr%d vdc nr%d sub! rhigh w=%s l=%s m=1 b=0" % (r, r, RW, rl))
    for m, (xw, xl) in enumerate(XM):
        L.append("Vsm%d vwin nm%d 0" % (m, m))
        L.append("Xm%d nm%d wgate 0 0 sg13_hv_nmos w=%s l=%s ng=1 m=1" % (m, m, xw, xl))
    L += [SOLVER, ".control", "dc vvin 0 %s %s" % (vsup, DC_STEP)]
    for r in range(len(RL)):
        L.append("let ir%d = -i(vsr%d)" % (r, r))
    for m in range(len(XM)):
        L.append("let im%d = -i(vsm%d)" % (m, m))
    L += ["echo DCMARK", "set width=4000",
          "print v(vin) " + " ".join(DC_CURRENTS),
          "tran 20p 36n"]
    for k in range(len(XC1)):
        L.append("meas tran tload%d trig v(xl%d.err) val=%s rise=1 targ v(xl%d.errd) val=%s rise=1" % (k, k, vmid, k, vmid))
        L.append("meas tran tbare%d trig v(wstep) val=%s rise=1 targ v(wb%d) val=%s rise=1" % (k, vmid, k, vmid))
    L.append("tran 2n 4u")
    for s in range(len(FP)):
        L.append("meas tran vthp%d find v(vin) when v(so%d)=%s fall=1" % (s, s, vmid))
        L.append("meas tran vthm%d find v(vin) when v(so%d)=%s rise=1" % (s, s, vmid))
    L += [".endc", ".end"]
    return "\n".join(L) + "\n"


def char_parse(stdout):
    """-> dict(tbare, tload, vthp, vthm: lists by candidate; dc=(V, IR[m by V], IM[m by V]) or None)"""
    out = {"tbare": [None] * len(XC1), "tload": [None] * len(XC1),
           "vthp": [None] * len(FP), "vthm": [None] * len(FP), "dc": None}
    for ln in stdout.splitlines():
        m = re.match(r"^(tbare|tload|vthp|vthm)(\d+)\s*=\s*([-0-9.eE+]+)", ln)
        if m:
            out[m.group(1)][int(m.group(2))] = float(m.group(3))
    lines = stdout.splitlines()
    try:
        i0 = lines.index("DCMARK")
    except ValueError:
        return out
    header = ["Index", "v-sweep", "v(vin)", *DC_CURRENTS]
    rows, started = [], False
    for ln in lines[i0 + 1:]:
        f = ln.split()
        if not f:
            continue
        if f[0] == "Index":
            if f != header:
                return out
            started = True
            continue
        if not started or f[0].startswith("-"):
            continue
        if not re.match(r"^\d+$", f[0]):
            break
        if len(f) != len(header) or int(f[0]) != len(rows):
            return out
        try:
            row = [float(x) for x in f[1:]]
        except ValueError:
            return out
        if not all(math.isfinite(x) for x in row):
            return out
        rows.append(row)
    if rows:
        out["dc"] = ([r[0] for r in rows],
                     [[abs(r[2 + j]) for r in rows] for j in range(len(RL))],
                     [[abs(r[2 + len(RL) + j]) for r in rows] for j in range(len(XM))])
    return out


def char_complete(r, vsup):
    """Require every sample of the corner's 0..VDD DC sweep and all trip/delay measurements."""
    if r["dc"] is None:
        return False
    voltages, _, _ = r["dc"]
    # Use the requested supply from metadata, never the last measured voltage.
    if len(voltages) != round(vsup / DC_STEP) + 1 or not all(
            math.isclose(v, i * DC_STEP, rel_tol=0, abs_tol=1e-6)
            for i, v in enumerate(voltages)):
        return False
    measures = r["tbare"] + r["tload"] + r["vthp"] + r["vthm"]
    return (all(x is not None and math.isfinite(x) for x in measures)
            and all(voltages[0] <= x <= voltages[-1] for x in r["vthp"] + r["vthm"]))


# ------------------------------------------------------------- balance ------
def balance_window(fref):
    return 7 / fref, (5 + BAL_NCYC) / fref


def balance_deck(corner, sizing, vthp, vthm, pdkv=PDKV_LOCAL, taus=BAL_TAUS, fref=BAL_FREF):
    mos, res, cap, temp, vsup = corner
    tref = 1 / fref
    rw, rl, xw, xl, cw, cl, xc1w, fp = sizing
    L = _header(corner, "current-balance trip", pdkv) + [CELLS, CELL_NB, "Vsub sub! 0 0", "Vdd vdd 0 dc %s" % vsup]
    n = 0
    for tau in taus:
        for vt in (vthp, vthm):
            i = n
            n += 1
            L.append("Vup%d up%d 0 pulse(0 %s 5n 100p 100p %s %s)"
                     % (i, i, vsup, "%.6gn" % (tau + 0.5), "%.6gn" % (tref * 1e9)))
            L.append("Vdn%d dn%d 0 pulse(0 %s %s 100p 100p %s %s)"
                     % (i, i, vsup, "%.6gn" % (5 + tau), BAL_TRST, "%.6gn" % (tref * 1e9)))
            L.append("X%d up%d dn%d vdd 0 lock_detector_nb RW=%s RL=%s XW=%s XL=%s CW=%s CL=%s XC1=%s"
                     % (i, i, i, rw, rl, xw, xl, cw, cl, xc1w))
            L.append("Vh%d x%d.vwin 0 dc %.6g" % (i, i, vt))
    tstart, tstop = balance_window(fref)
    L += [SOLVER, ".control", "tran %s %.6gn" % (BAL_TSTEP, tstop * 1e9)]
    for i in range(n):
        L.append("meas tran ih%d avg i(vh%d) from=%.6gn to=%.6gn" % (i, i, tstart * 1e9, tstop * 1e9))
    L += [".endc", ".end"]
    return "\n".join(L) + "\n"


def balance_trips(ih, taus=BAL_TAUS):
    """-> (a, d) in ns, linear interpolation of the zero crossing of the
    cycle-averaged hold current (positive at small tau, negative at large);
    None where the sweep does not bracket the crossing."""
    res = []
    for vi in range(2):
        xs, ys = [], []
        for ti in range(len(taus)):
            i = ti * 2 + vi
            if i in ih:
                xs.append(taus[ti])
                ys.append(ih[i])
        trip = None
        for k in range(1, len(xs)):
            if ys[k - 1] > 0 >= ys[k]:
                trip = xs[k - 1] + (xs[k] - xs[k - 1]) * ys[k - 1] / (ys[k - 1] - ys[k])
                break
        res.append(trip)
    return tuple(res)


# --------------------------------------------------------------- ladder ----
def ladder_deck(corner, tau_ns, fref, netlist_text, tstop, pdkv=PDKV_BATCH):
    mos, res, cap, temp, vsup = corner
    tref = 1 / fref
    t = (HERE / "tb_hyst_diag.sp.tmpl").read_text()
    subs = {"@PDK_ROOT@/@PDK@": pdkv,
            "@CORNER_MOS@": mos, "@CORNER_RES@": res, "@CORNER_CAP@": cap, "@TEMP@": temp,
            "@VSUP@": "%g" % vsup, "@TREF@": repr(tref), "@TRST@": BAL_TRST, "@TAU@": repr(tau_ns * 1e-9),
            "@TSTEP@": repr(tref / 25.0), "@TSTOP@": repr(tstop), "@TSETTLE@": repr(tstop - 2 * tref)}
    for k in sorted(subs, key=len, reverse=True):
        t = t.replace(k, str(subs[k]))
    out = []
    for line in t.splitlines(keepends=True):
        if line.startswith(".include ") and "@DUT@" in line:
            out.append("* ---- committed design/netlist/lock_detector.spice, inlined verbatim ----\n")
            out.append(netlist_text)
        else:
            out.append(line)
    return "".join(out)


def parse_measures(stdout, tstart, tstop, averages, extrema):
    """Require finite readings and a complete averaging window for every copy."""
    measures = {}
    number = r"[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?"
    expected = averages | extrema
    for line in stdout.splitlines():
        name, sep, rest = line.partition("=")
        name = name.strip()
        if not sep or name not in expected:
            continue
        match = re.fullmatch(rf"\s*({number})\s+(.*)", rest)
        if name in measures or not match or not math.isfinite(value := float(match[1])):
            return None
        if name in averages:
            window = re.fullmatch(rf"from=\s*({number})\s+to=\s*({number})\s*", match[2])
            # ngspice prints these endpoints to six significant digits.
            if not window or not (math.isclose(float(window[1]), tstart, rel_tol=5e-6)
                                  and math.isclose(float(window[2]), tstop, rel_tol=5e-6)):
                return None
        measures[name] = value
    return measures if measures.keys() == expected else None


def complete_measures(work, uid, tstart, tstop, averages, extrema=frozenset()):
    """Use one successful run for the whole deck, giving the primary priority."""
    for out in (work / "out", work / "retry" / "out"):
        stdout = stdout_of(out, uid)
        if stdout is None:
            continue
        errors = "".join(p.read_text(errors="replace") for p in (out / uid).glob("stderr.*"))
        if re.search(r"timestep too small|simulation\s+aborted", stdout + errors, re.I):
            continue
        measures = parse_measures(stdout, tstart, tstop, averages, extrema)
        if measures is not None:
            return measures
    return None


def ladder_state(g, prefix, vsup):
    lo, hi = g.get(prefix + "_min"), g.get(prefix + "_max")
    if lo is None or hi is None:
        return "NA"
    if lo > 0.7 * vsup:
        return "OUT"
    if hi < 0.3 * vsup:
        return "IN"
    return "TOG"


# ---------------------------------------------------------- sign ladder ----
# issue #303: one deck per (corner, f_ref, start, tau) holding TWO copies of
# the committed cell at the same phase-error magnitude: positive (UP leads DN)
# and negative (DN leads UP) PFD stimulus, both from the same start.  A
# discharged start (VWIN = 0, unlocked) gives the inward assertion sweep: LOCK
# goes low when tau falls below `a`.  A charged start (VWIN = VDD, locked)
# gives the outward release sweep: LOCK goes high when tau rises above `d`.
# The tau anchors are the DR-015 band edges of the trip each start grades,
# each +- 1 % of T_ref.  Every copy reports its final-window VWIN average, the
# same average one window earlier (the drift, extrapolated to rest, is
# compared with the corner's measured Schmitt trips to decide whether the rail
# is settled) and the LOCK rail extrema over the final two periods.
SIGNL_STARTS = {"discharged": ["pa", "na"], "charged": ["pb", "nb"]}   # <sign><start>: p/n, a discharged / b charged
SIGNL_ANCHORS = {"discharged": [0.10, 0.12, 0.24, 0.26],       # assertion band 11..25 % of T_ref
                 "charged": [0.17, 0.19, 0.36, 0.38]}          # release band 18..37 % of T_ref


def signl_windows(tstop, fref):
    """(t1, t2, t3): the drift window [t1, t2] precedes the observation window [t2, t3]."""
    tref = 1 / fref
    return tstop - 4 * tref, tstop - 2 * tref, tstop


def signladder_deck(corner, tau_ns, fref, netlist_text, tstop, start, pdkv=PDKV_BATCH):
    mos, res, cap, temp, vsup = corner
    copies = SIGNL_STARTS[start]
    L = _header(corner, "two-sign ladder point, %s start" % start, pdkv, issue="#303") + [netlist_text,
        ".param vsup=%g tref=%r trst=%s tau=%r ttr=100p ttd=%r" % (vsup, 1 / fref, BAL_TRST, tau_ns * 1e-9, 1 / fref),
        "Vsub sub! 0 0",
        "Vdd vdd 0 dc %g" % vsup]
    for c in copies:
        lead, lag = (c + "_up", c + "_dn") if c[0] == "p" else (c + "_dn", c + "_up")   # p: UP leads, n: DN leads
        L += ["V%s %s 0 pulse(0 %g 'ttd' 'ttr' 'ttr' 'tau+trst' 'tref')" % (lead, lead, vsup),
              "V%s %s 0 pulse(0 %g 'ttd+tau' 'ttr' 'ttr' 'trst' 'tref')" % (lag, lag, vsup),
              "X%s %s_up %s_dn lk_%s vdd 0 lock_detector" % (c, c, c, c)]
    v0 = "0" if start == "discharged" else "%g" % vsup
    L.append(".ic " + " ".join("v(x%s.vwin)=%s" % (c, v0) for c in copies))
    t1, t2, t3 = signl_windows(tstop, fref)
    L += [SOLVER, ".tran %r %r" % (1 / fref / 25.0, tstop), ".control",
          "save " + " ".join(["lk_%s" % c for c in copies] + ["x%s.vwin" % c for c in copies]),
          "run"]
    for c in copies:
        L.append("meas tran %s_vwin1 avg v(x%s.vwin) from=%r to=%r" % (c, c, t1, t2))
        L.append("meas tran %s_vwin2 avg v(x%s.vwin) from=%r to=%r" % (c, c, t2, t3))
        L.append("meas tran %s_lock_min min v(lk_%s) from=%r to=%r" % (c, c, t2, t3))
        L.append("meas tran %s_lock_max max v(lk_%s) from=%r to=%r" % (c, c, t2, t3))
    L += [".endc", ".end"]
    return "\n".join(L) + "\n"


def signl_parse(stdout, t1, t2, t3, copies):
    """-> {measure: value} for every copy, or None when any reading is
    missing, non-finite, duplicated or does not span its requested window."""
    out = {}
    windows = ((t1, t2, {f"{c}_vwin1" for c in copies}, set()),
               (t2, t3, {f"{c}_vwin2" for c in copies}, set()),
               (t2, t3, set(), {f"{c}_{k}" for c in copies for k in ("lock_min", "lock_max")}))
    for ta, tb, averages, extrema in windows:
        got = parse_measures(stdout, ta, tb, averages, extrema)
        if got is None:
            return None
        out.update(got)
    return out


def signl_measures(work, uid, t1, t2, t3, copies):
    """One successful run grades the whole deck: the primary output unless it
    aborted or is incomplete, else the retry."""
    for out in (work / "out", work / "retry" / "out"):
        stdout = stdout_of(out, uid)
        if stdout is None:
            continue
        errors = "".join(p.read_text(errors="replace") for p in (out / uid).glob("stderr.*"))
        if re.search(r"timestep too small|simulation\s+aborted", stdout + errors, re.I):
            continue
        measures = signl_parse(stdout, t1, t2, t3, copies)
        if measures is not None:
            return measures
    return None


def signl_extrapolated(v1, v2, rc, fref):
    """VWIN average extrapolated to rest: for an exponential approach with
    time constant rc, consecutive two-period window averages differ by C(1-q)
    and C q remains after the second one, q = exp(-2 T_ref / rc).  The
    reducer calls a flag settled when its rail is clean and this value cannot
    carry VWIN across the trip that would flip it."""
    q = math.exp(-2 / (fref * rc))
    return v2 + (v2 - v1) * q / -math.expm1(-2 / (fref * rc))


def signl_copy_state(g, c, vsup):
    return ladder_state({c + "_min": g[c + "_lock_min"], c + "_max": g[c + "_lock_max"]}, c, vsup)


def unit_status(work, uid):
    """Failure class of a unit whose measures did not load, read from the
    primary output first: aborted | incomplete | missing."""
    for out in (work / "out", work / "retry" / "out"):
        stdout = stdout_of(out, uid)
        if stdout is None:
            continue
        errors = "".join(p.read_text(errors="replace") for p in (out / uid).glob("stderr.*"))
        if re.search(r"timestep too small|simulation\s+aborted", stdout + errors, re.I):
            return "aborted"
        return "incomplete"
    return "missing"


# ---------------------------------------------------------------- delay ----
def delay_deck(corner, netlist_text, pdkv=PDKV_BATCH):
    """Row-16 delay floors of the committed cell at one PVT/supply point: the
    bare rising delay of the isolated delaywin_hv (ideal step) and the loaded
    rising ERR->ERRD delay with XNW connected, driven by one PFD-style UP/DN
    pair (UP leads by 14 ns, so ERR stays high past both crossings).  Nothing
    in the deck depends on f_ref: one unit serves every frequency row."""
    mos, res, cap, temp, vsup = corner
    vmid = "%r" % (vsup / 2)
    L = _header(corner, "row-16 delay floors", pdkv, issue="#303") + [netlist_text,
        "Vsub sub! 0 0", "Vdd vdd 0 dc %g" % vsup,
        "Vstep wstep 0 pulse(0 %g 10n 100p 100p 20n 1000n)" % vsup,
        "Xw wstep wout vdd 0 delaywin_hv",
        "Vup up 0 pulse(0 %g 60n 100p 100p 15n 1000n)" % vsup,
        "Vdn dn 0 pulse(0 %g 74n 100p 100p 1n 1000n)" % vsup,
        "Xd up dn lkd vdd 0 lock_detector",
        SOLVER, ".tran 20p 90n", ".control", "run",
        "meas tran t_bare trig v(wstep) val=%s rise=1 targ v(wout) val=%s rise=1" % (vmid, vmid),
        "meas tran t_loaded trig v(xd.err) val=%s rise=1 targ v(xd.errd) val=%s rise=1" % (vmid, vmid),
        "meas tran t_xor trig v(up) val=%s rise=1 targ v(xd.err) val=%s rise=1" % (vmid, vmid),
        "meas tran w_err trig v(xd.err) val=%s rise=1 targ v(xd.err) val=%s fall=1" % (vmid, vmid),
        ".endc", ".end"]
    return "\n".join(L) + "\n"


DELAY_MEASURES = {"t_bare", "t_loaded", "t_xor", "w_err"}


def delay_measures(work, uid):
    for out in (work / "out", work / "retry" / "out"):
        stdout = stdout_of(out, uid)
        if stdout is None:
            continue
        errors = "".join(p.read_text(errors="replace") for p in (out / uid).glob("stderr.*"))
        if re.search(r"timestep too small|simulation\s+aborted", stdout + errors, re.I):
            continue
        measures = parse_measures(stdout, 0, 0, set(), DELAY_MEASURES)
        if measures is not None:
            return measures
    return None


# --------------------------------------------------------------- request ----
def write_request(rdir, units, timeout_s, max_workers=None):
    """units: list of (id, deck_text).  Writes <rdir>/request/{spiceinit.txt,
    decks, request.json}; returns the request path."""
    rdir = Path(rdir) / "request"
    rdir.mkdir(parents=True, exist_ok=True)
    (rdir / "spiceinit.txt").write_text(SPICEINIT)
    decks = []
    for uid, text in units:
        (rdir / (uid + ".sp")).write_text(text)
        decks.append({"id": uid, "deck": uid + ".sp",
                      "inputs": [{"path": "spiceinit.txt", "name": ".spiceinit"}]})
    req = {"engine": "ngspice", "backend": "batch", "models": {"pdk": "ihp-sg13g2"},
           "decks": decks, "options": {"timeout_s": timeout_s, "keep_artifacts": True}}
    if max_workers:
        req["options"]["max_workers"] = max_workers
    p = rdir / "request.json"
    p.write_text(json_dumps(req))
    return p


def json_dumps(obj):
    import json
    return json.dumps(obj, indent=1) + "\n"


def stdout_of(outdir, uid):
    for p in (Path(outdir) / uid / "stdout.bin", Path(outdir) / uid / "stdout.txt"):
        if p.exists():
            return p.read_text(errors="replace")
    return None


def run_local(deck_text, work, name):
    work = Path(work)
    (work / name).write_text(deck_text)
    p = subprocess.run(["ngspice", "-b", name], cwd=str(work), capture_output=True, text=True, timeout=3600)
    (work / (name + ".out")).write_text(p.stdout)
    (work / (name + ".err")).write_text(p.stderr)
    return p.returncode, p.stdout


def rc_time_constant(corner, xrpu_l_um, xcw_side_um):
    """Use the measured XRPU and XCW at this geometry, process and temperature."""
    _, res, cap, temp, _ = corner
    devices = {
        ("R(rhigh)", "0.5u", f"{xrpu_l_um:g}u", res),
        ("C(cap_cmim)", f"{xcw_side_um:g}u", f"{xcw_side_um:g}u", cap),
    }
    values = {}
    with (HERE.parent / "corners/rc_sizing.csv").open(newline="") as fh:
        for row in csv.DictReader(fh):
            key = (row["kind"], row["geom_w"], row["geom_l"], row["corner"])
            if key in devices and row["geom_m"] == "1" and float(row["temp_c"]) == float(temp):
                values[key] = float(row["value"])
    if missing := devices - values.keys():
        raise ValueError(f"Missing measured RC data at {temp} C for {sorted(missing)}")
    return math.prod(values.values())


def ladder_tstop(fref, rc, n_rc=4):
    # Round the four-RC settling budget up, then observe two complete periods.
    return (math.ceil(n_rc * rc * fref) + 2) / fref
