#!/usr/bin/env python3
"""Offline self-test for the lock-detector reducers' retry bookkeeping (issue #630).

    python3 -I test_batch_grid_reduce.py

Stdlib `unittest`, offline, no PDK / ngspice / klt: REDUCE only.  Each
profile's `reduce_all` runs IN PROCESS over a synthetic WORKDIR whose units
come from a mix of the original run, the trtol=1 retry and the rerun328
second retry; the ladder reducer subprocess is stubbed and every read of a
`stdout.bin` is counted.  Nothing is simulated and no measurement is claimed.

`stdout_of` returns a unit's text together with whether a retry supplied it.
A reduce row must take both from that ONE lookup: the measurement it writes
and the `solver_retries_<suffix>.txt` line it logs.  Before #630 each reducer
read the row's `stdout.bin` a second time for the flag alone, and the db36732
profile ran a second window loop only to log retries.

Run from the repo root:
    python3 -B sim/sg13cmos5l-lock-detector-window/testbench/test_batch_grid_reduce.py
"""
import contextlib
import importlib.util
import io
import json
import pathlib
import re
import subprocess
import sys
import tempfile
import unittest
from collections import Counter
from unittest import mock

HERE = pathlib.Path(__file__).resolve().parent
DEFAULT = "batch_grid"
DB36732 = "batch_grid_db36732"
RERUN328 = "batch_grid_rerun328"
PROFILES = (DEFAULT, DB36732, RERUN328)
ORIGINAL, RETRY, RETRY2 = 0, 1, 2
TIER_DIR = {ORIGINAL: "", RETRY: "_retry", RETRY2: "_retry2"}
R_NOM, C_XCW, C_XC1, TWIN_R, TWIN_F = 2.0e6, 1.691196e-12, 3.382393e-12, 1.0e-8, 4.5e-9
VTH_UP, VTH_DN = 1.8, 1.1
MISSING = "batch_grid: no result for unit %s in %s (run its klt sim first)"
TIER_LINE = re.compile(r"^tier = (\d)$", re.M)


def twin(tier):
    return "%.6e" % (TWIN_R * (1 + tier))


def vth(tier):
    return "%.6f" % (VTH_UP + 0.1 * tier)


MEASURED = (
    ("window", "window", "win_%s_%s_%sc_%sv_%s", ("mos_corner", "res_corner", "temp_c", "vsup_v", "dut_variant"),
     "twin_r_s", twin),
    ("schmitt", "schmitt", "sch_%s_%s_%s", ("mos_corner", "temp_c", "vsup_v"), "vth_rising_v", vth),
    ("tstep", "tstep_convergence", "ts_%s_%s_%s_%s_%s",
     ("tstep", "mos_corner", "res_corner", "temp_c", "dut_variant"), "twin_r_s", twin),
)


def window_unit(pt):
    return "win_%s_%s_%sc_%sv_%s" % (pt[0], pt[1], pt[2], pt[3], pt[5])


class Profile:
    """A driver imported fresh: `batch_grid_rerun328` patches the `batch_grid` module it imports."""

    def __init__(self, name):
        self.name = name
        sys.modules.pop("batch_grid", None)
        spec = importlib.util.spec_from_file_location(name, HERE / (name + ".py"))
        self.driver = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.driver)
        self.bg = getattr(self.driver, "bg", self.driver)

    @property
    def suffix(self):
        return getattr(self.driver, "SUFFIX", self.bg.SUFFIX)

    def grid(self):
        """-> ({unit: phase}, [(kind, row key, unit)] per reduce row, ladder-parameter window lookups)."""
        phases, rows, lookups = {}, [], Counter()

        def row(kind, key, uid, phase):
            phases[uid] = phase
            rows.append((kind, key, uid))

        def extract(rc_list, temps, xcw, xc1):
            for rc in rc_list:
                for t in temps:
                    row("extract", "R_%s_%s" % (rc, t), "R_%s_%s" % (rc, t), "phase0")
            for inst, _, _, _ in (xcw, xc1):
                for t in temps:
                    row("extract", "C_%s_%s" % (inst, t), "C_%s_%s" % (inst, t), "phase0")

        if self.name == DB36732:
            d = self.driver
            extract(d.RC_LIST, d.TEMPS, d.XCW, d.XC1)
            for pt in d.points():
                w = d.win_uid(pt[0], pt[1], pt[2], pt[3], pt[5])
                phases[w] = "phase1"
                rows.append(("window", d.tag_of(*pt), w))
                lookups[w] += 1
                row("ladder", d.tag_of(*pt), "lad_%s" % d.tag_of(*pt), "phase2")
            for mos in ("mos_tt", "mos_ss", "mos_ff", "mos_sf", "mos_fs"):
                for t in d.TEMPS:
                    for vsup in ("2.97", "3.3", "3.63"):
                        uid = "sch_%s_%s_%s" % (mos, t, vsup)
                        row("schmitt", uid, uid, "phase1")
            tsteps, probes = d.tstep_probes()
            for tstep in tsteps:
                for mos, res, temp, var in probes:
                    uid = "ts_%s_%s_%s_%s_%s" % (tstep, mos, res, temp, var)
                    row("tstep", uid, uid, "phase1")
            return phases, rows, lookups

        bg = self.bg
        rc_list, temps = bg.matrices(False)
        extract(rc_list, temps, bg.XCW, bg.XC1)
        for pt in bg.window_points(False, "real", bg.variants(True)):
            row("window", bg.tag_of(*pt), window_unit(pt), "phase1")
        smos, svsup = bg.schmitt_points(False)
        for mos in smos:
            for t in temps:
                for vsup in svsup:
                    uid = "sch_%s_%s_%s" % (mos, t, vsup)
                    row("schmitt", uid, uid, "phase1")
        tsteps, probes = bg.tstep_probes(False, "real")
        for tstep in tsteps:
            for mos, res, temp, var in probes:
                uid = "ts_%s_%s_%s_%s_%s" % (tstep, mos, res, temp, var)
                row("tstep", uid, uid, "phase1")
        nfr = len(bg.gen_mod().LADDER_FRACS_SETS[bg.LADDER_SET])
        for pt in bg.ladder_points(False, "real"):
            tag = bg.tag_of(*pt)
            phases[window_unit(pt)] = "phase1"
            lookups[window_unit(pt)] += 1
            row("ladder", tag, "lad_%s_base" % tag, "phase2")
            for k in range(nfr):
                row("ladder", tag, "lad_%s_pt%02d" % (tag, k), "phase2")
        return phases, rows, lookups


