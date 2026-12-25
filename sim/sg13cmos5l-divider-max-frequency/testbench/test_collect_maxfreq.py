"""Replay both archived frequency merges where no generator manifest exists.

    python3 -B sim/sg13cmos5l-divider-max-frequency/testbench/test_collect_maxfreq.py

`collect_maxfreq.py --merge` derives the per-corner bounds and the refinement
brackets from the phase CSVs alone, so the phase tables and the collector are
all a replay needs. Unit collection reads each unit's phase and operating point
from the generator manifest and must keep refusing without one.
"""
import importlib.util
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
BENCH = HERE.parent
COLLECTOR = HERE / "collect_maxfreq.py"
# Archived sweep -> (committed corners directory, committed generator directory).
SWEEPS = {
    "RECORD-001": (BENCH / "corners", HERE / "maxfreq"),
    "RECORD-003": (BENCH / "corners/repair", HERE / "maxfreq-repair"),
}


def run(collector, *args):
    return subprocess.run([sys.executable, "-I", str(collector), *args],
                          capture_output=True, text=True, check=False)


class MergeWithoutManifest(unittest.TestCase):
    def assert_matches_archive(self, corners, out, archive_corners, archive_gen):
        for name in ("maxfreq.csv", "max-freq-by-corner.csv"):
            self.assertEqual((corners / name).read_bytes(),
                             (archive_corners / name).read_bytes(), name)
        self.assertEqual((out / "brackets.json").read_bytes(),
                         (archive_gen / "brackets.json").read_bytes(), "brackets.json")

    def test_two_stage_replay_matches_the_archive(self):
        """RECORD-003's replay command: the coarse table alone (the refine
        request's input), then coarse+refine, with --manifestdir naming a
        directory that holds no manifest."""
        for record, (archive_corners, archive_gen) in SWEEPS.items():
            with self.subTest(record=record), tempfile.TemporaryDirectory() as tmp:
                out, corners = Path(tmp) / "out", Path(tmp) / "corners"
                out.mkdir()
                corners.mkdir()
                merge = ("--merge", str(out), "--manifestdir", str(out),
                         "--outdircorners", str(corners))

                shutil.copy(archive_corners / "maxfreq-coarse.csv", corners)
                result = run(COLLECTOR, *merge)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual((corners / "maxfreq.csv").read_bytes(),
                                 (corners / "maxfreq-coarse.csv").read_bytes())
                bounds = (corners / "max-freq-by-corner.csv").read_text().splitlines()[1:]
                brackets = json.loads((out / "brackets.json").read_text())["cells"]
                self.assertEqual(len(bounds), 18)
                self.assertEqual(len(brackets), len(bounds))

                shutil.copy(archive_corners / "maxfreq-refine.csv", corners)
                result = run(COLLECTOR, *merge)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assert_matches_archive(corners, out, archive_corners, archive_gen)
                self.assertFalse((out / "manifest.json").exists())

    def test_bare_merge_uses_the_bench_directories(self):
        """`--merge` alone writes beside the collector: brackets.json into
        testbench/maxfreq/, the tables into ../corners/ (RECORD-001's layout)."""
        archive_corners, archive_gen = SWEEPS["RECORD-001"]
        with tempfile.TemporaryDirectory() as tmp:
            testbench, corners = Path(tmp) / "bench/testbench", Path(tmp) / "bench/corners"
            (testbench / "maxfreq").mkdir(parents=True)
            corners.mkdir()
            collector = shutil.copy(COLLECTOR, testbench)
            for phase in ("coarse", "refine"):
                shutil.copy(archive_corners / f"maxfreq-{phase}.csv", corners)
            result = run(collector, "--merge")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assert_matches_archive(corners, testbench / "maxfreq",
                                        archive_corners, archive_gen)


class UnitCollectionNeedsManifest(unittest.TestCase):
    def test_missing_manifest_is_reported(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            run_dir, corners = root / "run-coarse", root / "corners"
            run_dir.mkdir()
            corners.mkdir()
            result = run(COLLECTOR, str(run_dir),
                         str(HERE / "maxfreq-repair/coarse.report.json"),
                         "--phase", "coarse", "--manifestdir", str(root),
                         "--outdircorners", str(corners))
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(str(root / "manifest.json"), result.stderr)
            self.assertEqual(list(corners.iterdir()), [])


class SupplyCurrent(unittest.TestCase):
    """A `supply_current` unit carries the sign-corrected mean VDD_DIV current."""

    def setUp(self):
        spec = importlib.util.spec_from_file_location("collect_maxfreq", COLLECTOR)
        self.collector = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.collector)
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.res = Path(tmp.name)
        self.uid = "n4_detail"
        (self.res / self.uid).mkdir()
        lines = [f"tck_{k}               =   {(k - 1) * 1e-9:.5e}" for k in range(1, 17)]
        lines += [f"tfb_{j}               =   {(j - 1) * 4e-9:.5e}" for j in range(1, 5)]
        self.stdout = "\n".join(lines) + "\n"
        self.meas = "i_vdd_avg           =  -2.62849e-03 from=  0.0 to=  1.2e-08\n"
        self.manifest = {"phase": "detail", "mos": "mos_tt", "temp": 27, "vdd": 3.3,
                         "p_word": "000000", "n_nominal": 4, "fin_mhz": 1562.0,
                         "tstep_ps": 20.0, "tstop_s": 1.2e-8, "t_settle_s": 0.0,
                         "t_score_end_s": 1.2e-8, "reltol": "0.001", "k_ck": 16, "k_fb": 4,
                         "supply_current": True}

    def collect(self, stdout, status="pass"):
        (self.res / self.uid / "stdout.bin").write_text(stdout)
        return self.collector.collect_unit(self.res, {"id": self.uid, "status": status},
                                           self.manifest)

    def test_passing_unit_reports_the_sign_corrected_current(self):
        art = self.collect(self.stdout + self.meas)
        self.assertAlmostEqual(art["vdd_div_draw_a"], 2.62849e-03)

    def test_passing_unit_without_the_measurement_is_refused(self):
        with self.assertRaises(ValueError):
            self.collect(self.stdout)

    def test_failed_unit_without_the_measurement_records_none(self):
        art = self.collect("", status="timeout")
        self.assertIsNone(art["vdd_div_draw_a"])

    def test_unit_without_the_flag_carries_no_current(self):
        manifest = dict(self.manifest)
        del manifest["supply_current"]
        (self.res / self.uid / "stdout.bin").write_text(self.stdout + self.meas)
        art = self.collector.collect_unit(self.res, {"id": self.uid, "status": "pass"}, manifest)
        self.assertNotIn("vdd_div_draw_a", art)


if __name__ == "__main__":
    unittest.main()
