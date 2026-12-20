#!/usr/bin/env python3
"""sg13g2-pll :: sim/sg13cmos5l-lock-detector-window/testbench/grade_pinned303.py (issue #303)

Grade a RECORD-011-style raw trip ladder (`ladder_raw_*.csv`: one row per
ladder point with the discharged- and charged-start flag states) against
DR-015 Decision 3's provisional band, with the record's own rule: bracket
assertion from the last IN to the next OUT width of the discharged start and
release the same way from the charged start; a pair passes when both brackets
are wholly inside their bands, misses when either is wholly outside, and is
unresolved otherwise.  Reference-leading sign only (the committed ladder's
only stimulus).  Stdlib only; nothing is simulated.

    python3 testbench/grade_pinned303.py RAW.csv                    -> prints, writes nothing
    python3 testbench/grade_pinned303.py RAW.csv --out OUT.csv     -> one row per ladder
"""
import argparse
import collections
import csv
import re

BAND = (0.11, 0.25, 0.18, 0.37)
FREQ = {"3p5MHz": 3.5e6, "24p4MHz": 24.4e6}
COLS = ["corner_tag", "dut_variant", "fref_hz", "points", "tog_points", "a_lo_ns", "a_hi_ns", "a_lo_frac",
        "a_hi_frac", "d_lo_ns", "d_hi_ns", "d_lo_frac", "d_hi_frac", "a_grade", "d_grade", "pair",
        "last_in_lock_a_frac", "last_in_lock_d_frac"]


def grade(lo, hi, low, high):
    """(lo, hi] in fractions of T_ref against [low, high]; lo None = no IN point
    (trip below the ladder), hi None = no OUT point (trip above the ladder)."""
    if hi is None:
        return "miss" if lo is not None and lo >= high else "unresolved"
    if lo is None:
        return "miss" if hi <= low else "unresolved"
    if lo >= low and hi <= high:
        return "pass"
    if lo >= high or hi <= low:
        return "miss"
    return "unresolved"


def bracket(points):
    """points: [(tau_s, state)] by increasing tau from one start.  A TOG point
    is neither IN nor OUT, so it widens the bracket it falls inside."""
    last_in = max((tau for tau, state in points if state == "IN"), default=None)
    next_out = next(
        (tau for tau, state in points if state == "OUT" and (last_in is None or tau > last_in)),
        None,
    )
    return last_in, next_out


def ladders(raw):
    by = collections.defaultdict(list)
    for r in raw:
        by[r["corner_tag"]].append((float(r["tau_s"]), r["state_discharged_start"], r["state_charged_start"]))
    return by


def main():
    parser = argparse.ArgumentParser(description="Grade one raw trip ladder against DR-015.")
    parser.add_argument("raw", help="raw ladder CSV")
    parser.add_argument("--out", help="write one grade row per ladder to this CSV")
    args = parser.parse_args()
    with open(args.raw, newline="") as fh:
        raw = ladders(csv.DictReader(fh))
    rows = []
    for tag, pts in sorted(raw.items()):
        pts.sort()
        m = re.search(r"_(3p5|24p4)MHz_(\S+)$", tag)
        tref = 1 / FREQ[m.group(1) + "MHz"]
        tog = sum(1 for t, a, b in pts if "TOG" in (a, b))
        al, ah = bracket([(t, a) for t, a, b in pts])
        dl, dh = bracket([(t, b) for t, a, b in pts])
        fr = lambda x: "NA" if x is None else "%.4f" % (x / tref)
        ns = lambda x: "NA" if x is None else "%.4f" % (x * 1e9)
        # a TOG point is neither IN nor OUT: it grades nothing and is reported in its own column
        a_g = grade(None if al is None else al / tref, None if ah is None else ah / tref, *BAND[:2])
        d_g = grade(None if dl is None else dl / tref, None if dh is None else dh / tref, *BAND[2:])
        pair = "miss" if "miss" in (a_g, d_g) else ("pass" if a_g == d_g == "pass" else "unresolved")
        rows.append([tag, m.group(2), "%.6g" % (1 / tref), len(pts), tog, ns(al), ns(ah), fr(al), fr(ah), ns(dl), ns(dh),
                     fr(dl), fr(dh), a_g, d_g, pair, fr(al), fr(dl)])
    if args.out:
        with open(args.out, "w", newline="") as fh:
            w = csv.writer(fh, lineterminator="\n")
            w.writerow(COLS)
            w.writerows(rows)
        print("wrote %s: %d ladders" % (args.out, len(rows)))
    for var in ("real", "ideal-0.20", "ideal0.20"):
        sub = [r for r in rows if r[1] == var]
        if not sub:
            continue
        c = collections.Counter(r[15] for r in sub)
        print("%-12s %3d ladders: pass %d, miss %d, unresolved %d | a %s | d %s | TOG points %d" % (
            var, len(sub), c.get("pass", 0), c.get("miss", 0), c.get("unresolved", 0),
            dict(collections.Counter(r[14 - 1] for r in sub)), dict(collections.Counter(r[14] for r in sub)),
            sum(r[4] for r in sub)))
    real = [r for r in rows if r[1] == "real"]
    for k, name in ((16, "last in-lock assertion"), (17, "last in-lock release")):
        v = [float(r[k]) for r in real if r[k] != "NA"]
        print("  %s widths span %.2f..%.2f %% of T_ref" % (name, min(v) * 100, max(v) * 100))


if __name__ == "__main__":
    main()
