#!/usr/bin/env python3
"""sg13g2-pll :: sim/sg13g2-lock-detector-ratio/testbench/run_tbr.py (issue #762)

Build / reduce the batch-fleet requests for the candidate matched-current
lock detector. Nothing here runs ngspice: submit with `run_tb303.py
stage-models <work> <pinned ihp-sg13g2>` then
`klt sim <work>/pinned-request/request.json --backend batch
--wait-for-capacity 600 -o <work>/out`.

  bal-build     <work> <netlist> [--drive ERR|WIDE]   current-balance ESTIMATE, 135 corners
  bal-reduce    <work> <out.csv>
  ladder-build  <work> <fref> <netlist> --points a:f,f d:f,f [--shard i/n] [--corners tag;...]
  ladder-reduce <raw.csv> <trips.csv> <work> [<work> ...] --delay <delay.csv>   SETTLED grades
  delay-build   <work> <netlist>
"""
import argparse
import csv
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
OLD = HERE.parents[1] / "sg13g2-lock-detector-window" / "testbench"
sys.path.insert(0, str(OLD))
import tb50_decks as d  # noqa: E402
import run_tb303 as r3  # noqa: E402

FREFS = [3.5e6, 24.4e6, 50e6]
FL = r3.FLABEL
EST_TAUS = (0.12, 0.30)          # two widths per (f_ref, state); hold current is linear in width
DUT = "lock_detector_ratio"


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
                t1 = max(T, 100e-9)
                meas.append(("i_%s_%s_%d" % (FL[fref], st, k), n, st, t1, t1 + 2 * T))
                n += 1
    L += [d.SOLVER, ".control", "tran 2n 4u",
          "meas tran vthp find v(vin) when v(so)=%g fall=1" % (v / 2),
          "meas tran vthm find v(vin) when v(so)=%g rise=1" % (v / 2),
          "set vp = $&vthp", "set vm = $&vthm"]
    for name, i, st, _, _ in meas:
        L.append("alter vh%d dc = $%s" % (i, "vp" if st == "a" else "vm"))
    tstop = max(m[4] for m in meas)
    L.append("tran 100p %r" % tstop)
    for name, i, st, t1, t2 in meas:
        L.append("meas tran %s avg i(vh%d) from=%r to=%r" % (name, i, t1, t2))
    L += [".endc", ".end"]
    return "\n".join(L) + "\n"


def emit(work, units, meta, netlist, text, timeout, max_workers=16):
    p = d.write_request(work, units, timeout, max_workers=max_workers)
    r3.write_dut(work, netlist, text)
    (Path(work) / "meta.json").write_text(json.dumps(meta) + "\n")
    print("%d decks -> %s" % (len(units), p))


def cmd_bal_build(a):
    net = Path(a.netlist).read_text()
    units, meta = [], {}
    for cor in corners():
        uid = d.tag_of(cor) + "_" + a.drive.lower()
        units.append((uid, bal_deck(cor, net, a.drive)))
        meta[uid] = dict(corner=list(cor), drive=a.drive)
    emit(a.work, units, meta, a.netlist, net, 3600)


def cmd_bal_reduce(a):
    work = Path(a.work)
    meta = json.loads((work / "meta.json").read_text())
    rows, bad = [], []
    for uid, m in sorted(meta.items()):
        txt = d.stdout_of(work / "out", uid) or ""
        g = {k: float(v) for k, v in re.findall(r"^(vth[pm]|i_\w+)\s*=\s*([-+0-9.eE]+)", txt, re.M)}
        if len(g) != 14:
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
V_UNLOCKED = 0.7            # V, discharged-side start
V_LOCKED_BELOW_VDD = 0.5    # V, charged-side start is VDD minus this
DRIFT_TOL = 2e-3            # V; VWIN window-average drift toward the flip that still counts as at rest


def start_v(start, vsup):
    """VWIN at t = 0: clear of both Schmitt trips on the unlocked / locked side (not at the rail)."""
    return V_UNLOCKED if start == "a" else vsup - V_LOCKED_BELOW_VDD


