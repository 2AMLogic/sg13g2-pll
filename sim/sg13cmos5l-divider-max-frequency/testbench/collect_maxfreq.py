#!/usr/bin/env python3
"""Collect a `klt sim` decks run of sim/sg13cmos5l-divider-max-frequency
(issue #402) into ../corners/ evidence.

    python3 -I collect_maxfreq.py OUTDIR REPORT --phase anchors|coarse|refine|controls|diag|repair \
        [--outdircorners ../corners] [--manifestdir ../maxfreq]

For every unit of `phase` in REPORT (a `mode: "decks"` report):

  * parses the unit's stdout.bin: `.meas tran <name> = <value>` lines give the
    interpolated VDD/2 crossing time of every rising edge of CKIN (`tck_k`),
    FB (`tfb_k`) and -- on stage-count units -- ck1..ck5 (`tckN_k`) and DIVOUT
    (`tdvo_k`); `.meas ... failed!` lines record missing edges as null;
  * buckets the CKIN edges per FB period (interval [f[i], f[i+1]), the same
    linear-interpolated 50 % crossings tb_div_speed's extractor used) and
    scores the periods that lie fully inside the time window
    [t_settle, t_score_end] -- the window decides, not a period index (in
    the committed data the first scored period is FB period 2 or 3, never 4);
  * writes ../corners/edges_<uid>.json (per-unit artifact: parameters, edge
    times, per-period counts, verdict) and appends a row to
    ../corners/maxfreq-<phase>.csv;
  * wave units' declared `waves.txt` output is gzipped to
    ../corners/waves-<uid>.csv.gz (the AC-3 waveform evidence).

Verdicts: exact (>= SCORE_PERIODS scored periods, all == N), exact-partial
(all == N but fewer periods scored -- see README in the record), miscount
(any scored period != N), fb-stopped (< 2 FB edges in the window),
engine-error (unit status not "pass"). A passing batch report still needs
the unit's measurements. If its log is missing or incomplete, collection
exits before replacing the phase table or any unit's evidence.

    python3 -I collect_maxfreq.py --merge OUTDIR [--outdircorners ../corners] \
        [--manifestdir ../maxfreq]

merges the coarse+refine phase CSVs into maxfreq.csv,
max-freq-by-corner.csv (per-corner exact/fail bounds, in --outdircorners)
and OUTDIR/brackets.json (the refine-phase input). Anchor, wave and
resolution-control units are harness evidence and are excluded from the
bounds (their frequencies duplicate grid points).

--manifestdir names the generator --outdir whose manifest.json describes
the units (default: this bench's maxfreq/). A run against another DUT
(--dut-snapshot, a separate generator --outdir) is collected with that
outdir and its own --outdircorners, so two chains' evidence never share a
directory: a unit id names an operating point, not a DUT. The merge uses
the refinement units in OUTDIR/manifest.json (or --manifestdir) to track
which requested frequencies still lack a measurement. The phase CSVs alone
can replay the archived sweeps refined from established coarse brackets.

The per-period LIST is always reported, never a single ratio: an adjacent
N-1, N+1 pair summing to 2N is the signature of a sampling-boundary artifact,
a real failure shows a sustained wrong count (as 1.28 GHz's flat 96,96,96,96,96
does).
"""
import argparse
from collections import defaultdict
import csv
import gzip
import json
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))  # python3 -I: no script dir
from maxfreq_grid import (  # noqa: E402
    BOTTOM_MHZ, COARSE_MHZ, COARSE_STEP_MHZ, TOP_MHZ, comparison_refinements, refine_frequencies,
)

RECORD = HERE.parent
SCORE_PERIODS = 4
COMPARISON_PERIODS = 5
STAGE_NODES = ["ck", "ck1", "ck2", "ck3", "ck4", "ck5", "fb", "divout"]
MEAS_NAME = {"tck": "ck", "tck1": "ck1", "tck2": "ck2", "tck3": "ck3",
             "tck4": "ck4", "tck5": "ck5", "tfb": "fb", "tdvo": "divout"}
