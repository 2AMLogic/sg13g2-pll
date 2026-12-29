"""Offline RECORD-012 input and resume checks using a tiny model closure."""
import io
import json
import os
from contextlib import redirect_stdout
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import batch_grid_pinned303 as pinned
from stage_pinned_pdk import pinned_closure, write_staged_manifest


class PinnedPhase(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name)
        self.work = root / "work"
        self.phase = self.work / "phase0"
        pdk = root / "pdk"
        ng = pdk / "libs.tech" / "ngspice"
        self.models = ng / "models"
        self.models.mkdir(parents=True)
        (ng / "osdi").mkdir()
        for name in pinned.SEEDS:
            (self.models / name).write_text(".include component.lib\n")
        (self.models / "component.lib").write_text("* original model\n")
        for name in pinned.OSDI:
            (ng / "osdi" / (name + ".osdi")).write_bytes(name.encode())
        reference = root / "reference.csv"
        write_staged_manifest(reference, pinned_closure(pdk, pinned.SEEDS, pinned.OSDI))
        self.enterContext(patch.dict(os.environ, PINNED_PDK=str(pdk)))
        self.enterContext(patch.object(pinned, "GRID_MANIFEST", reference))
        self.enterContext(redirect_stdout(io.StringIO()))
        self.dut = root / "dut_real.spice"
        self.dut.write_text("* original DUT\n")
        self.units = [("test", "* test deck\n.include dut_real.spice\n.end\n", [self.dut])]
        self.render()
        self.unit = self.phase / "out" / "test"
        self.unit.mkdir(parents=True)
        (self.unit / "stdout.bin").write_text("retained output\n")
        self.report = self.phase / "report.json"
        self.hashes = pinned.input_hashes(self.phase)
        self.result = {"id": "test", "status": "pass", "deck_sha256": self.hashes["decks/test.sp"]}
        self.report.write_text(json.dumps({"status": "pass", "units": [self.result]}))

    def render(self, timeout=1800):
        pinned.write_request(self.phase, self.units, timeout)

    def test_unchanged_inputs_resume_with_retained_output(self):
        self.render()
        self.assertEqual(pinned.submission_state(self.phase), "complete")
        self.assertEqual((self.unit / "stdout.bin").read_text(), "retained output\n")
        self.result["status"] = "error"
        self.report.write_text(json.dumps({"status": "error", "units": [self.result]}))
        self.assertEqual(pinned.submission_state(self.phase), "complete")

    def test_changed_pdk_preserves_complete_phase_and_rejects_fresh_render(self):
        before = {p: p.read_bytes() for p in self.phase.rglob("*") if p.is_file()}
        (self.models / "component.lib").write_text("* changed model\n")
        for directory in (self.phase, self.work / "new-phase"):
            with self.subTest(directory=directory), self.assertRaisesRegex(SystemExit, "sha256 differs for models/component.lib"):
                pinned.write_request(directory, self.units)
        self.assertEqual({p: p.read_bytes() for p in self.phase.rglob("*") if p.is_file()}, before)
        self.assertFalse((self.work / "new-phase").exists())

    def test_changed_request_or_dut_cannot_be_paired_with_old_outputs(self):
        with self.assertRaisesRegex(SystemExit, "inputs changed"):
            self.render(timeout=300)
        self.dut.write_text("* changed DUT\n")
        with self.assertRaisesRegex(SystemExit, "inputs changed"):
            self.render()
        self.assertEqual(pinned.input_hashes(self.phase), self.hashes)

    def test_saved_deck_and_manifest_are_verified(self):
        manifest = self.phase / "staged_pdk.sha256.csv"
        original = manifest.read_bytes()
        manifest.write_bytes(original.replace(self.hashes["decks/models/cornerRES.lib"].encode(), b"0" * 64))
        with self.assertRaisesRegex(SystemExit, "sha256 differs"):
            self.render()
        manifest.write_bytes(original)
        deck = self.phase / "decks" / "test.sp"
        deck.write_text("* replaced after the run\n")
        with self.assertRaisesRegex(SystemExit, "inputs changed"):
            self.render()
        self.assertEqual(deck.read_text(), "* replaced after the run\n")

    def test_existing_report_must_identify_the_rendered_units(self):
        for field, replacement in (("id", "other"), ("deck_sha256", "0" * 64)):
            with self.subTest(field=field):
                self.report.write_text(json.dumps({"status": "pass", "units": [dict(self.result, **{field: replacement})]}))
                with self.assertRaises(SystemExit):
                    pinned.submission_state(self.phase)

    def test_legacy_run_needs_unit_input_evidence(self):
        receipt = self.phase / "input_hashes.json"
        receipt.unlink()
        with self.assertRaisesRegex(SystemExit, "no saved input identity"):
            self.render()
        self.assertFalse(receipt.exists())
        inputs = {"dut_real.spice": "0" * 64}
        key = {"deck_sha256": self.result["deck_sha256"], "timeout_s": 1800, "includes": inputs}
        record = self.unit / "unit.json"
        record.write_text(json.dumps({"result": self.result, "key": key}))
        with self.assertRaisesRegex(SystemExit, "unit inputs differ"):
            self.render()
        inputs["dut_real.spice"] = self.hashes["decks/dut_real.spice"]
        record.write_text(json.dumps({"result": self.result, "key": key}))
        self.render()
        self.assertEqual(json.loads(receipt.read_text()), self.hashes)


if __name__ == "__main__":
    unittest.main()
