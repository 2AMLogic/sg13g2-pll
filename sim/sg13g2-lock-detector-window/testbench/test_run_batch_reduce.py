#!/usr/bin/env python3
"""Offline self-test for the device-extraction, Schmitt and timestep rows of
`run_batch.py reduce` (issues #612, #615).

    python3 -I test_run_batch_reduce.py

Stdlib `unittest`, offline, no PDK / ngspice / klt: deck RENDERING and CSV
REDUCTION only.  Stage 1 is rendered exactly as the RECORD-002 replay renders
it (`python3 -I run_batch.py stage1 --work W`), which also writes the batch
manifest `W/stage1/meta.json`; a synthetic `stdout.bin` is then written for
every unit.  `reduce` runs against a scratch `corners/`, so the committed
measurements are never opened for writing.  Nothing is simulated and no
measurement is claimed.

The load-bearing property (issue #612): the `schmitt_*` and
`tstep_convergence_*` rows follow the S and T entries the generator SAVED in
meta.json -- one row per entry, in generated order, each read through its
saved ID and the retry lookup.  Before the fix the reducer rebuilt both grids
from its own copies of the corner lists, so a submitted corner missing from
the copy dropped silently out of the CSV, and a corner present only in the
copy produced an NA row for a deck the campaign never requested.

The capacitor rows of `rc_extract_*` follow the same rule (issue #615): one
row per C entry saved in meta.json, in generated order, written from the
entry's saved instance, corner, temperature and geometry.  Before the fix the
writer rebuilt the capacitor grid from the driver's own lists, so a saved
entry outside them was dropped and the entry it replaced came out as NA.

Stage 2 is not under test: an empty `stage2/plan.json` leaves its CSVs
header-only apart from the ladder's per-corner NA rows.  SCHMITT_AXES and
TSTEP_AXES spell run.sh's two grids as the campaign submitted them (the order
each CSV must keep); S_ADDED and T_ADDED sit beyond them, at coordinates only
the manifest knows.

Run from the repo root:
    python3 -B sim/sg13g2-lock-detector-window/testbench/test_run_batch_reduce.py
"""
import contextlib
import importlib.util
import io
import itertools
import json
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True

HERE = pathlib.Path(__file__).resolve().parent
DRIVER = HERE / "run_batch.py"
SFX = "_resized_rerun236"
SCHMITT, TSTEP = "schmitt" + SFX + ".csv", "tstep_convergence" + SFX + ".csv"
SCHMITT_HEADER = ("mos_corner,temp_c,vsup_v,vth_rising_v,vth_falling_v,hysteresis_v,"
                  "hysteresis_pct_of_vdd")
TSTEP_HEADER = "mos_corner,res_corner,cap_corner,temp_c,tstep,twin_r_s"
SCHMITT_AXES = (("mos_tt", "mos_ss", "mos_ff", "mos_sf", "mos_fs"),
                ("-40", "27", "125"), ("2.97", "3.3", "3.63"))
TSTEP_AXES = (("20p", "5p", "1.25p"),
              (("mos_tt", "res_typ", "cap_typ", "27"), ("mos_ss", "res_wcs", "cap_wcs", "125"),
               ("mos_ff", "res_bcs", "cap_bcs", "-40"), ("mos_sf", "res_typ", "cap_typ", "27")))
S_ADDED = ("S_mos_tt_m40_3.0", ("mos_tt", "-40", "3.0"))
S_ADDED_ROW = "mos_tt,-40,3.0,2.500000e+00,5.000000e-01,2.000000e+00,66.6667"
T_ADDED = ("T_mos_tt_res_typ_cap_typ_27_2p", ("mos_tt", "res_typ", "cap_typ", "27", "2p"))
T_ADDED_ROW = "mos_tt,res_typ,cap_typ,27,2p,1.234560e-09"
RC = "rc_extract" + SFX + ".csv"
RC_HEADER = "kind,instance,corner,temp_c,w,l,m,value,source"
COMMITTED_RC = HERE.parent / "corners" / RC
C_REPLACED = ("C_XDW.XC1_cap_typ_27", "C_deck0042", ("XDW.XC1", "cap_typ", "50", "2u", "1u"))
C_REPLACED_ROW = "C,XDW.XC1(cap_cmim),cap_typ,50,2u,1u,1,1.234560e-12,ngspice-subckt"