# Only .meas output lines: the generator's names are t<node>_<k> with
# node in ck/ck1..ck5/fb/divout. Matching any `name = value` stdout line
# would silently absorb future ngspice lines of the same shape.
OK_RE = re.compile(r"^((?:tck[1-5]?|tfb|tdvo)_\d+)\s*=\s*([-+0-9.eE]+)\s*$", re.M)
FAIL_RE = re.compile(r"^\s*\.meas tran (\S+).*failed!", re.M)


def parse_stdout(text):
    ok = {m.group(1): float(m.group(2)) for m in OK_RE.finditer(text)}
    bad = set(FAIL_RE.findall(text))
    return ok, bad


def edges(meas, prefix, kmax):
    """Edge times for one node: [t_1..t_kmax]; a failed meas is a missing edge."""
    return [meas.get(f"{prefix}_{k}") for k in range(1, kmax + 1)]


def bucket(clk, fb, n, t_settle, t_score_end):
    """Per-FB-period CKIN edge counts + the scored subset (window)."""
    fbv = [t for t in fb if t is not None]
    periods = []
    for i in range(len(fbv) - 1):
        c = sum(1 for x in clk if x is not None and fbv[i] <= x < fbv[i + 1])
        periods.append({"j": i + 1, "t0": fbv[i], "t1": fbv[i + 1], "count": c})
    for p in periods:
        p["scored"] = (p["t0"] >= t_settle - 1e-12) and (p["t1"] <= t_score_end + 1e-12)
    scored = [p for p in periods if p["scored"]]
    return periods, scored


def verdict_of(unit_status, scored, n, min_periods=SCORE_PERIODS):
    if unit_status != "pass":
        return "engine-error"
    if not scored:
        return "fb-stopped"
    counts = [p["count"] for p in scored]
    if all(c == n for c in counts):
        if len(scored) >= min_periods:
            return "exact"
        return "insufficient-periods" if min_periods == COMPARISON_PERIODS else "exact-partial"
    return "miscount"


def stage_counts(meas, bad, scored, nodes):
    """Per-stage edge counts inside each scored FB period."""
    out = {}
    for prefix, node in MEAS_NAME.items():
        if node not in nodes:
            continue
        kmax = max((int(m.group(1)) for m in
                    (re.match(rf"^{prefix}_(\d+)$", k) for k in list(meas) + list(bad))
                    if m), default=0)
        if not kmax:
            continue
        times = [meas.get(f"{prefix}_{k}") for k in range(1, kmax + 1)]
        out[node] = [sum(1 for x in times if x is not None and p["t0"] <= x < p["t1"])
                     for p in scored]
    return out


def measured_rises(times, node, stdout):
    """ngspice numbers successive rises starting at one."""
    rises = [t for t in times if t is not None]
    if times[:len(rises)] != rises or any(b <= a for a, b in zip(rises, rises[1:])):
        raise ValueError(f"{stdout}: missing or out-of-order {node} rising edges")
    return rises


def validate_clock_window(clk, m, source):
    clocks = measured_rises(clk, "CKIN", source)
    first_in_window = m["t_settle_s"] + 1e-6 / m["fin_mhz"]
    if len(clocks) < 2 or clocks[0] > first_in_window or clocks[-1] < m["t_score_end_s"]:
        raise ValueError(f"{source}: missing CKIN measurements through the scoring window")


def validate_scoring_edges(stdout, text, bad, clk, fb, m):
    validate_clock_window(clk, m, stdout)

    feedback = measured_rises(fb, "FB", stdout)
    if len(feedback) == len(fb) or (feedback and feedback[-1] >= m["t_score_end_s"]):
        return
    # ngspice prints successful .meas values to stdout and can send missed
    # crossings to stderr. Older runs archive only the completed stdout.
    if re.search(r"^Total analysis time \(seconds\) =", text, re.M):
        return
    next_rise = f"tfb_{len(feedback) + 1}"
    if next_rise in bad:
        return
    stderr = stdout.with_name("stderr.bin")
    if stderr.is_file() and next_rise in FAIL_RE.findall(stderr.read_text(errors="replace")):
        return
    raise ValueError(f"{stdout}: incomplete FB measurements (missing {next_rise})")


