#!/usr/bin/env python3
"""Offline regressions for the SG13CMOS5L DR-015 ladder grader."""

import csv
import pathlib
import subprocess
import sys
import tempfile
import unittest

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from grade_pinned303 import BAND, grade

HISTORICAL = HERE.parent / "corners" / "ladder_raw_hystfix.csv"


class LadderGrades(unittest.TestCase):
    def load_grades(self, raw, directory):
        output = pathlib.Path(directory) / "grades.csv"
        subprocess.run(
            [sys.executable, "-I", str(HERE / "grade_pinned303.py"), str(raw), "--out", str(output)],
            check=True,
            capture_output=True,
            text=True,
        )
        with output.open(newline="") as stream:
            return {row["corner_tag"]: row for row in csv.DictReader(stream)}

    def test_inclusive_band_floors(self):
        for low, high in (BAND[:2], BAND[2:]):
            for lo in (None, low - 0.01):
                with self.subTest(low=low, lo=lo):
                    self.assertEqual(grade(lo, low, low, high), "unresolved")
                    self.assertEqual(grade(lo, low - 0.001, low, high), "miss")
            self.assertEqual(grade(low, high, low, high), "pass")
            self.assertEqual(grade(high, high + 0.01, low, high), "miss")

    def test_historical_assertion_uses_out_after_last_in(self):
        with tempfile.TemporaryDirectory() as directory:
            grades = self.load_grades(HISTORICAL, directory)
        row = grades["mos_ss_res_typ_27c_3.3v_3p5MHz_real"]
        self.assertEqual((row["a_lo_ns"], row["a_hi_ns"], row["a_grade"]), ("47.8826", "55.8631", "pass"))

    def test_early_out_does_not_cap_release(self):
        tag = "mos_tt_res_typ_27c_3p3v_3p5MHz_real"
        with tempfile.TemporaryDirectory() as directory:
            raw = pathlib.Path(directory) / "raw.csv"
            with raw.open("w", newline="") as stream:
                writer = csv.writer(stream)
                writer.writerow(["corner_tag", "tau_s", "state_discharged_start", "state_charged_start"])
                writer.writerows([
                    [tag, "20e-9", "OUT", "OUT"],
                    [tag, "40e-9", "IN", "OUT"],
                    [tag, "50e-9", "TOG", "OUT"],
                    [tag, "60e-9", "OUT", "IN"],
                    [tag, "70e-9", "OUT", "TOG"],
                ])
            row = self.load_grades(raw, directory)[tag]
        self.assertEqual((row["a_lo_ns"], row["a_hi_ns"]), ("40.0000", "60.0000"))
        self.assertEqual((row["d_lo_ns"], row["d_hi_ns"], row["d_grade"]), ("60.0000", "NA", "unresolved"))


if __name__ == "__main__":
    unittest.main()
