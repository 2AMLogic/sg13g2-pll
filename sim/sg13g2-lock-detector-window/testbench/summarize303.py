#!/usr/bin/env python3
"""sg13g2-pll :: sim/sg13g2-lock-detector-window/testbench/summarize303.py (issue #303)

Print the tables RECORD-004 quotes from the committed #303 CSVs (stdlib only;
no simulation is run and no measurement is made here):

    python3 testbench/summarize303.py

Per frequency: DR-015 Decision 3 verdict counts (all corners and per supply),
bracket extents, the unresolved reasons, the positive/negative sign
comparison, and at 3.5 and 24.4 MHz the comparison with RECORD-002's
`ladder_resized_rerun236.csv` (the #82 sizing, reference-leading only) at the
corners both records share.
"""
import collections
import csv
import pathlib

HERE = pathlib.Path(__file__).resolve().parent
CORNERS = HERE.parent / "corners"
FREQS = [("3.5 MHz", "3p5"), ("24.4 MHz", "24p4"), ("50 MHz", "50")]
BAND = (0.11, 0.25, 0.18, 0.37)


def load(name):
    with (CORNERS / name).open(newline="") as fh:
        return list(csv.DictReader(fh))


def counts(rows, key):
    c = collections.Counter(r[key] for r in rows)
    return " ".join("%s %d" % (k, c.get(k, 0)) for k in ("pass", "miss", "unresolved", "1", "0", "NA"))


def extent(rows, col, scale=1.0):
    v = [float(r[col]) * scale for r in rows if r[col] not in ("NA", "")]
    return "%.4g..%.4g" % (min(v), max(v)) if v else "none"


def sign_symmetry(pos, neg):
    """Corners where at least one graded criterion differs between signs."""
    n = {r["corner_tag"]: r for r in neg}
    diff = []
    for p in pos:
        q = n[p["corner_tag"]]
        if any(p[k] != q[k] for k in ("a_grade", "d_grade", "reach", "hys_ok", "steady", "verdict")):
            diff.append(p["corner_tag"])
    return diff


