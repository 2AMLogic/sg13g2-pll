#!/usr/bin/env python3
"""Regression tests for the real-divider scorer and RECORD-005 measurements.

    python3 -I test_pvt_metrics.py
"""
import contextlib
import copy
import csv
import hashlib
import importlib.util
import io
import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

HERE = pathlib.Path(__file__).resolve().parent
_s = importlib.util.spec_from_file_location("pvt_metrics", HERE / "pvt_metrics.py")
pm = importlib.util.module_from_spec(_s)
_s.loader.exec_module(pm)

T = pm.TREF


def mv(fb_drift, vc_max=1.2, vc_min=1.1, n_per_fb=64):
    """Synthetic crossings: ref every T_ref; fb every T_ref*(1+fb_drift) so a
    drifting loop never dual-locks; clk n_per_fb edges per fb period from the
    first fb edge at/after CLK_FROM_S, preceded by a partial first period."""
    ref = [i * T for i in range(1, 100)]
    fb = [i * T * (1 + fb_drift) for i in range(1, 100)]
    clk = []
    for a, b in zip(fb[:-1], fb[1:]):
        k = 57 if b - a and a < pm.CLK_FROM_S <= b else n_per_fb
        clk += [a + (b - a) * j / k for j in range(k)]
    return {"t_ref": {"times": ref}, "t_fb": {"times": fb},
            "t_clk": {"times": sorted(clk)}, "vc_max": vc_max, "vc_min": vc_min}


class FailingBlock(unittest.TestCase):
    def test_partial_first_period_is_not_a_miscount(self):
        g = pm.grade_unit(mv(0.2, vc_max=3.2))      # unlocked, rail-pinned, all-64
        self.assertEqual(g["lock_verdict"], "not_locked")
        self.assertIn("57", g["clk_per_fb_period_hist"])
        self.assertIn("high rail", g["failing_block"])

    def test_rail_scales_with_the_unit_supply(self):
        hi = pm.grade_unit(mv(0.2, vc_max=3.5), 3.6)["failing_block"]
        mid = pm.grade_unit(mv(0.2, vc_max=3.0), 3.6)["failing_block"]
        self.assertIn("high rail", hi)
        self.assertIn("not isolated", mid)

    def test_real_miscount_is_attributed_to_the_divider(self):
        g = pm.grade_unit(mv(0.2, n_per_fb=63))
        self.assertIn("divider_chain", g["failing_block"])


class ArchiveReplay(unittest.TestCase):
    def test_relocated_envelope_reads_its_own_member(self):
        # A retry can have the same relative member path as the initial run.
        member = pathlib.Path("grid-jobs/3v3.request/report.json")
        envelope = {"requests": [{"report": str(member)}]}
        with tempfile.TemporaryDirectory() as tmp:
            first, retry = (pathlib.Path(tmp) / name for name in ("first", "retry"))
            for path in (first, retry):
                (path / member.parent).mkdir(parents=True)
                (path / member).write_text(json.dumps({"attempt": path.name}))
                (path / "grid.report.json").write_text(json.dumps(envelope))
            archive = retry.rename(pathlib.Path(tmp) / "archive")
            cwd = pathlib.Path.cwd()
            try:
                os.chdir(first)
                path = archive / "grid.report.json"
                reports = list(pm.iter_reports(json.loads(path.read_text()), path))
            finally:
                os.chdir(cwd)
            self.assertEqual(reports, [(None, {"attempt": "retry"})])


