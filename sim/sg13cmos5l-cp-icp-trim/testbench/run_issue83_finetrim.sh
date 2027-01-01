#!/usr/bin/env bash
# sg13g2-pll :: sim/sg13cmos5l-cp-icp-trim/testbench/run_issue83_finetrim.sh
# (issue #83, Part of #16 -- closes the band=00/mid/f_ref=4.5MHz PM gap
# ../../sg13cmos5l-loop-bandwidth-pm/records/RECORD-002-r1-resize-full-fref-range.md
# left open)
#
# A TARGETED addition to the trim-code ladder ../testbench/run.sh already
# characterises (2.5/5/10/20/40/80 uA), NOT a re-run of that full campaign.
# ../corners/matrix.md's own trim-code row states the mechanism plainly:
# `cp.sch` has no on-chip unit-element trim array (design/README.md), so the
# "trim code" IS the mirror reference current an (not-yet-drawn) bias
# generator would deliver -- any value is a legitimate measurement, not a
# hardware-infeasible one. This script measures exactly ONE new code
# (3.75 uA, the arithmetic midpoint of the existing 2.5/5 uA codes) at
# exactly the ONE PVT point issue #83's gap needs (`mos_ss`/125 C/3.3 V --
# the "slow" bundle `../../sg13cmos5l-loop-bandwidth-pm/testbench/run.sh`
# maps to `band=00, mid interval, f_ref=4.5MHz`, the only bundle reachable at
# that operating point).
#
# Writes ../corners/results_issue83_finetrim.csv (same 7-column schema as
# ../corners/results.csv, kept in a SEPARATE file per this repo's
# append-only evidence convention -- ../corners/results.csv is not touched).
#
#   export PDK_ROOT=/path/to/pdk/root   # parent dir containing ihp-sg13cmos5l/
#   export PDK=ihp-sg13cmos5l
#   ./run_issue83_finetrim.sh

# shellcheck source=../../../design/lib/testbench-preamble.sh
source "$(cd "$(dirname "${BASH_SOURCE[0]}")/../../../design/lib" && pwd)/testbench-preamble.sh"

OUT_CSV="$RECORD_DIR/corners/results_issue83_finetrim.csv"

MOS="mos_ss"
TEMP="125"
VDD="3.3"
IREF="3.75u"

# Setup, the three UP/DN switch states at the point and the VDD/2 row are in
# the sampler this command shares with ./run.sh and ./run_issue79_finetrim.sh.
# shellcheck source=icp-midpoint-sampler.sh
source "$HERE/icp-midpoint-sampler.sh" "$OUT_CSV"

sample_icp_midpoint "$MOS" "$TEMP" "$VDD" "$IREF"

report_icp_csv
