#!/usr/bin/env python3
"""sg13g2-pll :: sim/sg13cmos5l-cp-icp-trim/testbench/gen_pulse_charge_r2.py
(issue #672) -- RECORD-010 of this slug: the open-loop charge-per-pulse bench
of RECORD-006 re-pointed at the DR-010 Amendment 1 `cp`.

    python3 -I gen_pulse_charge_r2.py --pinned-pdk DIR          (phase A)
    python3 -I gen_pulse_charge_r2.py --pinned-pdk DIR \
        --offsets corners/pulse-r2/offsets.csv                  (phase B, matched)

`DIR` is the `ihp-sg13g2` tree holding `sim/README.md`'s pinned model bytes
(env: PINNED_PDK), verified by content through the sibling generator's own
`verify_pinned_closure` (RECORD-008/009's eleven-file closure).  There is no
`$PDK_ROOT` fallback.

What this measures and why
--------------------------
RECORD-006 (`../sg13cmos5l-closed-loop-lock`) measured, on the 2026-10-09
source-follower dump buffer, that every UP and every DN turn-on removes about
20-23 fC from the loop filter because each leg's switch-common node idles one
V_GS below VOUT; the loop replaces it with an UP lead of -Q0 / (Icp T_ref)
reference periods.  DR-010 replaced the follower with a tracking buffer whose
idle offset is now 7-77 mV (RECORD-009), so the level term should be nearly
gone -- but the width-independent intercept was never re-measured on the
amended DUT, and at the lowest charge per cycle (the 2.5 uA code at the
highest `f_ref`) a few fC is a large fraction of Icp x T_ref.  This bench
measures the signed per-pulse charge of UP-only, DN-only and simultaneous
pulses at three widths and fits Q(w) = I w + Q0 per mode, exactly RECORD-006's
method, with the operating conditions as request axes (trim code, held VOUT,
corner, supply) and three dump-buffer controls:

    actual   the Amendment 1 cp, unmodified (`.include` of the frozen snapshot)
    ideal0   XBUF replaced by an ideal unity VCVS (VDUMP = VOUT)
    matched  the same VCVS keeping the actual buffer's measured idle offset
             (VDUMP = VOUT + ofs): phase B, built from phase A's offsets

RECORD-006's `cpdiag_build.py` cannot make these edits: its regex expects the
five-pin `XBUF VOUT IBN VDUMP VDD VSS cp_dumpbuf` of the old snapshot, and the
amended `cp` instantiates the six-pin `XBUF VOUT IBN IBP VDUMP VDD VSS
cp_dumpbuf`.  Here the edited copy is a new subcircuit, `cp_idbuf`, written
inline in the deck: the top-level `cp` subckt of the frozen snapshot with its
XBUF line replaced and one added pin (OFS).  The leaf subcircuits are still
the snapshot's own (the deck `.include`s it), the diff is committed as
`cp_pulse_r2_variant.diff`, and the collector re-derives every deck from this
generator and checks its sha256 against the report.

What differs from RECORD-006's bench, and why
---------------------------------------------
- pulse spacing 60 ns -> 100 ns and the integration window +12 ns -> +60 ns
  after the pulse: the amended buffer recovers with a ~20-50 ns tail at the
  2.5 uA code and 125 C which RECORD-006's window cut off (measured on the
  slowest corner before this grid; `qt<k>` measures the remainder after the
  window and the collector grades it).
- the idle output current is carried per pulse: the amended buffer's input
  pair draws 20-40 pA of gate current at 125 C, about 1 fC over the longer
  window; `ip<k>` (the baseline before every pulse) and `i_quiet` hold it, and
  the collector subtracts it before the fit (RECORD-006's baseline was fA).
- VOUT, IREF, corner and supply are request axes, not runner constants.  Each
  is a `corners.units` rail (`Vout`, `Vbias`, `Vofs`, `Vdd`): the four ideal
  bias currents are `v(Vbias) x 1 uA` behavioural sources, so the trim code is
  the rail's value in uA, electrically the sibling decks' `dc <IREF>` sources.
- the pulse drive is behavioural (`v(VDD) x v(ucmd)`), so the 3.0 / 3.6 V
  supply endpoints scale it with the rail.

Outputs (all in this directory; nothing RECORD-005/008/009 committed is edited)
-----------------------------------------------------------------------------
    tb_cp_pulse_r2_actual.sp       the cp alone, ideal bias sources, ideal PWL drive
    tb_cp_pulse_r2_ideal.sp        the same deck on `cp_idbuf` (OFS pin on the FOFS rail)
    tb_cp_pulse_r2_matched.sp      the ideal circuit with the signed-offset banner
    cp_pulse_r2_variant.diff       unified diff: the snapshot's `cp` vs `cp_idbuf`
    pulse_r2_<actual|ideal0|matched>.request.json   306 units each
    pulse_r2_probe_<actual|ideal>.request.json      the slowest corner, one unit each
    pinned-closure.pulse-r2.csv    the 11 staged files with their sha256

Grid: 6 trim codes x 3 held-VOUT values (0.50, 1.20, 2.40 V) x 17 corners (5
MOS x {-40, 27, 125} C at 3.3 V, plus mos_tt / 27 C at 3.0 and 3.6 V) x 3
controls = 918 units.  Phase A submits `actual` and `ideal0` (612 units) and
the collector writes `corners/pulse-r2/offsets.csv` from the `actual` report;
phase B reads it and emits the `matched` request (306 units) whose `Vofs` rail
is ofs / OFS_SCALE per unit.

Submit (host policy: no local ngspice grids; probe first, then the grid):

    klt sim --batch-set pulse_r2_probe_actual.request.json \
        pulse_r2_probe_ideal.request.json --wait-for-capacity 600 ...
    klt sim --batch-set pulse_r2_actual.request.json \
        pulse_r2_ideal0.request.json --wait-for-capacity 600 ...
    python3 -I collect_pulse_r2.py ...      # writes offsets.csv
    python3 -I gen_pulse_charge_r2.py --pinned-pdk DIR --offsets corners/pulse-r2/offsets.csv
    klt sim pulse_r2_matched.request.json --wait-for-capacity 600 ...
"""
import argparse
import csv
import difflib
import hashlib
import json
import math
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
BENCH = HERE.parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))  # python3 -I: no script dir
sys.path.insert(0, str(ROOT / "sim" / "tools"))
from gen_otabuf_pvt_pinned import verify_pinned_closure  # noqa: E402
from stage_pinned_pdk import resolve_pinned_pdk  # noqa: E402