def collect_unit(res, rep_unit, m, min_periods=SCORE_PERIODS):
    uid = rep_unit["id"]
    stdout = res / uid / "stdout.bin"
    so = stdout.read_text(errors="replace") if stdout.is_file() else ""
    ok, bad = parse_stdout(so)
    clk = edges(ok, "tck", m["k_ck"])
    fb = edges(ok, "tfb", m["k_fb"])
    status = rep_unit.get("status", "pass")
    if status == "pass":
        validate_scoring_edges(stdout, so, bad, clk, fb, m)
    periods, scored = bucket(clk, fb, m["n_nominal"], m["t_settle_s"], m["t_score_end_s"])
    v = verdict_of(status, scored, m["n_nominal"], min_periods)
    nodes = STAGE_NODES if m.get("stage_counts") else ["ck", "fb"]
    art = {
        "unit": uid, "phase": m["phase"],
        "mos_corner": m["mos"], "temp_c": m["temp"], "vdd_v": m["vdd"],
        "p_word": m["p_word"], "n_nominal": m["n_nominal"], "fin_mhz": m["fin_mhz"],
        "fin_hz": m["fin_mhz"] * 1e6, "tstep_ps": m["tstep_ps"], "tstop_s": m["tstop_s"],
        "t_settle_s": m["t_settle_s"], "t_score_end_s": m["t_score_end_s"],
        "reltol": m["reltol"], "threshold_v": 0.5 * m["vdd"],
        "unit_status": rep_unit.get("status"), "exit_code": rep_unit.get("exit_code"),
        "duration_s": rep_unit.get("duration_s"), "engine_version": rep_unit.get("engine_version"),
        "deck_sha256": rep_unit.get("deck_sha256"),
        "n_clk_edges_found": sum(1 for x in clk if x is not None),
        "n_fb_edges_found": sum(1 for x in fb if x is not None),
        "clk_edge_times_s": [x for x in clk if x is not None],
        "fb_edge_times_s": [x for x in fb if x is not None],
        "periods": periods, "scored_periods": scored,
        "counts": [p["count"] for p in scored],
        "first_bad_period": next((p["j"] for p in scored if p["count"] != m["n_nominal"]), None),
        "verdict": v,
    }
    if m.get("supply_current"):
        # SPICE reports current into the positive terminal of the Vdd source.
        avg = re.search(r"(?m)^i_vdd_avg\s*=\s*([-+0-9.eE]+)", so)
        if rep_unit.get("status") == "pass" and not avg:
            raise ValueError(f"{uid}: successful unit lacks i_vdd_avg")
        art["vdd_div_draw_a"] = -float(avg[1]) if avg else None
        if m.get("pex"):
            art["vdd_div_power_w"] = m["vdd"] * art["vdd_div_draw_a"] if avg else None
    if m.get("stage_counts"):
        art["stage_counts"] = stage_counts(ok, bad, scored, nodes)
        art["divout_ratio"] = divout_ratio(clk, edges(ok, "tdvo", m["k_fb"]),
                                           m["t_settle_s"], m["t_score_end_s"])
    return art


def write_waves_gz(res, uid, corners, m=None):
    wf = res / uid / "waves.txt"
    if not wf.exists():
        return False
    rows = [l.split() for l in wf.read_text().splitlines() if l.strip()]
    if not rows:
        return False
    names = (m or {}).get("wave_names") or STAGE_NODES
    window = (m or {}).get("wave_window_s")
    if window:
        rows = [r for r in rows if window[0] <= float(r[0]) <= window[1]]
        if not rows:
            raise SystemExit(f"{uid}: no waves.txt rows inside {window}")
    ncols = len(rows[0])
    if ncols % 2:
        raise SystemExit(f"{uid}: waves.txt has {ncols} columns; expected 2 per vector")
    nvec = ncols // 2
    if nvec != len(names):
        raise SystemExit(f"{uid}: waves.txt has {nvec} vectors; expected {len(names)}")
    with gzip.open(corners / f"waves-{uid}.csv.gz", "wt", compresslevel=9) as f:
        f.write("t_s," + ",".join(f"{n}_v" for n in names) + "\n")
        for r in rows:
            f.write(",".join([r[0]] + [r[2 * i + 1] for i in range(nvec)]) + "\n")
    return True


