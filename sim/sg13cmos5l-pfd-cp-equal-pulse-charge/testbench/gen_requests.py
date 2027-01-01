#!/usr/bin/env python3
"""sg13g2-pll :: sim/sg13cmos5l-pfd-cp-equal-pulse-charge (issue #846)

Render the open-loop decks and the `klt sim` deck-list request of RECORD-001:
`pfd` + `cp` + `loop_filter` (or ideal UP/DN pulses + `cp` + `loop_filter`) at
one schematic corner, and the charge the pump puts into the filter per
reference cycle.

    python3 -I gen_requests.py                       # render run/ (offline)
    python3 -I gen_requests.py --pdk-root "$PDK_ROOT" # render and stage models
    python3 -I gen_requests.py --check               # committed run/ == render

Rendering needs no PDK. Staging copies the model closure and OSDI objects
beside the decks (`run/decks/models/`, `run/decks/osdi/`) and refuses any file
whose SHA-256 differs from `pinned-closure.csv`. `--pdk-root` is the parent of
`ihp-sg13g2` (MOS HV and resistor cards, four OSDI objects) and
`ihp-sg13cmos5l` (`cap_cmomi.lib`, `cap_cmomi.osdi`). OSDI objects are
compiled on the host, so a rebuilt one has another hash:
`--accept-rebuilt-osdi` stages it anyway and the run manifest records what
was staged. Model cards are never accepted with another hash.

Stdlib only. Definitions used by `collect.py` (windows, thresholds, unit
table) live here so both read one copy.
"""
import argparse
import csv
import hashlib
import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
BENCH = HERE.parent
SNAP = BENCH / "netlist-snapshots"
RUN = HERE / "run"
CLOSURE = HERE / "pinned-closure.csv"

#: Frozen DUT snapshots (sha256 of the snapshot file, header included).
SNAPSHOTS = {
    "pfd.spice": "1d60d06d65a02942d6cb9cc0f279e4ef0d030f163ccf68ad53fd22a08a702b50",
    "cp.spice": "e6b7cdb33fc49b66995378382b73a59feb1bc1915c1ab5ae72756894ad25ce36",
    "loop_filter.spice": "bf35a7f025cfd0bd77504ef944d302c0b61b1c5ee000d8d69ee120fe545bf218",
}

# ---- operating point (one schematic corner) ------------------------------
MOS, RES, TEMP_C, VDD = "mos_tt", "res_typ", 27, 3.3
IBIAS = "10u"
F_REF = 9.375e6
T_REF = 1.0 / F_REF                 # 106.667 ns
VTH = VDD / 2                       # every width and edge time: 1.65 V
V10, V90 = 0.1 * VDD, 0.9 * VDD

# ---- stimulus timing ------------------------------------------------------
T0 = 20e-9          # start of the first REF ramp (and of every later one + k T)
EDGE = 100e-12      # linear 0-100 % ramp of REF and FB
#: Ideal UP/DN edge shapes, (rise ramp, fall ramp), linear 0-100 %.  `e100` is
#: the fast shape; `epfd` copies the detector's own output edges (10-90 %:
#: 235-252 ps rising, 357-370 ps falling, measured on pfd_v1p19_d0p00_t10).
EDGES = {"e100": (100e-12, 100e-12), "epfd": (300e-12, 450e-12)}
PRE = 5e-9          # a cycle window opens this long before its REF ramp
TAIL = 2e-9         # the transient stops this long after the last window closes
IDEAL_WIDTH = 750e-12   # ideal UP/DN width between 50 % crossings
IDEAL_LAG = 400e-12     # ideal UP/DN ramp starts this long after the REF slot
QUIET = 10e-9           # idle-current average: the last 10 ns of a window
PRE_SAMPLE = 3e-9       # "pre-pulse" sample: 3 ns into the window (2 ns before the ramp)

VCTRLS = (0.80, 1.19, 1.65, 2.10)
DELAYS_NS = (0.0, 1.0, 2.0, 2.25)
STEPS_PS = (10.0, 5.0, 2.5)

OSDI = ("psp103", "psp103_nqs", "mosvar", "r3_cmc", "cap_cmomi")


def n_cycles(step_ps):
    """Cycles simulated: three at the 10 ps step, two at a finer one (cycle 2
    is the one every table reports; cycle 3 only shows the drift)."""
    return 3 if step_ps >= 10.0 else 2


def tstop(step_ps):
    return window(n_cycles(step_ps))[1] + TAIL


def window(k):
    """[start, end] of reference cycle k (1-based): one period, opening PRE
    before the k-th REF ramp starts."""
    start = T0 - PRE + (k - 1) * T_REF
    return start, start + T_REF


