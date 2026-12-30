# shellcheck shell=bash
# sg13g2-pll :: shared driver for the two divider-repair testbenches --
# sim/sg13cmos5l-divider-nrange-retiming/testbench/run.sh (#36/#112, the
# port) and sim/sg13g2-divider-repair-reverification/testbench/run.sh (#120,
# its SG13G2 twin) -- issue #593. The twin was a verbatim copy of the port
# driver minus two stages; this file is that shared body, collapsed once.
#
# This file is a *library*, not a standalone script: it must be `source`d by
# a thin bench wrapper (a testbench/run.sh) that does the following, in this
# order, at its own top level:
#
#   WORK="${DIV36_WORK:-}"     the bench's debugging-override work dir, if
#                              any, set BEFORE the preamble (the preamble
#                              honors a non-empty pre-set WORK)
#   source .../design/lib/testbench-preamble.sh
#                              directly from the wrapper -- the preamble
#                              locates its caller via ${BASH_SOURCE[1]}, so
#                              HERE/RECORD_DIR resolve to the wrapper's own
#                              testbench/ and bench directory only when the
#                              wrapper itself sources it. Never source the
#                              preamble from this file.
#   DEFAULT_STAGES=(...)       what `./run.sh` with no arguments runs
#   INCLUDE_RETIME_STAGES=0|1  whether the bench carries the retiming-margin
#                              stages `setup` and `retime` (they need
#                              tb_dff_setup.sp.tmpl / tb_div_retime.sp.tmpl,
#                              which only the port bench has). With 0 those
#                              two stages are a no-op even when named.
#   source .../sim/tools/divider-repair-run.sh "$@"
#
# Everything else is bench-invariant and lives here: the .spiceinit OSDI
# list, DUT staging from <bench>/netlist-snapshots/divider_chain_repaired
# .spice, the reduced 9-point PVT matrix, extract.py, subst(), the runsp*
# ngspice wrappers and the stages themselves. Stages: opconv hold func, plus
# setup retime when INCLUDE_RETIME_STAGES=1. Every path a stage touches is
# derived from the wrapper's HERE/RECORD_DIR, so each bench reads its own
# templates and frozen snapshot and writes its own corners/*.csv.
#
# Requires: ngspice on PATH, python3, PDK_ROOT/PDK resolving the installed
# PDK tree.
#
# RESUME=1: append mode for interrupted campaigns. The #112 campaign's host
# reaped long-running detached ngspice trees roughly every 35-40 real minutes
# (twice, silently -- the exact fragility RECORD-001 Finding 4 described as
# "not reliably reproducible in this session's environment"); with RESUME=1
# the func and retime stages keep an existing corners/*.csv and skip any
# per-corner/per-word row already present, so `RESUME=1 ./run.sh func` can be
# re-invoked until it completes. Default mode is unchanged: fresh CSVs, every
# row regenerated. (opconv, hold and setup always regenerate their CSV.)

if [[ "${BASH_SOURCE[0]}" == "${0}" ]]; then
  echo "ERROR: sim/tools/divider-repair-run.sh must be sourced by a" >&2
  echo "       divider-repair testbench run.sh wrapper, not executed" >&2
  echo "       directly." >&2
  exit 1
fi

# The wrapper contract (see above). HERE/RECORD_DIR/WORK/OSDI exist only after
# design/lib/testbench-preamble.sh has run in the wrapper's own frame.
: "${HERE:?divider-repair-run.sh: HERE must be set by the wrapper (it must source design/lib/testbench-preamble.sh first)}"
: "${RECORD_DIR:?divider-repair-run.sh: RECORD_DIR must be set by the wrapper (it must source design/lib/testbench-preamble.sh first)}"
: "${WORK:?divider-repair-run.sh: WORK must be set by the wrapper (it must source design/lib/testbench-preamble.sh first)}"
: "${OSDI:?divider-repair-run.sh: OSDI must be set by the wrapper (it must source design/lib/testbench-preamble.sh first)}"
: "${PDK_ROOT:?divider-repair-run.sh: PDK_ROOT must be set to the parent dir containing the ihp-<pdk> tree (see the wrapper run.sh header)}"
: "${PDK:?divider-repair-run.sh: PDK must be set to the ihp-<pdk> tree under PDK_ROOT (see the wrapper run.sh header)}"
: "${DEFAULT_STAGES[@]:?divider-repair-run.sh: DEFAULT_STAGES must be set by the wrapper}"

set -euo pipefail

