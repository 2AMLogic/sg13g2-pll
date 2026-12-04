# shellcheck shell=bash
# sg13g2-pll :: shared `submit` for the lock-detector batch drivers (issue #607).
#
# This file is a *library*, not a standalone script: it must be `source`d by
# run_batch.sh, run_batch_db36732.sh and run_rerun328.sh through each driver's
# own $HERE, and defines one function:
#
#   submit <request dir>   runs one `klt sim`, never falls back to local
#
# It reads two variables the sourcing driver must already have set:
#
#   DRY                1 -> `klt sim --dry-run` only (writes <dir>/dryrun.json)
#   WAIT_FOR_CAPACITY  seconds passed as --wait-for-capacity in live mode
#
# A live-mode rc of 0 or 4 returns to the caller (4 = some unit errored, left
# to the driver's own retry tier); any other rc exits the sourcing driver with
# it.  A dry-run failure propagates as-is.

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