class Workdir:
    """A synthetic WORKDIR: every unit's stdout.bin in a mix of the retry tiers."""

    def __init__(self, profile, root):
        self.profile = profile
        self.work = pathlib.Path(root) / profile.name
        self.corners = self.work / "corners"
        self.corners.mkdir(parents=True)
        self.phases, self.rows, self.lookups = profile.grid()
        self.tiers = {}
        if profile.name != DB36732:
            (self.work / "state.json").write_text(json.dumps({"have_cmomi": True, "primary": "real"}) + "\n")
        for i, uid in enumerate(sorted(self.phases)):
            self.write(uid, range(i % 3 + 1))

    def path(self, uid, tier):
        return self.work / (self.phases[uid] + TIER_DIR[tier]) / "out" / uid / "stdout.bin"

    def text(self, uid, tier):
        if uid.startswith("R_"):
            return "rval = %.6e\ntier = %d\n" % (R_NOM, tier)
        if uid.startswith("C_"):
            return "Index   frequency   cnom\n0\t1.000000e+03\t%.6e\ntier = %d\n" % (
                C_XCW if uid.startswith("C_XCW_") else C_XC1, tier)
        if uid.startswith("win_"):
            return "twin_r = %.6e\ntwin_f = %.6e\ntier = %d\n" % (TWIN_R * (1 + tier), TWIN_F, tier)
        if uid.startswith("sch_"):
            return "vth_up = %.6f\nvth_dn = %.6f\ntier = %d\n" % (VTH_UP + 0.1 * tier, VTH_DN, tier)
        if uid.startswith("ts_"):
            return "twin_r = %.6e\ntier = %d\n" % (TWIN_R * (1 + tier), tier)
        return "tier = %d\n" % tier

    def write(self, uid, tiers):
        for tier in tiers:
            self.path(uid, tier).parent.mkdir(parents=True, exist_ok=True)
            self.path(uid, tier).write_text(self.text(uid, tier))
        self.tiers[uid] = max(tiers)

    def remove(self, uid):
        for tier in range(self.tiers[uid] + 1):
            self.path(uid, tier).unlink()

    def restore(self, uid):
        self.write(uid, range(self.tiers[uid] + 1))

    def served(self, uid):
        """The tier the profile's lookup selects: only rerun328 consults the second retry."""
        return min(self.tiers[uid], RETRY2 if self.profile.name == RERUN328 else RETRY)

    def expected_reads(self):
        return Counter(uid for _, _, uid in self.rows) + self.lookups

    def expected_retries(self):
        return sorted({"%s %s (%s)" % (kind, key, uid) for kind, key, uid in self.rows
                       if kind != "extract" and self.served(uid) > ORIGINAL})


