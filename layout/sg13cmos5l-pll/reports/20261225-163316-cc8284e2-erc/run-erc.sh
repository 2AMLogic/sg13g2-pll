#!/usr/bin/env bash
# Analog supply ERC paired with layout record 20261225-163316-cc8284e2 (the vco
# XBUF1 -> MBP1/MBN1 redraw, issue #356). Run from the repository root.
#
# Only pll_vco changed. The other analog blocks' GDS are byte-identical to
# record 20261222-020503-1db2f293, so their reports (and cp's negative runs)
# are copied verbatim from 20261222-021928-82b2290c-erc. pll_vco is re-run at
# the build and deck hash check_erc_coverage.py pins for it (klt e6284fbe62e2,
# klayout 0.30.12), in a throwaway uvx environment. Exit 4 is expected (no
# sg13cmos5l antenna table); the connectivity verdict is `erc_status`.
set -euo pipefail
REC=layout/sg13cmos5l-pll/reports/20261225-163316-cc8284e2-erc
PREV=layout/sg13cmos5l-pll/reports/20261222-021928-82b2290c-erc
for f in "$PREV"/erc.supply-spec.pll_{pfd,cp,loop_filter,lock_detector}.json "$PREV"/erc.negative-*.json; do
  cp "$f" "$REC/"
done
rc=0
uvx --from "git+https://github.com/2AMLogic/klayout-tools@e6284fbe62e2" --with "klayout==0.30.12" \
  klt erc layout/sg13cmos5l-pll/reports/20261225-163316-cc8284e2/pll_vco.gds \
  layout/sg13cmos5l-pll/erc-supply-spec.pll_vco.json --top pll_vco --deck sg13cmos5l --format json \
  > "$REC/erc.supply-spec.pll_vco.json" || rc=$?
[ "$rc" -eq 0 ] || [ "$rc" -eq 4 ]
