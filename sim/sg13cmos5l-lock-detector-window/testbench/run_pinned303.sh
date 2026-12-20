#!/usr/bin/env bash
# sg13g2-pll :: sim/sg13cmos5l-lock-detector-window/testbench/run_pinned303.sh
# (issue #303, Part of #296)
#
# Pinned-model rerun of the committed SG13CMOS5L lock_detector bench on the
# batch fleet: RECORD-011's full grid (run_batch.sh, issue #139) with the
# pinned model cards and OSDI objects staged beside every deck (see
# batch_grid_pinned303.py's header).  Same phases, same retries, same reducers
# as run_batch.sh, except that a unit failing the retry becomes an NA row
# (run_rerun328.sh's rule) instead of aborting the grid.  Nothing here ever
# calls ngspice directly -- every unit goes
# through `klt sim --backend batch --wait-for-capacity 600`.
#
# Usage:
#   PINNED_PDK=<ihp-sg13cmos5l tree at sim/README.md's PDK-PIN> ./run_pinned303.sh --dry-run
#   PINNED_PDK=... ./run_pinned303.sh        # FULL GRID -> corners/*_pinned303.*
#
# Writes only the `pinned303` suffix; run.sh's outputs, RECORD-001..011's files
# and the snapshots are never touched.
#
# WORKDIR (default: a fresh mktemp -d, kept) holds the generated requests,
# decks, staged model manifests, reports and raw stdout.  Phases are
# resumable: set WORKDIR to a prior directory and a phase whose report.json
# exists with status pass is skipped.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CORNERS="$(cd "$HERE/.." && pwd)/corners"
WAIT_FOR_CAPACITY="${WAIT_FOR_CAPACITY:-600}"
WORKDIR="${WORKDIR:-$(mktemp -d -t lockdet-pinned303.XXXXXX)}"
DRY=0
if [ "${1:-}" = "--dry-run" ]; then DRY=1; fi
echo "[pinned303] WORKDIR=$WORKDIR" >&2

gen() { python3 -I "$HERE/batch_grid_pinned303.py" gen "$WORKDIR" "$1"; }

# shellcheck source=SCRIPTDIR/batch_submit.sh
source "$HERE/batch_submit.sh"  # submit <request dir> -> runs one klt sim, never falls back to local

passed() {  # passed <report.json>: status == pass
  python3 -c "import json,sys;sys.exit(0 if json.load(open(sys.argv[1]))['status']=='pass' else 1)" "$1"
}

phase() {  # phase <name>: gen, submit, one trtol=1 retry for errored units
  gen "$1"
  submit "$WORKDIR/$1"
  if [ "$DRY" = 1 ]; then return 0; fi
  python3 -I "$HERE/batch_grid_pinned303.py" retry "$WORKDIR" "$1"
  if [ -s "$WORKDIR/$1_retry/request.json" ]; then
    submit "$WORKDIR/$1_retry"
    if ! passed "$WORKDIR/$1_retry/report.json"; then
      echo "WARN: unit(s) failed even with trtol=1 in $1 -- see $WORKDIR/$1_retry/report.json; reduce emits NA row(s)" >&2
    fi
  fi
}

phase phase0
if [ "$DRY" = 1 ]; then
  echo "[pinned303] --dry-run: later phases depend on phase0/1 results and are generated only after them." >&2
  exit 0
fi
phase phase1
phase phase2
python3 -I "$HERE/batch_grid_pinned303.py" reduce "$WORKDIR" "$CORNERS"
echo "[pinned303] done; evidence in $WORKDIR, CSVs in $CORNERS" >&2
