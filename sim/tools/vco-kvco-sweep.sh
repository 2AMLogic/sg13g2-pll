# shellcheck shell=bash
# Sourced by the Kvco testbenches after DUT setup and the OUT_CSV header.
# Each BUNDLES entry supplies name, MOS corner, resistor corner, temperature
# and (for SG13G2) capacitor corner.

# (label, B0 volts, B1 volts) -- 2-bit band select at a 3.3 V supply
BAND_CODES=(
  "00 0.0 0.0"
  "10 3.3 0.0"
  "01 0.0 3.3"
  "11 3.3 3.3"
)
VCTRL_POINTS=(0.3 0.9 1.5 2.1 2.7)

run_one() {
  local mos_corner="$1" res_corner="$2" cap_corner="$3" temp="$4" b0v="$5" b1v="$6" vctrl="$7"
  local name="tb_${mos_corner}_${res_corner}${cap_corner:+_$cap_corner}_${temp}_${b0v}_${b1v}_${vctrl}.sp"
  sed -e "s/@CORNER_MOS@/$mos_corner/" -e "s/@CORNER_RES@/$res_corner/" \
      -e "s/@CORNER_CAP@/$cap_corner/" \
      -e "s/@TEMP@/$temp/" -e "s/@VCTRL@/$vctrl/" \
      -e "s/@B0V@/$b0v/" -e "s/@B1V@/$b1v/" \
      -e "s|@DUT@|$DUT|" \
      -e "s|@PDK_ROOT@|$PDK_ROOT|" -e "s|@PDK@|$PDK|" \
    "$HERE/tb_vco_kvco.sp.tmpl" > "$WORK/$name"

  # Report simulator errors even though the sweep records the point as NA.
  local err="$WORK/${name}.err"
  local out
  if ! out="$(cd "$WORK" && ngspice -b "$name" 2>"$err")"; then
    echo "ERROR: ngspice exited non-zero for $name:" >&2
    cat "$err" >&2
    return 1
  fi
  printf '%s\n' "$out" | grep -E '^per1 = ' | awk '{print $3}'
}

for bundle in "${BUNDLES[@]}"; do
  read -r bname mos_corner res_corner temp cap_corner <<< "$bundle"
  corner_fields="${bname},${mos_corner},${res_corner}${cap_corner:+,$cap_corner},${temp}"
  for band in "${BAND_CODES[@]}"; do
    read -r blabel b0v b1v <<< "$band"
    for vctrl in "${VCTRL_POINTS[@]}"; do
      period="$(run_one "$mos_corner" "$res_corner" "$cap_corner" "$temp" "$b0v" "$b1v" "$vctrl" || true)"
      if [[ -z "$period" ]]; then
        echo "WARNING: no oscillation measured at ${bname}/${blabel}/VCTRL=${vctrl} -- recording NA" >&2
        echo "${corner_fields},${blabel},${vctrl},NA,NA" >> "$OUT_CSV"
        continue
      fi
      freq="$(python3 - "$period" <<'PYTHON'
import math
import sys

period = float(sys.argv[1])
if not math.isfinite(period):
    sys.exit(f"ERROR: non-finite period from ngspice: {sys.argv[1]}")
print(1.0 / period)
PYTHON
      )"
      echo "${corner_fields},${blabel},${vctrl},${period},${freq}" >> "$OUT_CSV"
      echo "${bname}/${blabel} VCTRL=${vctrl}: period=${period}s freq=${freq}Hz" >&2
    done
  done
done

echo "wrote $(wc -l < "$OUT_CSV") lines (incl. header) to $OUT_CSV" >&2
