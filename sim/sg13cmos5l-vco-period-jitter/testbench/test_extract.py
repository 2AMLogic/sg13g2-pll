#!/usr/bin/env python3
"""Offline unit tests for sim/sg13cmos5l-vco-period-jitter/testbench/extract.py (#553),
gen_campaign.py (#586), redact_report.py (#749) and the two replay drivers
run.sh / run_pvt.sh through a stub klt.

    python3 -I sim/sg13cmos5l-vco-period-jitter/testbench/test_extract.py
"""
import argparse
import contextlib
import csv
import hashlib
import importlib.util
import io
import json
import math
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = pathlib.Path(__file__).resolve().parent
EXTRACT = HERE / "extract.py"
GEN = HERE / "gen_campaign.py"
REDACT = HERE / "redact_report.py"
CORNERS = HERE.parent / "corners"

_spec = importlib.util.spec_from_file_location("extract", EXTRACT)
ex = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ex)

_gc_spec = importlib.util.spec_from_file_location("gen_campaign", GEN)
gc = importlib.util.module_from_spec(_gc_spec)
_gc_spec.loader.exec_module(gc)


def _freq_grid(n=121):
    # 100 kHz .. 100 GHz (6 decades, 20 pts/dec -> 121 points >= 100)
    return [1e5 * (10.0 ** (6.0 * i / (n - 1))) for i in range(n)]


def _make_cal_logs(trip_line="v(sout) = 1.361047e+00",
                   extra_dev_line=None,
                   bad_table_row=None,
                   n_freq=121):
    freqs = _freq_grid(n_freq)
    nz_lines = []
    if trip_line is not None:
        nz_lines.append(trip_line)
    nz_lines += ["v(sin1) = 1.361047e+00", "", "Index\tfrequency\tonoise_spectrum"]
    for idx, f in enumerate(freqs):
        if bad_table_row is not None and idx == 5:
            nz_lines.append(bad_table_row)
        else:
            nz_lines.append(f"{idx}\t{f:.15e}\t3.400000000000000e-09")
    nz_lines += [
        "",
        "onoise_total = 2.885483e-03",
        "onoise_total_n.xs1.xmn.nsg13_hv_nmos = 1.900000e-03",
        "onoise_total_n.xs1.xmn.nsg13_hv_nmos_idid = 1.800000e-03",
        "onoise_total_n.xs1.xmn.nsg13_hv_nmos_flicker = 3.000000e-04",
        "onoise_total_n.xs1.xmn.nsg13_hv_nmos_gate = 5.000000e-04",
    ]
    if extra_dev_line is not None:
        nz_lines.append(extra_dev_line)

    ac_lines = ["Index\tfrequency\tv(sout)"]
    for idx, f in enumerate(freqs):
        ac_lines.append(f"{idx}\t{f:.15e}\t1.000000000000000e+03,\t0.000000000000000e+00")

    sw_lines = ["Index\tv-sweep\tv(sout)"]
    for idx in range(21):
        vin = 1.31 + idx * 0.005
        vout = 1.361047 - 15.6075 * (vin - 1.361047)
        sw_lines.append(f"{idx}\t{vin:.15e}\t{vout:.15e}")

    return "\n".join(nz_lines) + "\n", "\n".join(ac_lines) + "\n", "\n".join(sw_lines) + "\n"


def _drop_ac_row(ac, idx):
    """The .ac table with data row `idx` (0-based, header excluded) removed."""
    lines = ac.splitlines()
    del lines[1 + idx]
    return "\n".join(lines) + "\n"


def _out_of_band_grid(f_lo, f_hi, n=121):
    return [f_lo * (f_hi / f_lo) ** (i / (n - 1)) for i in range(n)]


def _out_of_band_noise_table(f_lo, f_hi):
    """A .noise table entirely above the 10 GHz fit-band edge (>= 100 rows)."""
    lines = ["Index\tfrequency\tonoise_spectrum"]
    lines += [f"{i}\t{f:.15e}\t3.400000000000000e-09"
              for i, f in enumerate(_out_of_band_grid(f_lo, f_hi))]
    lines += ["", "onoise_total = 2.885483e-03"]
    return "\n".join(lines) + "\n"


def _out_of_band_ac_table(f_lo, f_hi):
    """The matching .ac |Z_out| table on the same out-of-band grid."""
    lines = ["Index\tfrequency\tv(sout)"]
    lines += [f"{i}\t{f:.15e}\t1.000000000000000e+03,\t0.000000000000000e+00"
              for i, f in enumerate(_out_of_band_grid(f_lo, f_hi))]
    return "\n".join(lines) + "\n"


def _write_unit(outdir, uid, text):
    p = outdir / "out" / uid
    p.mkdir(parents=True, exist_ok=True)
    (p / "stdout.bin").write_text(text)


def _seed_corners(corners):
    corners.mkdir(parents=True, exist_ok=True)
    sentinels = {
        "calibration_bias.csv": b"SENTINEL_BIAS\n",
        "calibration_noise.csv": b"SENTINEL_NOISE\n",
        "calibration_devices.csv": b"SENTINEL_DEVICES\n",
        "calibration_fit.csv": b"SENTINEL_FIT\n",
    }
    for name, data in sentinels.items():
        (corners / name).write_bytes(data)
    return sentinels


def _snapshot_dir(d):
    return {p.name: p.read_bytes() for p in sorted(d.iterdir()) if p.is_file()}


def _run_extract(*args, cwd=None):
    return subprocess.run(
        [sys.executable, "-I", str(EXTRACT), *map(str, args)],
        capture_output=True,
        text=True,
        cwd=cwd,
    )


def _make_stub_pdk(root):
    """A minimal ihp-sg13cmos5l-shaped tree: the two corner libraries, the
    cap_cmomi subckt library and the five OSDI objects gen_campaign.py
    names.  No model content -- nothing here is ever simulated."""
    pdk = root / "ihp-sg13cmos5l"
    models = pdk / "libs.tech" / "ngspice" / "models"
    osdi = pdk / "libs.tech" / "ngspice" / "osdi"
    models.mkdir(parents=True)
    osdi.mkdir(parents=True)
    (models / "cornerMOShv.lib").write_text("* stub cornerMOShv\n")
    (models / "cornerRES.lib").write_text("* stub cornerRES\n")
    (models / "cap_cmomi.lib").write_text(
        "* stub cap_cmomi\n.subckt cap_cmomi a b\n.ends\n")
    for n in ("psp103", "psp103_nqs", "mosvar", "r3_cmc", "cap_cmomi"):
        (osdi / f"{n}.osdi").write_bytes(f"stub-osdi-{n}\n".encode())
    return pdk


def _deck_stdout():
    """What the stub klt prints for the bias/cal decks: the fixture tables
    the real extract.py's bias/cal/calset phases accept, keyed by deck role
    (bias_op or <point>__bias, cal_noise or __noise, cal_ac or __ac,
    cal_dcsweep)."""
    nz, ac, sw = _make_cal_logs()
    return {"bias": "v(vbp) = 1.771691809e+00\nv(vbn) = 1.341320542e+00\n",
            "noise": nz, "ac": ac, "dcsweep": sw}


#: A klt that never simulates.  Structured (corner) units get the seeded
#: 1100-crossing report; a deck-list request gets one stdout.bin per unit
#: from the `stdout` config (keyed by role) unless the unit id ends in
#: `fail_suffix`, which fails -- except that a <point>__noise deck other
#: than `reference_pid`'s has its `density` scaled, so every campaign deck
#: is its own netlist.  `fail_batch` refuses every --backend batch call.
#: Each single-request report's `outdir` is the absolute scratch path the
#: committed copies redact to OUTDIR; a `<stub>.json` sidecar beside the
#: script carries the config.
_STUB_KLT = r'''import hashlib
import json
import sys
from pathlib import Path

CFG = json.loads(Path(__file__).with_name(Path(__file__).name + ".json").read_text())
if sys.argv[1] == "--version":
    print("klt stub (test_extract.py)")
    sys.exit(0)
args = sys.argv[2:]
output = Path(args[args.index("--report-out") + 1])
if ("--backend" in args and args[args.index("--backend") + 1] == "batch"
        and CFG["fail_batch"]):
    sys.exit("stub klt: batch backend refused (fail_batch)")


def member(request_path):
    request = json.loads(request_path.read_text())
    netlist = request_path.with_name(request["netlist"])
    return {
        "environment": {
            "netlist_sha256": hashlib.sha256(netlist.read_bytes()).hexdigest(),
            "transient_noise": {"seed": request["options"]["transient_noise_seed"]},
        },
        "corners": [{"status": "pass", "measurements": [{"name": "t_clk",
            "crossings": {"times": [i * 1.5e-9 for i in range(1100)]}}]}],
    }


ROLES = {"bias_op": "bias", "cal_noise": "noise", "cal_ac": "ac",
         "cal_dcsweep": "dcsweep", "bias": "bias", "noise": "noise", "ac": "ac"}
SCALE = {"typ": 1.03, "slow": 1.01, "fast": 1.02}


def deck_report(request_path, outdir):
    """A deck-list report in the committed cal_report_pvt.json's shape: each
    unit's stdout names a file under the -o tree (relative) and `outdir` is
    the absolute scratch path."""
    request = json.loads(request_path.read_text())
    units = []
    for d in request["decks"]:
        uid = d["id"]
        failed = bool(CFG["fail_suffix"]) and uid.endswith(CFG["fail_suffix"])
        role = ROLES.get(uid.rsplit("__", 1)[-1])
        text = CFG["stdout"].get(role)
        pid = uid.rsplit("__", 1)[0] if "__" in uid else None
        if (text is not None and not failed and role == "noise" and pid is not None
                and CFG["reference_pid"] and pid != CFG["reference_pid"]):
            # a campaign deck carries its corner in the request, so sigma is
            # the one per-point quantity in its netlist: every operating
            # point but the reference gets its flat noise density (and so
            # sigma) scaled by its bundle, and each deck is its own
            text = text.replace(
                CFG["density"], f"{float(CFG['density']) * SCALE[pid.split('_', 1)[0]]:.15e}")
        unit = {"id": uid, "status": "fail" if failed else "pass", "deck": d["deck"]}
        if text is not None and not failed:
            (outdir / uid).mkdir(parents=True, exist_ok=True)
            (outdir / uid / "stdout.bin").write_text(text)
            unit["stdout"] = f"{uid}/stdout.bin"
        units.append(unit)
    passed = sum(u["status"] == "pass" for u in units)
    return {"schema_version": 3, "mode": "decks",
            "backend": request.get("backend", "local"), "engine": "ngspice",
            "status": "pass" if passed == len(units) else "fail",
            "unit_count": len(units), "passed": passed,
            "errored": len(units) - passed, "units": units,
            "outdir": str(outdir.resolve())}


if args[0] == "--batch-set":
    assert Path.cwd() == output.parent
    entries = []
    for name in args[1:args.index("--wait-for-capacity")]:
        path = Path(name)
        report = path.with_name("report.json")
        report.write_text(json.dumps(member(path)))
        entries.append({"report": str(report.relative_to(Path.cwd()))})
    result = {"requests": entries}
else:
    request_path = Path(args[0])
    if "decks" in json.loads(request_path.read_text()):
        result = deck_report(request_path, Path(args[args.index("-o") + 1]))
    else:
        result = member(request_path)
output.write_text(json.dumps(result))
'''