def reduce(profile, wd):
    """One reduce in process -> (stdout.bin reads per unit, ladder reducer calls, stderr, SystemExit.code)."""
    reads, calls, err = Counter(), [], io.StringIO()
    read_text = pathlib.Path.read_text

    def counting(self, *args, **kwargs):
        if self.name == "stdout.bin":
            reads[self.parent.name] += 1
        return read_text(self, *args, **kwargs)

    def stub(argv, **kwargs):
        stdin = kwargs["input"]
        calls.append(([str(a) for a in argv], stdin))
        tiers = "".join(TIER_LINE.findall(stdin))
        return subprocess.CompletedProcess(argv, 0, "%s,stub:%s" % (argv[argv.index("--tag") + 1], tiers), "")

    with mock.patch.object(pathlib.Path, "read_text", counting), \
            mock.patch.object(subprocess, "run", stub), contextlib.redirect_stderr(err):
        try:
            if profile.name == DB36732:
                profile.driver.reduce_all(wd.work, wd.corners)
            else:
                profile.bg.reduce_all(wd.work, wd.corners, False)
            code = None
        except SystemExit as e:
            code = e.code
    return reads, calls, err.getvalue(), code


def table(wd, stem):
    """-> ({column: cell} per data row) of corners/<stem>_<suffix>.csv."""
    lines = (wd.corners / ("%s_%s.csv" % (stem, wd.profile.suffix))).read_text().strip("\n").split("\n")
    head = lines[0].split(",")
    return [dict(zip(head, line.split(","))) for line in lines[1:]]


class MixedRetryTiers(unittest.TestCase):

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()

    def tearDown(self):
        self._tmp.cleanup()

    def test_each_row_reads_its_stdout_once(self):
        for name in PROFILES:
            with self.subTest(profile=name):
                wd = Workdir(Profile(name), self._tmp.name)
                reads, _, err, code = reduce(wd.profile, wd)
                self.assertIsNone(code, err)
                self.assertEqual(reads, wd.expected_reads())

    def test_every_measurement_and_retry_line_carries_the_tier_the_lookup_selected(self):
        for name in PROFILES:
            with self.subTest(profile=name):
                wd = Workdir(Profile(name), self._tmp.name)
                _, _, err, code = reduce(wd.profile, wd)
                self.assertIsNone(code, err)
                for kind, stem, fmt, cols, cell, value in MEASURED:
                    found = table(wd, stem)
                    self.assertEqual(len(found), sum(1 for k, _, _ in wd.rows if k == kind), stem)
                    for r in found:
                        self.assertEqual(r[cell], value(wd.served(fmt % tuple(r[c] for c in cols))), stem)
                tiers = {}
                for kind, key, uid in wd.rows:
                    if kind == "ladder":
                        tiers.setdefault(key, []).append(str(wd.served(uid)))
                self.assertEqual({r["corner_tag"]: r["twin_r_s"] for r in table(wd, "ladder")},
                                 {tag: "stub:" + "".join(t) for tag, t in tiers.items()})
                retries = wd.corners / ("solver_retries_%s.txt" % wd.profile.suffix)
                self.assertEqual(retries.read_text().splitlines(), wd.expected_retries())
                self.assertIn("solver retries: %d unit(s) needed trtol=1" % len(wd.expected_retries()), err)

    def test_a_missing_stdout_stops_reduce_naming_the_unit(self):
        for name in PROFILES:
            wd = Workdir(Profile(name), self._tmp.name)
            row_units = {uid for _, _, uid in wd.rows}
            uids = [next(u for k, _, u in wd.rows if k == kind)
                    for kind in ("extract", "window", "schmitt", "tstep", "ladder")]
            if name != DB36732:
                uids.append(next(u for u in wd.lookups if u not in row_units))
            for uid in uids:
                with self.subTest(profile=name, unit=uid):
                    wd.remove(uid)
                    reads, _, _, code = reduce(wd.profile, wd)
                    self.assertEqual(code, MISSING % (uid, wd.phases[uid]))
                    self.assertNotIn(uid, reads)
                    wd.restore(uid)

    def test_rerun328_ladder_corner_failed_under_every_tier_is_an_na_row(self):
        wd = Workdir(Profile(RERUN328), self._tmp.name)
        tag = next(key for kind, key, _ in wd.rows if kind == "ladder")
        failed = "lad_%s_pt03" % tag
        report = wd.work / "phase2_retry2"
        report.mkdir(exist_ok=True)
        (report / "report.json").write_text(json.dumps({"units": [{"id": failed, "status": "error"}]}))
        reads, calls, err, code = reduce(wd.profile, wd)
        self.assertIsNone(code, err)
        self.assertIn("[unconverged] %s: unit %s failed under every solver setting; NA row" % (tag, failed), err)
        self.assertEqual({r["corner_tag"]: r["in_window_lock_rail"] for r in table(wd, "ladder")}[tag], "NA")
        self.assertEqual([argv for argv, _ in calls if argv[argv.index("--tag") + 1] == tag], [])
        self.assertFalse({uid for kind, key, uid in wd.rows if kind == "ladder" and key == tag} & set(reads))


if __name__ == "__main__":
    unittest.main()