def divout_ratio(clk, dvo, t_settle, t_score_end):
    """The functional bench's score (sg13cmos5l-divider-nrange-retiming
    RECORD-003: a DIVOUT period over a clock period) read off the SAME
    trace: per DIVOUT period inside the window, its CKIN edge count and its
    length in mean-CKIN-period units."""
    _, scored = bucket(clk, dvo, None, t_settle, t_score_end)
    ck = [x for x in clk if x is not None]
    if len(ck) < 2 or not scored:
        return []
    tck = (ck[-1] - ck[0]) / (len(ck) - 1)
    return [{"t0": p["t0"], "t1": p["t1"], "count": p["count"],
             "ratio": round((p["t1"] - p["t0"]) / tck, 4)} for p in scored]


CSV_COLS = ("phase,unit,mos_corner,temp_c,vdd_v,p_word,n_nominal,fin_mhz,tstep_ps,"
            "tstop_s,t_settle_s,t_score_end_s,reltol,verdict,scored_periods,counts,"
            "first_bad_period,unit_status,duration_s,engine_version,deck_sha256")


def g(x):
    """Compact numeric CSV cell: integral floats as ints, else repr."""
    if isinstance(x, float) and x == int(x):
        return str(int(x))
    return str(x)


def csv_row(art):
    return ",".join(str(x) for x in (
        art["phase"], art["unit"], art["mos_corner"], art["temp_c"], art["vdd_v"],
        art["p_word"], art["n_nominal"], art["fin_mhz"], art["tstep_ps"], art["tstop_s"],
        art["t_settle_s"], art["t_score_end_s"], art["reltol"], art["verdict"],
        len(art["scored_periods"]), " ".join(str(c) for c in art["counts"]),
        art["first_bad_period"] if art["first_bad_period"] is not None else "NA",
        art["unit_status"], art["duration_s"] if art["duration_s"] is not None else "NA",
        art["engine_version"], art["deck_sha256"]))


def do_collect(res, report, phase, corners, manifestdir, comparison=None):
    man = comparison.units if comparison else json.loads((manifestdir / "manifest.json").read_text())
    units = [u for u in report["units"] if man[u["id"]]["phase"] == phase]
    if report.get("backend") == "batch" and not comparison and any(man[u["id"]].get("pex") for u in units):
        raise ValueError("collect extracted sweep units with --comparison-pdk to verify worker inputs")
    if comparison and len(units) != len(report["units"]):
        raise ValueError(f"comparison report contains units outside {phase}")
    evidence = comparison.verify_job(report, res, phase) if comparison else {}
    out = corners / f"maxfreq-{phase}.csv"
    rows = {}
    completed = set()
    if out.exists():
        with out.open() as fp:
            for r in csv.DictReader(fp):
                rows[r["unit"]] = ",".join(r[c] for c in CSV_COLS.split(","))
                if r["unit_status"] == "pass":
                    completed.add(r["unit"])
    # Validate the whole report before writing. A missing log in a later
    # unit must not leave earlier edge files out of sync with the phase CSV.
    artifacts = {}
    for u in units:
        uid = u["id"]
        m = man[uid]
        art_path = corners / f"edges_{uid}.json"
        # A failed attempt supplies no evidence about division at this point.
        if u["status"] != "pass":
            previous = artifacts.get(uid)
            if previous is None and art_path.is_file():
                previous = json.loads(art_path.read_text())
            if previous and previous["unit_status"] == "pass":
                rows[uid] = csv_row(previous)
                continue
            if uid in completed:
                continue
        elif comparison and u.get("resumed"):
            previous = json.loads(art_path.read_text()) if uid in completed else None
            comparison.verify_retained(phase, u, previous)
            comparison_verdict(previous, m)
            continue
        required = COMPARISON_PERIODS if comparison or m.get("pex") else SCORE_PERIODS
        art = collect_unit(res, u, m, required)
        if uid in evidence:
            art["worker_inputs"] = evidence[uid]
            if phase == "firstfail":
                from frontends.swallow_evidence import first_departing_stages
                art["first_departing_stage_per_period"] = first_departing_stages(
                    art["stage_counts"], m["n_nominal"])
            if uid in completed:
                previous = json.loads(art_path.read_text())
                comparison.verify(phase, uid, previous["deck_sha256"], previous.get("worker_inputs", {}))
                previous_verdict = comparison_verdict(previous, m)
                if previous_verdict != "insufficient-periods":
                    if art["verdict"] not in (previous_verdict, "insufficient-periods"):
                        raise ValueError(f"{uid}: conflicting measurements on retry; retain both runs separately")
                    continue
        artifacts[uid] = art
        rows[uid] = csv_row(art)

    for uid, art in artifacts.items():
        m = man[uid]
        if m.get("waves"):
            if write_waves_gz(res, uid, corners, m):
                try:
                    where = corners.resolve().relative_to(RECORD).as_posix()
                except ValueError:
                    where = corners.resolve().as_posix()
                art["waves_committed"] = f"{where}/waves-{uid}.csv.gz"
            else:
                print(f"WARNING: {uid}: waves.txt not collected", file=sys.stderr)
        (corners / f"edges_{uid}.json").write_text(json.dumps(art, indent=1) + "\n")
    out.write_text("\n".join([CSV_COLS, *rows.values()]) + "\n")
    print(f"collected {len(artifacts)} units -> {out}", file=sys.stderr)


