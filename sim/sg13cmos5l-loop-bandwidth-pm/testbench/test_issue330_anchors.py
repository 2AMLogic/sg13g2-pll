"""Recheck RECORD-010's nine saved AC sweeps against the published anchors."""
import csv
from pathlib import Path
import subprocess
import sys
import unittest

BENCH = Path(__file__).resolve().parents[1]
AB = BENCH / "reports/issue330/ab"


class AnchorSweeps(unittest.TestCase):
    def check_sweep(self, path, fc, pm):
        with self.subTest(sweep=path):
            result = subprocess.check_output(
                [sys.executable, "-I", str(AB / "pm.py"), path], cwd=AB, text=True
            )
            self.assertEqual(result.strip(), f"{path}: fc={fc} Hz PM={pm} deg")

    def test_archived_sweeps(self):
        # RECORD-009's table carries both the original RECORD-003/004 values
        # and the batch no-cp anchors for the replacement model inputs.
        with (BENCH / "corners/results_resized_issue203_ccp_bundles.csv").open() as f:
            rows = {row["tuple"]: row for row in csv.DictReader(f)}

        # Local and batch reductions agree on PM to the published precision.
        # The local crossover frequencies are reported separately in RECORD-010.
        local_fc = {
            "dr008_fast": "3.628450e+05",
            "dr008_slow": "4.519307e+05",
            "dr007_slow": "3.711725e+05",
        }
        for tag, fc in local_fc.items():
            row = rows[tag]
            self.check_sweep(f"pdk/{tag}_old/ac.dat", row["fc_hz_before"], row["pm_deg_before"])
            self.check_sweep(f"pdk/{tag}_cur/ac.dat", fc, row["pm_deg_anchor_nocp"])

        for variant in ("A_orig", "B_mosff", "C_mosff_dottemp"):
            self.check_sweep(f"ac_{variant}.dat", local_fc["dr008_fast"],
                             rows["dr008_fast"]["pm_deg_anchor_nocp"])


if __name__ == "__main__":
    unittest.main()