def main():
    delay = load("fullpvt_delay.csv")
    ok = [r for r in delay if r["floor"] != "NA"]
    print("== delay floors: %d corners, %d graded, %d below 2.5 ns" % (len(delay), len(ok), sum(r["floor"] == "0" for r in ok)))
    for v in ("3.0", "3.3", "3.6"):
        sub = [r for r in ok if r["vsup_v"] == v]
        print("  %s V (%d): t_bare %s ns, t_loaded %s ns" % (v, len(sub), extent(sub, "t_bare_s", 1e9), extent(sub, "t_loaded_s", 1e9)))
    tb = {r["corner_tag"]: float(r["t_bare_s"]) * 1e9 for r in ok}
    tl = {r["corner_tag"]: float(r["t_loaded_s"]) * 1e9 for r in ok}
    print("  t_bare %.4f..%.4f ns, t_loaded %.4f..%.4f ns; ERR pulse %s ns" % (
        min(tb.values()), max(tb.values()), min(tl.values()), max(tl.values()), extent(ok, "w_err_s", 1e9)))
    worst = sorted(ok, key=lambda r: float(r["t_loaded_s"]))[:3]
    print("  lowest t_loaded:", ", ".join("%s %.3f" % (r["corner_tag"], float(r["t_loaded_s"]) * 1e9) for r in worst))

    old2 = {r["corner_tag"]: r for r in load("ladder_resized_rerun236.csv")}
    for label, key in FREQS:
        trips = load("fullpvt_trips_%smhz.csv" % key)
        raw = load("fullpvt_ladder_raw_%smhz.csv" % key)
        pos = [r for r in trips if r["sign"] == "pos"]
        neg = [r for r in trips if r["sign"] == "neg"]
        print("\n== %s: %d trip rows (%d corners x 2 signs); copy rows %d: %s" % (
            label, len(trips), len(pos), len(raw), dict(collections.Counter(r["unit_status"] for r in raw))))
        print("  settled copies %d, drifting %d, states %s" % (
            sum(r["settled"] == "1" for r in raw), sum(r["settled"] == "0" for r in raw),
            dict(collections.Counter(r["state"] for r in raw))))
        dev = [abs(float(r["vwin_extrapolated_v"]) - float(r["vwin_final_avg_v"])) for r in raw if r["vwin_extrapolated_v"] != "NA"]
        print("  |VWIN extrapolated to rest - final window average|: max %.4g V" % max(dev))
        for name, sub in (("all", trips), ("3.0 V", [r for r in trips if r["vsup_v"] == "3.0"]),
                          ("3.3 V", [r for r in trips if r["vsup_v"] == "3.3"]),
                          ("3.6 V", [r for r in trips if r["vsup_v"] == "3.6"])):
            print("  %-6s (%3d rows): verdict %s | a %s | d %s | reach %s | steady %s | hys_ok %s" % (
                name, len(sub), counts(sub, "verdict"), counts(sub, "a_grade"), counts(sub, "d_grade"),
                counts(sub, "reach"), counts(sub, "steady"), counts(sub, "hys_ok")))
        print("  positive sign: a_lo %s, a_hi %s, d_lo %s, d_hi %s (ns)" % (
            extent(pos, "a_lo_ns"), extent(pos, "a_hi_ns"), extent(pos, "d_lo_ns"), extent(pos, "d_hi_ns")))
        for k, name in (("a_lo_frac", "a_lo_frac"), ("a_hi_frac", "a_hi_frac"), ("d_lo_frac", "d_lo_frac"), ("d_hi_frac", "d_hi_frac")):
            print("    %s: %s" % (name, extent(pos, k)))
        c = collections.Counter((r["a_lo_frac"], r["a_hi_frac"]) for r in pos)
        print("  assertion brackets (lo,hi] as fractions, positive sign: %s" % ", ".join(
            "(%s,%s] %d" % (k[0], k[1], v) for k, v in sorted(c.items(), key=lambda kv: float(kv[0][0]) if kv[0][0] != "NA" else 9)))
        c = collections.Counter((r["d_lo_frac"], r["d_hi_frac"]) for r in pos)
        print("  release brackets (lo,hi] as fractions, positive sign: %s" % ", ".join(
            "(%s,%s] %d" % (k[0], k[1], v) for k, v in sorted(c.items(), key=lambda kv: float(kv[0][0]) if kv[0][0] != "NA" else 9)))
        reasons = collections.Counter()
        for r in trips:
            for n in r["note"].split("; "):
                if n:
                    reasons[n.split(":")[1].strip().split(" ")[0]] += 1
        print("  unresolved reasons (rows naming each): %s" % dict(reasons))
        print("  corners with any aborted copy: %s" % sorted({r["corner_tag"] for r in raw if r["unit_status"] == "aborted"}))
        print("  TOG copies: %s" % [(r["corner_tag"], r["sign"], r["start"][0], r["tau_ns"]) for r in raw if r["state"] == "TOG"])
        print("  signs differ in grade at: %s" % sign_symmetry(pos, neg))
        both = [r for r in trips if r["a_grade"] == r["d_grade"] == "pass"]
        print("  both trip bands pass: %d rows across %d corners" % (len(both), len({r["corner_tag"] for r in both})))
        reach_gaps = collections.Counter()
        for r in trips:
            if r["reach"] == "NA":
                kind = ("non-monotonic" if "non-monotonic" in r["note"] else
                        "open upper edge" if "NA" in (r["a_hi_ns"], r["d_hi_ns"]) else "finite, crossing half-period")
                reach_gaps[kind] += 1
        print("  unknown reach:", dict(reach_gaps))
        hys = [r for r in trips if r["hys_ok"] == "1"]
        if hys:
            print("  hysteresis lower bound d_lo - a_hi where it clears the floor: %s ns; smallest %s" % (
                extent(hys, "hysteresis_lo_ns"), min(hys, key=lambda r: float(r["hysteresis_lo_ns"]))["corner_tag"]))
        near = sorted((r for r in trips if r["hysteresis_lo_ns"] != "NA"), key=lambda r: float(r["hysteresis_lo_ns"]))[:3]
        print("  smallest separation lower bounds: %s" % [(r["corner_tag"], r["sign"], r["hysteresis_lo_ns"]) for r in near])
        if key != "50":
            shared = []
            for r in pos:
                tag = r["corner_tag"].replace("_m40_", "_-40c_").replace("_27_", "_27c_").replace("_125_", "_125c_").replace("_3p3V", "_3.3v") + "_" + key + "MHz"
                if tag in old2:
                    shared.append((r, old2[tag]))
            print("  RECORD-002 (#82 sizing) shares %d corners:" % len(shared))
            for r, o in shared:
                tref = 1 / float(r["fref_hz"])
                print("    %-34s now a (%s,%s] %s d (%s,%s] %s %s | #82 a %.3f d %.3f hys %s%% %s twin %.2f ns" % (
                    r["corner_tag"], r["a_lo_frac"], r["a_hi_frac"], r["a_grade"][:4], r["d_lo_frac"], r["d_hi_frac"],
                    r["d_grade"][:4], r["verdict"][:4], float(o["tau_assert_s"]) / tref, float(o["tau_deassert_s"]) / tref,
                    f'{float(o["hysteresis_pct_of_window"]):g}', o["chatter"], float(o["twin_r_s"]) * 1e9))


if __name__ == "__main__":
    main()
