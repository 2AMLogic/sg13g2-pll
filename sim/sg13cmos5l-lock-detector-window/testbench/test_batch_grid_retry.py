#!/usr/bin/env python3
"""Offline self-test for the shared first-retry path `batch_grid.retry` (issue #610).

    python3 -I test_batch_grid_retry.py

Stdlib `unittest`, offline, no PDK / ngspice / klt: deck and retry-request
GENERATION only.  Each driver is run exactly as its own `run_*.sh` runs it
(`python3 -I <driver> gen|retry`), with a synthetic `stdout.bin` written for
every phase0 unit before phase1 is generated.  Nothing is simulated and no
measurement is claimed.

`retry` is the one first-retry path of the three fleet drivers (run_batch.sh,
run_batch_db36732.sh, run_rerun328.sh).  Before #610 it relaxed a failed
unit's `.options reltol=` line with `trtol=1` and exited 1 when the deck had
none, so an errored phase0 R/C extraction (`op` / `ac`, no such line) stopped
a driver before its first retry was submitted.  The retry mirrors run.sh's
retry `sed`: a transient deck gets `trtol=1`, an extraction deck is
resubmitted as generated.

Run from the repo root:
    python3 -B sim/sg13cmos5l-lock-detector-window/testbench/test_batch_grid_retry.py
"""
import json
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = pathlib.Path(__file__).resolve().parent
DRIVER = HERE / "batch_grid.py"
DB36732 = HERE / "batch_grid_db36732.py"
RERUN328 = HERE / "batch_grid_rerun328.py"
R_NOM, C_XCW, C_XC1 = 2.0e6, 1.691196e-12, 3.382393e-12
R_FAILED, C_FAILED = "R_res_typ_-40", "C_XCW_-40"
TRTOL_LINE = re.compile(r"^(\.options reltol=.*)$", re.M)


def run(script, *args):
    return subprocess.run([sys.executable, "-I", str(script)] + [str(a) for a in args],
                          capture_output=True, text=True, check=False)


def ok(script, *args):
    r = run(script, *args)
    if r.returncode:
        raise AssertionError("%s %s exited %d:\n%s" % (script.name, " ".join(map(str, args)),
                                                      r.returncode, r.stderr))
    return r


def gen_phase0(script, work):
    if script == DB36732:
        ok(script, "src", work)
    ok(script, "gen", work, "phase0")


def synth_phase0(work):
    """A plausible stdout.bin for every phase0 unit, so phase1 can be generated."""
    for uid in json.loads((work / "phase0" / "units.json").read_text()):
        if uid.startswith("R_"):
            text = "rval = %.6e\n" % R_NOM
        else:
            text = "Index   frequency   cnom\n0\t1.000000e+03\t%.6e\n" % (C_XCW if "XCW" in uid else C_XC1)
        out = work / "phase0" / "out" / uid
        out.mkdir(parents=True, exist_ok=True)
        (out / "stdout.bin").write_text(text)


def retry(script, work, phase, status):
    """report.json with `status` ({unit id: pass|error}), then the driver's one retry."""
    (work / phase / "report.json").write_text(
        json.dumps({"units": [{"id": u, "status": s} for u, s in status.items()]}))
    return run(script, "retry", work, phase)


def deck(work, phase, uid, tier=""):
    return (work / (phase + tier) / "decks" / (uid + ".sp")).read_text()


def deck_names(work, phase, tier=""):
    return sorted(p.name for p in (work / (phase + tier) / "decks").iterdir())


def retried(work, phase):
    return json.loads((work / (phase + "_retry") / "units.json").read_text())


