#!/usr/bin/env bash
# sg13g2-pll :: sim/sg13cmos5l-lock-detector-window/testbench/run_rerun328.sh
# (issue #328, Part of #257)
#
# Batch-fleet driver for the lock_detector campaign run.sh runs locally.  Same
# grid, same templates, same reducers -- expressed as three `klt sim`
# deck-list requests (see batch_grid_rerun328.py's header for why deck-list rather than
# corner requests, and for the phase dependencies).  Nothing here ever calls
# ngspice directly; every simulation goes through `klt sim --backend batch`.
#
# Usage (no PDK_ROOT needed; decks carry the runner's own $PDK_ROOT):
#   ./run_rerun328.sh --dry-run             # generate + `klt sim --dry-run` phase0 only
#   ./run_rerun328.sh                       # RECORD-002's full grid -> corners/*_rerun328.*
#
# Writes only the `rerun328` suffix; run.sh's outputs, RECORD-001..007's files and the snapshots are never touched.
# Errored units get a trtol=1 retry, then a retry2 (trtol=1 itl4=5000 gmin=1e-11); a unit failing both is warned about and becomes an NA row in reduce.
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
DRY=0
if [ "${1:-}" = "--dry-run" ]; then DRY=1; fi
echo "[batch] WORKDIR=$WORKDIR" >&2

DRIVER="$HERE/batch_grid_rerun328.py"
gen() { python3 -I "$DRIVER" gen "$WORKDIR" "$1" "${NOM[@]}"; }

# shellcheck source=SCRIPTDIR/batch_submit.sh
source "$HERE/batch_submit.sh"  # submit <request dir>, passed <report>, phase <name> <fatal|retry2>

phase phase0 retry2
if [ "$DRY" = 1 ]; then
  echo "[batch] --dry-run: later phases depend on phase0/1 results and are generated only after them." >&2
  exit 0
fi
phase phase1 retry2
phase phase2 retry2
python3 -I "$DRIVER" reduce "$WORKDIR" "$CORNERS" "${NOM[@]}"
echo "[batch] done; evidence in $WORKDIR, CSVs in $CORNERS" >&2