PROG = "gen_pulse_charge_r2.py"
SNAPSHOT = "netlist-snapshots/cp_otabuf_r2.spice"
#: RECORD-009's sha256 of the DR-010 Amendment 1 snapshot (RECORD-009, "DUT").
SNAPSHOT_SHA256 = "d251fd5edff40c3d21028598bed6bd806fba299b80d60f2767db7e8a63836d39"
SEED, OSDI = "cornerMOShv.lib", ("psp103", "psp103_nqs", "mosvar")

# ---- pulse plan: RECORD-006's widths and modes, a longer spacing and window ----
EDGE_S = 250e-12                 # driven edge, as run_cp_pulse_charge.sh
T0_S = 100e-9                    # first pulse; 0-100 ns is the idle window
SPACING_S = 100e-9               # between pulse starts (RECORD-006: 60 ns)
WIDTHS_S = (1.6e-9, 3.2e-9, 6.4e-9)
MODES = ("up", "dn", "both")
REPS = 2
PRE_S, POST_S = 1e-9, 60e-9      # integrate i(Vpr) from s-PRE to s+w+POST
QUIET_S = (50e-9, 90e-9)         # idle baseline before the first pulse
BASE_S = (6e-9, 1e-9)            # per-pulse baseline window (s-6n, s-1n)
PLATEAU_TRIM_S = (1.0e-9, 0.4e-9)  # plateau average from s+1n to s+w-0.4n
#: 10 ps internal timestep.  The switch commutation spikes are under-resolved
#: at coarser steps: on the slowest unit (2.5 uA, mos_ss / 125 C) the UP-only
#: 1.6 ns charge reads 4.141 / 3.943 / 3.963 / 3.969 fC at tmax 50 / 20 / 10 /
#: 5 ps (ngspice-47, this deck), so 10 ps is within 0.006 fC of the 5 ps value.
TSTEP = TMAX = "10p"
LATE_S = 10e-9                   # end-of-run settling window