class ExtractionDeckRetry(unittest.TestCase):
    """An errored phase0 R/C deck is resubmitted byte for byte, and alone."""

    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.TemporaryDirectory()
        cls.work = pathlib.Path(cls._tmp.name)
        gen_phase0(DRIVER, cls.work)

    @classmethod
    def tearDownClass(cls):
        cls._tmp.cleanup()

    def test_phase0_is_15_extraction_decks_none_with_a_transient_options_line(self):
        found = deck_names(self.work, "phase0")
        self.assertEqual(len(found), 15)
        self.assertEqual(sorted(n[0] for n in found), ["C"] * 6 + ["R"] * 9)
        for name in found:
            with self.subTest(deck=name):
                text = (self.work / "phase0" / "decks" / name).read_text()
                self.assertIsNone(TRTOL_LINE.search(text))
                self.assertIn("\nop\n" if name.startswith("R_") else "\nac dec 5 1k 100k\n", text)

    def test_offline_reproduction_exits_0_and_resubmits_only_the_errored_resistor(self):
        original = self.work / "phase0" / "decks" / (R_FAILED + ".sp")
        before = original.read_bytes()
        r = retry(DRIVER, self.work, "phase0", {R_FAILED: "error"})
        self.assertEqual(r.returncode, 0, r.stderr)
        req = json.loads((self.work / "phase0_retry" / "request.json").read_text())
        self.assertEqual(req["decks"], [{"id": R_FAILED, "deck": "decks/%s.sp" % R_FAILED}])
        self.assertEqual(retried(self.work, "phase0"), [R_FAILED])
        self.assertEqual(deck_names(self.work, "phase0", "_retry"), [R_FAILED + ".sp"])
        self.assertEqual((self.work / "phase0_retry" / "decks" / (R_FAILED + ".sp")).read_bytes(), before)
        self.assertEqual(original.read_bytes(), before)

    def test_errored_capacitor_with_a_passing_sibling_is_resubmitted_alone_byte_for_byte(self):
        for inst in ("C_XCW", "C_XDW.XC1"):
            failed, sibling = inst + "_-40", inst + "_27"
            with self.subTest(unit=failed):
                before = (self.work / "phase0" / "decks" / (failed + ".sp")).read_bytes()
                r = retry(DRIVER, self.work, "phase0", {failed: "error", sibling: "pass"})
                self.assertEqual(r.returncode, 0, r.stderr)
                req = json.loads((self.work / "phase0_retry" / "request.json").read_text())
                self.assertEqual(req["decks"], [{"id": failed, "deck": "decks/%s.sp" % failed}])
                self.assertEqual(retried(self.work, "phase0"), [failed])
                self.assertEqual((self.work / "phase0_retry" / "decks" / (failed + ".sp")).read_bytes(), before)

    def test_extraction_retry_output_names_the_unit_and_claims_no_trtol_retry(self):
        for failed in (R_FAILED, C_FAILED):
            with self.subTest(unit=failed):
                r = retry(DRIVER, self.work, "phase0", {failed: "error"})
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertEqual(r.stderr.count("[solver-retry]"), 1)
                self.assertIn("[solver-retry] %s" % failed, r.stderr)
                self.assertNotIn("trtol=1", r.stderr)

    def test_a_report_with_no_errored_unit_leaves_no_retry_request(self):
        retry(DRIVER, self.work, "phase0", {R_FAILED: "error"})
        self.assertTrue((self.work / "phase0_retry" / "request.json").exists())
        r = retry(DRIVER, self.work, "phase0", {R_FAILED: "pass", C_FAILED: "pass"})
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertFalse((self.work / "phase0_retry" / "request.json").exists())

    def test_every_drivers_phase0_extraction_retry_resubmits_the_deck_unchanged(self):
        for script in (DRIVER, DB36732, RERUN328):
            with tempfile.TemporaryDirectory() as tmp:
                work = pathlib.Path(tmp)
                gen_phase0(script, work)
                self.assertEqual(len(deck_names(work, "phase0")), 15)
                for failed in (R_FAILED, C_FAILED):
                    with self.subTest(driver=script.name, unit=failed):
                        before = (work / "phase0" / "decks" / (failed + ".sp")).read_bytes()
                        r = retry(script, work, "phase0", {failed: "error"})
                        self.assertEqual(r.returncode, 0, r.stderr)
                        self.assertEqual(retried(work, "phase0"), [failed])
                        self.assertEqual((work / "phase0_retry" / "decks" / (failed + ".sp")).read_bytes(), before)