# Only the MOS models are needed: the DUT expands to sg13_hv_nmos/sg13_hv_pmos
# instances and nothing else. No cap_cmomi/cap_cmomf OSDI is loaded because no
# such instance exists anywhere under `divider_chain`.
cat > "$WORK/.spiceinit" <<EOF
osdi $OSDI/psp103.osdi
osdi $OSDI/psp103_nqs.osdi
osdi $OSDI/mosvar.osdi
EOF

# The DUT is the sourcing bench's own frozen post-repair snapshot; the
# wrapper's header says which repair froze it and which record bounds it.
cp "$RECORD_DIR/netlist-snapshots/divider_chain_repaired.spice" "$WORK/divider_chain.spice"

# "mos_corner temp_c vdd". A one-factor-at-a-time reduced matrix (9 points:
# nominal + each MOS process corner @27C/3.3V + nominal-process temp
# extremes + nominal-process supply extremes), NOT the 21-point full cross
# product an earlier draft of this driver carried. See the bench's own
# corners/matrix.md "Why a reduced 9-point matrix" for the reason (the
# campaign's own ngspice runs are compute-bound, not modelling-bound) and for
# which axis combinations this leaves unswept.
PVT=(
  "mos_tt 27 3.3"
  "mos_ss 27 3.3" "mos_ff 27 3.3" "mos_sf 27 3.3" "mos_fs 27 3.3"
  "mos_tt -40 3.3" "mos_tt 125 3.3"
  "mos_tt 27 2.97" "mos_tt 27 3.63"
)
# Reduced further still for the `setup` stage (see the setup stage below):
# the 3 bundles that bracket flop speed (nominal, slowest, fastest) rather
# than all 9 -- the port bench's corners/matrix.md "Why `setup` uses only 3
# of the 9 points". Consumed only when INCLUDE_RETIME_STAGES=1.
PVT_SETUP=(
  "mos_tt 27 3.3" "mos_ss 125 3.3" "mos_ff -40 3.3"
)
VARIANTS=("repaired:divider_chain.spice")

# Measured top-of-band VCO frequency, from
# sim/sg13cmos5l-vco-kvco-table/records/RECORD-001 (fast bundle, band 11,
# VCTRL=2.7 V): 1562.0 MHz -> 640.20512 ps. Input to the `setup` and `retime`
# stages only.
TPER_TOB=640.20512e-12
# Functional/N-range sweep clock: 100 MHz low-frequency baseline, 15.6x below
# the top-of-band frequency above, so speed is provably not the limit here.
# See the bench's own corners/matrix.md for why the *cost* of a divider
# transient is set by the number of CKIN cycles (= N x periods observed),
# not by the clock frequency.
TPER_100=10.0e-9

# The extractor is a file, not a heredoc: a heredoc occupies stdin, which
# would shadow the piped ngspice output it is supposed to read.
cat > "$WORK/extract.py" <<'PY'
import re, sys
txt = sys.stdin.read()
keys = sys.argv[1:]
out = []
for k in keys:
    m = re.search(rf"^{k}\s*=\s*(\S+)", txt, re.M)
    v = m.group(1) if m else "NA"
    try:
        float(v)
    except ValueError:
        v = "NA"
    out.append(v)
print(",".join(out))
PY

subst() {  # subst <template> <outfile> <key=value>...
  local tmpl="$1" out="$2"; shift 2
  local sedargs=()
  for kv in "$@"; do sedargs+=(-e "s|@${kv%%=*}@|${kv#*=}|g"); done
  # @PDK_ROOT@/@PDK@ (issue #61): every template `.lib`s the PDK model
  # tree, and ngspice's `.lib` parser does not expand shell/OS environment
  # variables -- the path has to be a real filesystem path by the time
  # ngspice parses the deck. Applied here, once, rather than at each of the
  # four call sites below, so no future template addition can forget it.
  sedargs+=(-e "s|@PDK_ROOT@|$PDK_ROOT|g" -e "s|@PDK@|$PDK|g")
  sed "${sedargs[@]}" "$tmpl" > "$out"
}