def ladder_deck(cor, frac, fref, net, start, tstop):
    v, T = cor[4], 1 / fref
    copies = STARTS[start][1]
    tau = frac * T
    L = d._header(cor, "settled ladder point, %s start" % STARTS[start][0], d.PDKV_BATCH, issue="#762")
    L += [net, "Vsub sub! 0 0", "Vdd vdd 0 dc %g" % v]
    for c in copies:
        lead, lag = (c + "_up", c + "_dn") if c[0] == "p" else (c + "_dn", c + "_up")
        L += ["V%s %s 0 pulse(0 %g %r 100p 100p %r %r)" % (lead, lead, v, T, tau + 0.5e-9, T),
              "V%s %s 0 pulse(0 %g %r 100p 100p 0.5n %r)" % (lag, lag, v, T + tau, T),
              "X%s %s_up %s_dn lk_%s vdd 0 %s" % (c, c, c, c, DUT)]
    v0 = start_v(start, v)
    L.append(".ic " + " ".join("v(x%s.vwin)=%g" % (c, v0) for c in copies))
    t1, t2, t3 = d.signl_windows(tstop, fref)
    L += [d.SOLVER, ".tran %r %r" % (T / 25, tstop), ".control",
          "save " + " ".join(["lk_%s" % c for c in copies] + ["x%s.vwin" % c for c in copies]), "run"]
    for c in copies:
        L += ["meas tran %s_vwin1 avg v(x%s.vwin) from=%r to=%r" % (c, c, t1, t2),
              "meas tran %s_vwin2 avg v(x%s.vwin) from=%r to=%r" % (c, c, t2, t3),
              "meas tran %s_lock_min min v(lk_%s) from=%r to=%r" % (c, c, t2, t3),
              "meas tran %s_lock_max max v(lk_%s) from=%r to=%r" % (c, c, t2, t3)]
    L += [".endc", ".end"]
    return "\n".join(L) + "\n"


# Test widths (fraction of T_ref) per corner and f_ref. The two outer points are placed at
# A_LO and at the estimate + MARGIN; the two inner ones at the estimate -/+ MARGIN, so that a
# settled IN/OUT pair brackets each trip and the two brackets leave a resolvable separation.
# The current-balance estimate only PLACES points; it grades nothing.
A_LO, D_HI_MAX, MARGIN = 0.118, 0.370, 0.020
RUN_S = 20e-6               # s: transient length of every first-pass point


def load_est(path):
    """(corner_tag, f_ref) -> (a, d) estimate. A corner with no estimate takes the mos_tt corner
    at the same res/cap/temperature/supply."""
    with open(path, newline="") as fh:
        est = {(r["corner_tag"], float(r["fref_hz"])): (float(r["a_frac_est"]), float(r["d_frac_est"]))
               for r in csv.DictReader(fh)}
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


def cmd_ladder_build(a):
    net = Path(a.netlist).read_text()
    fref = float(a.fref)
    units, meta = [], {}
    if a.points:                       # follow-up CSV rows: corner_tag,start,tau_frac,fref_hz,tstop_s
        todo = [(t, s, float(f), float(ts)) for t, s, f, q, ts in csv.reader(open(a.points)) if float(q) == fref]
    else:
        todo = first_pass(load_est(a.est), fref)
    cor_of = {d.tag_of(c): c for c in corners()}
    i, n = map(int, a.shard.split("/"))
    for k, (tag, start, frac, seconds) in enumerate(todo):
        if k % n != i:
            continue
        cor = cor_of[tag]
        tstop = (int(seconds * fref) + 4) / fref
        uid = "%s_%s_%s_f%05d" % (tag, FL[fref], start, round(frac * 1e5))
        units.append((uid, ladder_deck(cor, frac, fref, net, start, tstop)))
        meta[uid] = dict(corner=list(cor), fref=fref, frac=frac, start=start, tstop=tstop,
                         windows=list(d.signl_windows(tstop, fref)))
    emit(a.work, units, meta, a.netlist, net, 900, max_workers=16)


