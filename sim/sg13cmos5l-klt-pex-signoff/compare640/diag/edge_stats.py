#!/usr/bin/env python3
"""Edge statistics for the RECORD-006 §5 probe dumps: when `xdiv.ck1` first
rises through VDD/2 and how fast it rises.

    python3 -I edge_stats.py <probe-dir>/waves-*.txt

Reads the `wrdata` dumps `make_probes.py` writes (time, then one voltage per
node on a 20 ps grid) and prints, per dump, the first rising 1.65 V crossing
of `ck` and `xdiv.ck1` and the median 10 %-90 % rise time (0.33 V to 2.97 V)
of `xdiv.ck1` over the dump's rises, each crossing linearly interpolated
between adjacent samples -- the same arithmetic RECORD-006 §5 reports for
the two original legs. Stdlib only.
"""
import statistics
import sys
from pathlib import Path

NODES = ["ck", "xdiv.ck1", "xdiv.ck2", "xdiv.ck3", "xdiv.ck4", "xdiv.ck5", "xdiv.mod0",
         "xdiv.mod1", "xdiv.net1", "xdiv.xd0_nt", "xdiv.xd0_t1", "xdiv.xd0_dq",
         "xdiv.xd0_xdffq_m", "fb", "divout"]
V50, V10, V90 = 1.65, 0.33, 2.97


def columns(path):
    cols = [[] for _ in NODES]
    times = []
    for line in Path(path).read_text().splitlines():
        parts = line.split()
        if len(parts) != 2 * len(NODES):
            continue
        times.append(float(parts[0]))
        for i in range(len(NODES)):
            cols[i].append(float(parts[2 * i + 1]))
    return times, cols


def crossing(times, values, level, start=0):
    for k in range(start, len(values) - 1):
        if values[k] < level <= values[k + 1]:
            frac = (level - values[k]) / (values[k + 1] - values[k])
            return times[k] + frac * (times[k + 1] - times[k]), k
    return None, None


def rise_stats(times, values):
    first = None
    rises = []
    t10 = None
    for k in range(len(values) - 1):
        lo, hi = values[k], values[k + 1]
        dt = times[k + 1] - times[k]
        if hi < V10:
            # An incomplete pulse cannot supply the start of a later rise.
            t10 = None
        elif lo < V10:
            t10 = times[k] + (V10 - lo) / (hi - lo) * dt

        # Both thresholds can be crossed in the very same sample interval.
        if t10 is not None and lo < V90 <= hi:
            t90 = times[k] + (V90 - lo) / (hi - lo) * dt
            rises.append(t90 - t10)
            if first is None:
                first = t10
            t10 = None
    return first, rises


def main(argv=None) -> int:
    args = argv if argv is not None else sys.argv[1:]
    if not args:
        raise SystemExit(__doc__)
    print("dump | ck first 1.65 V rise ns | ck1 first 10% rise ns | ck1 rises | "
          "ck1 median 10-90 ns | ck1 max 10-90 ns")
    for path in args:
        times, cols = columns(path)
        ck50, _ = crossing(times, cols[0], V50)
        first, rises = rise_stats(times, cols[1])
        ck_text = "-" if ck50 is None else f"{ck50 * 1e9:.3f}"
        if first is None:
            print(f"{Path(path).name} | {ck_text} | - | 0 | - | -")
            continue
        print(f"{Path(path).name} | {ck_text} | {first * 1e9:.3f} | {len(rises)} | "
              f"{statistics.median(rises) * 1e9:.3f} | {max(rises) * 1e9:.3f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
