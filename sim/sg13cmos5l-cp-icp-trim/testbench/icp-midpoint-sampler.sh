# shellcheck shell=bash
# sg13g2-pll :: sim/sg13cmos5l-cp-icp-trim/testbench/icp-midpoint-sampler.sh
# (issue #791)
#
# The one Icp-at-VDD/2 sampler behind this bench's three local replay
# commands: run.sh (the 2.5-80 uA ladder), run_issue79_finetrim.sh (11 uA)
# and run_issue83_finetrim.sh (3.75 uA). Each command keeps its own grid and
# its own result file; the setup, the DC run and the reduction are here.
#
# A library, not a command. An entry point sources it AFTER sourcing
# design/lib/testbench-preamble.sh itself (the preamble derives HERE and
# RECORD_DIR from the script that sources it, so it cannot be sourced from
# here):
#
#   source "$HERE/icp-midpoint-sampler.sh" RESULTS_CSV [COMPLIANCE_CSV]
#
# Sourcing sets up the run once, in this order: the .spiceinit, the copy of
# the frozen CP snapshot, then the header of RESULTS_CSV (and of
# COMPLIANCE_CSV when one is given). Both files are rewritten from the
# header. Only run.sh names a COMPLIANCE_CSV.
#
#   sample_icp_midpoint MOS TEMP VDD IREF
#       Sweeps VOUT at that point for each of the three UP/DN switch states
#       and appends one row per state to RESULTS_CSV: the sweep sample
#       nearest VDD/2. A state whose simulation fails is recorded as NA,NA
#       and the states after it still run. A sweep that returns no numeric
#       sample stops the command (status 1). With a COMPLIANCE_CSV, the
#       whole sweep is also appended there at the nominal trim code, 10u.
#   report_icp_csv
#       Prints the closing line count of each file written.

ICP_RESULTS_CSV="${1:?icp-midpoint-sampler.sh: source it with the results CSV path (see the header of this file)}"
ICP_COMPLIANCE_CSV="${2:-}"
: "${RECORD_DIR:?icp-midpoint-sampler.sh: source design/lib/testbench-preamble.sh from the entry point first}"

# This DUT is all-MOS (sg13_hv_nmos/sg13_hv_pmos via PSP103) plus the
# testbench-local mirror replica built from the same devices: no resistor and
# no cap_cmomi/cap_cmomf instance appears anywhere in cp.spice, so only the
# PSP103 model bundle is loaded.
cat > "$WORK/.spiceinit" <<EOF
osdi $OSDI/psp103.osdi
osdi $OSDI/psp103_nqs.osdi
osdi $OSDI/mosvar.osdi
EOF

# Verbatim copy of the frozen snapshot -- no strip, no edit (contrast the
# sg13cmos5l-vco-kvco-table record, whose testbench needed an XCDECAP strip).
cp "$RECORD_DIR/netlist-snapshots/cp.spice" "$WORK/cp_snap.spice"

# UP/DN switch states, as multiples of VDD: "label up dn"
STATES=(
  "up   1 0"
  "dn   0 1"
  "both 1 1"
)

echo "mos_corner,temp_c,vdd_v,iref_a,state,vout_v,icp_a" > "$ICP_RESULTS_CSV"
if [ -n "$ICP_COMPLIANCE_CSV" ]; then
  echo "mos_corner,temp_c,vdd_v,iref_a,state,vout_v,icp_a" > "$ICP_COMPLIANCE_CSV"
fi

run_one() {
  local mos="$1" temp="$2" vdd="$3" iref="$4" upv="$5" dnv="$6" tag="$7"
  local voutmax
  voutmax="$(python3 -c "print(round(${vdd}-0.15,4))")"
  sed -e "s/@CORNER_MOS@/$mos/" -e "s/@TEMP@/$temp/" -e "s/@VDD@/$vdd/" \
      -e "s/@IREF@/$iref/" -e "s/@UPV@/$upv/" -e "s/@DNV@/$dnv/" \
      -e "s/@VOUTMAX@/$voutmax/" \
      -e "s#@PDK_ROOT@#$PDK_ROOT#" -e "s#@PDK@#$PDK#" \
    "$HERE/tb_cp_dc.sp.tmpl" > "$WORK/tb_$tag.sp"
  local log="$WORK/ngspice_$tag.log"
  if ( cd "$WORK" && ngspice -b "tb_$tag.sp" > "$log" 2>&1 ); then
    ( cd "$WORK" && mv sweep.dat "sweep_$tag.dat" )
  else
    echo "ngspice failed for $tag; see $log" >&2
    tail -n 20 "$log" >&2
    return 1
  fi
}

# Progress counter: states sampled so far, across every point of the command.
icp_sampled=0

sample_icp_midpoint() {
  local mos="$1" temp="$2" vdd="$3" iref="$4"
  local st slabel sup sdn upv dnv tag
  for st in "${STATES[@]}"; do
    read -r slabel sup sdn <<< "$st"
    upv="$(python3 -c "print(${sup}*${vdd})")"
    dnv="$(python3 -c "print(${sdn}*${vdd})")"
    tag="${mos}_${temp}_${vdd}_${iref}_${slabel}"
    if ! run_one "$mos" "$temp" "$vdd" "$iref" "$upv" "$dnv" "$tag"; then
      echo "WARNING: ngspice failed for $tag -- recording NA" >&2
      echo "${mos},${temp},${vdd},${iref},${slabel},NA,NA" >> "$ICP_RESULTS_CSV"
      continue
    fi
    # Row for the trim table: the sweep point nearest VDD/2.
    python3 - "$WORK/sweep_$tag.dat" "$mos" "$temp" "$vdd" "$iref" "$slabel" \
             "$ICP_RESULTS_CSV" "$ICP_COMPLIANCE_CSV" <<'PY'
import sys
dat, mos, temp, vdd, iref, state, out_csv, out_comp = sys.argv[1:9]
rows = []
for line in open(dat):
    p = line.split()
    if len(p) >= 2:
        try:
            rows.append((float(p[0]), float(p[1])))
        except ValueError:
            pass
mid = float(vdd) / 2.0
best = min(rows, key=lambda r: abs(r[0] - mid))
with open(out_csv, "a") as f:
    f.write(f"{mos},{temp},{vdd},{iref},{state},{best[0]:.4f},{best[1]:.6e}\n")
# Full compliance curve, but only for a command that named a compliance file
# and only at the nominal trim code, to keep the committed CSV readable (see
# ../records/RECORD-001 "Corner matrix").
if out_comp and iref == "10u":
    with open(out_comp, "a") as f:
        for v, i in rows:
            f.write(f"{mos},{temp},{vdd},{iref},{state},{v:.4f},{i:.6e}\n")
PY
    icp_sampled=$((icp_sampled + 1))
    echo "[$icp_sampled] $tag" >&2
  done
}

report_icp_csv() {
  echo "wrote $(wc -l < "$ICP_RESULTS_CSV") lines to $ICP_RESULTS_CSV" >&2
  if [ -n "$ICP_COMPLIANCE_CSV" ]; then
    echo "wrote $(wc -l < "$ICP_COMPLIANCE_CSV") lines to $ICP_COMPLIANCE_CSV" >&2
  fi
}
