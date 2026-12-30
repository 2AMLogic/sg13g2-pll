"""Offline provenance checks for the #320 probe and grid."""
import hashlib
import json
import unittest

from summarize_rerun320 import DUT_PATH, REPORTS, grid_measurements, probe_inputs


class TestBatchInputs(unittest.TestCase):
    def setUp(self):
        self.grid = json.loads((REPORTS / "sim.rerun320_bundles.batch.json").read_text())

    def test_archived_grid(self):
        self.assertEqual(len(grid_measurements(self.grid)), 36)

    def test_source_library_must_match_probe(self):
        inputs = self.grid["environment"]["staged_model_inputs"]
        library, = (item for item in inputs if item["name"] == "cornerRES.lib")
        library["source_sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "grid inputs differ from the single-corner probe"):
            grid_measurements(self.grid)

    def test_rewritten_library_must_match_probe(self):
        env = self.grid["environment"]
        remote = env["remote"]
        # Keep the source hash and all measurements intact. Each grid-side
        # copy agrees, but the worker received a different rewrite.
        for inputs in (env["staged_model_inputs"], remote["runner_model_inputs"],
                       remote["worker_environment"]["model_inputs"]):
            library, = (item for item in inputs if item["name"] == "cornerRES.lib")
            library["sha256"] = "2c18502104146804444a567abfe7d00520752bf75426809f9d79f40198fe9c1e"
        with self.assertRaisesRegex(ValueError, "grid inputs differ from the single-corner probe"):
            grid_measurements(self.grid)

    def test_shared_wrong_filter_is_rejected(self):
        probe = json.loads((REPORTS / "sim.rerun320_probe.json").read_text())
        for report in (probe, self.grid):
            dut, = (m for m in report["environment"]["netlist_closure"] if m["path"] == DUT_PATH)
            # The bench's earlier, pre-resize netlist-snapshots/loop_filter.spice.
            dut["sha256"] = hashlib.sha256(
                (REPORTS.parent / "netlist-snapshots/loop_filter.spice").read_bytes()).hexdigest()
        with self.assertRaisesRegex(ValueError, "frozen resized loop filter"):
            probe_inputs(probe, "rerun320")
        with self.assertRaisesRegex(ValueError, "frozen resized loop filter"):
            grid_measurements(self.grid, probe)


if __name__ == "__main__":
    unittest.main()
