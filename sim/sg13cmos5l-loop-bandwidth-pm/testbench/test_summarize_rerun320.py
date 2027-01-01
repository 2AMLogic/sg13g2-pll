"""Offline provenance checks for the #320 probe and grid."""
import hashlib
import json
import unittest

from summarize_rerun320 import DUT_PATH, REPORTS, TEMPERATURE, grid_measurements, probe_inputs, render

CORNERS = REPORTS.parent / "corners"
LOOPS = {83: {"slow": "dr007_slow"}, 79: {b: f"dr008_{b}" for b in TEMPERATURE}}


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

    def test_pinned_probe_accepts_repo_relative_capacitor_card(self):
        probe = json.loads((REPORTS / "sim.rerun320_pinned_probe.json").read_text())
        grid = json.loads((REPORTS / "sim.rerun320_pinned_bundles.batch.json").read_text())
        cap_card, = (entry for entry in probe["environment"]["netlist_closure"]
                     if entry["scope"] == "external")
        cap_card.update(scope="repo", path="pdk/ihp-sg13cmos5l/libs.tech/ngspice/models/cap_cmomi.lib")
        self.assertEqual(len(grid_measurements(grid, probe, "rerun320_pinned")), 36)

    def test_probe_requires_staged_capacitor_card(self):
        for campaign in ("rerun320", "rerun320_pinned"):
            probe = json.loads((REPORTS / f"sim.{campaign}_probe.json").read_text())
            closure = probe["environment"]["netlist_closure"]
            cap_card, = (entry for entry in closure if entry["scope"] == "external")
            other_entries = [entry for entry in closure if entry != cap_card]
            cases = {
                "missing": [],
                "worker-resolved": [{
                    "target": "$PDK_ROOT/ihp-sg13cmos5l/libs.tech/ngspice/models/cap_cmomi.lib",
                    "unhashed_reason": "env_var",
                    "sha256": None,
                }],
                "wrong digest": [{**cap_card, "sha256": "0" * 64}],
                "wrong name": [{**cap_card, "scope": "repo", "path": "pdk/other.lib"}],
            }
            for name, entries in cases.items():
                with self.subTest(campaign=campaign, case=name):
                    probe["environment"]["netlist_closure"] = other_entries + entries
                    with self.assertRaisesRegex(ValueError, "expected one staged cap_cmomi"):
                        probe_inputs(probe, campaign)

    def test_invalid_measurement_is_rejected(self):
        cases = {"failed": lambda m, other: m.update(status="fail"),
                 "nonfinite": lambda m, other: m.update(value=float("nan")),
                 "duplicate": lambda m, other: m.update(name=other)}
        for name, change in cases.items():
            with self.subTest(case=name):
                grid = json.loads(json.dumps(self.grid))
                measurements = next(c for c in grid["corners"] if c["process"] == "typ")["measurements"]
                change(measurements[0], measurements[1]["name"])
                with self.assertRaises(ValueError) as caught:
                    grid_measurements(grid)
                self.assertTrue(str(caught.exception).startswith("('typ', "), caught.exception)
                self.assertIn("invalid or duplicate measurement", str(caught.exception))


class TestRender(unittest.TestCase):
    def measurement_columns(self, fc, pm):
        values = {("slow", "fc_hz_dr007_slow"): fc, ("slow", "pm_deg_dr007_slow"): pm}
        _, data = render(83, LOOPS[83], values, "rerun320")
        return data.decode().rstrip("\n").splitlines()[-1].split(",")[9:]

    def test_verdicts_compare_raw_values_at_both_rounding_boundaries(self):
        ceiling = "4.500000e+05"
        self.assertEqual(self.measurement_columns(449999.96, 50.0),
                         ["4.500000e+05", "50.000", ceiling, "yes", "yes"])
        self.assertEqual(self.measurement_columns(450000.0, 50.0),
                         ["4.500000e+05", "50.000", ceiling, "no", "yes"])
        self.assertEqual(self.measurement_columns(440000.0, 44.9996),
                         ["4.400000e+05", "45.000", ceiling, "yes", "no"])
        self.assertEqual(self.measurement_columns(440000.0, 45.0),
                         ["4.400000e+05", "45.000", ceiling, "yes", "yes"])

    def test_archived_grids_reproduce_the_committed_csvs(self):
        for campaign in ("rerun320", "rerun320_pinned"):
            probe = json.loads((REPORTS / f"sim.{campaign}_probe.json").read_text())
            grid = json.loads((REPORTS / f"sim.{campaign}_bundles.batch.json").read_text())
            values = grid_measurements(grid, probe, campaign)
            for issue, loops in LOOPS.items():
                with self.subTest(campaign=campaign, issue=issue):
                    path, data = render(issue, loops, values, campaign)
                    self.assertEqual(data, path.read_bytes())
                    self.assertNotIn(b"\r", data)
                    lines = data.decode().splitlines()
                    self.assertEqual(len(lines), 1 + len(loops))
                    with (CORNERS / f"results_resized_issue{issue}_finetrim.csv").open(newline="") as fh:
                        original = fh.read().splitlines()
                    self.assertEqual(lines[0], original[0])
                    self.assertEqual([line.split(",")[:9] for line in lines[1:]],
                                     [line.split(",")[:9] for line in original[1:]])


if __name__ == "__main__":
    unittest.main()
