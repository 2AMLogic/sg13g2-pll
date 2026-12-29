#!/usr/bin/env bash
# Submit the re-floorplanned VCO's grid (issue #759) to the batch fleet.
#   PDK_ROOT=<parent of ihp-sg13cmos5l/> testbench/run.sh <workdir>
# Nothing here runs ngspice on the calling host.
set -euo pipefail
: "${PDK_ROOT:?set PDK_ROOT to the parent of ihp-sg13cmos5l/}"
PDK_ROOT="$(CDPATH= cd -- "$PDK_ROOT" && pwd -P)"
export PDK_ROOT
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
W="${1:?workdir}"
python3 "$HERE/gen.py" "$W"
cd "$W"
# klt 0.8.0 takes the capacity wait from each request in batch-set mode.
# Keep partial reports on failure, but don't publish an empty file on a CLI error.
report="$(mktemp ./batch-set.XXXXXX)"
trap 'rm -f "$report"' EXIT
status=0
"${KLT:-klt}" sim --batch-set attr.request.json main_*.request.json fill_*.request.json \
    -o out --max-in-flight 5 --capacity-retries 6 --format json > "$report" || status=$?
if [[ -s "$report" ]]; then
    mv "$report" batch-set.json
fi
exit "$status"
