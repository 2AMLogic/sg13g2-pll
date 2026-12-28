#!/usr/bin/env python3
"""Compare a schematic export of the issue-514 candidate chain with the netlist
the batch fleet simulated.

    python3 -I compare_schematic_export.py EXPORT.spice SNAPSHOT.spice

Both files are xschem-style SPICE (a commented `**.subckt` top level is read
like a plain one). Every `.subckt` is reduced to its header and the sorted set
of its instance lines, whitespace-normalized, so block order and instance order
do not matter. Blocks the snapshot defines but never instantiates (the DR-018
snapshot keeps the `_first` cells `tspc_mstg_xd2` no longer uses) are reported
as unused and are not a difference; a block the export instantiates that the
snapshot lacks, or any header or instance line present on one side only, is.
Exit 0 when every block the export carries matches the snapshot.
"""
import pathlib
import re
import sys

SUBCKT_RE = re.compile(r"(?ms)^(?:\*\*)?\.subckt (\S+)[^\n]*\n(.*?)^(?:\*\*)?\.ends")


def norm(line):
    return re.sub(r"\s+", " ", line).strip()


def blocks(text):
    """name -> (header, sorted instance lines)"""
    out = {}
    for m in SUBCKT_RE.finditer(text):
        header = norm(re.sub(r"^(?:\*\*)?", "", m.group(0).splitlines()[0]))
        body = sorted(norm(l) for l in m.group(2).splitlines()
                      if l.strip() and not l.strip().startswith("*"))
        out[m.group(1).lower()] = (header, body)
    return out


def compare(export, snapshot):
    """(differences, unused): `differences` is a list of strings, `unused` the
    snapshot blocks the export does not carry."""
    a, b = blocks(export), blocks(snapshot)
    differences, unused = [], []
    for name in sorted(set(a) | set(b)):
        if name not in a:
            unused.append(name)
            continue
        if name not in b:
            differences.append(f"{name}: not in the snapshot")
            continue
        if a[name][0] != b[name][0]:
            differences.append(f"{name}: header\n  export   {a[name][0]}\n  snapshot {b[name][0]}")
        for line in a[name][1]:
            if line not in b[name][1]:
                differences.append(f"{name}: export only   {line}")
        for line in b[name][1]:
            if line not in a[name][1]:
                differences.append(f"{name}: snapshot only {line}")
    return differences, unused


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 2:
        raise SystemExit(__doc__.split("\n")[0] + "\nusage: compare_schematic_export.py EXPORT SNAPSHOT")
    differences, unused = compare(*(pathlib.Path(a).read_text() for a in argv))
    for line in differences:
        print(line)
    print(f"{len(differences)} differences; snapshot blocks the export does not carry: {' '.join(unused)}")
    return 1 if differences else 0


if __name__ == "__main__":
    sys.exit(main())