def _write_stub_klt(test, stdout=None, fail_suffix=None, fail_batch=False,
                    reference_pid=None, density=None):
    """`reference_pid` is the one operating point whose noise deck prints the
    configured `density` unscaled (the others are scaled, see _STUB_KLT)."""
    # The redaction tests deliberately put the run under /tmp. On a noexec
    # mount a bare "klt" lookup there can silently select the real CLI.
    bindir = tempfile.TemporaryDirectory(prefix=".klt-test-", dir=HERE.parent)
    test.addCleanup(bindir.cleanup)
    path = pathlib.Path(bindir.name) / "klt"
    path.write_text(f"#!{sys.executable}\n" + _STUB_KLT)
    path.with_name(path.name + ".json").write_text(json.dumps(
        {"stdout": stdout or {}, "fail_suffix": fail_suffix, "fail_batch": fail_batch,
         "reference_pid": reference_pid, "density": density}))
    path.chmod(0o755)
    return path


def _checkout(root):
    """A fresh checkout of this bench -- testbench/ plus the preamble, the
    sim/tools the generator imports, the netlist snapshot and the committed
    campaign_sigma.csv -- and its testbench/ directory."""
    repo = HERE.parents[2]
    checkout = root / "test checkout"
    bench = checkout / HERE.relative_to(repo)
    shutil.copytree(HERE, bench)
    for src in (repo / "design/lib/testbench-preamble.sh",
                repo / "sim/tools/stage_pinned_pdk.py", repo / "sim/tools/cold_start.py",
                gc.SNAP, gc.KVCO, CORNERS / "campaign_sigma.csv"):
        dest = checkout / src.relative_to(repo)
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dest)
    return bench


def _write_reference_calibration(corners, sigma):
    """RECORD-001's calibration as run_pvt.sh's calset cross-check reads it,
    at the flat fixture's operating point (the bias text _deck_stdout()
    emits, to the 6 digits the cross-check compares)."""
    (corners / "calibration_fit.csv").write_text(
        "fit_band_lo_hz,fit_band_hi_hz,n_band_pts,si_a2_per_hz,si_min_a2_per_hz,"
        "si_max_a2_per_hz,ts_s,sigma_a,trip_v,ss_gain_v_per_v,onoise_total_v,"
        "onoise_subcomponent_quadrature_v,stage_flicker_rms_v,"
        "stage_channel_thermal_rms_v\n"
        f"1e8,1e10,40,1e-23,1e-23,1e-23,1e-11,{sigma:.5e},1.361047e+00,15.6075,"
        "2.885483e-03,2.885320e-03,3.282752e-04,2.726355e-03\n")
    (corners / "calibration_bias.csv").write_text(
        "unit,corner_mos,corner_res,temp_c,vctrl_v,band_code,vbp_v,vbn_v\n"
        "bias_op,mos_tt,res_typ,27,1.5,00,1.771692e+00,1.341321e+00\n")


def _run_driver(root, bench, script, klt, pdk, *args, env=None):
    """run.sh / run_pvt.sh from beside the checkout with a relative WORK (the
    form run_pvt.sh's batch sets need) and the stub klt -- on PATH for
    run.sh's bare `klt`, as KLT for run_pvt.sh's `$KLT`."""
    return subprocess.run(
        ["bash", str(bench / script), *args], cwd=root,
        env=dict(os.environ, WORK="scratch", KLT=str(klt),
                 PATH=f"{klt.parent}{os.pathsep}{os.environ['PATH']}",
                 PINNED_PDK=str(pdk), PDK_ROOT=str(pdk.parent), PDK=pdk.name,
                 **(env or {})),
        capture_output=True, text=True,
    )


#: run.sh's extractor stand-in: the real extract.py cannot pass a stubbed
#: main phase (its PSD control needs simulated waveforms), so this accepts
#: bias/cal and validates main only once local_report.json is on disk.
_STUB_EXTRACT = '''\
import pathlib, sys
phase, corners = sys.argv[1], pathlib.Path(sys.argv[3])
if phase == "bias":
    print("1.771691809e+00 1.341320542e+00")
elif phase == "cal":
    print("7.68923e-07")
elif phase == "main":
    if not (corners / "local_report.json").is_file():
        sys.exit("stub extract.py: local_report.json was not written before main validation")
else:
    sys.exit(f"stub extract.py: unexpected phase {phase}")
'''


def _run_gen(*args):
    return subprocess.run(
        [sys.executable, "-I", str(GEN), *map(str, args)],
        capture_output=True,
        text=True,
    )


def _run_redact(src, dst):
    return subprocess.run(
        [sys.executable, "-I", str(REDACT), str(src), str(dst)],
        capture_output=True,
        text=True,
    )


def _committed_bytes(doc):
    """The committed reports' byte format -- indent=1 plus a final newline
    -- spelled out here, so the expectations never run redact_report.py."""
    return (json.dumps(doc, indent=1) + "\n").encode()


#: units.csv order: the 12 seeded campaign units in (bundle, band, vctrl)
#: order -- RECORD-001's reference point IS the probe -- then the 6 row-12
#: supply-ripple units at that same point.
PVT_UNITS = ["probe", "pvt_typ_b00_v2p1", "pvt_typ_b11_v1p5", "pvt_typ_b11_v2p1",
             "pvt_slow_b00_v1p5", "pvt_slow_b00_v2p1", "pvt_slow_b11_v1p5",
             "pvt_slow_b11_v2p1", "pvt_fast_b00_v1p5", "pvt_fast_b00_v2p1",
             "pvt_fast_b11_v1p5", "pvt_fast_b11_v2p1"]
RIPPLE_UNITS = ["ripbase_s42", "ripbase_off_s42", "rip_f1M_s42",
                "rip_f1M_off_s42", "rip_f100M_s42", "rip_f100M_off_s42"]
XCDECAP_TOP = ("XCDECAP vdd 0 cap_cmomi w=70u l=70u mmin=1 mmax=4 feed=double "
               "subblock=0 m=1 mm_ok=1")


