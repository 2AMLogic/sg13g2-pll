"""Replay RECORD-008 and RECORD-009 through the shared table construction
(`collect_otabuf_pvt.report_tables`), pristine and with one report measurement's
worst case or limits removed or altered, and pin the rules the committed reports
do not exercise (ties, limit kinds, non-numeric values, the leg column)."""
import copy
import csv
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
BENCH = HERE.parent
sys.path.insert(0, str(HERE))
import collect_otabuf_pvt as base  # noqa: E402

GRIDS = ("probe", "pvt", "supply", "cin_pvt", "lg_pvt")
#: record -> (collector and its options, committed tables, {grid: report})
RECORDS = {
    "RECORD-008": (["testbench/collect_otabuf_pvt.py", "--pinned-closure", "testbench/pinned-closure.csv"],
                   BENCH / "corners/otabuf-pvt",
                   {("dc_pvt" if g == "pvt" else g): f"reports/sim.otabuf_{g}.pinned-batch.json" for g in GRIDS}),
    "RECORD-009": (["testbench/collect_otabuf_r2.py", "--pinned-closure", "testbench/pinned-closure.r2.csv",
                    "--baseline", "corners/otabuf-pvt/extrema.csv"],
                   BENCH / "corners/otabuf-pvt-r2",
                   {**{("dc_pvt" if g == "pvt" else g): f"reports/sim.otabuf_{g}.r2.pinned-batch.json" for g in GRIDS},
                    "control": "reports/sim.otabuf_control.r2.pinned-batch.json"}),
}
#: the report and the limited measurement the defects are planted in
GRID, NAME = "dc_pvt", "ofs_off_max_mv_80"
TABLES = ("units.csv", "extrema.csv")


def collect(record, out, reports=None):
    argv, _, committed = RECORDS[record]
    return subprocess.run(
        [sys.executable, "-I", *argv, "--out-dir", str(out),
         *(f"{gid}={path}" for gid, path in {**committed, **(reports or {})}.items())],
        cwd=BENCH, capture_output=True, text=True, check=False,
    )


def rollup(report, name=NAME):
    return next(m for m in report["measurements"] if m["name"] == name)


def rows(path, name=NAME, grid=GRID):
    with open(path, newline="") as fh:
        return [r for r in csv.DictReader(fh) if r["grid"] == grid and r["name"] == name]


class ReplayTests(unittest.TestCase):
    """Both records' collectors, as their records document them."""

    def collect_with(self, record, scratch, damage):
        report = json.loads((BENCH / RECORDS[record][2][GRID]).read_text())
        damage(rollup(report))
        modified = Path(scratch) / "report.json"
        modified.write_text(json.dumps(report))
        out = Path(scratch) / "out"
        return out, collect(record, out, {GRID: modified})

    def assertCommitted(self, out, record, names):
        for name in names:
            self.assertEqual((out / name).read_bytes(), (RECORDS[record][1] / name).read_bytes(), name)

    def test_replay_reproduces_the_committed_tables(self):
        for record, (_, committed, _) in RECORDS.items():
            with self.subTest(record=record), tempfile.TemporaryDirectory() as scratch:
                result = collect(record, scratch)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                names = sorted(p.name for p in committed.iterdir())
                self.assertEqual(sorted(p.name for p in Path(scratch).iterdir()), names)
                self.assertCommitted(Path(scratch), record, names)

    def test_worst_case_is_compared_only_where_the_report_carries_one(self):
        for record in RECORDS:
            with self.subTest(record=record), tempfile.TemporaryDirectory() as scratch:
                out, result = self.collect_with(record, scratch, lambda m: m.pop("worst_case"))
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertNotIn("worst_case", result.stdout + result.stderr)
                self.assertCommitted(out, record, TABLES)

    def test_reported_worst_case_must_be_the_binding_value(self):
        defects = {"wrong value": lambda m: m["worst_case"].update(value=m["worst_case"]["value"] - 1),
                   "wrong corner": lambda m: m["worst_case"].update(corner_id="mos_tt/novdd/27C")}
        for record in RECORDS:
            for defect, damage in defects.items():
                with self.subTest(record=record, defect=defect), tempfile.TemporaryDirectory() as scratch:
                    out, result = self.collect_with(record, scratch, damage)
                    self.assertEqual(result.returncode, 1)
                    self.assertRegex(result.stdout + result.stderr,
                                     rf"{GRID}/{NAME}: binding \S+ at mos_ss/novdd/125C != klt worst_case")
                    self.assertCommitted(out, record, TABLES)

    def test_limits_are_the_reports_own(self):
        defects = {"missing limits": (lambda m: m.pop("limits"), ""),
                   "altered limits": (lambda m: m["limits"].update(max=90.0), "90.0")}
        for record in RECORDS:
            binding = rows(RECORDS[record][1] / "extrema.csv")[0]["binding"]
            for defect, (damage, limit_max) in defects.items():
                with self.subTest(record=record, defect=defect), tempfile.TemporaryDirectory() as scratch:
                    out, result = self.collect_with(record, scratch, damage)
                    self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                    units, (extremum,) = rows(out / "units.csv"), rows(out / "extrema.csv")
                    self.assertEqual({r["limit_max"] for r in units}, {limit_max})
                    self.assertEqual((extremum["limit_min"], extremum["limit_max"]), ("", limit_max))
                    self.assertEqual(extremum["binding"], binding)


