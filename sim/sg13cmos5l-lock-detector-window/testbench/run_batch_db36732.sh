#!/usr/bin/env bash
# sg13g2-pll :: sim/sg13cmos5l-lock-detector-window/testbench/run_batch_db36732.sh
# (issue #327, Part of #257/#213)
#
# Batch-fleet rerun of RECORD-001's grid as produced at commit db36732
# (92 ladder points; `git show db36732:.../testbench/run.sh` defines it).  Same
# structure as run_batch.sh but the grid logic is batch_grid_db36732.py, which
# materialises db36732's own templates/DUT/gen_ladder.py via `git show`.
# Nothing here calls ngspice; every simulation is `klt sim --backend batch`.
#
#   ./run_batch_db36732.sh --dry-run   # generate + `klt sim --dry-run` phase0
#   ./run_batch_db36732.sh             # full grid -> corners/*_rerun327.*
#
# Writes only the `rerun327` suffix; RECORD-001's corners/, snapshots are never
# touched.  WORKDIR is resumable exactly as in run_batch.sh.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CORNERS="$(cd "$HERE/.." && pwd)/corners"
WAIT_FOR_CAPACITY="${WAIT_FOR_CAPACITY:-600}"
WORKDIR="${WORKDIR:-$(mktemp -d -t lockdet-batch.XXXXXX)}"
DRY=0
if [ "${1:-}" = "--dry-run" ]; then DRY=1; fi
echo "[batch] WORKDIR=$WORKDIR" >&2
python3 -I "$HERE/batch_grid_db36732.py" src "$WORKDIR" >&2

gen() { python3 -I "$HERE/batch_grid_db36732.py" gen "$WORKDIR" "$1"; }

# shellcheck source=SCRIPTDIR/batch_submit.sh
source "$HERE/batch_submit.sh"  # submit <request dir> -> runs one klt sim, never falls back to local

phase() {  # phase <name>: gen, submit, one trtol=1 retry for errored units
  gen "$1"
  submit "$WORKDIR/$1"
  if [ "$DRY" = 1 ]; then return 0; fi
  python3 -I "$HERE/batch_grid_db36732.py" retry "$WORKDIR" "$1"
  if [ -s "$WORKDIR/$1_retry/request.json" ]; then
    submit "$WORKDIR/$1_retry"
    if ! python3 -c "import json,sys;sys.exit(0 if json.load(open(sys.argv[1]))['status']=='pass' else 1)" \
         "$WORKDIR/$1_retry/report.json"; then
      echo "ERROR: unit(s) failed even with trtol=1 in $1 -- see $WORKDIR/$1_retry/report.json" >&2
      exit 1
    fi
  fi
}

phase phase0
if [ "$DRY" = 1 ]; then
  echo "[batch] --dry-run: later phases depend on phase0/1 results and are generated only after them." >&2
  exit 0
fi
phase phase1
phase phase2
python3 -I "$HERE/batch_grid_db36732.py" reduce "$WORKDIR" "$CORNERS"
echo "[batch] done; evidence in $WORKDIR, CSVs in $CORNERS" >&2
