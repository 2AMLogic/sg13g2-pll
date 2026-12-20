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
        for leg in score.LEGS:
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