def requested_refinements(manifestdir):
    """All refinement units emitted for this DUT, including earlier requests."""
    path = manifestdir / "manifest.json"
    if not path.is_file():
        return None
    requested = defaultdict(set)
    for unit in json.loads(path.read_text()).values():
        if unit["phase"] == "refine":
            key = (unit["mos"], unit["temp"], unit["vdd"], unit["n_nominal"], unit["p_word"])
            requested[key].add(unit["fin_mhz"])
    return requested


def comparison_verdict(art, meta):
    """Recount a completed unit in its generated operating point and scoring window."""
    for field, key in (("unit", "unit"), ("phase", "phase"), ("mos_corner", "mos"),
                       ("temp_c", "temp"), ("vdd_v", "vdd"), ("p_word", "p_word"),
                       ("n_nominal", "n_nominal"), ("fin_mhz", "fin_mhz"),
                       ("t_settle_s", "t_settle_s"), ("t_score_end_s", "t_score_end_s")):
        if art[field] != meta[key]:
            raise ValueError(f"{art['unit']}: {field} disagrees with the generated manifest")
    clk, fb = art["clk_edge_times_s"], art["fb_edge_times_s"]
    if len(clk) != art["n_clk_edges_found"] or len(fb) != art["n_fb_edges_found"]:
        raise ValueError(f"{art['unit']}: archived edge totals disagree with the crossings")
    if art["unit_status"] == "pass":
        validate_clock_window(clk, meta, art["unit"])
        measured_rises(fb, "FB", art["unit"])
    periods, scored = bucket(clk, fb, art["n_nominal"], art["t_settle_s"], art["t_score_end_s"])
    counts = [p["count"] for p in scored]
    first_bad = next((p["j"] for p in scored if p["count"] != art["n_nominal"]), None)
    if (art["periods"] != periods or art["scored_periods"] != scored
            or art["counts"] != counts or art["first_bad_period"] != first_bad):
        raise ValueError(f"{art['unit']}: period counts disagree with archived crossings")
    # The stage classifier reads stage_counts, not the crossings recounted above.
    # Only CK and FB can be recounted; the other stages are checked for shape.
    stages = art.get("stage_counts")
    if stages is not None and (set(stages) != set(STAGE_NODES)
                               or any(len(v) != len(scored) for v in stages.values())
                               or stages["ck"] != counts or stages["fb"] != [1] * len(scored)):
        raise ValueError(f"{art['unit']}: stage counts disagree with the scored FB periods")
    return verdict_of(art["unit_status"], scored, art["n_nominal"], COMPARISON_PERIODS)


def verify_comparison_row(comparison, corners, row, phase):
    """Check the archived worker input identity and measurement before merging."""
    if row["unit_status"] != "pass":
        if row["verdict"] != "engine-error":
            raise ValueError(f"{row['unit']}: failed simulation has a measurement verdict")
        return
    uid = row["unit"]
    art = json.loads((corners / f"edges_{uid}.json").read_text())
    comparison.verify(phase, uid, row["deck_sha256"], art.get("worker_inputs", {}))
    if (art["phase"] != phase or art["verdict"] != comparison_verdict(art, comparison.units[uid])
            or csv_row(art) != ",".join(row[c] for c in CSV_COLS.split(","))):
        raise ValueError(f"{uid}: comparison row disagrees with archived edge evidence")


