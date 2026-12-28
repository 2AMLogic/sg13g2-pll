# shellcheck shell=bash
# sg13g2-pll :: shared phase execution for the lock-detector batch drivers
# (issues #607, #739).
#
# This file is a *library*, not a standalone script: it must be `source`d by
# run_batch.sh, run_batch_db36732.sh and run_rerun328.sh through each driver's
# own $HERE, and defines three functions:
#
#   submit <request dir>          runs one `klt sim`, never falls back to local
#   passed <report.json>          report status == pass
#   phase <name> <fatal|retry2>   gen, submit and the first retry of one phase
#
# It reads variables the sourcing driver must already have set:
#
#   DRY                1 -> `klt sim --dry-run` only (writes <dir>/dryrun.json)
#   WAIT_FOR_CAPACITY  seconds passed as --wait-for-capacity in live mode
#   WORKDIR            the phases' request, deck, report and raw-output tree
#   DRIVER             the driver's own Python module (its gen / retry / retry2)
#
# and calls the sourcing driver's own `gen <name>`.  The driver keeps its own
# phase list and reducer.
#
# `submit`: a live-mode rc of 0 or 4 returns to the caller (4 = some unit
# errored, left to the retry tier); any other rc exits the sourcing driver with
# it.  A dry-run failure propagates as-is.
#
# `phase` generates and submits the primary request and stops there after a
# dry run.  In live mode it runs the driver's `retry` and, when that writes a
# request, submits it as the first retry.  What happens to a unit that fails
# the first retry is chosen at each call site:
#
#   fatal    exit 1 (run_batch.sh, run_batch_db36732.sh)
#   retry2   the driver's `retry2` tier is generated and submitted; units still
#            failing are warned about, not fatal (run_rerun328.sh)

submit() {  # submit <request dir>  -> runs one klt sim, never falls back to local
  local d="$1"
  if [ "$DRY" = 1 ]; then
    klt sim --dry-run --backend batch "$d/request.json" -o "$d/out" --format json >"$d/dryrun.json"
    echo "[batch] dry-run OK: $d" >&2
    return 0
  fi
  if [ -s "$d/report.json" ] && [ "$(python3 -c "import json,sys;print(json.load(open(sys.argv[1]))['status'])" "$d/report.json")" = pass ]; then
    echo "[batch] $d already complete, skipped" >&2; return 0
  fi
  # exit 4 = some unit errored (handled by the trtol retry below); anything else >0 is fatal.
  # A refused submit (batch_no_capacity after the wait, etc.) is reported, NOT run locally.
  set +e
  klt sim --backend batch --wait-for-capacity "$WAIT_FOR_CAPACITY" "$d/request.json" \
    -o "$d/out" --format json --report-out "$d/report.json" >"$d/stdout.json" 2>"$d/stderr.log"
  local rc=$?
  set -e
  if [ "$rc" -ne 0 ] && [ "$rc" -ne 4 ]; then
    echo "ERROR: klt sim batch submit failed (rc=$rc) for $d -- see $d/stderr.log." >&2
    echo "       Report this error; do NOT fall back to running the grid locally." >&2
    tail -5 "$d/stderr.log" >&2 || true
    exit "$rc"
  fi
  grep -o '"job_id": *"[^"]*"' "$d/report.json" | head -1 | sed 's/^/[batch] /' >&2 || true
}

passed() {  # passed <report.json>: status == pass
  python3 -c "import json,sys;sys.exit(0 if json.load(open(sys.argv[1]))['status']=='pass' else 1)" "$1"
}

phase() {  # phase <name> <fatal|retry2>: gen, submit, one trtol=1 retry, then the chosen second retry
  local name="$1" second="${2:-}"
  case "$second" in
    fatal|retry2) ;;
    *) echo "phase: second-retry choice must be fatal or retry2, got '${second:-<unset>}' for $name" >&2; return 2 ;;
  esac
  gen "$name"
  submit "$WORKDIR/$name"
  if [ "$DRY" = 1 ]; then return 0; fi
  python3 -I "$DRIVER" retry "$WORKDIR" "$name"
  if [ -s "$WORKDIR/${name}_retry/request.json" ]; then
    submit "$WORKDIR/${name}_retry"
    if ! passed "$WORKDIR/${name}_retry/report.json"; then
      case "$second" in
        fatal)
          echo "ERROR: unit(s) failed even with trtol=1 in $name -- see $WORKDIR/${name}_retry/report.json" >&2
          exit 1 ;;
        retry2)
          # A unit failed the first retry, so retry2 has at least one deck to submit.
          python3 -I "$DRIVER" retry2 "$WORKDIR" "$name"
          submit "$WORKDIR/${name}_retry2"
          if ! passed "$WORKDIR/${name}_retry2/report.json"; then
            # Not fatal: a unit failing every tier becomes an NA row in `reduce`
            # (batch_grid_rerun328.py _ladder_params).  A failed submit still exits above.
            echo "WARN: unit(s) failed every solver tier in $name -- see $WORKDIR/${name}_retry2/report.json; reduce emits NA row(s)" >&2
          fi ;;
      esac
    fi
  fi
}
