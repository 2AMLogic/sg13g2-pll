#!/usr/bin/env bash
# sg13g2-pll :: sim/sg13g2-vco-kvco-table/testbench/run.sh
# (issue #97 -- SG13G2 PVT-cornered sim campaign, the SG13G2 twin of
# sg13cmos5l-vco-kvco-table/ issue #23, Part of #16)
#
# Runs the open-loop VCO frequency-vs-VCTRL-vs-band-code sweep this record's
# ../records/RECORD-001 describes (spec/porting-plan.md row 1/4/5, the
# output band / Kvco-vs-band-code table), and writes the raw per-run results
# to ../corners/results.csv.
#
#   export PDK_ROOT=/path/to/pdk/root   # parent dir containing ihp-sg13g2/
#   export PDK=ihp-sg13g2
#   ./run.sh
#
# Matrix (see ../corners/matrix.md for the full rationale):
#   3 PVT bundles (typ/slow/fast) x 4 band codes (B0,B1 in {00,01,10,11}) x
#   5 VCTRL points (0.3/0.9/1.5/2.1/2.7 V) = 60 transient runs, at a fixed
#   3.3V supply (DR-002).
#
# Requires: ngspice on PATH, PDK_ROOT/PDK resolving the installed
# ihp-sg13g2 tree (same variables design/netlist.sh reads).

# shellcheck source=../../../design/lib/testbench-preamble.sh
source "$(cd "$(dirname "${BASH_SOURCE[0]}")/../../../design/lib" && pwd)/testbench-preamble.sh"

OUT_CSV="$RECORD_DIR/corners/results.csv"
DUT="$RECORD_DIR/netlist-snapshots/vco.spice"

# ---------------------------------------------------------------------------
# 0. OSDI preflight -- hard abort only, no --soft.
#
# Unlike the SG13CMOS5L sibling (whose cap_cmomi/cap_cmomf ship as prebuilt
# x86-64 ELF tracked files that can be the wrong architecture on an arm64
# host, sim/PORTING-osdi-host-arch.md), SG13G2's cap_cmim has NO OSDI object
# at all -- it is a plain SPICE .subckt (capacitors_mod.lib, resolved via
# cornerCAP.lib below), confirmed directly against the installed ihp-sg13g2
# tree. The four OSDI objects this script DOES load (psp103, psp103_nqs,
# mosvar, r3_cmc) are native BUILD PRODUCTS of the ihp-sg13g2 tree itself on
# every host that installed the PDK correctly, so this preflight stays a
# plain hard-abort call with no --soft names, mirroring
# sim/sg13g2-lock-detector-window/testbench/run.sh's identical preflight.
# ---------------------------------------------------------------------------
"$HERE/../../tools/check-osdi-arch.sh" --quiet \
  "$OSDI/psp103.osdi" "$OSDI/psp103_nqs.osdi" "$OSDI/mosvar.osdi" "$OSDI/r3_cmc.osdi"

cat > "$WORK/.spiceinit" <<EOF
osdi $OSDI/psp103.osdi
osdi $OSDI/psp103_nqs.osdi
osdi $OSDI/mosvar.osdi
osdi $OSDI/r3_cmc.osdi
EOF

# 3 correlated PVT bundles, not the full 5(mos) x 3(res) x 3(cap) x 3(temp)
# cross product -- see ../corners/matrix.md for the explicit subset
# rationale (mirrors the SG13CMOS5L sibling's own 3-bundle convention, with
# a cap_cmim process corner bundled in as this PDK's third axis).
#   name   mos-corner  res-corner  temp  cap-corner
BUNDLES=(
  "typ  mos_tt res_typ 27 cap_typ"
  "slow mos_ss res_wcs 125 cap_wcs"
  "fast mos_ff res_bcs -40 cap_bcs"
)

echo "pvt_bundle,mos_corner,res_corner,cap_corner,temp_c,band_code,vctrl_v,period_s,freq_hz" > "$OUT_CSV"

# shellcheck source=../../tools/vco-kvco-sweep.sh
source "$HERE/../../tools/vco-kvco-sweep.sh"
