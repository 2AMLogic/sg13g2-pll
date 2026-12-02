# shellcheck shell=bash
# sg13g2-pll :: shared proposal-deck diagnostic driver for
# sim/sg13cmos5l-closed-loop-lock/testbench/run_closed_loop_{pfdfix_diag,icp_eq_diag,cascbias}.sh
# (issue #597).
#
# Must be `source`d by a thin wrapper AFTER sourcing
# design/lib/testbench-preamble.sh directly at the wrapper's own top level
# (preserving testbench-preamble.sh's ${BASH_SOURCE[1]} and WORK contracts)
# and setting:
#   DIAG_VARIANT   pfdfix | icpeq | cascbias
#   OUT            output lock-trace CSV path
#   TSTOP_DEFAULT  default transient stop time (overridden by TSTOP_OVERRIDE)
#   TAVG0_DEFAULT  default .meas window start (overridden by TAVG0_OVERRIDE)
#   DIAG_BANNER    stderr banner label ("=== $DIAG_BANNER ($TSTOP simulated) ===")

if [[ "${BASH_SOURCE[0]}" == "${0}" ]]; then
  echo "ERROR: sim/sg13cmos5l-closed-loop-lock/testbench/proposal_diag_run.sh" >&2
  echo "       must be sourced by a run_closed_loop_*.sh wrapper, not executed" >&2
  echo "       directly." >&2
  exit 1
fi

: "${HERE:?proposal_diag_run.sh: HERE must be set by the wrapper (source design/lib/testbench-preamble.sh first)}"
: "${RECORD_DIR:?proposal_diag_run.sh: RECORD_DIR must be set by the wrapper (source design/lib/testbench-preamble.sh first)}"
: "${WORK:?proposal_diag_run.sh: WORK must be set by the wrapper (source design/lib/testbench-preamble.sh first)}"
: "${OSDI:?proposal_diag_run.sh: OSDI must be set by the wrapper (source design/lib/testbench-preamble.sh first)}"
: "${PDK_ROOT:?proposal_diag_run.sh: PDK_ROOT must be set by the wrapper}"
: "${PDK:?proposal_diag_run.sh: PDK must be set by the wrapper}"
: "${DIAG_VARIANT:?proposal_diag_run.sh: DIAG_VARIANT must be set by the wrapper}"
: "${OUT:?proposal_diag_run.sh: OUT must be set by the wrapper}"
: "${TSTOP_DEFAULT:?proposal_diag_run.sh: TSTOP_DEFAULT must be set by the wrapper}"
: "${TAVG0_DEFAULT:?proposal_diag_run.sh: TAVG0_DEFAULT must be set by the wrapper}"
: "${DIAG_BANNER:?proposal_diag_run.sh: DIAG_BANNER must be set by the wrapper}"

set -euo pipefail

cat > "$WORK/.spiceinit" <<EOF
osdi $OSDI/psp103.osdi
osdi $OSDI/psp103_nqs.osdi
osdi $OSDI/mosvar.osdi
osdi $OSDI/r3_cmc.osdi
EOF

SNAP="$HERE/../netlist-snapshots"

python3 -B - "$SNAP" "$WORK" "$DIAG_VARIANT" <<'PY'
import re, sys
snap, work, variant = sys.argv[1], sys.argv[2], sys.argv[3]

def read(name):
    with open(f"{snap}/{name}") as f:
        return f.read()

def write(path, text):
    with open(path, "w") as f:
        f.write(text)

if variant == "pfdfix":
    pfd = read("pfd.spice")
    old = "XI1 reset_raw reset_d1 VDD VSS inv_hv\nXI2 reset_d1 reset VDD VSS inv2x_hv"
    new = ("XI1 reset_raw reset_d1 VDD VSS inv_hv\n"
           "XI2 reset_d1 reset_d2 VDD VSS inv2x_hv\n"
           "XI3 reset_d2 reset VDD VSS inv_hv")
    assert pfd.count(old) == 1, "reset-chain pattern not found exactly once"
    pfd_src = pfd.replace(old, new)
    cp_src = read("cp.spice")
elif variant == "icpeq":
    pfd_src = read("pfd.spice")
    cp_src = (
        ".subckt cp UP DN IBP ICP IBN ICN VOUT VDD VSS\n"
        "* Ideal, exactly-symmetric charge-pump substitution -- DIAGNOSTIC ONLY\n"
        "* (issue #70). NOT the committed cp design. IMAG = 10.208 uA, the mean of\n"
        "* ../../sg13cmos5l-cp-icp-trim's own measured |up|/|dn| magnitudes at the\n"
        "* 10 uA trim code (mos_tt/27C): (10.04607 + 10.36930) / 2 uA.\n"
        "Bup VSS VOUT I='(V(UP,VSS) > 1.65) ? 10.208e-6 : 0'\n"
        "Bdn VOUT VSS I='(V(DN,VSS) > 1.65) ? 10.208e-6 : 0'\n"
        ".ends\n"
    )
elif variant == "cascbias":
    pfd_src = read("pfd.spice")
    cp_real = read("cp_cascbias.spice")
    assert "XMBP" in cp_real and "XMCN" in cp_real, \
        "snapshot does not contain cp.sch's own cascode bias replica"
    cp_src = cp_real
else:
    raise ValueError(f"unknown DIAG_VARIANT: {variant!r}")

vco = read("vco.spice")
vco = re.sub(r'(?m)^XCDECAP', '*XCDECAP', vco)
assert "*XCDECAP" in vco, "XCDECAP strip did not match"

C1_F = 1.691196e-12
C2_F = 1.001529e-13

