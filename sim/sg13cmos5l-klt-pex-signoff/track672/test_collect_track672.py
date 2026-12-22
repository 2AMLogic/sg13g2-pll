"""Replay RECORD-013 with the binding extracted worst case removed or altered."""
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
                reports = {**REPORTS, "pex_pvt": modified}
                result = subprocess.run(
                    [sys.executable, "-I", "collect_track672.py", "--out-dir", scratch,
                     *(f"{gid}={path}" for gid, path in reports.items())],
                    cwd=HERE, capture_output=True, text=True, check=False,
                )
                self.assertEqual(result.returncode, 1)
                self.assertIn("pex_pvt/ofs_off_max_mv_80", result.stdout)
                self.assertIn("worst_case", result.stdout)


if __name__ == "__main__":
    unittest.main()
