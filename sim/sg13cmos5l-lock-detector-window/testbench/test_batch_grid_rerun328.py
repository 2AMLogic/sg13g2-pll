#!/usr/bin/env python3
"""Self-test for the rerun328 profile's template lookup (issue #603).

    python3 -I test_batch_grid_rerun328.py

Stdlib `unittest`, offline, no PDK / ngspice / klt: deck GENERATION only.
Each driver is run exactly as its own `run_*.sh` runs it (`python3 -I <driver>
gen|retry|retry2`), with a synthetic `stdout.bin` written for every unit of
phase0 and phase1 between phases, so phase2 has R, C and twin_r to size its
decks from.  Nothing is simulated and no measurement is claimed.

The load-bearing property (issue #603): `batch_grid_rerun328.py` must route
BOTH deck-generation paths -- the renderer (`batch_grid.render`) and the
ladder-point generator (`gen_lock_ladder.py gen --template`) -- through ONE
template lookup.  Before the fix the profile swapped `batch_grid.HERE` only
for the duration of `render`, so its 162 initial point decks silently picked
up HEAD's `itl4=5000 gmin=1e-11` (#66) -- the solver settings RECORD-010
reserves for the second-tier retry -- while its 18 recovery decks used the
archived `07e1866` copies that lack them.

Run from the repo root:
    python3 -B sim/sg13cmos5l-lock-detector-window/testbench/test_batch_grid_rerun328.py
"""
import json
import pathlib
import re
import subprocess
import sys
import tempfile
import unittest

HERE = pathlib.Path(__file__).resolve().parent
DRIVER = HERE / "batch_grid.py"
PROFILE = HERE / "batch_grid_rerun328.py"
ARCHIVED = HERE / "rerun328"
RETRY1 = "trtol=1"
RETRY2 = "trtol=1 itl4=5000 gmin=1e-11"
RECOVERY, POINT = "tb_lock_recovery.sp.tmpl", "tb_lock_ladder_point.sp.tmpl"
STANDARD_ONLY = ("tb_extract_r.sp.tmpl", "tb_extract_c.sp.tmpl",
                 "tb_window.sp.tmpl", "tb_schmitt_hyst.sp.tmpl")
R_NOM, C_XCW, C_XC1, TWIN_R, TWIN_F = 2.0e6, 1.691196e-12, 3.382393e-12, 1.0e-8, 4.5e-9


def run(script, *args):
    r = subprocess.run([sys.executable, "-I", str(script)] + [str(a) for a in args],
                       capture_output=True, text=True, check=False)
    if r.returncode:
        raise AssertionError("%s %s exited %d:\n%s" % (script.name, " ".join(map(str, args)),
                                                      r.returncode, r.stderr))
    return r.stderr


def synth(work, phase):
    """A plausible stdout.bin for every unit of PHASE (the next phase's gen inputs)."""
    for i, uid in enumerate(json.loads((work / phase / "units.json").read_text())):
        if uid.startswith("R_"):
            text = "rval = %.6e\n" % (R_NOM * (1.0 + 0.01 * i))
        elif uid.startswith("C_"):
            c = C_XCW if uid.startswith("C_XCW_") else C_XC1
            text = "Index   frequency   cnom\n0\t1.000000e+03\t%.6e\n" % c
        elif uid.startswith("win_"):
            text = "twin_r = %.6e\ntwin_f = %.6e\n" % (TWIN_R * (1.0 + 0.001 * i), TWIN_F)
        else:
            text = ""  # schmitt / tstep decks feed no generator
        out = work / phase / "out" / uid
        out.mkdir(parents=True, exist_ok=True)
        (out / "stdout.bin").write_text(text)


def generate(script, work, *extra):
    """gen phase0 -> phase1 -> phase2 under `script`, synthesizing between phases."""
    for phase in ("phase0", "phase1", "phase2"):
        run(script, "gen", work, phase, *extra)
        synth(work, phase)


def options(text):
    m = re.search(r"^\.options reltol=.*$", text, re.M)
    return m.group(0) if m else None


def template_options(name, directory=ARCHIVED):
    return options((directory / name).read_text())


def lookup(script, name):
    """The template path `script`'s own driver process resolves for `name`."""
    code = ("import sys; sys.path.insert(0, %r); import %s as m; "
            "bg = getattr(m, 'bg', m); print(bg.template_path(%r))" % (str(HERE), script.stem, name))
    return pathlib.Path(subprocess.check_output([sys.executable, "-I", "-c", code], text=True).strip())


