#!/usr/bin/env python3
"""sg13g2-pll :: sim/sg13g2-lock-detector-ratio/testbench/run_tbr.py (issue #762)

Build / reduce the batch-fleet requests for the candidate matched-current
lock detector. Nothing here runs ngspice: submit with `run_tb303.py
stage-models <work> <pinned ihp-sg13g2>` then
`klt sim <work>/pinned-request/request.json --backend batch
--wait-for-capacity 600 -o <work>/out`.

  bal-build     <work> <netlist> [--drive ERR|WIDE]   current-balance ESTIMATE, 135 corners
  bal-reduce    <work> <out.csv>
  ladder-build  <work> <fref> <netlist> (--est CSV | --points CSV) [--shard i/n]
  ladder-reduce <raw.csv> <trips.csv> <work> [<work> ...] --delay <delay.csv>   SETTLED grades
  imax-build    <work> <netlist>                 DC maximum XMSA current, 135 corners
  imax-reduce   <work> <out.csv>
  drive-reduce  <out.csv> <work> [<work> ...]    ERR duty of PFD-driven decks
  delay-build   <work> <netlist>
  delay-reduce  <work> <delay.csv>
  replay        <raw.csv> <trips.csv> [--delay <delay.csv>] [--freq ...]
"""
import argparse
import csv
import hashlib
import json
import math
import re
import sys
from collections import defaultdict
from itertools import product
from pathlib import Path

HERE = Path(__file__).resolve().parent
OLD = HERE.parents[1] / "sg13g2-lock-detector-window" / "testbench"
sys.path.insert(0, str(OLD))
import tb50_decks as d  # noqa: E402
import run_tb303 as r3  # noqa: E402

FREFS = [3.5e6, 24.4e6, 50e6]
FL = r3.FLABEL
EST_TAUS = (0.12, 0.30)          # two widths per (f_ref, state); hold current is linear in width
BAL_STEP = 100e-12               # s: transient step of the balance decks
DUT = "lock_detector_ratio"
SNAPSHOT = HERE.parent / "netlist-snapshots" / "lock_detector_ratio.spice"


def corners():
    return d.corners("consumer135")


def variants(net, drive):
    """-> netlist with two extra copies of the top cell, hysteresis leg forced
    off (assertion state, LOCK high) and on (release state, LOCK low)."""
    top = net[net.index(".subckt %s " % DUT):]
    top = top[:top.index(".ends") + 5]
    if drive == "WIDE":
        top = top.replace("XIE ERR ERRB", "XIE WIDE ERRB").replace("XMSA VWIN ERR ", "XMSA VWIN WIDE ")
    out = net
    for suffix, gate in (("_a", "VDD"), ("_r", "VSS")):
        out += "\n" + top.replace(DUT, DUT + suffix, 1).replace("XMPS VWIN LOCK ", "XMPS VWIN %s " % gate) + "\n"
    return out


def bal_window(fref):
    """The two-period averaging interval of the hold current at f_ref."""
    t1 = max(1 / fref, 100e-9)
    return t1, t1 + 2 / fref


def bal_measures(work, uid):
    """-> readings of the first attempt that neither aborted nor mis-measured, else None.
    Every current must be reported over its full two-period interval."""
    for stdout, aborted in d.transient_attempts(work, uid):
        if aborted:
            continue
        g = {}
        for fref in FREFS:
            names = {"i_%s_%s_%d" % (FL[fref].lower(), st, k) for st in "ar" for k in (0, 1)}
            got = d.parse_measures(stdout, *bal_window(fref), names, set(), end_overshoot=BAL_STEP)
            if got is None:
                break
            g.update(got)
        else:
            for name in ("vthp", "vthm"):
                found = re.findall(r"^%s\s*=\s*([-+0-9.eE]+)" % name, stdout, re.M)
                if len(found) == 1:
                    g[name] = float(found[0])
            if len(g) == 14:
                return g
    return None


def bal_deck(cor, net, drive):
    v = cor[4]
    L = d._header(cor, "current-balance estimate (%s drive)" % drive, d.PDKV_BATCH, issue="#762")
    L += [variants(net, drive), "Vsub sub! 0 0", "Vdd vdd 0 dc %g" % v,
          "Vin vin 0 pwl(0 0 2u %g 4u 0)" % v, "Xs vin so vdd 0 schmitt_narrow_hv"]
    n, meas = 0, []
    for fref in FREFS:
        T = 1 / fref
        for st in ("a", "r"):
            for k, f in enumerate(EST_TAUS):
                tau = f * T
                L += ["Vu%d u%d 0 pulse(0 %g 20n 100p 100p %r %r)" % (n, n, v, tau + 0.5e-9, T),
                      "Vd%d d%d 0 pulse(0 %g %r 100p 100p 0.5n %r)" % (n, n, v, 20e-9 + tau, T),
                      "X%d u%d d%d lk%d vdd 0 %s_%s" % (n, n, n, n, DUT, st),
                      "Vh%d x%d.vwin 0 dc 1.5" % (n, n)]
                meas.append(("i_%s_%s_%d" % (FL[fref], st, k), n, st, *bal_window(fref)))
                n += 1
    L += [d.SOLVER, ".control", "tran 2n 4u",
          "meas tran vthp find v(vin) when v(so)=%g fall=1" % (v / 2),
          "meas tran vthm find v(vin) when v(so)=%g rise=1" % (v / 2),
          "set vp = $&vthp", "set vm = $&vthm"]
    for name, i, st, _, _ in meas:
        L.append("alter vh%d dc = $%s" % (i, "vp" if st == "a" else "vm"))
    tstop = max(m[4] for m in meas)
    L.append("tran %r %r" % (BAL_STEP, tstop))
    for name, i, st, t1, t2 in meas:
        L.append("meas tran %s avg i(vh%d) from=%r to=%r" % (name, i, t1, t2))
    L += [".endc", ".end"]
    return "\n".join(L) + "\n"


TOKEN = "deck_sha256="


def stamp(deck):
    """Make the deck print its own digest, so a result names the deck that ran."""
    head, sep, tail = deck.partition("\n.control\n")
    if not sep:
        raise ValueError("deck has no .control block")
    return "%s%secho %s%s\n%s" % (head, sep, TOKEN, hashlib.sha256(deck.encode()).hexdigest(), tail)


def request_stamp(work, uid):
    deck = (Path(work) / "request" / (uid + ".sp")).read_text()
    found = re.findall("^echo %s([0-9a-f]{64})\n" % TOKEN, deck, re.M)
    plain = re.sub("^echo %s[0-9a-f]{64}\n" % TOKEN, "", deck, flags=re.M)
    if found != [hashlib.sha256(plain.encode()).hexdigest()]:
        raise ValueError("%s: request deck carries no valid digest" % uid)
    return TOKEN + found[0]


