"""Check settling-window coverage against the retained ngspice run."""
import csv
import json
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
CORNERS = HERE.parent / "corners"


class SettlingEvidence(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.work = Path(tmp.name)
        with tarfile.open(CORNERS / "hystfix_settling_pinned303.tgz") as archive:
            archive.extractall(self.work, filter="data")
        self.out = self.work / "settle" / "out"
        self.stdout = next(self.out.glob("*/stdout.bin"))

    def reduce(self):
        target = self.work / "rows.csv"
        subprocess.run([sys.executable, "-IB", str(HERE / "settle303.py"), "reduce", str(self.work), str(target)],
                       check=True, stdout=subprocess.DEVNULL)
        with target.open(newline="") as stream:
            return list(csv.DictReader(stream))

    def test_all_archived_measurements(self):
        with (CORNERS / "settling_checks_pinned303.csv").open(newline="") as stream:
            expected = [r for r in csv.DictReader(stream) if r["dut"] == "lock_detector_hystfix.spice"]
        self.assertEqual(len(expected), 64)
        self.assertEqual(self.reduce(), expected)

    def test_clipped_interval_cannot_prove_a_steady_rail(self):
        text = self.stdout.read_text()
        text = text.replace("from=  2.00000e-05 to=  6.00000e-05", "from=  2.00000e-05 to=  3.00000e-05")
        text = text.replace("2.24870e+00 at=  4.09280e-05", "3.30000e+00 at=  2.90000e-05")
        self.stdout.write_text(text)
        rows = self.reduce()
        self.assertEqual([r["state"] for r in rows[-2:]], ["incomplete", "incomplete"])
        self.assertEqual(rows[-2]["lock_min_v"], "NA")
        self.assertEqual(rows[-4]["state"], "OUT")

    def test_invalid_observations(self):
        text = self.stdout.read_text()
        for before, after in [
            ("from=  2.00000e-05", "from=  2.10000e-05"),
            ("to=  6.00000e-05", "to=  5.99999e-05"),
            ("at=  4.09280e-05", "at=  1.90000e-05"),
            ("2.24870e+00", "2.24870e+00garbage"),
            ("2.24870e+00", "1e999"),
            ("2.24870e+00", "4.00000e+00"),
            ("la31_min", "missing31_min"),
        ]:
            with self.subTest(after=after):
                self.stdout.write_text(text.replace(before, after))
                self.assertEqual(self.reduce()[-2]["state"], "incomplete")
        self.stdout.write_text(text + "\nla31_min = 3.25 at= 3e-5\n")
        self.assertEqual(self.reduce()[-2]["state"], "incomplete")

    def test_aborted_stderr_or_failed_unit_overrides_complete_measurements(self):
        stderr = self.stdout.with_name("stderr.bin")
        stderr.write_text("doAnalyses: TRAN: Timestep too small\n")
        self.assertEqual({r["state"] for r in self.reduce()}, {"aborted"})
        stderr.write_text("")
        for filename in (self.stdout.with_name("unit.json"), self.out / "report.json"):
            original = filename.read_text()
            for fields in ({"status": "error"}, {"timed_out": True}, {"diagnostics": [{"severity": "error"}]}):
                with self.subTest(filename=filename.name, fields=fields):
                    data = json.loads(original)
                    result = data["result"] if filename.name == "unit.json" else data["units"][0]
                    result.update(fields)
                    filename.write_text(json.dumps(data))
                    self.assertEqual({r["state"] for r in self.reduce()}, {"aborted"})
            filename.write_text(original)


if __name__ == "__main__":
    unittest.main()
