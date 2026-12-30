#!/usr/bin/env python3
"""Render the issue-#402 divider max-frequency campaign as `klt sim` decks
requests that run against the **pinned** `ihp-sg13cmos5l` tree.

    python3 -I gen_maxfreq_requests.py --pinned-pdk DIR [--expected-manifest CSV] [--outdir DIR] PHASE
        [--units UID[,UID...]] [--brackets FILE] [--first-fail-mhz F --neighbor-mhz F]
        [--timeout-s S] [--dut-snapshot FILE] [--ic-map FILE | --pex]

A DUT snapshot that is not the schematic hierarchy (a flattened or PEX
netlist renamed to `divider_chain`) names its latch states differently from
the `.ic` lines the template carries: `--ic-map FILE` (JSON {template node:
DUT node}) renames exactly those 26 nodes, and nothing else in the deck.

For a raw nominal klt extraction, use --pex --dut-snapshot FILE with detail
or alln. The original extraction is staged verbatim. The bench drives the
extracted pin order, grounds vsubs, and probes the flat internal node names.

PHASE is one of:

  anchors   2 nominal units (640 MHz and 1280 MHz, N=64, mos_tt/27 C/3.3 V)
            with per-stage edge counts. These anchor the harness against the
            committed three-point bracket of
            sim/sg13cmos5l-closed-loop-real-divider RECORD-001 (exact 64 at
            640 MHz, 96 at 1.28 GHz, same byte-identical DUT). Run LOCALLY,
            one unit per request (`--units`), per host policy.
  coarse    the sweep grid: N in {64, 127} x 9 PVT corners x 16 coarse
            frequencies (640 -> 1562 MHz in 64 MHz steps plus 1562 MHz).
            Batch fleet.
  refine    interpolation points (--brackets FILE, the JSON the collector
            writes) at REFINE_STEP_MHZ inside each established coarse bracket.
            Missing lower coarse points defer refinement. Batch fleet.
  detail    issue #514 endpoint screens (640 and 1562 MHz, both endpoint
            codes, nine corners). Save stage counts and mean divider supply
            current; at band top also dump both polarities through XFRT.
  firstfail  per-stage counts at each failure with all lower requested points measured (--brackets).
  alln      every programming word at 1562 MHz across the nine corners.
  mech      issue #514's swallow-timing evidence: N=127 at 1562 MHz at the
            nine corners plus both codes at mos_tt/125 C/640 MHz, per-stage
            counts and a two-period dump of the XD0..XD2 modulus path
            (mod0..mod2, the one-shot net1, the three cells' dq/dmodout and
            the XD0 flops' state nodes) with the stage nodes. Batch fleet.
  controls  one 10 ps resolution-control unit at the nominal first-failing
            frequency plus two wave-dump units (first-fail + neighbour,
            N=64 nominal) for the failing-stage isolation. Batch fleet.
  diag      issue #515's diagnosis bracket on the SAME DUT snapshot, every
            unit with per-stage edge counts and an arbitrary programming
            word (six bits of N - 64, P5..P0 -- these words stay out of the
            coarse/refine grid and its bounds): the hot N=127 point
            (mos_tt/125 C/3.3 V/640 MHz) with an XD0 modulus-probe wave dump
            and its 27 C passing control, the frequency / MOS-corner /
            temperature / code bracket around it, and the 100 MHz controls
            (one with the functional deck's drive shape). Batch fleet.
  repair    issue #515's fix evidence: the same 19-vector XD0 modulus-path
            wave dump of the diag step-1 units (N=127, 640 MHz) at the hot
            point, its 27 C control and the slow/hot point RECORD-002's
            probes still missed (mos_ss/125 C), rendered against the
            REPAIRED chain (`--dut-snapshot`, mandatory for this phase).
            Batch fleet. The repaired chain's coarse/refine sweep is the
            ordinary coarse/refine phase rendered with `--dut-snapshot`
            into a separate --outdir, so RECORD-001's decks stay untouched.

The historical divider campaign used the split CMOS5L tree at `607e18d4`
beside SG13G2 at `5cccb161`. To replay it in a fresh directory, pass
`--expected-manifest testbench/maxfreq/staged_pdk.sha256.csv` (bench-relative
path). sim/README.md documents the current pin and the historical layout.
This generator uses the shared
`sim/tools/stage_pinned_pdk.py` staging (issue #544; the #318 mechanism
introduced by `../../sg13cmos5l-vco-kvco-table/testbench/gen_rerun318.py`):
the pinned tree's corner-library closure and OSDI objects are
copied BESIDE the decks (`decks/models/`, `decks/osdi/`) and the decks name
them by relative path, which `klt sim`'s deck-list preservation contract
stages from the submitting host -- so the pinned bytes ship with the job
and `$PDK_ROOT` is never read. The DUT itself is a frozen snapshot
(../netlist-snapshots/, `divider_chain.spice` unless --dut-snapshot names
another) staged beside the decks the same way, as `decks/divider_chain.spice`
with its sha256 in `staged_dut.sha256`; the deck text does not depend on
which DUT is staged (the deck only `.include`s that name), so a unit's deck
sha256 is comparable across DUTs.

The deck, per-unit timing and the drive shape (80 ps edges, ~50 % duty)
are documented in tb_div_maxfreq.sp.tmpl's header. Outputs per phase:

  OUTDIR/decks/<uid>.sp          one rendered deck per unit (shipped byte for byte)
  OUTDIR/decks/divider_chain.spice  the DUT, beside the decks (`.include` resolves there)
  OUTDIR/decks/models/, osdi/    the staged pinned-PDK files
  OUTDIR/<phase>.request.json    one `decks[]` request per phase
  OUTDIR/manifest.json           uid -> unit metadata (read by collect_maxfreq.py)
  OUTDIR/<phase>.decks.sha256.csv  per-unit deck sha256 (attested independently by klt)
  OUTDIR/staged_pdk.sha256.csv   per-file sha256 of every staged pinned-PDK file
  OUTDIR/staged_dut.sha256       sha256 and source of the staged DUT snapshot

Submit with (host policy: grids go to the batch fleet, never local loops):

    klt sim OUTDIR/coarse.request.json --backend batch --submit-only \
        --wait-for-capacity 600 -o OUTDIR/run-coarse --format json
    # poll --job-status, then collect:
    klt sim OUTDIR/coarse.request.json --backend batch \
        --attach OUTDIR/run-coarse/batch-shards.json \
        -o OUTDIR/run-coarse --format json --report-out OUTDIR/coarse.report.json
"""
import argparse
import csv
import json
import pathlib
import re
import shutil
import sys

