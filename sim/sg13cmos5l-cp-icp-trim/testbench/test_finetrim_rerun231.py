"""Check that the fine-trim rerun records disclose their batch diagnostics."""
import json
import unittest
from pathlib import Path


BENCH = Path(__file__).resolve().parents[1]


class FineTrimDiagnostics(unittest.TestCase):
    def test_record_cites_job_and_corner_diagnostics(self):
        reports_by_record = {
            "RECORD-011-issue83-finetrim-icp-rerun.md": ["issue83"],
            "RECORD-012-issue79-finetrim-icp-rerun.md": [
                "issue79_mos_ff_-40", "issue79_mos_tt_27", "issue79_mos_ss_125",
            ],
        }
        for record, tags in reports_by_record.items():
            prose = (BENCH / "records" / record).read_text()
            for tag in tags:
                with self.subTest(record=record, report=tag):
                    path = BENCH / "reports" / f"sim.finetrim_{tag}.rerun231.json"
                    report = json.loads(path.read_text())
                    for scope in [report, *report["corners"]]:
                        for diagnostic in scope["diagnostics"]:
                            code = diagnostic["code"]
                            self.assertTrue(code in prose, f"{record} omits {code}")


if __name__ == "__main__":
    unittest.main()
