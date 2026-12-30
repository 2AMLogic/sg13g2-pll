"""Offline checks of the settled-flag grading in run_tbr.py (issue #762). No simulator."""
import argparse
import contextlib
import csv
import io
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_tbr as t  # noqa: E402

TAG = min(map(t.d.tag_of, t.corners()))
DELAY = {TAG: {"floor": "1", "t_bare_s": "4e-9", "t_loaded_s": "4e-9"}}


def row(frac, start, state, settled=1, status="ok", stop="2e-5"):
    r = dict.fromkeys(t.RAW, "0")
    r.update(corner_tag=TAG, tstop_s=stop, fref_hz="5e+07", sign="pos", tau_frac="%.5f" % frac, start=start,
             state=state, settled=settled, unit_status=status, stim="pfd")
    return [r[k] for k in t.RAW]


VTH = (1.9, 1.3)          # rising, falling


def state_of(g, rule="bounded"):
    return t.copy_state(g, "x", 3.3, VTH, 0.2, 50e6, rule, 4e-5)


def graded(rows, delay=DELAY):
    return next(dict(zip(t.TRIPS, r)) for r in t.grade_trips(rows, delay) if r[0] == TAG and r[7] == "pos")


class Grading(unittest.TestCase):
    def ladder(self, a_hi=0.18, d_lo=0.27):
        return [row(0.172, "discharged", "IN"), row(a_hi, "discharged", "OUT"),
                row(d_lo, "charged", "IN"), row(d_lo + 0.008, "charged", "OUT")]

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
        self.assertEqual(state_of(g), ("IN", 0))
        g.update(x_vwin2=2.1)
        self.assertEqual(state_of(g), ("IN", 1))

    def test_stable_rail_with_zero_drift_is_settled(self):
        out = {"x_lock_min": 3.29, "x_lock_max": 3.3, "x_vwin1": 0.032, "x_vwin2": 0.032}
        self.assertEqual(state_of(out), ("OUT", 1))
        self.assertEqual(state_of(out, "drift-sign"), ("OUT", 0))
        locked = {"x_lock_min": 0.0, "x_lock_max": 0.01, "x_vwin1": 2.9, "x_vwin2": 2.9}
        self.assertEqual(state_of(locked), ("IN", 1))

    def test_clean_rail_that_can_still_cross_is_not_settled(self):
        # LOCK is clean, but VWIN creeps toward the rising threshold fast enough to reach it
        g = {"x_lock_min": 3.29, "x_lock_max": 3.3, "x_vwin1": 1.6, "x_vwin2": 1.601}
        self.assertEqual(state_of(g), ("OUT", 0))
        g = {"x_lock_min": 0.0, "x_lock_max": 0.01, "x_vwin1": 1.6, "x_vwin2": 1.599}
        self.assertEqual(state_of(g), ("IN", 0))

    def test_ambiguous_late_transition_is_unresolved(self):
        # resting just short of the threshold: inside the travel bound plus ripple and guard
        g = {"x_lock_min": 3.29, "x_lock_max": 3.3, "x_vwin1": 1.8, "x_vwin2": 1.8}
        self.assertEqual(state_of(g), ("OUT", 0))
        # both rails seen in one window
        self.assertEqual(state_of(dict(g, x_lock_min=0.0)), ("TOG", 0))

    def test_wide_bracket_cannot_pass_but_can_miss(self):
        rows = self.ladder()
        rows[0] = row(0.12, "discharged", "IN")
        g = graded(rows)
        self.assertEqual(g["verdict"], "unresolved")
        self.assertIn("bracket wider", g["note"])
        rows[2:] = [row(0.38, "charged", "IN"), row(0.42, "charged", "OUT")]
        self.assertEqual(graded(rows)["verdict"], "miss")

    def test_bracket_limit_is_exact_at_recorded_precision(self):
        self.assertEqual(graded(self.ladder(a_hi=0.18200))["verdict"], "pass")      # 0.01000 T wide
        g = graded(self.ladder(a_hi=0.18201))                                       # 0.01001 T wide
        self.assertEqual(g["verdict"], "unresolved")
        self.assertIn("bracket wider", g["note"])

    def test_ripple_uses_the_smallest_modeled_window_capacitance(self):
        # margin 171.200 mV: travel plus ripple plus guard is 169.388 mV at 6 pF, 171.225 mV at cap_bcs -40 C
        self.assertLessEqual(t.C_WIN_MIN, 5.480627e-12)
        frac, fref, fall = 0.15510, 50e6, 1.3
        v2 = fall + 0.171200
        travel = t.DRIFT_RES * t.TAU_MAX * fref / 2
        i_max = 37.5e-6
        self.assertGreater(v2 - fall, travel + i_max * frac / fref / 6e-12 + t.GUARD)
        g = {"x_lock_min": 0.0, "x_lock_max": 0.01, "x_vwin1": v2, "x_vwin2": v2}
        self.assertEqual(t.copy_state(g, "x", 3.0, (1.9, fall), frac, fref, i_max=i_max), ("IN", 0))

    def test_ripple_uses_the_measured_corner_current(self):
        # fs/bcs 125 C 3.6 V: 46.758 uA at VWIN = 1.632 V; 37.5 uA (25 x 1.5) accepted this point
        tag = "mos_fs_res_bcs_cap_bcs_125_3p6V"
        imax = t.load_imax()
        self.assertEqual(set(imax), {t.d.tag_of(c) for c in t.corners()})
        self.assertGreaterEqual(imax[tag], 46.758e-6)
        g = {"x_lock_min": 0.0, "x_lock_max": 0.01, "x_vwin1": 1.5, "x_vwin2": 1.5}
        frac, fref, fall = 0.2617, 50e6, 1.5 - 0.19377
        self.assertEqual(t.copy_state(g, "x", 3.6, (1.9, fall), frac, fref, i_max=37.5e-6), ("IN", 1))
        self.assertEqual(t.copy_state(g, "x", 3.6, (1.9, fall), frac, fref, i_max=imax[tag]), ("IN", 0))

    def test_flipped_pfd_pulse_cannot_bound_a_trip(self):
        rows = self.ladder()
        for k, r in enumerate(rows):
            r[t.RAW.index("unit_id")] = str(k)
        drive = {(str(k), "pos"): float(r[t.RAW.index("tau_frac")]) for k, r in enumerate(rows)}
        def grade(drv):
            return next(dict(zip(t.TRIPS, r)) for r in t.grade_trips(rows, DELAY, drive=drv)
                        if r[0] == TAG and r[7] == "pos")
        self.assertEqual(grade(drive)["verdict"], "pass")
        g = grade({**drive, ("1", "pos"): 1 - 0.18})
        self.assertEqual((g["a_hi_frac"], g["verdict"]), ("NA", "unresolved"))
        self.assertIn("PFD drive failed", g["note"])
        g = grade({})
        self.assertEqual(g["verdict"], "unresolved")
        self.assertIn("PFD drive unchecked", g["note"])

    def test_pfd_deck_measures_the_delivered_pulse(self):
        net = t.SNAPSHOT.read_text()
        cor = next(iter(t.corners()))
        self.assertIn("meas tran na_err avg v(xna.err)", t.ladder_deck(cor, 0.2, 50e6, net, "a", 2e-6, "pfd"))
        self.assertNotIn("na_err", t.ladder_deck(cor, 0.2, 50e6, net, "a", 2e-6))

    def test_ns_edges_keep_the_grading_precision(self):
        row_ = ["NA"] * len(t.TRIPS)
        row_[t.TRIPS.index("fref_hz")] = "5e+07"
        row_[t.TRIPS.index("a_hi_frac")] = "0.18201"
        self.assertEqual(t.bracket_ns(row_)[1], "3.6402")

    def test_committed_50mhz_widths_come_from_the_placement_estimates(self):
        corners = t.HERE.parent / "corners"
        est = t.load_est(*(corners / ("balance_estimate_err_%s.csv" % n) for n in ("partial", "remaining")))
        placed = {(tag, start, "%.5f" % frac) for tag, start, frac, _, _ in
                  t.near_points(est, 50e6, [-0.01, 0.0, 0.01], 14e-6)}
        with (corners / "ladder_raw_pfd_50mhz_near.csv").open() as fh:
            run = {(r["corner_tag"], "d" if r["start"] == "charged" else "a",
                    r["tau_frac"]) for r in csv.DictReader(fh)}
        self.assertEqual(len(run), 243)
        self.assertLessEqual(run, placed)

    def test_longer_drifting_conflict_removes_old_bound_in_either_order(self):
        rows = self.ladder() + [row(0.18, "discharged", "IN", settled=0, stop="4e-5")]
        for runs in (rows, rows[::-1]):
            g = graded(runs)
            self.assertEqual((g["a_hi_frac"], g["verdict"]), ("NA", "unresolved"))
            self.assertIn("conflicting", g["note"])
            self.assertIn("drifting", g["note"])

    def test_longer_successful_run_supersedes_drift_and_ignores_aborted_retry(self):
        runs = [row(0.18, "discharged", "OUT", settled=0, stop="1e-5"),
                row(0.18, "discharged", "NA", settled=0, stop="4e-5", status="aborted")]
        self.assertEqual(graded(self.ladder() + runs)["verdict"], "pass")

    def test_single_mixed_window_is_not_yet_chatter(self):
        g = graded(self.ladder() + [row(0.18, "discharged", "TOG", settled=0, stop="4e-5")])
        self.assertEqual((g["steady"], g["verdict"]), ("unresolved", "unresolved"))
        self.assertIn("needs a longer run", g["note"])

    def test_longer_stable_run_resolves_transient_and_keeps_history(self):
        rows = self.ladder()
        rows[0] = row(0.172, "discharged", "TOG", settled=0, stop="1e-5")
        g = graded(rows + [row(0.172, "discharged", "IN", stop="4e-5")])
        self.assertEqual((g["steady"], g["verdict"]), (1, "pass"))
        self.assertIn("earlier TOG resolved", g["note"])

    def test_mixed_windows_at_two_durations_are_chatter(self):
        runs = [row(0.18, "discharged", "TOG", settled=0, stop=s) for s in ("1e-5", "4e-5")]
        g = graded(self.ladder() + runs)
        self.assertEqual((g["steady"], g["verdict"]), (0, "miss"))

    def test_ideal_pulse_screen_cannot_qualify(self):
        rows = [r[:-1] + ["ideal"] for r in self.ladder()]
        g = graded(rows)
        self.assertEqual((g["a_grade"], g["method"], g["verdict"]), ("pass", "IDEAL_SCREEN", "unresolved"))
        g = graded(rows + self.ladder())
        self.assertEqual((g["method"], g["verdict"]), ("PFD_LADDER", "pass"))

    def test_pfd_ladder_deck_drives_ref_and_fb(self):
        net = t.SNAPSHOT.read_text()
        for start, copies in (("a", ("pa", "na")), ("d", ("pb", "nb"))):
            deck = t.ladder_deck(t.corners()[0], 0.2, 50e6, net, start, 2e-5, "pfd")
            for c in copies:
                self.assertIn("Xp%s %s_ref %s_fb %s_up %s_dn vdd 0 pfd" % (c, c, c, c, c), deck)
                self.assertNotIn("\nV%s_up " % c, deck)
            self.assertEqual(deck.count(".subckt inv_hv "), 1)

    def test_native_trace_uses_the_driven_pfd_polarity(self):
        net = t.SNAPSHOT.read_text()
        for start, (pos, neg) in ((s, v[1]) for s, v in t.STARTS.items()):
            deck = t.ladder_deck(t.corners()[0], 0.2, 3.5e6, net, start, 10e-6, "pfd", trace=True)
            self.assertIn(f"let {pos}_drive = (v({pos}_up) - v({pos}_dn))", deck)
            self.assertIn(f"let {neg}_drive = (v({neg}_dn) - v({neg}_up))", deck)
            self.assertIn(f"wrdata trace.tsv v(x{pos}.err) {pos}_drive", deck)
        with self.assertRaisesRegex(ValueError, "requires PFD"):
            t.ladder_deck(t.corners()[0], 0.2, 3.5e6, net, "a", 10e-6, trace=True)

    def test_result_must_come_from_the_request_deck(self):
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()):
            work = Path(tmp)
            args = argparse.Namespace(work=work, netlist=t.SNAPSHOT, out=work / "delays.csv")
            with patch.object(t, "corners", return_value=t.corners()[:1]):
                t.cmd_delay_build(args)
                uid = t.d.tag_of(t.corners()[0])
                out = work / "out" / uid
                out.mkdir(parents=True)
                (out / "stdout.txt").write_text("t_bare = 3e-9\n")
                with self.assertRaisesRegex(ValueError, "not produced by the request deck"):
                    t.cmd_delay_reduce(args)
                with self.assertRaisesRegex(ValueError, "earlier results"):
                    t.cmd_delay_build(args)

    def test_balance_needs_full_windows_and_no_abort(self):
        lines = ["vthp = 2.0", "vthm = 1.0"]
        for fref in t.FREFS:
            t1, t2 = t.bal_window(fref)
            lines += ["i_%s_%s_%d = 1e-6 from= %r to= %r" % (t.FL[fref].lower(), st, k, t1, t2)
                      for st in "ar" for k in (0, 1)]
        good = "\n".join(lines) + "\n"
        short = "\n".join(lines[:2] + [x.split(" from=")[0] + " from= 1e-9 to= 2e-9" for x in lines[2:]]) + "\n"
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "out" / "u"
            out.mkdir(parents=True)
            for text, stderr, ok in ((good, "", True), (short, "", False), (good, "simulation aborted", False)):
                (out / "stdout.txt").write_text(text)
                (out / "stderr.txt").write_text(stderr)
                self.assertEqual(t.bal_measures(tmp, "u") is not None, ok)

    def test_balance_window_end_may_overshoot_by_one_step_only(self):
        t1, t2 = t.bal_window(50e6)
        for end, ok in ((t2 + 0.5 * t.BAL_STEP, True), (t2 + 2 * t.BAL_STEP, False),
                        (t2 - 0.5 * t.BAL_STEP, False)):
            got = t.d.parse_measures("i = 1e-6 from= %r to= %r\n" % (t1, end), t1, t2, {"i"}, set(),
                                     end_overshoot=t.BAL_STEP)
            self.assertEqual(got is not None, ok)

    def test_same_duration_disagreement_is_unresolved(self):
        g = graded(self.ladder() + [row(0.18, "discharged", "IN")])
        self.assertEqual((g["a_hi_frac"], g["verdict"]), ("NA", "unresolved"))
        self.assertIn("conflicting", g["note"])

    def test_missing_corner_sign_and_entire_frequency(self):
        trips = t.grade_trips(self.ladder(), DELAY, [50e6, 24.4e6])
        grades = {(float(r[6]), r[0], r[7]): r[-2] for r in trips}
        self.assertEqual(len(grades), 540)
        self.assertEqual(grades.pop((50e6, TAG, "pos")), "pass")
        self.assertEqual(set(grades.values()), {"missing"})

    def test_absent_or_invalid_delay_preserves_bands(self):
        for delay in ({}, {TAG: {"t_bare_s": "NA", "t_loaded_s": "NA", "floor": "NA"}},
                      {TAG: dict(DELAY[TAG], t_loaded_s="NA")}):
            g = graded(self.ladder(), delay)
            self.assertEqual((g["a_grade"], g["d_grade"]), ("pass", "pass"))
            self.assertEqual((g["floor"], g["sep_limit_ns"], g["hys_ok"]), ("NA", "NA", "NA"))
            self.assertEqual(g["verdict"], "unresolved")
            self.assertIn("delay", g["note"])

    def test_empty_request_with_known_frequency(self):
        trips = t.grade_trips([], {}, [50e6])
        self.assertEqual(len(trips), 270)
        self.assertTrue(all(r[-2] == "missing" for r in trips))

    def test_replay_ignores_obsolete_settled_bits(self):
        rows = self.ladder()
        for r in rows:
            r[6] = 3.3
            r[12:16] = (2.5, 2.6, 0, 0.01) if r[16] == "IN" else (0.5, 0.4, 3.29, 3.3)
        rows[1][12:14] = (1.6, 1.601)
        with tempfile.TemporaryDirectory() as folder:
            raw, out = Path(folder) / "raw.csv", Path(folder) / "trips.csv"
            t.r3.write_csv(raw, t.RAW, rows)
            args = argparse.Namespace(raw=raw, out=out, delay=None, cmd="replay", freq=[50e6],
                                      repeats=[], retry_points=None)
            with patch("builtins.print"):
                t.cmd_ladder_reduce(args)
            with out.open() as fh:
                g = next(r for r in csv.DictReader(fh) if r["sign"] == "pos" and r["corner_tag"] == TAG)
            self.assertEqual(g["a_hi_frac"], "NA")
            self.assertIn("drifting", g["note"])

    def test_retry_uses_longest_run_and_schedules_both_signs_together(self):
        rows = [row(0.18, "discharged", "OUT", settled=0, stop="4e-5")]
        neg = rows[0].copy()
        neg[10] = "neg"
        self.assertEqual(list(t.retry_points(rows + [neg] + self.ladder()[1:2])),
                         [(TAG, "a", "0.18000", "5e+07", 8e-5)])

    def test_candidate_delay_build_and_missing_results(self):
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()):
            work = Path(tmp)
            delay = work / "delays.csv"
            args = argparse.Namespace(work=work, netlist=t.SNAPSHOT, out=delay)
            with patch.object(t, "corners", return_value=t.corners()[:1]):
                t.cmd_delay_build(args)
            deck = next((work / "request").glob("*.sp")).read_text()
            self.assertIn("Xp ref fb up dn vdd 0 pfd", deck)
            self.assertIn("Xd up dn lkd vdd 0 lock_detector_ratio", deck)
            self.assertIn("XNW ERR ERRD", deck)
            self.assertIn("XMSA VWIN ERR", deck)
            self.assertIn("meas tran t_loaded trig v(xd.err)", deck)
            self.assertEqual(deck.count(".subckt inv_hv "), 1)
            t.cmd_delay_reduce(args)
            with delay.open() as fh:
                dv = next(csv.DictReader(fh))
            self.assertEqual(dv["loaded_minus_bare_s"], "NA")
            self.assertEqual(dv["dut_sha256"], t.hashlib.sha256(t.SNAPSHOT.read_bytes()).hexdigest())

    def test_historical_delay_cannot_certify_candidate(self):
        args = argparse.Namespace(delay=t.OLD.parent / "corners/fullpvt_delay.csv")
        with self.assertRaisesRegex(ValueError, "delay-reduce"):
            t.cmd_ladder_reduce(args)


if __name__ == "__main__":
    unittest.main()