HERE = pathlib.Path(__file__).resolve().parent
RECORD = HERE.parent
REPO = HERE.parents[2]

sys.path.insert(0, str(HERE))  # python3 -I: no script dir
from maxfreq_grid import BOTTOM_MHZ, COARSE_MHZ, REFINE_STEP_MHZ, TOP_MHZ, refine_frequencies  # noqa: E402

sys.path.insert(0, str(REPO / "sim" / "tools"))  # python3 -I: no script dir
from stage_pinned_pdk import (  # noqa: E402
    resolve_pinned_pdk, sha256, stage_pinned_pdk, write_staged_manifest,
)

PDK = "ihp-sg13cmos5l"
OSDI = ["psp103", "psp103_nqs", "mosvar"]
DUT = "divider_chain.spice"
TMPL = "tb_div_maxfreq.sp.tmpl"
# Keep the original model provenance on historical schematic deck replays.
SCHEMATIC_PDK_PROVENANCE = """* PDK provenance: the deck names the PINNED model files relative to itself
* (`models/`, `osdi/`). `klt sim`'s deck-list preservation contract stages
* those files from the submitting host -- the pinned
* `ihp-sg13cmos5l 607e18d4...` checkout's bytes (staged by the generator,
* which refuses to run without `--pinned-pdk`) -- so neither this deck nor
* the record may cite `$PDK_ROOT` (that resolves on the worker to the
* newer, unpinned fleet image). See ../records/RECORD-001."""
PEX_PDK_PROVENANCE = "* PDK provenance: see staged_pdk.sha256.csv beside the request."
PEX_PORTS = "CKIN CKIN_VCO DIVOUT FB P0 P1 P2 P3 P4 P5 VDD_DIV VSS"
SCHEMATIC_INSTANCE = "Xdiv ck ck p0 p1 p2 p3 p4 p5 fb divout vdd 0 divider_chain"
PEX_INSTANCE = "Vsubstrate vsubs 0 0\nXdiv ck ck divout fb p0 p1 p2 p3 p4 p5 vdd 0 pll_divider_chain"
RELTOL = "0.001"

# ---- campaign geometry (stated in RECORD-001; do not edit independently) -----
CORNER_TT = ("mos_tt", 27, 3.3)
# RECORD-003's / rerun233's 9-point baseline star (gen_rerun233_requests.py PVT):
# 5 MOS corners at 27 C/3.3 V, tt at -40 C and 125 C, tt at 2.97 V and 3.63 V.
# The supply axis is +/-10 % (2.97/3.63 V), NOT the 3.0/3.6 V of the supply-range
# campaign; temperature is mos_tt-only at the extremes (no 5x3x3 star: that
# would be 36 corners RECORD-003 never ran).
PVT = [
    ("mos_tt", 27, 3.3), ("mos_ss", 27, 3.3), ("mos_ff", 27, 3.3),
    ("mos_sf", 27, 3.3), ("mos_fs", 27, 3.3),
    ("mos_tt", -40, 3.3), ("mos_tt", 125, 3.3),
    ("mos_tt", 27, 2.97), ("mos_tt", 27, 3.63),
]
WORDS = {64: "000000", 127: "111111"}   # written P5..P0, corners/func.csv convention
N_LIST = sorted(WORDS)

# TSTOP = START_PERIODS*N/f + SETTLE_GUARD_S, scored window (collector):
# [SETTLE_PERIODS*N/f, SCORE_END_PERIODS*N/f] => SCORE_PERIODS periods.
# The first post-startup FB edge is shifted by the .ic settling glitch
# (measured 6.7 ns at the 640 MHz anchor, i.e. < 0.07*N/f). The window is
# defined in TIME: an FB period is scored iff it lies fully inside it, and
# in the committed data the first scored period is 2 or 3, never 4.
START_PERIODS = 8.0
SETTLE_GUARD_S = 20e-9
MIN_TSTOP_S = 250e-9
SETTLE_PERIODS = 2.0
SCORE_END_PERIODS = 7.5
SCORE_PERIODS = 4
EDGE_P = 80e-12          # clock edge rate: the tb_div_speed.sp.tmpl convention
FUNC_EDGE_P = 60e-12     # tb_div_func.sp.tmpl's drive: 60 ps edges and a
FUNC_PW = 0.44           # pulse width of 0.44*T (RECORD-003's functional bench)
# The template's `.ic <v(node)=value> ...` lines (the latch symmetry break).
IC_LINE_RE = re.compile(r"(?m)^(\.ic\s+)(.*)$")
IC_NODE_RE = re.compile(r"v\(([^)]+)\)")

