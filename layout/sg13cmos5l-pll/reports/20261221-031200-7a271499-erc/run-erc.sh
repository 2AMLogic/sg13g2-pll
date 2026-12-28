#!/usr/bin/env bash
# Supply and well-tie ERC on the sized first stage's divider GDS (issue #519).
# Same committed specs as 20261220-144505-dab6b138, 20261220-201000-5ed5d91f and
# 20261220-215800-bdb16ce5-dirty.
set -euo pipefail
KLT="${KLT:-layout/.venv/bin/klt}"
REC=layout/sg13cmos5l-pll/reports/20261221-031200-7a271499-erc
GDS=layout/sg13cmos5l-pll/reports/20261221-030006-7a271499
SPECS=layout/sg13cmos5l-pll
"$KLT" --version
run() {  # run <spec-stem> <out-name>
  local spec="$1" out="$2" rc=0
  "$KLT" erc "$GDS/pll_divider_chain.gds" "$SPECS/$spec.json" --format json \
    > "$REC/$out" || rc=$?
  if [ "$rc" -ne 0 ] && [ "$rc" -ne 4 ]; then
    echo "klt erc failed on $spec (exit $rc)" >&2
    exit 1
  fi
  echo "$spec: exit $rc"
}
run erc-supply-spec erc.supply-spec.pll_divider_chain.json
run erc-welltie-check-spec erc.welltie-check.pll_divider_chain.json
sha256sum "$GDS/pll_divider_chain.gds" "$SPECS/erc-supply-spec.json" "$SPECS/erc-welltie-check-spec.json"