class ResumedWorkdir(unittest.TestCase):
    """A reused WORKDIR never lets an earlier run's retry stand in for this one's.

    No test-side cleanup between runs: `retry` itself must drop the old tier.
    """

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.work = pathlib.Path(self._tmp.name)
        gen_phase0(DRIVER, self.work)

    def tearDown(self):
        self._tmp.cleanup()

    def fake_retry_result(self, uid, status, text):
        """What a completed `submit` of phase0_retry leaves behind."""
        rd = self.work / "phase0_retry"
        (rd / "report.json").write_text(json.dumps({"status": status, "units": [{"id": uid, "status": status}]}))
        (rd / "out" / uid).mkdir(parents=True, exist_ok=True)
        (rd / "out" / uid / "stdout.bin").write_text(text)

    def test_changed_failure_set_gets_a_fresh_request_and_no_old_report(self):
        retry(DRIVER, self.work, "phase0", {R_FAILED: "error"})
        self.fake_retry_result(R_FAILED, "pass", "rval = 2.0e6\n")
        r = retry(DRIVER, self.work, "phase0", {R_FAILED: "pass", C_FAILED: "error"})
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(retried(self.work, "phase0"), [C_FAILED])
        # nothing of run one survives for submit's "already complete" skip
        self.assertFalse((self.work / "phase0_retry" / "report.json").exists())
        self.assertFalse((self.work / "phase0_retry" / "out").exists())
        self.assertFalse((self.work / "phase0_retry" / "decks" / (R_FAILED + ".sp")).exists())

    def test_all_pass_run_reads_its_own_measurement_not_the_old_retry(self):
        retry(DRIVER, self.work, "phase0", {R_FAILED: "error"})
        self.fake_retry_result(R_FAILED, "pass", "rval = 2.0e6\n")
        out = self.work / "phase0" / "out" / R_FAILED
        out.mkdir(parents=True)
        (out / "stdout.bin").write_text("rval = 2.1e6\n")
        r = retry(DRIVER, self.work, "phase0", {R_FAILED: "pass"})
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertFalse((self.work / "phase0_retry").exists())
        sys.path.insert(0, str(HERE))
        try:
            import batch_grid
            text, was_retry = batch_grid.stdout_of(self.work, "phase0", R_FAILED)
        finally:
            sys.path.remove(str(HERE))
        self.assertEqual((text.strip(), was_retry), ("rval = 2.1e6", False))


class TransientDeckRetry(unittest.TestCase):
    """A failed transient deck still gets `trtol=1` on its `.options reltol=` line."""

    FAILED = ["win_mos_tt_res_typ_27c_3.3v_real", "sch_mos_tt_27_3.3"]

    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.TemporaryDirectory()
        cls.work = pathlib.Path(cls._tmp.name)
        ok(DRIVER, "gen", cls.work, "phase0", "--nominal")
        synth_phase0(cls.work)
        ok(DRIVER, "gen", cls.work, "phase1", "--nominal")

    @classmethod
    def tearDownClass(cls):
        cls._tmp.cleanup()

    def test_retry_appends_trtol1_to_the_options_line_and_changes_nothing_else(self):
        original = {u: deck(self.work, "phase1", u) for u in self.FAILED}
        for u, text in original.items():
            with self.subTest(unit=u):
                self.assertIsNotNone(TRTOL_LINE.search(text))
                self.assertNotIn("trtol=", text)
        r = retry(DRIVER, self.work, "phase1", {u: "error" for u in self.FAILED})
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(retried(self.work, "phase1"), self.FAILED)
        for u in self.FAILED:
            with self.subTest(unit=u):
                self.assertEqual(deck(self.work, "phase1", u, "_retry"),
                                 TRTOL_LINE.sub(r"\1 trtol=1", original[u], count=1))
                self.assertIn("[solver-retry] %s failed on the committed .options; retrying with trtol=1" % u,
                              r.stderr)
        self.assertTrue((self.work / "phase1_retry" / "decks" / "dut_real.spice").exists())



class CleanupFailure(unittest.TestCase):
    """A retry tier that cannot be removed stops the driver instead of passing as clean."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.work = pathlib.Path(self._tmp.name)
        gen_phase0(DRIVER, self.work)

    def tearDown(self):
        self._tmp.cleanup()

    def test_unremovable_tier_fails_retry(self):
        # A plain file where the tier directory belongs: rmtree raises
        # NotADirectoryError whatever the uid (no reliance on chmod).
        (self.work / "phase0_retry").write_text("not a directory")
        for status in ({R_FAILED: "error"}, {R_FAILED: "pass"}):
            r = retry(DRIVER, self.work, "phase0", status)
            self.assertNotEqual(r.returncode, 0, status)
            self.assertIn("cannot clear stale phase0_retry", r.stderr)

    def test_absent_tiers_are_fine(self):
        r = retry(DRIVER, self.work, "phase0", {R_FAILED: "pass"})
        self.assertEqual(r.returncode, 0, r.stderr)


if __name__ == "__main__":
    unittest.main()
