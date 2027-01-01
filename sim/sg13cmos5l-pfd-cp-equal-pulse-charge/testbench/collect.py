#!/usr/bin/env python3
"""sg13g2-pll :: sim/sg13cmos5l-pfd-cp-equal-pulse-charge (issue #846)

Turn the deck-list run of `gen_requests.py` into RECORD-001's tables.

    python3 -I collect.py harvest --report REPORT.json --outdir OUTDIR
    python3 -I collect.py tables
    python3 -I collect.py --check

`harvest` copies the `klt sim` report and each unit's ngspice stdout from a
run's `-o` directory into `../reports/`.  ngspice's carriage-return progress
records (`Reference value : <time>`) are dropped from the copy; the sha256 of
the stdout as the unit wrote it is kept in `../reports/units.sha256.csv`.
`tables` reads only `../reports/` and writes `../corners/`.  `--check`
re-derives the tables and compares them with the committed ones, offline.

Every number in a table is one the deck printed between RESULTS-BEGIN and
RESULTS-END (the deck's `meas` cards, see gen_requests.meas_cards) or simple
arithmetic on those, stated in each column name.  Stdlib only.
"""
import argparse
import csv
import hashlib
import json
import re
import shutil
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import gen_requests as gen  # noqa: E402

BENCH = HERE.parent
REPORTS = BENCH / "reports"
CORNERS = BENCH / "corners"
RESULT_RE = re.compile(r"^(\w+)\s*=\s*([-+0-9.eE]+)\s*$")
PROGRESS_RE = re.compile(rb"[ \t]*Reference value : +[-+0-9.eE]+\r")


def sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def harvest(report, outdir):
    rep = json.loads(Path(report).read_text())
    (REPORTS / "units").mkdir(parents=True, exist_ok=True)
    shutil.copyfile(report, REPORTS / "sim.equal-pulse.json")
    shards = Path(outdir) / "batch-shards.json"
    if shards.is_file():
        shutil.copyfile(shards, REPORTS / "batch-shards.json")
    reported = {u["id"]: u.get("stdout_sha256") for u in rep["units"]}
    rows = []
    for u in gen.units():
        uid = u[0]
        raw = (Path(outdir) / uid / "stdout.bin").read_bytes()
        # A fleet runner older than klt 0.10.8 reports no stream hash; when the
        # report has one it must be the hash of the file collected here.
        if reported.get(uid) not in (None, sha256_bytes(raw)):
            raise SystemExit(f"{uid}: stdout.bin is not the stream the report hashed")
        kept = PROGRESS_RE.sub(b"", raw)
        (REPORTS / "units" / f"{uid}.stdout.txt").write_bytes(kept)
        rows.append((uid, sha256_bytes(raw), len(raw), sha256_bytes(kept)))
    with (REPORTS / "units.sha256.csv").open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["unit_id", "raw_stdout_sha256", "raw_stdout_bytes", "kept_stdout_sha256"])
        w.writerows(rows)
    print(f"harvested {len(rows)} units from {outdir} ({rep.get('status')})")


def parse_results(text):
    """name -> float for the deck's print block; a `meas` that failed prints
    no value and is simply absent."""
    out, inside = {}, False
    for line in text.splitlines():
        line = line.strip()
        if line == "RESULTS-BEGIN":
            inside = True
        elif line == "RESULTS-END":
            inside = False
        elif inside:
            m = RESULT_RE.match(line)
            if m:
                out[m.group(1)] = float(m.group(2))
    return out


def fmt(x, digits=4):
    return "" if x is None else f"{x:.{digits}f}"


def expected_includes(unit):
    """staged name -> sha256 of every file this unit's deck loads: the pinned
    model closure, the pump and filter snapshots, and the detector snapshot or
    the cp_zc control where the deck includes it."""
    with gen.CLOSURE.open(newline="") as f:
        want = {row["staged_name"]: row["sha256"] for row in csv.DictReader(f)}
    for name in ("cp.spice", "loop_filter.spice") + (("pfd.spice",) if unit[1] == "pfd" else ()):
        want[f"dut/{name}"] = gen.SNAPSHOTS[name]
    if unit[2] == "cp_zc":
        want["dut/cp_zc.spice"] = gen.sha256(gen.RUN / "decks" / "dut" / "cp_zc.spice")
    return want