class Row7Completion(unittest.TestCase):
    corners = HERE.parent / "corners"

    def test_3v6_misses_frequency_on_both_runs(self):
        for report in ("row7/reports/3v6.report.json",
                       "row7-completion/reports/3v6-repeat.report.json"):
            with self.subTest(report=report):
                corner, = json.loads((self.corners / report).read_text())["corners"]
                mv = pm.meas_map(corner)
                trace = pm.mg.lock_trace_from_edges(
                    mv["t_ref"]["times"], mv["t_fb"]["times"], pm.FREF)
                final = trace[-pm.HOLD_N:]
                self.assertEqual(len(final), 20)
                freq_errors = [abs(df) for _, df, _ in final]
                phase_errors = [abs(phase) for _, _, phase in final]
                self.assertEqual(sum(value >= pm.DF_LIMIT for value in freq_errors), 7)
                self.assertEqual(sum(value >= pm.PH_LIMIT for value in phase_errors), 0)
                self.assertAlmostEqual(100 * max(freq_errors), 1.712, places=3)
                self.assertAlmostEqual(100 * max(phase_errors), 3.695, places=3)
                grade = pm.grade_unit(mv, 3.6)
                self.assertEqual(grade["longest_dual_lock_cycles"], 12)
                self.assertEqual(grade["lock_verdict"], "not_locked")
                self.assertIn("divider_chain", grade["failing_block"])

    def test_2334_envelope_is_final_20_cycles_only(self):
        reports = [*self.corners.glob("row7-completion/*/*.report.json"),
                   *self.corners.glob("row7/reports/*.report.json"),
                   self.corners / "row7/probe/report.json"]
        finals, sf_cold = [], []
        for path in reports:
            for _, report in pm.iter_reports(json.loads(path.read_text()), path):
                for corner in report["corners"]:
                    mv = pm.meas_map(corner)
                    if corner["status"] != "pass" or "t_ref" not in mv:
                        continue
                    if pm.grade_unit(mv)["lock_verdict"] != "locked":
                        continue
                    trace = pm.mg.lock_trace_from_edges(
                        mv["t_ref"]["times"], mv["t_fb"]["times"], pm.FREF)
                    finals += [100 * abs(ph) for _, _, ph in trace[-pm.HOLD_N:]]
                    if path.name == "3v3-sf-40c.report.json":
                        run = pm.longest_run(trace)[0]
                        sf_cold.append(trace[-run])
        self.assertAlmostEqual(max(finals), 2.334, places=3)
        (_, df, phase), = sf_cold
        self.assertAlmostEqual(100 * abs(phase), 4.9297, places=3)
        self.assertAlmostEqual(100 * abs(df), 0.6256, places=3)

    def test_cold_ranges_include_mos_sf(self):
        with (self.corners / "row7-completion/pvt_units.csv").open() as f:
            cold = [r for r in csv.DictReader(f) if r["temp_c"] == "-40"]
        plain = [r for r in cold if r["mos_corner"] != "mos_ss"]  # only ss uses uic
        for units, expected_count in ((cold, 5), (plain, 4)):
            with self.subTest(count=expected_count):
                self.assertEqual(len(units), expected_count)
                phase = [100 * float(r["final20_phase_mean"]) for r in units]
                self.assertAlmostEqual(min(phase), 1.870, places=3)
                self.assertAlmostEqual(max(phase), 2.264, places=3)

    def test_locked_means_against_10ua_prediction_at_loop_reference(self):
        pulse_grid = HERE.parents[1] / "sg13cmos5l-cp-icp-trim/corners/pulse-r2/per-cycle.csv"
        with pulse_grid.open() as f:
            predictions = [float(r["phase_err_pct"]) for r in csv.DictReader(f)
                           if r["grid"] == "actual" and float(r["code_ua"]) == 10
                           and float(r["fref_mhz"]) == pm.FREF / 1e6]
        self.assertEqual(len(predictions), 51)
        bound = max(predictions)
        self.assertAlmostEqual(bound, 1.41, places=2)
        with (self.corners / "row7-completion/pvt_units.csv").open() as f:
            locked = [100 * float(r["final20_phase_mean"]) for r in csv.DictReader(f)
                      if r["lock_verdict"] == "locked"]
        self.assertEqual(len(locked), 16)
        self.assertEqual(sum(mean > bound for mean in locked), 13)
        self.assertAlmostEqual(max(locked), 2.264, places=3)


