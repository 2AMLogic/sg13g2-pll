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
CONTROL = BENCH / "reports/sim.otabuf_mc_negative_control.json"
GRID = BENCH / "reports/sim.otabuf_mc.json"
COLLECTED = BENCH / "corners/otabuf-mc"
DOCUMENTED = dict(pins="testbench/pinned-closure.otabuf-mc.csv",
                  probe="reports/sim.otabuf_mc_positive_probe.json",
                  control="reports/sim.otabuf_mc_negative_control.json",
                  grid="reports/sim.otabuf_mc.json")
BINDING_MEASUREMENT = "ofs_off_max_mv_80"
BINDING_CORNER = "mos_ss_mismatch/novdd/125C"


class ProvenanceTests(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory(dir=BENCH)
        self.addCleanup(scratch.cleanup)
        self.out = Path(scratch.name)

    def replay(self, *, out=None, pins=PINS, probe=PROBE, control=CONTROL, grid=GRID):
        return subprocess.run(
            [sys.executable, "-I", "testbench/collect_otabuf_mc.py",
             "--out-dir", str(out or self.out),
             "--pinned-closure", str(pins), f"probe={probe}",
             f"control={control}", f"grid={grid}"],
            cwd=BENCH, capture_output=True, text=True, check=False,
        )

    def assertSameTables(self, out, committed):
        expected = {p.relative_to(committed) for p in committed.rglob("*") if p.is_file()}
        self.assertEqual({p.relative_to(out) for p in out.rglob("*") if p.is_file()}, expected)
        for rel in sorted(expected):
            self.assertEqual((out / rel).read_bytes(), (committed / rel).read_bytes(), str(rel))

    def test_external_out_dir(self):
        with tempfile.TemporaryDirectory() as scratch:
            out = Path(scratch).resolve()
            self.assertFalse(out.is_relative_to(BENCH))
            result = self.replay(out=out, **DOCUMENTED)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn(str(out), result.stdout)
            self.assertSameTables(out, COLLECTED)

    def test_in_bench_out_dir(self):
        result = self.replay(**DOCUMENTED)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(str(self.out.relative_to(BENCH)), result.stdout)
        self.assertNotIn(str(self.out), result.stdout)
        self.assertSameTables(self.out, COLLECTED)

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

    def test_binding_summary_must_match_raw_grid(self):
        report = json.loads(GRID.read_text())
        measurement = next(m for m in report["measurements"] if m["name"] == BINDING_MEASUREMENT)
        summaries = measurement["monte_carlo"]["by_corner"]
        binding = next(s for s in summaries if s["corner_id"] == BINDING_CORNER)
        others = [s for s in summaries if s is not binding]
        for defect, replacement in (
            ("missing", others),
            ("duplicate", summaries + [binding]),
            ("wrong corner", others + [dict(binding, corner_id="unexpected")]),
            ("wrong minimum", others + [dict(binding, min=binding["min"] + 1)]),
            ("wrong maximum", others + [dict(binding, max=83)]),
        ):
            with self.subTest(defect=defect):
                measurement["monte_carlo"]["by_corner"] = replacement
                grid = self.out / "grid.json"
                grid.write_text(json.dumps(report))
                result = self.replay(grid=grid)
                self.assertEqual(result.returncode, 1)
                self.assertIn(BINDING_MEASUREMENT, result.stderr)
                self.assertIn(BINDING_CORNER, result.stderr)
                self.assertFalse((self.out / "summary.json").exists())

    def test_controls_need_every_requested_summary(self):
        for gid, source in (("probe", PROBE), ("control", CONTROL)):
            for defect in ("missing measurement", "duplicate measurement", "missing corner"):
                with self.subTest(report=gid, defect=defect):
                    report = json.loads(source.read_text())
                    summaries = report["measurements"]
                    measurement = next(m for m in summaries if m["name"] == BINDING_MEASUREMENT)
                    if defect == "missing measurement":
                        summaries.remove(measurement)
                    elif defect == "duplicate measurement":
                        summaries.append(measurement)
                    else:
                        measurement["monte_carlo"]["by_corner"] = []
                    modified = self.out / f"{gid}.json"
                    modified.write_text(json.dumps(report))
                    result = self.replay(**{gid: modified})
                    self.assertEqual(result.returncode, 1)
                    self.assertIn(BINDING_MEASUREMENT, result.stderr)
                    self.assertFalse((self.out / "control-check.json").exists())


if __name__ == "__main__":
    unittest.main()
