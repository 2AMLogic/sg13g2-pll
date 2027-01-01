#!/usr/bin/env bash
# sg13g2-pll :: sim/sg13cmos5l-cp-icp-trim/testbench/run.sh
# (issue #27, Part of #16 -- SG13CMOS5L closed-loop PVT campaign)
#
# Runs the charge-pump DC characterisation this record's ../records/RECORD-001
# describes (spec/porting-plan.md row 6/6a's Icp-trim mechanism, and the
# up/down mismatch data row 10's reference-spur derivation needs), and writes
#   ../corners/results.csv     -- Icp at VOUT = VDD/2, one row per run
#   ../corners/compliance.csv  -- the full Icp-vs-VOUT sweep at the nominal
#                                 trim code (Iref = 10 uA), same PVT points
#
#   export PDK_ROOT=/path/to/pdk/root   # parent dir containing ihp-sg13cmos5l/
#   export PDK=ihp-sg13cmos5l
#   ./run.sh
#
# Requires: ngspice on PATH, python3, PDK_ROOT/PDK resolving the installed
# ihp-sg13cmos5l tree (same variables design/sg13cmos5l/netlist.sh reads).
#
# Matrix (see ../corners/matrix.md for the full rationale): 5 MOS corners x
# 3 temperatures at the nominal 3.3 V supply, plus a 2-point supply sub-axis
# at mos_tt/27C, x 6 trim codes x 3 UP/DN switch states.

# shellcheck source=../../../design/lib/testbench-preamble.sh
source "$(cd "$(dirname "${BASH_SOURCE[0]}")/../../../design/lib" && pwd)/testbench-preamble.sh"

OUT_CSV="$RECORD_DIR/corners/results.csv"
OUT_COMP="$RECORD_DIR/corners/compliance.csv"

# PVT points: "mos_corner temp_c vdd_v". cp.spice contains no resistor, so
# cornerRES.lib has nothing to act on and no resistor-corner axis applies
# (stated explicitly rather than silently dropped -- see ../corners/matrix.md).
PVT=(
  "mos_tt 27  3.3"
  "mos_tt 125 3.3"
  "mos_tt -40 3.3"
  "mos_ss 27  3.3"
  "mos_ss 125 3.3"
  "mos_ss -40 3.3"
  "mos_ff 27  3.3"
  "mos_ff 125 3.3"
  "mos_ff -40 3.3"
  "mos_sf 27  3.3"
  "mos_sf 125 3.3"
  "mos_sf -40 3.3"
  "mos_fs 27  3.3"
  "mos_fs 125 3.3"
  "mos_fs -40 3.3"
  "mos_tt 27  3.0"
  "mos_tt 27  3.6"
)

# Trim codes: a binary ladder of mirror reference currents. `cp.sch` has no
# unit-element trim array of its own (design/README.md), so the trim code IS
# the reference current the (not-yet-drawn) bias generator would deliver --
# see ../records/RECORD-001 for that boundary.
IREFS=(2.5u 5u 10u 20u 40u 80u)

# Setup, the three UP/DN switch states at each point and the VDD/2 row are in
# the sampler this command shares with the two fine-trim commands. Naming
# OUT_COMP is what requests the compliance curve at the nominal trim code.
# shellcheck source=icp-midpoint-sampler.sh
source "$HERE/icp-midpoint-sampler.sh" "$OUT_CSV" "$OUT_COMP"

for pvt in "${PVT[@]}"; do
  read -r mos temp vdd <<< "$pvt"
  for iref in "${IREFS[@]}"; do
    sample_icp_midpoint "$mos" "$temp" "$vdd" "$iref"
  done
done

report_icp_csv
