#!/usr/bin/env bash
# sg13g2-pll :: sim/sg13cmos5l-closed-loop-lock/testbench/run_closed_loop_pfdfix_diag.sh
# (issue #50, Part of #16 -- root-cause investigation for the proposal
# deck's non-convergence)
#
# CONFIRMATORY closed-loop control run: re-runs Part B's own proposal deck
# (`tb_pll_proposal.sp.tmpl`, R1 x20 + behavioural divide-by-64, identical
# operating point to ../records/RECORD-001) with ONE change -- the `pfd`
# block is `pfd_fixed_diag.spice` (the diagnostic reset-chain patch
# `run_pfd_diag.sh` derives and documents, NOT the committed design) instead
# of the frozen ../netlist-snapshots/pfd.spice. Everything else (cp,
# resized loop_filter, vco, behavioural divider, operating point, PVT
# point, ideal-cap substitutions) is IDENTICAL to Part B.
#
# Mirrors ../records/RECORD-001's own precedent exactly: a short (400 ns),
# NOT-part-of-the-committed-testbench control run, compared point-by-point
# against Part B's own recorded ../corners/lock_trace_proposal.csv at the
# same timestamps -- the same comparison method that record's own
# UP/DN-pin-swap control run used.
#
#   export PDK_ROOT=/path/to/pdk/root
#   export PDK=ihp-sg13cmos5l
#   ./run_closed_loop_pfdfix_diag.sh
#
# Measured on the arm64-macOS host this diagnostic was produced on: ~400 s
# wall (same ~1 ns/s rate ../records/RECORD-001 "Why these durations"
# reports for this six-block netlist).

# shellcheck source=../../../design/lib/testbench-preamble.sh
source "$(cd "$(dirname "${BASH_SOURCE[0]}")/../../../design/lib" && pwd)/testbench-preamble.sh"

# shellcheck disable=SC2034  # consumed by proposal_diag_run.sh
DIAG_VARIANT="pfdfix"
# shellcheck disable=SC2034
OUT="$RECORD_DIR/corners/lock_trace_proposal_pfdfix.csv"
# shellcheck disable=SC2034
TSTOP_DEFAULT="400n"
# shellcheck disable=SC2034
TAVG0_DEFAULT="300n"
# shellcheck disable=SC2034
DIAG_BANNER="proposal + fixed-pfd"

# shellcheck source=SCRIPTDIR/proposal_diag_run.sh
source "$HERE/proposal_diag_run.sh"
