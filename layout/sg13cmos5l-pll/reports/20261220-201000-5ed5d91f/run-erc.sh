#!/usr/bin/env bash
# Reproduce this record's two divider-chain `klt erc` reads (issue #519)
# against the GDS of layout record 20261220-195731-5ed5d91f (the
# cell-locality floorplan: a placement group per schematic cell and
# sub-block chunk).
#
# Run from the repository root with the pinned klt build installed
# (layout/requirements.txt: klayout-tools==0.8.0, klayout==0.30.12 -- the
# build .github/workflows/signoff.yml grades with; never the host klt):
#
#   KLT=layout/.venv/bin/klt \
#     layout/sg13cmos5l-pll/reports/20261220-201000-5ed5d91f/run-erc.sh
#
# Exit 4 from `klt erc` is expected. It means the antenna half is not_checked
# because there is no sg13cmos5l antenna table (klayout-tools#1994/#2179). The
# connectivity verdict is in `erc_status`. Any other non-zero exit stops the
# script.
set -euo pipefail

KLT="${KLT:-layout/.venv/bin/klt}"
REC=layout/sg13cmos5l-pll/reports/20261220-201000-5ed5d91f
GDS=layout/sg13cmos5l-pll/reports/20261220-195731-5ed5d91f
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