def tag(x, unit=""):
    return f"{x:.2f}".replace(".", "p") + unit


def step_tag(ps):
    return ("%g" % ps).replace(".", "p")


def units():
    """The unit table: every deck this record runs.  A unit is
    (id, stimulus, pump, vctrl0, fb_delay_ns or None, max step ps, group,
    edge), `stimulus` being `pfd` or `ideal` and `edge` a key of EDGES for an
    ideal unit, else ""."""
    out = []
    for v in VCTRLS:                               # criteria 1-2
        out.append((f"pfd_v{tag(v)}_d0p00_t10", "pfd", "cp", v, 0.0, 10.0, "equal", ""))
        for e in EDGES:
            out.append((f"ideal_{e}_v{tag(v)}_t10", "ideal", "cp", v, None, 10.0, "equal", e))
    for ps in STEPS_PS:                            # criterion 3
        for d in DELAYS_NS:
            uid = f"pfd_v1p19_d{tag(d)}_t{step_tag(ps)}"
            if uid not in {u[0] for u in out}:
                out.append((uid, "pfd", "cp", 1.19, d, ps, "delay", ""))
    out.append(("ideal_epfd_v1p19_t2p5", "ideal", "cp", 1.19, None, 2.5, "delay", "epfd"))
    for v in VCTRLS:                               # criterion 4
        for e in EDGES:
            out.append((f"idealzc_{e}_v{tag(v)}_t10", "ideal", "cp_zc", v, None, 10.0,
                        "complement", e))
        out.append((f"pfdzc_v{tag(v)}_d0p00_t10", "pfd", "cp_zc", v, 0.0, 10.0,
                    "complement", ""))
    return out


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def s(x):
    """A time or voltage as ngspice reads it, exact to the float."""
    return f"{x:.9e}"


def cp_zc_variant(cp_text):
    """`cp_zc`: the snapshot's top-level `cp` with the two switch complements
    driven by zero-delay ideal inversions.  XIUP and XIDN stay on UP and DN
    as loads; their outputs go to the otherwise unconnected UPBX and DNBX."""
    top = cp_text.split(".ends", 1)[0]
    start = top.index(".subckt cp ")
    body = top[start:]
    edits = (
        (".subckt cp UP DN", ".subckt cp_zc UP DN"),
        ("XIUP UP UPB VDD VSS inv_hv\n",
         "XIUP UP UPBX VDD VSS inv_hv\nBUPB UPB VSS V=v(VDD,VSS)-v(UP,VSS)\n"),
        ("XIDN DN DNB VDD VSS inv_hv\n",
         "XIDN DN DNBX VDD VSS inv_hv\nBDNB DNB VSS V=v(VDD,VSS)-v(DN,VSS)\n"),
    )
    for old, new in edits:
        if body.count(old) != 1:
            raise SystemExit(f"cp snapshot: expected exactly one {old.strip()!r}")
        body = body.replace(old, new)
    head = ("* sg13g2-pll :: sim/sg13cmos5l-pfd-cp-equal-pulse-charge (issue #846)\n"
            "* GENERATED by gen_requests.py from netlist-snapshots/cp.spice -- a\n"
            "* diagnostic control, not a design.  Top level only; the leaf\n"
            "* subcircuits are the snapshot's own (dut/cp.spice).\n")
    return head + body + ".ends\n"


def pulse(td, width50, rise=EDGE, fall=EDGE):
    """PULSE args for a 0..VDD pulse whose rising ramp starts at td, with
    linear `rise` and `fall` ramps and `width50` between its 50 % crossings."""
    top = width50 - rise / 2 - fall / 2
    if top <= 0:
        raise SystemExit("pulse: ramps leave no flat top")
    return f"pulse(0 {VDD} {s(td)} {s(rise)} {s(fall)} {s(top)} {s(T_REF)})"