def schmitt_points():
    return list(itertools.product(*SCHMITT_AXES))


def tstep_points():
    return [c[1] + (c[0],) for c in itertools.product(*TSTEP_AXES)]


def schmitt_grid():
    return ["%s,%s,%s" % c for c in schmitt_points()]


def tstep_grid():
    return ["%s,%s,%s,%s,%s" % c for c in tstep_points()]


def schmitt_stdout(k):
    """Distinct trip points for the k-th Schmitt unit, in ngspice's `meas` shape."""
    return "vth_up = %.6e\nvth_dn = %.6e\n" % (1.0 + 0.01 * (k % 40), 1.0 - 0.01 * (k % 30))


def tstep_stdout(k):
    return "twin_r = %.6e\n" % (1.0e-8 * (1.0 + 0.01 * k))


def cap_stdout(value):
    """One extracted capacitance, in ngspice's `print cval` shape."""
    return "Index   frequency   cnom\n0\t1.000000e+03\t%s\n" % value


def scalars(text):
    return [line.split("=")[1].strip() for line in text.splitlines()]


def manifest(work):
    return json.loads((work / "stage1" / "meta.json").read_text())


def write_manifest(work, meta):
    (work / "stage1" / "meta.json").write_text(json.dumps(meta, indent=1))


def stdout_path(work, tier, uid):
    return work / "stage1" / tier / uid / "stdout.bin"


def write_stdout(work, tier, uid, text):
    out = stdout_path(work, tier, uid)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text)


def synth(work):
    """A plausible stdout.bin for every stage-1 unit, distinct per Schmitt and
    timestep unit so a row can be traced to the deck that produced it."""
    k = {"S": 0, "T": 0}
    for uid, m in manifest(work).items():
        if m[0] in k:
            k[m[0]] += 1
            text = (schmitt_stdout if m[0] == "S" else tstep_stdout)(k[m[0]])
        elif m[0] == "R":
            text = "rval = 1.619363e+06\n"
        elif m[0] == "C":
            text = "Index   frequency   cnom\n0\t1.000000e+03\t1.691196e-12\n"
        else:
            text = "twin_r = 6.027120e-09\ntwin_f = 5.240948e-09\n"
        write_stdout(work, "out", uid, text)


def committed_rc():
    """The committed rc_extract values, keyed by (kind, instance, corner, temp)."""
    rows = [r.split(",") for r in COMMITTED_RC.read_text().splitlines()[1:]]
    return {tuple(r[:4]): r[7] for r in rows}


def rc_synth(work):
    """Every R and C unit's committed value as its stdout.bin, written under
    the ID the manifest saved for it."""
    values = committed_rc()
    for uid, m in manifest(work).items():
        if m[0] == "R":
            v = values[("R", "XRPU(rhigh)", m[1], m[2])]
            write_stdout(work, "out", uid, "rval = %s\n" % v)
        elif m[0] == "C":
            v = values[("C", m[1] + "(cap_cmim)", m[2], m[3])]
            write_stdout(work, "out", uid, cap_stdout(v))


def insert_after(work, anchor, uid, coords):
    """Add one entry to the manifest right after ANCHOR, as a re-render would."""
    meta = manifest(work)
    out = {}
    for u, m in meta.items():
        out[u] = m
        if u == anchor:
            out[uid] = [u[0]] + list(coords)
    write_manifest(work, out)


def replace_entry(work, old, uid, coords):
    """Replace one manifest entry in place, as a re-render at new coordinates would."""
    out = {}
    for u, m in manifest(work).items():
        if u == old:
            out[uid] = [u[0]] + list(coords)
        else:
            out[u] = m
    write_manifest(work, out)