def provenance_problems(unit, row, deck_sha256):
    """What keeps one report row from being evidence for `unit`.  A field the
    report leaves out is a problem, not a pass."""
    uid, bad = unit[0], []
    if row.get("status") != "pass":
        bad.append(f"{uid}: status {row.get('status')}")
    if deck_sha256 is None or row.get("deck_sha256") != deck_sha256:
        bad.append(f"{uid}: deck sha256 differs from run/units.csv")
    want, have = expected_includes(unit), row.get("include_sha256") or {}
    for name in sorted(want.keys() | have.keys()):
        if name not in have:
            bad.append(f"{uid}: no sha256 reported for {name}")
        elif name not in want:
            bad.append(f"{uid}: unexpected input {name}")
        elif have[name] != want[name]:
            bad.append(f"{uid}: staged {name} is {have[name]}")
    # [] is the report's statement that no input came from the worker's disk.
    if row.get("host_resolved") != [] or row.get("host_resolved_files"):
        bad.append(f"{uid}: host_resolved is {row.get('host_resolved')!r}, "
                   f"host_resolved_files {row.get('host_resolved_files')!r}")
    return bad


def load():
    """[(unit tuple, results dict, report row)] in unit-table order, after
    the checks every table depends on."""
    rep = json.loads((REPORTS / "sim.equal-pulse.json").read_text())
    by_id = {}
    for r in rep["units"]:
        by_id.setdefault(r.get("id"), []).append(r)
    decks = {}
    with (gen.RUN / "units.csv").open(newline="") as f:
        for row in csv.DictReader(f):
            decks[row["unit_id"]] = row["deck_sha256"]
    kept = {}
    with (REPORTS / "units.sha256.csv").open(newline="") as f:
        for row in csv.DictReader(f):
            kept[row["unit_id"]] = row
    problems, out = [], []
    for uid in by_id.keys() - {u[0] for u in gen.units()}:
        problems.append(f"{uid}: in the report but not in the unit table")
    for unit in gen.units():
        uid = unit[0]
        rows = by_id.get(uid, [])
        if len(rows) != 1:
            problems.append(f"{uid}: {len(rows)} rows in the report, expected 1")
            continue
        r = rows[0]
        problems += provenance_problems(unit, r, decks.get(uid))
        data = (REPORTS / "units" / f"{uid}.stdout.txt").read_bytes()
        if sha256_bytes(data) != kept.get(uid, {}).get("kept_stdout_sha256"):
            problems.append(f"{uid}: stdout copy differs from units.sha256.csv")
        if r.get("stdout_sha256") not in (None, kept.get(uid, {}).get("raw_stdout_sha256")):
            problems.append(f"{uid}: report stdout_sha256 differs from units.sha256.csv")
        res = parse_results(data.decode("utf-8", "replace"))
        want = [name for name, _ in gen.meas_cards(unit[1], unit[5])]
        missing = [n for n in want if n not in res]
        if missing:
            problems.append(f"{uid}: no value for {', '.join(missing)}")
        out.append((unit, res, r))
    return out, problems, rep