class ExtractCalibrationTests(unittest.TestCase):
    def test_valid_cal_writes_expected_csvs(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            cal_dir, corners = root / "cal", root / "corners"
            nz, ac, sw = _make_cal_logs()
            _write_unit(cal_dir, "cal_noise", nz)
            _write_unit(cal_dir, "cal_ac", ac)
            _write_unit(cal_dir, "cal_dcsweep", sw)

            proc = _run_extract("cal", cal_dir, corners)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertEqual(proc.stderr, "")
            sigma = float(proc.stdout.strip())
            self.assertTrue(math.isfinite(sigma) and sigma > 0)

            with open(corners / "calibration_fit.csv") as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]["trip_v"], "1.361047e+00")
            self.assertEqual(rows[0]["ss_gain_v_per_v"], "15.6075")
            expected_sub = math.sqrt(1.8e-3 ** 2 + 3.0e-4 ** 2 + 5.0e-4 ** 2)
            self.assertEqual(rows[0]["onoise_subcomponent_quadrature_v"], f"{expected_sub:.6e}")

            with open(corners / "calibration_devices.csv") as f:
                devs = {r["name"]: r["class"] for r in csv.DictReader(f)}
            self.assertEqual(devs["n.xs1.xmn.nsg13_hv_nmos"], "excluded_aggregate")
            self.assertEqual(devs["n.xs1.xmn.nsg13_hv_nmos_idid"], "thermal")
            self.assertEqual(devs["n.xs1.xmn.nsg13_hv_nmos_flicker"], "flicker")
            self.assertEqual(devs["n.xs1.xmn.nsg13_hv_nmos_gate"], "other")

    def test_bad_or_missing_trip_point_fails_closed_and_preserves_csvs(self):
        cases = [
            ("missing", None),
            ("nan", "v(sout) = nan"),
            ("neg_nan", "v(sout) = -NaN"),
            ("inf", "v(sout) = inf"),
            ("neg_inf", "v(sout) = -inf"),
            ("failed", "v(sout) = failed"),
            ("empty_val", "v(sout) = "),
            ("trailing_tokens", "v(sout) = 1.361047 extra"),
        ]
        for label, trip_line in cases:
            with self.subTest(case=label), tempfile.TemporaryDirectory() as tmp:
                root = pathlib.Path(tmp)
                cal_dir, corners = root / "cal", root / "corners"
                before = _seed_corners(corners)
                nz, ac, sw = _make_cal_logs(trip_line=trip_line)
                _write_unit(cal_dir, "cal_noise", nz)
                _write_unit(cal_dir, "cal_ac", ac)
                _write_unit(cal_dir, "cal_dcsweep", sw)

                proc = _run_extract("cal", cal_dir, corners)
                self.assertEqual(proc.returncode, 1, f"{label}: stderr={proc.stderr!r}")
                self.assertIn(
                    "extract.py: could not parse the trip point v(sout) from cal_noise stdout",
                    proc.stderr,
                )
                self.assertNotIn("Traceback", proc.stderr)
                self.assertNotIn("ValueError", proc.stderr)
                self.assertEqual(proc.stdout, "")
                self.assertEqual(_snapshot_dir(corners), before)

    def test_zero_volt_trip_point_is_accepted_and_not_rendered_na(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            cal_dir, corners = root / "cal", root / "corners"
            nz, ac, sw = _make_cal_logs(trip_line="v(sout) = 0.0")
            _write_unit(cal_dir, "cal_noise", nz)
            _write_unit(cal_dir, "cal_ac", ac)
            _write_unit(cal_dir, "cal_dcsweep", sw)

            proc = _run_extract("cal", cal_dir, corners)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            with open(corners / "calibration_fit.csv") as f:
                row = next(csv.DictReader(f))
            self.assertEqual(row["trip_v"], "0.000000e+00")

    def test_other_cal_parse_failures_preserve_existing_csvs(self):
        bad_inputs = [
            ("short_table", dict(n_freq=10)),
            ("bad_dev_nan", dict(extra_dev_line="onoise_total_n.xs1.xmp.nsg13_hv_pmos_idid = nan")),
            ("bad_dev_failed", dict(extra_dev_line="onoise_total_n.xs1.xmp.nsg13_hv_pmos_idid = failed")),
            ("bad_table_nan", dict(bad_table_row="5\t1.0e+06\tnan")),
            ("bad_table_str", dict(bad_table_row="5\t1.0e+06\tfailed")),
        ]
        for label, kw in bad_inputs:
            with self.subTest(case=label), tempfile.TemporaryDirectory() as tmp:
                root = pathlib.Path(tmp)
                cal_dir, corners = root / "cal", root / "corners"
                before = _seed_corners(corners)
                nz, ac, sw = _make_cal_logs(**kw)
                _write_unit(cal_dir, "cal_noise", nz)
                _write_unit(cal_dir, "cal_ac", ac)
                _write_unit(cal_dir, "cal_dcsweep", sw)

                proc = _run_extract("cal", cal_dir, corners)
                self.assertEqual(proc.returncode, 1, f"{label}: stderr={proc.stderr!r}")
                self.assertIn("extract.py:", proc.stderr)
                self.assertNotIn("Traceback", proc.stderr)
                self.assertEqual(proc.stdout, "")
                self.assertEqual(_snapshot_dir(corners), before)

    def test_repeated_device_names_are_all_preserved(self):
        dup = "onoise_total_n.xs1.xmn.nsg13_hv_nmos_flicker"
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            cal_dir, corners = root / "cal", root / "corners"
            nz, ac, sw = _make_cal_logs(extra_dev_line=f"{dup} = 4.000000e-04")
            _write_unit(cal_dir, "cal_noise", nz)
            _write_unit(cal_dir, "cal_ac", ac)
            _write_unit(cal_dir, "cal_dcsweep", sw)
            proc = _run_extract("cal", cal_dir, corners)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            with open(corners / "calibration_devices.csv") as f:
                rows = list(csv.DictReader(f))
            flick = [r["onoise_total_v"] for r in rows
                     if r["name"] == dup[len("onoise_total_"):]]
            self.assertEqual(flick, ["3.000000e-04", "4.000000e-04"])
            self.assertEqual(len(rows), 5)
            with open(corners / "calibration_fit.csv") as f:
                fit = next(csv.DictReader(f))
            self.assertEqual(fit["stage_flicker_rms_v"], f"{math.hypot(3e-4, 4e-4):.6e}")
            expected_sub = math.sqrt(1.8e-3 ** 2 + 3.0e-4 ** 2 + 4.0e-4 ** 2 + 5.0e-4 ** 2)
            self.assertEqual(fit["onoise_subcomponent_quadrature_v"], f"{expected_sub:.6e}")

    def test_malformed_noise_evidence_fails_closed_and_preserves_csvs(self):
        idid = "onoise_total_n.xs1.xmn.nsg13_hv_nmos_idid = 1.800000e-03"
        total = "onoise_total = 2.885483e-03"
        dump = [l for l in _make_cal_logs()[0].splitlines()
                if l.startswith("onoise_total_")]
        cases = [
            ("dev_empty_value", lambda t: t.replace(idid, "onoise_total_n.xs1.xmn.nsg13_hv_nmos_idid = ")),
            ("dev_extra_token", lambda t: t.replace(idid, idid + " extra")),
            ("dev_dump_missing", lambda t: "\n".join(
                l for l in t.splitlines() if l not in dump) + "\n"),
            ("total_failed", lambda t: t.replace(total, "onoise_total = failed")),
            ("total_nan", lambda t: t.replace(total, "onoise_total = nan")),
            ("total_missing", lambda t: t.replace(total + "\n", "")),
        ]
        for label, mutate in cases:
            with self.subTest(case=label), tempfile.TemporaryDirectory() as tmp:
                root = pathlib.Path(tmp)
                cal_dir, corners = root / "cal", root / "corners"
                before = _seed_corners(corners)
                nz, ac, sw = _make_cal_logs()
                mutated = mutate(nz)
                self.assertNotEqual(mutated, nz)
                _write_unit(cal_dir, "cal_noise", mutated)
                _write_unit(cal_dir, "cal_ac", ac)
                _write_unit(cal_dir, "cal_dcsweep", sw)
                proc = _run_extract("cal", cal_dir, corners)
                self.assertEqual(proc.returncode, 1, f"{label}: stderr={proc.stderr!r}")
                self.assertIn("extract.py:", proc.stderr)
                self.assertNotIn("Traceback", proc.stderr)
                self.assertEqual(proc.stdout, "")
                self.assertEqual(_snapshot_dir(corners), before)

    def test_noise_ac_join_loss_fails_closed_and_preserves_csvs(self):
        def drop_ac_row(ac):
            lines = ac.splitlines()
            del lines[11]  # one .ac frequency absent (line 0 is the header)
            return "\n".join(lines) + "\n"

        def zero_ac_row(ac):
            lines = ac.splitlines()
            f = lines[11].split("\t")[1]
            lines[11] = f"10\t{f}\t0.000000000000000e+00,\t0.000000000000000e+00"
            return "\n".join(lines) + "\n"

        for label, mutate in (("ac_absent", drop_ac_row), ("ac_zero", zero_ac_row)):
            with self.subTest(case=label), tempfile.TemporaryDirectory() as tmp:
                root = pathlib.Path(tmp)
                cal_dir, corners = root / "cal", root / "corners"
                before = _seed_corners(corners)
                nz, ac, sw = _make_cal_logs()
                mutated = mutate(ac)
                self.assertNotEqual(mutated, ac)
                _write_unit(cal_dir, "cal_noise", nz)
                _write_unit(cal_dir, "cal_ac", mutated)
                _write_unit(cal_dir, "cal_dcsweep", sw)
                proc = _run_extract("cal", cal_dir, corners)
                self.assertEqual(proc.returncode, 1, f"{label}: stderr={proc.stderr!r}")
                self.assertIn("1 of 121 .noise frequencies", proc.stderr)
                self.assertNotIn("Traceback", proc.stderr)
                self.assertEqual(proc.stdout, "")
                self.assertEqual(_snapshot_dir(corners), before)

    def test_extra_ac_rows_are_allowed(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            cal_dir, corners = root / "cal", root / "corners"
            nz, ac, sw = _make_cal_logs()
            ac += "121\t1.000000000000000e+12\t5.0e+02,\t0.0e+00\n"
            _write_unit(cal_dir, "cal_noise", nz)
            _write_unit(cal_dir, "cal_ac", ac)
            _write_unit(cal_dir, "cal_dcsweep", sw)
            proc = _run_extract("cal", cal_dir, corners)
            self.assertEqual(proc.returncode, 0, proc.stderr)

    def test_bias_rejects_nonfinite_and_malformed_readings_without_writing(self):
        for label, line in [
            ("missing", "v(vbp) = 1.77\n"),
            ("nan", "v(vbp) = nan\nv(vbn) = 1.34\n"),
            ("inf", "v(vbp) = 1.77\nv(vbn) = inf\n"),
            ("failed", "v(vbp) = failed\nv(vbn) = 1.34\n"),
        ]:
            with self.subTest(case=label), tempfile.TemporaryDirectory() as tmp:
                root = pathlib.Path(tmp)
                bias_dir, corners = root / "bias", root / "corners"
                before = _seed_corners(corners)
                _write_unit(bias_dir, "bias_op", line)

                proc = _run_extract("bias", bias_dir, corners)
                self.assertEqual(proc.returncode, 1)
                self.assertIn("extract.py: could not parse v(vbp)/v(vbn)", proc.stderr)
                self.assertNotIn("Traceback", proc.stderr)
                self.assertEqual(proc.stdout, "")
                self.assertEqual(_snapshot_dir(corners), before)

    def test_crossings_rejects_failed_and_nonfinite_meas_tokens(self):
        lines = [f"tc{k} = {k * 1.5e-9:.12e}" for k in range(ex.FIRST, ex.LAST + 1)]
        lines[0] = f"tc{ex.FIRST} = failed"
        with self.assertRaises(SystemExit) as ctx:
            ex.crossings("\n".join(lines), "ring_s42_t10p")
        self.assertIn("1 crossings missing", str(ctx.exception))

        lines[0] = f"tc{ex.FIRST} = nan"
        with self.assertRaises(SystemExit) as ctx2:
            ex.crossings("\n".join(lines), "ring_s42_t10p")
        self.assertIn("1 crossings missing", str(ctx2.exception))

    def test_main_missing_calpsd_preserves_existing_csvs(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            main_dir, corners = root / "main", root / "corners"
            before = _seed_corners(corners)
            (corners / "calibration_noise.csv").write_text(
                "f_hz,onoise_v_rthz,z_out_ohm,si_eff_a_rthz\n"
                "1.000000e+08,3.400000e-09,1.000000e+03,3.400000e-12\n"
            )
            (corners / "period_jitter.csv").write_bytes(b"SENTINEL_JITTER\n")
            (corners / "crossing_digest.csv").write_bytes(b"SENTINEL_DIGEST\n")
            before = _snapshot_dir(corners)

            meta = {
                "units": {
                    "ring_s42_t10p": {
                        "seed": 42, "sigma_a": "7.68923e-07",
                        "ts_s": "1e-11", "tran_step_s": "10p",
                    },
                    "cal_tran_s42": {
                        "seed": 42, "sigma_a": "7.68923e-07",
                        "ts_s": "1e-11", "tran_step_s": "5p",
                    },
                }
            }
            main_dir.mkdir(parents=True, exist_ok=True)
            (main_dir / "decks_meta.json").write_text(__import__("json").dumps(meta))
            tc_lines = "\n".join(
                f"tc{k} = {k * 1.5e-9:.12e}" for k in range(ex.FIRST, ex.LAST + 1)
            )
            _write_unit(main_dir, "ring_s42_t10p", tc_lines + "\n")
            # Deliberately omit main_dir/out/cal_tran_s42/calpsd.txt

            proc = _run_extract("main", main_dir, corners)
            self.assertEqual(proc.returncode, 1)
            self.assertIn("missing wrdata output", proc.stderr)
            self.assertEqual(_snapshot_dir(corners), before)


def _fleet_unit(outdir, uid, text, status="pass"):
    p = pathlib.Path(outdir) / uid
    p.mkdir(parents=True, exist_ok=True)
    (p / "stdout.bin").write_text(text)
    return {"id": uid, "status": status, "stdout": f"{uid}/stdout.bin"}


def _member(uid, times, seed, status="pass"):
    return {
        "corners": [{"corner_id": "c0", "status": status,
                     "measurements": [{"name": "t_clk",
                                       "crossings": {"times": times}}]}],
        "environment": {"netlist": {"name": f"{uid}.cir"},
                        "transient_noise": {"seed": seed}},
    }


def _units_csv(path, rows):
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=[
            "unit_id", "kind", "seed", "ripple_hz", "sigma_a", "bundle",
            "band_code", "vctrl_v", "mos", "res", "temp_c", "netlist_sha256"])
        w.writeheader()
        for r in rows:
            w.writerow(r)


def _grid_fixture(ripple_crossings=800, pvt_crossings=1100):
    """(pvt_member, ripple_members, units.csv rows): one pvt unit plus the
    6 ripple units -- the two kinds run_pvt.sh submits as separate sets."""
    def row(uid, kind, ripple_hz):
        return {"unit_id": uid, "kind": kind, "seed": "42", "sigma_a": "1",
                "bundle": "typ", "band_code": "00", "vctrl_v": "1.5",
                "mos": "mos_tt", "res": "res_typ", "temp_c": "27",
                "ripple_hz": ripple_hz}
    pvt_uid = "pvt_typ_b00_v1p5"

    def times(n):
        return [k * 1.5e-9 for k in range(n)]
    return (_member(pvt_uid, times(pvt_crossings), 42),
            [_member(u, times(ripple_crossings), 42) for u in RIPPLE_UNITS],
            [row(pvt_uid, "pvt", "")] +
            [row(u, "ripple", "0" if "base" in u else "1e+06")
             for u in RIPPLE_UNITS])


class ExtractCalsetTests(unittest.TestCase):
    SIGMA = math.sqrt((3.4e-9 / 1e3) ** 2 / (2 * 1e-11))   # the flat fixture

    def _run(self, tmp, points, ref_sigma=None, ref_bias=("1.771692e+00",
                                                          "1.341321e+00"),
             nz_text=None, ac_text=None):
        root = pathlib.Path(tmp)
        outdir, gen, corners = root / "out", root / "gen", root / "corners"
        outdir.mkdir(parents=True, exist_ok=True)
        corners.mkdir(parents=True, exist_ok=True)
        nz, ac, _ = _make_cal_logs()
        table = nz.split("\n", 2)[2] if nz_text is None else nz_text
        nz = "v(sout) = 1.361047e+00\nv(sin1) = 1.361047e+00\n" + table
        ac = ac if ac_text is None else ac_text
        bias = "v(vbp) = 1.771691809e+00\nv(vbn) = 1.341320542e+00\n"
        units, meta_points = [], {}
        for pid, bundle, band, vc in points:
            meta_points[pid] = {"bundle": bundle, "band_code": band,
                                "vctrl_v": vc, "mos": "mos_tt", "res": "res_typ",
                                "temp_c": 27,
                                "units": [f"{pid}__bias", f"{pid}__noise",
                                          f"{pid}__ac"]}
            units += [_fleet_unit(outdir, f"{pid}__bias", bias),
                      _fleet_unit(outdir, f"{pid}__noise", nz),
                      _fleet_unit(outdir, f"{pid}__ac", ac)]
        (gen / ".." ).mkdir(parents=True, exist_ok=True)
        (root / "cal_meta.json").write_text(json.dumps(
            {"phase": "cal", "points": meta_points}))
        report = root / "cal.report.json"
        report.write_text(json.dumps({"units": units}))
        with open(corners / "calibration_fit.csv", "w") as f:
            f.write("fit_band_lo_hz,fit_band_hi_hz,n_band_pts,si_a2_per_hz,"
                    "si_min_a2_per_hz,si_max_a2_per_hz,ts_s,sigma_a,trip_v,"
                    "ss_gain_v_per_v,onoise_total_v,"
                    "onoise_subcomponent_quadrature_v,stage_flicker_rms_v,"
                    "stage_channel_thermal_rms_v\n")
            f.write(f"1e8,1e10,40,1e-23,1e-23,1e-23,1e-11,"
                    f"{ref_sigma or self.SIGMA:.5e},1.361047e+00,15.6075,"
                    f"2.885483e-03,2.885320e-03,3.282752e-04,2.726355e-03\n")
        with open(corners / "calibration_bias.csv", "w") as f:
            f.write("unit,corner_mos,corner_res,temp_c,vctrl_v,band_code,"
                    "vbp_v,vbn_v\n")
            f.write(f"bias_op,mos_tt,res_typ,27,1.5,00,{ref_bias[0]},"
                    f"{ref_bias[1]}\n")
        return _run_extract("calset", outdir, report, corners), corners

    def test_full_pass_writes_pvt_csvs_and_passes_reference_check(self):
        with tempfile.TemporaryDirectory() as tmp:
            proc, corners = self._run(
                tmp, [("typ_b00_v1p5", "typ", "00", "1.5")])
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertIn("reference sigma delta", proc.stdout)
            with open(corners / "calibration_pvt.csv") as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]["sigma_a"], f"{self.SIGMA:.5e}")
            self.assertEqual(rows[0]["trip_v"], "1.361047e+00")
            for name in ("calibration_bias_pvt.csv", "campaign_sigma.csv"):
                self.assertTrue((corners / name).is_file())

    def test_reference_sigma_drift_fails_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            proc, corners = self._run(
                tmp, [("typ_b00_v1p5", "typ", "00", "1.5")],
                ref_sigma=self.SIGMA * 1.5)
            self.assertEqual(proc.returncode, 1)
            self.assertIn("stop-and-report", proc.stderr)
            self.assertFalse((corners / "calibration_pvt.csv").exists())

    def test_failing_deck_fails_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            outdir = root / "out"
            outdir.mkdir()
            (root / "cal_meta.json").write_text(json.dumps(
                {"points": {"typ_b00_v1p5": {"bundle": "typ", "band_code": "00",
                                             "vctrl_v": "1.5", "mos": "mos_tt",
                                             "res": "res_typ", "temp_c": 27,
                                             "units": ["typ_b00_v1p5__bias"]}}}))
            (outdir / "typ_b00_v1p5__bias").mkdir()
            report = root / "r.json"
            report.write_text(json.dumps({"units": [
                {"id": "typ_b00_v1p5__bias", "status": "error",
                 "stdout": "typ_b00_v1p5__bias/stdout.bin"}]}))
            proc = _run_extract("calset", outdir, report, root / "corners")
            self.assertEqual(proc.returncode, 1)
            self.assertIn("status 'error'", proc.stderr)

    def test_calset_fit_refusals_carry_the_point_prefix(self):
        # the .noise/.ac fit is shared with `cal` (which refuses bare);
        # calset's copy must name the operating point in every refusal
        _, ac, _ = _make_cal_logs()
        short_nz, _, _ = _make_cal_logs(n_freq=10)
        cases = [
            ("short_tables", short_nz.split("\n", 2)[2], ac,
             "extract.py: calset: typ_b00_v1p5: short tables (noise 10, ac 121)"),
            ("ac_join_loss", None, _drop_ac_row(ac, 10),
             "extract.py: calset: typ_b00_v1p5: 1 of 121 .noise frequencies "
             "have no finite non-zero .ac |Z_out| (first: "),
            ("no_in_band", _out_of_band_noise_table(2e10, 1e12),
             _out_of_band_ac_table(2e10, 1e12),
             "extract.py: calset: typ_b00_v1p5: no in-band (100 MHz..10 GHz) "
             "noise/ac points"),
        ]
        for label, nz_text, ac_text, msg in cases:
            with self.subTest(case=label), tempfile.TemporaryDirectory() as tmp:
                proc, corners = self._run(
                    tmp, [("typ_b00_v1p5", "typ", "00", "1.5")],
                    nz_text=nz_text, ac_text=ac_text)
                self.assertEqual(proc.returncode, 1, f"{label}: stderr={proc.stderr!r}")
                self.assertIn(msg, proc.stderr)
                self.assertNotIn("Traceback", proc.stderr)
                self.assertEqual(proc.stdout, "")
                for name in ("calibration_pvt.csv", "calibration_bias_pvt.csv",
                             "campaign_sigma.csv"):
                    self.assertFalse((corners / name).exists(), label)

    def test_calset_bias_only_pass_writes_the_bias_csv(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            outdir, corners = root / "out", root / "corners"
            outdir.mkdir()
            (root / "cal_meta.json").write_text(json.dumps({"points": {
                "typ_b00_v1p5": {"bundle": "typ", "band_code": "00",
                                 "vctrl_v": "1.5", "mos": "mos_tt",
                                 "res": "res_typ", "temp_c": 27,
                                 "units": ["typ_b00_v1p5__bias"]},
                "fast_b11_v2p1": {"bundle": "fast", "band_code": "11",
                                  "vctrl_v": "2.1", "mos": "mos_ff",
                                  "res": "res_bcs", "temp_c": -40,
                                  "units": ["fast_b11_v2p1__bias"]}}}))
            report = root / "r.json"
            report.write_text(json.dumps({"units": [
                {"id": "typ_b00_v1p5__bias", "status": "pass",
                 "stdout": "v(vbp) = 1.771691809e+00\nv(vbn) = 1.341320542e+00\n"},
                {"id": "fast_b11_v2p1__bias", "status": "pass",
                 "stdout": "v(vbp) = 1.460435666e+00\nv(vbn) = 1.528789036e+00\n"}]}))
            proc = _run_extract("calset", outdir, report, corners)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertIn("bias-only pass, 2 rows", proc.stdout)
            # corners/ did not exist: the shared writer creates it; rows in
            # sorted point order (calset iterates sorted(meta["points"]))
            with open(corners / "calibration_bias_pvt.csv", newline="") as f:
                rows = list(csv.reader(f))
            self.assertEqual(rows, [
                ["point_id", "bundle", "band_code", "vctrl_v", "mos_corner",
                 "res_corner", "temp_c", "vbp_v", "vbn_v"],
                ["fast_b11_v2p1", "fast", "11", "2.1", "mos_ff", "res_bcs", "-40",
                 "1.460435666e+00", "1.528789036e+00"],
                ["typ_b00_v1p5", "typ", "00", "1.5", "mos_tt", "res_typ", "27",
                 "1.771691809e+00", "1.341320542e+00"]])
            self.assertFalse((corners / "calibration_pvt.csv").exists())


class ExtractCampaignTests(unittest.TestCase):
    def _times(self, periods):
        t, out = 0.0, []
        for p in periods:
            out.append(t)
            t += p
        return out

    def test_campaign_pass_writes_csv(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            periods = [1.5e-9 + (0.02e-12 if k % 2 else -0.01e-12)
                       for k in range(1100)]
            report = root / "r.json"
            report.write_text(json.dumps(
                _member("pvt_typ_b00_v1p5", self._times(periods), 42)))
            units = root / "units.csv"
            _units_csv(units, [{"unit_id": "pvt_typ_b00_v1p5", "kind": "pvt",
                                "seed": "42", "sigma_a": "7.68923e-07",
                                "bundle": "typ", "band_code": "00",
                                "vctrl_v": "1.5", "mos": "mos_tt",
                                "res": "res_typ", "temp_c": "27",
                                "ripple_hz": ""}])
            corners = root / "corners"
            proc = _run_extract("campaign", units, report, corners)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            with open(corners / "pvt_jitter.csv") as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]["seed"], "42")
            self.assertEqual(rows[0]["n_periods"], "1000")
            self.assertAlmostEqual(float(rows[0]["mean_period_s"]),
                                   sum(periods[50:1050]) / 1000, delta=1e-18)

    def test_campaign_identifies_a_member_by_netlist_content_hash(self):
        # klt reports carry no environment.netlist.name; the unit is the
        # <uid>.cir beside units.csv whose bytes hash to the report's
        # environment.netlist_sha256.  An unknown hash is still refused.
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            (root / "pvt_typ_b00_v1p5").mkdir()
            cir = root / "pvt_typ_b00_v1p5" / "pvt_typ_b00_v1p5.cir"
            cir.write_text("* the unit's netlist\n")
            units = root / "units.csv"
            _units_csv(units, [{"unit_id": "pvt_typ_b00_v1p5", "kind": "pvt",
                                "seed": "42", "sigma_a": "1", "bundle": "typ",
                                "band_code": "00", "vctrl_v": "1.5",
                                "mos": "mos_tt", "res": "res_typ",
                                "temp_c": "27", "ripple_hz": ""}])
            m = _member("pvt_typ_b00_v1p5", self._times([1.5e-9] * 1100), 42)
            m["environment"]["netlist"] = None
            m["environment"]["netlist_sha256"] = hashlib.sha256(
                cir.read_bytes()).hexdigest()
            report = root / "r.json"
            report.write_text(json.dumps(m))
            proc = _run_extract("campaign", units, report, root / "corners")
            self.assertEqual(proc.returncode, 0, proc.stderr)
            with open(root / "corners" / "pvt_jitter.csv") as f:
                self.assertEqual([r["unit"] for r in csv.DictReader(f)],
                                 ["pvt_typ_b00_v1p5"])
            m["environment"]["netlist_sha256"] = "0" * 64
            report.write_text(json.dumps(m))
            proc = _run_extract("campaign", units, report, root / "corners2")
            self.assertEqual(proc.returncode, 1)
            self.assertIn("matches no unique campaign unit", proc.stderr)

    def test_campaign_missing_seed_echo_fails_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            m = _member("pvt_typ_b00_v1p5", self._times([1.5e-9] * 1100), 42)
            m["environment"]["transient_noise"] = {}
            report = root / "r.json"
            report.write_text(json.dumps(m))
            units = root / "units.csv"
            _units_csv(units, [{"unit_id": "pvt_typ_b00_v1p5", "kind": "pvt",
                                "seed": "42", "sigma_a": "1", "bundle": "typ",
                                "band_code": "00", "vctrl_v": "1.5",
                                "mos": "mos_tt", "res": "res_typ",
                                "temp_c": "27", "ripple_hz": ""}])
            proc = _run_extract("campaign", units, report, root / "corners")
            self.assertEqual(proc.returncode, 1)
            self.assertIn("no environment.transient_noise.seed", proc.stderr)

    def test_campaign_seed_mismatch_and_short_series_fail_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            report = root / "r.json"
            report.write_text(json.dumps(
                _member("pvt_typ_b00_v1p5", self._times([1.5e-9] * 1100), 43)))
            units = root / "units.csv"
            _units_csv(units, [{"unit_id": "pvt_typ_b00_v1p5", "kind": "pvt",
                                "seed": "42", "sigma_a": "1", "bundle": "typ",
                                "band_code": "00", "vctrl_v": "1.5",
                                "mos": "mos_tt", "res": "res_typ",
                                "temp_c": "27", "ripple_hz": ""}])
            proc = _run_extract("campaign", units, report, root / "corners")
            self.assertEqual(proc.returncode, 1)
            self.assertIn("seed mismatch", proc.stderr)
            report.write_text(json.dumps(
                _member("pvt_typ_b00_v1p5", self._times([1.5e-9] * 100), 42)))
            proc = _run_extract("campaign", units, report, root / "corners")
            self.assertEqual(proc.returncode, 1)
            self.assertIn("crossings <", proc.stderr)

    def test_campaign_unknown_or_duplicate_member_fails_closed(self):
        uid = "pvt_typ_b00_v1p5"
        times = self._times([1.5e-9] * 1100)
        for label, members, netlist in (
                ("unknown", [_member("pvt_typ_b11_v2p1", times, 42)], "'pvt_typ_b11_v2p1.cir'"),
                ("duplicate", [_member(uid, times, 42), _member(uid, times, 42)], f"'{uid}.cir'"),
                ("no_netlist_name", [{"corners": []}], "None")):
            with self.subTest(case=label), tempfile.TemporaryDirectory() as tmp:
                root = pathlib.Path(tmp)
                report = root / "r.json"
                report.write_text(json.dumps({"requests": members}))
                units = root / "units.csv"
                _units_csv(units, [{"unit_id": uid, "kind": "pvt",
                                    "seed": "42", "sigma_a": "1", "bundle": "typ",
                                    "band_code": "00", "vctrl_v": "1.5",
                                    "mos": "mos_tt", "res": "res_typ",
                                    "temp_c": "27", "ripple_hz": ""}])
                proc = _run_extract("campaign", units, report, root / "corners")
                self.assertEqual(proc.returncode, 1)
                self.assertIn(f"extract.py: campaign: member netlist {netlist} "
                              f"({report}#requests[", proc.stderr)
                self.assertIn("matches no unique campaign unit", proc.stderr)
                self.assertFalse((root / "corners" / "pvt_jitter.csv").exists())

    def test_campaign_takes_ripple_units_too(self):
        # the grid report carries the row-12 ripple units beside the pvt
        # ones (run_pvt.sh step 4); the campaign reducer records every
        # seeded member, whatever its units.csv kind
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            times = self._times([1.5e-9] * 1100)
            report = root / "r.json"
            report.write_text(json.dumps({"requests": [
                _member("probe", times, 42), _member("ripbase_s42", times, 42)]}))
            units = root / "units.csv"
            _units_csv(units, [
                {"unit_id": "probe", "kind": "pvt", "seed": "42",
                 "sigma_a": "1", "bundle": "typ", "band_code": "00",
                 "vctrl_v": "1.5", "mos": "mos_tt", "res": "res_typ",
                 "temp_c": "27", "ripple_hz": ""},
                {"unit_id": "ripbase_s42", "kind": "ripple", "seed": "42",
                 "sigma_a": "1", "bundle": "typ", "band_code": "00",
                 "vctrl_v": "1.5", "mos": "mos_tt", "res": "res_typ",
                 "temp_c": "27", "ripple_hz": "0"}])
            proc = _run_extract("campaign", units, report, root / "corners")
            self.assertEqual(proc.returncode, 0, proc.stderr)
            with open(root / "corners" / "pvt_jitter.csv") as f:
                self.assertEqual([r["unit"] for r in csv.DictReader(f)],
                                 ["probe", "ripbase_s42"])


