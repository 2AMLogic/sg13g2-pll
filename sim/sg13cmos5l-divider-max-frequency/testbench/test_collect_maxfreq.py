"""Replay both archived frequency merges where no generator manifest exists.

    python3 -B sim/sg13cmos5l-divider-max-frequency/testbench/test_collect_maxfreq.py

`collect_maxfreq.py --merge` derives the per-corner bounds and the refinement
brackets from the phase CSVs alone, so the phase tables and the collector are
all a replay needs. Unit collection reads each unit's phase and operating point
from the generator manifest and must keep refusing without one.
"""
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


if __name__ == "__main__":
    unittest.main()