def meas_cards(stim, step_ps):
    """(name, ngspice `meas` tail) for every number the collector reads."""
    m = []
    cycles = n_cycles(step_ps)
    w1 = window(1)[0]
    m.append(("ib0", f"avg i(vs) from={s(w1 - QUIET)} to={s(w1)}"))
    for k in range(1, cycles + 1):
        a, b = window(k)
        m += [
            (f"q{k}", f"integ i(vs) from={s(a)} to={s(b)}"),
            (f"ib{k}", f"avg i(vs) from={s(b - QUIET)} to={s(b)}"),
            (f"vc_open{k}", f"find v(vc) at={s(a)}"),
            (f"vc_pre{k}", f"find v(vc) at={s(a + PRE_SAMPLE)}"),
            (f"vc_close{k}", f"find v(vc) at={s(b)}"),
            (f"vnz_pre{k}", f"find v(xlf.nz) at={s(a + PRE_SAMPLE)}"),
            (f"vdump_pre{k}", f"find v(xcp.vdump) at={s(a + PRE_SAMPLE)}"),
            (f"vswp_pre{k}", f"find v(xcp.xlegp.sw) at={s(a + PRE_SAMPLE)}"),
            (f"vswn_pre{k}", f"find v(xcp.xlegn.sw) at={s(a + PRE_SAMPLE)}"),
            (f"wup{k}", f"trig v(up) val={VTH} rise={k} targ v(up) val={VTH} fall={k}"),
            (f"wdn{k}", f"trig v(dn) val={VTH} rise={k} targ v(dn) val={VTH} fall={k}"),
            (f"tup_r{k}", f"when v(up)={VTH} rise={k}"),
            (f"tup_f{k}", f"when v(up)={VTH} fall={k}"),
            (f"tdn_r{k}", f"when v(dn)={VTH} rise={k}"),
            (f"tdn_f{k}", f"when v(dn)={VTH} fall={k}"),
            (f"tupb_f{k}", f"when v(xcp.upb)={VTH} fall={k}"),
            (f"tupb_r{k}", f"when v(xcp.upb)={VTH} rise={k}"),
            (f"tdnb_f{k}", f"when v(xcp.dnb)={VTH} fall={k}"),
            (f"tdnb_r{k}", f"when v(xcp.dnb)={VTH} rise={k}"),
        ]
    k = 2
    m += [
        ("up_tr2", f"trig v(up) val={V10:.2f} rise={k} targ v(up) val={V90:.2f} rise={k}"),
        ("up_tf2", f"trig v(up) val={V90:.2f} fall={k} targ v(up) val={V10:.2f} fall={k}"),
        ("dn_tr2", f"trig v(dn) val={V10:.2f} rise={k} targ v(dn) val={V90:.2f} rise={k}"),
        ("dn_tf2", f"trig v(dn) val={V90:.2f} fall={k} targ v(dn) val={V10:.2f} fall={k}"),
        ("upb_tf2", f"trig v(xcp.upb) val={V90:.2f} fall={k} targ v(xcp.upb) val={V10:.2f} fall={k}"),
        ("upb_tr2", f"trig v(xcp.upb) val={V10:.2f} rise={k} targ v(xcp.upb) val={V90:.2f} rise={k}"),
        ("dnb_tf2", f"trig v(xcp.dnb) val={V90:.2f} fall={k} targ v(xcp.dnb) val={V10:.2f} fall={k}"),
        ("dnb_tr2", f"trig v(xcp.dnb) val={V10:.2f} rise={k} targ v(xcp.dnb) val={V90:.2f} rise={k}"),
    ]
    a2, b2 = window(2)
    m += [
        ("vc_min2", f"min v(vc) from={s(a2)} to={s(b2)}"),
        ("vc_max2", f"max v(vc) from={s(a2)} to={s(b2)}"),
        ("vdump_min2", f"min v(xcp.vdump) from={s(a2)} to={s(b2)}"),
        ("vdump_max2", f"max v(xcp.vdump) from={s(a2)} to={s(b2)}"),
        ("vswp_max2", f"max v(xcp.xlegp.sw) from={s(a2)} to={s(b2)}"),
        ("vswn_min2", f"min v(xcp.xlegn.sw) from={s(a2)} to={s(b2)}"),
    ]
    if stim == "pfd":
        for k in range(1, cycles + 1):
            m += [(f"tref_r{k}", f"when v(ref)={VTH} rise={k}"),
                  (f"tfb_r{k}", f"when v(fb)={VTH} rise={k}")]
    return m


