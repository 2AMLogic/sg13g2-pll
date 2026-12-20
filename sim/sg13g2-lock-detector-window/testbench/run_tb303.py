#!/usr/bin/env python3
"""sg13g2-pll :: sim/sg13g2-lock-detector-window/testbench/run_tb303.py (issue #303)

Build / reduce the batch-fleet requests for the full-PVT lock_detector bench of
issue #303 (Part of #296): the 45 consumer corners at 3.0, 3.3 and 3.6 V (135
PVT/supply combinations) at 3.5, 24.4 and 50 MHz, both signs of phase error,
graded against DR-015 Decision 3.  Decks come from tb50_decks.py (the #302
ladder's committed netlist, solver options and PFD-style stimulus); nothing
here runs ngspice (host policy: `klt sim <request> --backend batch
--wait-for-capacity 600`).

  delay-build   <work> <netlist> <grid> [--shard i/n]     -> <work>/request/request.json
                one row-16 delay deck per corner (t_bare, t_loaded); the deck has
                no f_ref, so one unit serves every frequency row.
  delay-reduce  <work> <out.csv> [--compare <model.csv>]
  signl-build   <work> <fref> <netlist> (--grid <grid> | --corners c;c;...) --rc l,side
                [--settle-rc N] [--shard i/n]
                two-sign ladder decks: every corner x both starts x the DR-015 band-edge anchors.
  signl-reduce  <raw.csv> <trips.csv> <work> [<work>...] [--delay <delay.csv>]
  stage-models <work> <pinned ihp-sg13g2 tree> -> <work>/pinned-request/request.json
  signl-retry-build <retry_work> <work> [<work>...]   trtol=1 retry of every errored unit
  signl-retry-collect <retry_work>                   copy completed retries into <work>/retry/out

<work> holds meta.json (unit id -> corner and stimulus) beside request/ and
out/.  The tau grid defaults to the four DR-015 band edges +- 1 % of T_ref.
"""
import argparse
import csv
from collections import Counter
import hashlib
import json
import re
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import tb50_decks as d  # noqa: E402
from run_tb50 import BAND, T_FLOOR  # noqa: E402
sys.path.insert(0, str(HERE.parents[1] / "tools"))
from stage_pinned_pdk import stage_pinned_pdk, write_staged_manifest  # noqa: E402

FLABEL = {3.5e6: "3p5M", 24.4e6: "24p4M", 50e6: "50M"}
DELAY_COLS = ["corner_tag", "mos", "res", "cap", "temp_c", "vsup_v", "t_bare_s", "t_loaded_s", "t_xor_s",
              "w_err_s", "floor", "unit_status"]
RAW_COLS = ["unit_id", "corner_tag", "mos", "res", "cap", "temp_c", "vsup_v", "fref_hz", "tau_ns", "tau_frac",
            "sign", "start", "vwin_prev_avg_v", "vwin_final_avg_v", "vwin_extrapolated_v", "vth_rising_v",
            "vth_falling_v", "lock_min_v", "lock_max_v", "state", "settled", "tstop_s", "observe_from_s",
            "unit_status"]
TRIP_COLS = ["corner_tag", "mos", "res", "cap", "temp_c", "vsup_v", "fref_hz", "sign", "tau_tested_ns",
             "a_lo_ns", "a_hi_ns", "a_lo_frac", "a_hi_frac", "d_lo_ns", "d_hi_ns", "d_lo_frac", "d_hi_frac",
             "a_grade", "d_grade", "t_bare_s", "t_loaded_s", "floor", "reach", "hysteresis_lo_ns", "hys_ok",
             "steady", "verdict", "note"]
IX = {c: i for i, c in enumerate(RAW_COLS)}
STARTS = ("discharged", "charged")


def write_dut(work, netlist, text):
    Path(work).mkdir(parents=True, exist_ok=True)
    (Path(work) / "dut.json").write_text(json.dumps(
        {"path": str(netlist), "sha256": hashlib.sha256(text.encode()).hexdigest()}) + "\n")


def load_meta(works):
    """-> {unit id: (work dir, meta)}; a unit id is unique across the works."""
    meta = {}
    for work in works:
        for uid, m in json.loads((Path(work) / "meta.json").read_text()).items():
            if uid in meta:
                raise SystemExit(f"{uid} is scheduled in two work dirs")
            meta[uid] = (Path(work), m)
    return meta


