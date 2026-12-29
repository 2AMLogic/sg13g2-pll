"""Exercise the RECORD-012 summarizer on temporary copies of its offline inputs."""
import csv
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

BENCH = Path(__file__).resolve().parents[1]


class RetuneSummary(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.bench = Path(scratch.name)
        for directory in ("testbench", "corners", "netlist-snapshots", "reports/issue334",
                          "reports/issue330-amended"):
            shutil.copytree(BENCH / directory, self.bench / directory)

    def summarize(self, *args):
        return subprocess.run(
            [sys.executable, "-B", "testbench/summarize_issue334.py", *args],
            cwd=self.bench, text=True, capture_output=True,
        )

    def change_confirm(self, bundle, values):
        path = self.bench / "reports/issue334/sim.confirm.batch.json"
        report = json.loads(path.read_text())
        corner = next(c for c in report["corners"] if c["process"] == bundle)
        measurements = {m["name"]: m for m in corner["measurements"]}
        for name, value in values.items():
            measurements[name]["value"] = value
        path.write_text(json.dumps(report))

    def test_committed_controls_and_csvs(self):
        result = self.summarize("--check")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("+1.5 Hz", result.stdout)

    def test_loaded_crossover_drift_fails_check(self):
        path = self.bench / "corners/issue330-amended.csv"
        with path.open() as f:
            rows = list(csv.DictReader(f))
        rows[0]["fc_hz"] = float(rows[0]["fc_hz"]) + 100_000
        with path.open("w") as f:
            writer = csv.DictWriter(f, fieldnames=rows[0])
            writer.writeheader()
            writer.writerows(rows)

        result = self.summarize("--check")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("100000.0 Hz", result.stdout)
        self.assertIn("control", result.stderr)

    def test_unloaded_crossover_drift_fails_check(self):
        self.change_confirm("slow", {"fc_hz_dr007_slow_r810c40s10_nocp": 371175})
        # Make the candidate CSV agree with the modified report so the check
        # can only fail on the independent RECORD-010 control.
        path = self.bench / "corners/issue334-confirm.csv"
        path.write_text(path.read_text().replace("51.751,371174.0", "51.751,371175.0"))
        result = self.summarize("--check")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("+2.5 Hz", result.stdout)
        self.assertIn("control", result.stderr)

    def test_raw_extrema_and_verdicts_at_both_limits(self):
        self.change_confirm("fast", {
            # Both margins print 45.000. Only the second is below the floor.
            "pm_deg_dr008_fast_r770c48s10_v0p3": 45.0,
            "pm_deg_dr008_fast_r770c48s10_v2p7": 44.9996,
        })
        self.change_confirm("slow", {
            # Both crossovers print 450000.0. Only the first is below the ceiling.
            "fc_hz_dr008_slow_r770c48s10_v0p3": 449999.96,
            "fc_hz_dr008_slow_r770c48s10_v2p9": 450000.0,
        })
        result = self.summarize()
        self.assertEqual(result.returncode, 0, result.stderr)
        with (self.bench / "corners/issue334-confirm.csv").open() as f:
            flags = {(r["tuple"], r["vctrl_v"]): r["row6_pass"] for r in csv.DictReader(f)
                     if r["r1_l_um"] == "770"}
        self.assertEqual(flags["dr008_fast", "0.3"], "1")
        self.assertEqual(flags["dr008_fast", "2.7"], "0")
        self.assertEqual(flags["dr008_slow", "0.3"], "1")
        self.assertEqual(flags["dr008_slow", "2.9"], "0")
        self.assertIn("dr008_fast own  min PM 45.000 @ 0.3 V, max f_c 338641.0 @ 0.5 V pass",
                      result.stdout)
        self.assertIn("dr008_fast full min PM 45.000 @ 2.7 V, max f_c 338849.0 @ 2.1 V FAIL",
                      result.stdout)
        self.assertIn("dr008_slow own  min PM 56.895 @ 0.7 V, max f_c 450000.0 @ 0.3 V pass",
                      result.stdout)
        self.assertIn("dr008_slow full min PM 56.557 @ 2.7 V, max f_c 450000.0 @ 2.9 V FAIL",
                      result.stdout)


if __name__ == "__main__":
    unittest.main()