TIMEOUT_S = 900
# diag: per-unit timeout by transient length. RECORD-001's 1.6 us N=127 units
# took 257-301 s on the fleet; the low-frequency bracket points differ only
# through TSTOP (8*N/f + 20 ns), so the budget follows it with > 1.4x margin.
DIAG_TIMEOUT_TIERS = ((1.7e-6, 900), (3.3e-6, 1500), (5.3e-6, 1800),
                      (10.3e-6, 3000))

# diag wave units: the XD0 modulus path the eight-vector stage dump omits.
# (vector, column name): MODIN of XD0 (= MODOUT of XD1) and of XD1, the two
# flops' D inputs and the AND/NAND before them, the swallow term (t1), the
# MODOUT of XD0 (net1) and the master/slave nodes that launch it.
DIAG_PROBES = [
    ("v(xdiv.mod0)", "mod0"), ("v(xdiv.mod1)", "mod1"),
    ("v(xdiv.xd1.dmodout)", "xd1_dmodout"),
    ("v(xdiv.xd0.dmodout)", "xd0_dmodout"), ("v(xdiv.xd0.nm)", "xd0_nm"),
    ("v(xdiv.net1)", "modout0"), ("v(xdiv.xd0.t1)", "xd0_t1"),
    ("v(xdiv.xd0.dq)", "xd0_dq"),
    ("v(xdiv.xd0.xdffm.m)", "xd0_dffm_m"), ("v(xdiv.xd0.xdffm.s)", "xd0_dffm_s"),
    ("v(xdiv.xd0.xdffq.m)", "xd0_dffq_m"),
]


def g(x, fmt=".6e"):
    return format(x, fmt)


def num(x):
    return str(x)


def tag(mos, temp, vdd):
    return f"{mos}_{temp}c_{vdd}".replace("-", "m").replace(".", "v")


def unit_id(n, mos, temp, vdd, fmhz, suffix=""):
    return f"n{n}_{tag(mos, temp, vdd)}_f{fmhz:04d}{suffix}"


def drive_shape(meta, tper):
    """(edge_s, high_time_s) of the CKIN pulse: this bench's 80 ps edges and
    ~50 % duty (the tb_div_speed.sp.tmpl convention), or -- `drive: "func"`
    -- the functional deck's 60 ps edges and 0.44*T pulse width, so a control
    can vary the drive shape and nothing else."""
    if meta.get("drive") == "func":
        return FUNC_EDGE_P, FUNC_PW * tper
    return EDGE_P, tper / 2.0 - EDGE_P