#: trim code infix -> Iref, as the sibling decks name them
CODES = {"2p5": 2.5, "5": 5.0, "10": 10.0, "20": 20.0, "40": 40.0, "80": 80.0}
#: held VOUT: the real-divider loop's vc_avg band (RECORD-003: 1.04-1.40 V),
#: the sibling benches' 2.40 V operating point, and the low end of the
#: tracking window where the offset has the other sign.
VOUT_V = (0.50, 1.20, 2.40)
MOS_CORNERS = ("mos_tt", "mos_ss", "mos_ff", "mos_sf", "mos_fs")
TEMPS = (-40, 27, 125)
SUPPLY_V = (3.0, 3.6)           # mos_tt / 27 C endpoints (RECORD-008/009)
VDD_NOM = 3.3
CONTROLS = ("actual", "ideal0", "matched")
DECK_OF = {"actual": "tb_cp_pulse_r2_actual.sp",
           "ideal0": "tb_cp_pulse_r2_ideal.sp", "matched": "tb_cp_pulse_r2_matched.sp"}
#: VDUMP = VOUT + OFS_SCALE * V(FOFS), so the FOFS rail is ofs / OFS_SCALE for a
#: signed idle offset ofs = VDUMP - VOUT.  The 1e-4 gain gives the corner id
#: (3 decimals in volts) a 0.1 uV resolution of the real offset, so no two
#: conditions of one request can collide on a rounded id.
OFS_SCALE = 1e-4
#: the slowest expected corner of the grid: the pre-grid fleet probe
PROBE = {"mos": "mos_ss", "temp": 125, "vdd": VDD_NOM, "code": "2p5", "vout": 1.20}


def events():
    """[(mode, width_s, start_s)] in application order."""
    out, t = [], T0_S
    for _ in range(REPS):
        for mode in MODES:
            for w in WIDTHS_S:
                out.append((mode, w, t))
                t += SPACING_S
    return out


EVENTS = events()
TSTOP_S = EVENTS[-1][2] + SPACING_S + 20e-9


def ns(x):
    return f"{x * 1e9:.3f}n"


def pwl(active):
    """Unit-amplitude PWL: every event whose mode is in `active`, RECORD-006's shape."""
    pts = [(0.0, 0.0)]
    for mode, w, s in EVENTS:
        if mode in active:
            pts += [(s, 0.0), (s + EDGE_S, 1.0), (s + w, 1.0), (s + w + EDGE_S, 0.0)]
    return " ".join(f"{a:.6e} {b:g}" for a, b in pts)


def measurements():
    """The `.meas` cards every unit carries (no limits: this is characterization)."""
    q0, q1 = QUIET_S
    out = [
        {"name": "i_quiet", "unit": "A",
         "spice": f".meas tran i_quiet avg i(Vpr) from={ns(q0)} to={ns(q1)}"},
        {"name": "vdump_quiet", "unit": "V",
         "spice": f".meas tran vdump_quiet avg v(xcp.vdump) from={ns(q0)} to={ns(q1)}"},
        {"name": "vout_quiet", "unit": "V",
         "spice": f".meas tran vout_quiet avg v(vcp) from={ns(q0)} to={ns(q1)}"},
        {"name": "vswp_quiet", "unit": "V",
         "spice": f".meas tran vswp_quiet avg v(xcp.xlegp.sw) from={ns(q0)} to={ns(q1)}"},
        {"name": "vswn_quiet", "unit": "V",
         "spice": f".meas tran vswn_quiet avg v(xcp.xlegn.sw) from={ns(q0)} to={ns(q1)}"},
        {"name": "idd_quiet", "unit": "A",
         "spice": f".meas tran idd_quiet avg i(Vdd) from={ns(q0)} to={ns(q1)}"},
    ]
    for k, (mode, w, s) in enumerate(EVENTS):
        w0, w1 = s - PRE_S, s + w + POST_S
        w2 = s + SPACING_S - 1e-9
        out += [
            {"name": f"q{k}", "unit": "C",
             "spice": f".meas tran q{k} integ i(Vpr) from={ns(w0)} to={ns(w1)}"},
            {"name": f"qt{k}", "unit": "C",
             "spice": f".meas tran qt{k} integ i(Vpr) from={ns(w1)} to={ns(w2)}"},
            {"name": f"ip{k}", "unit": "A",
             "spice": f".meas tran ip{k} avg i(Vpr) from={ns(s - BASE_S[0])} to={ns(s - BASE_S[1])}"},
        ]
        if w >= 3.2e-9:
            out.append({"name": f"ipl{k}", "unit": "A",
                        "spice": f".meas tran ipl{k} avg i(Vpr) from={ns(s + PLATEAU_TRIM_S[0])} "
                                 f"to={ns(s + w - PLATEAU_TRIM_S[1])}"})
        if w == WIDTHS_S[-1]:
            for name, node in ((f"vdon{k}", "v(xcp.vdump)"), (f"vswpon{k}", "v(xcp.xlegp.sw)"),
                               (f"vswnon{k}", "v(xcp.xlegn.sw)")):
                out.append({"name": name, "unit": "V",
                            "spice": f".meas tran {name} find {node} at={ns(s + w)}"})
    out += [
        {"name": "vdump_late", "unit": "V",
         "spice": f".meas tran vdump_late avg v(xcp.vdump) from={ns(TSTOP_S - LATE_S)} to={ns(TSTOP_S)}"},
        {"name": "i_late", "unit": "A",
         "spice": f".meas tran i_late avg i(Vpr) from={ns(TSTOP_S - LATE_S)} to={ns(TSTOP_S)}"},
    ]
    names = [m["name"] for m in out]
    assert len(names) == len(set(names)), "measurement names repeat"
    return out