def sub_cap(text, xname, node1, node2, value):
    pat = re.compile(rf'(?m)^X{xname}\s+{node1}\s+{node2}\s+cap_cmomi\b.*$')
    repl = f"C{xname} {node1} {node2} {value:.6e}"
    new_text, n = pat.subn(repl, text)
    assert n == 1, f"expected exactly 1 match for X{xname} {node1} {node2}, got {n}"
    return new_text

lf = read("loop_filter.spice")
lf = sub_cap(lf, "C1", "NZ", "VSS", C1_F)
lf = sub_cap(lf, "C2", "VCTRL", "VSS", C2_F)
lf_prop = re.sub(r'(?m)^(XR1\s+VCTRL\s+NZ\s+sub!\s+rppd\s+w=4u\s+l=)120u',
                  r'\g<1>2400u', lf)
assert lf_prop != lf, "R1 resize substitution did not match"

DENSITY = C2_F / (10e-6 * 10e-6)
CW_F = DENSITY * (8e-6 * 8e-6)
C1LD_F = DENSITY * (4e-6 * 4e-6) * 2
ld = read("lock_detector.spice")
ld = sub_cap(ld, "CW", "VWIN", "VSS", CW_F)
ld = sub_cap(ld, "C1", "OUT", "VSS", C1LD_F)

bundle = pfd_src + "\n" + cp_src + "\n" + lf_prop + "\n" + vco + "\n" + ld
write(f"{work}/pll_blocks_prop_{variant}.spice", bundle)
PY

case "$DIAG_VARIANT" in
  pfdfix|icpeq)
    sed "s/\\.include pll_blocks_prop\\.spice/.include pll_blocks_prop_${DIAG_VARIANT}.spice/" \
      "$HERE/tb_pll_proposal.sp.tmpl" > "$WORK/tb_proposal_${DIAG_VARIANT}.sp.tmpl"
    ;;
  cascbias)
    cp "$HERE/tb_pll_proposal_cascbias.sp.tmpl" "$WORK/tb_proposal_cascbias.sp.tmpl"
    ;;
  *)
    echo "ERROR: proposal_diag_run.sh: unknown DIAG_VARIANT '$DIAG_VARIANT'" >&2
    exit 1
    ;;
esac

MOS_CORNER=mos_tt
RES_CORNER=res_typ
TEMP=27
VDD=3.3
IREF=10u
FREF=20e6
TREF=$(python3 -c "print(f'{1/${FREF}:.6e}')")
TREFH=$(python3 -c "print(f'{1/${FREF}/2 - 100e-12:.6e}')")
B0V=$VDD
B1V=$VDD
VC0=2.46
TSTOP="${TSTOP_OVERRIDE:-$TSTOP_DEFAULT}"
TAVG0="${TAVG0_OVERRIDE:-$TAVG0_DEFAULT}"
TPRINT=100p
TMAX=100p

out="$WORK/tb_run.sp"
cp "$WORK/tb_proposal_${DIAG_VARIANT}.sp.tmpl" "$out"
sed -i.bak \
  -e "s#\\\$PDK_ROOT/\\\$PDK#$PDK_ROOT/$PDK#g" \
  -e "s/@CORNER_MOS@/$MOS_CORNER/g" -e "s/@CORNER_RES@/$RES_CORNER/g" \
  -e "s/@TEMP@/$TEMP/g" -e "s/@VDD@/$VDD/g" \
  -e "s/@TREF@/$TREF/g" -e "s/@TREFH@/$TREFH/g" \
  -e "s/@IREF@/$IREF/g" -e "s/@B0V@/$B0V/g" -e "s/@B1V@/$B1V/g" \
  -e "s/@VC0@/$VC0/g" \
  -e "s/@TSTOP@/$TSTOP/g" -e "s/@TPRINT@/$TPRINT/g" -e "s/@TMAX@/$TMAX/g" \
  -e "s/@TAVG0@/$TAVG0/g" \
  "$out"
rm -f "$out.bak"

echo "=== $DIAG_BANNER ($TSTOP simulated) ===" >&2
( cd "$WORK" && ngspice -b tb_run.sp > "$WORK/log_run.txt" 2>&1 )
grep -E "^i_|^vc_" "$WORK/log_run.txt" || true
mv "$WORK/wave.dat" "$WORK/wave_run.dat.last"

python3 -B - "$HERE" "$WORK" "$OUT" "$FREF" <<'PY'
import sys
here, work, out, fref_s = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
sys.path.insert(0, here)
from cpdiag_metrics import lock_trace

fref = float(fref_s)

def read_wave(path, ncols=10):
    t, ref, fb, vctrl = [], [], [], []
    with open(path) as f:
        for line in f:
            p = line.split()
            if len(p) < ncols:
                continue
            try:
                vals = [float(x) for x in p[:ncols]]
            except ValueError:
                continue
            t.append(vals[0]); ref.append(vals[1]); fb.append(vals[3]); vctrl.append(vals[5])
    return t, ref, fb, vctrl

t, ref, fb, vctrl = read_wave(f"{work}/wave_run.dat.last")
trace = lock_trace(t, ref, fb, 1.65, fref)
with open(out, "w") as f:
    f.write("t_s,delta_f_frac,phase_err_frac\n")
    for row in trace:
        f.write(",".join(str(x) for x in row) + "\n")
print(f"vctrl: {vctrl[0] if vctrl else None} -> {vctrl[-1] if vctrl else None}", file=sys.stderr)
for row in trace:
    print(row, file=sys.stderr)
PY

echo "Wrote $OUT" >&2
