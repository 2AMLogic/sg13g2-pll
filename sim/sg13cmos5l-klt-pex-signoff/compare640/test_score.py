"""Exercise the 640 MHz scorer against temporary copies of the archived results."""
import contextlib
import io
import json
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import score


class ScoreEvidence(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        shutil.copytree(HERE / "results", self.root / "results")
        for leg in score.DUT_SOURCES:
            (self.root / leg).symlink_to(HERE / leg, target_is_directory=True)

    def evaluate(self):
        with contextlib.redirect_stdout(io.StringIO()):
            rc = score.main(["--root", str(self.root)])
        rows = json.loads((self.root / "results/summary.json").read_text())["results"]
        return rc, rows

    def test_archive(self):
        rc, rows = self.evaluate()
        self.assertEqual(rc, 1)
        self.assertEqual([(r["pass"], r["verdict"]) for r in rows],
                         [(True, "exact")] * 4 + [(False, "fb-stopped")] * 4)
        self.assertEqual([r["ic_nodes_verified"] for r in rows], [26] * 8)

    def test_swapped_csv(self):
        results = self.root / "results"
        shutil.copyfile(results / "schematic/maxfreq-coarse.csv",
                        results / "extracted/maxfreq-coarse.csv")
        rc, rows = self.evaluate()
        self.assertEqual(rc, 1)
        for row in rows[4:]:
            self.assertFalse(row["pass"])
            self.assertIn("collector deck sha256", " ".join(row["problems"]))
            self.assertIn("archived stdout", " ".join(row["problems"]))

    def test_schematic_stage_and_results_used_for_both_legs(self):
        (self.root / "extracted").unlink()
        (self.root / "extracted").symlink_to(HERE / "schematic", target_is_directory=True)
        results = self.root / "results"
        shutil.copytree(results / "schematic", results / "extracted", dirs_exist_ok=True)
        rc, rows = self.evaluate()
        self.assertEqual(rc, 1)
        for row in rows:
            self.assertEqual(row["verdict"], "exact")
            self.assertEqual(row["pass"], row["leg"] == "schematic")
            if row["leg"] == "extracted":
                self.assertIn("staged DUT", " ".join(row["problems"]))
                self.assertIn("intended DUT hierarchy", " ".join(row["problems"]))

    def test_cold_stdout_for_hot_points(self):
        for leg in score.DUT_SOURCES:
            results = self.root / "results" / leg
            for n in (64, 127):
                cold = results / f"stdout-n{n}_mos_tt_27c_3v3_f0640.txt"
                hot = results / f"stdout-n{n}_mos_tt_125c_3v3_f0640.txt"
                shutil.copyfile(cold, hot)
        _, rows = self.evaluate()
        for row in rows:
            with self.subTest(leg=row["leg"], unit=row["unit"]):
                if row["temp_c"] == 125:
                    self.assertFalse(row["pass"])
                    self.assertIn("analysis temperature", " ".join(row["problems"]))
                else:
                    self.assertEqual(row["pass"], row["leg"] == "schematic")

    def test_missing_or_wrong_initial_voltage(self):
        unit = "n64_mos_tt_27c_3v3_f0640"
        path = self.root / "results/schematic" / f"stdout-{unit}.txt"
        original = path.read_text()
        node = "xdiv.xd0.xdffq.m"
        pattern = rf"^{re.escape(node)} +0$"
        for replacement in ("", f"{node}     1.25"):
            with self.subTest(replacement=replacement):
                changed, count = re.subn(pattern + "\n", replacement + "\n" if replacement else "",
                                         original, flags=re.M)
                self.assertEqual(count, 1)
                path.write_text(changed)
                _, rows = self.evaluate()
                row = rows[0]
                self.assertFalse(row["pass"])
                self.assertIn(node, " ".join(row["problems"]))
                self.assertEqual(row["ic_nodes_verified"], 25)


if __name__ == "__main__":
    unittest.main()
