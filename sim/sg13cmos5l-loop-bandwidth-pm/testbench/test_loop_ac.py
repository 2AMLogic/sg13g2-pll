"""Offline checks of the shared 14-column loop verdicts (issue #829)."""
import unittest
from pathlib import Path

from loop_ac import MEASUREMENT_COLUMNS, RESULT_HEADER, crossover, measurement_fields

BENCH = Path(__file__).resolve().parents[1]
ANCHORS = BENCH / "reports/issue330/ab/pdk"
FREF = 4.5e6
CEILING = "4.500000e+05"


def sweep(name):
    rows = []
    with (ANCHORS / name / "ac.dat").open() as trace:
        for line in trace:
            fields = line.split()
            if len(fields) >= 4:
                try:
                    rows.append((float(fields[0]), float(fields[1]), float(fields[3])))
                except ValueError:
                    pass
    return rows


class ResultHeader(unittest.TestCase):
    def test_schema(self):
        self.assertEqual(len(RESULT_HEADER), 14)
        self.assertEqual(RESULT_HEADER[-5:], MEASUREMENT_COLUMNS)

    def test_matches_committed_results(self):
        for name in ("results_resized.csv", "results_resized_issue79_finetrim.csv",
                     "results_resized_issue83_finetrim.csv", "results.csv"):
            with self.subTest(csv=name):
                with (BENCH / "corners" / name).open(newline="") as fh:
                    self.assertEqual(fh.readline().rstrip("\r\n").split(","), list(RESULT_HEADER))


class MeasurementFields(unittest.TestCase):
    def test_missing_crossing(self):
        self.assertEqual(measurement_fields(FREF, None, None), ("NA", "NA", CEILING, "NA", "NA"))

    def test_ceiling_is_strict_on_the_raw_crossover(self):
        under = measurement_fields(FREF, 449999.96, 50.0)
        at = measurement_fields(FREF, 450000.0, 50.0)
        self.assertEqual(under[:3], ("4.500000e+05", "50.000", CEILING))
        self.assertEqual(under[:3], at[:3])
        self.assertEqual((under[3], at[3]), ("yes", "no"))

    def test_phase_margin_floor_is_inclusive_on_the_raw_margin(self):
        short = measurement_fields(FREF, 440000.0, 44.9996)
        at = measurement_fields(FREF, 440000.0, 45.0)
        self.assertEqual(short[1], "45.000")
        self.assertEqual(short[1], at[1])
        self.assertEqual((short[4], at[4]), ("no", "yes"))

    def test_ceiling_follows_fref(self):
        self.assertEqual(measurement_fields(25e6, 2.5e6, 50.0),
                         ("2.500000e+06", "50.000", "2.500000e+06", "no", "yes"))
        self.assertEqual(measurement_fields(25e6, 2499999.96, 50.0)[3], "yes")

    def test_archived_dr008_fast_sweeps_keep_the_verdict_flip(self):
        for name, pm, verdict in (("dr008_fast_old", "45.592", "yes"),
                                  ("dr008_fast_cur", "44.345", "no")):
            with self.subTest(sweep=name):
                fields = measurement_fields(FREF, *crossover(sweep(name)))
                self.assertEqual(fields[1:], (pm, CEILING, "yes", verdict))

    def test_archived_dr008_slow_sweep_fails_the_ceiling(self):
        fields = measurement_fields(FREF, *crossover(sweep("dr008_slow_cur")))
        self.assertEqual(fields, ("4.519307e+05", "54.953", CEILING, "no", "yes"))


if __name__ == "__main__":
    unittest.main()
