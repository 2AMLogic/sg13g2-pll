#!/usr/bin/env python3
"""sg13g2-pll :: sim/sg13g2-lock-detector-window/testbench/run_tb50.py (issue #302)

Build / reduce the batch-fleet deck-list requests for the 50 MHz trip-band
measurement of the SG13G2 `lock_detector` (Part of #296).  Decks come from
tb50_decks.py; nothing here runs ngspice (host policy: grids go to the fleet
through `klt sim <request> --backend batch --wait-for-capacity 600`).

  char-build    <work> <grid>                 -> <work>/request/request.json
  char-reduce   <work> <out.csv> --sizing rw,rl,xw,xl,cw,cl,xc1w,fp [--side Um]
                per-corner t_bare / t_loaded / V_TH+- / I_RPU / I_MPD / g / model
                trips at 3.5, 24.4 and 50 MHz for one sizing.  --side picks an
                XDW.XC1 square side between the grid's 36u and 40u points (the
                delay is interpolated as t = t_int + k * side^2); default is the
                grid point nearest xc1w.
  model-regrade <model.csv> <out.csv>        -> regrade the published DC columns
  balance-build <work> <char_work> <sizing> <grid>
  balance-extend <work> <balance.csv> <sizing>   -> 8.5 to 10 ns follow-up
                current-balance decks for one sizing; V_TH+- per corner are read
                from that corner's char deck at the sizing's feedback ratio.
  balance-reduce <out.csv> <work> [<work> ...]
  ladder-build  <work> <fref> <netlist> <corner:tau,tau;...> --rc xrpu_l_um,xcw_side_um
  ladder-reduce <work> <out.csv>

<work> holds meta.json (unit id -> corner) beside request/ and out/.
"""
import argparse
import bisect
import csv
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import tb50_decks as d  # noqa: E402

FREFS = [("3.5MHz", 3.5e6), ("24.4MHz", 24.4e6), ("50MHz", 50e6)]
BAND = (0.11, 0.25, 0.18, 0.37)          # DR-015 Decision 3, proposed
T_FLOOR = 2.5e-9


def interp(xv, yv, x):
    i = bisect.bisect_left(xv, x)
    if i == 0:
        return yv[0]
    if i >= len(xv):
        return yv[-1]
    f = (x - xv[i - 1]) / (xv[i] - xv[i - 1])
    return yv[i - 1] + f * (yv[i] - yv[i - 1])


def load_char(char_work):
    """-> (meta, {tag: parsed}, [tags with no complete output])"""
    char_work = Path(char_work)
    meta = json.loads((char_work / "meta.json").read_text())
    data, bad = {}, []
    for tag in meta:
        for out in (char_work / "out", char_work / "retry" / "out"):
            txt = d.stdout_of(out, tag)
            if txt is not None and d.char_complete(r := d.char_parse(txt), meta[tag][4]):
                data[tag] = r
                break
        else:
            bad.append(tag)
    return meta, data, bad


def duty(ir, im):
    # Mean integrator current is ir - duty * im. The DC deck measures
    # the isolated on-state drain current, before subtracting the pull-up.
    return ir / im


def currents_at(r, kf, kr, km):
    """Interpolate pull-up and on-state drain currents at the two Schmitt trips."""
    V, IR, IM = r["dc"]
    vp, vm = r["vthp"][kf], r["vthm"][kf]
    ir_p, im_p = interp(V, IR[kr], vp), interp(V, IM[km], vp)
    ir_m, im_m = interp(V, IR[kr], vm), interp(V, IM[km], vm)
    return ir_p, im_p, ir_m, im_m


