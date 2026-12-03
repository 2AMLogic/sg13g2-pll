#!/usr/bin/env bash
# sg13g2-pll :: sim/sg13g2-divider-repair-reverification/testbench/run.sh
# (issue #120, Part of #16 -- SG13G2 (non-port) divider chain: re-verification
# of the #112 repair ported to design/dff_tg_hv.sch, on the SG13G2 PDK itself)
#
#   export PDK_ROOT=/path/to/pdk/root   # parent dir containing ihp-sg13g2/
#   export PDK=ihp-sg13g2
#   ./run.sh                # everything
#   ./run.sh opconv hold    # only the named stages
#
# Stages: opconv hold func
#
# ---------------------------------------------------------------------------
# DUT, post-issue-#120
# ---------------------------------------------------------------------------
# `divider_chain.spice` is the committed design AS REPAIRED by issue #120:
# the SG13G2 (non-port) `dff_tg_hv`'s hold-path feedback now carries two
# inversions per latch (XIMF/XISF inserted; full-strength `inv_hv`, the
# gf180-pll dff_tg_3v3 fleet topology) plus the staggered XICKBB clock phase,
# verbatim-ported from the SG13CMOS5L port's #112 repair. It is the DUT for
# every claim this campaign makes. It is copied verbatim from the frozen
# ../netlist-snapshots/divider_chain_repaired.spice snapshot (frozen from
# design/netlist/divider_chain.spice by this record's own PR).
#
# This harness is the SG13G2 twin of the port's own
# sim/sg13cmos5l-divider-nrange-retiming/testbench/run.sh (#36/#112): both
# are thin wrappers over the same shared driver,
# sim/tools/divider-repair-run.sh (issue #593), with two deliberate scope
# reductions on this side, both stated here so the record can quote them:
#
#   1. PDK=ihp-sg13g2, not ihp-sg13cmos5l. The DUT netlist (ignoring
#      provenance comments) is byte-identical to the port's frozen
#      divider_chain_repaired.spice, and every model card + OSDI object this
#      all-MOS DUT loads (cornerMOShv.lib, sg13g2_moshv_*.lib, psp103*.osdi,
#      mosvar.osdi) is byte-identical between the two installed PDK trees --
#      RECORD-001 documents the exact diff commands that establish this. The
#      fresh runs below are therefore a same-numbers re-execution on the
#      SG13G2 tree itself, not a new modelling axis.
#   2. The port's `setup` and `retime` stages are NOT run here
#      (INCLUDE_RETIME_STAGES=0 below; naming them is a no-op). They
#      characterize the provisional sizing's retiming margin at the
#      top-of-band frequency -- a sizing property explicitly owed to the
#      future device-characterization campaign (DR-001), not a
#      repair-correctness property, and already measured for this identical
#      netlist+model combination by the port's RECORD-003 (Findings 4-5).
#      The stages this harness DOES run (opconv hold func) are exactly the
#      ones that verify the repair: bistability and division.
#
# ---------------------------------------------------------------------------
# Matrix: see ../corners/matrix.md. The port campaign's reduced 9-point PVT
# matrix (5 MOS corners x 27C/3.3V + temp extremes + supply extremes at
# mos_tt) -- the same shape, for the same compute-vs-coverage reason.
# No RES axis and no MOM-cap axis: the DUT is all-MOS (see matrix.md).
#
# Requires: ngspice on PATH, python3, PDK_ROOT/PDK resolving the installed
# ihp-sg13g2 tree.
#
# RESUME=1: append-mode for interrupted campaigns (inherited from the port's
# #112 campaign): each stage keeps an existing corners/*.csv and skips any
# per-corner/per-word row already present, so `RESUME=1 ./run.sh func` can be
# re-invoked until it completes. Default mode: fresh CSVs, every row
# regenerated.

# WORK pre-set from DIV120_WORK (debugging override -- reuse a caller-supplied
# work directory instead of a fresh mktemp -d that gets torn down on EXIT):
# design/lib/testbench-preamble.sh honors a non-empty pre-set WORK exactly
# this way.
# shellcheck disable=SC2034  # consumed by the sourced lib below, not this file
WORK="${DIV120_WORK:-}"
# shellcheck source=../../../design/lib/testbench-preamble.sh
source "$(cd "$(dirname "${BASH_SOURCE[0]}")/../../../design/lib" && pwd)/testbench-preamble.sh"

# What `./run.sh` with no arguments runs, and whether this bench carries the
# retiming-margin stages. It does not: see scope reduction 2 in the header.
# shellcheck disable=SC2034  # consumed by the sourced lib below, not this file
DEFAULT_STAGES=(opconv hold func)
# shellcheck disable=SC2034
INCLUDE_RETIME_STAGES=0

# shellcheck source=../../tools/divider-repair-run.sh
source "$(cd "$(dirname "${BASH_SOURCE[0]}")/../../tools" && pwd)/divider-repair-run.sh" "$@"
