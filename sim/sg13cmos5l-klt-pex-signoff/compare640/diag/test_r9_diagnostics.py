"""Regression tests for RECORD-009's control runner and probe diagnostics."""
import contextlib
import csv
import gzip
import hashlib
import io
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import make_hot_probes
import modulus_path
import replay_probes
import settled_counts

R9 = Path(__file__).resolve().parents[2] / "compare640-r9"
UNIT = "n127_mos_tt_125c_3v3_f0640"


class SettledControls(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name)
        self.stage = self.root / "extracted"
        self.decks = self.stage / "decks"
        self.decks.mkdir(parents=True)
        shutil.copyfile(R9 / "extracted" / "decks" / f"{UNIT}.sp",
                        self.decks / f"{UNIT}.sp")
        shutil.copyfile(R9 / "extracted" / "manifest.json",
                        self.stage / "manifest.json")
        self.pdk = self.root / "pinned"
        ng = self.pdk / "libs.tech" / "ngspice"
        (ng / "models").mkdir(parents=True)
        (ng / "osdi").mkdir()
        model = ng / "models" / "cornerMOShv.lib"
        model.write_text("* test model\n")
        for name in settled_counts.OSDI:
            (ng / "osdi" / f"{name}.osdi").write_bytes(b"test OSDI")
        with (self.stage / "staged_pdk.sha256.csv").open("w", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(["staged_name", "source_path", "sha256"])
            writer.writerow(["models/cornerMOShv.lib", str(model),
                             hashlib.sha256(model.read_bytes()).hexdigest()])
        self.out = self.root / "runs"
        self.asis = self.root / "asis.spice"
        self.asis.write_text("* as extracted")
        self.sized = self.root / "sized.spice"
        self.sized.write_text("* sized control")
        self.logs = {
            self.asis.read_text(): gzip.decompress(
                (R9 / "diag/settled/asis.stdout.log.gz").read_bytes()).decode(),
            self.sized.read_text(): gzip.decompress(
                (R9 / "diag/settled/path-1p25.stdout.log.gz").read_bytes()).decode(),
        }

    def run_control(self, dut, pinned=None):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            settled_counts.main([
                "--compare640", str(self.root), "--leg", "extracted",
                "--unit", UNIT, "--pinned-pdk", str(pinned or self.pdk),
                "--out", str(self.out), "--dut", f"same={dut}",
            ])
        return output.getvalue()

    def test_repeated_name_runs_the_requested_dut(self):
        def simulate(args, *, cwd, stdout, stderr):
            stdout.write(self.logs[(cwd / "divider_chain.spice").read_text()])
            return subprocess.CompletedProcess(args, 0)

        with patch.object(settled_counts.subprocess, "run", side_effect=simulate) as run:
            self.assertIn("verdict=exact", self.run_control(self.sized))
            self.assertIn("verdict=miscount", self.run_control(self.asis))
            self.assertEqual(run.call_count, 2)
            self.assertEqual((self.out / "same" / "divider_chain.spice").read_text(),
                             self.asis.read_text())
            with self.assertRaises(SystemExit):
                self.run_control(self.asis, self.root / "missing-pdk")
            self.assertEqual(run.call_count, 2)


class ModulusTiming(unittest.TestCase):
    def test_archived_waveform_and_delayed_toggle(self):
        archive = R9 / "diag/modulus"
        with tempfile.TemporaryDirectory() as scratch:
            waves = Path(scratch) / "waves.txt"
            waves.write_bytes(gzip.decompress(next(archive.glob("*.txt.gz")).read_bytes()))
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                modulus_path.analyze(waves)
            self.assertEqual(output.getvalue(), (archive / "summary.txt").read_text())
            times, columns = modulus_path.columns(waves)

        # Advance the failing Q pulse by 78 samples (1560 ps), so Q rises
        # about 900 ps after the expected edge, within its CKIN cycle.
        ck1 = columns["ck1"]
        for index, time in enumerate(times):
            if 503.2e-9 <= time <= 505.2e-9:
                ck1[index] = ck1[index + 78]
        output = io.StringIO()
        with patch.object(modulus_path, "columns", return_value=(times, columns)):
            with contextlib.redirect_stdout(output):
                modulus_path.analyze(waves)
        self.assertIn("within the next CKIN cycle", output.getvalue())
        self.assertNotIn("missed", output.getvalue())


class HotProbes(unittest.TestCase):
    def test_fractional_frequencies_have_distinct_decks(self):
        with tempfile.TemporaryDirectory() as scratch:
            out = Path(scratch)
            with contextlib.redirect_stdout(io.StringIO()):
                make_hot_probes.main([
                    "--compare640", str(R9), "--out", scratch, "--tag", "sweep",
                    "--legs", "extracted", "--words", "64",
                    "--freqs-mhz", "640,650.25,650.75,672",
                ])
            self.assertEqual({p.name for p in out.glob("*.sp")}, {
                "waves-extracted-125c-sweep.sp",
                "waves-extracted-125c-f650.25-sweep.sp",
                "waves-extracted-125c-f650.75-sweep.sp",
                "waves-extracted-125c-f0672-sweep.sp",
            })
            for mhz in (650.25, 650.75):
                deck = (out / f"waves-extracted-125c-f{mhz}-sweep.sp").read_text()
                self.assertIn(f"{1 / (mhz * 1e6):.7e})", deck)

    def test_invalid_frequency_rejected_before_rendering(self):
        with tempfile.TemporaryDirectory() as scratch:
            with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                make_hot_probes.main([
                    "--compare640", str(R9), "--out", scratch, "--tag", "sweep",
                    "--legs", "extracted", "--words", "64", "--freqs-mhz", "640,nan",
                ])
            self.assertEqual(list(Path(scratch).iterdir()), [])


class ProbeReplay(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.scratch = Path(scratch.name)
        self.out = self.scratch / "replay"
        self.out.mkdir()
        self.staged = {}

        def simulate(args, *, cwd, stdout, stderr):
            deck = cwd / args[-1]
            include = next(line for line in deck.read_text().splitlines()
                           if line.startswith(".include "))
            self.staged[deck.name] = cwd / include.removeprefix(".include ")
            deck.with_suffix(".txt").write_text("test waveform\n")
            return subprocess.CompletedProcess(args, 0)

        mock = patch.object(replay_probes.subprocess, "run", side_effect=simulate)
        self.simulate = mock.start()
        self.addCleanup(mock.stop)

    def render(self, dut, archive=R9):
        with contextlib.redirect_stdout(io.StringIO()):
            make_hot_probes.main([
                "--compare640", str(archive), "--out", str(self.scratch), "--tag", "r8fine",
                "--legs", "extracted", "--words", "64", "--dut", f"extracted={dut}",
            ])
        return self.scratch / "waves-extracted-125c-r8fine.sp"

    def replay(self, deck, archive=R9):
        with contextlib.redirect_stdout(io.StringIO()):
            replay_probes.replay(deck, self.out, archive)

    def assert_staged_dut(self, deck, dut):
        self.assertEqual(hashlib.sha256(self.staged[deck.name].read_bytes()).digest(),
                         hashlib.sha256(dut.read_bytes()).digest())

    def test_generated_probe_preserves_selected_dut(self):
        dut = R9 / "diag/r8-fine/dut-size1.1.spice"
        deck = self.render(dut)
        self.replay(deck)
        self.assert_staged_dut(deck, dut)

    def test_generated_override_can_have_the_standard_dut_basename(self):
        dut = self.scratch / "divider_chain.spice"
        shutil.copyfile(R9 / "diag/r8-fine/dut-size1.1.spice", dut)
        deck = self.render(dut)
        self.replay(deck)
        self.assert_staged_dut(deck, dut)

    def test_relocated_archived_probes_preserve_their_distinct_duts(self):
        for series, tag in (("r8-fine", "r8fine"), ("size", "r9")):
            source = R9 / "diag" / series / f"waves-extracted-125c-size1.1-{tag}.sp"
            self.replay(Path(shutil.copyfile(source, self.scratch / source.name)))
        for series, tag in (("r8-fine", "r8fine"), ("size", "r9")):
            deck = self.scratch / f"waves-extracted-125c-size1.1-{tag}.sp"
            self.assert_staged_dut(deck, R9 / "diag" / series / "dut-size1.1.spice")

    def test_relocated_r8_probe_resolves_recorded_scratch_include(self):
        archive = R9.with_name("compare640-r8")
        series = archive / "diag/size"
        name = "waves-extracted-125c-size1.25-r8.sp"
        deck = Path(shutil.copyfile(series / name, self.scratch / name))
        self.replay(deck, archive)
        self.assert_staged_dut(deck, series / "dut-size1.25.spice")

    def test_missing_include_stops_before_simulation(self):
        selected = self.scratch / "external" / "dut-size1.1.spice"
        selected.parent.mkdir()
        shutil.copyfile(R9 / "diag/r8-fine/dut-size1.1.spice", selected)
        deck = self.render(selected)
        selected.unlink()
        with self.assertRaisesRegex(SystemExit, r"external/dut-size1\.1\.spice"):
            self.replay(deck)
        self.simulate.assert_not_called()

    def test_missing_override_with_matching_archive_suffix(self):
        comparison = self.scratch / R9.name
        selected = comparison / "diag/size/dut-size1.1.spice"
        selected.parent.mkdir(parents=True)
        shutil.copyfile(R9 / "diag/r8-fine/dut-size1.1.spice", selected)
        deck = self.render(selected)
        self.replay(deck)
        self.assert_staged_dut(deck, selected)
        comparison.rename(self.scratch / "moved")
        with self.assertRaisesRegex(SystemExit, r"dut-size1\.1\.spice"):
            self.replay(deck)
        self.assertEqual(self.simulate.call_count, 1)

    def test_modified_generated_dut_stops_before_simulation(self):
        selected = self.scratch / "dut-size1.1.spice"
        shutil.copyfile(R9 / "diag/r8-fine/dut-size1.1.spice", selected)
        deck = self.render(selected)
        shutil.copyfile(R9 / "diag/size/dut-size1.1.spice", selected)
        with self.assertRaisesRegex(SystemExit, "SHA-256"):
            self.replay(deck)
        self.simulate.assert_not_called()

    def test_generated_probe_relocates_with_identical_dut(self):
        archive = shutil.copytree(R9, self.scratch / R9.name)
        relative = Path("diag/r8-fine/dut-size1.1.spice")
        deck = self.render(archive / relative, archive=archive)
        moved = archive.rename(self.scratch / "sized-candidate")
        self.replay(deck, moved)
        self.assert_staged_dut(deck, moved / relative)
        shutil.copyfile(moved / "diag/size/dut-size1.1.spice", moved / relative)
        with self.assertRaisesRegex(SystemExit, "SHA-256"):
            self.replay(deck, moved)
        self.assertEqual(self.simulate.call_count, 1)

    def test_renamed_archives_resolve_recorded_duts(self):
        for source in (R9.with_name("compare640-r8"), R9):
            archive = shutil.copytree(source, self.scratch / f"relocated-{source.name}")
            for original in sorted(source.glob("diag/**/waves-*.sp")):
                with self.subTest(deck=original.relative_to(source)):
                    deck = archive / original.relative_to(source)
                    include = Path(next(line.removeprefix(".include ")
                                        for line in original.read_text().splitlines()
                                        if line.startswith(".include ")))
                    # Standard includes lie under <leg>/decks. All historical
                    # sized controls are archived beside their probe decks.
                    dut = (source / Path(*include.parts[-3:])
                           if include.name == "divider_chain.spice" else original.parent / include.name)
                    self.replay(deck, archive)
                    self.assert_staged_dut(deck, dut)
        self.assertEqual(self.simulate.call_count, 57)

    def test_archived_dut_mismatch_stops_before_simulation(self):
        archive = shutil.copytree(R9, self.scratch / R9.name)
        deck = archive / "diag/size/waves-extracted-125c-size1.1-r9.sp"
        shutil.copyfile(archive / "diag/r8-fine/dut-size1.1.spice",
                        archive / "diag/size/dut-size1.1.spice")
        with self.assertRaisesRegex(SystemExit, "SHA-256"):
            self.replay(deck, archive)
        self.simulate.assert_not_called()

    def test_historical_deck_must_match_archive(self):
        archive = shutil.copytree(R9, self.scratch / R9.name)
        relative = Path("diag/waves-extracted-125c-r9.sp")
        with (archive / relative).open("a") as stream:
            stream.write("* changed archived deck\n")
        with self.assertRaisesRegex(SystemExit, "archived deck"):
            self.replay(R9 / relative, archive)
        self.simulate.assert_not_called()


if __name__ == "__main__":
    unittest.main()