class ReproduceRecipe(unittest.TestCase):
    """RECORD-005's shell blocks must stop at the first failed step."""

    def test_blocks_stop_on_failure_before_submission(self):
        record, = (HERE.parent / "records").glob("RECORD-005-*.md")
        section = record.read_text().split("\n## Reproduce\n")[1].split("\n## ")[0]
        blocks = [re.sub(r"(?m)^    ", "", block) for block in
                  re.findall(r"(?m)(?:^    .*\n)+", section)]
        self.assertEqual(len(blocks), 2)
        for failing in ("cp", "cmp", "python3"):
            for block in blocks:
                if failing == "cp" and "\ncp " not in block and " cp " not in block:
                    continue
                with self.subTest(failing=failing, block=block[:60]), \
                        tempfile.TemporaryDirectory() as tmp:
                    tmp = pathlib.Path(tmp)
                    for name in ("cp", "cmp", "python3", "klt"):
                        stub = tmp / name
                        stub.write_text(f"#!/bin/sh\necho {name} >> '{tmp}/calls'\n"
                                        f"exit {int(name == failing)}\n")
                        stub.chmod(0o755)
                    env = {**os.environ, "PATH": f"{tmp}:{os.environ['PATH']}",
                           "PINNED_PDK": str(tmp), "TMPDIR": str(tmp)}
                    # the blocks' own cd is relative to the repository root
                    script = block.replace(
                        "cd sim/sg13cmos5l-closed-loop-real-divider/testbench", ":")
                    done = subprocess.run(["bash", "-c", script], cwd=HERE, env=env,
                                          capture_output=True)
                    calls = (tmp / "calls").read_text().split()
                    self.assertNotEqual(done.returncode, 0)
                    self.assertEqual(calls.count(failing), 1)
                    self.assertEqual(calls[-1], failing)


class RetryAccounting(unittest.TestCase):
    def collect(self, directory, attempts):
        probe = json.loads((HERE.parent / "corners/pvt1/probe.report.json").read_text())
        netlist = directory / "fixture.cir"
        netlist.write_text("* synthetic retry fixture\n")
        probe["environment"]["netlist_sha256"] = hashlib.sha256(netlist.read_bytes()).hexdigest()
        args = ["pvt_metrics.py", "--real-netlist", str(netlist), "--out-dir", str(directory),
                "--pinned-closure", str(HERE / "pvt/pinned-closure.csv")]
        expected = directory / "units.csv"
        expected.write_text("unit_id,arm,mos_corner,temp_c,vdd_v\n"
                            "real_mos_ss_125c_3v3,real,mos_ss,125,3.3\n"
                            "real_mos_tt_27c_3v0,real,mos_tt,27,3.0\n")
        args.extend(["--expected-units", str(expected)])
        for i, attempt in enumerate(attempts):
            report = directory / f"report-{i}.json"
            doc = {**probe, "environment": {**probe["environment"], "remote": {"job_id": str(i)}}}
            corner = copy.deepcopy(probe["corners"][0])
            corner["corner_id"] = f"attempt-{i}"
            if attempt == "truncated":
                clk = next(m["crossings"] for m in corner["measurements"] if m["name"] == "t_clk")
                clk.update(times=clk["times"][:2], truncated=True)
            elif attempt == "error":
                corner.update(status="error", measurements=[])
            doc["corners"] = [corner]
            report.write_text(json.dumps(doc))
            args.append(str(report))
        with patch.object(sys, "argv", args), contextlib.redirect_stdout(io.StringIO()), \
                contextlib.redirect_stderr(io.StringIO()):
            pm.main()
        with (directory / "pvt_units.csv").open() as f:
            rows = list(csv.DictReader(f))
        return json.loads((directory / "pvt_summary.json").read_text()), rows

    def test_retry_selection_and_absent_unit(self):
        for attempts in (["error"], ["error", "error"], ["pass"],
                         ["pass", "error"], ["error", "pass"], ["pass", "pass"],
                         ["truncated", "pass"], ["pass", "truncated"],
                         ["error", "truncated"], ["truncated", "error"]):
            with self.subTest(attempts=attempts), tempfile.TemporaryDirectory() as tmp:
                summary, rows = self.collect(pathlib.Path(tmp), attempts)
                measured = int("pass" in attempts)  # the historical probe did not lock
                self.assertEqual((summary["n_locked"], summary["n_not_locked"],
                                  summary["n_no_verdict"], summary["n_units"]),
                                 (0, measured, 2 - measured, 2))
                self.assertEqual([j["job_id"] for j in summary["batch_jobs"]],
                                 [str(i) for i in range(len(attempts))])
                self.assertEqual(rows[0]["lock_verdict"], "not_locked" if measured else "")
                reasons = [r["reason"] for r in summary["units_with_no_verdict"]]
                self.assertIn("no corner report", reasons)
                if measured:
                    selected = attempts.index("pass")
                elif "truncated" in attempts:
                    selected = attempts.index("truncated")
                    self.assertIn("crossing series truncated -- raise max", reasons)
                else:
                    selected = 0
                    self.assertIn("no ref/fb edge series came back", reasons)
                self.assertEqual(rows[0]["corner_id"], f"attempt-{selected}")


if __name__ == "__main__":
    unittest.main()
