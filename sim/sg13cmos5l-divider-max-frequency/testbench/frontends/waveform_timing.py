"""Read the divider collector's waveforms and time edges against a clock."""
import csv
import gzip
from bisect import bisect_right


def load_waves(path):
    """Read t_s and node_v (or v(node)_v) columns, skipping incomplete rows."""
    with gzip.open(path, "rt") as fh:
        reader = csv.reader(fh)
        names = [h[:-2].replace("v(", "").replace(")", "") if h.endswith("_v") else "t"
                 for h in next(reader)]
        rows = [row for row in reader if len(row) == len(names)]
    return {name: [float(row[i]) for row in rows] for i, name in enumerate(names)}


def transitions(t, y, lvl):
    """Yield (time, rising) for each interpolated crossing. Equality is high."""
    for i in range(len(t) - 1):
        start, end = y[i], y[i + 1]
        if start < lvl <= end or start >= lvl > end:
            time = t[i] + (lvl - start) / (end - start) * (t[i + 1] - t[i])
            yield time, end > start


def crossings(t, y, lvl, rising):
    return [time for time, is_rise in transitions(t, y, lvl) if is_rise == rising]


def after(cks, edges):
    """Delay in ps from the last rise at or before each edge. cks is time-ordered."""
    delays = []
    for edge in edges:
        i = bisect_right(cks, edge)
        if i:
            delays.append((edge - cks[i - 1]) * 1e12)
    return delays
