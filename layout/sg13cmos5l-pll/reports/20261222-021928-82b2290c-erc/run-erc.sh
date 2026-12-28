#!/usr/bin/env bash
# cp supply ERC on the DR-010 Amendment 1 redraw of pll_cp (issue #683).
# Run from the repository root at 82b2290c with the repo's pinned build
# (layout/.venv/bin/klt = klt 0.8.0, klayout 0.30.12), against the GDS of
# layout record 20261222-020503-1db2f293. cp's well ties need the box
# selectors well_requires_boxes / well_excludes_boxes (klayout-tools#2540),
# which the 0.8.0 release carries; see
# layout/sg13cmos5l-pll/erc-supply-spec.pll_cp.md.
#
# The four other analog reports in this record are the #195 record's bytes,
# copied verbatim: their blocks' GDS are byte-identical in
# 20261222-020503-1db2f293, so those reads stay the same-input evidence for
# them (the reuse RECORD-011 made at #519's promotion).
#
# Exit 4 from `klt erc` is expected: the antenna half is not_checked because
# there is no sg13cmos5l antenna table (klayout-tools#1994/#2179). The
# connectivity verdict is in `erc_status`. Any exit other than 0/4 stops the
# script, except the deliberately recorded negative runs below.
set -euo pipefail

KLT="${KLT:-layout/.venv/bin/klt}"
REC=layout/sg13cmos5l-pll/reports/20261222-021928-82b2290c-erc
PREV=layout/sg13cmos5l-pll/reports/20261010-014035-a4ca1b8
GDS=layout/sg13cmos5l-pll/reports/20261222-020503-1db2f293
SPECS=layout/sg13cmos5l-pll
NEG="${TMPDIR:-/tmp}/erc-cp-683-negative"
mkdir -p "$NEG"

"$KLT" --version

# The four unchanged analog blocks: the #195 reads, verbatim.
for b in pfd loop_filter vco lock_detector; do
  cp "$PREV/erc.supply-spec.pll_${b}.json" "$REC/erc.supply-spec.pll_${b}.json"
  cmp "$PREV/erc.supply-spec.pll_${b}.json" "$REC/erc.supply-spec.pll_${b}.json"
done

rc=0
"$KLT" erc "$GDS/pll_cp.gds" "$SPECS/erc-supply-spec.pll_cp.json" \
  --top pll_cp --deck sg13cmos5l --format json > "$REC/erc.supply-spec.pll_cp.json" || rc=$?
if [ "$rc" -ne 0 ] && [ "$rc" -ne 4 ]; then
  echo "klt erc failed on pll_cp (exit $rc)" >&2
  exit 1
fi
echo "pll_cp: exit $rc"

# --- cp negative runs: the cp tie declaration is falsifiable ---------------
negative() {  # negative <spec> <out-name>
  local spec="$1" out="$2" rc=0
  "$KLT" erc "$GDS/pll_cp.gds" "$spec" --top pll_cp --deck sg13cmos5l --format json \
    > "$REC/$out" 2>&1 || rc=$?
  echo "negative $out: exit $rc"
  [ "$rc" -eq 3 ] || { echo "negative $out: expected exit 3, got $rc" >&2; exit 1; }
}
# (a) The #195 spec (the committed spec at 82b2290c~1, boxes for the previous
#     layout) on the redrawn GDS: both boxes now land on no well.
git show 82b2290c~1:layout/sg13cmos5l-pll/erc-supply-spec.pll_cp.json > "$NEG/issue-195-spec.json"
negative "$NEG/issue-195-spec.json" erc.negative-issue-195-spec.pll_cp.json
# (b) The current spec with the PSRC box moved onto a VDD well
#     (cp_pfet_w6_l0p3). Both box-selected ties must report erc.missing_tie.
jq '(.ties[0].well_excludes_boxes, .ties[1].well_requires_boxes) = [[288.6, 0.34, 304.36, 4.18]]' \
  "$SPECS/erc-supply-spec.pll_cp.json" > "$NEG/box-on-vdd-well.json"
negative "$NEG/box-on-vdd-well.json" erc.negative-box-on-vdd-well.pll_cp.json
# (c) The PSRC box moved off every well (the gap between the nfet and pfet
#     rows). Both box-selected ties are skipped (degenerate_well_selection)
#     and nwell_tap, excluding nothing, reports the PSRC well against VDD.
jq '(.ties[0].well_excludes_boxes, .ties[1].well_requires_boxes) = [[262, 0.34, 266, 4.38]]' \
  "$SPECS/erc-supply-spec.pll_cp.json" > "$NEG/box-on-no-well.json"
negative "$NEG/box-on-no-well.json" erc.negative-box-on-no-well.pll_cp.json

sha256sum "$GDS"/pll_{pfd,cp,loop_filter,vco,lock_detector}.gds \
  "$SPECS"/erc-supply-spec.pll_{pfd,cp,loop_filter,vco,lock_detector}.json