def verify_results(work, uids):
    """Every saved output, primary or retry, must come from the deck now in request/."""
    work = Path(work)
    for uid in uids:
        expected = request_stamp(work, uid)
        for out in (work / "out", work / "retry" / "out"):
            stdout = d.stdout_of(out, uid)
            if stdout is not None and expected not in stdout.split():
                raise ValueError("%s: saved output in %s was not produced by the request deck" % (uid, out))


def emit(work, units, meta, netlist, text, timeout, max_workers=16, outputs=()):
    old = [n for n in ("out", "retry") if (Path(work) / n).exists()]
    if old:
        raise ValueError("%s holds earlier results (%s); build into a new directory" % (work, ", ".join(old)))
    units = [(uid, stamp(deck)) for uid, deck in units]
    p = d.write_request(work, units, timeout, max_workers=max_workers)
    if outputs:
        request = json.loads(p.read_text())
        for unit in request["decks"]:
            unit["outputs"] = list(outputs)
        p.write_text(d.json_dumps(request))
    r3.write_dut(work, netlist, text)
    (Path(work) / "meta.json").write_text(json.dumps(meta) + "\n")
    print("%d decks -> %s" % (len(units), p))


def cmd_bal_build(a):
    net = Path(a.netlist).read_text()
    units, meta = [], {}
    for cor in corners():
        if a.only and d.tag_of(cor) not in a.only:
            continue
        uid = d.tag_of(cor) + "_" + a.drive.lower()
        deck = bal_deck(cor, net, a.drive)
        if a.trtol is not None:
            deck = deck.replace(d.SOLVER, "%s trtol=%g" % (d.SOLVER, a.trtol))
        units.append((uid, deck))
        meta[uid] = dict(corner=list(cor), drive=a.drive)
    emit(a.work, units, meta, a.netlist, net, 3600)


def cmd_bal_reduce(a):
    work = Path(a.work)
    meta = json.loads((work / "meta.json").read_text())
    rows, bad = [], []
    for uid, m in sorted(meta.items()):
        verify_results(work, [uid])
        g = bal_measures(work, uid)
        if g is None:
            bad.append(uid)
            continue
        cor = m["corner"]
        for fref in FREFS:
            fr = {}
            for st in ("a", "r"):
                i0, i1 = (g["i_%s_%s_%d" % (FL[fref].lower(), st, k)] for k in (0, 1))
                fr[st] = EST_TAUS[0] + (EST_TAUS[1] - EST_TAUS[0]) * i0 / (i0 - i1) if i0 != i1 else float("nan")
            rows.append([d.tag_of(cor), *cor, "%.6g" % fref, m["drive"], "ESTIMATE", "%.5g" % g["vthp"],
                         "%.5g" % g["vthm"], "%.4f" % fr["a"], "%.4f" % fr["r"]])
    r3.write_csv(a.out, ["corner_tag", "mos", "res", "cap", "temp_c", "vsup_v", "fref_hz", "drive", "method",
                         "vth_rising_v", "vth_falling_v", "a_frac_est", "d_frac_est"], rows)
    print("%d rows, %d corners without complete output: %s" % (len(rows), len(bad), bad[:5]))
    for fref in FREFS:
        sub = [r for r in rows if float(r[6]) == fref]
        if not sub:
            continue
        al = [float(r[11]) for r in sub]
        dl = [float(r[12]) for r in sub]
        for name, v, col in (("a", al, 11), ("d", dl, 12)):
            lo, hi = min(sub, key=lambda r: float(r[col])), max(sub, key=lambda r: float(r[col]))
            print("  %-8g %s %.4f (%s) .. %.4f (%s)" % (fref, name, min(v), lo[0], max(v), hi[0]))
        sep = [y - x for x, y in zip(al, dl)]
        print("  %-8g d-a %.4f .. %.4f" % (fref, min(sep), max(sep)))


# ------------------------------------------------------------ settled ladder
STARTS = {"a": ("discharged", ["pa", "na"]), "d": ("charged", ["pb", "nb"])}
# VWIN at t = 0. Both values are outside the narrowed Schmitt's hysteresis band at every
# corner of the committed balance estimates (falling 1.17..1.50 V, rising 1.70..2.06 V),
# so the DC operating point has one Schmitt state. RECORD-001/002 decks used 0.7 V and
# VDD - 0.5 V; the shorter travel only changes how long a point takes to settle.
V_UNLOCKED = 1.0            # V, discharged-side start
V_LOCKED = 2.2              # V, charged-side start


def start_v(start, vsup):
    """VWIN at t = 0: clear of both Schmitt trips on the unlocked / locked side."""
    return V_UNLOCKED if start == "a" else V_LOCKED


def pfd_cells():
    """The PFD export, renamed where it redefines cells of the snapshot (its sizing is kept)."""
    pfd = (HERE.parents[2] / "design/netlist/pfd.spice").read_text()
    return re.sub(r"\b(nand2_hv|inv_hv)\b", r"pfd_\1", pfd)


def point_copies(start, sign="both"):
    copies = STARTS[start][1]
    return {"both": copies, "pos": copies[:1], "neg": copies[1:]}[sign]


def ladder_id(tag, freq, start, frac, sign, inside=False):
    point = f"{tag}_{FL[freq]}_{start}_f{round(frac * 1e5):05d}" + ("_in" if inside else "")
    return point if sign == "both" else f"{point}_{sign}"


def pfd_clock(pin, vsup, period, offset, stop, pwl):
    """Same 100 ps edges and quarter-period high time in either representation."""
    source = f"V{pin} {pin} 0 "
    if not pwl:
        return [source + "pulse(0 %g %r 100p 100p %r %r)" % (vsup, period + offset, period / 4, period)]
    lines = [source + "pwl(0 0"]
    for cycle in range(1, round(stop / period) + 1):
        rise = cycle * period + offset
        fall = rise + 100e-12 + period / 4
        lines.append(f"+ {rise!r} 0 {rise + 100e-12!r} {vsup:g} {fall!r} {vsup:g} {fall + 100e-12!r} 0")
    lines[-1] += ")"
    return lines


def inside_hold(copy, start, vsup, period, v0):
    """Hold VWIN at v0 through the idle first period, with LOCK on the rail the start stands for.

    v0 lies inside the Schmitt hysteresis, where the operating point has two LOCK states, so
    .ic selects one. The hold conductance falls to exactly zero before the first PFD edge at
    T_ref; from then on the source carries no current and the DUT runs as in any other deck."""
    return ["V%s_hold %s_hold 0 pwl(0 1 %r 1 %r 0)" % (copy, copy, 0.98 * period, 0.995 * period),
            "B%s_hold x%s.vwin 0 i=100m*v(%s_hold)*(v(x%s.vwin)-%r)" % (copy, copy, copy, copy, v0),
            ".ic v(lk_%s)=%g" % (copy, vsup if start == "a" else 0)]