def do_merge(res, corners, manifestdir=None, comparison=None, *, output_corners=None):
    """Merge the phase tables, optionally writing the result outside the source archive."""
    output_corners = output_corners or corners
    cells = defaultdict(list)
    refined_cells = set()
    measured_coarse = defaultdict(set)
    allrows = []
    if comparison:
        from gen_maxfreq_requests import PVT, WORDS
        for mos, temp, vdd in PVT:
            for n, word in WORDS.items():
                cells[mos, temp, vdd, n, word] = []
    for phase in ("coarse", "refine"):
        path = corners / f"maxfreq-{phase}.csv"
        if not path.is_file():
            continue
        with path.open() as fp:
            for row in csv.DictReader(fp):
                if comparison:
                    verify_comparison_row(comparison, corners, row, phase)
                key = (row["mos_corner"], float(row["temp_c"]), float(row["vdd_v"]),
                       int(row["n_nominal"]), row["p_word"])
                cells[key].append((float(row["fin_mhz"]), row["verdict"]))
                allrows.append(row)
                if comparison and phase == "coarse" and row["verdict"] in ("exact", "miscount", "fb-stopped"):
                    measured_coarse[key].add(float(row["fin_mhz"]))
                if phase == "refine":
                    refined_cells.add(key)

    hdr = ("mos_corner,temp_c,vdd_v,n_nominal,p_word,last_exact_fin_mhz,"
           "first_fail_fin_mhz,resolution_mhz,bound")
    lines = [hdr]
    brackets = {"cells": []}
    refinements = requested_refinements(manifestdir or res)
    csv_only_refinement = refinements is None and (corners / "maxfreq-refine.csv").is_file()
    for key, attempts in sorted(cells.items()):
        mos, temp, vdd, n, p_word = key
        pass_verdicts = {"exact"} if comparison else {"exact", "exact-partial"}
        exact = {f for f, verdict in attempts if verdict in pass_verdicts}
        fail = {f for f, verdict in attempts if verdict in ("miscount", "fb-stopped")}
        ff = min(fail, default=None)
        conflicts = exact & fail
        if conflicts:
            raise SystemExit(f"{key}: both exact and failing at {sorted(conflicts)} MHz "
                             "-- inconsistent bounds; investigate before merging")
        before_failure = {f for f in exact if ff is None or f < ff}
        le = max(before_failure, default=None)
        recovered = sorted(exact - before_failure)
        measured = exact | fail
        requested = set(COARSE_MHZ).union(f for f, _ in attempts)
        if refinements is not None and key in refinements:
            requested.update(refinements[key])
        elif csv_only_refinement or key in refined_cells:
            # CSV-only archive replay: the standard request interpolated the
            # established coarse bracket. Only its lower points affect firstfail.
            coarse_lo = max(before_failure.intersection(COARSE_MHZ), default=None)
            requested.update(refine_frequencies(coarse_lo, ff))
        missing = requested - measured
        res_mhz = COARSE_STEP_MHZ if not missing else None
        if le is None and ff is None:
            bound = "unmeasured"
        elif le is None and recovered:
            bound = f"failure observed at {g(ff)} MHz with no earlier exact point"
        elif le is None and missing:
            bound = f"no measured exact point (failure observed at {g(ff)} MHz)"
        elif le is None:
            bound = (f"miscounts at every swept frequency (no exact point in "
                     f"{g(BOTTOM_MHZ)}-{g(TOP_MHZ)} MHz)")
        elif ff is None:
            coverage = "measured" if missing else "swept"
            bound = f"exact at every {coverage} frequency (up to {g(le)} MHz)"
        else:
            res_mhz = ff - le
            # Preserve the historical CSV bytes for the existing monotone sweeps.
            separator = " and " if comparison or recovered else ", "
            bound = f"exact at {g(le)} MHz{separator}miscounts at {g(ff)} MHz"
        if comparison and ff == BOTTOM_MHZ:
            bound = f"failure at the grid floor ({g(ff)} MHz)"
        bracket = {"mos": mos, "temp": temp, "vdd": vdd, "n_nominal": n, "p_word": p_word,
                   "last_exact_mhz": le, "first_fail_mhz": ff}
        if recovered:
            bracket["recovered_exact_mhz"] = recovered
        pending_refine = comparison_refinements(exact, fail, missing) if comparison else []
        if ff is not None:
            # A comparison transition needs its lower points even before a request is issued.
            missing_lower = sorted(f for f in missing.union(pending_refine) if f < ff)
            if missing_lower:
                bracket.update(first_fail_mhz=None, observed_fail_mhz=ff,
                               missing_lower_mhz=missing_lower)
        if comparison:
            bracket["missing_coarse_mhz"] = sorted(set(COARSE_MHZ) - measured_coarse[key])
            bracket["refine_mhz"] = pending_refine
            if bracket.get("missing_lower_mhz"):
                bound = f"failure observed at {g(ff)} MHz with lower measurements missing"
                ff = res_mhz = None
            bracket["resolution_mhz"] = res_mhz
        if recovered:
            bound += " (exact again at " + " / ".join(g(f) for f in recovered) + " MHz)"
        lines.append(",".join([
            mos, g(temp), g(vdd), str(n), p_word,
            g(le) if le is not None else "NA", g(ff) if ff is not None else "NA",
            g(res_mhz) if res_mhz is not None else "NA", bound]))
        brackets["cells"].append(bracket)
    (output_corners / "maxfreq.csv").write_text("\n".join(allrows and
                                                   [",".join(allrows[0].keys())] +
                                                   [",".join(r.values()) for r in allrows]) + "\n")
    (output_corners / "max-freq-by-corner.csv").write_text("\n".join(lines) + "\n")
    (res / "brackets.json").write_text(json.dumps(brackets, indent=1) + "\n")
    print(f"merged {len(allrows)} rows -> {output_corners / 'maxfreq.csv'}, "
          f"{output_corners / 'max-freq-by-corner.csv'}, {res / 'brackets.json'}", file=sys.stderr)


