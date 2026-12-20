#!/usr/bin/env python3
"""Offline self-test for the #302 deck generators, parsers and grader
(`tb50_decks.py`, `run_tb50.py`).

    python3 -I test_tb50_decks.py

Stdlib `unittest`, offline, no PDK / ngspice / klt: deck RENDERING, stdout
PARSING and GRADING only.  Nothing is simulated and no measurement is claimed.

Load-bearing properties:
  * `char_parse` reads the paginated `print` table ngspice emits for the DC
    sweep (a title line and page breaks between the marker and the rows) and
    the `meas` lines after it, and reports an incomplete deck as incomplete
    rather than inventing a value (issue #302: 46 fleet decks failed at the
    solver and had to be told apart from complete ones).
  * `balance_trips` interpolates the zero crossing of the cycle-averaged
    hold current and returns None where the tau grid does not bracket it.
  * `grade` encodes row 16's floor and hysteresis and the DR-015 Decision 3
    band exactly as RECORD-003 states them, including the 2.75 % of `T_ref`
    hysteresis floor and the both-trips-inside-`T_ref`/2 reach rule.
  * `delays` returns the grid point exactly and interpolates off-grid sides
    as `t = t_int + k * side^2`.

Run from the repo root:
    python3 -B sim/sg13g2-lock-detector-window/testbench/test_tb50_decks.py
"""
import importlib.util
import csv
import json
import pathlib
import sys
import tempfile
import unittest
from types import SimpleNamespace

sys.dont_write_bytecode = True

HERE = pathlib.Path(__file__).resolve().parent