def ladder_deck(cor, frac, fref, net, start, tstop, stim="ideal", v0=None, trace=False, pwl=False, sign="both",
                inside=False):
    if (trace or pwl) and stim != "pfd":
        raise ValueError("clock tracing or PWL stimulus requires PFD drive")
    if inside and v0 is None:
        raise ValueError("an inside start needs its VWIN")
    v, T = cor[4], 1 / fref
    copies = point_copies(start, sign)
    tau = frac * T
    L = d._header(cor, "settled ladder point, %s start" % STARTS[start][0], d.PDKV_BATCH, issue="#762")
    L += [net, "Vsub sub! 0 0", "Vdd vdd 0 dc %g" % v]
    if stim == "pfd":
        L.append(pfd_cells())
    for c in copies:
        lead, lag = (c + "_up", c + "_dn") if c[0] == "p" else (c + "_dn", c + "_up")
        if stim == "pfd":
            # pos: REF leads FB by tau; neg: FB leads REF. The PFD makes UP/DN.
            first, second = (c + "_ref", c + "_fb") if c[0] == "p" else (c + "_fb", c + "_ref")
            L += pfd_clock(first, v, T, 0., tstop, pwl)
            L += pfd_clock(second, v, T, tau, tstop, pwl)
            L += ["Xp%s %s_ref %s_fb %s_up %s_dn vdd 0 pfd" % (c, c, c, c, c),
                  ".ic v(%s_up)=0 v(%s_dn)=0" % (c, c),
                  "X%s %s_up %s_dn lk_%s vdd 0 %s" % (c, c, c, c, DUT)]
            continue
        L += ["V%s %s 0 pulse(0 %g %r 100p 100p %r %r)" % (lead, lead, v, T, tau + 0.5e-9, T),
              "V%s %s 0 pulse(0 %g %r 100p 100p 0.5n %r)" % (lag, lag, v, T + tau, T),
              "X%s %s_up %s_dn lk_%s vdd 0 %s" % (c, c, c, c, DUT)]
    v0 = start_v(start, v) if v0 is None else v0
    L.append(".ic " + " ".join("v(x%s.vwin)=%g" % (c, v0) for c in copies))
    if inside:
        for c in copies:
            L += inside_hold(c, start, v, T, v0)
    t1, t2, t3 = d.signl_windows(tstop, fref)
    L += [d.SOLVER, ".tran %r %r" % (T / 25, tstop), ".control",
          "save " + " ".join(["lk_%s" % c for c in copies] + ["x%s.vwin" % c for c in copies]
                   + (["x%s.err" % c for c in copies] if stim == "pfd" else [])
                   + ([f"{c}_{pin}" for c in copies for pin in ("up", "dn")] if trace else [])), "run"]
    for c in copies:
        L += ["meas tran %s_vwin1 avg v(x%s.vwin) from=%r to=%r" % (c, c, t1, t2),
              "meas tran %s_vwin2 avg v(x%s.vwin) from=%r to=%r" % (c, c, t2, t3),
              "meas tran %s_lock_min min v(lk_%s) from=%r to=%r" % (c, c, t2, t3),
              "meas tran %s_lock_max max v(lk_%s) from=%r to=%r" % (c, c, t2, t3)]
        if stim == "pfd":
            L.append("meas tran %s_err avg v(x%s.err) from=%r to=%r" % (c, c, t1, t3))
    if trace:
        vectors = []
        for c in copies:
            lead, lag = ("up", "dn") if c[0] == "p" else ("dn", "up")
            L.append(f"let {c}_drive = (v({c}_{lead}) - v({c}_{lag})) / {v}")
            vectors.extend([f"v(x{c}.err)", f"{c}_drive", f"v(x{c}.vwin)", f"v(lk_{c})"])
        L += ["set wr_singlescale", "set wr_vecnames", "set numdgt=14",
              "wrdata trace.tsv " + " ".join(vectors),
              f"if time[length(time)-1] < {tstop * (1 - 1e-10)!r}", "quit 1", "end", "quit 0"]
    L += [".endc", ".end"]
    return "\n".join(L) + "\n"


# Test widths (fraction of T_ref) per corner and f_ref. The two outer points are placed at
# A_LO and at the estimate + MARGIN; the two inner ones at the estimate -/+ MARGIN, so that a
# settled IN/OUT pair brackets each trip and the two brackets leave a resolvable separation.
# The current-balance estimate only PLACES points; it grades nothing.
A_LO, D_HI_MAX, MARGIN = 0.118, 0.370, 0.020
RUN_S = 20e-6               # s: transient length of every first-pass point


def load_est(*paths):
    """(corner_tag, f_ref) -> (a, d) estimate. A corner with no estimate takes the mos_tt corner
    at the same res/cap/temperature/supply."""
    est = {}
    for path in paths:
        with open(path, newline="") as fh:
            est.update({(r["corner_tag"], float(r["fref_hz"])): (float(r["a_frac_est"]), float(r["d_frac_est"]))
                        for r in csv.DictReader(fh)})
    for cor in corners():
        for fref in FREFS:
            key = (d.tag_of(cor), fref)
            if key not in est:
                est[key] = est[(d.tag_of(("mos_tt", *cor[1:])), fref)]
    return est


def first_pass(est, fref):
    out = []
    for cor in corners():
        tag = d.tag_of(cor)
        a, dd = est[(tag, fref)]
        for start, frac in (("a", A_LO), ("a", a + MARGIN), ("d", dd - MARGIN), ("d", min(dd + MARGIN, D_HI_MAX))):
            out.append((tag, start, round(frac, 4), RUN_S))
    return out


def near_points(est, fref, offsets, seconds):
    """Widths at the estimate plus each offset, both starts, all 135 corners."""
    return [(d.tag_of(cor), start, round(est[(d.tag_of(cor), fref)][start == "d"] + off, 4), "%g" % fref, seconds)
            for cor in corners() for start in ("a", "d") for off in offsets]


def cmd_points(a):
    est = load_est(*a.est)
    rows = near_points(est, a.fref, a.offsets, a.seconds)
    with open(a.out, "w", newline="") as fh:
        csv.writer(fh, lineterminator="\n").writerows(rows)
    print("%d points" % len(rows))