def unit_row(unit, res):
    uid, stim, pump, vctrl, delay, step, group, edge = unit
    g = res.get

    def d(a, b, scale=1.0):
        return None if g(a) is None or g(b) is None else (g(a) - g(b)) * scale

    def v(a, scale=1.0):
        return None if g(a) is None else g(a) * scale

    row = {
        "unit_id": uid, "group": group, "stimulus": stim, "pump": pump, "edge": edge,
        "vctrl0_v": f"{vctrl:.2f}", "fb_delay_ns": "" if delay is None else f"{delay:.2f}",
        "max_step_ps": f"{step:g}",
        "wup2_ps": fmt(v("wup2", 1e12), 2), "wdn2_ps": fmt(v("wdn2", 1e12), 2),
        "wdn2_minus_wup2_ps": fmt(d("wdn2", "wup2", 1e12), 2),
        "q2_fc": fmt(v("q2", 1e15)), "q1_fc": fmt(v("q1", 1e15)), "q3_fc": fmt(v("q3", 1e15)),
        "vc_pre2_v": fmt(v("vc_pre2"), 5),
        "vswp_minus_vdump_pre2_v": fmt(d("vswp_pre2", "vdump_pre2"), 5),
        "vdump_minus_vc_pre2_v": fmt(d("vdump_pre2", "vc_pre2"), 5),
        "vswn_minus_vdump_pre2_v": fmt(d("vswn_pre2", "vdump_pre2"), 5),
        "vc_open2_v": fmt(v("vc_open2"), 5), "vc_close2_v": fmt(v("vc_close2"), 5),
        "vc_min2_v": fmt(v("vc_min2"), 5), "vc_max2_v": fmt(v("vc_max2"), 5),
        "idle_i_before2_na": fmt(v("ib1", 1e9)), "idle_i_after2_na": fmt(v("ib2", 1e9)),
        "idle_i_initial_na": fmt(v("ib0", 1e9)),
        "dn_rise_after_up_rise_ps": fmt(d("tdn_r2", "tup_r2", 1e12), 2),
        "dn_fall_after_up_fall_ps": fmt(d("tdn_f2", "tup_f2", 1e12), 2),
        "upb_fall_after_up_rise_ps": fmt(d("tupb_f2", "tup_r2", 1e12), 2),
        "upb_rise_after_up_fall_ps": fmt(d("tupb_r2", "tup_f2", 1e12), 2),
        "dnb_fall_after_dn_rise_ps": fmt(d("tdnb_f2", "tdn_r2", 1e12), 2),
        "dnb_rise_after_dn_fall_ps": fmt(d("tdnb_r2", "tdn_f2", 1e12), 2),
        "up_rise_10_90_ps": fmt(v("up_tr2", 1e12), 2), "up_fall_90_10_ps": fmt(v("up_tf2", 1e12), 2),
        "dn_rise_10_90_ps": fmt(v("dn_tr2", 1e12), 2), "dn_fall_90_10_ps": fmt(v("dn_tf2", 1e12), 2),
        "up_rise_after_ref_ps": fmt(d("tup_r2", "tref_r2", 1e12), 2),
        "fb_after_ref_ps": fmt(d("tfb_r2", "tref_r2", 1e12), 2),
    }
    return row


def complement_row(unit, res):
    """The two switch complements of one unit in cycle 2: delay from the input
    edge, width of the low pulse at VDD/2 and edge times."""
    row = {"vctrl0_v": f"{unit[3]:.2f}",
           "stimulus": unit[1] + (f"_{unit[7]}" if unit[7] else ""),
           "pump": unit[2], "unit_id": unit[0]}
    for inp, comp in (("up", "upb"), ("dn", "dnb")):
        row.update({
            f"{comp}_fall_after_{inp}_rise_ps": fmt((res[f"t{comp}_f2"] - res[f"t{inp}_r2"]) * 1e12, 1),
            f"{comp}_rise_after_{inp}_fall_ps": fmt((res[f"t{comp}_r2"] - res[f"t{inp}_f2"]) * 1e12, 1),
            f"{comp}_low_width_ps": fmt((res[f"t{comp}_r2"] - res[f"t{comp}_f2"]) * 1e12, 1),
            f"{inp}_width_ps": fmt(res[f"w{inp}2"] * 1e12, 1),
            f"{comp}_fall_90_10_ps": fmt(res[f"{comp}_tf2"] * 1e12, 1),
            f"{comp}_rise_10_90_ps": fmt(res[f"{comp}_tr2"] * 1e12, 1),
        })
    return row


def crossing(rows):
    """Zero crossing of q2 against FB delay for one step: the bracket is the
    adjacent pair of tested delays whose charges differ in sign, and the
    estimate is the straight line through those two points."""
    pts = sorted((float(r["fb_delay_ns"]), float(r["q2_fc"])) for r in rows)
    out = {"points_ns_fc": pts, "bracket_ns": None, "zero_crossing_ns": None,
           "slope_fc_per_ns_in_bracket": None}
    # The last point is paired with itself so that an exact zero there counts.
    for (d0, q0), (d1, q1) in zip(pts, pts[1:] + pts[-1:]):
        if q0 == 0:
            out.update(bracket_ns=[d0, d0], zero_crossing_ns=d0)
            break
        if q0 * q1 < 0:
            slope = (q1 - q0) / (d1 - d0)
            out.update(bracket_ns=[d0, d1], zero_crossing_ns=round(d0 - q0 / slope, 4),
                       slope_fc_per_ns_in_bracket=round(slope, 4))
            break
    return out