def timing(n, fmhz, tstep_s, edge_p=EDGE_P, high=None):
    f = fmhz * 1e6
    tstop = START_PERIODS * n / f + SETTLE_GUARD_S
    if tstop < MIN_TSTOP_S:
        tstop = MIN_TSTOP_S
    tstop = -(-tstop // tstep_s) * tstep_s          # round up to a tstep multiple
    tper = 1.0 / f
    ch = tper / 2.0 - edge_p if high is None else high
    if ch <= 0:
        raise SystemExit(f"{fmhz} MHz: high time {ch}s <= 0 at {edge_p*1e12:.0f} ps edges")
    k_ck = int(tstop * f) + 1                       # CKIN risings within TSTOP (+ margin)
    k_fb = int(tstop * f / n) + 3                   # FB risings (+ startup/lateness margin)
    return {"tper": tper, "ch": ch, "tstop": tstop,
            "t_settle": SETTLE_PERIODS * n / f, "t_score_end": SCORE_END_PERIODS * n / f,
            "k_ck": k_ck, "k_fb": k_fb}


STAGE_NODES = ["v(ck)", "v(xdiv.ck1)", "v(xdiv.ck2)", "v(xdiv.ck3)",
               "v(xdiv.ck4)", "v(xdiv.ck5)", "v(fb)", "v(divout)"]


def meas_lines(t, stage_counts, tstep_s):
    """`.meas ... rise=k` lines: the FIRST VDD/2 crossing of every rising edge,
    per node. Meas interpolates on the solver's own points (<= tstep apart),
    not on a re-gridded wave, so the crossing times do not depend on a
    `linearize` pass."""
    lines = []
    names = (["tck"] + [f"tck{i}" for i in range(1, 6)] + ["tfb", "tdvo"]) \
        if stage_counts else ["tck", "tfb"]
    vecs = (STAGE_NODES if stage_counts else ["v(ck)", "v(fb)"])
    vdd50 = t["vdd50"]
    for name, vec in zip(names, vecs):
        kmax = t["k_fb"] if vec == "v(fb)" else t["k_ck"]
        for k in range(1, kmax + 1):
            lines.append(f".meas tran {name}_{k} when {vec}={num(vdd50)} rise={k}")
    return lines


def ic_remap(text, ic_map):
    """Rewrite the `.ic` lines' node names through `ic_map`.

    `ic_map` is {template node: DUT node}, e.g. `xdiv.xd0.xdffq.m` ->
    `xdiv.XD0_XDFFQ_M` for a DUT snapshot whose latch states sit under
    another hierarchy than the one the template addresses (a PEX netlist,
    flat inside one subcircuit, renamed to `divider_chain`). Only the `.ic` lines change: the drive, the
    programming sources, the save list and the `.meas` nodes are top-level and
    stay byte-identical, so both DUTs get the same stimulus and window. Every
    `.ic` node must be mapped -- an unmapped one would address a node the DUT
    does not have -- so a partial map is an error, not a smaller `.ic`.
    """
    if not ic_map:
        return text
    unmapped = []

    def line(m):
        def node(v):
            name = v.group(1).lower()
            if name not in ic_map:
                unmapped.append(v.group(1))
                return v.group(0)
            return f"v({ic_map[name]})"
        return m.group(1) + IC_NODE_RE.sub(node, m.group(2))

    out = IC_LINE_RE.sub(line, text)
    if unmapped:
        raise SystemExit(f"ic map has no entry for .ic node(s) {sorted(set(unmapped))}")
    return out


def render_deck(meta, t, ic_map=None):
    mos, temp, vdd = meta["mos"], meta["temp"], meta["vdd"]
    word = meta["p_word"]
    pv = {i: (vdd if word[5 - i] == "1" else 0) for i in range(6)}
    tstep = meta["tstep_ps"] * 1e-12
    # The control block executes BEFORE deck-level analyses, so a wave unit's
    # wrdata must see the transient vectors: the analysis is started by a
    # control-block `tran` command (deck-level @TRAN@ rendered empty) and
    # linearize/wrdata follow it. Non-wave units keep the deck-level .tran.
    tran = f".tran {g(tstep)} {g(t['tstop'])} 0 {g(tstep)}"
    post = ""
    nodes = meta.get("wave_nodes") or STAGE_NODES
    savelist = "v(ck) v(fb)"
    if meta.get("waves") or meta.get("stage_counts"):
        savelist = " ".join(nodes)
    if meta.get("waves"):
        tran = ""
        post = (f"tran {g(tstep)} {g(t['tstop'])} 0 {g(tstep)}\n"
                "linearize " + " ".join(nodes) + "\n"
                "wrdata waves.txt " + " ".join(nodes))
    measurements = meas_lines(t, meta.get("stage_counts"), tstep)
    if meta.get("supply_current"):
        savelist += " i(vdd)"
        measurements.append(f".meas tran i_vdd_avg avg i(vdd) from={g(t['t_settle'])} "
                            f"to={g(t['t_score_end'])}")
    text = ic_remap((HERE / TMPL).read_text(), ic_map)
    # render_deck substitutes with a global replace, so a token that injects
    # MULTI-LINE deck syntax (@POST@, @MEAS@) must occur exactly once in the
    # template: a second occurrence -- e.g. mentioned in this header comment
    # -- would splice live deck syntax into a comment (the wave-deck failure
    # this guard replaced; the 2026-11-15 controls run).
    for token in ("@POST@", "@MEAS@", "@TRAN@", "@DUT_INSTANCE@", "@PDK_PROVENANCE@"):
        if text.count(token) != 1:
            raise SystemExit(f"{TMPL}: {token} occurs {text.count(token)} times; "
                             "multi-line tokens must occur exactly once")
    for token, value in (
            ("@PDK_PROVENANCE@", PEX_PDK_PROVENANCE if meta.get("pex") else SCHEMATIC_PDK_PROVENANCE),
            ("@DUT_INSTANCE@", PEX_INSTANCE if meta.get("pex") else SCHEMATIC_INSTANCE),
            ("@CORNER_MOS@", mos), ("@TEMP@", temp), ("@VDD@", vdd),
            ("@VDD50@", num(0.5 * vdd)), ("@TPER@", g(t["tper"])), ("@CH@", g(t["ch"])),
            ("@TEDGE@", t["edge"]),
            ("@TSTEP@", g(tstep)), ("@TSTOP@", g(t["tstop"])), ("@RELTOL@", RELTOL),
            ("@P0@", pv[0]), ("@P1@", pv[1]), ("@P2@", pv[2]),
            ("@P3@", pv[3]), ("@P4@", pv[4]), ("@P5@", pv[5]),
            ("@SAVELIST@", savelist), ("@TRAN@", tran), ("@POST@", post),
            ("@MEAS@", "\n".join(measurements))):
        text = text.replace(token, str(value))
    if "@" in re.sub(r"(?m)^\*.*$", "", text):
        raise SystemExit(f"{meta['unit']}: unsubstituted @TOKEN@ left in deck")
    if meta.get("waves"):
        if text.count("wrdata waves.txt") != 1 or ".tran " in \
                re.sub(r"(?m)^\*.*$", "", text):
            raise SystemExit(f"{meta['unit']}: wave deck must dump waves exactly "
                             "once and start its transient from the control block")
    elif "wrdata" in re.sub(r"(?m)^\*.*$", "", text):
        raise SystemExit(f"{meta['unit']}: non-wave deck rendered a wrdata line")
    if meta.get("pex"):
        # Keep the instance prefix. klt flattens the hierarchy below it,
        # including the latch nodes in .ic and the XFRT waveform probes.
        text = re.sub(r"\bxdiv\.([\w.]+)", lambda m: "xdiv." + m[1].replace(".", "_"), text)
    return text


def emit(out, decks_dir, phase, metas, backend, timeout_s, max_upj=None, max_conc=None,
         job_timeout_s=None, ic_map=None, ic_map_sha=None, max_workers=1):
    decks, rows, manifest = [], [], {}
    mpath = pathlib.Path(out) / "manifest.json"
    if mpath.exists():
        manifest = json.loads(mpath.read_text())
    for meta in metas:
        edge_p, high = drive_shape(meta, 1.0 / (meta["fin_mhz"] * 1e6))
        t = timing(meta["n_nominal"], meta["fin_mhz"], meta["tstep_ps"] * 1e-12,
                   edge_p, high)
        t["vdd50"] = 0.5 * meta["vdd"]
        t["edge"] = f"{round(edge_p * 1e12)}p"
        text = render_deck(meta, t, ic_map)
        uid = meta["unit"]
        (decks_dir / f"{uid}.sp").write_text(text)
        u_to = meta.get("timeout_s", timeout_s)
        entry = {"id": uid, "deck": f"decks/{uid}.sp", "timeout_s": u_to}
        if meta.get("waves"):
            entry["outputs"] = ["waves.txt"]
        decks.append(entry)
        m = dict(meta, tper_s=t["tper"], ch_s=t["ch"], tstop_s=t["tstop"],
                 t_settle_s=t["t_settle"], t_score_end_s=t["t_score_end"],
                 k_ck=t["k_ck"], k_fb=t["k_fb"],
                 reltol=RELTOL, timeout_s=u_to, phase=phase, ic_map_sha256=ic_map_sha)
        manifest[uid] = m
        rows.append((uid, meta["n_nominal"], meta["mos"], meta["temp"], meta["vdd"],
                     meta["p_word"], meta["fin_mhz"], meta["tstep_ps"],
                     sha256(decks_dir / f"{uid}.sp")))
    request = {
        "engine": "ngspice",
        "backend": backend,
        "decks": decks,
        "options": {"timeout_s": max((u["timeout_s"] for u in decks),
                                     default=timeout_s),
                    "max_workers": max_workers},
    }
    if backend == "batch":
        # models.pdk selects the fleet IMAGE only; the model bytes are the
        # staged pinned ones, never this image's tree.
        request["models"] = {"pdk": PDK}
        batch = {"capacity_wait_s": 600}
        if max_upj:
            batch["max_units_per_job"] = max_upj
        if max_conc:
            batch["max_concurrent_jobs"] = max_conc
        if job_timeout_s:
            batch["job_timeout_s"] = job_timeout_s
        request["batch"] = batch
    name = f"{phase}.request.json"
    (pathlib.Path(out) / name).write_text(json.dumps(request, indent=2) + "\n")
    mpath.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    with open(pathlib.Path(out) / f"{phase}.decks.sha256.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["id", "n_nominal", "mos_corner", "temp_c", "vdd_v",
                    "p_word", "fin_mhz", "tstep_ps", "deck_sha256"])
        w.writerows(rows)
    print(f"wrote {len(decks)} decks -> {name} (backend {backend})", flush=True)


