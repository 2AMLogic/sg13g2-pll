#!/usr/bin/env bash
# sg13g2-pll :: sim/sg13cmos5l-klt-pex-signoff/run-klt-pex.sh (issue #152)
#
# Runs `klt pex` (single nominal corner, --backend local: one corner is a
# single-unit run that stays local; multi-corner grids go through `klt sim`
# corners/monte_carlo to the batch fleet and are NOT launched from here) for
# one block against the committed layout record, and writes the verbatim JSON
# envelope to reports/pex.<block>.json -- the file manifests/sg13g2-pll.json
# cites as item 7.
#
#   PDK_ROOT=<parent of ihp-sg13cmos5l> [KLT=<klt>] ./run-klt-pex.sh <block>
#   blocks: pfd cp loop_filter vco divider_chain lock_detector
#
# The coverage gate selects the published GDS for each block, including a
# single-block refresh. The runner uses that same selection before measuring.
set -euo pipefail
: "${PDK_ROOT:?set PDK_ROOT to the parent dir containing ihp-sg13cmos5l/}"
KLT="${KLT:-klt}"
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO="$(cd "$HERE/../.." && pwd)"
block="${1:?block}"
case "$block" in
  pfd)           reqs=(pfd);              pins=DN,FB,REF,UP,VDD,VSS ;;
  cp)            reqs=(cp_up cp_dn);      pins=DN,IBN,IBP,ICN,ICP,UP,VDD,VOUT,VSS ;;
  loop_filter)   reqs=(loop_filter);      pins=NZ,VCTRL,VSS ;;
  vco)           reqs=(vco);              pins=B0,B1,CLK,GND_VCO,VCTRL,VDD_VCO ;;
  divider_chain) reqs=(divider_chain);    pins=CKIN,CKIN_VCO,DIVOUT,FB,P0,P1,P2,P3,P4,P5,VDD_DIV,VSS ;;
  lock_detector) reqs=(lock_detector);    pins=DN,LOCK,UP,VDD,VSS ;;
  *) echo "unknown block $block" >&2; exit 2 ;;
esac
PDK_ROOT="$(CDPATH='' cd -- "$PDK_ROOT" && pwd -P)"
export PDK_ROOT
GDS="$(python3 -I "$REPO/manifests/check_pex_coverage.py" --root "$REPO" --print-gds "$block")"
[[ -f "$GDS" ]] || { echo "missing PEX input: $GDS" >&2; exit 2; }
# The schematic leg dut/pll_<block>.schematic.sp is regenerated from the design
# netlist by flatten-schematic.py (see the README); it is committed, not rebuilt here.
args=(); for r in "${reqs[@]}"; do args+=("sim/sg13cmos5l-klt-pex-signoff/requests/$r.request.json"); done
# PEX_WORK=<retained dir> keeps klt's own working directory (the extracted
# pll_<block>.pex.spice with parasitics, the per-side testbench copies) instead
# of deleting it, so a post-layout netlist can be archived for another bench.
work="${PEX_WORK:-$(mktemp -d)}"
report="$HERE/reports/pex.$block.json"
stage=$(mktemp -d "$HERE/reports/.pex.$block.XXXXXXXX")
candidate="$stage/pex.$block.json"
cleanup() {
  rm -rf "$stage"
  if [[ -z "${PEX_WORK:-}" ]]; then
    rm -rf "$work"
  fi
}
trap cleanup EXIT
cd "$REPO"
"$KLT" pex "$GDS" "${args[@]}" --deck sg13cmos5l --top "pll_$block" \
  --pdk ihp-sg13cmos5l --pdk-root "$PDK_ROOT" --pins "$pins" --backend local \
  --outdir "$work" -o "$work/pll_$block.pex.spice" --format json \
  > "$candidate"
mv -- "$candidate" "$report"