class Rerun328TemplateLookup(unittest.TestCase):
    """The profile's decks are generated once (class scope): the retry test adds
    report.json files and sibling `<phase>_retry*` directories beside them and
    never touches phase2/decks."""

    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.TemporaryDirectory()
        cls.work = pathlib.Path(cls._tmp.name)
        generate(PROFILE, cls.work)

    @classmethod
    def tearDownClass(cls):
        cls._tmp.cleanup()

    def deck(self, phase, uid, tier=""):
        return (self.work / (phase + tier) / "decks" / (uid + ".sp")).read_text()

    def retry_tiers(self, phase, uid):
        source = self.work / phase
        for tier in ("retry", "retry2"):
            (source / "report.json").write_text(json.dumps({"units": [{"id": uid, "status": "error"}]}))
            stderr = run(PROFILE, tier, self.work, phase)
            source = self.work / (phase + "_" + tier)
            yield source / "decks", stderr

    def test_extraction_retries_report_the_unchanged_deck(self):
        uid = "R_res_typ_-40"
        name = uid + ".sp"
        original = (self.work / "phase0" / "decks" / name).read_bytes()
        for decks, stderr in self.retry_tiers("phase0", uid):
            with self.subTest(tier=decks.parent.name):
                self.assertEqual((decks / name).read_bytes(), original)
                self.assertIn(uid, stderr)
                self.assertIn("deck unchanged", stderr)
                self.assertNotRegex(stderr, r"trtol=|itl4=|gmin=")

    def test_window_retries_accumulate_options_and_stage_the_dut(self):
        uid = "win_mos_tt_res_typ_27c_3.3v_real"
        original = options(self.deck("phase1", uid))
        dut = (self.work / "phase1" / "decks" / "dut_real.spice").read_bytes()
        for (decks, stderr), added in zip(self.retry_tiers("phase1", uid), (RETRY1, RETRY2)):
            with self.subTest(tier=decks.parent.name):
                self.assertEqual(options((decks / (uid + ".sp")).read_text()), original + " " + added)
                self.assertIn("retrying with " + added, stderr)
                self.assertEqual((decks / "dut_real.spice").read_bytes(), dut)

    def test_lookup_is_one_function_and_the_default_is_the_standard_directory(self):
        for name in (RECOVERY, POINT) + STANDARD_ONLY:
            self.assertEqual(lookup(DRIVER, name), HERE / name)

    def test_profile_selects_the_archived_copy_when_present_and_standard_otherwise(self):
        for name in (RECOVERY, POINT):
            self.assertEqual(lookup(PROFILE, name), ARCHIVED / name)
        for name in STANDARD_ONLY:
            self.assertEqual(lookup(PROFILE, name), HERE / name)

    def test_profile_point_decks_carry_the_archived_options(self):
        decks = sorted((self.work / "phase2" / "decks").glob("lad_*_pt*.sp"))
        self.assertEqual(len(decks), 162)
        want = template_options(POINT)
        self.assertNotIn("itl4", want)
        self.assertEqual([d.name for d in decks if options(d.read_text()) != want], [])

    def test_profile_recovery_decks_carry_the_archived_options(self):
        decks = sorted((self.work / "phase2" / "decks").glob("lad_*_base.sp"))
        self.assertEqual(len(decks), 18)
        want = template_options(RECOVERY)
        self.assertNotIn("itl4", want)
        self.assertEqual([d.name for d in decks if options(d.read_text()) != want], [])

    def test_default_driver_decks_carry_the_head_templates_options(self):
        with tempfile.TemporaryDirectory() as tmp:
            work = pathlib.Path(tmp)
            generate(DRIVER, work, "--nominal")
            decks = work / "phase2" / "decks"
            for pattern, n, name in (("lad_*_pt*.sp", 21, POINT), ("lad_*_base.sp", 1, RECOVERY)):
                found = sorted(decks.glob(pattern))
                self.assertEqual(len(found), n)
                want = template_options(name, HERE)
                self.assertEqual(want, ".options reltol=1e-3 abstol=1e-10 vntol=1e-5 chgtol=1e-13 "
                                       "itl4=5000 gmin=1e-11")
                self.assertEqual([d.name for d in found if options(d.read_text()) != want], [])

    def test_second_tier_retry_adds_the_documented_solver_settings(self):
        base = "lad_mos_tt_res_typ_27c_3.3v_3p5MHz_real"
        failed = [base + "_base", base + "_pt04"]
        initial = {u: self.deck("phase2", u) for u in failed}
        errored = {"status": "error", "units": [{"id": u, "status": "error"} for u in failed]}
        (self.work / "phase2" / "report.json").write_text(json.dumps(errored))

        run(PROFILE, "retry", self.work, "phase2")
        self.assertEqual(json.loads((self.work / "phase2_retry" / "units.json").read_text()), failed)
        for u in failed:
            with self.subTest(tier="retry", unit=u):
                text = self.deck("phase2", u, "_retry")
                self.assertEqual(options(text), options(initial[u]) + " " + RETRY1)
                self.assertEqual(text, re.sub(r"^(\.options reltol=.*)$", r"\1 " + RETRY1,
                                              initial[u], count=1, flags=re.M))
        (self.work / "phase2_retry" / "report.json").write_text(json.dumps(errored))

        run(PROFILE, "retry2", self.work, "phase2")
        self.assertEqual(json.loads((self.work / "phase2_retry2" / "units.json").read_text()), failed)
        for u in failed:
            with self.subTest(tier="retry2", unit=u):
                text = self.deck("phase2", u, "_retry2")
                line = options(text)
                self.assertEqual(line, options(initial[u]) + " " + RETRY2)
                self.assertEqual(line.count("trtol=1"), 1)
                self.assertEqual(line.count("itl4=5000"), 1)
                self.assertEqual(line.count("gmin=1e-11"), 1)
                self.assertEqual([l for l in text.splitlines() if not l.startswith(".options")],
                                 [l for l in initial[u].splitlines() if not l.startswith(".options")])
                self.assertTrue((self.work / "phase2_retry2" / "decks" / "dut_real.spice").exists())


if __name__ == "__main__":
    unittest.main()