def stage_pinned(pdk, decks_dir, dut=None, *, expected_manifests=()):
    """Stage the pinned tree's model closure and OSDI objects beside the
    decks (sim/tools/stage_pinned_pdk.py, issue #544) plus the DUT snapshot
    (`dut`, a repo-relative path; the RECORD-001 chain by default), and
    record the staged DUT's sha256 beside the PDK manifest.  Returns the
    PDK manifest rows. All phases sharing a decks/ directory must use
    the same DUT bytes; the recorded hash also pins a missing staged DUT."""
    dst = decks_dir / DUT
    snap = REPO / (dut or (RECORD / "netlist-snapshots" / DUT))
    snap_hash = sha256(snap)
    stamp = decks_dir.parent / "staged_dut.sha256"
    recorded_mismatch = stamp.exists() and stamp.read_text().split(maxsplit=1)[:1] != [snap_hash]
    if recorded_mismatch or (dst.exists() and sha256(dst) != snap_hash):
        raise SystemExit(f"{decks_dir.parent}: different DUT already staged or recorded; "
                         "use a separate --outdir for this snapshot")
    staged = stage_pinned_pdk(pdk, decks_dir, ["cornerMOShv.lib"], OSDI,
                              expected_manifests=expected_manifests)
    if not dst.exists():
        shutil.copyfile(snap, dst)
    source = snap.relative_to(REPO) if snap.is_relative_to(REPO) else snap
    stamp.write_text(f"{sha256(dst)}  {source.as_posix()}\n")
    return staged


def load_ic_map(path):
    """(ic_map, sha256 | None) of the --ic-map JSON: keys lowered (SPICE node
    names are case-insensitive), so a map may spell the template's nodes in
    any case."""
    if not path:
        return None, None
    raw = pathlib.Path(path).read_bytes()
    doc = json.loads(raw)
    if not isinstance(doc, dict) or not doc or not all(
            isinstance(k, str) and isinstance(v, str) and v for k, v in doc.items()):
        raise SystemExit(f"--ic-map {path}: expected a non-empty {{node: node}} JSON object")
    return {k.lower(): v for k, v in doc.items()}, sha256(pathlib.Path(path))


def diag_meta(n, mos, temp, fmhz, suffix, **extra):
    """A 3.3 V per-stage-count unit at an arbitrary programming word
    (six bits of N - 64), with the diag phase's per-unit timeout tier."""
    f = fmhz * 1e6
    tstop = max(START_PERIODS * n / f + SETTLE_GUARD_S, MIN_TSTOP_S)
    meta = {"unit": unit_id(n, mos, temp, 3.3, fmhz, suffix),
            "n_nominal": n, "p_word": format(n - 64, "06b"), "mos": mos,
            "temp": temp, "vdd": 3.3, "fin_mhz": float(fmhz),
            "tstep_ps": 20.0, "stage_counts": True,
            "timeout_s": next(to for lim, to in DIAG_TIMEOUT_TIERS
                              if tstop <= lim)}
    meta.update(extra)
    return meta


def diag_wave(meta):
    """Add the 19-vector XD0/XD1 modulus-path dump to a diag_meta unit."""
    f = meta["fin_mhz"] * 1e6
    return dict(meta, waves=True,
                wave_nodes=STAGE_NODES + [v for v, _ in DIAG_PROBES],
                wave_names=["ck", "ck1", "ck2", "ck3", "ck4", "ck5", "fb",
                            "divout"] + [c for _, c in DIAG_PROBES],
                wave_window_s=[SETTLE_PERIODS * meta["n_nominal"] / f
                               - 1.0 / f,
                               4.0 * meta["n_nominal"] / f + 1.0 / f])


