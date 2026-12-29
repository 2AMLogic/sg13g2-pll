"""Offline checks of the settled-flag grading in run_tbr.py (issue #762). No simulator."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_tbr as t  # noqa: E402

DELAY = {"c": {"floor": "1", "t_bare_s": "4e-9", "t_loaded_s": "4e-9"}}


def row(frac, start, state, settled=1, status="ok"):
    r = dict.fromkeys(t.RAW, "0")
    r.update(corner_tag="c", fref_hz="5e+07", sign="pos", tau_frac="%.5f" % frac, start=start,
             state=state, settled=settled, unit_status=status)
    return [r[k] for k in t.RAW]


def graded(rows):
    return dict(zip(t.TRIPS, t.grade_trips(rows, DELAY)[0]))


class Grading(unittest.TestCase):
    def ladder(self, a_hi=0.18, d_lo=0.27):
        return [row(0.12, "discharged", "IN"), row(a_hi, "discharged", "OUT"),
                row(d_lo, "charged", "IN"), row(0.355, "charged", "OUT")]

    def test_pass(self):
        self.assertEqual(graded(self.ladder())["verdict"], "pass")

    def test_hysteresis_unresolved_when_brackets_are_close(self):
        g = graded(self.ladder(a_hi=0.195, d_lo=0.24))       # 0.9 ns apart, limit 1.0 ns
        self.assertEqual((g["hys_ok"], g["verdict"]), ("unresolved", "unresolved"))

    def test_out_of_band_is_a_miss(self):
        rows = [row(0.12, "discharged", "IN"), row(0.18, "discharged", "OUT"),
                row(0.38, "charged", "IN"), row(0.42, "charged", "OUT")]
        self.assertEqual(graded(rows)["d_grade"], "miss")

    def test_drifting_point_does_not_bracket(self):
        rows = self.ladder()
        rows[1] = row(0.18, "discharged", "OUT", settled=0)
        g = graded(rows)
        self.assertEqual((g["a_grade"], g["verdict"]), ("unresolved", "unresolved"))
        self.assertIn("drifting", g["note"])

    def test_a_start_with_no_settled_point_is_missing(self):
        self.assertEqual(graded(self.ladder()[2:])["verdict"], "missing")

    def test_drift_toward_the_flip_is_not_settled(self):
        g = {"x_lock_min": 0.0, "x_lock_max": 0.01, "x_vwin1": 2.0, "x_vwin2": 1.9}
        self.assertEqual(t.copy_state(g, "x", 3.3), ("IN", 0))
        g.update(x_vwin2=2.1)
        self.assertEqual(t.copy_state(g, "x", 3.3), ("IN", 1))


if __name__ == "__main__":
    unittest.main()
