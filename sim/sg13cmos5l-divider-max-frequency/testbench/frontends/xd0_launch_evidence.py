#!/usr/bin/env python3
"""XD0 modulus-path timing of one collected `mech` unit (issue #514, RECORD-006).
Stdlib only.

    python3 -I xd0_launch_evidence.py WAVES_CSV_GZ

The `mech` phase dumps two FB periods of the stage outputs, the modulus
registers and XD0's launch and flop nodes (gen_maxfreq_requests.py MECH_PROBES).
RECORD-005 named two XD0 mechanisms from such dumps: a one-shot `net1` that
stays high for several CK periods (tspc_xd2 at the slow corners, where its D
`dmodout` falls after the next CK rise), and a toggle loop that does not settle
(dynamic_tg_xd2 at 125 C). This readout prints, against the CK period T read
from the dump:

  - every run of `net1` high, in CK periods, and the gaps between runs;
  - the fall and rise of XD0's launch `dmodout` and of the toggle flop's `dq`,
    each after the CK rise at or before it (the edge that launched it);
  - the lowest and highest settled level of XD0's modulus flop and toggle flop
    internal nodes.

A healthy N=127 period has `net1` high for about one CK period per Q rise and
a `dmodout` that is valid before the next CK rise.
"""
import csv
import gzip
import statistics
import sys

CK, NET1 = "ck", "net1"
LAUNCH = ("xd0_dq", "xd0_dmodout")
NODES = ("xd0_dffq_m", "xd0_dffq_s", "xd0_dffm_m", "xd0_dffm_s")


def load_waves(path):
    """collected waves CSV (gzipped) -> {name: [values]}, time under 't'"""
    with gzip.open(path, "rt") as fh:
        rd = csv.reader(fh)
        names = [h[:-2] if h.endswith("_v") else "t" for h in next(rd)]
        rows = [r for r in rd if len(r) == len(names)]
    return {nm: [float(r[i]) for r in rows] for i, nm in enumerate(names)}


def crossings(t, y, lvl, rising):
    out = []
    for i in range(len(t) - 1):
        if rising and y[i] < lvl <= y[i + 1]:
            out.append(t[i] + (lvl - y[i]) / (y[i + 1] - y[i]) * (t[i + 1] - t[i]))
        if not rising and y[i] >= lvl > y[i + 1]:
            out.append(t[i] + (y[i] - lvl) / (y[i] - y[i + 1]) * (t[i + 1] - t[i]))
    return out


def high_runs(t, y, lvl):
    """every run of y at or above lvl, as (start, end) in seconds; a signal that
    is already high at the start of the window opens a run there"""
    runs, start = [], t[0] if y[0] >= lvl else None
    for i in range(len(t) - 1):
        if start is None and y[i] < lvl <= y[i + 1]:
            start = t[i] + (lvl - y[i]) / (y[i + 1] - y[i]) * (t[i + 1] - t[i])
        elif start is not None and y[i] >= lvl > y[i + 1]:
            runs.append((start, t[i] + (y[i] - lvl) / (y[i] - y[i + 1]) * (t[i + 1] - t[i])))
            start = None
    if start is not None:
        runs.append((start, t[-1]))
    return runs


def after(cks, edges):
    """ps from the last CK rise at or before each edge"""
    out = []
    for x in edges:
        prev = [c for c in cks if c <= x]
        if prev:
            out.append((x - prev[-1]) * 1e12)
    return out


def triple(xs):
    if not xs:
        return "n/a"
    return f"{min(xs):.2f}/{statistics.median(xs):.2f}/{max(xs):.2f}"


def one_shot(waves):
    """(runs, gaps) of net1 high, in CK periods"""
    lvl = (min(waves[CK]) + max(waves[CK])) / 2.0
    cks = crossings(waves["t"], waves[CK], lvl, True)
    period = (cks[-1] - cks[0]) / (len(cks) - 1)
    runs = high_runs(waves["t"], waves[NET1], lvl)
    widths = [(b - a) / period for a, b in runs]
    gaps = [(runs[i + 1][0] - runs[i][1]) / period for i in range(len(runs) - 1)]
    return period * 1e12, widths, gaps


def report(waves):
    lvl = (min(waves[CK]) + max(waves[CK])) / 2.0
    t = waves["t"]
    cks = crossings(t, waves[CK], lvl, True)
    period, widths, gaps = one_shot(waves)
    lines = [f"T = {period:.0f} ps"]
    lines.append(f"  net1 high, CK periods (min/med/max): {triple(widths)}; gaps: {triple(gaps)}")
    for nm in LAUNCH:
        fall = triple(after(cks, crossings(t, waves[nm], lvl, False)))
        rise = triple(after(cks, crossings(t, waves[nm], lvl, True)))
        lines.append(f"  {nm} after its CK rise (ps, min/med/max): fall {fall}, rise {rise}")
    for nm in NODES:
        lines.append(f"  {nm} low/high (V): {min(waves[nm]):.2f}/{max(waves[nm]):.2f}")
    return lines


def main():
    print("\n".join(report(load_waves(sys.argv[1]))))


if __name__ == "__main__":
    main()
