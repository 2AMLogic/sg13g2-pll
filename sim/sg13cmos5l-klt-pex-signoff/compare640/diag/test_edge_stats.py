"""Regression tests for interpolating and pairing threshold crossings."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from edge_stats import V10, V90, rise_stats


class RiseStats(unittest.TestCase):
    def test_both_crossings_in_one_interval(self):
        first, rises = rise_stats([0, 2e-11], [0, 3.3])
        self.assertAlmostEqual(first / 2e-11, 0.1)
        self.assertEqual(len(rises), 1)
        self.assertAlmostEqual(rises[0] / 2e-11, 0.8)

    def test_incomplete_pulse_is_discarded(self):
        first, rises = rise_stats(range(6), [0, 1, 0, 0, 1, 3.3])
        self.assertAlmostEqual(first, 3 + V10)
        self.assertEqual(len(rises), 1)
        self.assertAlmostEqual(rises[0], 4 + (V90 - 1) / 2.3 - first)

    def test_each_complete_rise_is_counted_once(self):
        first, rises = rise_stats(range(7), [0, 3.3, 1, 3.3, 0, 3.3, 0])
        self.assertAlmostEqual(first, 0.1)
        self.assertEqual(len(rises), 2)
        for rise in rises:
            self.assertAlmostEqual(rise, 0.8)

    def test_no_complete_rise(self):
        self.assertEqual(rise_stats(range(3), [0, 1, 0]), (None, []))


if __name__ == "__main__":
    unittest.main()