def write_csv(out, cols, rows):
    with open(out, "w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(cols)
        w.writerows(rows)


def cmd_stage_models(args):
    """Stage a self-contained copy of a rendered delay, ladder or retry request."""
    source = Path(args.work) / "request"
    dest = Path(args.work) / "pinned-request"
    dest.mkdir(exist_ok=True)
    osdi = ["psp103", "psp103_nqs", "mosvar", "r3_cmc"]
    manifest = stage_pinned_pdk(Path(args.pdk), dest,
                                ["cornerMOShv.lib", "cornerRES.lib", "cornerCAP.lib"], osdi)
    write_staged_manifest(dest / "staged_pdk.sha256.csv", manifest)
    req = json.loads((source / "request.json").read_text())
    init = [".control", *[f"pre_osdi osdi/{name}.osdi" for name in osdi], "set num_threads=1", ".endc"]
    for unit in req["decks"]:
        if unit.pop("inputs") != [{"path": "spiceinit.txt", "name": ".spiceinit"}]:
            raise ValueError("Expected the SG13G2 bench startup file")
        title, body = (source / unit["deck"]).read_text().split("\n", 1)
        body = body.replace(d.PDKV_BATCH + "/libs.tech/ngspice/models/", "models/")
        if "$PDK_ROOT" in body:
            raise ValueError(f"{unit['id']} still references a runner model")
        (dest / unit["deck"]).write_text("\n".join([title, *init, body]))
    (dest / "request.json").write_text(json.dumps(req, indent=2) + "\n")


def cmd_delay_build(args):
    netlist_text = Path(args.netlist).read_text()
    units, meta = [], {}
    for i, cor in enumerate(d.corners(args.grid)):
        if i % args.shard[1] != args.shard[0]:
            continue
        tag = d.tag_of(cor)
        units.append((tag, d.delay_deck(cor, netlist_text, pdkv=d.PDKV_BATCH)))
        meta[tag] = list(cor)
    p = d.write_request(args.work, units, args.timeout, max_workers=args.max_workers)
    write_dut(args.work, args.netlist, netlist_text)
    (Path(args.work) / "meta.json").write_text(json.dumps(meta) + "\n")
    print("%d decks -> %s" % (len(units), p))


def cmd_delay_reduce(args):
    meta = load_meta([args.work])
    rows = []
    for tag, (work, cor) in sorted(meta.items()):
        m = d.delay_measures(work, tag)
        if m is None:
            rows.append([tag, *cor] + ["NA"] * 4 + ["NA", d.unit_status(work, tag)])
            continue
        floor = "NA" if m["w_err"] <= m["t_loaded"] else int(m["t_bare"] >= T_FLOOR and m["t_loaded"] >= T_FLOOR)
        rows.append([tag, *cor] + ["%.6e" % m[k] for k in ("t_bare", "t_loaded", "t_xor", "w_err")] + [floor, "ok"])
    write_csv(args.out, DELAY_COLS, rows)
    ok = [r for r in rows if r[10] != "NA"]
    print("wrote %s: %d corners, %d graded, %d below the 2.5 ns floor, %s" % (
        args.out, len(rows), len(ok), sum(r[10] == 0 for r in ok),
        {s: sum(r[11] == s for r in rows) for s in ("ok", "aborted", "incomplete", "missing")}))
    for k, name in ((6, "t_bare"), (7, "t_loaded")):
        v = [float(r[k]) for r in ok]
        if v:
            print("  %s %.4f..%.4f ns" % (name, min(v) * 1e9, max(v) * 1e9))
    if args.compare:
        with open(args.compare, newline="") as fh:
            old = {r["corner_tag"]: r for r in csv.DictReader(fh)}
        diffs = [(float(r[6]) - float(old[r[0]]["t_bare_s"]), float(r[7]) - float(old[r[0]]["t_loaded_s"]))
                 for r in ok if r[0] in old]
        for k, name in ((0, "t_bare"), (1, "t_loaded")):
            v = [x[k] for x in diffs]
            if v:
                print("  minus %s (%d corners): %s %+.4f..%+.4f ns" % (
                    Path(args.compare).name, len(v), name, min(v) * 1e9, max(v) * 1e9))


def refine_model(path, fref):
    """RECORD-003's first-order model trips per corner at f_ref, as fractions
    of T_ref: the refinement pass places its two anchors 1 % of T_ref either
    side of each predicted trip."""
    key = {3.5e6: "3p5MHz", 24.4e6: "24p4MHz", 50e6: "50MHz"}[fref]
    with open(path, newline="") as fh:
        return {r["corner_tag"]: {"a": float(r[key + "_a_frac"]), "d": float(r[key + "_d_frac"])} for r in csv.DictReader(fh)}


def cmd_signl_build(args):
    fref = float(args.fref)
    netlist_text = Path(args.netlist).read_text()
    xrpu_l_um, xcw_side_um = map(float, args.rc.split(","))
    cors = d.corners(args.grid) if args.grid else [d.parse_corner(c) for c in args.corners.split(";")]
    model = refine_model(args.refine, fref) if args.refine else None
    label = FLABEL[fref] + ("r" if model else "")
    units, meta = [], {}
    for i, cor in enumerate(cors):
        if i % args.shard[1] != args.shard[0]:
            continue
        rc = d.rc_time_constant(cor, xrpu_l_um, xcw_side_um)
        tstop = d.ladder_tstop(fref, rc, args.settle_rc)
        for start, anchors in d.SIGNL_ANCHORS.items():
            if model:
                trip = model[d.tag_of(cor)][{"discharged": "a", "charged": "d"}[start]]
                anchors = [trip - 0.01, trip + 0.01]
            for frac in anchors:
                tau = frac / fref * 1e9
                uid = "%s_%s_%s_t%07.0f" % (d.tag_of(cor), label, start[0], round(tau * 1000))
                units.append((uid, d.signladder_deck(cor, tau, fref, netlist_text, tstop, start)))
                meta[uid] = dict(corner=list(cor), tau_ns=tau, tau_frac=frac, fref=fref, rc_s=rc, tstop=tstop,
                                 settle_rc=args.settle_rc, start=start, windows=list(d.signl_windows(tstop, fref)))
    p = d.write_request(args.work, units, args.timeout, max_workers=args.max_workers)
    write_dut(args.work, args.netlist, netlist_text)
    (Path(args.work) / "meta.json").write_text(json.dumps(meta) + "\n")
    print("%d decks -> %s" % (len(units), p))


def band_grade(lo, hi, tref, low, high):
    """DR-015 Decision 3 for one trip bracket (lo, hi] in seconds against a band
    [low, high] of T_ref: pass when the bracket lies wholly inside, miss when
    wholly outside, unresolved otherwise.  hi None: no tested point reached the
    large-tau state (the trip lies above the grid); lo None: no tested point
    reached the small-tau state (the trip lies below the grid)."""
    fl, ce = low * tref, high * tref
    if hi is None:
        return "miss" if lo is not None and lo >= ce else "unresolved"
    if lo is None:
        return "miss" if hi < fl else "unresolved"
    if lo >= fl and hi <= ce:
        return "pass"
    if lo >= ce or hi < fl:
        return "miss"
    return "unresolved"


def ladder_bracket(points):
    """points: [(tau_s, state)] of the settled copies from one start.  -> lo, hi:
    lo = largest tau still IN (0 when no tested point is IN, since tau = 0 gives
    no pulse) or None when no point is OUT; hi = smallest tau OUT or None."""
    ins = sorted(t for t, s in points if s == "IN")
    outs = sorted(t for t, s in points if s == "OUT")
    if not outs:
        return (ins[-1] if ins else None), None
    return (ins[-1] if ins else 0.0), outs[0]


def cmd_signl_reduce(args):
    """Raw per-copy rows, then one trip row per corner x sign x f_ref graded
    against DR-015 Decision 3.  Only settled copies on one rail bracket a trip;
    TOG and still-drifting copies are named in the note and grade nothing."""
    meta = load_meta(args.work)
    with open(args.model, newline="") as fh:
        trips_of = {r["corner_tag"]: (float(r["vth_rising_v"]), float(r["vth_falling_v"])) for r in csv.DictReader(fh)}
    rows = []
    for uid, (work, m) in sorted(meta.items()):
        cor = m["corner"]
        copies = d.SIGNL_STARTS[m["start"]]
        g = d.signl_measures(work, uid, *m["windows"], copies)
        vthp, vthm = trips_of.get(d.tag_of(cor), (None, None))
        head = [uid, d.tag_of(cor), *cor, "%.6g" % m["fref"], "%.6g" % m["tau_ns"], "%.4f" % m["tau_frac"]]
        for c in copies:
            sign, start = ("pos" if c[0] == "p" else "neg"), m["start"]
            if g is None:
                row = head + [sign, start] + ["NA"] * 9 + ["%.6g" % m["tstop"], "%.6g" % m["windows"][1],
                                                          d.unit_status(work, uid)]
            else:
                v1, v2 = g[c + "_vwin1"], g[c + "_vwin2"]
                state = d.signl_copy_state(g, c, cor[4])
                thresholds = ["NA", "NA"] if vthp is None else ["%.6g" % vthp, "%.6g" % vthm]
                row = head + [sign, start, "%.6g" % v1, "%.6g" % v2, "NA", *thresholds,
                              "%.6g" % g[c + "_lock_min"], "%.6g" % g[c + "_lock_max"], state, "NA",
                              "%.6g" % m["tstop"], "%.6g" % m["windows"][1], "ok"]
                grade_settling(row, m["rc_s"])
            rows.append(row)
    write_ladder_tables(args, rows)


def grade_settling(row, rc):
    # Use the saved window averages and thresholds so the CSV reproduces the decision.
    v1, v2 = (float(row[IX[name]]) for name in ("vwin_prev_avg_v", "vwin_final_avg_v"))
    veq = d.signl_extrapolated(v1, v2, rc, float(row[IX["fref_hz"]]))
    state = row[IX["state"]]
    vp, vm = row[IX["vth_rising_v"]], row[IX["vth_falling_v"]]
    row[IX["vwin_extrapolated_v"]] = "%.6g" % veq
    row[IX["settled"]] = int((state == "IN" and vm != "NA" and veq > float(vm))
                             or (state == "OUT" and vp != "NA" and veq < float(vp)))


def cmd_signl_regrade(args):
    """Replay the saved measurements, keeping missing/aborted copies intact."""
    with open(args.input, newline="") as fh:
        reader = csv.reader(fh)
        if next(reader) != RAW_COLS:
            raise ValueError("Unexpected raw ladder columns")
        rows = list(reader)
    geometry = tuple(map(float, args.rc.split(",")))
    rc = {}
    for row in rows:
        if row[IX["unit_status"]] == "ok":
            tag = row[IX["corner_tag"]]
            if tag not in rc:
                rc[tag] = d.rc_time_constant(row[2:7], *geometry)
            grade_settling(row, rc[tag])
    write_ladder_tables(args, rows)


def write_ladder_tables(args, rows):
    by_key = {}
    for row in rows:
        key = row[IX["corner_tag"]], row[IX["sign"]], float(row[IX["fref_hz"]])
        by_key.setdefault(key, []).append(row)
    write_csv(args.raw, RAW_COLS, rows)
    delay = {}
    if args.delay:
        with open(args.delay, newline="") as fh:
            delay = {r["corner_tag"]: r for r in csv.DictReader(fh)}
    trips = []
    for (tag, sign, fref), copies in sorted(by_key.items(), key=lambda kv: (kv[0][2], kv[0][0], kv[0][1])):
        tref = 1 / fref
        first = copies[0]
        taus = sorted({float(r[IX["tau_ns"]]) for r in copies})
        note, brackets = [], []
        for start in STARTS:
            mine = [r for r in copies if r[IX["start"]] == start]
            settled = [(float(r[IX["tau_ns"]]) * 1e-9, r[IX["state"]]) for r in mine if r[IX["settled"]] == 1]
            bad = [(float(r[IX["tau_ns"]]), r[IX["state"]], r[IX["settled"]], r[IX["unit_status"]]) for r in mine
                   if r[IX["settled"]] != 1 or r[IX["state"]] not in ("IN", "OUT")]
            for kind in ("TOG", "drifting", "aborted", "incomplete", "missing"):
                sel = [t for t, s, k, u in bad if (kind == "TOG" and s == "TOG") or (kind == "drifting" and s in ("IN", "OUT") and k == 0)
                       or (kind not in ("TOG", "drifting") and u == kind)]
                if sel:
                    note.append("%s: %s %s" % (start[0], kind, ", ".join("%.4g" % t for t in sorted(sel))))
            lo, hi = ladder_bracket(settled)
            if hi is not None and lo >= hi:
                note.append("%s: non-monotonic" % start)
                lo, hi = None, None
            elif hi is None:
                note.append("%s: %s" % (start, "no settled OUT" if lo is not None else "no settled rail"))
            brackets.append((lo, hi))
        (al, ah), (dl, dh) = brackets
        a_g = band_grade(al, ah, tref, *BAND[:2])
        d_g = band_grade(dl, dh, tref, *BAND[2:])
        dlv = delay.get(tag, {})
        floor = dlv.get("floor", "NA")
        if floor != "NA":
            floor = int(floor)
        tb, tl = dlv.get("t_bare_s", "NA"), dlv.get("t_loaded_s", "NA")
        hys_lo = None if dl is None or ah is None else dl - ah
        hys_hi = None if dh is None or al is None else dh - al
        hys_ok = "NA"
        if floor != "NA":
            limit = max(0.25 * float(tb), 0.25 * float(tl), 0.0275 * tref)
            if hys_lo is not None and hys_lo >= limit:
                hys_ok = 1
            elif hys_hi is not None and hys_hi < limit:
                hys_ok = 0
            elif hys_lo is not None or hys_hi is not None:
                hys_ok = "unresolved"
        graded = [r for r in copies if r[IX["settled"]] == 1]
        # a flag that leaves both rails inside the observation window is chatter wherever it happens
        steady = 0 if any(r[IX["state"]] == "TOG" for r in copies) else (1 if graded else "NA")
        if ah is not None and dh is not None and ah <= tref / 2 and dh <= tref / 2:
            reach = 1
        elif (al is not None and al >= tref / 2) or (dl is not None and dl >= tref / 2):
            reach = 0
        else:
            reach = "NA"
        flags = (a_g, d_g, floor, steady, reach, hys_ok)
        if "miss" in (a_g, d_g) or 0 in (floor, steady, reach, hys_ok):
            verdict = "miss"
        elif any(x in ("NA", "unresolved") for x in flags):
            verdict = "unresolved"
        else:
            verdict = "pass"
        fmt = lambda x, k: "NA" if x is None else "%.4g" % (x * 1e9 if k else x / tref)
        trips.append([tag, *first[2:7], "%.6g" % fref, sign, ";".join("%.4g" % t for t in taus),
                      fmt(al, 1), fmt(ah, 1), fmt(al, 0), fmt(ah, 0), fmt(dl, 1), fmt(dh, 1), fmt(dl, 0), fmt(dh, 0),
                      a_g, d_g, tb, tl, floor, reach, fmt(hys_lo, 1),
                      hys_ok, steady, verdict, "; ".join(note)])
    write_csv(args.out, TRIP_COLS, trips)
    print("wrote %s: %d copy rows, %s" % (args.raw, len(rows), {
        s: sum(r[IX["unit_status"]] == s for r in rows) for s in ("ok", "aborted", "incomplete", "missing")}))
    print("wrote %s: %d corner x sign x f_ref rows" % (args.out, len(trips)))
    for fref in sorted({t[6] for t in trips}):
        sub = [t for t in trips if t[6] == fref]
        def counts(column, values):
            totals = Counter(t[TRIP_COLS.index(column)] for t in sub)
            return "/".join(str(totals[v]) for v in values)
        grades = ("pass", "miss", "unresolved")
        print("  %s Hz, %d rows: pass/miss/unresolved verdict %s, a %s, d %s; reach 1/0/NA %s; steady %s; hys_ok %s" % (
            fref, len(sub), counts("verdict", grades), counts("a_grade", grades), counts("d_grade", grades),
            counts("reach", (1, 0, "NA")), counts("steady", (1,)), counts("hys_ok", (1,))))


def cmd_signl_retry_build(args):
    """One request for every unit that errored in the given works, each deck
    re-rendered with trtol=1 on its .options line (the slug's ladder retry)."""
    units, source = [], {}
    for work in args.work:
        work = Path(work)
        rep = json.loads((work / "out" / "report.json").read_text())
        for u in rep["units"]:
            if u["status"] == "pass":
                continue
            text = (work / "request" / (u["id"] + ".sp")).read_text()
            new, n = re.subn(r"^(\.options reltol=.*)$", r"\1 trtol=1", text, flags=re.M)
            if n != 1:
                raise SystemExit(f"{u['id']}: expected one .options line, found {n}")
            units.append((u["id"], new))
            source[u["id"]] = str(work)
    if not units:
        print("no errored units")
        return
    p = d.write_request(args.retry, units, args.timeout, max_workers=args.max_workers)
    Path(args.retry).mkdir(parents=True, exist_ok=True)
    (Path(args.retry) / "retry_meta.json").write_text(json.dumps(source, indent=1) + "\n")
    print("%d retry decks -> %s" % (len(units), p))


def cmd_signl_retry_collect(args):
    """Copy each completed retry unit into its source work's retry/out/, where signl-reduce looks."""
    retry = Path(args.retry)
    source = json.loads((retry / "retry_meta.json").read_text())
    rep = json.loads((retry / "out" / "report.json").read_text())
    n = 0
    for u in rep["units"]:
        src = Path(source[u["id"]]) / "retry" / "out" / u["id"]
        if src.exists():
            shutil.rmtree(src)
        shutil.copytree(retry / "out" / u["id"], src)
        n += 1
    print("copied %d retry units into their source works" % n)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    p = sp.add_parser("stage-models", help="stage pinned model inputs for a fresh fleet run")
    p.add_argument("work")
    p.add_argument("pdk", help="ihp-sg13g2 at the sim/README.md pin with compiled OSDI objects")
    p.set_defaults(fn=cmd_stage_models)
    p = sp.add_parser("delay-build")
    p.add_argument("work")
    p.add_argument("netlist")
    p.add_argument("grid")
    p.add_argument("--shard", default="0/1", help="i/n: keep corners whose index mod n is i")
    p.add_argument("--max-workers", type=int, default=8)
    p.add_argument("--timeout", type=int, default=1800)
    p.set_defaults(fn=cmd_delay_build)
    p = sp.add_parser("delay-reduce")
    p.add_argument("work")
    p.add_argument("out")
    p.add_argument("--compare", default=None, help="model CSV with t_bare_s / t_loaded_s per corner_tag")
    p.set_defaults(fn=cmd_delay_reduce)
    p = sp.add_parser("signl-build")
    p.add_argument("work")
    p.add_argument("fref")
    p.add_argument("netlist")
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--grid")
    g.add_argument("--corners", help="mos,res,cap,temp,vsup;...")
    p.add_argument("--rc", required=True, help="xrpu_l_um,xcw_side_um (settling budget)")
    p.add_argument("--settle-rc", type=float, default=4.0, help="settling budget in measured RC before the observation window")
    p.add_argument("--refine", default=None, metavar="MODEL_CSV",
                   help="two anchors 1 %% of T_ref either side of the model's predicted trip instead of the band edges")
    p.add_argument("--shard", default="0/1")
    p.add_argument("--max-workers", type=int, default=8)
    p.add_argument("--timeout", type=int, default=1800)
    p.set_defaults(fn=cmd_signl_build)
    p = sp.add_parser("signl-reduce")
    p.add_argument("raw")
    p.add_argument("out")
    p.add_argument("work", nargs="+")
    p.add_argument("--delay", default=None, help="delay-reduce CSV, for the floor and hysteresis grades")
    p.add_argument("--model", default=str(HERE.parent / "corners/trip_model_50mhz.csv"),
                   help="RECORD-003 model CSV: the measured Schmitt trips vth_rising_v / vth_falling_v per corner")
    p.set_defaults(fn=cmd_signl_reduce)
    p = sp.add_parser("signl-regrade", help="recompute estimates and grades from a published raw ladder CSV")
    p.add_argument("input")
    p.add_argument("raw")
    p.add_argument("out")
    p.add_argument("--rc", required=True, help="XRPU length and XCW side (um), as used in signl-build")
    p.add_argument("--delay", required=True)
    p.set_defaults(fn=cmd_signl_regrade)
    p = sp.add_parser("signl-retry-build", help="trtol=1 retry of every errored unit")
    p.add_argument("retry")
    p.add_argument("work", nargs="+")
    p.add_argument("--max-workers", type=int, default=8)
    p.add_argument("--timeout", type=int, default=1800)
    p.set_defaults(fn=cmd_signl_retry_build)
    p = sp.add_parser("signl-retry-collect", help="copy completed retry units into work/retry/out")
    p.add_argument("retry")
    p.set_defaults(fn=cmd_signl_retry_collect)
    args = ap.parse_args()
    if getattr(args, "shard", None):
        i, n = args.shard.split("/")
        args.shard = (int(i), int(n))
    args.fn(args)


if __name__ == "__main__":
    main()