def cmd_ladder_build(a):
    net = Path(a.netlist).read_text()
    fref = float(a.fref)
    units, meta = [], {}
    inside = {}     # point -> [(sign, VWIN start or None for the ladder's own)]
    if getattr(a, "inside_points", None):
        if a.stim != "pfd" or not a.trace:
            raise ValueError("inside starts qualify a trip only as traced PFD decks")
        with open(a.inside_points, newline="") as fh:
            for r in csv.DictReader(fh):
                if float(r["fref_hz"]) == fref:
                    key = r["corner_tag"], r["start"], float(r["tau_frac"]), float(r["tstop_s"])
                    inside.setdefault(key, []).append(
                        (r["sign"], None if r["v0_v"] == "NA" else float(r["v0_v"])))
        todo = list(inside)
    elif a.points:
        with open(a.points, newline="") as fh:
            todo = [(t, s, float(f), float(ts)) for t, s, f, q, ts in csv.reader(fh) if float(q) == fref]
    else:
        todo = first_pass(load_est(a.est), fref)
    cor_of = {d.tag_of(c): c for c in corners()}
    i, n = map(int, a.shard.split("/"))
    if n < 1 or not 0 <= i < n:
        raise ValueError("expected --shard i/n with 0 <= i < n")
    group = {tag: index for index, tag in enumerate(dict.fromkeys(row[0] for row in todo))}
    for k, (tag, start, frac, seconds) in enumerate(todo):
        shard_key = group[tag] if a.shard_by_corner else k
        if shard_key % n != i:
            continue
        cor = cor_of[tag]
        tstop = (int(seconds * fref) + 4) / fref
        # RECORD-001/002 decks started at 0.7 V and VDD - 0.5 V
        v0 = (0.7 if start == "a" else round(cor[4] - 0.5, 3)) if a.legacy_starts else None
        signs = inside.get((tag, start, frac, seconds)) or [
            (sign, v0) for sign in (("pos", "neg") if a.split_signs else ("both",))]
        for sign, v0 in signs:
            held = bool(inside) and v0 is not None
            uid = ladder_id(tag, fref, start, frac, sign, held)
            if uid in meta:
                raise ValueError("duplicate point in one request: " + uid)
            deck = ladder_deck(cor, frac, fref, net, start, tstop, a.stim, v0, trace=a.trace, pwl=a.pwl, sign=sign,
                               inside=held)
            if a.trtol is not None:
                deck = deck.replace(d.SOLVER, "%s trtol=%g" % (d.SOLVER, a.trtol))
            if a.gear:
                deck = deck.replace(d.SOLVER, d.SOLVER + " method=gear maxord=2")
            units.append((uid, deck))
            meta[uid] = dict(corner=list(cor), fref=fref, frac=frac, start=start, tstop=tstop, stim=a.stim,
                             windows=list(d.signl_windows(tstop, fref)))
            if sign != "both":
                meta[uid]["sign"] = sign
            if held:
                meta[uid]["inside_v0"] = v0
    emit(a.work, units, meta, a.netlist, net, a.timeout, max_workers=16,
         outputs=("trace.tsv",) if a.trace else ())


# ------------------------------------------------------------ settling rule
# Under a constant error duty, VWIN relaxes monotonically to one equilibrium (the net
# current falls as VWIN rises). A copy with a clean LOCK rail is settled when it cannot
# later cross the Schmitt threshold that would flip it:
#   (a) VWIN is moving away from that threshold by more than the print resolution, or
#   (b) the furthest it can still travel, max(|drift|, DRIFT_RES) * TAU_MAX / (2 T_ref),
#       plus the ripple and a guard, is less than its distance to the threshold.
# Constants come from the circuit and one relaxation probe (RECORD-003), not from grades.
DRIFT_RES = 1e-4        # V: smallest window-to-window change taken as real
TAU_MAX = 40e-6         # s: upper bound on the VWIN relaxation time constant (probe: 14 us)
# A: XMSA current at each corner with ERR high and VWIN clamped at VDD, the highest VWIN
# can reach and so the largest discharge current (imax-build / imax-reduce).
IMAX = HERE.parent / "corners" / "discharge_imax.csv"
# Observed ERR duty of saved PFD observations that were checked; see drive_ok.
DRIVE_CHECK = HERE.parent / "corners" / "pfd_drive_check.csv"
DUTY_TOL = 0.05         # of T_ref: a flipped PFD gives 1 - frac, at least 0.26 away
# F: lower bound on XCW (45u x 45u x 2). The modeled minimum is 5.4806 pF, at cap_bcs -40 C; the
# nominal 6 pF understates the ripple there. Other loading on VWIN only adds capacitance.
C_WIN_MIN = 5.48e-12
GUARD = 0.05            # V
ESTIMATES = [HERE.parent / "corners" / n
             for n in ("balance_estimate_err_partial.csv", "balance_estimate_err_remaining.csv",
                       "balance_estimate_err_retry3.csv")]
RULES = ("bounded", "drift-sign")


def load_thresholds(paths=ESTIMATES):
    """corner tag -> (rising, falling) Schmitt input thresholds measured by the balance decks.
    A corner with no measurement takes the mos_tt corner at the same res/cap/temperature/supply."""
    vth = {}
    for path in paths:
        with open(path, newline="") as fh:
            vth.update({r["corner_tag"]: (float(r["vth_rising_v"]), float(r["vth_falling_v"]))
                        for r in csv.DictReader(fh)})
    for cor in corners():
        vth.setdefault(d.tag_of(cor), vth.get(d.tag_of(("mos_tt", *cor[1:]))))
    return vth


def load_imax(path=IMAX):
    """corner tag -> maximum discharge current in A. Every corner is measured: no borrowing."""
    with open(path, newline="") as fh:
        return {r["corner_tag"]: float(r["i_max_a"]) for r in csv.DictReader(fh)}


def load_drive(path=DRIVE_CHECK):
    """(unit_id, sign) -> observed ERR duty."""
    with open(path, newline="") as fh:
        return {(r["unit_id"], r["sign"]): float(r["err_duty"]) for r in csv.DictReader(fh)}


def drive_ok(duty, frac):
    """Did the PFD deliver the requested width? A cycle slip leaves the complementary pulse."""
    return abs(duty - frac) <= DUTY_TOL


def copy_state(g, c, vsup, vth=None, frac=None, fref=None, rule="bounded", i_max=None):
    """-> (IN | OUT | TOG, settled). rule "drift-sign" is the one RECORD-001/002 were graded by."""
    state = d.signl_copy_state(g, c, vsup)
    v2 = g[c + "_vwin2"]
    drift = v2 - g[c + "_vwin1"]
    if state not in ("IN", "OUT"):
        return state, 0
    # IN (LOCK low) holds VWIN high and flips when it falls to the lower threshold; OUT the reverse.
    away = drift if state == "IN" else -drift
    if rule == "drift-sign":
        return state, int(away > 0)
    if away > DRIFT_RES:
        return state, 1
    margin = v2 - vth[1] if state == "IN" else vth[0] - v2
    travel = max(abs(drift), DRIFT_RES) * TAU_MAX * fref / 2
    ripple = i_max * (frac / fref) / C_WIN_MIN
    return state, int(margin > travel + ripple + GUARD)