def copy_state(g, c, vsup):
    state = d.signl_copy_state(g, c, vsup)
    drift = g[c + "_vwin2"] - g[c + "_vwin1"]
    settled = (state == "IN" and drift >= -DRIFT_TOL) or (state == "OUT" and drift <= DRIFT_TOL)
    return state, int(settled)


RAW = ["unit_id", "corner_tag", "mos", "res", "cap", "temp_c", "vsup_v", "fref_hz", "tau_ns", "tau_frac",
       "sign", "start", "vwin_prev_avg_v", "vwin_final_avg_v", "lock_min_v", "lock_max_v", "state", "settled",
       "tstop_s", "unit_status"]


def collect(works):
    rows = []
    for work in map(Path, works):
        for uid, m in json.loads((work / "meta.json").read_text()).items():
            cor, fref = m["corner"], m["fref"]
            copies = STARTS[m["start"]][1]
            g = d.signl_measures(work, uid, *m["windows"], copies)
            for c in copies:
                head = [uid, d.tag_of(cor), *cor, "%.6g" % fref, "%.6g" % (m["frac"] / fref * 1e9),
                        "%.5f" % m["frac"], "pos" if c[0] == "p" else "neg", STARTS[m["start"]][0]]
                if g is None:
                    rows.append(head + ["NA"] * 4 + ["NA", 0, "%.6g" % m["tstop"], d.unit_status(work, uid)])
                    continue
                state, settled = copy_state(g, c, cor[4])
                rows.append(head + ["%.6g" % g[c + k] for k in ("_vwin1", "_vwin2", "_lock_min", "_lock_max")]
                            + [state, settled, "%.6g" % m["tstop"], "ok"])
    return rows


def grade_trips(rows, delay):
    """One row per corner x sign x f_ref against DR-015 Decision 3 (settled copies only)."""
    ix = {c: i for i, c in enumerate(RAW)}
    groups = {}
    for r in rows:
        groups.setdefault((float(r[ix["fref_hz"]]), r[ix["corner_tag"]], r[ix["sign"]]), []).append(r)
    out = []
    for (fref, tag, sign), copies in sorted(groups.items()):
        T = 1 / fref
        br, note = [], []
        for start in ("discharged", "charged"):
            mine = [r for r in copies if r[ix["start"]] == start]
            # a later, longer run of the same point supersedes an unsettled earlier one
            settled = sorted({(float(r[ix["tau_frac"]]) * T, r[ix["state"]]) for r in mine if r[ix["settled"]] == 1})
            done = {round(t / T, 5) for t, _ in settled}
            for r in mine:
                if r[ix["settled"]] != 1 and round(float(r[ix["tau_frac"]]), 5) not in done:
                    why = r[ix["unit_status"]] if r[ix["unit_status"]] != "ok" else (
                        "TOG" if r[ix["state"]] == "TOG" else "drifting")
                    note.append("%s: %s %s" % (start[0], why, r[ix["tau_frac"]]))
            lo, hi = r3.ladder_bracket(settled)
            if hi is not None and lo is not None and lo >= hi:
                note.append("%s: non-monotonic" % start)
                lo = hi = None
            br.append((lo, hi))
        (al, ah), (dl, dh) = br
        a_g = r3.band_grade(al, ah, T, *r3.BAND[:2]) if (al, ah) != (None, None) else "missing"
        d_g = r3.band_grade(dl, dh, T, *r3.BAND[2:]) if (dl, dh) != (None, None) else "missing"
        dv = delay[tag]
        floor = int(dv["floor"]) if dv["floor"] != "NA" else "NA"
        limit = max(0.25 * float(dv["t_bare_s"]), 0.25 * float(dv["t_loaded_s"]), 0.0275 * T)
        lo_sep = None if dl is None or ah is None else dl - ah
        hi_sep = None if dh is None or al is None else dh - al
        hys = 1 if lo_sep is not None and lo_sep >= limit else (
            0 if hi_sep is not None and hi_sep < limit else "unresolved")
        tog = any(r[ix["state"]] == "TOG" for r in copies)
        steady = 0 if tog else (1 if None not in (al, ah, dl, dh) else "unresolved")
        reach = 1 if ah is not None and dh is not None and max(ah, dh) <= T / 2 else (
            0 if (al or 0) >= T / 2 or (dl or 0) >= T / 2 else "unresolved")
        flags = (a_g, d_g, floor, hys, steady, reach)
        if "miss" in (a_g, d_g) or 0 in (floor, hys, steady, reach):
            verdict = "miss"
        elif "missing" in (a_g, d_g):
            verdict = "missing"
        elif any(x in ("NA", "unresolved") for x in flags):
            verdict = "unresolved"
        else:
            verdict = "pass"
        f = lambda x: "NA" if x is None else "%.4f" % (x / T)
        out.append([tag, *copies[0][2:7], "%.6g" % fref, sign, f(al), f(ah), f(dl), f(dh), a_g, d_g,
                    dv["t_bare_s"], dv["t_loaded_s"], floor, "NA" if lo_sep is None else "%.4g" % (lo_sep * 1e9),
                    "%.4g" % (limit * 1e9), hys, steady, reach, "SETTLED", verdict, "; ".join(note)])
    return out


