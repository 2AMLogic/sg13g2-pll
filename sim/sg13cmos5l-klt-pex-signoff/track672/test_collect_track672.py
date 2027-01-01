"""Replay RECORD-013 with the binding extracted worst case or its limits removed or altered."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPORTS = {f"{prefix}_{grid}": f"results/{leg}/{grid}.report.json"
           for prefix, leg in (("sch", "schematic"), ("pex", "extracted"))
           for grid in ("probe", "pvt", "supply")}
COLLECTED = HERE / "results/collected"


def collect(out, reports=REPORTS):
    return subprocess.run(
        [sys.executable, "-I", "collect_track672.py", "--out-dir", str(out),
         *(f"{gid}={path}" for gid, path in reports.items())],
        cwd=HERE, capture_output=True, text=True, check=False,
    )


class WorstCaseTests(unittest.TestCase):
    def test_requested_limit_needs_matching_worst_case(self):
        for defect in ("missing", "missing limits and worst case", "wrong value", "wrong corner"):
            with self.subTest(defect=defect), tempfile.TemporaryDirectory(dir=HERE) as scratch:
                report = json.loads((HERE / REPORTS["pex_pvt"]).read_text())
                measurement = next(m for m in report["measurements"] if m["name"] == "ofs_off_max_mv_80")
                if defect == "wrong value":
                    measurement["worst_case"]["value"] -= 1
                elif defect == "wrong corner":
                    measurement["worst_case"]["corner_id"] = "mos_tt/novdd/27C"
                else:
                    del measurement["worst_case"]
                    if defect == "missing limits and worst case":
                        del measurement["limits"]
                modified = Path(scratch) / "pvt.json"
                modified.write_text(json.dumps(report))
                result = collect(scratch, {**REPORTS, "pex_pvt": modified})
                self.assertEqual(result.returncode, 1)
                self.assertIn("pex_pvt/ofs_off_max_mv_80", result.stdout)
                self.assertIn("worst_case", result.stdout)

    def test_report_limits_must_be_the_requested_ones(self):
        for defect in ("missing limits", "altered limits"):
            with self.subTest(defect=defect), tempfile.TemporaryDirectory(dir=HERE) as scratch:
                report = json.loads((HERE / REPORTS["pex_pvt"]).read_text())
                measurement = next(m for m in report["measurements"] if m["name"] == "ofs_off_max_mv_80")
                if defect == "altered limits":
                    measurement["limits"]["max"] = 90.0
                else:
                    del measurement["limits"]
                modified = Path(scratch) / "pvt.json"
                modified.write_text(json.dumps(report))
                result = collect(scratch, {**REPORTS, "pex_pvt": modified})
                self.assertEqual(result.returncode, 1)
                self.assertRegex(result.stdout, r"pex_pvt/ofs_off_max_mv_80: report limits .* differ from "
                                                r"request \{'max': 100\.0\}")
                self.assertNotIn("worst_case", result.stdout)
                # the tables are graded against the request's limit, whatever the report says
                for table in ("units.csv", "extrema.csv"):
                    self.assertEqual((Path(scratch) / table).read_bytes(), (COLLECTED / table).read_bytes(), table)


class StagedPdkTests(unittest.TestCase):
    def test_staged_and_runner_inputs_must_be_the_pinned_closure(self):
        for fault, key in (("staged_missing", "source_sha256_missing"), ("staged_extra", "staged_not_pinned"),
                           ("staged_repeated", "staged_name_repeated"), ("source_sha256", "source_sha256_mismatch"),
                           ("runner_absent", "staged_not_on_runner"), ("runner_missing", "staged_not_on_runner"),
                           ("runner_extra", "runner_not_staged"), ("runner_repeated", "runner_name_repeated"),
                           ("runner_sha256", "runner_input_sha256_differs_from_staged")):
            with self.subTest(fault=fault), tempfile.TemporaryDirectory(dir=HERE) as scratch:
                report = json.loads((HERE / REPORTS["pex_pvt"]).read_text())
                staged = report["environment"]["staged_model_inputs"]
                remote = report["environment"]["remote"]
                runner = remote["runner_model_inputs"]
                if fault == "staged_missing":
                    del staged[1]
                elif fault == "staged_extra":
                    staged.insert(1, {"name": "not_pinned.lib", "sha256": "0" * 64, "source_sha256": "0" * 64})
                elif fault == "staged_repeated":
                    staged.append(dict(staged[0]))
                elif fault == "source_sha256":
                    staged[1]["source_sha256"] = "0" * 64
                elif fault == "runner_absent":
                    del remote["runner_model_inputs"]
                elif fault == "runner_missing":
                    del runner[1]
                elif fault == "runner_extra":
                    runner.insert(0, {"name": "not_staged.osdi", "sha256": "0" * 64})
                elif fault == "runner_repeated":
                    runner.append(dict(runner[0]))
                else:
                    runner[1]["sha256"] = "0" * 64
                modified = Path(scratch) / "pvt.json"
                modified.write_text(json.dumps(report))
                result = collect(scratch, {**REPORTS, "pex_pvt": modified})
                self.assertEqual(result.returncode, 1)
                self.assertIn("pex_pvt: staged/runner model inputs do not match the pinned closure", result.stdout)
                check = json.loads((Path(scratch) / "staged-pdk-check.json").read_text())["pex_pvt"]
                self.assertTrue(check[key], key)


class OutputDirTests(unittest.TestCase):
    def assertSameTables(self, out, committed):
        expected = {p.relative_to(committed) for p in committed.rglob("*") if p.is_file()}
        self.assertEqual({p.relative_to(out) for p in out.rglob("*") if p.is_file()}, expected)
        for rel in sorted(expected):
            self.assertEqual((out / rel).read_bytes(), (committed / rel).read_bytes(), str(rel))

    def test_external_out_dir(self):
        with tempfile.TemporaryDirectory() as scratch:
            out = Path(scratch).resolve()
            self.assertFalse(out.is_relative_to(HERE))
            result = collect(out)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn(str(out), result.stdout)
            self.assertSameTables(out, COLLECTED)

    def test_in_bench_out_dir(self):
        with tempfile.TemporaryDirectory(dir=HERE) as scratch:
            out = Path(scratch)
            result = collect(out)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn(str(out.relative_to(HERE)), result.stdout)
            self.assertNotIn(str(out), result.stdout)
            self.assertSameTables(out, COLLECTED)


if __name__ == "__main__":
    unittest.main()