RAW = ["unit_id", "corner_tag", "mos", "res", "cap", "temp_c", "vsup_v", "fref_hz", "tau_ns", "tau_frac",
       "sign", "start", "vwin_prev_avg_v", "vwin_final_avg_v", "lock_min_v", "lock_max_v", "state", "settled",
       "tstop_s", "unit_status", "stim"]


def err_duty(stdout, c, vsup):
    """ERR duty (fraction of VDD) that one saved output reports for copy c, else None."""
    found = re.findall(rf"^{c}_err\s*=\s*([-+0-9.eE]+)", stdout, re.MULTILINE)
    return float(found[0]) / vsup if len(found) == 1 else None


def collect(works, rule="bounded"):
    """-> [(RAW row, ERR duty)]. Both parts of a pair come from a single read of one
    attempt. A duty that attempt did not report is None: no other run may supply it."""
    observed, vth, imax = [], load_thresholds(), load_imax()
    for work in map(Path, works):
        meta = json.loads((work / "meta.json").read_text())
        verify_results(work, meta)
        for uid, m in meta.items():
            cor, fref = m["corner"], m["fref"]
            copies = point_copies(m["start"], m.get("sign", "both"))
            stdout, g = d.signl_attempt(work, uid, *m["windows"], copies)
            for c in copies:
                head = [uid, d.tag_of(cor), *cor, "%.6g" % fref, "%.6g" % (m["frac"] / fref * 1e9),
                        "%.5f" % m["frac"], "pos" if c[0] == "p" else "neg", STARTS[m["start"]][0]]
                if g is None:
                    observed.append((head + ["NA"] * 4 + ["NA", 0, "%.6g" % m["tstop"], d.unit_status(work, uid),
                                                          m["stim"]], None))
                    continue
                state, settled = copy_state(g, c, cor[4], vth[d.tag_of(cor)], m["frac"], fref, rule, imax[d.tag_of(cor)])
                observed.append((head + [repr(g[c + k]) for k in ("_vwin1", "_vwin2", "_lock_min", "_lock_max")]
                                 + [state, settled, "%.6g" % m["tstop"], "ok", m["stim"]],
                                 err_duty(stdout, c, cor[4])))
    return observed


def select_points(samples, note, history, repeated_tog_is_chatter=True):
    """Select the longest valid endpoint at each width and retain demonstrated chatter.

    One rail-spanning final window looks the same for a single late crossing
    and for chatter. The historical tables infer chatter from mixed windows
    at two durations. Sustained trajectories report witnessed switching
    directly. A longer settled run can resolve an ambiguous earlier window,
    which stays in `history`. Opposite settled rails at any durations exclude
    the width. Entries in `note` block a pass."""
    by_width = defaultdict(list)
    for sample in samples:
        by_width[float(sample["tau_frac"])].append(sample)
    selected = []
    for width, runs in sorted(by_width.items()):
        label = "%s %.5f" % (runs[0]["start"], width)
        if any(r.get("drive") == "failed" for r in runs):
            note.append("%s: PFD drive failed, excluded" % label)
            runs = [r for r in runs if r.get("drive") != "failed"]
            if not runs:
                continue
        # A trace with two observed rail changes under verified constant drive
        # establishes chatter even if its last window happens to be clean.
        if any(r["unit_status"] == "ok" and r["state"] == "CHATTER" for r in runs):
            note.append("%s: repeated LOCK switching" % label)
            selected.append((width, "TOG"))
            continue
        valid = [r for r in runs if r["unit_status"] == "ok" and r["state"] in ("IN", "OUT", "TOG")]
        if not valid:
            note.append("%s: %s" % (label, runs[-1]["unit_status"]))
            continue
        longest = max(float(r["tstop_s"]) for r in valid)
        latest = [r for r in valid if float(r["tstop_s"]) == longest]
        states = {r["state"] for r in latest}
        mixed_runs = {float(r["tstop_s"]) for r in valid if r["state"] == "TOG"}
        chatter = repeated_tog_is_chatter and "TOG" in states and len(mixed_runs) > 1
        settled_rails = {r["state"] for r in valid if int(r["settled"])} - {"TOG"}
        if len(settled_rails) > 1:
            note.append("%s: conflicting states (settled IN and OUT, excluded)" % label)
        elif len({r["state"] for r in valid} - {"TOG"}) > 1:
            note.append("%s: conflicting states" % label)
        if len({(r["state"], int(r["settled"])) for r in latest}) > 1:
            note.append("%s: conflicting repeats at equal duration" % label)
            if chatter:
                selected.append((width, "TOG"))
            elif "TOG" in states and not repeated_tog_is_chatter:
                selected.append((width, "ambiguous"))
            continue
        r = latest[0]
        if r["state"] == "TOG":
            if chatter:
                note.append("%s: TOG" % label)
                selected.append((width, "TOG"))
            elif repeated_tog_is_chatter:
                note.append("%s: TOG in one window, needs a longer run" % label)
            else:
                note.append("%s: ambiguous LOCK history" % label)
                selected.append((width, "ambiguous"))
            continue
        if not int(r["settled"]):
            note.append("%s: drifting" % label)
            continue
        if len(settled_rails) > 1:
            continue
        if mixed_runs:
            history.append("%s: earlier TOG resolved by a longer run" % label)
        selected.append((width, r["state"]))
    return selected


def delay_limit(dv, period):
    """A failed pulse-width check or either absent crossing invalidates separation."""
    if dv.get("floor") not in ("0", "1", 0, 1) or dv.get("unit_status", "ok") != "ok":
        return "NA", None
    try:
        times = (float(dv["t_bare_s"]), float(dv["t_loaded_s"]))
    except (KeyError, ValueError, TypeError):
        return "NA", None
    if not all(math.isfinite(t) and t > 0 for t in times):
        return "NA", None
    return int(dv["floor"]), max(0.25 * max(times), 0.0275 * period)


MAX_BRACKET = 0.01      # of T_ref: widest bracket that may count as a pass