# ---------------------------------------------------------------------------
# ngspice invocation wrapper (issue #61, matching the fix pattern PR #58
# landed for the sibling sg13cmos5l-lock-detector-window dir under issue #54).
#
# Two things this fixes: a way for a deck to die fatally, and the way that
# death was previously swallowed into a silent `NA` row indistinguishable
# from a genuine "the measurement did not resolve" result.
#
#  1. The templates no longer carry a literal `$PDK_ROOT/$PDK` into their
#     `.lib` lines; the driver substitutes @PDK_ROOT@/@PDK@ with the resolved
#     filesystem path before ngspice ever parses the deck. ngspice's netlist
#     parser only resolves such a `$VAR` if the variable is present in
#     ngspice's own process environment -- a deck whose PDK path is spelled
#     that way dies with `Error: Cannot read environmental variable PDK_ROOT`
#     the moment it is run with PDK_ROOT merely set and not exported.
#
#  2. runsp captures stderr instead of discarding it (2>/dev/null) and
#     distinguishes a `timeout`-killed run (exit 124, or 137 if TERM did not
#     land and the shell escalates to KILL -- the *documented, intentional*
#     fate of the `opconv` stage's bare `op` analysis on the as-drawn design,
#     see the port bench's records/RECORD-001 Finding 1) from any OTHER
#     non-zero ngspice exit, which is treated as a fatal deck error and
#     aborts the campaign with the captured stderr printed, instead of
#     silently degrading to an "NA" row.
# ---------------------------------------------------------------------------
# Resume-mode row probe (#112 campaign): true iff a data row matching the
# anchored extended regex already exists in the CSV. Used only under
# RESUME=1 (see the header's resume note); a fresh default-mode run truncates
# each stage's CSV and regenerates every row.
row_exists() {  # row_exists <csv> <anchored-ere>
  [[ -f "$1" ]] && grep -qE "$2" "$1"
}

# runsp_tol: the `tol` stage's failure-tolerant twin of runsp. A tolerance
# cross-check's 5e-3 arm is EXPECTED to collapse on this DUT (the port
# bench's RECORD-003 Finding 2) -- that failure is the datum, so it is
# recorded as an NA row instead of aborting the campaign the way a real deck
# error elsewhere correctly does.
runsp_tol() {  # runsp_tol <deckfile> ; echoes ngspice stdout, never fatal
  local deck="$1"
  local err="$WORK/${deck}.err"
  local out rc=0
  out="$( cd "$WORK" && timeout "${NGSPICE_TIMEOUT:-150}" ngspice -b "$deck" 2>"$err" )" || rc=$?
  if [ "$rc" -ne 0 ]; then
    echo "[runsp_tol] ${deck}: rc=${rc} (tolerated -- failure recorded as data)" >&2
  fi
  printf '%s\n' "$out"
}

runsp() {  # runsp <deckfile> ; echoes ngspice stdout; fatal on a real error
  local deck="$1"
  local err="$WORK/${deck}.err"
  local out rc=0
  # `|| rc=$?` (not a bare assignment) is deliberate: under `set -e`, a plain
  # `out="$(...)"` whose command substitution exits non-zero would abort the
  # whole script right here, before the timeout-vs-error check below ever
  # runs. Routing the failure through `||` keeps that check reachable.
  out="$( cd "$WORK" && timeout "${NGSPICE_TIMEOUT:-150}" ngspice -b "$deck" 2>"$err" )" || rc=$?
  if [ "$rc" -eq 124 ] || [ "$rc" -eq 137 ]; then
    # Documented, tolerated timeout (see header above) -- not a deck error.
    echo "[runsp] ${deck}: timed out after ${NGSPICE_TIMEOUT:-150}s (rc=${rc}), continuing" >&2
  elif [ "$rc" -ne 0 ]; then
    echo "ERROR: ngspice exited non-zero (rc=${rc}) for ${deck}:" >&2
    cat "$err" >&2
    exit "$rc"
  fi
  printf '%s\n' "$out"
}

# ---------------------------------------------------------------------------
# runsp_opconv: the `opconv` stage's own wrapper, deliberately NOT `runsp`
# (issue #61, found while re-verifying this fix -- not anticipated by the
# issue's own suggested-work text, which assumed every non-timeout failure
# was a deck bug).
#
# Unlike hold/setup/func/retime, `opconv` (see its stage header below) is
# MEASURING op-convergence itself: a failed `.op` analysis --
# `Error: Transient op failed, timestep too small` after gmin/source
# stepping both fail -- is the SUBSTANTIVE result this stage records
# (`converged=no`), not a deck bug, and must never abort the campaign; that
# is exactly what the pre-existing `|| true` below was already for, and
# stays true after this fix.
#
# What WAS a real bug: that failure path prints its diagnostic messages
# (`Warning: ... stepping failed`, `Error: Transient op failed`) to
# ngspice's STDERR, and the old `2>/dev/null` discarded them before the
# note-classification `grep` a few lines down ever saw them -- so a fast
# (order-90s), well-diagnosed OP failure and an actual 150s `timeout` kill
# were both misclassified identically as `note=no-message-before-timeout`,
# even though only one of them is actually a timeout. Merging stderr back
# into the text the classifier reads (not discarding it) is the fix; this
# wrapper is intentionally still never fatal.
# ---------------------------------------------------------------------------
runsp_opconv() {  # runsp_opconv <deckfile> ; echoes merged stdout+stderr, never fatal
  local deck="$1"
  local err="$WORK/${deck}.err"
  local out rc=0
  out="$( cd "$WORK" && timeout "${NGSPICE_TIMEOUT:-150}" ngspice -b "$deck" 2>"$err" )" || rc=$?
  if [ "$rc" -eq 124 ] || [ "$rc" -eq 137 ]; then
    echo "[runsp_opconv] ${deck}: timed out after ${NGSPICE_TIMEOUT:-150}s (rc=${rc})" >&2
  elif [ "$rc" -ne 0 ]; then
    echo "[runsp_opconv] ${deck}: ngspice exited non-zero (rc=${rc}) -- non-fatal for this stage, stderr follows:" >&2
    cat "$err" >&2
  fi
  printf '%s\n' "$out"
  cat "$err"
}