class ExtractRippleTests(unittest.TestCase):
    def test_ripple_separates_deterministic_from_random(self):
        import random
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            rng = random.Random(7)
            n = 800
            p0, amp1, amp100 = 1.533e-9, 2.0e-12, 0.5e-12
            noise = [rng.gauss(0, 0.4e-12) for _ in range(n)]
            mod1 = [amp1 * math.sin(2 * math.pi * k / 650) for k in range(n)]
            mod100 = [amp100 * math.sin(2 * math.pi * k / 6.5) for k in range(n)]
            series = {
                "ripbase_s42": [p0 + x for x in noise],
                "ripbase_off_s42": [p0] * n,
                "rip_f1M_s42": [p0 + x + m for x, m in zip(noise, mod1)],
                "rip_f1M_off_s42": [p0 + m for m in mod1],
                "rip_f100M_s42": [p0 + x + m for x, m in zip(noise, mod100)],
                "rip_f100M_off_s42": [p0 + m for m in mod100],
            }
            members = []
            rows = []
            for uid, per in series.items():
                t, out = 0.0, []
                for p in per:
                    out.append(t)
                    t += p
                members.append(_member(uid, out, 42))
                rows.append({"unit_id": uid, "kind": "ripple", "seed": "42",
                             "sigma_a": "7.68923e-07", "bundle": "typ",
                             "band_code": "00", "vctrl_v": "1.5",
                             "mos": "mos_tt", "res": "res_typ",
                             "temp_c": "27",
                             "ripple_hz": "0" if "base" in uid else "1e+06"})
            report = root / "r.json"
            report.write_text(json.dumps({"requests": members}))
            units = root / "units.csv"
            _units_csv(units, rows)
            corners = root / "corners"
            proc = _run_extract("ripple", units, report, corners)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            with open(corners / "ripple.csv") as f:
                got = {r["unit"]: r for r in csv.DictReader(f)}
            # deterministic modulation pp: 2x amplitude for a sine, for both
            # the seed-matched (noise-on) and noise-off differences
            self.assertAlmostEqual(float(got["rip_f1M_s42"]["det_mod_pp_s"]),
                                   2 * amp1, delta=1e-15)
            self.assertAlmostEqual(float(got["rip_f1M_off_s42"]["det_mod_pp_s"]),
                                   2 * amp1, delta=1e-15)
            self.assertAlmostEqual(float(got["rip_f100M_s42"]["det_mod_pp_s"]),
                                   2 * amp100, delta=0.05e-12)
            self.assertAlmostEqual(float(got["rip_f100M_off_s42"]["det_mod_pp_s"]),
                                   2 * amp100, delta=0.05e-12)
            # random jitter with the modulation removed: the injected noise
            self.assertAlmostEqual(float(got["rip_f1M_s42"]["resid_rms_s"]),
                                   0.4e-12, delta=0.05e-12)

    def test_ripple_resid_tracks_ripple_on_unit(self):
        # the ripple-on unit carries extra random jitter the baseline lacks;
        # resid_rms_s must follow it (it was the baseline's rms, identically)
        import random
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            rng = random.Random(11)
            n, p0, extra = 800, 1.533e-9, 5.0e-12
            noise = [rng.gauss(0, 0.4e-12) for _ in range(n)]
            more = [rng.gauss(0, extra) for _ in range(n)]
            mod = [2.0e-12 * math.sin(2 * math.pi * k / 650) for k in range(n)]
            series = {"ripbase_s42": [p0 + x for x in noise],
                      "ripbase_off_s42": [p0] * n,
                      "rip_f1M_s42": [p0 + x + e + m
                                      for x, e, m in zip(noise, more, mod)],
                      "rip_f1M_off_s42": [p0 + m for m in mod],
                      "rip_f100M_s42": [p0 + x for x in noise],
                      "rip_f100M_off_s42": [p0] * n}
            members, rows = [], []
            for uid, per in series.items():
                t, out = 0.0, []
                for p in per:
                    out.append(t)
                    t += p
                members.append(_member(uid, out, 42))
                rows.append({"unit_id": uid, "kind": "ripple", "seed": "42",
                             "sigma_a": "7.68923e-07", "bundle": "typ",
                             "band_code": "00", "vctrl_v": "1.5",
                             "mos": "mos_tt", "res": "res_typ",
                             "temp_c": "27",
                             "ripple_hz": "0" if "base" in uid else "1e+06"})
            report = root / "r.json"
            report.write_text(json.dumps({"requests": members}))
            units = root / "units.csv"
            _units_csv(units, rows)
            proc = _run_extract("ripple", units, report, root / "corners")
            self.assertEqual(proc.returncode, 0, proc.stderr)
            with open(root / "corners" / "ripple.csv") as f:
                got = {r["unit"]: r for r in csv.DictReader(f)}
            resid = float(got["rip_f1M_s42"]["resid_rms_s"])
            self.assertGreater(resid, 0.8 * extra)
            self.assertGreater(resid, 5 * float(
                got["ripbase_s42"]["rms_jitter_s"]))

    def test_ripple_short_run_fails_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            uid = "ripbase_s42"
            report = root / "r.json"
            report.write_text(json.dumps({"requests": [_member(
                uid, [k * 1.5e-9 for k in range(300)], 42)]}))
            units = root / "units.csv"
            _units_csv(units, [{"unit_id": uid, "kind": "ripple", "seed": "42",
                                "sigma_a": "1", "bundle": "typ",
                                "band_code": "00", "vctrl_v": "1.5",
                                "mos": "mos_tt", "res": "res_typ",
                                "temp_c": "27", "ripple_hz": "0"}])
            proc = _run_extract("ripple", units, report, root / "corners")
            self.assertEqual(proc.returncode, 1)
            self.assertIn("crossings <", proc.stderr)

    def test_ripple_missing_unit_fails_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            report = root / "r.json"
            report.write_text(json.dumps({"requests": []}))
            units = root / "units.csv"
            _units_csv(units, [{"unit_id": "ripbase_s42", "kind": "ripple",
                                "seed": "42", "sigma_a": "1", "bundle": "typ",
                                "band_code": "00", "vctrl_v": "1.5",
                                "mos": "mos_tt", "res": "res_typ",
                                "temp_c": "27", "ripple_hz": "0"}])
            proc = _run_extract("ripple", units, report, root / "corners")
            self.assertEqual(proc.returncode, 1)
            self.assertIn("missing units", proc.stderr)

    def test_ripple_refuses_pvt_member_in_mixed_report_first_or_stray(self):
        pvt, ripple, rows = _grid_fixture()
        for mixed in ([pvt] + ripple, ripple + [pvt]):
            with tempfile.TemporaryDirectory() as tmp:
                root = pathlib.Path(tmp)
                report = root / "r.json"
                report.write_text(json.dumps({"requests": mixed}))
                units = root / "units.csv"
                _units_csv(units, rows)
                proc = _run_extract("ripple", units, report, root / "corners")
                self.assertEqual(proc.returncode, 1)
                self.assertIn("matches no unique ripple unit", proc.stderr)
                self.assertFalse((root / "corners" / "ripple.csv").exists())

    def test_split_reports_ripple_succeeds_and_pvt_jitter_has_no_ripple_rows(self):
        pvt, ripple, rows = _grid_fixture()
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            (root / "pvt.json").write_text(json.dumps({"requests": [pvt]}))
            (root / "ripple.json").write_text(json.dumps({"requests": ripple}))
            units = root / "units.csv"
            _units_csv(units, rows)
            corners = root / "corners"
            proc = _run_extract("campaign", units, root / "pvt.json", corners)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            with open(corners / "pvt_jitter.csv") as f:
                self.assertEqual([r["unit"] for r in csv.DictReader(f)],
                                 ["pvt_typ_b00_v1p5"])
            proc = _run_extract("ripple", units, root / "ripple.json", corners)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            with open(corners / "ripple.csv") as f:
                self.assertEqual({r["unit"] for r in csv.DictReader(f)},
                                 set(RIPPLE_UNITS))

    def test_batch_set_envelope_members_naming_their_own_report_are_followed(self):
        # klt 0.10.x --batch-set envelopes carry no inline report: each
        # member names its own report.json (relative to the envelope's
        # directory) and a refused member (status error) names none
        pvt, ripple, rows = _grid_fixture()
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            reports = root / "members"
            reports.mkdir()
            (reports / "pvt_typ_b00_v1p5.json").write_text(json.dumps(pvt))
            pvt_members = [{"index": 0, "request": "pvt_typ_b00_v1p5/request.json",
                            "status": "pass", "exit_code": 0,
                            "job_id": "klt-sim-000000000001",
                            "report": "members/pvt_typ_b00_v1p5.json"}]
            refused = [{"index": 0, "request": "ripbase_s42/request.json",
                        "status": "error", "exit_code": None, "job_id": None,
                        "report": None, "error": {"code": "not_launched"}}]
            (root / "set_pvt.json").write_text(json.dumps({"requests": pvt_members}))
            (root / "set_rip.json").write_text(json.dumps(
                {"status": "error", "request_count": 1, "refused": 1,
                 "requests": refused}))
            units = root / "units.csv"
            _units_csv(units, rows)
            corners = root / "corners"
            invoking_dir = root / "invoking"
            (invoking_dir / "members").mkdir(parents=True)
            stale_pvt, _, _ = _grid_fixture()
            # Same netlist name and seed, but measurements from another run.
            stale_pvt["corners"][0]["measurements"][0]["crossings"]["times"] = [
                k * 2e-9 for k in range(1100)]
            (invoking_dir / pvt_members[0]["report"]).write_text(json.dumps(stale_pvt))
            # the pvt member is reduced through its named report; the
            # refused ripple member is skipped, not mis-parsed
            proc = _run_extract("campaign", units, root / "set_pvt.json", corners,
                                cwd=invoking_dir)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            with open(corners / "pvt_jitter.csv") as f:
                result, = csv.DictReader(f)
            self.assertEqual(result["unit"], "pvt_typ_b00_v1p5")
            self.assertAlmostEqual(float(result["mean_period_s"]), 1.5e-9, delta=1e-18)
            proc = _run_extract("ripple", units, root / "set_rip.json", corners)
            self.assertEqual(proc.returncode, 1)
            self.assertIn("missing units", proc.stderr)
            self.assertNotIn("Traceback", proc.stderr)
            # once the refused member's report exists and is named, it is
            # followed the same way (absolute path), the rest relative
            (reports / "ripbase_s42.json").write_text(json.dumps(ripple[0]))
            rip_members = [dict(refused[0], status="pass", exit_code=0,
                                report=str(reports / "ripbase_s42.json"),
                                error=None)]
            for i, m in enumerate(ripple[1:]):
                (reports / f"r{i}.json").write_text(json.dumps(m))
                rip_members.append({"index": 1 + i, "status": "pass",
                                    "report": f"members/r{i}.json"})
            (root / "set_rip.json").write_text(json.dumps({"requests": rip_members}))
            proc = _run_extract("ripple", units, root / "set_rip.json", corners)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            with open(corners / "ripple.csv") as f:
                self.assertEqual({r["unit"] for r in csv.DictReader(f)},
                                 set(RIPPLE_UNITS))

    def _one_unit(self, root, uid="ripbase_s42", kind="ripple", seed="42"):
        units = root / "units.csv"
        _units_csv(units, [{"unit_id": uid, "kind": kind, "seed": seed,
                            "sigma_a": "1", "bundle": "typ",
                            "band_code": "00", "vctrl_v": "1.5",
                            "mos": "mos_tt", "res": "res_typ",
                            "temp_c": "27", "ripple_hz": "0"}])
        return units

    def _refuse(self, root, units, members, *needles):
        report = root / "r.json"
        report.write_text(json.dumps({"requests": members}))
        proc = _run_extract("ripple", units, report, root / "corners")
        self.assertEqual(proc.returncode, 1, proc.stderr)
        for needle in needles:
            self.assertIn(needle, proc.stderr)
        self.assertNotIn("Traceback", proc.stderr)
        self.assertEqual(proc.stdout, "")
        self.assertFalse((root / "corners" / "ripple.csv").exists())
        return proc.stderr

    def test_ripple_missing_seed_echo_is_refused_as_unseeded(self):
        # the dedicated unseeded-report refusal, shared with `campaign`
        # (the pre-#586 copy fell through to "seed mismatch: report None")
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            uid = "ripbase_s42"
            units = self._one_unit(root, uid)
            for label, tn in (("no_transient_noise", None),
                              ("empty_transient_noise", {}),
                              ("null_seed", {"seed": None})):
                with self.subTest(case=label):
                    env = {"netlist": {"name": f"{uid}.cir"}}
                    if tn is not None:
                        env["transient_noise"] = tn
                    m = _member(uid, [k * 1.5e-9 for k in range(800)], 42)
                    m["environment"] = env
                    err = self._refuse(root, units, [m],
                                       f"extract.py: ripple: {uid}: report carries no "
                                       "environment.transient_noise.seed -- an unseeded "
                                       "ripple unit is not citable evidence")
                    self.assertNotIn("seed mismatch", err)

    def test_ripple_seed_mismatch_foreign_kind_and_duplicate_fail_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            uid = "ripbase_s42"
            times = [k * 1.5e-9 for k in range(800)]
            units = self._one_unit(root, uid)
            self._refuse(root, units, [_member(uid, times, 43)],
                         f"extract.py: ripple: {uid}: seed mismatch: report 43 vs "
                         "units.csv 42")
            # units.csv row declares a pvt unit: not a ripple member
            units = self._one_unit(root, "pvt_typ_b00_v1p5", kind="pvt")
            self._refuse(root, units, [_member("pvt_typ_b00_v1p5", times, 42)],
                         "extract.py: ripple: member netlist 'pvt_typ_b00_v1p5.cir' "
                         f"({root / 'r.json'}#requests[0]) matches no unique ripple unit")
            units = self._one_unit(root, uid)
            self._refuse(root, units, [_member(uid, times, 42), _member(uid, times, 42)],
                         "extract.py: ripple: member netlist 'ripbase_s42.cir' "
                         f"({root / 'r.json'}#requests[1]) matches no unique ripple unit")


