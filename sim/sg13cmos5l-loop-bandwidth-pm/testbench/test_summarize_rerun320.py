"""Offline provenance checks for the #320 probe and grid."""
import json
import unittest

from summarize_rerun320 import REPORTS, grid_measurements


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


if __name__ == "__main__":
    unittest.main()