# `./run.sh <stage>...` runs only the named stages; no arguments runs the
# wrapper's DEFAULT_STAGES.
STAGES=("$@")
if [ ${#STAGES[@]} -eq 0 ]; then STAGES=("${DEFAULT_STAGES[@]}"); fi
want() { for s in "${STAGES[@]}"; do [ "$s" = "$1" ] && return 0; done; return 1; }

# ===========================================================================
# STAGE opconv -- does a DC operating point exist at all?
# ===========================================================================
# The block has no reset pin. This stage records, as data rather than as an
# anecdote, whether ngspice can find an OP for the whole chain (a) with no
# initial condition at all, (b) with the .ic symmetry break the other decks
# use -- for both DUT variants. Nothing else in this record is meaningful if
# an OP cannot be established, so it runs first.
if want opconv; then
  OUT="$RECORD_DIR/corners/opconv.csv"
  echo "variant,ic,converged,note" > "$OUT"
  for v in "${VARIANTS[@]}"; do
    vname="${v%%:*}"; vnet="${v#*:}"
    for ic in none applied; do
      deck="$WORK/op_${vname}_${ic}.sp"
      {
        echo "* OP-convergence probe -- $vname, ic=$ic"
        # Resolved bash variables, not escaped $PDK_ROOT/$PDK (issue #61):
        # this deck is generated straight from bash `echo`, not a
        # sed-substituted @PDK_ROOT@/@PDK@ template, so writing the escaped
        # form here would hand ngspice's `.lib` parser a literal shell-style
        # `$VAR` it cannot expand -- it only resolves such a `$VAR` from its
        # own process environment, which is exactly the bug this issue
        # fixes. Expanding the path here, before it ever reaches ngspice,
        # is the local equivalent of that token substitution.
        echo ".lib $PDK_ROOT/$PDK/libs.tech/ngspice/models/cornerMOShv.lib mos_tt"
        echo ".option scale=1 temp=27"
        echo ".global sub!"
        echo ".include $vnet"
        echo "Vdd vdd 0 dc 3.3"
        echo "Vsub sub! 0 dc 0"
        echo "Vck ck 0 dc 0"
        for i in 0 1 2 3 4 5; do echo "Vp$i p$i 0 dc 0"; done
        echo "Xdiv ck ck p0 p1 p2 p3 p4 p5 fb divout vdd 0 divider_chain"
        if [ "$ic" = applied ]; then
          for d in 0 1 2 3 4 5; do
            echo ".ic v(xdiv.xd$d.xdffq.m)=0 v(xdiv.xd$d.xdffq.s)=0 v(xdiv.xd$d.xdffm.m)=0 v(xdiv.xd$d.xdffm.s)=0"
          done
          echo ".ic v(xdiv.xfrt.m)=0 v(xdiv.xfrt.s)=0"
        fi
        echo ".control"
        echo "op"
        echo "print v(divout) v(fb)"
        echo ".endc"
        echo ".end"
      } > "$deck"
      log="$(runsp_opconv "$(basename "$deck")")"
      if echo "$log" | grep -qiE "doAnalyses: iteration limit reached|no convergence|singular matrix|Transient op failed"; then
        conv=no
      # `print v(divout) v(fb)` (above) is what ngspice actually echoes back
      # -- literally `v(divout) = <value>`, never a bare `divout = <value>`.
      # The previous `^divout\s` pattern could never match that, so the
      # `conv=yes` branch was structurally unreachable and every corner
      # silently fell through to the `else` below regardless of whether OP
      # actually converged (found while re-verifying issue #61 with stderr
      # now visible: the `fbfix` variant's OP genuinely converges --
      # `Note: Dynamic gmin stepping completed`, printing a real
      # `v(divout)`/`v(fb)` value -- but pre-fix opconv.csv recorded it as
      # `converged=no` regardless). See the port bench's records/RECORD-002.
      elif echo "$log" | grep -qE "^v\(divout\)"; then
        conv=yes
      else
        conv=no
      fi
      # `grep -oiE ... | head -1 | tr -d ','` exits 1 (no match) whenever
      # none of the four listed phrases appears -- true both for a clean
      # convergence AND for a bare `timeout` kill (the process is killed
      # before printing any of these specific messages; see runsp_opconv's
      # own comment, which also explains why those phrases now reliably
      # appear in $log for a genuine OP failure that stderr previously hid --
      # issue #61). Under `set -o pipefail` that non-zero would otherwise
      # abort the whole campaign via `set -e` at this assignment -- the
      # root cause this record's own predecessor attempt hit (0 rows ever
      # written to opconv.csv). The trailing `|| true` is the fix.
      note="$(echo "$log" | grep -oiE "iteration limit reached|singular matrix|gmin stepping failed|source stepping failed|transient op failed|timestep too small" | head -1 | tr -d ',' || true)"
      if [ -z "$note" ]; then
        if [ "$conv" = yes ]; then note="ok"; else note="no-message-before-timeout"; fi
      fi
      echo "${vname},${ic},${conv},${note}" >> "$OUT"
      echo "[opconv] ${vname}/ic=${ic}: ${conv} ${note}" >&2
    done
  done
fi

# ===========================================================================
# STAGE hold -- can one dff_tg_hv hold its state when the clock stops?
# ===========================================================================
if want hold; then
  OUT="$RECORD_DIR/corners/hold.csv"
  echo "variant,mos_corner,temp_c,vdd_v,q_end_v,s_end_v,t_decay_s" > "$OUT"
  THOLD=40n
  for v in "${VARIANTS[@]}"; do
    vname="${v%%:*}"; vnet="${v#*:}"
    for p in "${PVT[@]}"; do
      read -r mos temp vdd <<< "$p"
      vdd90="$(python3 -c "print(0.9*$vdd)")"
      deck="hold_${vname}_${mos}_${temp}_${vdd}.sp"
      subst "$HERE/tb_dff_hold.sp.tmpl" "$WORK/$deck" \
        "CORNER_MOS=$mos" "TEMP=$temp" "VDD=$vdd" "VDD90=$vdd90" \
        "THOLD=$THOLD" "NETLIST=$vnet"
      out="$(runsp "$deck" | python3 "$WORK/extract.py" q_end s_end t_decay)"
      echo "${vname},${mos},${temp},${vdd},${out}" >> "$OUT"
      echo "[hold] ${vname}/${mos}/${temp}C/${vdd}V: ${out}" >&2
    done
  done
fi

# ===========================================================================
# STAGE setup -- how much setup time does the retiming flop actually need?
# ===========================================================================
# Retiming-margin stage: only a bench that carries tb_dff_setup.sp.tmpl
# (INCLUDE_RETIME_STAGES=1) runs it; for the other bench it is a no-op.
if want setup && [ "${INCLUDE_RETIME_STAGES:-0}" = 1 ]; then
  OUT="$RECORD_DIR/corners/setup.csv"
  echo "variant,mos_corner,temp_c,vdd_v,tsu_s,q_sample_v" > "$OUT"
  # Capture on the 8th rising edge; sample a quarter period later.
  TCAP="$(python3 -c "print(f'{30e-12 + 8*$TPER_TOB:.6e}')")"
  TSAMPLE="$(python3 -c "print(f'{30e-12 + 8*$TPER_TOB + 0.25*$TPER_TOB:.6e}')")"
  TON="$(python3 -c "print(f'{0.5*$TPER_TOB:.6e}')")"
  # Reduced from a 12-point list (see the bench's corners/matrix.md): coarse
  # enough to bracket the crossover, not a fine-resolution setup-time
  # characterization. Extended upward (500p..1500p) for the #112 campaign:
  # the repaired cell's pass-gate transfers need ~400 ps (provisional
  # L=0.5u sizing), so the old 300 ps ceiling could not bracket the
  # crossover -- every point read as a capture failure without establishing
  # where capture actually begins (the port bench's RECORD-003 Finding 4).
  TSU_LIST=(1500p 1000p 700p 500p 300p 200p 130p 80p 40p 0p)
  for v in "${VARIANTS[@]}"; do
    vname="${v%%:*}"; vnet="${v#*:}"
    for p in "${PVT_SETUP[@]}"; do
      read -r mos temp vdd <<< "$p"
      for tsu in "${TSU_LIST[@]}"; do
        deck="setup_${vname}_${mos}_${temp}_${vdd}_${tsu}.sp"
        subst "$HERE/tb_dff_setup.sp.tmpl" "$WORK/$deck" \
          "CORNER_MOS=$mos" "TEMP=$temp" "VDD=$vdd" \
          "TPER=$(printf '%.6e' "$TPER_TOB")" "TON=$TON" \
          "TCAP=$TCAP" "TSU=$tsu" "TSAMPLE=$TSAMPLE" "NETLIST=$vnet"
        out="$(runsp "$deck" | python3 "$WORK/extract.py" q_s)"
        echo "${vname},${mos},${temp},${vdd},${tsu},${out}" >> "$OUT"
      done
      echo "[setup] ${vname}/${mos}/${temp}C/${vdd}V done" >&2
    done
  done
fi

# ===========================================================================
# STAGE func -- division ratio, stage-by-stage liveness, supply current
# ===========================================================================
run_func() {  # run_func <variant> <netlist> <tper> <p5..p0 word> <diva> <divb> <nnom> <reltol> <tag> <mos> <temp> <vdd>
  local vname="$1" vnet="$2" tper="$3" word="$4" diva="$5" divb="$6" nnom="$7" reltol="$8" tag="$9"
  local mos="${10}" temp="${11}" vdd="${12}"
  local pv=()
  local i
  for i in 5 4 3 2 1 0; do
    if [ "${word:$((5-i)):1}" = "1" ]; then pv[$i]="$vdd"; else pv[$i]=0; fi
  done
  local ton tstop tmeas vdd50
  ton="$(python3 -c "print(f'{0.44*$tper:.6e}')")"
  # (divb + 0.4) DIVOUT periods of transient: enough for the divb-th rising
  # edge plus margin, and no more -- runtime is linear in CKIN cycles.
  tstop="$(python3 -c "print(f'{($divb + 0.4)*$nnom*$tper:.6e}')")"
  tmeas="$(python3 -c "print(f'{1.05*$nnom*$tper:.6e}')")"
  vdd50="$(python3 -c "print(0.5*$vdd)")"
  local tstep
  tstep="$(python3 -c "print(f'{0.03*$tper:.6e}')")"
  local deck="func_${tag}_${vname}_${mos}_${temp}_${vdd}_${word}.sp"
  subst "$HERE/tb_div_func.sp.tmpl" "$WORK/$deck" \
    "CORNER_MOS=$mos" "TEMP=$temp" "VDD=$vdd" "VDD50=$vdd50" \
    "TPER=$(printf '%.6e' "$tper")" "TON=$ton" "TSTEP=$tstep" \
    "TSTOP=$tstop" "TMEAS=$tmeas" "DIVA=$diva" "DIVB=$divb" "RELTOL=$reltol" \
    "P0=${pv[0]}" "P1=${pv[1]}" "P2=${pv[2]}" "P3=${pv[3]}" "P4=${pv[4]}" "P5=${pv[5]}" \
    "NETLIST=$vnet"
  "${RUNSP_WRAPPER:-runsp}" "$deck" | python3 "$WORK/extract.py" \
    ck1_max ck1_min ck2_max ck2_min ck3_max ck3_min ck4_max ck4_min \
    ck5_max ck5_min dvo_max dvo_min fb_max fb_min tdiv_a tdiv_b tck_a tck_b idd
}

FUNC_HDR="tag,variant,mos_corner,temp_c,vdd_v,fin_hz,p_word,n_nominal,reltol,ck1_max,ck1_min,ck2_max,ck2_min,ck3_max,ck3_min,ck4_max,ck4_min,ck5_max,ck5_min,dvo_max,dvo_min,fb_max,fb_min,tdiv_a_s,tdiv_b_s,tck_a_s,tck_b_s,idd_a"

if want func; then
  OUT="$RECORD_DIR/corners/func.csv"
  if [[ "${RESUME:-0}" != 1 || ! -f "$OUT" ]]; then echo "$FUNC_HDR" > "$OUT"; fi
  f100="$(python3 -c "print(f'{1/$TPER_100:.6e}')")"

  # ---------------------------------------------------------------------
  # Scope note (the port campaign's own session): an earlier draft of this
  # driver additionally PVT-swept both variants at a 600 MHz *mid*-band
  # clock. Empirically, in that environment, a handful of individual
  # 600 MHz/N=64 `divider_chain_fbfix` transients (~218 CKIN cycles each)
  # took 400+ real seconds without converging -- a 316-device transient
  # with genuine per-cycle switching activity (unlike the as-drawn
  # variant's degenerate, numerically-cheap dead state) is materially
  # more expensive than either the single-flop decks above or the
  # top-of-band `retime` deck below (~160 cycles, itself un-pathological
  # in practice -- see the port bench's corners/matrix.md). Issue #36's own
  # scope explicitly asks for the *low-frequency* baseline first, precisely
  # so a functional/N-range claim does not have to lean on a mid-band point
  # at all -- so this stage drops the mid-band sweep entirely rather than
  # spending the campaign's own compute budget on a frequency point no
  # acceptance criterion needs, and instead PVT-covers the *required*
  # low-frequency baseline across the full 9-point reduced matrix (below)
  # in the wall-clock budget that frees up.
  # ---------------------------------------------------------------------

  # (a) LOW-FREQUENCY FUNCTIONAL BASELINE, 100 MHz (15.6x below the
  #     measured top-of-band VCO frequency, so speed is provably not the
  #     limit here), repaired DUT, across the full reduced PVT matrix.
  #     RESUME=1 skips any row already present in the target CSV (see the
  #     resume-mode note in the header above).
  for v in "${VARIANTS[@]}"; do
    vname="${v%%:*}"; vnet="${v#*:}"
    for p in "${PVT[@]}"; do
      read -r mos temp vdd <<< "$p"
      if row_exists "$OUT" "^baseline,${vname},${mos},${temp},${vdd},[^,]*,000000,"; then
        echo "[func baseline ${vname}] ${mos}/${temp}C/${vdd}V -- skip (resume)" >&2; continue
      fi
      o="$(run_func "$vname" "$vnet" "$TPER_100" 000000 2 3 64 0.001 baseline "$mos" "$temp" "$vdd")"
      echo "baseline,${vname},${mos},${temp},${vdd},${f100},000000,64,0.001,${o}" >> "$OUT"
      echo "[func baseline ${vname}] ${mos}/${temp}C/${vdd}V" >&2
    done
  done

  # (b) programming-word sweep at the nominal corner, same 100 MHz clock:
  #     is the ratio really N = 64 + sum(p_i * 2^i)? Seven words, each a
  #     different bit weight, plus two mixed words and the all-ones ceiling,
  #     spanning to the top of the structural range (127). Not every integer
  #     in [64,127] is simulated -- the structural formula (each p_i adds an
  #     independent 2^i, so the range is hole-free by construction) plus a
  #     per-bit-weight confirmation and the ceiling bound it; the port
  #     bench's RECORD-003 states this scope limit explicitly.
  for word_n in "000001 65" "000010 66" "000100 68" "001000 72" "010000 80" "100000 96" "011111 95" "101010 106" "111111 127"; do
    read -r word nnom <<< "$word_n"
    if row_exists "$OUT" "^code,repaired,mos_tt,27,3.3,[^,]*,${word},"; then
      echo "[func code ${word}] -- skip (resume)" >&2; continue
    fi
    o="$(run_func repaired divider_chain.spice "$TPER_100" "$word" 2 3 "$nnom" 0.001 code mos_tt 27 3.3)"
    echo "code,repaired,mos_tt,27,3.3,${f100},${word},${nnom},0.001,${o}" >> "$OUT"
    echo "[func code ${word}]" >&2
  done

  # (b2) PVT bracket on the range EDGES: the ceiling word (111111, N=127,
  #     the longest per-output-period chain activity) at the slowest and
  #     fastest speed-bracket bundles from PVT_SETUP. The floor word
  #     (000000, N=64) is already PVT-covered by (a)'s full 9-point matrix.
  for p in "mos_ss 125 3.3" "mos_ff -40 3.3"; do
    read -r mos temp vdd <<< "$p"
    if row_exists "$OUT" "^edge,repaired,${mos},${temp},${vdd},[^,]*,111111,"; then
      echo "[func edge 111111] ${mos}/${temp}C/${vdd}V -- skip (resume)" >&2; continue
    fi
    o="$(run_func repaired divider_chain.spice "$TPER_100" 111111 2 3 127 0.001 edge "$mos" "$temp" "$vdd")"
    echo "edge,repaired,${mos},${temp},${vdd},${f100},111111,127,0.001,${o}" >> "$OUT"
    echo "[func edge 111111] ${mos}/${temp}C/${vdd}V" >&2
  done

  # (c) tolerance cross-check at the same 100 MHz clock: the whole matrix
  # now runs at ngspice's own default reltol=1e-3 -- the 5e-3 the
  # RECORD-001 campaign used for wall-clock reasons is demonstrably
  # numerically fragile on the repaired chain (deterministic
  # "Timestep too small" collapse at xdiv.xd0.nt on the very first
  # baseline corner; see the port bench's records/RECORD-003 Finding 2) --
  # and two representative points are additionally run at the looser 5e-3
  # and recorded BOTH, so the record can state the observed sensitivity of
  # the divide ratio and of idd instead of asserting it is small.
  OUTC="$RECORD_DIR/corners/tol_convergence.csv"
  if [[ "${RESUME:-0}" != 1 || ! -f "$OUTC" ]]; then echo "$FUNC_HDR" > "$OUTC"; fi
  # 0.001 (the campaign default) uses the ordinary fatal-on-error runsp; the
  # looser arms use runsp_tol so their expected collapse is recorded as NA
  # data rows rather than aborting the stage (see runsp_tol's header).
  for rt in 0.001 0.002 0.005; do
    for probe in "mos_tt 27 3.3" "mos_ss 125 3.3"; do
      read -r mos temp vdd <<< "$probe"
      if row_exists "$OUTC" "^tol,repaired,${mos},${temp},${vdd},[^,]*,000000,[^,]*,${rt},"; then
        echo "[func tol reltol=${rt}] ${mos}/${temp}C -- skip (resume)" >&2; continue
      fi
      w=runsp; [[ "$rt" != 0.001 ]] && w=runsp_tol
      o="$(RUNSP_WRAPPER=$w run_func repaired divider_chain.spice "$TPER_100" 000000 2 3 64 "$rt" tol "$mos" "$temp" "$vdd")"
      echo "tol,repaired,${mos},${temp},${vdd},${f100},000000,64,${rt},${o}" >> "$OUTC"
      echo "[func tol reltol=${rt}] ${mos}/${temp}C" >&2
    done
  done
fi

# ===========================================================================
# STAGE retime -- setup window and XFRT clk->Q at the top-of-band frequency
# ===========================================================================
# Retiming-margin stage: only a bench that carries tb_div_retime.sp.tmpl
# (INCLUDE_RETIME_STAGES=1) runs it; for the other bench it is a no-op.
if want retime && [ "${INCLUDE_RETIME_STAGES:-0}" = 1 ]; then
  OUT="$RECORD_DIR/corners/retime.csv"
  if [[ "${RESUME:-0}" != 1 || ! -f "$OUT" ]]; then echo "variant,mos_corner,temp_c,vdd_v,fin_hz,tper_s,tdiv_s,tfb_s,dvo_max,dvo_min,fb_max,fb_min,idd_a" > "$OUT"; fi
  ftob="$(python3 -c "print(f'{1/$TPER_TOB:.6e}')")"
  ton="$(python3 -c "print(f'{0.44*$TPER_TOB:.6e}')")"
  tstep="$(python3 -c "print(f'{0.02*$TPER_TOB:.6e}')")"
  # 4.0x (not 2.5x, this record's own first attempt) x 64 CKIN periods: a
  # manual probe at 2.5x64 found `meas ... rise=2` on DIVOUT/FB "out of
  # interval" -- DIVOUT's *second* clean rising 50%-of-rail crossing had
  # not yet occurred by then (the chain needs settling cycles from its
  # own `.ic`-forced start before its first clean full-swing edge, on top
  # of the >=2 divide periods `rise=2` itself needs), so this stage widens
  # the window rather than silently accepting a `failed` measure.
  tstop="$(python3 -c "print(f'{4.0*64*$TPER_TOB:.6e}')")"
  tmeas="$(python3 -c "print(f'{1.05*64*$TPER_TOB:.6e}')")"
  for v in "${VARIANTS[@]}"; do
    vname="${v%%:*}"; vnet="${v#*:}"
    for p in "${PVT[@]}"; do
      read -r mos temp vdd <<< "$p"
      if row_exists "$OUT" "^${vname},${mos},${temp},${vdd},"; then
        echo "[retime ${vname}] ${mos}/${temp}C/${vdd}V -- skip (resume)" >&2; continue
      fi
      vdd50="$(python3 -c "print(0.5*$vdd)")"
      deck="retime_${vname}_${mos}_${temp}_${vdd}.sp"
      subst "$HERE/tb_div_retime.sp.tmpl" "$WORK/$deck" \
        "CORNER_MOS=$mos" "TEMP=$temp" "VDD=$vdd" "VDD50=$vdd50" \
        "TPER=$(printf '%.8e' "$TPER_TOB")" "TON=$ton" "TSTEP=$tstep" \
        "TSTOP=$tstop" "TMEAS=$tmeas" "RELTOL=0.001" \
        "P0=0" "P1=0" "P2=0" "P3=0" "P4=0" "P5=0" "NETLIST=$vnet"
      out="$(runsp "$deck" | python3 "$WORK/extract.py" tdiv tfb dvo_max dvo_min fb_max fb_min idd)"
      echo "${vname},${mos},${temp},${vdd},${ftob},$(printf '%.8e' "$TPER_TOB"),${out}" >> "$OUT"
      echo "[retime ${vname}] ${mos}/${temp}C/${vdd}V: ${out}" >&2
    done
  done
fi

echo "run.sh: done (stages: ${STAGES[*]})" >&2
