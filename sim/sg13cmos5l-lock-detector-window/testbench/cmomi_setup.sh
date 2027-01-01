# shellcheck shell=bash
# sg13g2-pll :: shared cap_cmomi host fallback and .spiceinit for the local
# SG13CMOS5L lock-detector runners (issue #811).
#
# This file is a *library*, not a standalone script: it must be `source`d by
# run.sh, run_hysteresis_diag.sh and run_xmpd_sizing.sh through each runner's
# own $HERE, after that runner has sourced design/lib/testbench-preamble.sh
# directly at its own top level (the preamble finds its caller through
# ${BASH_SOURCE[1]}, so it cannot be sourced from here).  It defines three
# functions:
#
#   cmomi_select                  OSDI preflight -> HAVE_CMOMI and PRIMARY
#   cmomi_write_spiceinit         $WORK/.spiceinit for that selection
#   cmomi_stage_diag_dut <name>   diagnostic runners only: C_XCW, C_XC1 and
#                                 the primary DUT variant at $WORK/<name>
#
# It reads HERE, WORK and OSDI, which the preamble sets, and for
# cmomi_stage_diag_dut the runner's own frozen snapshot SNAP.
#
# Call each function as a plain statement at the runner's top level.  They set
# shell variables and cmomi_select exits the runner when the preflight refuses,
# so a call inside `$(...)`, a pipeline or a condition would lose both.
#
# THE POLICY, kept in this one place so the three runners cannot diverge (the
# reasoning is run.sh's HOST NOTE): the preflight is
# ../../tools/check-osdi-arch.sh with cap_cmomi.osdi as its only `--soft`
# object.  psp103, psp103_nqs, mosvar and r3_cmc stay hard.
#
#   exit 0                       HAVE_CMOMI=yes  PRIMARY=real
#   exit 3, stdout is exactly    HAVE_CMOMI=no   PRIMARY=ideal0.00
#     `cap_cmomi.osdi`
#   exit 3, any other stdout     fatal, exit 1
#   any other exit               the preflight's own status, unchanged
#
# Each runner prints its own message about the variant it got.

cmomi_select() {  # cmomi_select -> sets HAVE_CMOMI and PRIMARY, or exits
  local soft rc=0
  soft="$( "$HERE/../../tools/check-osdi-arch.sh" --quiet \
    --soft cap_cmomi.osdi \
    "$OSDI/psp103.osdi" "$OSDI/psp103_nqs.osdi" "$OSDI/mosvar.osdi" \
    "$OSDI/r3_cmc.osdi" "$OSDI/cap_cmomi.osdi" )" || rc=$?
  case "$rc" in
    0)
      HAVE_CMOMI=yes
      PRIMARY=real
      ;;
    3)
      # Exit 3 can only name objects this call declared soft, and cap_cmomi is
      # the only one -- assert that rather than assume it, so a future --soft
      # addition cannot silently take this branch for the wrong model.
      if [ "$soft" != "cap_cmomi.osdi" ]; then
        echo "ERROR: OSDI preflight reported an unexpected soft-unloadable set:" >&2
        printf '%s\n' "$soft" >&2
        exit 1
      fi
      HAVE_CMOMI=no
      PRIMARY=ideal0.00
      ;;
    *)
      # The preflight already printed its own named diagnosis and remedy.
      exit "$rc"
      ;;
  esac
}

# psp103/psp103_nqs/mosvar for sg13_hv_nmos/pmos, r3_cmc for rhigh, and
# cap_cmomi for the two MOM instances this slug exists to sweep.
#
# The cap_cmomi line is emitted only when cmomi_select found the object
# loadable.  Asking ngspice to `osdi`-load an object it has just been
# established cannot be dlopen'd is not merely noisy: run.sh's
# run_ngspice_or_die treats a non-zero ngspice exit as fatal (issue #54), so a
# guaranteed-failing load line in .spiceinit would abort every deck in the
# campaign, and in the diagnostic runners it would only obscure the diagnosis
# their own decks print.  Omitting it changes nothing numerically on such a
# host -- the model was never available to those decks either way, which is
# precisely why the fallback exists.
cmomi_write_spiceinit() {  # cmomi_write_spiceinit -> writes $WORK/.spiceinit
  {
    echo "osdi $OSDI/psp103.osdi"
    echo "osdi $OSDI/psp103_nqs.osdi"
    echo "osdi $OSDI/mosvar.osdi"
    echo "osdi $OSDI/r3_cmc.osdi"
    if [ "$HAVE_CMOMI" = yes ]; then echo "osdi $OSDI/cap_cmomi.osdi"; fi
    echo "set num_threads=1"
  } > "$WORK/.spiceinit"
}

# The two diagnostic runners do not extract C the way run.sh does: they take
# the nominal values of the two resized cap_cmomi instances (XCW 40u x 40u
# m=1, XDW.XC1 40u x 40u m=2) from cmomi_nominal.py on either path, and stage
# one DUT -- the frozen snapshot byte for byte when cap_cmomi loads, the
# ideal-capacitor variant at those nominal values when it does not.
cmomi_stage_diag_dut() {  # cmomi_stage_diag_dut <name> -> C_XCW, C_XC1, $WORK/<name>
  C_XCW="$(python3 "$HERE/cmomi_nominal.py" 40 40 1)"
  C_XC1="$(python3 "$HERE/cmomi_nominal.py" 40 40 2)"
  if [ "$PRIMARY" = real ]; then
    python3 "$HERE/mom_inject.py" "$SNAP" "$WORK/$1" real
  else
    python3 "$HERE/mom_inject.py" "$SNAP" "$WORK/$1" ideal 0.00 "$C_XCW" "$C_XC1"
  fi
}
