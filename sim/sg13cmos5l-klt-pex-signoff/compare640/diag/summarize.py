#!/usr/bin/env python3
"""Count VDD/2 up-crossings per node in the RECORD-006 §5 probe dumps.

    python3 -I summarize.py <probe-dir>/waves-*.txt

`make_probes.py` writes each dump with `wrdata`: time, then one voltage per
node in the order of its node list, on a 20 ps grid; the nodes are taken by
position from `wave_dump`. Prints one line per dump: the node names and, for
each, how many times it rises through 1.65 V. A divide-by-two chain shows
each stage at half the previous stage's count. Stdlib only.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wave_dump import DISPLAY_NODES, read_dump  # noqa: E402

V50 = 1.65


def crossings(path):
    times, cols = read_dump(path, DISPLAY_NODES)
    if not times:
        raise SystemExit(f"{path}: no complete data row")
    up = [sum(1 for a, b in zip(c, c[1:]) if a < V50 <= b) for c in cols]
    return times[-1], up


def main(argv=None):
    args = argv if argv is not None else sys.argv[1:]
    if not args:
        raise SystemExit(__doc__)
    print("dump | t_end ns | " + " | ".join(DISPLAY_NODES))
    for p in sorted(args):
        t_end, up = crossings(p)
        print(f"{Path(p).name} | {t_end * 1e9:.0f} | " + " | ".join(map(str, up)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
