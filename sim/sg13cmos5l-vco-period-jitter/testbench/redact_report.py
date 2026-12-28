#!/usr/bin/env python3
"""Redact a klt sim report's scratch paths before it is committed
(sg13cmos5l-vco-period-jitter, #749).  Offline, stdlib-only.

    python3 -I redact_report.py SRC_REPORT DST_REPORT

Every JSON string value that starts with /tmp/ -- the scratch tree the
replay drivers mktemp -d -- is replaced by the literal OUTDIR (the
duty-cycle bench RECORD-002 convention), so the committed report carries
no host-private path.  Object keys, non-string values, relative
references and absolute paths outside /tmp/ are left alone; nesting is
followed through dicts and lists.

DST is written as json.dumps(..., indent=1) + "\\n" -- the byte format of
the committed ../corners/{local_report,seedgap_report,cal_report_pvt}.json
-- and only after SRC has parsed and been redacted, so a malformed or
missing SRC exits non-zero with DST untouched.

The one implementation behind run.sh's local_report.json (written before
extract.py main validates the run, so an extraction failure cannot take
the report with it) and seedgap_report.json (after a successful probe
submission), and run_pvt.sh's cal_report_pvt.json (after a successful
full calibration extraction).
"""
import json, pathlib, sys


def walk(o):
    if isinstance(o, dict):
        return {k: walk(v) for k, v in o.items()}
    if isinstance(o, list):
        return [walk(x) for x in o]
    if isinstance(o, str) and o.startswith("/tmp/"):
        return "OUTDIR"
    return o


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    src, dst = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
    dst.write_text(json.dumps(walk(json.loads(src.read_text())), indent=1) + "\n")


if __name__ == "__main__":
    main()
