#!/usr/bin/env python3
"""Pins pvt_metrics.grade_unit's failing-block attribution (issue #516 review).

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