class ReportTablesTests(unittest.TestCase):
    """The shared rules on values the committed reports do not carry."""

    @classmethod
    def setUpClass(cls):
        cls.report = json.loads((BENCH / RECORDS["RECORD-009"][2][GRID]).read_text())

    def tables(self, values, **kwargs):
        """`report_tables` of the DC grid with NAME's first values replaced, in corner order."""
        report = copy.deepcopy(self.report)
        for corner, value in zip(report["corners"], values):
            next(m for m in corner["measurements"] if m["name"] == NAME)["value"] = value
        units, extrema, job, problems = base.report_tables(GRID, "report.json", report, **kwargs)
        return report, units, next(e for e in extrema if e["name"] == NAME), job, problems

    def test_first_corner_wins_a_tie(self):
        report, _, extremum, _, _ = self.tables([7.5] * 15)
        first = base.corner_label(report["corners"][0])
        self.assertEqual((extremum["min"], extremum["max"], extremum["binding"]), ("7.5", "7.5", "7.5"))
        self.assertEqual({extremum[k] for k in ("min_corner", "max_corner", "binding_corner")}, {first})

    def test_binding_value_follows_the_limit_kind(self):
        for values, limits, binding in (([-9.0, 1.0, 5.0], {"max": 100.0}, "5.0"),
                                        ([-9.0, 1.0, 5.0], {"min": -100.0}, "-9.0"),
                                        ([-9.0, 1.0, 5.0], {"min": -100.0, "max": 100.0}, "5.0"),
                                        ([-9.0, 1.0, 5.0], {}, "-9.0"),
                                        ([-3.0, 1.0, 9.0], {}, "9.0")):
            with self.subTest(values=values, limits=limits):
                _, _, extremum, _, _ = self.tables(values + [0.0] * 12, request_limits={NAME: limits})
                self.assertEqual(extremum["binding"], binding)
                self.assertEqual((extremum["limit_min"], extremum["limit_max"]),
                                 (base.fmt(limits.get("min")), base.fmt(limits.get("max"))))

    def test_non_numeric_values_are_counted_and_not_ranked(self):
        _, units, extremum, _, _ = self.tables([None, float("nan"), "n/a", True] + [2.0] * 10 + [3.0])
        self.assertEqual((extremum["rows"], extremum["numeric"]), (15, 11))
        self.assertEqual((extremum["min"], extremum["max"]), ("2.0", "3.0"))
        self.assertEqual([u["value"] for u in units if u["name"] == NAME][:4], ["", "nan", "'n/a'", "True"])
        _, _, extremum, _, problems = self.tables([None] * 15)
        self.assertEqual([extremum[k] for k in ("numeric", "min", "min_corner", "max", "max_corner",
                                                "binding", "binding_corner")], [0] + [""] * 6)
        self.assertEqual(problems, [])

    def test_leg_column_follows_grid(self):
        _, units, extremum, job, _ = self.tables([])
        for row in (units[0], extremum, job):
            self.assertEqual(list(row)[0], "grid")
            self.assertNotIn("leg", row)
        _, units, extremum, job, _ = self.tables([], leg="extracted")
        for row in (units[0], units[-1], extremum, job):
            self.assertEqual(list(row.items())[:2], [("grid", GRID), ("leg", "extracted")])


if __name__ == "__main__":
    unittest.main()
