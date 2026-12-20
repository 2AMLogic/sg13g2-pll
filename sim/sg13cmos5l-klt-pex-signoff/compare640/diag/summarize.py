#!/usr/bin/env python3
"""Count VDD/2 up-crossings per node in the RECORD-006 §5 probe dumps.

    python3 -I summarize.py <probe-dir>/waves-*.txt

`make_probes.py` writes each dump with `wrdata`: time, then one voltage per
node in the order of its node list, on a 20 ps grid. Prints one line per
dump: the node names and, for each, how many times it rises through 1.65 V.
A divide-by-two chain shows each stage at half the previous stage's count.
Stdlib only.
"""
import sys
from pathlib import Path

NODES = ["ck", "ck1", "ck2", "ck3", "ck4", "ck5", "mod0", "mod1", "net1", "xd0_nt", "xd0_t1",
         "xd0_dq", "xd0_xdffq_m", "fb", "divout"]
V50 = 1.65


def crossings(path):
    cols = [[] for _ in NODES]
    t_end = None
    for line in Path(path).read_text().splitlines():
        t = line.split()
        if len(t) != 2 * len(NODES):
            continue
        t_end = float(t[0])
        for i in range(len(NODES)):
            cols[i].append(float(t[2 * i + 1]))
    if t_end is None:
        raise SystemExit(f"{path}: no complete data row")
    up = [sum(1 for a, b in zip(c, c[1:]) if a < V50 <= b) for c in cols]
    return t_end, up


def main(argv=None):
    args = argv if argv is not None else sys.argv[1:]
    if not args:
        raise SystemExit(__doc__)
    print("dump | t_end ns | " + " | ".join(NODES))
    for p in sorted(args):
        t_end, up = crossings(p)
        print(f"{Path(p).name} | {t_end * 1e9:.0f} | " + " | ".join(map(str, up)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
