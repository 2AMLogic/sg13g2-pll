"""Regression checks for RECORD-005 provenance, replayed from the committed reports."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

BENCH = Path(__file__).resolve().parents[1]
PINS = BENCH / "testbench/pinned-closure.otabuf-mc.csv"
PROBE = BENCH / "reports/sim.otabuf_mc_positive_probe.json"


class ProvenanceTests(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory(dir=BENCH)
        self.addCleanup(scratch.cleanup)
        self.out = Path(scratch.name)

    def replay(self, *, pins=PINS, probe=PROBE):
        return subprocess.run(
            [sys.executable, "-I", "testbench/collect_otabuf_mc.py", "--out-dir", str(self.out),
             "--pinned-closure", str(pins), f"probe={probe}",
             "control=reports/sim.otabuf_mc_negative_control.json", "grid=reports/sim.otabuf_mc.json"],
            cwd=BENCH, capture_output=True, text=True,
        )

    def test_unpinned_staged_file(self):
        pins = self.out / "pins.csv"
        pins.write_text("".join(line for line in PINS.read_text().splitlines(True)
                                if not line.startswith("osdi/mosvar.osdi,")))
        result = self.replay(pins=pins)
        self.assertEqual(result.returncode, 1)
        checks = json.loads((self.out / "staged-pdk-check.json").read_text())
        for check in checks.values():
            self.assertFalse(check["ok"])
            self.assertIn("extra:mosvar.osdi", check["faults"])

    def test_duplicate_input_names(self):
        probe = self.out / "probe.json"
        report = json.loads(PROBE.read_text())
        env = report["environment"]
        for rows in (env["staged_model_inputs"], env["remote"]["runner_model_inputs"]):
            rows.append(rows[0])
        probe.write_text(json.dumps(report))
        self.assertEqual(self.replay(probe=probe).returncode, 1)
        check = json.loads((self.out / "staged-pdk-check.json").read_text())["probe"]
        self.assertIn("duplicate:" + env["staged_model_inputs"][0]["name"], check["faults"])
        runner_name = env["remote"]["runner_model_inputs"][0]["name"]
        self.assertIn("duplicate:" + runner_name, check["runner_sides"][0]["faults"])

    def test_reported_seed_must_match_request(self):
        probe = self.out / "probe.json"
        report = json.loads(PROBE.read_text())
        report["environment"]["monte_carlo"]["seed"] += 1
        probe.write_text(json.dumps(report))
        self.assertEqual(self.replay(probe=probe).returncode, 1)
        check = json.loads((self.out / "grid-reconciliation.json").read_text())["probe"]
        self.assertFalse(check["ok"])
        self.assertEqual(check["requested_mc"]["seed"], 178)
        self.assertEqual(check["reported_mc"]["seed"], 179)


if __name__ == "__main__":
    unittest.main()
