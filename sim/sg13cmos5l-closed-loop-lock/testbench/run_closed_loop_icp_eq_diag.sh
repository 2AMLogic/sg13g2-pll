#!/usr/bin/env bash
# sg13g2-pll :: sim/sg13cmos5l-closed-loop-lock/testbench/run_closed_loop_icp_eq_diag.sh
# (issue #70 -- diagnostic for the ~9.18% static phase-error residual
# ../records/RECORD-003 measured in Part B after the #56 pfd fix)
#
# DIAGNOSTIC-ONLY closed-loop control run: re-runs Part B's own proposal
# deck (`tb_pll_proposal.sp.tmpl`, R1 x20 + behavioural divide-by-64,
# identical operating point to ../records/RECORD-003) with ONE change --
# the `cp` block is replaced by an IDEAL, exactly-symmetric behavioural
# charge pump (`cp` pin-compatible subckt built inline below, NOT read
# from ../netlist-snapshots/cp.spice) instead of the real transistor-level
# design. Everything else (pfd -- already the #56-corrected snapshot,
# resized loop_filter, vco, behavioural divider, operating point, PVT
# point, ideal-cap substitutions) is IDENTICAL to Part B / RECORD-003.
#
# This is the "ideal-source substitution, diagnostic-only" issue #70's own
# Scope item 1 asks for -- it does NOT modify design/sg13cmos5l/cp.sch or
# any committed netlist. The ideal `cp` sources exactly equal-magnitude
# UP/DN currents (10.208 uA -- the mean of ../../sg13cmos5l-cp-icp-trim's
# own measured |up|/|dn| magnitudes at the 10 uA trim code, mos_tt/27C:
# (10.04607 + 10.36930) / 2 = 10.20769 uA, rounded here to 10.208 uA),
# gated by ideal digital comparators on the UP/DN control nodes (threshold
# 1.65 V = VDD/2, the same threshold ../testbench/run_closed_loop_pfdfix_diag.sh's
# own extraction and this script's own extraction below both already use
# for REF/FB edge detection). Using the MEAN magnitude (rather than, say,
# the 10 uA trim-code nominal) keeps the average |Icp| the loop sees close
# to the real cp's own average, isolating the mismatch variable rather than
# also changing the loop's overall charge-pump gain.
#
#   export PDK_ROOT=/path/to/pdk/root
#   export PDK=ihp-sg13cmos5l
#   ./run_closed_loop_icp_eq_diag.sh
#
# TSTOP/TAVG0 default to the SAME 2.5us/2.0-2.5us window RECORD-003's own
# Part B used, so the final-20-cycle comparison below is apples-to-apples
# against RECORD-003's own baseline trace (../corners/lock_trace_proposal.csv).
# Override with TSTOP_OVERRIDE/TAVG0_OVERRIDE for a quicker sanity pass.

# shellcheck source=../../../design/lib/testbench-preamble.sh
source "$(cd "$(dirname "${BASH_SOURCE[0]}")/../../../design/lib" && pwd)/testbench-preamble.sh"

# shellcheck disable=SC2034  # consumed by proposal_diag_run.sh
DIAG_VARIANT="icpeq"
# shellcheck disable=SC2034
OUT="$RECORD_DIR/corners/lock_trace_proposal_icpeq.csv"
# shellcheck disable=SC2034
TSTOP_DEFAULT="2500n"
# shellcheck disable=SC2034
TAVG0_DEFAULT="2000n"
# shellcheck disable=SC2034
DIAG_BANNER="proposal + ideal-symmetric-cp"

# shellcheck source=SCRIPTDIR/proposal_diag_run.sh
source "$HERE/proposal_diag_run.sh"