def deck(unit):
    uid, stim, pump, vctrl, delay_ns, step_ps, group, edge = unit
    L = [
        "* sg13g2-pll :: sim/sg13cmos5l-pfd-cp-equal-pulse-charge (issue #846, RECORD-001)",
        "* GENERATED by gen_requests.py -- do not edit by hand.",
        f"* unit {uid}: stimulus={stim} pump={pump} vctrl0={vctrl:.2f} V "
        f"fb_delay={'n/a' if delay_ns is None else '%.2f ns' % delay_ns} "
        f"max step={step_ps:g} ps group={group}"
        + (f" edge={edge}" if edge else ""),
        f"* Corner {MOS}/{RES}/cap_typ, {TEMP_C} C, {VDD} V, ideal {IBIAS}A bias, "
        f"f_ref {F_REF / 1e6:g} MHz.",
        "* Charge into the filter is the integral of i(Vs): Vs is a 0 V source from",
        "* the pump output `o` to the filter node `vc`, so i(Vs) > 0 flows into the",
        "* filter.  Cycle k is one reference period opening 5 ns before the k-th",
        "* REF ramp starts.  Widths and edge times are taken at VDD/2 = 1.65 V.",
        f".lib models/cornerMOShv.lib {MOS}",
        f".lib models/cornerRES.lib {RES}",
        "* cap_typ: the one cap card this DUT uses (see RECORD-001, PDK).",
        ".include models/cap_cmomi.lib",
    ]
    if stim == "pfd":
        L.append(".include dut/pfd.spice")
    L.append(".include dut/cp.spice")
    if pump == "cp_zc":
        L.append(".include dut/cp_zc.spice")
    L += [
        ".include dut/loop_filter.spice",
        ".global sub!",
        f".temp {TEMP_C}",
        "Vsub sub! 0 dc 0",
        f"Vdd vdd 0 dc {VDD}",
        f"Ibp ibp 0 dc {IBIAS}",
        f"Icp icp 0 dc {IBIAS}",
        f"Ibn 0 ibn dc {IBIAS}",
        f"Icn 0 icn dc {IBIAS}",
    ]
    if stim == "pfd":
        L += [
            f"* REF and FB: 50 % duty, {EDGE * 1e12:g} ps linear ramps; FB ramp starts "
            f"{delay_ns:.2f} ns after REF's.",
            f"Vref ref 0 {pulse(T0, T_REF / 2)}",
            f"Vfb fb 0 {pulse(T0 + delay_ns * 1e-9, T_REF / 2)}",
            "Xpfd ref fb up dn vdd 0 pfd",
        ]
        ic = " v(up)=0 v(dn)=0"
    else:
        rise, fall = EDGES[edge]
        # Both shapes cross 50 % at the same instants: IDEAL_LAG + 50 ps after
        # the REF slot on the way up, IDEAL_WIDTH later on the way down.
        td = T0 + IDEAL_LAG + EDGE / 2 - rise / 2
        card = pulse(td, IDEAL_WIDTH, rise, fall)
        L += [
            "* Identical simultaneous UP and DN: two ideal sources with the same card,",
            f"* {IDEAL_WIDTH * 1e12:g} ps between 50 % crossings, linear ramps of "
            f"{rise * 1e12:g} ps up and {fall * 1e12:g} ps down ({edge}),",
            f"* crossing 50 % {(IDEAL_LAG + EDGE / 2) * 1e12:g} ps after each REF slot.  "
            "No pfd in this deck.",
            f"Vup up 0 {card}",
            f"Vdn dn 0 {card}",
        ]
        ic = ""
    L += [
        f"Xcp up dn ibp icp ibn icn o vdd 0 {pump}",
        "Vs o vc dc 0",
        "Xlf vc 0 loop_filter",
        f".ic v(vc)={vctrl:.2f} v(o)={vctrl:.2f} v(xlf.nz)={vctrl:.2f}{ic}",
        ".control",
    ]
    L += [f"pre_osdi osdi/{n}.osdi" for n in OSDI]
    saves = ["v(up)", "v(dn)", "v(o)", "v(vc)", "v(xlf.nz)", "v(xcp.upb)",
             "v(xcp.dnb)", "v(xcp.vdump)", "v(xcp.xlegp.sw)", "v(xcp.xlegn.sw)",
             "i(vs)", "i(vdd)"]
    if stim == "pfd":
        saves = ["v(ref)", "v(fb)"] + saves
    L += [
        "set numdgt=12",
        "save " + " ".join(saves),
        f"tran {step_ps:g}p {s(tstop(step_ps))} 0 {step_ps:g}p",
    ]
    cards = meas_cards(stim, step_ps)
    L += [f"meas tran {name} {tail}" for name, tail in cards]
    L.append("echo RESULTS-BEGIN")
    L += [f"print {name}" for name, _ in cards]
    L += ["echo RESULTS-END", "rusage time", ".endc", ".end"]
    return "\n".join(L) + "\n"


def request(unit_rows):
    return {
        "engine": "ngspice",
        "backend": "batch",
        "models": {"pdk": "ihp-sg13cmos5l"},
        "decks": [{"id": u[0], "deck": f"decks/{u[0]}.sp",
                   "timeout_s": {10.0: 600, 5.0: 900}.get(u[5], 1200)}
                  for u in unit_rows],
        "options": {"timeout_s": 600, "max_workers": 8,
                    "ngspice_init": ["set num_threads=1"]},
        # One job: a 10 ps deck takes under 20 s of analysis on a fleet
        # worker, so the 36 decks need one launch, not five.  The fleet kills
        # a job at 3600 s.
        "batch": {"capacity_wait_s": 600, "job_timeout_s": 3600},
    }