def delays(r, side_um):
    """t_bare, t_loaded for a square XC1 of side_um (grid point or interpolated)."""
    s = "%gu" % side_um
    if s in d.XC1:
        k = d.XC1.index(s)
        return r["tbare"][k], r["tload"][k]
    lo = max(x for x in d.XC1 if float(x[:-1]) < side_um)
    hi = min(x for x in d.XC1 if float(x[:-1]) > side_um)
    a, b = float(lo[:-1]), float(hi[:-1])
    ia, ib = d.XC1.index(lo), d.XC1.index(hi)
    out = []
    for key in ("tbare", "tload"):
        ka = (r[key][ib] - r[key][ia]) / (b * b - a * a)
        out.append(r[key][ia] - ka * a * a + ka * side_um * side_um)
    return tuple(out)


def grade(tref, tb, tl, a, dd):
    """-> (floor, reach, band, hys_frac, hys_ok): row-16 delay floor; both
    trips inside |phi| <= T_ref/2 with d > a; the DR-015 proposed band;
    (d-a)/max(t) ; d-a >= max(0.25 t_bare, 0.25 t_loaded, 0.0275 T_ref)."""
    floor = tb >= T_FLOOR and tl >= T_FLOOR
    hys = (dd - a) / max(tb, tl)
    hys_ok = (dd - a) >= max(0.25 * tb, 0.25 * tl, 0.0275 * tref)
    reach = 0 <= a < dd <= tref / 2
    al, ah, dl, dh = BAND
    band = floor and reach and hys_ok and al * tref <= a <= ah * tref and dl * tref <= dd <= dh * tref
    return floor, reach, band, hys, hys_ok


def cmd_char_build(args):
    units, meta = [], {}
    for cor in d.corners(args.grid):
        tag = d.tag_of(cor)
        units.append((tag, d.char_deck(cor, pdkv=d.PDKV_BATCH)))
        meta[tag] = list(cor)
    p = d.write_request(args.work, units, 1200)
    Path(args.work).mkdir(parents=True, exist_ok=True)
    (Path(args.work) / "meta.json").write_text(json.dumps(meta, indent=1) + "\n")
    print("%d decks -> %s" % (len(units), p))


MODEL_INPUTS = ["corner_tag", "mos", "res", "cap", "temp_c", "vsup_v", "t_bare_s", "t_loaded_s",
                "vth_rising_v", "vth_falling_v", "i_rpu_at_vthp_a", "i_mpd_at_vthp_a",
                "i_rpu_at_vthm_a", "i_mpd_at_vthm_a"]
MODEL_COLUMNS = MODEL_INPUTS + ["g_assert", "g_deassert"] + ["%s_%s" % (f, q) for f in ("3p5MHz", "24p4MHz", "50MHz")
               for q in ("a_s", "d_s", "a_frac", "d_frac", "floor", "reach", "band", "hys_over_t", "hys_ok")]


def model_row(inputs):
    # Use the precision of the published DC/delay measurements so the
    # released table can be regraded independently of fleet stdout.
    tb, tl = map(float, inputs[6:8])
    irp, imp, irm, imm = map(float, inputs[10:14])
    gp, gm = duty(irp, imp), duty(irm, imm)
    row = list(inputs) + ["%.6f" % gp, "%.6f" % gm]
    for _, f in FREFS:
        tref = 1 / f
        a, dd = tl + tref * gp, tl + tref * gm
        fl, rc, bd, hy, ho = grade(tref, tb, tl, a, dd)
        row += ["%.6e" % a, "%.6e" % dd, "%.4f" % (a / tref), "%.4f" % (dd / tref),
                int(fl), int(rc), int(bd), "%.4f" % hy, int(ho)]
    return row