BANNER = """* sg13g2-pll :: sim/sg13cmos5l-cp-icp-trim (issue #672, RECORD-010)
* GENERATED by gen_pulse_charge_r2.py -- do not edit by hand.
* Circuit body for `klt sim` (no .control/.end; klt owns those).
* Open-loop charge-per-pulse bench on the DR-010 Amendment 1 cp: RECORD-006's
* method (../sg13cmos5l-closed-loop-lock, tb_cp_pulse_charge.sp.tmpl) with the
* operating conditions as request axes.  The cp is driven directly by ideal
* unit-amplitude PWL sources scaled by VDD (no pfd, no loop); VOUT is held by
* the ideal source Vout and the current delivered into it is measured through
* the 0 V probe Vpr (i(Vpr) > 0 = into the filter side).  The four bias
* currents are v(Vbias) x 1 uA, the Vbias rail being the trim code in uA.
* UP-only, DN-only and simultaneous pulses of three widths are applied twice
* each, {spacing_ns:.0f} ns apart.  Per pulse the deck integrates i(Vpr) from
* 1 ns before the pulse to {post_ns:.0f} ns after its end (q<k>), then over
* the remainder of the gap (qt<k>, the settling check); ip<k> is the baseline
* just before each pulse.
* DUT: ../netlist-snapshots/cp_otabuf_r2.spice (sha256 {sha})
* control={control}: {what}
"""

STIMULUS = """
Vsub sub! 0 dc 0
Vdd VDD 0 dc 3.3
Vbias VBIAS 0 dc 10
Vout vo 0 dc 1.2
Vofs fo 0 dc 0
Brefbp ibp 0 I=v(Vbias)*1e-6
Brefcp icp 0 I=v(Vbias)*1e-6
Brefbn 0 ibn I=v(Vbias)*1e-6
Brefcn 0 icn I=v(Vbias)*1e-6

* pulse drive: unit PWL x VDD (the supply rail), 250 ps edges
Vucmd ucmd 0 pwl({upw})
Vdcmd dcmd 0 pwl({dnw})
Bup up 0 V=v(VDD)*v(ucmd)
Bdn dn 0 V=v(VDD)*v(dcmd)
"""

# Preserve the historical zero-offset deck banner for its fleet report.
# The corrected matched grid uses the same circuit with a dedicated banner.
WHAT = {"matched": "ideal VCVS: VDUMP = VOUT + 1e-4 V(FOFS). FOFS = (VDUMP_actual - VOUT_actual) / 1e-4.",
        "actual": "the Amendment 1 cp, unmodified (XCP on the snapshot's `cp`).",
        "ideal0": "XBUF replaced by an ideal VCVS, VDUMP = VOUT + 1e-4 V(FOFS).  This deck serves\n"
                  "* two controls, told apart by the request's FOFS rail: ideal0 holds it at 0 V\n"
                  "* (VDUMP = VOUT); matched sets it to -ofs / 1e-4, the actual buffer's measured\n"
                  "* idle offset at that very condition (phase A), so VDUMP = VOUT - ofs."}


def cp_block(snap_text):
    """The top-level `cp` subckt of the snapshot (header comments excluded)."""
    m = re.search(r"(?ms)^\.subckt cp UP DN IBP ICP IBN ICN VOUT VDD VSS\n.*?^\.ends\n", snap_text)
    if not m:
        raise SystemExit(f"{PROG}: no top-level `cp` subckt in {SNAPSHOT}")
    return m.group(0)