def grade_trips(rows, delay, freqs=None, max_bracket=MAX_BRACKET, drive=None, digits=4,
                repeated_tog_is_chatter=True):
    """Grade the consumer grid, including both signs of absent corners.

    drive holds the ERR duty of each row in order, None where it was not reported.
    Without drive the PFD check is skipped."""
    grid = {d.tag_of(c): c for c in corners()}
    groups = defaultdict(list)
    for row, duty in zip(rows, [None] * len(rows) if drive is None else drive, strict=True):
        r = dict(zip(RAW, row))
        tag, sign = r["corner_tag"], r["sign"]
        if drive is not None and r["stim"] == "pfd" and r["unit_status"] == "ok":
            r["drive"] = "unchecked" if duty is None else (
                "ok" if drive_ok(duty, float(r["tau_frac"])) else "failed")
        if tag not in grid or sign not in ("pos", "neg"):
            raise ValueError("unexpected corner/sign: %s/%s" % (tag, sign))
        groups[float(r["fref_hz"]), tag, sign].append(r)
    observed = {key[0] for key in groups}
    requested = set(freqs) if freqs is not None else observed
    if not requested:
        raise ValueError("no observations: specify the expected frequencies with --freq")
    if observed - requested:
        raise ValueError("observed frequencies outside requested grid")
    out = []
    for fref, tag, sign in product(sorted(requested), sorted(grid), ("neg", "pos")):
        copies = groups[fref, tag, sign]
        T = 1 / fref
        br, note, history = [], [], []
        tog = ambiguous = False
        # Only PFD-driven observations qualify; ideal pulses are a screen.
        pfd = [r for r in copies if r["stim"] == "pfd"]
        if pfd:
            if len(pfd) < len(copies):
                history.append("ideal-pulse screen rows set aside")
            copies = pfd
        for start in ("discharged", "charged"):
            mine = [r for r in copies if r["start"] == start]
            if not mine:
                note.append("%s: missing" % start)
            points = select_points(mine, note, history, repeated_tog_is_chatter)
            tog |= any(state == "TOG" for _, state in points)
            ambiguous |= any(state == "ambiguous" for _, state in points)
            settled = [(frac * T, state) for frac, state in points if state in ("IN", "OUT")]
            lo, hi = r3.ladder_bracket(settled)
            if hi is not None and lo is not None and lo >= hi:
                note.append("%s: non-monotonic" % start)
                lo = hi = None
            br.append((lo, hi))
        (al, ah), (dl, dh) = br
        a_g = r3.band_grade(al, ah, T, *r3.BAND[:2]) if (al, ah) != (None, None) else "missing"
        d_g = r3.band_grade(dl, dh, T, *r3.BAND[2:]) if (dl, dh) != (None, None) else "missing"
        # ladder_bracket uses zero as a physical bound in the absence of an IN point.
        # A steady-flag grade needs actual observations on both sides of each trip.
        four_edges = al and dl and ah is not None and dh is not None
        steady = 0 if tog else (1 if four_edges and not ambiguous else "unresolved")
        dv = delay.get(tag, {})
        bare, loaded = (dv.get(k, "NA") for k in ("t_bare_s", "t_loaded_s"))
        floor, limit = delay_limit(dv, T)
        lo_sep = None if dl is None or ah is None else dl - ah
        hi_sep = None if dh is None or al is None else dh - al
        if limit is not None:
            hys = 1 if lo_sep is not None and lo_sep >= limit else (
                0 if hi_sep is not None and hi_sep < limit else "unresolved")
        else:
            note.append("candidate delay unavailable")
            hys = "NA"
        reach = 1 if ah is not None and dh is not None and max(ah, dh) <= T / 2 else (
            0 if (al or 0) >= T / 2 or (dl or 0) >= T / 2 else "unresolved")
        flags = (a_g, d_g, floor, hys, steady, reach)
        # widths are recorded to 5 decimals of T_ref: compare at that precision
        if max_bracket is not None and any(lo is not None and hi is not None and round((hi - lo) / T, 5) > max_bracket
                                           for lo, hi in br):
            note.append("bracket wider than %g T" % max_bracket)
        if "miss" in (a_g, d_g) or 0 in (floor, hys, steady, reach):
            verdict = "miss"
        elif "missing" in (a_g, d_g):
            verdict = "missing"
        elif note or any(x in ("NA", "unresolved") for x in flags):
            verdict = "unresolved"
        else:
            verdict = "pass"
        if any(r.get("drive") == "unchecked" for r in pfd):
            history.append("PFD drive unchecked")
            if verdict in ("pass", "miss"):
                verdict = "unresolved"
        if copies and not pfd:
            history.append("ideal-pulse screen, PFD confirmation outstanding")
            if floor != 0 and verdict in ("pass", "miss"):
                verdict = "unresolved"
        f = lambda x: "NA" if x is None else "%.*f" % (digits, x / T)
        out.append([tag, *grid[tag], "%.6g" % fref, sign, f(al), f(ah), f(dl), f(dh), a_g, d_g,
                    bare, loaded, floor, "NA" if lo_sep is None else "%.4g" % (lo_sep * 1e9),
                    "NA" if limit is None else "%.4g" % (limit * 1e9), hys, steady, reach,
                    "PFD_LADDER" if pfd else "IDEAL_SCREEN" if copies else "MISSING", verdict,
                    "; ".join(note + history)])
    return out


TRIPS = ["corner_tag", "mos", "res", "cap", "temp_c", "vsup_v", "fref_hz", "sign", "a_lo_frac", "a_hi_frac",
         "d_lo_frac", "d_hi_frac", "a_grade", "d_grade", "t_bare_s", "t_loaded_s", "floor", "sep_lo_ns",
         "sep_limit_ns", "hys_ok", "steady", "reach", "method", "verdict", "note"]


NS_COLS = ["a_lo_ns", "a_hi_ns", "d_lo_ns", "d_hi_ns"]


def bracket_ns(trip):
    """The four bracket edges of a TRIPS row in ns (the table stores fractions of T_ref)."""
    row = dict(zip(TRIPS, trip))
    period_ns = 1e9 / float(row["fref_hz"])
    return ["NA" if row[k] == "NA" else "%.6g" % (float(row[k]) * period_ns)
            for k in ("a_lo_frac", "a_hi_frac", "d_lo_frac", "d_hi_frac")]


def load_delay(path, digest):
    if not path:
        return {}
    delay = {}
    with open(path, newline="") as fh:
        for dv in csv.DictReader(fh):
            if dv.get("dut_sha256") != digest:
                raise ValueError("expected delay-reduce data for " + SNAPSHOT.name)
            delay[dv["corner_tag"]] = dv
    return delay


def replay(path, rule="bounded"):
    """Revisit saved measures with the current rule, ignoring historical settled bits."""
    with open(path, newline="") as fh:
        reader = csv.DictReader(fh)
        # Files without a stim column predate the PFD-driven decks: ideal pulses.
        if reader.fieldnames not in (RAW, RAW[:-1]):
            raise ValueError("unexpected ladder columns")
        rows, vth, imax = [], load_thresholds(), load_imax()
        for sample in reader:
            if sample["unit_status"] == "ok":
                g = {"x_vwin1": float(sample["vwin_prev_avg_v"]), "x_vwin2": float(sample["vwin_final_avg_v"]),
                     "x_lock_min": float(sample["lock_min_v"]), "x_lock_max": float(sample["lock_max_v"])}
                sample["state"], sample["settled"] = copy_state(
                    g, "x", float(sample["vsup_v"]), vth[sample["corner_tag"]], float(sample["tau_frac"]),
                    float(sample["fref_hz"]), rule, imax[sample["corner_tag"]])
            sample.setdefault("stim", "ideal")
            rows.append([sample[k] for k in RAW])
    return rows


