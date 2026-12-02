#!/usr/bin/env bash
# sg13g2-pll :: sim/sg13cmos5l-closed-loop-lock/testbench/run_closed_loop_cascbias.sh
# (issue #72, Part of #16 -- the REAL-cp re-run ../records/RECORD-004's own
# "What this does not bound" section says it does NOT deliver)
#
# Re-runs Part B's own proposal deck against the MITIGATED, transistor-level
# `cp` (../netlist-snapshots/cp_cascbias.spice -- the committed design after
# issue #72 / DR-006 added cp.sch's own high-swing cascode bias replica), NOT
# against an ideal behavioural substitute. Everything else -- `pfd` (the
# #56-corrected frozen snapshot), the R1 x20 loop filter, `vco`, the
# behavioural divide-by-64, `lock_detector`, the operating point, the PVT
# point and every ideal-cap substitution -- is IDENTICAL to Part B /
# ../records/RECORD-003 and to ../records/RECORD-004's own diagnostic, so the
# three traces are directly comparable at the same timestamps.
#
# The ONE interface difference from ../testbench/run.sh's Part B: `cp`'s
# IBP/ICP/IBN/ICN are current-input pins now, so this deck uses
# `tb_pll_proposal_cascbias.sp.tmpl` (four ideal @IREF@ current sources) in
# place of `tb_pll_proposal.sp.tmpl`'s testbench-local XMREF* voltage-bias
# replica. Neither the original Part B deck nor either existing diagnostic
# script is modified by this one -- they keep running against the as-drawn
# ../netlist-snapshots/cp.spice, so RECORD-001..004's reproduce commands are
# unaffected.
#
#   export PDK_ROOT=/path/to/pdk/root
#   export PDK=ihp-sg13cmos5l
#   ./run_closed_loop_cascbias.sh
#
# TSTOP/TAVG0 default to the SAME 2.5us/2.0-2.5us window RECORD-003's Part B
# and RECORD-004's diagnostic both used, so the final-20-cycle comparison is
# apples-to-apples against ../corners/lock_trace_proposal.csv and
# ../corners/lock_trace_proposal_icpeq.csv. Override with
# TSTOP_OVERRIDE/TAVG0_OVERRIDE for a quicker sanity pass.

# shellcheck source=../../../design/lib/testbench-preamble.sh
source "$(cd "$(dirname "${BASH_SOURCE[0]}")/../../../design/lib" && pwd)/testbench-preamble.sh"

# shellcheck disable=SC2034  # consumed by proposal_diag_run.sh
DIAG_VARIANT="cascbias"
# shellcheck disable=SC2034
OUT="$RECORD_DIR/corners/lock_trace_proposal_cascbias.csv"
# shellcheck disable=SC2034
TSTOP_DEFAULT="2500n"
# shellcheck disable=SC2034
TAVG0_DEFAULT="2000n"
# shellcheck disable=SC2034
DIAG_BANNER="proposal + mitigated (cascode-bias) real cp"

# shellcheck source=SCRIPTDIR/proposal_diag_run.sh
source "$HERE/proposal_diag_run.sh"