XBUF_LINE = "XBUF VOUT IBN IBP VDUMP VDD VSS cp_dumpbuf\n"
#: RECORD-006 (b'): a VCVS from VOUT whose reference node carries the offset
IDEAL_XBUF = ("EDUMP VDUMP vdofs VOUT VSS 1\n"
              "Eofs vdofs VSS OFS VSS 1e-4\n")


def ideal_block(block):
    """`cp_idbuf`: the snapshot's `cp` with XBUF replaced by the offset-VCVS and
    an OFS pin added.  Every substitution is occurrence-counted."""
    for old, new in ((".subckt cp UP DN IBP ICP IBN ICN VOUT VDD VSS\n",
                      ".subckt cp_idbuf OFS UP DN IBP ICP IBN ICN VOUT VDD VSS\n"),
                     ("*.ipin UP\n", "*.ipin OFS\n*.ipin UP\n"),
                     (XBUF_LINE, IDEAL_XBUF)):
        if block.count(old) != 1:
            raise SystemExit(f"{PROG}: expected exactly one occurrence of {old!r} in the cp subckt")
        block = block.replace(old, new)
    return block


def deck_text(control, snap_text):
    """The deck a control's request names; `control` is the request's control
    (actual, ideal0 or matched) and the banner describes the deck it runs on."""
    body = (BANNER.format(spacing_ns=SPACING_S * 1e9, post_ns=POST_S * 1e9, sha=SNAPSHOT_SHA256,
                          control="ideal0|matched" if control == "ideal0" else control, what=WHAT[control])
            + f".include ../{SNAPSHOT}\n"
            + STIMULUS.format(upw=pwl({"up", "both"}), dnw=pwl({"dn", "both"})))
    if control == "actual":
        return body + "XCP up dn ibp icp ibn icn vcp VDD 0 cp\nVpr vcp vo dc 0\n"
    return (body + "* cp_idbuf: the snapshot's top-level cp with XBUF replaced "
            "(cp_pulse_r2_variant.diff)\n" + ideal_block(cp_block(snap_text))
            + "XCP fo up dn ibp icp ibn icn vcp VDD 0 cp_idbuf\nVpr vcp vo dc 0\n")


def variant_diff(snap_text):
    a, b = cp_block(snap_text), ideal_block(cp_block(snap_text))
    return "".join(difflib.unified_diff(a.splitlines(True), b.splitlines(True),
                                        f"snapshot/cp (of {SNAPSHOT})", "variant/cp_idbuf", n=1))


def condition_points():
    """(mos, temp_c, vdd, code_ua, vout_v) for the whole grid, request order."""
    pvt = [(mos, temp, VDD_NOM) for mos in MOS_CORNERS for temp in TEMPS]
    pvt += [("mos_tt", 27, vdd) for vdd in SUPPLY_V]
    return [(mos, temp, vdd, code, vout)
            for mos, temp, vdd in pvt for code in CODES.values() for vout in VOUT_V]


def fofs_of(control, ofs_v):
    """The FOFS rail of a unit: 0 for actual / ideal0, ofs / OFS_SCALE for matched."""
    if control != "matched":
        return 0.0
    if ofs_v is None or not math.isfinite(ofs_v) or abs(ofs_v) > 1.0:
        raise SystemExit(f"{PROG}: matched control needs a finite measured offset, got {ofs_v}")
    return round(ofs_v / OFS_SCALE, 6)


def units_for(control, offsets=None):
    """The grid as klt `corners.units` records (306); `offsets` maps
    (mos, temp_c, vdd_v, code_ua, vout_v) -> signed idle offset in V."""
    out = []
    for mos, temp, vdd, code, vout in condition_points():
        fofs = fofs_of(control, None if offsets is None else offsets.get((mos, temp, vdd, code, vout)))
        out.append({"process": mos, "temperature_c": temp,
                    "supply_v": {"Vdd": vdd, "Vbias": code, "Vout": vout, "Vofs": fofs}})
    return out


def probe_unit():
    p = PROBE
    return [{"process": p["mos"], "temperature_c": p["temp"],
             "supply_v": {"Vdd": p["vdd"], "Vbias": CODES[p["code"]], "Vout": p["vout"], "Vofs": 0.0}}]


