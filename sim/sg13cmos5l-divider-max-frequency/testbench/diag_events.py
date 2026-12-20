#!/usr/bin/env python3
"""Read the XD0 modulus-path event timing off a committed diag wave dump
(issue #515; `corners/waves-<unit>.csv.gz`, written by collect_maxfreq.py
from the generator's `diag` wave units on the RECORD-001 chain, or
`corners/repair/waves-<unit>.csv.gz` from its `repair` units on the
repaired chain -- same 19 vectors, same readout).

    python3 -I diag_events.py ../corners/waves-<unit>.csv.gz [...]

For every MODIN pulse of XD0 (`mod0` = MODOUT of XD1) the dump holds, one
line of timing from the CK edge the pulse is launched on.  All values are
50 % crossings interpolated on the 20 ps dump grid, in ns:

  tcq_q0        CK edge -> Q of XD0 (ck1) rising: XD0's DFFQ clk-to-Q
  tcq_mod1      ck1 rising -> mod0 rising: XD1's MODOUT flop clk-to-Q
  to_edge       mod0 rising -> the next CK edge, the one that must sample
                dmodout into XD0's MODOUT flop (Q is still high there)
  dmod_in       dmodout rising relative to that edge (positive = late)
  dmod_w        dmodout pulse width at that edge
  m_cap         XD0's MODOUT master node (xd0_dffm_m) rising relative to
                the edge that captures it (the search starts one CK period
                before that edge, so a master that charges early -- the
                repaired chain's div23_cell_first, whose dmodout is P.Q --
                is reported too), or none
  modout0       MODOUT of XD0 rising relative to mod0 falling (positive =
                launched after MODIN has ended)
  modout_ck     MODOUT of XD0 rising relative to the intended capture edge
  actual_ck     CK edge preceding that MODOUT rise, relative to the intended edge
  swallow       rising edges of the swallow term xd0_t1 inside the cycle
  q0_extra      Q rising edges one CK period after the sampling edge: 1 means
                the swallow edge was not suppressed
"""
import csv
import gzip
import json
import pathlib
import sys

H = 1.65


def V(n):
    return n + "_v"


def load(path):
    op = gzip.open(path, "rt") if str(path).endswith(".gz") else open(path)
    with op as fh:
        rd = csv.reader(fh)
        hdr = next(rd)
        rows = [[float(x) for x in r] for r in rd if r]
    return hdr, rows


def crossings(rows, c, rising=True):
    out = []
    for i in range(1, len(rows)):
        a, b = rows[i - 1][c], rows[i][c]
        hit = a < H <= b if rising else a > H >= b
        if hit:
            out.append(rows[i - 1][0] + (H - a) / (b - a) * (rows[i][0] - rows[i - 1][0])
                       if rising else
                       rows[i - 1][0] + (a - H) / (a - b) * (rows[i][0] - rows[i - 1][0]))
    return out


def prev(edges, t):
    return max((e for e in edges if e <= t), default=None)


def nxt(edges, t):
    return min((e for e in edges if e > t), default=None)


def relative(t, ref):
    return "none" if t is None or ref is None else f"{(t - ref) * 1e9:+.3f}"


def cycles(path):
    hdr, rows = load(path)  # first cell: header names? no: t then values
    col = {n: i for i, n in enumerate(hdr)}
    ck = crossings(rows, col[V("ck")])
    q0r = crossings(rows, col[V("ck1")])
    t_ck = (ck[-1] - ck[0]) / (len(ck) - 1)
    out = []
    for mod0r in crossings(rows, col[V("mod0")]):
        mod0f = nxt(crossings(rows, col[V("mod0")], False), mod0r)
        r0 = prev(q0r, mod0r)
        e0 = prev(ck, r0) if r0 else None
        e1 = nxt(ck, mod0r)
        dm_r = prev(crossings(rows, col[V("xd0_dmodout")]), e1 + t_ck / 2) if e1 else None
        dm_f = nxt(crossings(rows, col[V("xd0_dmodout")], False), dm_r) if dm_r else None
        m = [x for x in crossings(rows, col[V("xd0_dffm_m")])
             if e1 is not None and e1 - t_ck <= x <= e1 + 1.75 * t_ck]
        mo_r = nxt(crossings(rows, col[V("modout0")]), e1 - t_ck / 4) if e1 else None
        capture_ck = prev(ck, mo_r) if mo_r is not None else None
        sw = [x for x in crossings(rows, col[V("xd0_t1")])
              if e0 is not None and e0 <= x <= e0 + 4.5 * t_ck]
        qx = [x for x in q0r if e1 is not None and e1 + 0.5 * t_ck <= x <= e1 + 1.5 * t_ck]
        out.append({
            "mod0_rise_ns": round(mod0r * 1e9, 3),
            "mod0_width_ns": round((mod0f - mod0r) * 1e9, 3) if mod0f else None,
            "tcq_q0": relative(r0, e0), "tcq_mod1": relative(mod0r, r0),
            "launch_chain": relative(mod0r, e0), "to_edge": relative(e1, mod0r),
            "dmod_in": relative(dm_r, e1),
            "dmod_w": f"{(dm_f - dm_r) * 1e9:.3f}" if dm_r and dm_f else None,
            "m_cap": relative(m[0], e1) if m else "none",
            "modout0": relative(mo_r, mod0f),
            "modout_ck": relative(mo_r, e1), "actual_ck": relative(capture_ck, e1),
            "swallow": len(sw), "q0_extra": len(qx),
            "t_ck_ns": round(t_ck * 1e9, 4),
        })
    return out


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if not argv:
        raise SystemExit(__doc__.split("\n\n")[0] + "\nusage: diag_events.py WAVES.csv.gz [...]")
    for p in argv:
        for c in cycles(p):
            print(pathlib.Path(p).name, json.dumps(c, sort_keys=True))


if __name__ == "__main__":
    main()
