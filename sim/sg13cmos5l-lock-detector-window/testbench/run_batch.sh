#!/usr/bin/env bash
# sg13g2-pll :: sim/sg13cmos5l-lock-detector-window/testbench/run_batch.sh
# (issue #322, Part of #139)
#
# Batch-fleet driver for the lock_detector campaign run.sh runs locally.  Same
# grid, same templates, same reducers -- expressed as three `klt sim`
# deck-list requests (see batch_grid.py's header for why deck-list rather than
# corner requests, and for the phase dependencies).  Nothing here ever calls
# ngspice directly; every simulation goes through `klt sim --backend batch`.
#
# Usage (no PDK_ROOT needed; decks carry the runner's own $PDK_ROOT):
#   ./run_batch.sh --dry-run             # generate + `klt sim --dry-run` phase0 only
#   NOMINAL_ONLY=1 ./run_batch.sh        # nominal corner -> corners/*_bodyfix_batch_nominal.*
#   ./run_batch.sh                       # FULL GRID -> corners/*_bodyfix_batch.*  (issue #139's job)
#
# Writes only the `bodyfix_batch[_nominal]` suffix; run.sh's `bodyfix*`
# outputs, RECORD-001..006's files and the snapshots are never touched.
#
# WORKDIR (default: a fresh mktemp -d, kept) holds the generated requests,
# decks, reports and raw stdout.  Phases are resumable: set WORKDIR to a prior
# directory and a phase whose report.json exists with status pass is skipped.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CORNERS="$(cd "$HERE/.." && pwd)/corners"
WAIT_FOR_CAPACITY="${WAIT_FOR_CAPACITY:-600}"
WORKDIR="${WORKDIR:-$(mktemp -d -t lockdet-batch.XXXXXX)}"
NOM=()
if [ "${NOMINAL_ONLY:-0}" = 1 ]; then NOM=(--nominal); fi
DRY=0
if [ "${1:-}" = "--dry-run" ]; then DRY=1; fi
echo "[batch] WORKDIR=$WORKDIR" >&2

gen() { python3 -I "$HERE/batch_grid.py" gen "$WORKDIR" "$1" "${NOM[@]}"; }

# shellcheck source=SCRIPTDIR/batch_submit.sh
source "$HERE/batch_submit.sh"  # submit <request dir> -> runs one klt sim, never falls back to local

phase() {  # phase <name>: gen, submit, one trtol=1 retry for errored units
  gen "$1"
  submit "$WORKDIR/$1"
  if [ "$DRY" = 1 ]; then return 0; fi
  python3 -I "$HERE/batch_grid.py" retry "$WORKDIR" "$1"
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
python3 -I "$HERE/batch_grid.py" reduce "$WORKDIR" "$CORNERS" "${NOM[@]}"
echo "[batch] done; evidence in $WORKDIR, CSVs in $CORNERS" >&2
