#!/usr/bin/env bash
# Submit the re-floorplanned VCO's grid (issue #759) to the batch fleet.
#   PDK_ROOT=<parent of ihp-sg13cmos5l/> testbench/run.sh <workdir>
# Nothing here runs ngspice on the calling host.
set -euo pipefail
: "${PDK_ROOT:?set PDK_ROOT to the parent of ihp-sg13cmos5l/}"
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
W="${1:?workdir}"
python3 "$HERE/gen.py" "$W"
cd "$W"
klt sim --batch-set attr.request.json main_*.request.json fill_*.request.json -o "$W/out" \
    --max-in-flight 5 --wait-for-capacity 600 --capacity-retries 6 --retry-interrupted 2 \
    --format json > "$W/batch-set.json" || echo "batch-set exit $?"