def _load(name):
    spec = importlib.util.spec_from_file_location(name, HERE / (name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


d = _load("tb50_decks")
r = _load("run_tb50")

CORNER = ("mos_tt", "res_typ", "cap_typ", 27, 3.3)


def char_stdout(n_v=6, with_meas=True, with_dc=True):
    """A synthetic char-deck stdout in ngspice's own layout."""
    L = ["* issue #302 lock_detector trip-model characterization deck: x", "", "DCMARK",
         " " * 80 + "* issue #302 ... title echoed by ngspice" + " " * 20,
         " " * 100,
         "Index   v-sweep         v(vin)          ir0             ir1",
         "-" * 40]
    if with_dc:
        for i in range(n_v):
            cells = ["%.6e" % (0.5 * i), "0.000000e+00"]
            cells += ["%.6e" % ((len(d.RL) - j) * 1e-6 - 1e-6 * i) for j in range(len(d.RL))]
            cells += ["%.6e" % ((len(d.XM) - j) * 1e-6 + 0.0) for j in range(len(d.XM))]
            L.append("%d\t%s\t" % (i, "\t".join(cells)))
        if n_v > 3:        # ngspice re-prints the header every 55 rows
            L[7:7] = ["", " " * 100, "Index   v-sweep         v(vin)", "-" * 40]
    L.append("Doing analysis at TEMP = 27.000000 and TNOM = 27.000000")
    if with_meas:
        for k in range(len(d.XC1)):
            L.append("tload%d              =  %d.%01de-09 targ=  1.1e-08 trig=  1.0e-08" % (k, k + 1, k))
            L.append("tbare%d              =  %d.%01de-09 targ=  1.1e-08 trig=  1.0e-08" % (k, k + 1, k))
        for s in range(len(d.FP)):
            L.append("vthp%d               =  %.5e" % (s, 2.0 + 0.1 * s))
            L.append("vthm%d               =  %.5e" % (s, 1.2 - 0.1 * s))
    return "\n".join(L) + "\n"


class CharParse(unittest.TestCase):
    def test_complete_deck(self):
        out = d.char_parse(char_stdout())
        self.assertTrue(d.char_complete(out))
        self.assertEqual(out["tbare"][:3], [1.0e-9, 2.1e-9, 3.2e-9])
        self.assertEqual(out["vthp"][2], 2.2)
        self.assertEqual(out["vthm"][2], 1.0)
        V, IR, IM = out["dc"]
        self.assertEqual(len(V), 6)
        self.assertEqual(V[3], 1.5)
        self.assertAlmostEqual(IR[0][3], 3e-6)
        self.assertAlmostEqual(IR[5][3], 2e-6)
        self.assertAlmostEqual(IM[0][0], 35e-6)
        self.assertAlmostEqual(IM[34][0], 1e-6)
        self.assertEqual(len(IM), len(d.XM))

    def test_missing_meas_is_incomplete_not_invented(self):
        out = d.char_parse(char_stdout(with_meas=False))
        self.assertFalse(d.char_complete(out))
        self.assertIsNone(out["tbare"][0])

    def test_missing_dc_table(self):
        out = d.char_parse(char_stdout(with_dc=False))
        self.assertIsNone(out["dc"])
        self.assertFalse(d.char_complete(out))


class BalanceTrips(unittest.TestCase):
    def test_interpolates_both_crossings(self):
        taus = [2.0, 2.5, 3.0, 3.5]
        ih = {0: 1.0, 1: 2.0, 2: 0.5, 3: 1.0, 4: -0.5, 5: 0.0, 6: -1.0, 7: -1.0}
        a, dd = d.balance_trips(ih, taus)
        # a: +0.5 at 2.5 ns, -0.5 at 3.0 ns -> 2.75; d: exactly zero at 3.0 ns
        self.assertAlmostEqual(a, 2.75)
        self.assertAlmostEqual(dd, 3.0)

    def test_unbracketed_is_none(self):
        taus = [2.0, 2.5]
        self.assertEqual(d.balance_trips({0: 1.0, 1: 1.0}, taus), (None, None))
        self.assertEqual(d.balance_trips({}, taus), (None, None))

    def test_parse_measures(self):
        self.assertEqual(d.balance_parse("ih3   =  -1.5e-07 from=1e-07 to=2e-07\nih0 = 2e-07\n"),
                         {3: -1.5e-07, 0: 2e-07})


class Grade(unittest.TestCase):
    T = 1 / 50e6

    def test_pullup_conducts_during_discharge(self):
        dc = ([0, 1], [[1.0, 2.0]], [[4.0, 6.0]])
        sample = {"dc": dc, "vthp": [1], "vthm": [0]}
        irp, imp, irm, imm = r.currents_at(sample, 0, 0, 0)
        gp, gm = r.duty(irp, imp), r.duty(irm, imm)
        self.assertAlmostEqual(2 - gp * 6, 0)
        self.assertAlmostEqual(1 - gm * 4, 0)

    def test_hot_slow_releases_exceed_half_period(self):
        with (HERE.parent / "corners/trip_model_50mhz.csv").open() as fh:
            rows = [row for row in csv.DictReader(fh) if row["mos"] == "mos_ss" and
                    row["res"] == "res_bcs" and row["temp_c"] == "125" and row["vsup_v"] == "3.0"]
        self.assertEqual({row["cap"] for row in rows}, set(d.CAP))
        for row in rows:
            derived = dict(zip(r.MODEL_COLUMNS, r.model_row([row[c] for c in r.MODEL_INPUTS])))
            self.assertTrue(20.73 < float(derived["24p4MHz_d_s"]) * 1e9 < 21.94)
            self.assertEqual(derived["24p4MHz_reach"], 0)
            self.assertEqual(derived["24p4MHz_hys_ok"], 1)

    def test_landed_nominal_point_is_reachable_and_in_band(self):
        # RECORD-003 §4 nominal: t=4.21 ns, a=4.93 ns, d=6.74 ns
        fl, rc, bd, hy, ho = r.grade(self.T, 4.16e-9, 4.21e-9, 4.93e-9, 6.74e-9)
        self.assertEqual((fl, rc, bd, ho), (1, 1, 1, 1))
        self.assertAlmostEqual(hy, (6.74 - 4.93) / 4.21, places=6)

    def test_delay_floor_binds(self):
        self.assertEqual(r.grade(self.T, 2.49e-9, 2.55e-9, 3.0e-9, 5.0e-9)[:3], (0, 1, 0))
        self.assertEqual(r.grade(self.T, 2.5e-9, 2.49e-9, 3.0e-9, 5.0e-9)[:3], (0, 1, 0))

    def test_hysteresis_floor_is_max_of_three_terms(self):
        # d - a = 0.6 ns against t = 2.0 ns: clears 0.55 ns (2.75 % T) and 0.25 t
        self.assertEqual(r.grade(self.T, 2.0e-9, 2.0e-9, 3.0e-9, 3.6e-9)[4], 1)
        # 0.25 * t_bare = 0.625 ns fails it
        self.assertEqual(r.grade(self.T, 2.5e-9, 2.0e-9, 3.0e-9, 3.6e-9)[4], 0)
        # d - a = 0.54 ns is under the 2.75 % T floor
        self.assertEqual(r.grade(self.T, 2.0e-9, 2.0e-9, 3.0e-9, 3.54e-9)[4], 0)

    def test_reach_requires_both_trips_inside_half_period(self):
        self.assertEqual(r.grade(self.T, 3e-9, 3e-9, 5.0e-9, 9.9e-9)[1], 1)
        self.assertEqual(r.grade(self.T, 3e-9, 3e-9, 5.0e-9, 10.0e-9)[1], 1)
        self.assertEqual(r.grade(self.T, 3e-9, 3e-9, 5e-9, 10.001e-9)[1], 0)
        self.assertEqual(r.grade(self.T, 3e-9, 3e-9, 5e-9, 5.1e-9)[1:3], (1, 0))

    def test_band_edges(self):
        al, ah, dl, dh = r.BAND
        self.assertEqual(r.grade(self.T, 3e-9, 3e-9, al * self.T, dl * self.T)[2], 1)
        self.assertEqual(r.grade(self.T, 3e-9, 3e-9, ah * self.T, dh * self.T)[2], 1)
        # assertion 5.01 ns is above the 25 % ceiling: reachable, not in band
        self.assertEqual(r.grade(self.T, 3e-9, 3e-9, 5.01e-9, 7.0e-9)[1:3], (1, 0))


class Delays(unittest.TestCase):
    def test_grid_point_is_exact(self):
        out = d.char_parse(char_stdout())
        self.assertEqual(r.delays(out, 36), (out["tbare"][5], out["tload"][5]))

    def test_off_grid_follows_square_law(self):
        out = d.char_parse(char_stdout())
        tb36, tb40 = out["tbare"][5], out["tbare"][6]
        k = (tb40 - tb36) / (1600 - 1296)
        self.assertAlmostEqual(r.delays(out, 38)[0], tb36 - k * 1296 + k * 38 ** 2)
        self.assertEqual(len(r.delays(out, 38)), 2)


class Rendering(unittest.TestCase):
    def test_char_deck_carries_grid_and_pdk_placeholder(self):
        t = d.char_deck(CORNER, pdkv=d.PDKV_BATCH)
        self.assertIn(".lib $PDK_ROOT/ihp-sg13g2/libs.tech/ngspice/models/cornerMOShv.lib mos_tt", t)
        self.assertIn("XRPU VDD VWIN sub! rhigh w={RW} l={RL} m=1 b=0", t)
        # the parameterized cell definitions carry one each
        self.assertEqual(t.count("delaywin_p CW="), len(d.XC1) + 1)
        self.assertEqual(t.count("lock_detector_p RW="), len(d.XC1))
        self.assertEqual(t.count("schmitt_p FP="), len(d.FP) + 1)
        self.assertEqual(t.count("rhigh w=0.5u l="), len(d.RL))
        self.assertIn("XMPD VWIN WIDE VSS VSS sg13_hv_nmos w={XW} l={XL} ng=1 m=1", t)

    def test_extended_request_recovers_the_original_followup_grid(self):
        with tempfile.TemporaryDirectory() as tmp:
            r.cmd_balance_extend(SimpleNamespace(
                balance=HERE.parent / "corners/balance_50mhz.csv", max_workers=8, work=tmp,
                sizing="0.5u,700u,0.25u,8u,45u,45u,37u,2"))
            work = pathlib.Path(tmp)
            meta = json.loads((work / "meta.json").read_text())
            self.assertEqual(len(meta), 11)
            for tag, m in meta.items():
                self.assertEqual(m["taus"], [8.5, 9.0, 9.5, 10.0])
                deck = (work / "request" / (tag + ".sp")).read_text()
                self.assertEqual(deck.count("meas tran ih"), 8)
                self.assertIn("10.5n 20n)", deck)

    def test_balance_deck_holds_vwin_without_schmitt(self):
        t = d.balance_deck(CORNER, ["0.5u", "700u", "0.25u", "8u", "45u", "45u", "37u", "2"], 2.29, 0.96)
        self.assertNotIn("lock_detector_p RW=", t)
        self.assertNotIn("XSCH ", t.split(".subckt lock_detector_nb")[1])
        self.assertEqual(t.count("lock_detector_nb RW=0.5u RL=700u XW=0.25u XL=8u CW=45u CL=45u XC1=37u"),
                         2 * len(d.BAL_TAUS))
        self.assertEqual(t.count(" dc 2.29"), len(d.BAL_TAUS))
        self.assertEqual(t.count(" dc 0.96"), len(d.BAL_TAUS))
        # tau in ns: a 2.0 ns point gives UP a 2.5 ns high time and DN a 7.0 ns start
        self.assertIn("pulse(0 3.3 5n 100p 100p 2.5n 20n)", t)
        self.assertIn("pulse(0 3.3 7n 100p 100p 0.5n 20n)", t)

    def test_corners(self):
        self.assertEqual(len(d.corners("full405")), 405)
        grid = d.corners("consumer45")
        self.assertEqual(len(set(grid)), 45)
        self.assertEqual({(r, c) for m, r, c, t, v in grid}, set(zip(d.RES, d.CAP)))
        self.assertEqual({(t, v) for m, r, c, t, v in grid}, {(t, 3.3) for t in d.TEMP})
        self.assertEqual(len(d.corners("model45")), 45)
        self.assertEqual(len(d.corners("pvt45")), 45)
        self.assertEqual(len(d.corners("valid82")), 85)
        self.assertEqual(d.tag_of(("mos_ff", "res_bcs", "cap_bcs", -40, 3.6)), "mos_ff_res_bcs_cap_bcs_m40_3p6V")

    def test_write_request_shape(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = d.write_request(tmp, [("u1", "* a\n"), ("u2", "* b\n")], 600, max_workers=4)
            req = json.loads(p.read_text())
            self.assertEqual(req["backend"], "batch")
            self.assertEqual([x["id"] for x in req["decks"]], ["u1", "u2"])
            self.assertEqual(req["options"], {"timeout_s": 600, "keep_artifacts": True, "max_workers": 4})
            self.assertEqual(req["decks"][0]["inputs"], [{"path": "spiceinit.txt", "name": ".spiceinit"}])
            self.assertEqual((p.parent / "spiceinit.txt").read_text(), d.SPICEINIT)
            self.assertEqual((p.parent / "u2.sp").read_text(), "* b\n")


class Ladder(unittest.TestCase):
    def test_state_and_parse(self):
        self.assertEqual(d.ladder_state({"la_min": 3.2, "la_max": 3.3}, "la", 3.3), "OUT")
        self.assertEqual(d.ladder_state({"la_min": 0.0, "la_max": 0.1}, "la", 3.3), "IN")
        self.assertEqual(d.ladder_state({"la_min": 0.0, "la_max": 3.3}, "la", 3.3), "TOG")
        self.assertEqual(d.ladder_state({}, "la", 3.3), "NA")

    def test_failed_window_and_retry(self):
        good = "".join(f"{k} = 1.23e+00 from= 1.96e-06 to= 2e-06\n"
                       for k in ("va_avg", "vb_avg", "la_avg", "lb_avg"))
        good += "".join(f"{k} = 0 at= 2e-06\n" for k in ("la_min", "la_max", "lb_min", "lb_max"))
        with tempfile.TemporaryDirectory() as tmp:
            work = pathlib.Path(tmp)
            for name in ("out", "retry/out"):
                (work / name / "point").mkdir(parents=True)
            (work / "meta.json").write_text(json.dumps({"point": {"corner": CORNER, "tstop": 2e-6,
                                                                   "fref": 50e6, "tau_ns": 3}}))
            primary = work / "out/point/stdout.bin"
            primary.write_text(good.replace("2e-06", "1.98e-06"))
            args = SimpleNamespace(work=work, out=work / "ladder.csv")

            def row():
                r.cmd_ladder_reduce(args)
                with args.out.open() as fh:
                    return next(csv.DictReader(fh))

            self.assertEqual(row()["lock_charged_start_state"], "NA")
            primary.write_text(good)
            (work / "out/point/stderr.bin").write_text("Timestep too small")
            self.assertEqual(row()["vwin_charged_start_avg_v"], "NA")
            retry = work / "retry/out/point/stdout.txt"
            retry.write_text(good)
            self.assertEqual(row()["vwin_charged_start_avg_v"], "1.23")
            self.assertEqual(row()["lock_charged_start_state"], "IN")
            retry.write_text(good.replace("lb_max =", "unavailable ="))
            self.assertEqual(row()["lock_charged_start_state"], "NA")

    def test_settling_budget(self):
        self.assertEqual(d.ladder_tstop(50e6, 5.78e-6), 1156 * 20e-9)
        self.assertAlmostEqual(d.rc_time_constant(700, 45), 5.783e-6)


if __name__ == "__main__":
    unittest.main(verbosity=2)
