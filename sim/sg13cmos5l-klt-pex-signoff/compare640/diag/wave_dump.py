"""The probe dumps' layout and the short probe's vector order.

`make_probes.wave_deck` saves a list of nodes with `linearize` and writes
them with `wrdata`: one row per time point, holding a time and a voltage for
each node in the order of the deck's node list, and no node names. Every dump
is therefore read by position, so the short probe's fifteen vectors are
declared here once, for each leg, and the renderers and the analyzers
(`summarize.py`, `edge_stats.py`) all take them from here; the published
tables name each position by the extracted leg's node without the divider's
prefix, whichever leg the dump came from. Stdlib only.
"""
from pathlib import Path

STAGE_NODES = ["ck", "xdiv.ck1", "xdiv.ck2", "xdiv.ck3", "xdiv.ck4", "xdiv.ck5",
               "xdiv.mod0", "xdiv.mod1", "xdiv.net1"]
LATCH_NODES = {
    "schematic": ["xdiv.xd0.nt", "xdiv.xd0.t1", "xdiv.xd0.dq", "xdiv.xd0.xdffq.m"],
    "extracted": ["xdiv.xd0_nt", "xdiv.xd0_t1", "xdiv.xd0_dq", "xdiv.xd0_xdffq_m"],
}


def short_nodes(leg):
    """The short probe's fifteen saved nodes for `leg`, in dump order."""
    return STAGE_NODES + LATCH_NODES[leg] + ["fb", "divout"]


DISPLAY_NODES = [node.removeprefix("xdiv.") for node in short_nodes("extracted")]


def read_dump(path, nodes):
    """`(times, columns)` of a dump of `nodes`: the time of each complete row
    and, per node in dump order, its voltage. Blank lines and rows of another
    width are skipped."""
    times, cols = [], [[] for _ in nodes]
    for line in Path(path).read_text().splitlines():
        parts = line.split()
        if len(parts) != 2 * len(nodes):
            continue
        times.append(float(parts[0]))
        for i in range(len(nodes)):
            cols[i].append(float(parts[2 * i + 1]))
    return times, cols