def retry_points(rows, drive):
    """Double duration for widths whose longest observation needs confirmation, sharing the signs.
    drive is the ERR duty of each row, as in grade_trips."""
    by_point = defaultdict(list)
    for row, duty in zip(rows, drive, strict=True):
        r = dict(zip(RAW, row), duty=duty)
        key = (r["corner_tag"], r["start"], r["tau_frac"], r["fref_hz"], r["stim"])
        by_point[key].append(r)
    for (tag, start, frac, ref, _), runs in sorted(by_point.items()):
        longest = max(float(r["tstop_s"]) for r in runs)
        last = [r for r in runs if float(r["tstop_s"]) == longest]
        if {r["sign"] for r in last} != {"pos", "neg"} or any(
                r["unit_status"] != "ok" or not int(r["settled"])
                or (r["duty"] is not None and not drive_ok(r["duty"], float(frac))) for r in last):
            yield tag, {"discharged": "a", "charged": "d"}[start], frac, ref, 2 * longest


def cmd_ladder_reduce(a):
    digest = hashlib.sha256(SNAPSHOT.read_bytes()).hexdigest()
    delay = load_delay(a.delay, digest)
    rule = getattr(a, "rule", "bounded")
    if a.cmd == "replay":
        rows = replay(a.raw, rule)
        for path in a.repeats:
            rows.extend(replay(path, rule))
        # Raw files carry no duty: only these historical rows use the archived check.
        archive = load_drive()
        drive = [archive.get((r[RAW.index("unit_id")], r[RAW.index("sign")])) for r in rows]
    else:
        for work in a.work:
            if json.loads((Path(work) / "dut.json").read_text())["sha256"] != digest:
                raise ValueError("ladder DUT differs from " + SNAPSHOT.name)
        observed = sorted(collect(a.work, rule),
                          key=lambda o: (float(o[0][7]), o[0][1], o[0][11], float(o[0][9]), o[0][10]))
        rows, drive = [r for r, _ in observed], [duty for _, duty in observed]
        r3.write_csv(a.raw, RAW, rows)
    if a.retry_points:
        with open(a.retry_points, "w", newline="") as fh:
            csv.writer(fh, lineterminator="\n").writerows(retry_points(rows, drive))
    if rule == "drift-sign":
        trips = grade_trips(rows, delay, a.freq, None)
    else:
        trips = grade_trips(rows, delay, a.freq, drive=drive, digits=5)
    if rule == "drift-sign":
        r3.write_csv(a.out, TRIPS, trips)
    else:
        r3.write_csv(a.out, TRIPS + NS_COLS, [t + bracket_ns(t) for t in trips])
    print("%d copy rows: %s" % (len(rows), {s: sum(r[RAW.index("unit_status")] == s for r in rows) for s in ("ok", "aborted", "incomplete", "missing")}))
    for fref in sorted({float(t[6]) for t in trips}):
        sub = [t for t in trips if float(t[6]) == fref]
        v = [t[TRIPS.index("verdict")] for t in sub]
        print("  %g Hz: %d rows pass/miss/unresolved/missing %s" % (
            fref, len(sub), "/".join(str(v.count(x)) for x in ("pass", "miss", "unresolved", "missing"))))


def drive_duties(work):
    """(unit_id, sign) -> ERR duty (fraction of VDD) for every PFD deck that measured it."""
    work = Path(work)
    meta = json.loads((work / "meta.json").read_text())
    verify_results(work, meta)
    out = {}
    for uid, m in meta.items():
        copies = point_copies(m["start"], m.get("sign", "both"))
        stdout, _ = d.signl_attempt(work, uid, *m["windows"], copies)
        if stdout is None:
            continue
        for c in copies:
            duty = err_duty(stdout, c, m["corner"][4])
            if duty is not None:
                out[uid, "pos" if c[0] == "p" else "neg"] = duty
    return out


def cmd_drive_reduce(a):
    rows = []
    for work in a.work:
        meta = json.loads((Path(work) / "meta.json").read_text())
        for (uid, sign), duty in sorted(drive_duties(work).items()):
            m = meta[uid]
            rows.append([uid, sign, "%.5f" % m["frac"], "%.4f" % duty, int(drive_ok(duty, m["frac"]))])
    r3.write_csv(a.out, ["unit_id", "sign", "tau_frac", "err_duty", "ok"], rows)
    print("%d copies, %d failed" % (len(rows), sum(not r[-1] for r in rows)))


def imax_deck(cor, net):
    """DC: ERR high, VWIN at VDD, a zero-volt sense source in XMSA's drain."""
    v = cor[4]
    old = "XMSA VWIN ERR tail"
    if net.count(old) != 1:
        raise ValueError("cannot find the discharge switch")
    L = d._header(cor, "maximum discharge current", d.PDKV_BATCH, issue="#762")
    L += [net.replace(old, "Vsns VWIN sns 0\nXMSA sns ERR tail"), "Vsub sub! 0 0", "Vdd vdd 0 dc %g" % v,
          "Vup up 0 dc %g" % v, "Vdn dn 0 dc 0", "Xd up dn lk vdd 0 " + DUT, "Vh xd.vwin 0 dc %g" % v,
          d.SOLVER, ".control", "op", "print i(v.xd.vsns)", ".endc", ".end"]
    return "\n".join(L) + "\n"


def cmd_imax_build(a):
    net = Path(a.netlist).read_text()
    units = [(d.tag_of(c), imax_deck(c, net)) for c in corners()]
    emit(a.work, units, {d.tag_of(c): list(c) for c in corners()}, a.netlist, net, 600)


def cmd_imax_reduce(a):
    work = Path(a.work)
    meta = json.loads((work / "meta.json").read_text())
    verify_results(work, meta)
    rows = []
    for uid, cor in sorted(meta.items()):
        found = re.findall(r"^i\(v\.xd\.vsns\)\s*=\s*([-+0-9.eE]+)", d.stdout_of(work / "out", uid) or "", re.M)
        if len(found) != 1 or not float(found[0]) > 0:
            raise ValueError("no current for " + uid)
        rows.append([uid, *cor, "%.6g" % float(found[0])])
    r3.write_csv(a.out, ["corner_tag", "mos", "res", "cap", "temp_c", "vsup_v", "i_max_a"], rows)
    i = [float(r[-1]) for r in rows]
    print("%d corners, %.4g .. %.4g A" % (len(rows), min(i), max(i)))


