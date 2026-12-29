#!/usr/bin/env bash
# Replay from the exact sibling commit, including its measured two-ports and loop solver.
set -euo pipefail
if [[ $# != 2 ]]; then
    echo "usage: $0 PATH_TO_SG13CMOS5L_PLL_CLONE OUTPUT_DIR" >&2
    exit 2
fi
here=$(cd "$(dirname "$0")" && pwd)
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
rev=3f8d303e0e2fbbf1dc9980290f5a5927b717c749
src=sim/sg13cmos5l-loop-cap-spread
vco=sim/sg13cmos5l-vco-range
old="$src/corners/20261229-004034-0de45fd"
ext="$src/corners/20261229-085824-c34f860"
git -C "$1" archive "$rev" "$src/testbench" "$src/pex/out" "$old/grid.tar.gz" \
    "$ext/pvt.csv.gz" "$ext/vco_runs/vco_asis.report.json.gz" \
    "$vco/testbench/analyze.py" "$vco/corners/results.csv" | tar -x -C "$tmp"
tar -xzf "$tmp/$old/grid.tar.gz" -C "$tmp" out2
mkdir "$tmp/vco_asis"
gzip -dc "$tmp/$ext/vco_runs/vco_asis.report.json.gz" > "$tmp/vco_asis/report.json"
PYTHONPATH="$tmp/$src/testbench:$here/../../sg13cmos5l-lock-detector-window/testbench" \
    python3 -B "$here/compare_issue763.py" "$tmp" "$2"