def diag_units():
    """Issue #515 steps 1-2 at 3.3 V: the hot N=127 point with its XD0
    modulus-probe wave dump (`_dw`, plus the 27 C passing control), the
    frequency / MOS-corner / temperature / code bracket (`_d`, per-stage
    counts) and the 100 MHz controls: this deck at `mos_tt` and at
    RECORD-003's exact `mos_ss`/125 C point, the latter once more with the
    functional deck's drive shape (`_dv`)."""
    units = []
    hot = dict(mos="mos_tt", temp=125, fmhz=640)
    for temp in (125, 27):
        units.append(diag_wave(diag_meta(127, "mos_tt", temp, 640, "_dw")))
    for fmhz in (200, 320, 480):
        units.append(diag_meta(127, suffix="_d", **dict(hot, fmhz=fmhz)))
    for mos in ("mos_ss", "mos_ff", "mos_sf", "mos_fs"):
        units.append(diag_meta(127, mos, 125, 640, "_d"))
    for temp in (60, 85, 105):
        units.append(diag_meta(127, "mos_tt", temp, 640, "_d"))
    for n in (65, 66, 68, 72, 80, 96, 95, 126):
        units.append(diag_meta(n, suffix="_d", **hot))
    units.append(diag_meta(127, "mos_tt", 125, 100, "_d"))
    units.append(diag_meta(127, "mos_ss", 125, 100, "_d"))
    units.append(diag_meta(127, "mos_ss", 125, 100, "_dv", drive="func"))
    return units


def repair_units():
    """Issue #515's fix evidence on the repaired chain (`--dut-snapshot`):
    the diag wave dump (same 19 vectors, so testbench/diag_events.py reads
    both chains alike) of N=127 at 640 MHz at RECORD-002's failing point
    (`mos_tt`/125 C), its 27 C passing control and the slow/hot point
    (`mos_ss`/125 C) where the same 1.65 ns launch path is longest."""
    return [diag_wave(diag_meta(127, mos, temp, 640, "_rw"))
            for mos, temp in (("mos_tt", 125), ("mos_ss", 125), ("mos_tt", 27))]


# mech wave units: the stage nodes, then the XD0..XD2 modulus path and the two
# XD0 flops' state nodes (the template's .ic nodes). Every node exists in the
# committed chain and in each structural candidate, so the same vectors read
# the swallow timing of both.
MECH_PROBES = [
    ("xdiv.mod0", "mod0"), ("xdiv.mod1", "mod1"), ("xdiv.mod2", "mod2"),
    ("xdiv.net1", "net1"),
    ("xdiv.xd0.dq", "xd0_dq"), ("xdiv.xd0.dmodout", "xd0_dmodout"),
    ("xdiv.xd0.xdffq.m", "xd0_dffq_m"), ("xdiv.xd0.xdffq.s", "xd0_dffq_s"),
    ("xdiv.xd0.xdffm.m", "xd0_dffm_m"), ("xdiv.xd0.xdffm.s", "xd0_dffm_s"),
    ("xdiv.xd1.dq", "xd1_dq"), ("xdiv.xd1.dmodout", "xd1_dmodout"),
    ("xdiv.xd2.dq", "xd2_dq"), ("xdiv.xd2.dmodout", "xd2_dmodout"),
]
# The hot corner at the band floor: the 125 C point is where the candidates'
# XD0 flops change regime, at both ends of the band.
MECH_FLOOR = ("mos_tt", 125, 3.3)