def comparison_inputs(manifestdir, pdk_manifest):
    if pdk_manifest is None:
        return None
    from comparison_evidence import ComparisonInputs
    return ComparisonInputs(manifestdir, pdk_manifest)


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    manifestdir = HERE / "maxfreq"
    if argv[:1] == ["--merge"]:
        parser = argparse.ArgumentParser(description="Merge coarse and refinement measurements.")
        parser.add_argument("outdir", nargs="?", type=pathlib.Path)
        parser.add_argument("--manifestdir", type=pathlib.Path)
        parser.add_argument("--outdircorners", type=pathlib.Path, default=RECORD / "corners")
        parser.add_argument("--comparison-pdk", type=pathlib.Path,
                            help="verify worker inputs and require five exact periods per pass")
        args = parser.parse_args(argv[1:])
        out = args.outdir or args.manifestdir or manifestdir
        return do_merge(out, args.outdircorners, args.manifestdir,
                        comparison_inputs(args.manifestdir or out, args.comparison_pdk))
    parser = argparse.ArgumentParser(description="Collect one phase of a divider sweep.")
    parser.add_argument("run", type=pathlib.Path)
    parser.add_argument("report", type=pathlib.Path)
    parser.add_argument("--phase", required=True)
    parser.add_argument("--manifestdir", type=pathlib.Path, default=manifestdir)
    parser.add_argument("--outdircorners", type=pathlib.Path, default=RECORD / "corners")
    parser.add_argument("--comparison-pdk", type=pathlib.Path,
                        help="verify worker inputs against this common manifest")
    args = parser.parse_args(argv)
    report = json.loads(args.report.read_text())
    if report.get("mode") != "decks":
        raise SystemExit(f"{args.report}: not a deck report (mode={report.get('mode')!r})")
    do_collect(args.run.resolve(), report, args.phase, args.outdircorners, args.manifestdir,
               comparison_inputs(args.manifestdir, args.comparison_pdk))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError) as exc:
        raise SystemExit(str(exc)) from exc
