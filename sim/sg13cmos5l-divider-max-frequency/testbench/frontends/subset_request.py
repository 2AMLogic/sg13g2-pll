#!/usr/bin/env python3
"""Write a `klt sim` request holding a subset of a committed deck-list request.

    python3 -I subset_request.py SOURCE.request.json OUT.request.json \
        [--select SUBSTRING ...] [--exclude-csv CSV ...] [--max-units-per-job N]

`SOURCE` is a committed `decks[]` request; `OUT` carries the same `engine`,
`backend`, `models` and `options` fields and only the decks selected by
`--select` (a unit-id substring; repeatable, a deck is kept when any matches).
`--exclude-csv` drops every unit id a collector CSV already holds with a
scored verdict (engine errors and insufficient periods remain eligible), so a request can name exactly the
units a refused shard never ran. Deck entries are copied, not re-rendered, so a
unit's deck path and bytes are those of the source request. Batch shard size
(`batch.max_units_per_job`) may be restated; `capacity_wait_s` and
`job_timeout_s` are kept.

When the fleet is tight, one such request per corner is one fleet launch each:
    klt sim OUT.request.json --backend batch --submit-only --wait-for-capacity 600 \
        -o OUTDIR/run-OUT
    klt sim OUT.request.json --backend batch --attach <job id> \
        -o OUTDIR/run-OUT --report-out OUTDIR/OUT.report.json
"""
import argparse
import csv
import json
import pathlib


def scored_units(csv_paths):
    """Unit ids whose verdict establishes a measurement for the sweep."""
    done = set()
    for path in csv_paths:
        with open(path, newline="") as fh:
            for row in csv.DictReader(fh):
                if row["verdict"] not in ("engine-error", "insufficient-periods"):
                    done.add(row["unit"])
    return done


def subset(source, selects=(), exclude=()):
    """The `decks[]` entries of `source` (a parsed request) whose id contains
    any of `selects` and is not in `exclude`, in request order."""
    return [d for d in source["decks"]
            if any(s in d["id"] for s in selects) and d["id"] not in exclude]


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("source")
    ap.add_argument("out")
    ap.add_argument("--select", action="append", default=[],
                    help="keep decks whose id contains this substring (repeatable)")
    ap.add_argument("--exclude-csv", action="append", default=[],
                    help="collector CSV whose scored units are dropped (repeatable)")
    ap.add_argument("--max-units-per-job", type=int, default=None,
                    help="restate batch.max_units_per_job")
    args = ap.parse_args()
    source = json.loads(pathlib.Path(args.source).read_text())
    decks = subset(source, args.select, scored_units(args.exclude_csv))
    if not decks:
        raise SystemExit("no deck selected")
    out = {k: v for k, v in source.items() if k != "decks"}
    out["decks"] = decks
    if args.max_units_per_job:
        out.setdefault("batch", {})["max_units_per_job"] = args.max_units_per_job
    pathlib.Path(args.out).write_text(json.dumps(out, indent=2) + "\n")
    print(f"wrote {len(decks)} decks -> {args.out}", flush=True)


if __name__ == "__main__":
    main()