def delay_deck(cor, net):
    """DR-015 Decision 3: bare step and loaded candidate driven through the PFD."""
    vsup = cor[4]
    # The PFD exports two cells also defined in the snapshot. Keep its own sizing.
    deck = d._header(cor, "candidate row-16 rising delays", d.PDKV_BATCH, issue="#762")
    deck += [net, pfd_cells(), "Vsub sub! 0 0", "Vdd vdd 0 dc %g" % vsup,
             "Vstep wstep 0 pulse(0 %g 10n 100p 100p 20n 1000n)" % vsup,
             "Xw wstep wout vdd 0 delaywin_hv",
             "Vref ref 0 pulse(0 %g 60n 100p 100p 20n 1000n)" % vsup,
             "Vfb fb 0 pulse(0 %g 74n 100p 100p 20n 1000n)" % vsup,
             "Xp ref fb up dn vdd 0 pfd", ".ic v(up)=0 v(dn)=0",
             "Xd up dn lkd vdd 0 " + DUT, d.SOLVER, ".tran 20p 100n", ".control", "run"]
    for key, src, dst, edge in (("t_bare", "wstep", "wout", "rise"),
                                ("t_loaded", "xd.err", "xd.errd", "rise"),
                                ("t_xor", "up", "xd.err", "rise"),
                                ("w_err", "xd.err", "xd.err", "fall")):
        deck.append(f"meas tran {key} trig v({src}) val={vsup / 2} rise=1 "
                    f"targ v({dst}) val={vsup / 2} {edge}=1")
    return "\n".join(deck + [".endc", ".end", ""])


def cmd_delay_build(a):
    net = Path(a.netlist).read_text()
    units, meta = [], {}
    for cor in corners():
        uid = d.tag_of(cor)
        units.append((uid, delay_deck(cor, net)))
        meta[uid] = list(cor)
    emit(a.work, units, meta, a.netlist, net, 1800)


def cmd_delay_reduce(a):
    """Reuse the row-16 reducer and bind its results to the simulated netlist."""
    digest = json.loads((Path(a.work) / "dut.json").read_text())["sha256"]
    verify_results(a.work, json.loads((Path(a.work) / "meta.json").read_text()))
    r3.cmd_delay_reduce(argparse.Namespace(work=a.work, out=a.out, compare=None))
    with open(a.out, newline="") as fh:
        rows = list(csv.DictReader(fh))
    for row in rows:
        delta = "NA" if row["floor"] == "NA" else "%.6e" % (float(row["t_loaded_s"]) - float(row["t_bare_s"]))
        row.update(loaded_minus_bare_s=delta, dut_sha256=digest)
    with open(a.out, "w", newline="") as fh:
        writer = csv.DictWriter(fh, r3.DELAY_COLS + ["loaded_minus_bare_s", "dut_sha256"], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    p = sp.add_parser("bal-build")
    p.add_argument("work")
    p.add_argument("netlist")
    p.add_argument("--drive", default="ERR", choices=["ERR", "WIDE"])
    p.add_argument("--only", nargs="+", help="corner tags to build (retry of aborted estimates)")
    p.add_argument("--trtol", type=float, help="tighter truncation-error factor for aborted decks")
    p.set_defaults(fn=cmd_bal_build)
    p = sp.add_parser("bal-reduce")
    p.add_argument("work")
    p.add_argument("out")
    p.set_defaults(fn=cmd_bal_reduce)
    p = sp.add_parser("points")
    p.add_argument("out")
    p.add_argument("fref", type=float, choices=FREFS)
    p.add_argument("--est", nargs="+", required=True, help="bal-reduce CSVs that place the points")
    p.add_argument("--offsets", type=float, nargs="+", default=[-0.01, 0.0, 0.01])
    p.add_argument("--seconds", type=float, default=RUN_S)
    p.set_defaults(fn=cmd_points)
    p = sp.add_parser("ladder-build")
    p.add_argument("work")
    p.add_argument("fref")
    p.add_argument("netlist")
    placement = p.add_mutually_exclusive_group(required=True)
    placement.add_argument("--est", help="bal-reduce CSV that places the first-pass points")
    placement.add_argument("--points", help="follow-up CSV rows: corner_tag,start,tau_frac,fref_hz,tstop_s")
    placement.add_argument("--inside-points", help="inside_start.py CSV: one deck per row, VWIN held at v0_v "
                                                   "until the first PFD edge, or the ladder's start for NA")
    p.add_argument("--stim", default="ideal", choices=["ideal", "pfd"],
                   help="ideal UP/DN screen, or REF/FB through the PFD (required to qualify)")
    p.add_argument("--shard", default="0/1")
    p.add_argument("--timeout", type=int, default=1800, help="per-deck engine time limit in seconds")
    p.add_argument("--shard-by-corner", action="store_true",
                   help="keep all widths and both starts of each corner on the same shard")
    p.add_argument("--split-signs", action="store_true", help="simulate each phase-error sign in its own deck")
    p.add_argument("--pwl", action="store_true", help="spell out each REF/FB edge for a PFD solver retry")
    p.add_argument("--gear", action="store_true", help="use Gear integration of order at most two")
    p.add_argument("--trace", action="store_true", help="retain both native PFD trajectories in trace.tsv")
    p.add_argument("--legacy-starts", action="store_true", help="RECORD-001/002 VWIN start voltages")
    p.add_argument("--trtol", type=float, help="tighter truncation-error factor for aborted decks")
    p.set_defaults(fn=cmd_ladder_build)
    for name in ("ladder-reduce", "replay"):
        parser = sp.add_parser(name)
        parser.add_argument("raw")
        parser.add_argument("out")
        if name == "ladder-reduce":
            parser.add_argument("work", nargs="+")
        else:
            parser.add_argument("--repeats", nargs="+", default=[], help="additional ladder raw CSVs")
        parser.add_argument("--retry-points", help="write longer follow-up points for ladder-build")
        parser.add_argument("--rule", default="bounded", choices=RULES,
                            help="settling rule; drift-sign reproduces the RECORD-001/002 tables")
        parser.add_argument("--delay", help="delay-reduce CSV measured on this DUT")
        parser.add_argument("--freq", type=float, nargs="+", choices=FREFS, help="expected frequencies in Hz")
        parser.set_defaults(fn=cmd_ladder_reduce)
    p = sp.add_parser("imax-build")
    p.add_argument("work")
    p.add_argument("netlist")
    p.set_defaults(fn=cmd_imax_build)
    p = sp.add_parser("imax-reduce")
    p.add_argument("work")
    p.add_argument("out")
    p.set_defaults(fn=cmd_imax_reduce)
    p = sp.add_parser("drive-reduce")
    p.add_argument("out")
    p.add_argument("work", nargs="+")
    p.set_defaults(fn=cmd_drive_reduce)
    p = sp.add_parser("delay-build")
    p.add_argument("work")
    p.add_argument("netlist")
    p.set_defaults(fn=cmd_delay_build)
    p = sp.add_parser("delay-reduce")
    p.add_argument("work")
    p.add_argument("out")
    p.set_defaults(fn=cmd_delay_reduce)
    args = ap.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
