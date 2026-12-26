#!/usr/bin/env bash
# sg13g2-pll :: submit_until_launched.sh (issue #514) -- submit one deck-list
# request to the batch fleet until a launch is admitted, then exit 0.
#
#   frontends/submit_until_launched.sh [--max-attempts N] REQUEST OUTDIR
#
# The shared fleet is often over its budgets for hours (stale launch
# reservations, a pile-up of waiting launches: 2AMLogic/2am#10101, #10172), and
# `klt sim --wait-for-capacity 600` waits once. This loops the `--submit-only`
# form: each pass uploads the request, waits up to 600 s for capacity and
# either launches (exit 0; klt's receipt is OUTDIR/batch-receipt.json and the
# job id is on stdout) or is refused with batch_no_capacity /
# batch_concurrency_cap, which the next pass retries. Any other failure ends
# the loop with klt's exit status; --max-attempts (default unbounded) bounds
# it. Nothing is simulated here: the fleet runs the decks; read the job back
# with `klt sim REQUEST --backend batch --attach <job id>` (see README.md).
set -uo pipefail

attempts=0
max_attempts=0
while [ "${1:-}" = "--max-attempts" ]; do
  max_attempts="${2:-}"
  if ! [[ "$max_attempts" =~ ^[0-9]+$ ]] || ! [ "$max_attempts" -gt 0 ] 2>/dev/null; then
    echo "submit_until_launched.sh: --max-attempts requires a positive integer" >&2
    exit 2
  fi
  shift 2
done
[ $# -eq 2 ] || { echo "usage: $0 [--max-attempts N] REQUEST OUTDIR" >&2; exit 2; }
request=$1
outdir=$2
mkdir -p "$outdir" || exit 1
attempt_stderr=$(mktemp "$outdir/.submit-stderr.XXXXXX") || exit 1
trap 'rm -f -- "$attempt_stderr"' EXIT

while :; do
  attempts=$((attempts + 1))
  receipt="$outdir/submit.json"
  klt sim "$request" --backend batch --submit-only --wait-for-capacity 600 \
      --format json -o "$outdir" >"$receipt" 2>"$attempt_stderr"
  rc=$?
  cat "$attempt_stderr" >>"$outdir/submit.log" || exit 1
  if [ "$rc" -eq 0 ]; then
    cat "$receipt"
    echo "submit_until_launched.sh: launched on attempt $attempts" >&2
    exit 0
  fi
  if ! grep -qE 'batch_no_capacity|batch_concurrency_cap' "$receipt" "$attempt_stderr"; then
    echo "submit_until_launched.sh: attempt $attempts failed (exit $rc) for a reason other than capacity" >&2
    exit "$rc"
  fi
  if [ "$max_attempts" -gt 0 ] && [ "$attempts" -ge "$max_attempts" ]; then
    echo "submit_until_launched.sh: $attempts attempt(s), every launch refused for capacity" >&2
    exit 1
  fi
done