def frontend_units(phase, brackets):
    """Operating points for the structural candidates and the matched comparator."""
    if phase == "firstfail":
        cells = json.loads(pathlib.Path(brackets).read_text())["cells"]
        points = [(c["mos"], c["temp"], c["vdd"], c["n_nominal"], int(c["first_fail_mhz"]))
                  for c in cells if c["first_fail_mhz"] is not None
                  and (c["first_fail_mhz"] == BOTTOM_MHZ or "resolution_mhz" not in c
                       or c["resolution_mhz"] <= REFINE_STEP_MHZ)]
    elif phase == "mech":
        points = [(mos, temp, vdd, 127, TOP_MHZ) for mos, temp, vdd in PVT]
        points.append((*MECH_FLOOR, 127, BOTTOM_MHZ))
        points.append((*MECH_FLOOR, 64, BOTTOM_MHZ))
    else:
        codes = range(64, 128) if phase == "alln" else N_LIST
        freqs = (TOP_MHZ,) if phase == "alln" else (BOTTOM_MHZ, TOP_MHZ)
        points = [(mos, temp, vdd, n, freq) for mos, temp, vdd in PVT
                  for n in codes for freq in freqs]

    # First seven wrdata vectors match retiming-sizing RECORD-003's analyze_waves.py.
    names = ["ck", "divout", "fb", "xdiv.xfrt.clkb", "xdiv.xfrt.m", "xdiv.xfrt.s",
             "xdiv.xfrt.sb"] + [f"xdiv.ck{i}" for i in range(1, 6)]
    units = []
    for mos, temp, vdd, n, freq in points:
        meta = {"unit": unit_id(n, mos, temp, vdd, freq, "_" + phase),
                "n_nominal": n, "p_word": format(n - 64, "06b"), "mos": mos,
                "temp": temp, "vdd": vdd, "fin_mhz": freq, "tstep_ps": 20.0}
        if phase == "mech":
            f = freq * 1e6
            meta.update(stage_counts=True, supply_current=True, waves=True,
                        wave_nodes=STAGE_NODES + [f"v({node})" for node, _ in MECH_PROBES],
                        wave_names=[node[2:-1].split(".")[-1] for node in STAGE_NODES]
                        + [name for _, name in MECH_PROBES],
                        wave_window_s=[SETTLE_PERIODS * n / f, 4.0 * n / f])
        elif phase != "alln":
            meta.update(stage_counts=True, supply_current=True)
            if freq == TOP_MHZ:
                meta.update(waves=True, wave_nodes=[f"v({node})" for node in names],
                            wave_names=[node.split(".")[-1] for node in names])
        units.append(meta)
    return units


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--pinned-pdk", default=None,
                    help="ihp-sg13cmos5l tree supplying the models and OSDI objects")
    ap.add_argument("--expected-manifest", type=pathlib.Path,
                    help="require the staged names and hashes from this CSV. Any existing "
                         "staged_pdk.sha256.csv in the output directory must also match.")
    ap.add_argument("--outdir", default=str(pathlib.Path(HERE) / "maxfreq"))
    ap.add_argument("phase", choices=["anchors", "coarse", "refine", "controls", "diag",
                                      "repair", "detail", "alln", "firstfail", "mech"])
    ap.add_argument("--dut-snapshot", default=None,
                    help="repo-relative DUT netlist staged beside the decks as "
                         "divider_chain.spice; default netlist-snapshots/"
                         "divider_chain.spice (RECORD-001's chain). Required by the "
                         "repair phase; use a separate --outdir with it so the "
                         "default chain's decks are not restaged.")
    ap.add_argument("--units", default=None,
                    help="emit a request with only these unit ids (comma-separated); "
                         "manifest gains the phase's other units only when they are "
                         "rendered. Used to run one anchor unit locally.")
    ap.add_argument("--brackets", default=None,
                    help="refine: brackets.json written by collect_maxfreq.py --merge")
    ap.add_argument("--first-fail-mhz", type=float, default=None,
                    help="controls: the nominal N=64 first-failing frequency (MHz)")
    ap.add_argument("--neighbor-mhz", type=float, default=None,
                    help="controls: the nominal N=64 neighbour frequency to dump "
                         "(the last exact one)")
    ap.add_argument("--s10-also-mhz", default=None,
                    help="controls: extra resolution-control points at half the "
                         "sweep timestep (comma-separated MHz), e.g. the nominal "
                         "cell's exact/fail boundary pair")
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--pex", action="store_true",
                      help="drive the raw pll_divider_chain PEX interface (detail or alln)")
    mode.add_argument("--ic-map", default=None,
                    help="JSON {template .ic node: DUT node} renaming the latch "
                         "initial-condition nodes for a --dut-snapshot whose states "
                         "sit under another hierarchy (e.g. a PEX netlist renamed "
                         "to divider_chain: xdiv.xd0.xdffq.m -> xdiv.XD0_XDFFQ_M). "
                         "Only the .ic lines change; every .ic node must be mapped.")
    ap.add_argument("--timeout-s", type=int, default=TIMEOUT_S)
    ap.add_argument("--max-units-per-job", type=int, default=None,
                    help="batch shard size; default floor((3600-120)/timeout-s)")
    ap.add_argument("--job-timeout-s", type=int, default=None,
                    help="any sweep phase: request.batch.job_timeout_s, the "
                         "caller-stated wall bound of one shard (<= 3600); with it "
                         "the serial ceiling no longer limits the shard size")
    ap.add_argument("--max-workers", type=int, default=1,
                    help="any sweep phase: options.max_workers, how many "
                         "units one shard's worker pool runs at once")
    args = ap.parse_args()
    if args.phase in ("detail", "alln", "firstfail", "mech") and not args.dut_snapshot:
        ap.error("pass --dut-snapshot for the candidate or sized comparator")
    if args.pex:
        if args.phase not in ("detail", "alln"):
            ap.error("--pex requires detail or alln")
        extraction = (REPO / args.dut_snapshot).read_text()
        headers = [line.upper().split() for line in extraction.splitlines()
                   if line.upper().startswith(".SUBCKT ")]
        if headers != [[".SUBCKT", "PLL_DIVIDER_CHAIN", *PEX_PORTS.split()]]:
            ap.error("unexpected extracted divider subcircuit or pin order")
    if args.phase == "firstfail" and not args.brackets:
        ap.error("firstfail needs --brackets FILE from the candidate sweep")

    pdk = resolve_pinned_pdk(args.pinned_pdk, prog="gen_maxfreq_requests.py",
                             allow_env=False)
    out = pathlib.Path(args.outdir).resolve()
    decks_dir = out / "decks"
    if args.phase == "repair" and not args.dut_snapshot:
        raise SystemExit("the repair phase measures the repaired chain: pass "
                         "--dut-snapshot netlist-snapshots/<repaired>.spice")
    manifest_path = out / "staged_pdk.sha256.csv"
    references = [args.expected_manifest] if args.expected_manifest is not None else []
    if manifest_path.exists():
        references.append(manifest_path)
    staged = stage_pinned(pdk, decks_dir, args.dut_snapshot, expected_manifests=references)
    write_staged_manifest(manifest_path, staged, sort_rows=True)

    max_upj = args.max_units_per_job or max(1, (3600 - 120) // args.timeout_s)
    keep = set(args.units.split(",")) if args.units else None

    def filt(metas):
        if keep is None:
            return metas
        sel = [m for m in metas if m["unit"] in keep]
        if not sel:
            raise SystemExit(f"--units: none of {sorted(keep)} is a {args.phase} unit")
        return sel

    ic_map, ic_sha = load_ic_map(args.ic_map)

    def emit_phase(*a, **k):
        k.setdefault("ic_map", ic_map)
        k.setdefault("ic_map_sha", ic_sha)
        return emit(*a, **k)

    if args.phase in ("detail", "alln", "firstfail", "mech"):
        metas = frontend_units(args.phase, args.brackets)
        if args.pex:
            for meta in metas:
                meta["pex"] = True
        emit_phase(out, decks_dir, args.phase, filt(metas), "batch", args.timeout_s, max_upj, 6,
                   job_timeout_s=args.job_timeout_s, max_workers=args.max_workers)
        return

    if args.phase == "anchors":
        metas = []
        for fmhz in (640, 1280):
            mos, temp, vdd = CORNER_TT
            metas.append({"unit": unit_id(64, mos, temp, vdd, fmhz, "_a"),
                          "n_nominal": 64, "p_word": WORDS[64], "mos": mos,
                          "temp": temp, "vdd": vdd, "fin_mhz": float(fmhz),
                          "tstep_ps": 20.0, "stage_counts": True})
        emit_phase(out, decks_dir, "anchors", filt(metas), "local", args.timeout_s)
        return

    if args.phase == "diag":
        # one unit per job, and the stated whole-job bound is the largest
        # per-unit timeout: a deck-list request's default bound is the serial
        # sum of every deck's timeout, which this bracket's span overflows.
        metas = filt(diag_units())
        emit_phase(out, decks_dir, "diag", metas, "batch", args.timeout_s, 1, 8,
             max(m["timeout_s"] for m in metas))
        return

    if args.phase == "repair":
        # one unit per job, as diag: the whole-job bound is the largest
        # per-unit timeout, not the serial sum of the decks'.
        metas = filt(repair_units())
        emit_phase(out, decks_dir, "repair", metas, "batch", args.timeout_s, 1, 3,
             max(m["timeout_s"] for m in metas))
        return

    if args.phase == "coarse":
        metas = []
        for mos, temp, vdd in PVT:
            for n in N_LIST:
                for fmhz in COARSE_MHZ:
                    metas.append({"unit": unit_id(n, mos, temp, vdd, fmhz),
                                  "n_nominal": n, "p_word": WORDS[n], "mos": mos,
                                  "temp": temp, "vdd": vdd, "fin_mhz": float(fmhz),
                                  "tstep_ps": 20.0})
        # A caller-stated job bound packs a whole bracket's units into few
        # wide shards (one fleet launch each); without it the serial ceiling
        # keeps the default three-unit shards.
        emit_phase(out, decks_dir, "coarse", filt(metas), "batch", args.timeout_s, max_upj, 6,
                   job_timeout_s=args.job_timeout_s,
                   max_workers=args.max_workers if args.job_timeout_s else 1)
        return

    if args.phase == "refine":
        if not args.brackets:
            raise SystemExit("--brackets FILE is required for the refine phase")
        brackets = json.loads(pathlib.Path(args.brackets).read_text())
        metas = []
        for b in brackets["cells"]:
            if "refine_mhz" in b:
                frequencies = b["refine_mhz"]
            else:
                missing = b.get("missing_lower_mhz", [])
                if any(f in COARSE_MHZ for f in missing):
                    continue  # a late coarse measurement could move this bracket
                frequencies = missing or refine_frequencies(b["last_exact_mhz"], b["first_fail_mhz"])
            for f in frequencies:
                metas.append({"unit": unit_id(b["n_nominal"], b["mos"], b["temp"],
                                              b["vdd"], int(round(f)), "_r"),
                              "n_nominal": b["n_nominal"], "p_word": WORDS[b["n_nominal"]],
                              "mos": b["mos"], "temp": b["temp"], "vdd": b["vdd"],
                              "fin_mhz": f, "tstep_ps": 20.0})
        emit_phase(out, decks_dir, "refine", filt(metas), "batch", args.timeout_s, max_upj, 4,
                   job_timeout_s=args.job_timeout_s,
                   max_workers=args.max_workers if args.job_timeout_s else 1)
        return

    # controls
    if not args.first_fail_mhz or not args.neighbor_mhz:
        raise SystemExit("controls needs --first-fail-mhz and --neighbor-mhz")
    mos, temp, vdd = CORNER_TT
    metas = [
        {"unit": unit_id(64, mos, temp, vdd, int(round(args.first_fail_mhz)), "_s10"),
         "n_nominal": 64, "p_word": WORDS[64], "mos": mos, "temp": temp, "vdd": vdd,
         "fin_mhz": args.first_fail_mhz, "tstep_ps": 10.0},
        {"unit": unit_id(64, mos, temp, vdd, int(round(args.first_fail_mhz)), "_w"),
         "n_nominal": 64, "p_word": WORDS[64], "mos": mos, "temp": temp, "vdd": vdd,
         "fin_mhz": args.first_fail_mhz, "tstep_ps": 20.0, "waves": True,
         "stage_counts": True},
        {"unit": unit_id(64, mos, temp, vdd, int(round(args.neighbor_mhz)), "_w"),
         "n_nominal": 64, "p_word": WORDS[64], "mos": mos, "temp": temp, "vdd": vdd,
         "fin_mhz": args.neighbor_mhz, "tstep_ps": 20.0, "waves": True,
         "stage_counts": True},
    ]
    # Optional extra resolution-control points: e.g. the nominal cell's
    # exact/fail boundary pair re-run at half the sweep timestep, to check the
    # exact/fail BOUND (not only the failing point's counts) against the
    # sampling step.
    if args.s10_also_mhz:
        for fmhz in (float(x) for x in args.s10_also_mhz.split(",")):
            metas.append({"unit": unit_id(64, mos, temp, vdd, int(round(fmhz)), "_s10"),
                          "n_nominal": 64, "p_word": WORDS[64], "mos": mos,
                          "temp": temp, "vdd": vdd, "fin_mhz": fmhz,
                          "tstep_ps": 10.0})
    emit_phase(out, decks_dir, "controls", filt(metas), "batch", args.timeout_s, max_upj, 4)


if __name__ == "__main__":
    main()