def write_csv(path, rows):
    with Path(path).open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def tables(dest):
    loaded, problems, rep = load()
    if problems:
        raise SystemExit("collect: " + "; ".join(problems))
    dest.mkdir(parents=True, exist_ok=True)
    rows = [unit_row(u, res) for u, res, _ in loaded]
    write_csv(dest / "units.csv", rows)
    by = {r["unit_id"]: r for r in rows}

    # raw: every printed value of every unit, long form
    with (dest / "raw-measurements.csv").open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["unit_id", "name", "value"])
        for u, res, _ in loaded:
            for name, _tail in gen.meas_cards(u[1], u[5]):
                w.writerow([u[0], name, repr(res[name])])

    # criteria 1-2: the four starting voltages, detector against ideal pulses
    equal = []
    for v in gen.VCTRLS:
        pfd = by[f"pfd_v{gen.tag(v)}_d0p00_t10"]
        for stim, r in [("pfd", pfd)] + [(f"ideal_{e}", by[f"ideal_{e}_v{gen.tag(v)}_t10"])
                                         for e in gen.EDGES]:
            equal.append({
                "vctrl0_v": f"{v:.2f}", "stimulus": stim, "unit_id": r["unit_id"],
                "wup2_ps": r["wup2_ps"], "wdn2_ps": r["wdn2_ps"],
                "wdn2_minus_wup2_ps": r["wdn2_minus_wup2_ps"], "q2_fc": r["q2_fc"],
                "q2_minus_pfd_q2_fc": fmt(float(r["q2_fc"]) - float(pfd["q2_fc"])),
                "vc_pre2_v": r["vc_pre2_v"],
                "vswp_minus_vdump_pre2_v": r["vswp_minus_vdump_pre2_v"],
                "q1_fc": r["q1_fc"], "q3_fc": r["q3_fc"],
            })
    write_csv(dest / "equal-pulse.csv", equal)

    # criterion 3: FB delay at 1.19 V, each maximum step
    sweep, cross = [], {}
    for ps in gen.STEPS_PS:
        rs = [by[f"pfd_v1p19_d{gen.tag(d)}_t{gen.step_tag(ps)}"] for d in gen.DELAYS_NS]
        for r in rs:
            sweep.append({k: r[k] for k in (
                "max_step_ps", "fb_delay_ns", "unit_id", "fb_after_ref_ps", "wup2_ps",
                "wdn2_ps", "q2_fc", "q1_fc", "vc_pre2_v", "vswp_minus_vdump_pre2_v")})
        c = crossing(rs)
        c["deficit_at_zero_delay_fc"] = float(rs[0]["q2_fc"])
        cross[f"{ps:g}"] = c
    write_csv(dest / "delay-sweep.csv", sweep)
    ref = cross[f"{gen.STEPS_PS[0]:g}"]
    for key, c in cross.items():
        c["deficit_minus_10ps_fc"] = round(c["deficit_at_zero_delay_fc"]
                                           - ref["deficit_at_zero_delay_fc"], 4)
        c["zero_crossing_minus_10ps_ps"] = (
            None if None in (c["zero_crossing_ns"], ref["zero_crossing_ns"])
            else round((c["zero_crossing_ns"] - ref["zero_crossing_ns"]) * 1e3, 2))
    ideal = {f"{ps:g}": float(by[uid]["q2_fc"]) for ps, uid in (
        (10.0, "ideal_epfd_v1p19_t10"), (2.5, "ideal_epfd_v1p19_t2p5"))}

    # criterion 4: ideal complements (cp_zc) against the as-drawn pump.  cp_zc
    # copies the input's edges and width as well as removing the delay, so the
    # waveform table goes with the charge table.
    comp, waves = [], []
    loaded_by = {u[0]: (u, res) for u, res, _ in loaded}
    for v in gen.VCTRLS:
        pairs = [(f"ideal_{e}", f"ideal_{e}_v{gen.tag(v)}_t10", f"idealzc_{e}_v{gen.tag(v)}_t10")
                 for e in gen.EDGES]
        pairs.append(("pfd", f"pfd_v{gen.tag(v)}_d0p00_t10", f"pfdzc_v{gen.tag(v)}_d0p00_t10"))
        for stim, a, b in pairs:
            ra, rb = by[a], by[b]
            waves += [complement_row(*loaded_by[a]), complement_row(*loaded_by[b])]
            comp.append({
                "vctrl0_v": f"{v:.2f}", "stimulus": stim,
                "control_unit": a, "variant_unit": b,
                "control_q2_fc": ra["q2_fc"], "variant_q2_fc": rb["q2_fc"],
                "variant_minus_control_q2_fc": fmt(float(rb["q2_fc"]) - float(ra["q2_fc"])),
                # Cycle 1 starts both pumps from the same VCTRL (the .ic).
                "control_q1_fc": ra["q1_fc"], "variant_q1_fc": rb["q1_fc"],
                "variant_minus_control_q1_fc": fmt(float(rb["q1_fc"]) - float(ra["q1_fc"])),
                "control_wup2_ps": ra["wup2_ps"], "variant_wup2_ps": rb["wup2_ps"],
                "control_wdn2_ps": ra["wdn2_ps"], "variant_wdn2_ps": rb["wdn2_ps"],
                "control_wdn2_minus_wup2_ps": ra["wdn2_minus_wup2_ps"],
                "variant_wdn2_minus_wup2_ps": rb["wdn2_minus_wup2_ps"],
                "control_vc_pre2_v": ra["vc_pre2_v"], "variant_vc_pre2_v": rb["vc_pre2_v"],
                "control_upb_fall_after_up_rise_ps": ra["upb_fall_after_up_rise_ps"],
                "control_upb_rise_after_up_fall_ps": ra["upb_rise_after_up_fall_ps"],
                "control_dnb_fall_after_dn_rise_ps": ra["dnb_fall_after_dn_rise_ps"],
                "control_dnb_rise_after_dn_fall_ps": ra["dnb_rise_after_dn_fall_ps"],
            })
    write_csv(dest / "complement-drive.csv", comp)
    write_csv(dest / "complement-waveforms.csv", waves)

    summary = {
        "units": len(rows),
        "units_passed": sum(1 for _, _, r in loaded if r.get("status") == "pass"),
        "corner": {"mos": gen.MOS, "res": gen.RES, "cap": "cap_typ", "temp_c": gen.TEMP_C,
                   "vdd_v": gen.VDD, "bias_ua": 10, "f_ref_mhz": gen.F_REF / 1e6},
        "delay_sweep_by_max_step_ps": cross,
        "ideal_epfd_1p19_q2_fc_by_max_step_ps": ideal,
        "report_status": rep.get("status"),
    }
    (dest / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    return summary


TABLES = ("units.csv", "raw-measurements.csv", "equal-pulse.csv", "delay-sweep.csv",
          "complement-drive.csv", "complement-waveforms.csv", "summary.json")


def check():
    with tempfile.TemporaryDirectory() as tmp:
        tables(Path(tmp))
        bad = [n for n in TABLES
               if not (CORNERS / n).is_file()
               or (CORNERS / n).read_bytes() != (Path(tmp) / n).read_bytes()]
    if bad:
        raise SystemExit("corners/ differs from a fresh derivation: " + ", ".join(bad))
    print(f"corners/ matches a fresh derivation from reports/: {', '.join(TABLES)}")


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", nargs="?", choices=("harvest", "tables"))
    ap.add_argument("--report", type=Path)
    ap.add_argument("--outdir", type=Path)
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    if args.check:
        return check()
    if args.command == "harvest":
        if not (args.report and args.outdir):
            ap.error("harvest needs --report and --outdir")
        return harvest(args.report, args.outdir)
    if args.command == "tables":
        print(json.dumps(tables(CORNERS), indent=2))
        return None
    ap.error("nothing to do")


if __name__ == "__main__":
    main()
