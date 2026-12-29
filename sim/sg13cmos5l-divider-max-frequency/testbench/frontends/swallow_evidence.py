#!/usr/bin/env python3
"""Per-stage swallow counts of one collected unit, from its `edges_<uid>.json` (issue #514).
Stdlib only.

    python3 -I swallow_evidence.py EDGES_JSON [WAVES_CSV_GZ [FIN_MHZ]]

A 2/3 cell that swallows emits one output edge fewer than divide-by-2 would
for its input edges, so inside one FB period

    swallows(XD_i) = ck_i - 2 * ck_(i+1)

with the per-stage rising-edge counts the collector already scores
(`stage_counts`: ck, ck1 .. ck5, fb, divout; ck = CKIN). For the ideal
N=127 period, 127/63/31/15/7/3/1, every stage swallows once; RECORD-004's
125/62/31/15/7/3/1 reads as XD0 once and XD1 never, whatever the first
stage's flops are. Boundary effects of the FB window can move an edge
between periods; the tool prints every scored period's vector.

With a waves dump it also prints each stage output's clk->Q: its rise after
the preceding rise of its own clock (CK for ck1, ck1 for ck2, ...). FIN_MHZ
defaults to the 1562 MHz band top and only labels the CK period.
"""
import csv
import gzip
import json
import sys

STAGES = ["ck", "ck1", "ck2", "ck3", "ck4", "ck5"]
NAMES = {"ck1": "XD0", "ck2": "XD1", "ck3": "XD2", "ck4": "XD3", "ck5": "XD4"}
CLOCK = {"ck1": "ck", "ck2": "ck1", "ck3": "ck2", "ck4": "ck3", "ck5": "ck4"}


def swallow_vectors(stage_counts):
    """XD0..XD4 swallow counts of every scored FB period, as ints."""
    return [[stage_counts[STAGES[i]][k] - 2 * stage_counts[STAGES[i + 1]][k]
             for i in range(5)]
            for k in range(len(stage_counts["ck"]))]


def first_departing_stages(stage_counts, n):
    """First local swallow-count departure, then the DIVOUT-to-FB count check.

    One FB period can span several DIVOUT cycles (a retimer that misses a
    transition), and each cell then swallows its programmed bit once per cycle.
    DIVOUT's count cannot set that number alone, since DIVOUT is itself under
    test. Each candidate (one cycle, the DIVOUT count, the whole periods of N
    in CKIN) is tried, and the one that faults the fewest stages is taken.
    Candidates that tie but name different stages give "ambiguous".
    """
    departures = []
    for k, counts in enumerate(swallow_vectors(stage_counts)):
        divout = stage_counts["divout"][k]
        counts.append(stage_counts["ck5"][k] - 2 * divout)
        candidates = {1, max(divout, 1), max(round(stage_counts["ck"][k] / n), 1)}
        faults = [[i for i, count in enumerate(counts) if count != cycles * ((n >> i) & 1)]
                  for cycles in candidates]
        fewest = min(map(len, faults))
        first = {f"XD{bad[0]}" if bad else None for bad in faults if len(bad) == fewest}
        stage = first.pop() if len(first) == 1 else "ambiguous"
        if stage is None and divout != 1:
            stage = "XFRT"
        departures.append(stage)
    return departures


def load_waves(path):
    with gzip.open(path, "rt") as fh:
        rd = csv.reader(fh)
        names = [h[:-2].replace(")", "").replace("v(", "") for h in next(rd)]
        rows = [r for r in rd if len(r) == len(names)]
    return dict(zip(names, [[float(r[i]) for r in rows] for i in range(len(names))]))


def rises(t, y, lvl):
    out = []
    for i in range(len(t) - 1):
        if y[i] < lvl <= y[i + 1]:
            out.append(t[i] + (lvl - y[i]) / (y[i + 1] - y[i]) * (t[i + 1] - t[i]))
    return out


def clk_to_q(edge, clock):
    """ps from the last clock rise at or before each rise, sorted"""
    out, j = [], 0
    for x in edge:
        while j + 1 < len(clock) and clock[j + 1] <= x:
            j += 1
        if clock and clock[j] <= x:
            out.append((x - clock[j]) * 1e12)
    return sorted(out)


def report(art, waves=None, fmhz=1562.0):
    """The printed lines for one collected unit."""
    sc = art["stage_counts"]
    lines = [f"{art['unit']}: {art['verdict']}, counts {art['counts']}"]
    for k, vec in enumerate(swallow_vectors(sc)):
        lines.append(f"  period {k}: swallows XD0..XD4 = {vec}  (counts "
                     + "/".join(str(sc[s][k]) for s in STAGES) + ")")
    if waves is not None:
        t = waves["t"]
        full = max(waves["ck"]) - min(waves["ck"])
        lvl = min(waves["ck"]) + full / 2.0
        edge = {nm: rises(t, waves[nm], lvl) for nm in ("ck",) + tuple(CLOCK) if nm in waves}
        lines.append(f"  T = {1.0 / (fmhz * 1e6) * 1e12:.1f} ps; clk->Q of each stage output after "
                     "its clock (min/med/max ps)")
        for nm, stage in NAMES.items():
            if nm in edge and CLOCK[nm] in edge and edge[nm]:
                q = clk_to_q(edge[nm], edge[CLOCK[nm]])
                lines.append(f"    {stage} output {nm}: {q[0]:.0f}/{q[len(q) // 2]:.0f}/{q[-1]:.0f}")
    return lines


def main():
    args = sys.argv[1:]
    with open(args[0]) as fh:
        art = json.load(fh)
    waves = load_waves(args[1]) if len(args) > 1 else None
    fmhz = float(args[2]) if len(args) > 2 else 1562.0
    print("\n".join(report(art, waves, fmhz)))


if __name__ == "__main__":
    main()