def render(out):
    """Write decks, the cp_zc control and the request under `out`.  Offline."""
    decks = out / "decks"
    (decks / "dut").mkdir(parents=True, exist_ok=True)
    for name, want in SNAPSHOTS.items():
        got = sha256(SNAP / name)
        if got != want:
            raise SystemExit(f"netlist-snapshots/{name}: sha256 {got}, expected {want}")
        shutil.copyfile(SNAP / name, decks / "dut" / name)
    (decks / "dut" / "cp_zc.spice").write_text(
        cp_zc_variant((SNAP / "cp.spice").read_text()))
    rows = units()
    ids = [u[0] for u in rows]
    if len(set(ids)) != len(ids):
        raise SystemExit("duplicate unit id")
    for u in rows:
        (decks / f"{u[0]}.sp").write_text(deck(u))
    (out / "request.json").write_text(json.dumps(request(rows), indent=2) + "\n")
    with (out / "units.csv").open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["unit_id", "stimulus", "pump", "edge", "vctrl0_v", "fb_delay_ns",
                    "max_step_ps", "cycles", "group", "deck_sha256"])
        for u in rows:
            w.writerow([u[0], u[1], u[2], u[7], f"{u[3]:.2f}",
                        "" if u[4] is None else f"{u[4]:.2f}", f"{u[5]:g}",
                        n_cycles(u[5]), u[6], sha256(decks / f"{u[0]}.sp")])
    return rows


def closure_sources(pdk_root):
    """staged name -> source path, for the pinned closure's 18 files."""
    g2 = Path(pdk_root) / "ihp-sg13g2" / "libs.tech" / "ngspice"
    c5 = Path(pdk_root) / "ihp-sg13cmos5l" / "libs.tech" / "ngspice"
    out = {}
    with CLOSURE.open(newline="") as f:
        for row in csv.DictReader(f):
            kind, name = row["staged_name"].split("/", 1)
            tree = c5 if row["tree"] == "ihp-sg13cmos5l" else g2
            out[row["staged_name"]] = (tree / kind / name, row["sha256"])
    return out


def stage(out, pdk_root, accept_rebuilt_osdi):
    rows = []
    for staged, (src, want) in closure_sources(pdk_root).items():
        if not src.is_file():
            raise SystemExit(f"pinned closure: missing {src}")
        got = sha256(src)
        if got != want:
            if not (staged.startswith("osdi/") and accept_rebuilt_osdi):
                raise SystemExit(f"pinned closure: {staged} is {got}, expected {want} ({src})")
            print(f"note: staging rebuilt {staged} ({got})", file=sys.stderr)
        dest = out / "decks" / staged
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dest)
        rows.append((staged, str(src.resolve()), got))
    with (out / "staged-closure.csv").open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["staged_name", "source_path", "sha256"])
        w.writerows(rows)
    return rows


def check():
    """The committed run/ equals a fresh render (staged models excluded)."""
    import tempfile
    bad = []
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        rows = render(tmp)
        names = ["request.json", "units.csv", "decks/dut/cp_zc.spice"]
        names += [f"decks/{u[0]}.sp" for u in rows]
        for name in names:
            have = RUN / name
            if not have.is_file() or have.read_bytes() != (tmp / name).read_bytes():
                bad.append(name)
        extra = sorted(p.name for p in (RUN / "decks").glob("*.sp")
                       if p.name not in {f"{u[0]}.sp" for u in rows})
        bad += [f"decks/{n} (not in the unit table)" for n in extra]
    if bad:
        raise SystemExit("run/ differs from a fresh render: " + ", ".join(bad))
    print(f"run/ matches a fresh render: {len(rows)} decks, request, units, cp_zc")


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--outdir", type=Path, default=RUN)
    ap.add_argument("--pdk-root", type=Path,
                    help="parent of ihp-sg13g2 and ihp-sg13cmos5l; stages the model closure")
    ap.add_argument("--accept-rebuilt-osdi", action="store_true")
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    if args.check:
        return check()
    rows = render(args.outdir)
    print(f"rendered {len(rows)} decks under {args.outdir}")
    if args.pdk_root:
        staged = stage(args.outdir, args.pdk_root.resolve(), args.accept_rebuilt_osdi)
        print(f"staged {len(staged)} model and OSDI files")
    else:
        print("models not staged (no --pdk-root): the decks will not run as they are")


if __name__ == "__main__":
    main()