class GenCampaignTests(unittest.TestCase):
    """gen_campaign.py against a synthetic stub PDK (no PDK checkout, no
    klt, no ngspice): the #518 campaign geometry -- 12 seeded PVT units,
    6 row-12 supply-ripple units, the probe byte-shared with
    --local-probe-only -- with no unsubstituted @TOKEN@ in any body."""

    def test_pvt_phase_emits_the_campaign_and_ripple_units(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            pdk = _make_stub_pdk(root / "pdk")
            out = root / "pvt"
            proc = _run_gen("--phase", "pvt", out, "--pinned-pdk", pdk,
                            "--sigma-csv", CORNERS / "campaign_sigma.csv")
            self.assertEqual(proc.returncode, 0, proc.stderr)
            with open(CORNERS / "campaign_sigma.csv") as f:
                sigma = {(r["bundle"], r["band_code"], r["vctrl_v"]): r["sigma_a"]
                         for r in csv.DictReader(f)}
            with open(out / "units.csv", newline="") as f:
                rows = list(csv.DictReader(f))
            self.assertEqual([r["unit_id"] for r in rows], PVT_UNITS + RIPPLE_UNITS)
            self.assertEqual([r["kind"] for r in rows], ["pvt"] * 12 + ["ripple"] * 6)
            self.assertEqual([int(r["seed"]) for r in rows[:12]], list(range(42, 54)))
            self.assertEqual([r["seed"] for r in rows[12:]], ["42"] * 6)
            for r in rows[:12]:
                self.assertEqual(r["sigma_a"], sigma[(r["bundle"], r["band_code"], r["vctrl_v"])])
                self.assertEqual(r["ripple_hz"], "")
            ref = sigma[("typ", "00", "1.5")]
            off = "0.00000e+00"
            expected_ripple = {"ripbase_s42": ("0", ref), "ripbase_off_s42": ("0", off),
                               "rip_f1M_s42": ("1e+06", ref), "rip_f1M_off_s42": ("1e+06", off),
                               "rip_f100M_s42": ("1e+08", ref), "rip_f100M_off_s42": ("1e+08", off)}
            for r in rows[12:]:
                self.assertEqual((r["ripple_hz"], r["sigma_a"]), expected_ripple[r["unit_id"]])
                self.assertEqual((r["bundle"], r["band_code"], r["vctrl_v"], r["tstop_s"]),
                                 ("typ", "00", "1.5", "3500n"))
            tech = pdk / "libs.tech" / "ngspice"
            cap_osdi = str(tech / "osdi" / "cap_cmomi.osdi")
            vfeed = {"ripbase_s42": "sin(7.47066 0 1e+06)",
                     "ripbase_off_s42": "sin(7.47066 0 1e+06)",
                     "rip_f1M_s42": "sin(7.47066 0.01 1e+06)",
                     "rip_f1M_off_s42": "sin(7.47066 0.01 1e+06)",
                     "rip_f100M_s42": "sin(7.47066 0.01 1e+08)",
                     "rip_f100M_off_s42": "sin(7.47066 0.01 1e+08)"}
            for r in rows:
                uid, d = r["unit_id"], out / r["unit_id"]
                netlist = d / f"{uid}.cir"
                self.assertEqual(r["netlist_sha256"], hashlib.sha256(netlist.read_bytes()).hexdigest())
                body = netlist.read_text()
                lines = body.splitlines()
                req = json.loads((d / "request.json").read_text())
                self.assertIsNone(re.search(r"@[A-Za-z0-9_]+@", body), uid)
                self.assertTrue((d / "corner.lib").is_file())
                self.assertEqual(req["netlist"], f"{uid}.cir")
                self.assertEqual(req["analysis"]["args"], f"10p {r['tstop_s']}")
                self.assertEqual(req["options"]["transient_noise_seed"], int(r["seed"]))
                self.assertEqual(req["corners"]["units"][0]["temperature_c"], int(r["temp_c"]))
                self.assertEqual(req["batch"]["capacity_wait_s"], 600)
                self.assertEqual(body.count(f"trrandom(2, 1e-11, 0, {r['sigma_a']})"), 5)
                if uid in RIPPLE_UNITS:
                    # the choked rail: Thevenin feed at the Thevenin DC, XCDECAP kept
                    self.assertIn("vfeed vsrc 0 dc 7.47066 " + vfeed[uid], lines)
                    self.assertIn("rs vsrc vdd 3000", lines)
                    self.assertIn(XCDECAP_TOP, lines)
                    self.assertIn("XCDECAP VDD_VCO GND_VCO cap_cmomi", body)
                    self.assertNotIn("*XCDECAP", body)
                    self.assertNotIn("vdd vdd 0 dc 3.3", lines)
                    self.assertIn(f'.include "{tech / "models" / "cap_cmomi.lib"}"', lines)
                    self.assertIn(cap_osdi, req["options"]["osdi_preload"])
                    self.assertEqual(req["options"]["timeout_s"], 3400)
                    self.assertNotIn("supply_v", req["corners"]["units"][0])
                    self.assertEqual([m["name"] for m in req["measurements"]],
                                     ["t_clk", "vdd_avg", "vdd_min", "vdd_max"])
                else:
                    self.assertIn("*XCDECAP VDD_VCO GND_VCO cap_cmomi", body)
                    self.assertIn("vdd vdd 0 dc 3.3", lines)
                    self.assertNotIn("vfeed", body)
                    self.assertNotIn(".include", body)
                    self.assertNotIn(cap_osdi, req["options"]["osdi_preload"])
                    self.assertEqual(req["options"]["timeout_s"], 2400)
                    self.assertEqual(req["corners"]["units"][0]["supply_v"], {"vdd": 3.3})
                    self.assertEqual([m["name"] for m in req["measurements"]], ["t_clk"])
            with open(out / "pinned-closure.csv", newline="") as f:
                closure = list(csv.DictReader(f))
            self.assertEqual([c["staged_name"] for c in closure],
                             ["models/cornerMOShv.lib", "models/cornerRES.lib",
                              "models/cap_cmomi.lib", "osdi/psp103.osdi",
                              "osdi/psp103_nqs.osdi", "osdi/mosvar.osdi",
                              "osdi/r3_cmc.osdi", "osdi/cap_cmomi.osdi"])
            self.assertIn(f"wrote 18 structured requests under {out}:", proc.stdout)

    def test_local_probe_only_shares_the_campaign_probe_bytes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            pdk = _make_stub_pdk(root / "pdk")
            full, only = root / "full", root / "only"
            for out, extra in ((full, []), (only, ["--local-probe-only"])):
                proc = _run_gen("--phase", "pvt", out, "--pinned-pdk", pdk,
                                "--sigma-csv", CORNERS / "campaign_sigma.csv", *extra)
                self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertEqual(sorted(str(p.relative_to(only)) for p in only.rglob("*") if p.is_file()),
                             ["probe/corner.lib", "probe/probe.cir", "probe/request.json"])
            for name in ("request.json", "probe.cir", "corner.lib"):
                self.assertEqual((only / "probe" / name).read_bytes(),
                                 (full / "probe" / name).read_bytes(), name)
            probe = json.loads((only / "probe" / "request.json").read_text())
            self.assertEqual(probe["options"]["transient_noise_seed"], 42)
            self.assertEqual(probe["analysis"]["args"], "10p 1910n")

    def test_cal_phase_emits_bias_decks_then_the_noise_ac_pair(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            pdk = _make_stub_pdk(root / "pdk")
            for label, extra, per_point in (
                    ("bias_only", [], 1),
                    ("full", ["--bias-csv", CORNERS / "calibration_bias_pvt.csv"], 3)):
                with self.subTest(pass_name=label):
                    out = root / label
                    proc = _run_gen("--phase", "cal", out, "--pinned-pdk", pdk, *extra)
                    self.assertEqual(proc.returncode, 0, proc.stderr)
                    req = json.loads((out / "request.json").read_text())
                    self.assertEqual(len(req["decks"]), 12 * per_point)
                    self.assertEqual(req["backend"], "batch")
                    self.assertEqual(req["batch"]["capacity_wait_s"], 600)
                    for d in req["decks"]:
                        deck = (out / d["deck"]).read_text()
                        self.assertIsNone(re.search(r"@[A-Za-z0-9_]+@", deck), d["deck"])
                        # the #318 transport contract: deck-relative staged paths
                        self.assertIn(".lib models/cornerMOShv.lib ", deck)
                        self.assertIn(".lib models/cornerRES.lib ", deck)
                        self.assertIn("pre_osdi osdi/psp103.osdi", deck)
                        self.assertNotIn(".lib $PDK_ROOT", deck)
                        self.assertNotIn("pre_osdi $PDK_ROOT", deck)
                    meta = json.loads((out / "cal_meta.json").read_text())
                    self.assertEqual(len(meta["points"]), 12)
                    for pid, pt in meta["points"].items():
                        self.assertEqual(pt["units"][0], f"{pid}__bias")
                        self.assertEqual(len(pt["units"]), per_point, pid)
                    has_pair = "typ_b00_v1p5__ac" in meta["points"]["typ_b00_v1p5"]["units"]
                    self.assertEqual(has_pair, per_point == 3)
                    for name in ("models/cornerMOShv.lib", "models/cornerRES.lib",
                                 "osdi/psp103.osdi", "osdi/psp103_nqs.osdi",
                                 "osdi/mosvar.osdi", "osdi/r3_cmc.osdi"):
                        self.assertTrue((out / "decks" / name).is_file(), name)

    def test_unsubstituted_token_guard_covers_ripple_units(self):
        # the pre-#586 ripple loop re-implemented emit() without its
        # @TOKEN@ guard; the ripple units now share emit() and the guard
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            pdk = _make_stub_pdk(root / "pdk")
            out = root / "pvt"
            real_vco_body = gc.vco_body

            def leaky_vco_body(sigma, ripple=False, caplib=None):
                body = real_vco_body(sigma, ripple, caplib=caplib)
                return body + ("* @LEAKED@\n" if ripple else "")

            gc.vco_body = leaky_vco_body
            try:
                a = argparse.Namespace(sigma_csv=str(CORNERS / "campaign_sigma.csv"),
                                       out=out, pinned_pdk=str(pdk),
                                       local_probe_only=False)
                with contextlib.redirect_stdout(io.StringIO()), \
                        self.assertRaises(SystemExit) as ctx:
                    gc.gen_pvt(a)
            finally:
                gc.vco_body = real_vco_body
            self.assertEqual(str(ctx.exception),
                             "gen_campaign.py: unsubstituted token in ripbase_s42 body")
            # the 12 ideal-rail units ahead of it rendered clean
            self.assertEqual(sorted(p.name for p in out.iterdir() if p.is_dir()),
                             sorted(PVT_UNITS))

    def test_vco_body_ripple_flag_selects_the_thevenin_supply(self):
        ideal = gc.vco_body("1.00000e-12")
        choked = gc.vco_body("1.00000e-12", True, caplib=pathlib.Path("/x/cap_cmomi.lib"))
        self.assertIn("* vco snapshot body (XCDECAP-stripped, ideal rail)", ideal)
        self.assertIn("vdd vdd 0 dc 3.3", ideal)
        self.assertNotIn("@FRIP@", ideal)
        self.assertIn("* vco snapshot body WITH XCDECAP (row-12 ripple unit)", choked)
        self.assertIn('.include "/x/cap_cmomi.lib"', choked)
        self.assertIn("vfeed vsrc 0 dc 7.47066 sin(7.47066 @VRIP@ @FRIP@)", choked)
        self.assertNotIn("vdd vdd 0 dc 3.3", choked)
        for body in (ideal, choked):
            self.assertEqual(body.count("trrandom(2, 1e-11, 0, 1.00000e-12)"), 5)


class FleetReplayTests(unittest.TestCase):
    def test_archived_reductions_replay_in_a_different_checkout(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            archived = CORNERS / "fleet_r3"
            evidence = root / "another checkout" / "evidence"
            shutil.copytree(archived, evidence)
            out = root / "results"
            # There are no PDK files or original decks in the copied evidence.
            for phase, reports, table in (
                ("campaign", ("probe/report.json", "pvt.report.json",
                              "pvt_typ_b11_v2p1/report.json", "pvt_typ_b11_v1p5/report.json"),
                 "pvt_jitter.csv"),
                ("ripple", ("ripple.report.json", "rip_f1M_s42/report.json",
                            "rip_f1M_off_s42/report.json"), "ripple.csv"),
            ):
                with self.subTest(phase=phase):
                    proc = _run_extract(phase, evidence / "units.csv",
                                        *(evidence / r for r in reports), out, cwd=root)
                    self.assertEqual(proc.returncode, 0, proc.stderr)
                    self.assertEqual((out / table).read_bytes(), (archived / table).read_bytes())

    def test_generated_hash_cannot_be_bypassed_with_netlist_name(self):
        pvt, _, [row, *_] = _grid_fixture()
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            units = root / "units.csv"
            _units_csv(units, [dict(row, netlist_sha256="a" * 64)])
            report = root / "report.json"
            for digest in (None, "b" * 64, "a" * 64):
                with self.subTest(digest=digest):
                    pvt["environment"]["netlist_sha256"] = digest
                    report.write_text(json.dumps(pvt))
                    proc = _run_extract("campaign", units, report, root / "results")
                    if digest == "a" * 64:
                        self.assertEqual(proc.returncode, 0, proc.stderr)
                    else:
                        self.assertEqual(proc.returncode, 1)
                        self.assertIn("matches no unique campaign unit", proc.stderr)


class RedactReportTests(unittest.TestCase):
    """redact_report.py -- the one OUTDIR redaction behind local_report.json,
    seedgap_report.json and cal_report_pvt.json (#749)."""
    TRACKED = ("local_report.json", "cal_report_pvt.json", "bridge_local_report.json")

    def test_nested_scratch_values_become_outdir_and_references_are_kept(self):
        scratch = "/tmp/abc.Scratch/run_pvt"
        doc = {
            "outdir": f"{scratch}/cal2/out",
            "units": [
                {"id": "typ_b00_v1p5__bias", "deck": "decks/typ_b00_v1p5__bias.sp",
                 "stdout": "typ_b00_v1p5__bias/stdout.bin",
                 "outputs": [f"{scratch}/cal2/out/typ_b00_v1p5__bias/stdout.bin",
                             "decks/vco_open.spice"],
                 "host_resolved": [{"source": f"{scratch}/cal2/decks/cornerRES.lib",
                                    "target": "$PDK_ROOT/ihp-sg13cmos5l/x"}]},
                {"id": "probe", "report": "probe/report.json", "outputs": []},
            ],
            "requests": [{"report": "rip_f1M_s42/report.json"},
                         {"report": f"{scratch}/pvt/pvt_typ_b11_v1p5/report.json"}],
            "environment": {"pdk": "/home/ubuntu/share/pdk/ihp-sg13cmos5l",
                            "scratch": f"{scratch}", "tmp_no_slash": "/tmp",
                            "relative_tmp": "x/tmp/y", "seed": 42, "ratio": 0.5,
                            "intrinsic_device_noise": False, "notes": None},
            "/tmp/is_a_key_not_a_value": f"{scratch}/decks",
        }
        # the whole value goes, at every depth; keys, relative references,
        # paths outside /tmp/, "/tmp" without the slash and non-strings stay
        expected = {
            "outdir": "OUTDIR",
            "units": [
                {"id": "typ_b00_v1p5__bias", "deck": "decks/typ_b00_v1p5__bias.sp",
                 "stdout": "typ_b00_v1p5__bias/stdout.bin",
                 "outputs": ["OUTDIR", "decks/vco_open.spice"],
                 "host_resolved": [{"source": "OUTDIR",
                                    "target": "$PDK_ROOT/ihp-sg13cmos5l/x"}]},
                {"id": "probe", "report": "probe/report.json", "outputs": []},
            ],
            "requests": [{"report": "rip_f1M_s42/report.json"}, {"report": "OUTDIR"}],
            "environment": {"pdk": "/home/ubuntu/share/pdk/ihp-sg13cmos5l",
                            "scratch": "OUTDIR", "tmp_no_slash": "/tmp",
                            "relative_tmp": "x/tmp/y", "seed": 42, "ratio": 0.5,
                            "intrinsic_device_noise": False, "notes": None},
            "/tmp/is_a_key_not_a_value": "OUTDIR",
        }
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            src, dst = root / "report.json", root / "corners" / "cal_report_pvt.json"
            src.write_text(json.dumps(doc))       # klt's compact --report-out form
            dst.parent.mkdir()
            proc = _run_redact(src, dst)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertEqual(dst.read_bytes(), _committed_bytes(expected))
            self.assertEqual(json.loads(dst.read_text()), expected)
            self.assertNotIn(b"/tmp/abc", dst.read_bytes())

    def test_malformed_or_missing_source_leaves_the_destination_untouched(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            good, bad, dst = root / "good.json", root / "bad.json", root / "dst.json"
            good.write_text('{"outdir": "/tmp/x"}\n')
            bad.write_text('{"outdir": "/tmp/x", "units": [1, 2,}\n')
            self.assertEqual(_run_redact(good, dst).returncode, 0)
            before = dst.read_bytes()
            for label, src in (("malformed", bad), ("missing", root / "absent.json")):
                with self.subTest(label):
                    proc = _run_redact(src, dst)
                    self.assertNotEqual(proc.returncode, 0)
                    self.assertEqual(dst.read_bytes(), before)    # not clobbered
                    fresh = root / f"fresh-{label}.json"
                    self.assertNotEqual(_run_redact(src, fresh).returncode, 0)
                    self.assertFalse(fresh.exists())               # not created

    def test_tracked_reports_are_relocatable_fixed_points(self):
        # the committed evidence was produced by the two heredoc walkers this
        # script replaces: re-running it on each report must change no byte
        with tempfile.TemporaryDirectory() as tmp:
            for name in self.TRACKED:
                with self.subTest(name):
                    raw = (CORNERS / name).read_bytes()
                    self.assertNotIn(b"/tmp/", raw)
                    out = pathlib.Path(tmp) / name
                    proc = _run_redact(CORNERS / name, out)
                    self.assertEqual(proc.returncode, 0, proc.stderr)
                    self.assertEqual(out.read_bytes(), raw)


class RunPvtTests(unittest.TestCase):
    def test_relative_work_directory_supports_both_batch_sets(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            bench = _checkout(root)
            pdk = _make_stub_pdk(root / "pdk")
            klt = _write_stub_klt(self)
            proc = _run_driver(root, bench, "run_pvt.sh", klt, pdk,
                               "--skip-cal", "--skip-probe-local")
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            for kind in ("pvt", "ripple"):
                self.assertTrue((root / "scratch" / "pvt" / f"{kind}.submit.log").is_file())
            for filename, count in (("pvt_jitter.csv", 12), ("ripple.csv", 6)):
                with (bench.parent / "corners" / filename).open() as handle:
                    self.assertEqual(len(list(csv.DictReader(handle))), count)

    def test_full_calibration_writes_the_redacted_cal_report_after_calset(self):
        # the redaction keys on the /tmp/ prefix: the scratch tree lives there
        with tempfile.TemporaryDirectory(dir="/tmp") as tmp:
            root = pathlib.Path(tmp)
            bench = _checkout(root)
            corners = bench.parent / "corners"
            _write_reference_calibration(corners, ExtractCalsetTests.SIGMA)
            pdk = _make_stub_pdk(root / "pdk")
            # the reference point keeps RECORD-001's sigma (the _make_cal_logs
            # table's flat density), which calset's cross-check reads there
            klt = _write_stub_klt(self, stdout=_deck_stdout(),
                                  reference_pid="typ_b00_v1p5",
                                  density="3.400000000000000e-09")
            proc = _run_driver(root, bench, "run_pvt.sh", klt, pdk, "--skip-probe-local")
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            self.assertIn("reference sigma delta", proc.stdout)
            with (corners / "campaign_sigma.csv").open() as handle:
                sigma = {r["bundle"] + "_b" + r["band_code"] + "_v"
                         + r["vctrl_v"].replace(".", "p"): r["sigma_a"]
                         for r in csv.DictReader(handle)}
            self.assertEqual(sigma["typ_b00_v1p5"], f"{ExtractCalsetTests.SIGMA:.5e}")
            self.assertEqual(len(sigma), 12)
            # the committed report is the cal2 fleet report with its one
            # absolute scratch path -- outdir -- replaced, byte for byte
            raw = json.loads((root / "scratch" / "cal2" / "report.json").read_text())
            self.assertEqual(raw["status"], "pass")
            self.assertTrue(raw["outdir"].startswith("/tmp/"))
            report = corners / "cal_report_pvt.json"
            self.assertEqual(report.read_bytes(),
                             _committed_bytes(dict(raw, outdir="OUTDIR")))
            self.assertNotIn(raw["outdir"].encode(), report.read_bytes())
            for filename, count in (("pvt_jitter.csv", 12), ("ripple.csv", 6)):
                with (corners / filename).open() as handle:
                    self.assertEqual(len(list(csv.DictReader(handle))), count)

    def test_failed_calibration_extraction_writes_no_cal_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            bench = _checkout(root)
            corners = bench.parent / "corners"
            _write_reference_calibration(corners, ExtractCalsetTests.SIGMA)
            pdk = _make_stub_pdk(root / "pdk")
            # the bias-only pass has no noise deck; the full pass fails on one
            klt = _write_stub_klt(self, stdout=_deck_stdout(),
                                  fail_suffix="__noise")
            proc = _run_driver(root, bench, "run_pvt.sh", klt, pdk, "--skip-probe-local")
            self.assertEqual(proc.returncode, 1)
            self.assertIn("refusing to calibrate", proc.stderr)
            self.assertTrue((corners / "calibration_bias_pvt.csv").is_file())
            for name in ("cal_report_pvt.json", "calibration_pvt.csv", "pvt_jitter.csv"):
                self.assertFalse((corners / name).exists(), name)


class RunTests(unittest.TestCase):
    """run.sh, the local method replay, through the stub klt: where the two
    redacted reports are written relative to the steps that can fail."""

    def test_local_report_survives_a_failed_main_extraction(self):
        with tempfile.TemporaryDirectory(dir="/tmp") as tmp:
            root = pathlib.Path(tmp)
            bench = _checkout(root)
            corners = bench.parent / "corners"
            pdk = _make_stub_pdk(root / "pdk")
            # bias and cal extract for real; no ring unit produced a stdout
            klt = _write_stub_klt(self, stdout=_deck_stdout())
            proc = _run_driver(root, bench, "run.sh", klt, pdk)
            self.assertEqual(proc.returncode, 1)
            self.assertIn("ring_s42_t10p did not run", proc.stderr)
            raw = json.loads((root / "scratch" / "main" / "report.json").read_text())
            self.assertTrue(raw["outdir"].startswith("/tmp/"))
            # written BEFORE the validation that failed; the seed-gap probe
            # was never reached
            report = corners / "local_report.json"
            self.assertEqual(report.read_bytes(),
                             _committed_bytes(dict(raw, outdir="OUTDIR")))
            self.assertNotIn(raw["outdir"].encode(), report.read_bytes())
            for name in ("period_jitter.csv", "seedgap_report.json"):
                self.assertFalse((corners / name).exists(), name)

    def test_passing_run_writes_local_then_seedgap_reports(self):
        with tempfile.TemporaryDirectory(dir="/tmp") as tmp:
            root = pathlib.Path(tmp)
            bench = _checkout(root)
            corners = bench.parent / "corners"
            (bench / "extract.py").write_text(_STUB_EXTRACT)
            pdk = _make_stub_pdk(root / "pdk")
            klt = _write_stub_klt(self, stdout=_deck_stdout())
            proc = _run_driver(root, bench, "run.sh", klt, pdk)
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            for phase, name in (("main", "local_report.json"),
                                ("seedgap", "seedgap_report.json")):
                with self.subTest(name):
                    raw = json.loads((root / "scratch" / phase / "report.json").read_text())
                    self.assertTrue(raw["outdir"].startswith("/tmp/"))
                    report = corners / name
                    self.assertEqual(report.read_bytes(),
                                     _committed_bytes(dict(raw, outdir="OUTDIR")))
                    self.assertNotIn(raw["outdir"].encode(), report.read_bytes())

    def test_no_seedgap_report_without_a_successful_probe(self):
        for label, fail_batch, skip in (("skipped", False, True),
                                        ("refused by the fleet", True, False)):
            with self.subTest(label), tempfile.TemporaryDirectory(dir="/tmp") as tmp:
                root = pathlib.Path(tmp)
                bench = _checkout(root)
                corners = bench.parent / "corners"
                (bench / "extract.py").write_text(_STUB_EXTRACT)
                pdk = _make_stub_pdk(root / "pdk")
                klt = _write_stub_klt(self, stdout=_deck_stdout(),
                                      fail_batch=fail_batch)
                env = {"SKIP_SEEDGAP_PROBE": "1"} if skip else None
                proc = _run_driver(root, bench, "run.sh", klt, pdk, env=env)
                # a skipped or refused probe is not a run failure
                self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
                self.assertTrue((corners / "local_report.json").is_file())
                self.assertFalse((corners / "seedgap_report.json").exists())
                probe = corners / "seedgap_probe.txt"
                if skip:
                    self.assertFalse((root / "scratch" / "seedgap").exists())
                    self.assertFalse(probe.exists())
                else:
                    self.assertIn("seed-gap batch probe submit failed", probe.read_text())
                    self.assertIn("batch backend refused", probe.read_text())


if __name__ == "__main__":
    unittest.main()