TRIPS = ["corner_tag", "mos", "res", "cap", "temp_c", "vsup_v", "fref_hz", "sign", "a_lo_frac", "a_hi_frac",
         "d_lo_frac", "d_hi_frac", "a_grade", "d_grade", "t_bare_s", "t_loaded_s", "floor", "sep_lo_ns",
         "sep_limit_ns", "hys_ok", "steady", "reach", "method", "verdict", "note"]


def cmd_ladder_reduce(a):
    with open(a.delay, newline="") as fh:
        delay = {r["corner_tag"]: r for r in csv.DictReader(fh)}
    rows = sorted(collect(a.work), key=lambda r: (float(r[7]), r[1], r[11], float(r[9]), r[10]))
    r3.write_csv(a.raw, RAW, rows)
    trips = grade_trips(rows, delay)
    r3.write_csv(a.out, TRIPS, trips)
    print("%d copy rows: %s" % (len(rows), {s: sum(r[-1] == s for r in rows) for s in ("ok", "aborted", "incomplete", "missing")}))
    for fref in sorted({float(t[6]) for t in trips}):
        sub = [t for t in trips if float(t[6]) == fref]
        v = [t[TRIPS.index("verdict")] for t in sub]
        print("  %g Hz: %d rows pass/miss/unresolved/missing %s" % (
            fref, len(sub), "/".join(str(v.count(x)) for x in ("pass", "miss", "unresolved", "missing"))))


def cmd_delay_build(a):
    net = Path(a.netlist).read_text()
    units, meta = [], {}
    for cor in corners():
        uid = d.tag_of(cor)
        units.append((uid, d.delay_deck(cor, net.replace(DUT, "lock_detector"), pdkv=d.PDKV_BATCH)))
        meta[uid] = list(cor)
    emit(a.work, units, meta, a.netlist, net, 1800)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    p = sp.add_parser("bal-build")
    p.add_argument("work")
    p.add_argument("netlist")
    p.add_argument("--drive", default="ERR", choices=["ERR", "WIDE"])
    p.set_defaults(fn=cmd_bal_build)
    p = sp.add_parser("bal-reduce")
    p.add_argument("work")
    p.add_argument("out")
    p.set_defaults(fn=cmd_bal_reduce)
    p = sp.add_parser("ladder-build")
    p.add_argument("work")
    p.add_argument("fref")
    p.add_argument("netlist")
    p.add_argument("--est", default=None, help="bal-reduce CSV that places the first-pass points")
    p.add_argument("--points", default=None, help="follow-up CSV rows: corner_tag,start,tau_frac,fref_hz,tstop_s")
    p.add_argument("--shard", default="0/1")
    p.set_defaults(fn=cmd_ladder_build)
    p = sp.add_parser("ladder-reduce")
    p.add_argument("raw")
    p.add_argument("out")
    p.add_argument("work", nargs="+")
    p.add_argument("--delay", required=True)
    p.set_defaults(fn=cmd_ladder_reduce)
    p = sp.add_parser("delay-build")
    p.add_argument("work")
    p.add_argument("netlist")
    p.set_defaults(fn=cmd_delay_build)
    args = ap.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