def write_model(rows, out):
    with open(out, "w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(MODEL_COLUMNS)
        w.writerows(rows)


def cmd_model_regrade(args):
    with open(args.model, newline="") as fh:
        rows = [model_row([r[c] for c in MODEL_INPUTS]) for r in csv.DictReader(fh)]
    write_model(rows, args.out)
    summarize(rows, MODEL_COLUMNS, None, args.out)


def cmd_char_reduce(args):
    rw, rl, xw, xl, _, _, xc1w, fp = args.sizing.split(",")
    if rw != d.RW:
        raise SystemExit(f"Unsupported XRPU width {rw}: characterization covers only {d.RW}")
    meta, data, bad = load_char(args.work)
    side = args.side if args.side else float(xc1w[:-1])
    kf, kr, km = d.FP.index(fp), d.RL.index(rl), d.XM.index((xw, xl))
    rows, missing = [], list(bad)
    for tag in sorted(meta):
        if tag not in data:
            continue
        cor = meta[tag]
        r = data[tag]
        tb, tl = delays(r, side)
        irp, imp, irm, imm = currents_at(r, kf, kr, km)
        row = [tag, cor[0], cor[1], cor[2], cor[3], cor[4], "%.6e" % tb, "%.6e" % tl,
               "%.6g" % r["vthp"][kf], "%.6g" % r["vthm"][kf], "%.6e" % irp, "%.6e" % imp,
               "%.6e" % irm, "%.6e" % imm]
        rows.append(model_row(row))
    write_model(rows, args.out)
    summarize(rows, MODEL_COLUMNS, missing, args.out)


def summarize(rows, cols, missing, out):
    ix = {c: i for i, c in enumerate(cols)}
    print("wrote %s: %d model rows" % (out, len(rows)))
    if missing:
        print("%d missing characterization outputs: %s" % (len(missing), ", ".join(sorted(missing))))
    consumer = {d.tag_of(c) for c in d.corners("consumer45")}
    subsets = [("all", lambda r: True),
               ("consumer grid", lambda r: r[ix["corner_tag"]] in consumer),
               ("3.3V/27C independent R/C", lambda r: float(r[ix["vsup_v"]]) == 3.3
                and float(r[ix["temp_c"]]) == 27)]
    for name, sel in subsets:
        sub = [r for r in rows if sel(r)]
        if not sub:
            continue
        print("  %s (%d corners): t_loaded %.3f..%.3f ns" % (
            name, len(sub), min(float(r[ix["t_loaded_s"]]) for r in sub) * 1e9,
            max(float(r[ix["t_loaded_s"]]) for r in sub) * 1e9))
        for f in ("3p5MHz", "24p4MHz", "50MHz"):
            a = [float(r[ix[f + "_a_s"]]) for r in sub]
            dd = [float(r[ix[f + "_d_s"]]) for r in sub]
            print("    %-8s a %.2f..%.2f ns  d %.2f..%.2f ns  floor %d reach %d band %d hys_ok %d combined %d (of %d)" % (
                f, min(a) * 1e9, max(a) * 1e9, min(dd) * 1e9, max(dd) * 1e9,
                sum(int(r[ix[f + "_floor"]]) for r in sub), sum(int(r[ix[f + "_reach"]]) for r in sub),
                sum(int(r[ix[f + "_band"]]) for r in sub), sum(int(r[ix[f + "_hys_ok"]]) for r in sub),
                sum(all(int(r[ix[f + suffix]]) for suffix in ("_floor", "_reach", "_hys_ok")) for r in sub), len(sub)))


def cmd_balance_build(args):
    _, data, _ = load_char(args.char_work)
    sizing = args.sizing.split(",")
    kf = d.FP.index(sizing[7])
    side = float(sizing[6][:-1])
    meta = {}
    for cor in d.corners(args.grid):
        tag = d.tag_of(cor)
        if tag not in data:
            continue
        tb, tl = delays(data[tag], side)
        meta[tag] = dict(corner=list(cor), vthp=data[tag]["vthp"][kf], vthm=data[tag]["vthm"][kf],
                         t_bare=tb, t_loaded=tl, sizing=sizing, taus=d.BAL_TAUS)
    write_balance_request(args, meta)


def cmd_balance_extend(args):
    # A merged balance CSV also identifies the original 9 ns misses.
    sizing = args.sizing.split(",")
    meta = {}
    with open(args.balance, newline="") as fh:
        for r in csv.DictReader(fh):
            if r["d_s"] != "NA" and float(r["d_s"]) <= max(d.BAL_TAUS) * 1e-9:
                continue
            corner = [r["mos"], r["res"], r["cap"], int(r["temp_c"]), float(r["vsup_v"])]
            meta[r["corner_tag"]] = dict(corner=corner, vthp=float(r["vth_rising_v"]),
                                         vthm=float(r["vth_falling_v"]), t_bare=float(r["t_bare_s"]),
                                         t_loaded=float(r["t_loaded_s"]), sizing=sizing,
                                         taus=[8.5, 9.0, 9.5, 10.0])
    if not meta:
        raise SystemExit("All releases are bracketed by 9 ns; no follow-up decks needed.")
    write_balance_request(args, meta)


def write_balance_request(args, meta):
    units = [(tag, d.balance_deck(m["corner"], m["sizing"], m["vthp"], m["vthm"],
                                  pdkv=d.PDKV_BATCH, taus=m["taus"])) for tag, m in meta.items()]
    p = d.write_request(args.work, units, 3600, max_workers=args.max_workers)
    (Path(args.work) / "meta.json").write_text(json.dumps(meta, indent=1) + "\n")
    print("%d decks -> %s" % (len(units), p))


def cmd_balance_reduce(args):
    """Merge every work dir's rows by corner; a later dir's bracketed trip
    replaces an earlier dir's NA (the extended-tau pass fills d > 9 ns)."""
    by_tag = {}
    for work in args.work:
        work = Path(work)
        meta = json.loads((work / "meta.json").read_text())
        for tag in sorted(meta):
            m = meta[tag]
            taus = m.get("taus", d.BAL_TAUS)
            names = [f"ih{i}" for i in range(2 * len(taus))]
            measured = d.complete_measures(work, tag, *d.balance_window(d.BAL_FREF), set(names))
            a, dd = None, None
            if measured is not None:
                currents = {i: measured[name] for i, name in enumerate(names)}
                a, dd = d.balance_trips(currents, taus)
            prev = by_tag.get(tag)
            if prev is not None:
                if prev["a"] is not None and prev["d"] is not None:
                    continue
                a = prev["a"] if a is None else a
                dd = prev["d"] if dd is None else dd
                m = prev["m"]
            by_tag[tag] = dict(m=m, a=a, d=dd, grid=m.get("taus", d.BAL_TAUS))
    cols = ["corner_tag", "mos", "res", "cap", "temp_c", "vsup_v", "fref_hz", "t_bare_s", "t_loaded_s",
            "vth_rising_v", "vth_falling_v", "a_s", "d_s", "a_frac", "d_frac", "floor", "reach", "band",
            "hys_over_t", "hys_ok"]
    rows = []
    for tag in sorted(by_tag):
        e = by_tag[tag]
        m, a, dd = e["m"], e["a"], e["d"]
        cor = m["corner"]
        row = [tag, cor[0], cor[1], cor[2], cor[3], cor[4], "%.6g" % d.BAL_FREF,
               "%.6e" % m["t_bare"], "%.6e" % m["t_loaded"], "%.6g" % m["vthp"], "%.6g" % m["vthm"]]
        if a is None or dd is None:
            row += ["NA" if a is None else "%.4e" % (a * 1e-9), "NA" if dd is None else "%.4e" % (dd * 1e-9),
                    "NA", "NA", "NA", "NA", "NA", "NA", "NA"]
        else:
            a, dd = a * 1e-9, dd * 1e-9
            fl, rc, bd, hy, ho = grade(1 / d.BAL_FREF, m["t_bare"], m["t_loaded"], a, dd)
            row += ["%.4e" % a, "%.4e" % dd, "%.4f" % (a * d.BAL_FREF), "%.4f" % (dd * d.BAL_FREF),
                    int(fl), int(rc), int(bd), "%.4f" % hy, int(ho)]
        rows.append(row)
    with open(args.out, "w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(cols)
        w.writerows(rows)
    ok = [r for r in rows if r[11] != "NA" and r[12] != "NA"]
    print("wrote %s: %d corners, %d with both trips bracketed" % (args.out, len(rows), len(ok)))
    consumer = {d.tag_of(c) for c in d.corners("consumer45")}
    for name, sel in (("all", lambda r: True),
                      ("consumer grid", lambda r: r[0] in consumer),
                      ("3.3V/27C model grid", lambda r: r[5] == 3.3 and r[4] == 27),
                      ("supply/temp ends", lambda r: not (r[5] == 3.3 and r[4] == 27))):
        sub = [r for r in ok if sel(r)]
        if not sub:
            continue
        print("  %-20s (%d): 50MHz a %.2f..%.2f ns, d %.2f..%.2f ns; floor %d hys_ok %d reach %d band %d" % (
            name, len(sub), min(float(r[11]) for r in sub) * 1e9, max(float(r[11]) for r in sub) * 1e9,
            min(float(r[12]) for r in sub) * 1e9, max(float(r[12]) for r in sub) * 1e9,
            sum(int(r[15]) for r in sub), sum(int(r[19]) for r in sub),
            sum(int(r[16]) for r in sub), sum(int(r[17]) for r in sub)))


def cmd_ladder_build(args):
    fref = float(args.fref)
    netlist_text = Path(args.netlist).read_text()
    units, meta = [], {}
    xrpu_l_um, xcw_side_um = map(float, args.rc.split(","))
    for item in args.spec.split(";"):
        cor_s, taus = item.split(":")
        cor = d.parse_corner(cor_s)
        rc = d.rc_time_constant(cor, xrpu_l_um, xcw_side_um)
        tstop = d.ladder_tstop(fref, rc)
        for tau in taus.split(","):
            tau = float(tau)
            uid = "%s_t%04d" % (d.tag_of(cor), round(tau * 100))
            units.append((uid, d.ladder_deck(cor, tau, fref, netlist_text, tstop)))
            meta[uid] = dict(corner=list(cor), tau_ns=tau, fref=fref, rc_s=rc, tstop=tstop)
    p = d.write_request(args.work, units, 7200, max_workers=args.max_workers)
    Path(args.work).mkdir(parents=True, exist_ok=True)
    (Path(args.work) / "meta.json").write_text(json.dumps(meta, indent=1) + "\n")
    print("%d decks -> %s" % (len(units), p))


def cmd_ladder_reduce(args):
    work = Path(args.work)
    meta = json.loads((work / "meta.json").read_text())
    cols = ["corner_tag", "mos", "res", "cap", "temp_c", "vsup_v", "fref_hz", "tau_ns", "tau_over_tref",
            "vwin_discharged_start_avg_v", "vwin_charged_start_avg_v", "lock_discharged_start_state",
            "lock_charged_start_state", "lock_discharged_start_min_v", "lock_discharged_start_max_v",
            "lock_charged_start_min_v", "lock_charged_start_max_v", "tstop_s"]
    rows = []
    for uid in sorted(meta):
        m = meta[uid]
        g = d.complete_measures(work, uid, m["tstop"] - 2 / m["fref"], m["tstop"],
                                {"va_avg", "vb_avg", "la_avg", "lb_avg"},
                                {"la_min", "la_max", "lb_min", "lb_max"})
        cor = m["corner"]
        row = [uid, *cor, "%.6g" % m["fref"], "%.4g" % m["tau_ns"],
               "%.4f" % (m["tau_ns"] * 1e-9 * m["fref"])]
        if g is None:
            row += ["NA"] * 8
        else:
            row += ["%.6g" % g["va_avg"], "%.6g" % g["vb_avg"],
                    d.ladder_state(g, "la", cor[4]), d.ladder_state(g, "lb", cor[4])]
            row += ["%.6g" % g[k] for k in ("la_min", "la_max", "lb_min", "lb_max")]
        rows.append(row + ["%.6g" % m["tstop"]])
    with open(args.out, "w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(cols)
        w.writerows(rows)
    print("wrote %s: %d points, %d ungraded" % (args.out, len(rows), sum(r[11] == "NA" for r in rows)))


def cmd_char_search(args):
    """Delay-spread table and band-feasibility search over the free-parameter grid
    (XDW.XC1 side x Schmitt feedback ratio x XRPU length x XMPD W/L) at 50 MHz."""
    meta, data, bad = load_char(args.work)
    tags = sorted(data)
    tref = 1 / 50e6
    al, ah, dl, dh = BAND
    print("corners with a complete char deck: %d (missing %d)" % (len(tags), len(bad)))
    if not tags:
        raise SystemExit("No complete characterization outputs to search.")
    print("\nXDW.XC1  t_bare_min  t_bare_max  t_loaded_min  t_loaded_max  spread  floor_fail  ceiling_fail  empty_window")
    rows = []
    for k, cw in enumerate(d.XC1):
        tb = [data[t]["tbare"][k] for t in tags]
        tl = [data[t]["tload"][k] for t in tags]
        floor_fail = sum(1 for t in tags if data[t]["tbare"][k] < T_FLOOR or data[t]["tload"][k] < T_FLOOR)
        ceiling_fail = sum(1 for x in tl if x > ah * tref)
        empty = 0
        for t in tags:
            r = data[t]
            t_l, t_b = r["tload"][k], r["tbare"][k]
            # no g+ >= 0 can pull a below the ceiling; hysteresis needs g- >= g+ + hys/T
            gp_hi = (ah * tref - t_l) / tref
            gm_hi = (dh * tref - t_l) / tref
            gm_lo = max((dl * tref - t_l) / tref, max(0.25 * t_b, 0.25 * t_l, 0.0275 * tref) / tref)
            if gp_hi < 0 or gm_hi < gm_lo or t_b < T_FLOOR or t_l < T_FLOOR:
                empty += 1
        rows.append([cw, "%.4f" % (min(tb) * 1e9), "%.4f" % (max(tb) * 1e9), "%.4f" % (min(tl) * 1e9),
                     "%.4f" % (max(tl) * 1e9), "%.3f" % (max(tl) / min(tl)), floor_fail, ceiling_fail, empty])
        print("%-8s  %9s  %10s  %12s  %13s  %6s  %10d  %13d  %d" % tuple(rows[-1]))
    print("\nbest integrator/Schmitt per XC1 side (band pass / reach pass of %d corners at 50 MHz):" % len(tags))
    best_rows = []
    for k, cw in enumerate(d.XC1):
        best = None
        for kf in range(len(d.FP)):
            for kr in range(len(d.RL)):
                for km in range(len(d.XM)):
                    nb = nr = 0
                    for t in tags:
                        r = data[t]
                        irp, imp, irm, imm = currents_at(r, kf, kr, km)
                        gp, gm = duty(irp, imp), duty(irm, imm)
                        tb, tl = r["tbare"][k], r["tload"][k]
                        fl, rc, bd, hy, ho = grade(tref, tb, tl, tl + tref * gp, tl + tref * gm)
                        nb += bd
                        nr += rc
                    key = (nb, nr)
                    if best is None or key > best[0]:
                        best = (key, d.FP[kf], d.RL[kr], d.XM[km])
        best_rows.append([cw, best[0][0], best[0][1], best[1], best[2], "%s/%s" % best[3]])
        print("  XC1=%-4s band %3d reach %3d  FP=%s RL=%s XMPD=%s" % tuple(best_rows[-1]))
    if args.out:
        with open(args.out, "w", newline="") as fh:
            w = csv.writer(fh, lineterminator="\n")
            w.writerow(["xc1_side", "t_bare_min_ns", "t_bare_max_ns", "t_loaded_min_ns", "t_loaded_max_ns",
                        "t_loaded_spread", "corners_below_floor", "corners_t_loaded_above_assert_ceiling",
                        "corners_with_empty_g_window"])
            w.writerows(rows)
        print("delay table -> %s" % args.out)
    if args.out2:
        with open(args.out2, "w", newline="") as fh:
            w = csv.writer(fh, lineterminator="\n")
            w.writerow(["xc1_side", "band_pass_corners", "reach_pass_corners", "fp", "xrpu_l", "xmpd_w_l"])
            w.writerows(best_rows)
        print("best-per-XC1 table -> %s" % args.out2)


def cmd_screen_sizings(args):
    """Screen the all-corner objective from the measured delay extrema.
    The DC term is nonnegative for every pull-up/pull-down/Schmitt choice."""
    combinations = len(d.FP) * len(d.RL) * len(d.XM)
    with open(args.spread, newline="") as source, open(args.out, "w", newline="") as dest:
        writer = csv.writer(dest, lineterminator="\n")
        writer.writerow(["xc1_side", "candidate_sizings", "below_floor_corners",
                         "above_assert_ceiling_corners", "sizings_excluded_by_delay"])
        for row in csv.DictReader(source):
            floor = int(row["corners_below_floor"])
            ceiling = int(row["corners_t_loaded_above_assert_ceiling"])
            writer.writerow([row["xc1_side"], combinations, floor, ceiling,
                             combinations if floor or ceiling else 0])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    p = sp.add_parser("char-build")
    p.add_argument("work")
    p.add_argument("grid")
    p.set_defaults(fn=cmd_char_build)
    p = sp.add_parser("char-reduce")
    p.add_argument("work")
    p.add_argument("out")
    p.add_argument("--sizing", required=True, help=f"rw,rl,xw,xl,cw,cl,xc1w,fp (rw must be {d.RW})")
    p.add_argument("--side", type=float, default=None, help="XDW.XC1 square side in um (interpolated off the grid)")
    p.set_defaults(fn=cmd_char_reduce)
    p = sp.add_parser("model-regrade")
    p.add_argument("model")
    p.add_argument("out")
    p.set_defaults(fn=cmd_model_regrade)
    p = sp.add_parser("char-search")
    p.add_argument("work")
    p.add_argument("--out", default=None, help="delay-spread table CSV")
    p.add_argument("--out2", default=None, help="best-sizing-per-XC1 CSV")
    p.set_defaults(fn=cmd_char_search)
    p = sp.add_parser("screen-sizings", help="exclude infeasible sizings using the delay-spread CSV")
    p.add_argument("spread")
    p.add_argument("out")
    p.set_defaults(fn=cmd_screen_sizings)
    p = sp.add_parser("balance-build")
    p.add_argument("work")
    p.add_argument("char_work")
    p.add_argument("sizing")
    p.add_argument("grid")
    p.add_argument("--max-workers", type=int, default=8)
    p.set_defaults(fn=cmd_balance_build)
    p = sp.add_parser("balance-extend", help="build the 8.5–10 ns follow-up from the balance CSV")
    p.add_argument("work")
    p.add_argument("balance")
    p.add_argument("sizing")
    p.add_argument("--max-workers", type=int, default=8)
    p.set_defaults(fn=cmd_balance_extend)
    p = sp.add_parser("balance-reduce")
    p.add_argument("out")
    p.add_argument("work", nargs="+")
    p.set_defaults(fn=cmd_balance_reduce)
    p = sp.add_parser("ladder-build")
    p.add_argument("work")
    p.add_argument("fref")
    p.add_argument("netlist")
    p.add_argument("spec", help="mos,res,cap,temp,vsup:tau,tau;...")
    p.add_argument("--rc", required=True, help="xrpu_l_um,xcw_side_um (settling budget)")
    p.add_argument("--max-workers", type=int, default=8)
    p.set_defaults(fn=cmd_ladder_build)
    p = sp.add_parser("ladder-reduce")
    p.add_argument("work")
    p.add_argument("out")
    p.set_defaults(fn=cmd_ladder_reduce)
    args = ap.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