def render_stage1(work):
    r = subprocess.run([sys.executable, "-B", "-I", str(DRIVER), "stage1", "--work", str(work)],
                       capture_output=True, text=True, check=False)
    if r.returncode:
        raise AssertionError("stage1 exited %d:\n%s%s" % (r.returncode, r.stdout, r.stderr))


class ManifestDrivenRows(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        root = pathlib.Path(self._tmp.name)
        self.work, self.corners = root / "work", root / "corners"
        render_stage1(self.work)
        synth(self.work)
        (self.work / "stage2").mkdir()
        (self.work / "stage2" / "plan.json").write_text(json.dumps({"ladder": {}, "diag": {}}))

    def tearDown(self):
        self._tmp.cleanup()

    def run_reduce(self):
        """The documented `reduce` step, writing into the scratch corners/."""
        spec = importlib.util.spec_from_file_location("run_batch", DRIVER)
        driver = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(driver)
        driver.CORNERS = self.corners
        with contextlib.redirect_stdout(io.StringIO()):
            driver.reduce_all(str(self.work))

    def reduce(self):
        self.run_reduce()
        schmitt = (self.corners / SCHMITT).read_text().splitlines()
        tstep = (self.corners / TSTEP).read_text().splitlines()
        self.assertEqual((schmitt.pop(0), tstep.pop(0)), (SCHMITT_HEADER, TSTEP_HEADER))
        return schmitt, tstep

    def reduce_rc(self):
        """`reduce` as above; the rc_extract rows, header checked and popped."""
        self.run_reduce()
        rc = (self.corners / RC).read_text().splitlines()
        self.assertEqual(rc.pop(0), RC_HEADER)
        return rc

    def assert_only_row(self, before, after, coords, row):
        """ROW is the one row at COORDS; every other row is unchanged."""
        self.assertEqual([r for r in after if r.startswith(coords)], [row])
        self.assertEqual([r for r in after if not r.startswith(coords)],
                         [r for r in before if not r.startswith(coords)])

    def check_derived(self, row):
        """Both hysteresis columns follow from the row's own trip points and supply."""
        up, v, dn = float(row[3]), float(row[2]), float(row[4])
        self.assertEqual(row[5], "%.6e" % (up - dn))
        self.assertEqual(row[6], "%.4f" % (100.0 * (up - dn) / v))

    def test_the_generated_grid_is_written_in_manifest_order(self):
        schmitt, tstep = self.reduce()
        meta = manifest(self.work).values()
        self.assertEqual((len(schmitt), len(tstep)), (45, 12))
        self.assertEqual([r.split(",")[:3] for r in schmitt],
                         [c.split(",") for c in schmitt_grid()])
        self.assertEqual([r.split(",")[:5] for r in tstep], [c.split(",") for c in tstep_grid()])
        self.assertEqual([m[1:] for m in meta if m[0] == "S"],
                         [c.split(",") for c in schmitt_grid()])
        self.assertEqual([m[1:] for m in meta if m[0] == "T"],
                         [c.split(",") for c in tstep_grid()])

    def test_each_row_carries_its_own_units_stdout(self):
        schmitt, tstep = self.reduce()
        for k, coords in enumerate(schmitt_grid(), 1):
            with self.subTest(unit=coords):
                row = schmitt[k - 1].split(",")
                self.assertEqual(row[:5], coords.split(",") + scalars(schmitt_stdout(k)))
                self.check_derived(row)
        for k, coords in enumerate(tstep_grid(), 1):
            with self.subTest(unit=coords):
                self.assertEqual(tstep[k - 1], coords + "," + scalars(tstep_stdout(k))[0])

    def test_an_entry_beyond_the_generator_grid_keeps_its_row_in_place(self):
        base_s, base_t = self.reduce()
        self.assertNotIn(S_ADDED[1], schmitt_points())
        self.assertNotIn(T_ADDED[1], tstep_points())
        insert_after(self.work, "S_mos_tt_m40_2.97", *S_ADDED)
        insert_after(self.work, "T_mos_sf_res_typ_cap_typ_27_1.25p", *T_ADDED)
        write_stdout(self.work, "out", S_ADDED[0],
                     "vth_up = 2.500000e+00\nvth_dn = 5.000000e-01\n")
        write_stdout(self.work, "out", T_ADDED[0], "twin_r = 1.234560e-09\n")
        schmitt, tstep = self.reduce()
        self.assertEqual(schmitt, base_s[:1] + [S_ADDED_ROW] + base_s[1:])
        self.assertEqual(tstep, base_t + [T_ADDED_ROW])

    def test_an_entry_removed_from_the_manifest_leaves_no_row(self):
        base_s, base_t = self.reduce()
        for uid in ("S_mos_tt_27_3.3", "T_mos_tt_res_typ_cap_typ_27_5p"):
            meta = manifest(self.work)
            del meta[uid]
            write_manifest(self.work, meta)
            shutil.rmtree(stdout_path(self.work, "out", uid).parent)
        schmitt, tstep = self.reduce()
        self.assertEqual(schmitt, [r for r in base_s if not r.startswith("mos_tt,27,3.3,")])
        self.assertEqual(tstep, [r for r in base_t
                                 if not r.startswith("mos_tt,res_typ,cap_typ,27,5p,")])
        self.assertEqual((len(schmitt), len(tstep)), (44, 11))

    def test_a_retried_unit_is_read_from_its_retry_stdout(self):
        base_s, base_t = self.reduce()
        s, t = "S_mos_tt_27_3.3", "T_mos_tt_res_typ_cap_typ_27_20p"
        first_pass = scalars(stdout_path(self.work, "out", s).read_text())
        self.assertNotEqual(first_pass, ["2.100000e+00", "1.200000e+00"])
        write_stdout(self.work, "retry/out", s,
                     "vth_up = 2.100000e+00\nvth_dn = 1.200000e+00\n")
        write_stdout(self.work, "retry/out", t, "twin_r = 7.654321e-09\n")
        schmitt, tstep = self.reduce()
        self.assert_only_row(base_s, schmitt, "mos_tt,27,3.3,",
                             "mos_tt,27,3.3,2.100000e+00,1.200000e+00,9.000000e-01,27.2727")
        self.assert_only_row(base_t, tstep, "mos_tt,res_typ,cap_typ,27,20p,",
                             "mos_tt,res_typ,cap_typ,27,20p,7.654321e-09")

    def test_a_unit_whose_first_attempt_left_no_stdout_is_read_from_its_retry(self):
        base_s, base_t = self.reduce()
        s, t = "S_mos_ss_27_3.3", "T_mos_ss_res_wcs_cap_wcs_125_5p"
        for uid in (s, t):
            shutil.rmtree(stdout_path(self.work, "out", uid).parent)
        write_stdout(self.work, "retry/out", s, "vth_up = 1.100000e+00\nvth_dn = 1.000000e+00\n")
        write_stdout(self.work, "retry/out", t, "twin_r = 8.765432e-09\n")
        schmitt, tstep = self.reduce()
        self.assert_only_row(base_s, schmitt, "mos_ss,27,3.3,",
                             "mos_ss,27,3.3,1.100000e+00,1.000000e+00,1.000000e-01,3.0303")
        self.assert_only_row(base_t, tstep, "mos_ss,res_wcs,cap_wcs,125,5p,",
                             "mos_ss,res_wcs,cap_wcs,125,5p,8.765432e-09")

    def test_a_missing_or_partial_stdout_keeps_its_row_as_na(self):
        base_s, _ = self.reduce()
        shutil.rmtree(stdout_path(self.work, "out", "S_mos_ss_27_3.3").parent)
        mid_s, mid_t = self.reduce()
        self.assert_only_row(base_s, mid_s, "mos_ss,27,3.3,", "mos_ss,27,3.3,NA,NA,NA,NA")
        write_stdout(self.work, "out", "S_mos_ff_125_3.63", "vth_up = 1.900000e+00\n")
        last_s, _ = self.reduce()
        self.assert_only_row(mid_s, last_s, "mos_ff,125,3.63,", "mos_ff,125,3.63,NA,NA,NA,NA")
        shutil.rmtree(stdout_path(self.work, "out", "T_mos_ff_res_bcs_cap_bcs_m40_5p").parent)
        _, last_t = self.reduce()
        self.assert_only_row(mid_t, last_t, "mos_ff,res_bcs,cap_bcs,-40,5p,",
                             "mos_ff,res_bcs,cap_bcs,-40,5p,NA")

    def test_the_committed_rc_extract_csv_is_reproduced_from_saved_stdout(self):
        rc_synth(self.work)
        self.run_reduce()
        self.assertEqual((self.corners / RC).read_bytes(), COMMITTED_RC.read_bytes())

    def test_a_replaced_capacitor_entry_is_written_from_its_saved_fields(self):
        rc_synth(self.work)
        base = self.reduce_rc()
        gone = [r.startswith("C,XDW.XC1(cap_cmim),cap_typ,27,") for r in base]
        self.assertEqual(gone.count(True), 1)
        k = gone.index(True)
        old, new, coords = C_REPLACED
        replace_entry(self.work, old, new, coords)
        shutil.rmtree(stdout_path(self.work, "out", old).parent)
        write_stdout(self.work, "retry/out", new, cap_stdout("1.234560e-12"))
        rc = self.reduce_rc()
        self.assertEqual(rc, base[:k] + [C_REPLACED_ROW] + base[k + 1:])

    def test_an_entry_removed_from_the_manifest_leaves_no_rc_row(self):
        base = self.reduce_rc()
        self.assertEqual("".join(r[0] for r in base), "R" * 9 + "C" * 18)
        for uid in ("R_res_wcs_m40", "C_XCW_cap_typ_27"):
            meta = manifest(self.work)
            del meta[uid]
            write_manifest(self.work, meta)
            shutil.rmtree(stdout_path(self.work, "out", uid).parent)
        rc = self.reduce_rc()
        self.assertEqual([r for r in rc if r.startswith(("R,XRPU(rhigh),res_wcs,-40,",
                                                         "C,XCW(cap_cmim),cap_typ,27,"))], [])
        self.assertEqual("".join(r[0] for r in rc), "R" * 8 + "C" * 17)

    def test_a_retried_capacitor_unit_is_read_from_its_retry_stdout(self):
        rc_synth(self.work)
        base = self.reduce_rc()
        write_stdout(self.work, "retry/out", "C_XCW_cap_bcs_27", cap_stdout("9.876540e-12"))
        rc = self.reduce_rc()
        self.assert_only_row(base, rc, "C,XCW(cap_cmim),cap_bcs,27,",
                             "C,XCW(cap_cmim),cap_bcs,27,45u,45u,1,9.876540e-12,ngspice-subckt")

    def test_a_missing_or_partial_stdout_keeps_its_capacitor_row_as_na(self):
        rc_synth(self.work)
        base = self.reduce_rc()
        shutil.rmtree(stdout_path(self.work, "out", "C_XCW_cap_wcs_m40").parent)
        mid = self.reduce_rc()
        self.assert_only_row(base, mid, "C,XCW(cap_cmim),cap_wcs,-40,",
                             "C,XCW(cap_cmim),cap_wcs,-40,45u,45u,1,NA,ngspice-subckt")
        write_stdout(self.work, "out", "C_XDW.XC1_cap_bcs_125", "Index   frequency   cnom\n")
        last = self.reduce_rc()
        self.assert_only_row(mid, last, "C,XDW.XC1(cap_cmim),cap_bcs,125,",
                             "C,XDW.XC1(cap_cmim),cap_bcs,125,45u,45u,1,NA,ngspice-subckt")


if __name__ == "__main__":
    unittest.main()
