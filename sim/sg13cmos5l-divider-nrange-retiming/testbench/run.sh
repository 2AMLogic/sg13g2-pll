#!/usr/bin/env bash
# sg13g2-pll :: sim/sg13cmos5l-divider-nrange-retiming/testbench/run.sh
# (issue #36, Part of #16 -- SG13CMOS5L divider chain: functional N range +
# retiming margin, spec/porting-plan.md row 3; plus the divider's own average
# supply current, one of the three domains row 11 still needs)
# (issue #112 re-verification campaign: same harness, DUT now the REPAIRED
# committed design -- see the DUT section below and ../records/RECORD-003)
#
#   export PDK_ROOT=/path/to/pdk/root   # parent dir containing ihp-sg13cmos5l/
#   export PDK=ihp-sg13cmos5l
#   ./run.sh                # everything
#   ./run.sh opconv hold    # only the named stages
#
# Stages: opconv hold setup func retime
#
# ---------------------------------------------------------------------------
# DUT, post-issue-#112
# ---------------------------------------------------------------------------
# `divider_chain_repaired.spice` is the committed design AS REPAIRED by issue
# #112: `dff_tg_hv`'s hold-path feedback carries two inversions per latch
# (XIMF/XISF inserted; full-strength `inv_hv`, the gf180-pll dff_tg_3v3
# fleet topology) instead of the one-inversion self-biased loop RECORD-001
# Finding 2 bounded as non-functional. It is the DUT for every claim this
# campaign makes. It is copied verbatim from the frozen
# ../netlist-snapshots/divider_chain_repaired.spice snapshot (frozen from
# design/sg13cmos5l/netlist/divider_chain.spice by the #112 repair PR).
#
# The historical variants are retired from the sweep, not from the record:
# the as-committed-broken netlist stays frozen at
# ../netlist-snapshots/divider_chain.spice for RECORD-001's provenance, and
# the `fbfix` testbench-local derivation (a weak-keeper, DC-correctness-only
# proposal variant) is deleted below -- the committed design now embodies
# the structural fix, so a proposal variant has no separate question to
# answer. RECORD-001/RECORD-002 results are not re-run: the broken DUT's
# behaviour is already bounded there and re-running it would double this
# campaign's compute for zero new information.
#
# ---------------------------------------------------------------------------
# Matrix: see ../corners/matrix.md. 21 PVT points (5 MOS corners x 3 temps at
# the nominal 3.3 V rail, plus a +-10% supply sub-axis at mos_tt/mos_ss/mos_ff
# at 27 C) -- the same shape sg13cmos5l-cp-icp-trim uses, for the same reason.
# No RES axis and no MOM-cap axis: the DUT is all-MOS (see matrix.md).
#
# Requires: ngspice on PATH, python3, PDK_ROOT/PDK resolving the installed
# ihp-sg13cmos5l tree.
#
# RESUME=1: append-mode for interrupted campaigns. The #112 campaign's host
# reaped long-running detached ngspice trees roughly every 35-40 real minutes
# (twice, silently -- the exact fragility RECORD-001 Finding 4 described as
# "not reliably reproducible in this session's environment"); with RESUME=1
# each stage keeps an existing corners/*.csv and skips any per-corner/per-word
# row already present, so `RESUME=1 ./run.sh func` can be re-invoked until it
# completes. Default mode is unchanged: fresh CSVs, every row regenerated.
#
# The driver body -- .spiceinit, DUT staging, the PVT matrix, extract.py,
# subst, the runsp* ngspice wrappers and every stage -- is the shared
# sim/tools/divider-repair-run.sh library (issue #593), which the SG13G2 twin
# bench (sim/sg13g2-divider-repair-reverification) sources as well. This
# wrapper supplies only what is specific to this bench.

# WORK pre-set from DIV36_WORK (debugging override -- reuse a caller-supplied
# work directory instead of a fresh mktemp -d that gets torn down on EXIT):
# design/lib/testbench-preamble.sh honors a non-empty pre-set WORK exactly
# this way.
# shellcheck disable=SC2034  # consumed by the sourced lib below, not this file
WORK="${DIV36_WORK:-}"
# shellcheck source=../../../design/lib/testbench-preamble.sh
source "$(cd "$(dirname "${BASH_SOURCE[0]}")/../../../design/lib" && pwd)/testbench-preamble.sh"

# What `./run.sh` with no arguments runs, and whether this bench carries the
# retiming-margin stages: `setup` and `retime` read tb_dff_setup.sp.tmpl and
# tb_div_retime.sp.tmpl, which only this port bench has.
# shellcheck disable=SC2034  # consumed by the sourced lib below, not this file
DEFAULT_STAGES=(opconv hold setup func retime)
# shellcheck disable=SC2034
INCLUDE_RETIME_STAGES=1

# shellcheck source=../../tools/divider-repair-run.sh
source "$(cd "$(dirname "${BASH_SOURCE[0]}")/../../tools" && pwd)/divider-repair-run.sh" "$@"