def request(control, units, ng, timeout_s):
    return {
        "engine": "ngspice",
        "netlist": DECK_OF[control],
        "models": {"lib": str(ng / "models" / SEED)},
        "analysis": {"kind": "tran", "args": f"{TSTEP} {ns(TSTOP_S)} 0 {TMAX}"},
        "measurements": measurements(),
        "options": {
            "osdi_preload": [str(ng / "osdi" / f"{n}.osdi") for n in OSDI],
            "stage_model_inputs": True,
            "ngspice_init": ["set numdgt=12", "set num_threads=1"],
            "timeout_s": timeout_s,
            "max_workers": 8,
        },
        "backend": "batch",
        "batch": {"capacity_wait_s": 600, "job_timeout_s": 1500, "max_units_per_job": 100,
                  "max_concurrent_jobs": 4},
        "corners": {"units": units},
    }


def load_offsets(path):
    """{(mos, temp_c, vdd_v, code_ua, vout_v): signed idle offset in V} from the
    collector's offsets.csv; refuses a missing or non-finite condition."""
    offs = {}
    with open(path, newline="") as fh:
        for r in csv.DictReader(fh):
            v = float(r["ofs_v"])
            if not math.isfinite(v) or abs(v) > 1.0:
                raise SystemExit(f"{PROG}: {path}: non-finite or implausible offset in row {r}")
            offs[(r["mos"], int(r["temp_c"]), float(r["vdd_v"]), float(r["code_ua"]),
                  float(r["vout_v"]))] = v
    missing = [p for p in condition_points() if p not in offs]
    if missing:
        raise SystemExit(f"{PROG}: {path} lacks {len(missing)} conditions, first {missing[0]}; "
                         "run the collector on the phase-A reports first")
    return offs


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--pinned-pdk", default=None,
                    help="the ihp-sg13g2 tree holding sim/README.md's pinned model bytes "
                         "(env: PINNED_PDK). Required; verified by content.")
    ap.add_argument("--offsets", default=None,
                    help="corners/pulse-r2/offsets.csv from phase A; adds the matched "
                         "control's request (phase B)")
    ap.add_argument("--timeout-s", type=int, default=240,
                    help="per-unit engine timeout (default 240)")
    a = ap.parse_args()
    pdk = resolve_pinned_pdk(a.pinned_pdk, prog=PROG)
    rows = verify_pinned_closure(pdk, PROG)
    ng = pdk / "libs.tech" / "ngspice"

    raw = (BENCH / SNAPSHOT).read_bytes()
    if hashlib.sha256(raw).hexdigest() != SNAPSHOT_SHA256:
        raise SystemExit(f"{PROG}: {SNAPSHOT} does not hash to RECORD-009's {SNAPSHOT_SHA256}; "
                         "re-freeze it from the sibling bench")
    snap = raw.decode()
    body = snap[snap.index("* sg13g2-pll :: cp (SG13CMOS5L)"):]
    committed = (ROOT / "design" / "sg13cmos5l" / "netlist" / "cp.spice").read_text()
    if body != committed:
        raise SystemExit(f"{PROG}: {SNAPSHOT} body != design/sg13cmos5l/netlist/cp.spice; re-freeze it")

    (HERE / "cp_pulse_r2_variant.diff").write_text(variant_diff(snap))
    for control, name in DECK_OF.items():
        (HERE / name).write_text(deck_text(control, snap))
    print("wrote the actual, ideal0 and matched decks and cp_pulse_r2_variant.diff")

    offsets = load_offsets(a.offsets) if a.offsets else None
    controls = CONTROLS if offsets is not None else ("actual", "ideal0")
    for control in controls:
        name = f"pulse_r2_{control}.request.json"
        (HERE / name).write_text(json.dumps(request(control, units_for(control, offsets), ng,
                                                a.timeout_s), indent=2) + "\n")
        print(f"wrote {name}: {len(units_for(control, offsets))} units")
    for control in ("actual", "ideal0"):
        name = f"pulse_r2_probe_{control}.request.json"
        (HERE / name).write_text(json.dumps(request(control, probe_unit(), ng, a.timeout_s),
                                            indent=2) + "\n")
        print(f"wrote {name}: 1 unit")
    with open(HERE / "pinned-closure.pulse-r2.csv", "w", newline="") as fh:
        fh.write("staged_name,source_path,sha256\n")
        for name, src, h in rows:
            fh.write(f"{name},{src},{h}\n")
    print(f"pinned closure: {len(rows)} files verified against the committed manifests")


if __name__ == "__main__":
    main()
