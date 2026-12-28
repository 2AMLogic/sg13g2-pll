#!/usr/bin/env python3
"""Offline self-test for the #302 deck generators, parsers and grader
(`tb50_decks.py`, `run_tb50.py`).

    python3 -I test_tb50_decks.py

Stdlib `unittest`, offline, no PDK / ngspice / klt: deck RENDERING, stdout
PARSING and GRADING only.  Nothing is simulated and no measurement is claimed.

Load-bearing properties:
  * `char_parse` reads the paginated `print` table ngspice emits for the DC
    sweep (a title line and page breaks between the marker and the rows) and
    the `meas` lines after it. The reducer requires the full 0..VDD sweep
    and every requested current column, using a complete retry when needed.
  * The balance reducer requires a complete averaging window for every
    hold current and tries a complete retry before publishing a trip.
    `balance_trips` interpolates the zero crossing of the cycle-averaged
    hold current and returns None where the tau grid does not bracket it.
  * `grade` encodes row 16's floor and hysteresis and the DR-015 Decision 3
    band exactly as RECORD-003 states them, including the 2.75 % of `T_ref`
    hysteresis floor and the both-trips-inside-`T_ref`/2 reach rule.
  * `delays` returns the grid point exactly and interpolates off-grid sides
    as `t = t_int + k * side^2`.

Run from the repo root:
    python3 -B sim/sg13g2-lock-detector-window/testbench/test_tb50_decks.py
"""
import csv
from contextlib import redirect_stdout
import io
import hashlib
import importlib.util
import json
import math
import pathlib
import shutil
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
r3 = _load("run_tb303")

CORNER = ("mos_tt", "res_typ", "cap_typ", 27, 3.3)


def char_stdout(n_v=None, with_meas=True, with_dc=True, vsup=3.3):
    """A synthetic char-deck stdout in ngspice's own layout."""
    if n_v is None:
        n_v = round(vsup / d.DC_STEP) + 1
    header = "Index   v-sweep         v(vin)          " + "   ".join(d.DC_CURRENTS)
    L = ["* issue #302 lock_detector trip-model characterization deck: x", "", "DCMARK",
         " " * 80 + "* issue #302 ... title echoed by ngspice" + " " * 20,
         " " * 100,
         header,
         "-" * 40]
    if with_dc:
        for i in range(n_v):
            v = d.DC_STEP * i
            cells = ["%.6e" % v, "0.000000e+00"]
            cells += ["%.6e" % ((len(d.RL) - j) * 1e-6 * (1 - v / vsup)) for j in range(len(d.RL))]
            cells += ["%.6e" % ((len(d.XM) - j) * 1e-6 + 0.0) for j in range(len(d.XM))]
            if i and i % 55 == 0:  # ngspice re-prints the header between pages
                L.extend(["", " " * 100, header, "-" * 40])
            L.append("%d\t%s\t" % (i, "\t".join(cells)))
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
        self.assertTrue(d.char_complete(out, CORNER[4]))
        self.assertEqual(out["tbare"][:3], [1.0e-9, 2.1e-9, 3.2e-9])
        self.assertEqual(out["vthp"][2], 2.2)
        self.assertEqual(out["vthm"][2], 1.0)
        V, IR, IM = out["dc"]
        self.assertEqual(len(V), 166)
        self.assertEqual(V[75], 1.5)
        self.assertEqual(V[-1], 3.3)
        self.assertAlmostEqual(IR[0][75], 6e-6 * (1 - 1.5 / 3.3), places=12)
        self.assertAlmostEqual(IR[5][75], 1e-6 * (1 - 1.5 / 3.3), places=12)
        self.assertAlmostEqual(IM[0][0], 35e-6)
        self.assertAlmostEqual(IM[34][0], 1e-6)
        self.assertEqual(len(IM), len(d.XM))

    def test_missing_meas_is_incomplete_not_invented(self):
        out = d.char_parse(char_stdout(with_meas=False))
        self.assertFalse(d.char_complete(out, CORNER[4]))
        self.assertIsNone(out["tbare"][0])

    def test_missing_dc_table(self):
        out = d.char_parse(char_stdout(with_dc=False))
        self.assertIsNone(out["dc"])
        self.assertFalse(d.char_complete(out, CORNER[4]))

    def test_dc_requires_all_samples_and_current_columns(self):
        for vsup in d.VSUP:
            with self.subTest(vsup=vsup):
                self.assertTrue(d.char_complete(d.char_parse(char_stdout(vsup=vsup)), vsup))
        good = char_stdout()
        lines = good.splitlines()
        row = next(line for line in lines if line.startswith("55\t"))
        malformed = [
            char_stdout(n_v=56),  # DC stops at 1.10 V, transients report all measurements
            char_stdout(n_v=165),  # only the last sample is missing
            good.replace(row + "\n", ""),  # missing interior sample
            good.replace(row, row.replace("1.100000e+00", "1.080000e+00", 1)),
            good.replace(row, "\t".join(row.split()[:-1])),
            good.replace(row, "\t".join(row.split()[:3])),
            good.replace("im34", "unmeasured"),
            good.replace(row, "\t".join(row.split()[:-1] + ["nan"])),
            good.replace("vthp4               =  2.40000e+00", "vthp4 = 4.0"),
        ]
        for i, bad in enumerate(malformed):
            with self.subTest(case=i):
                self.assertFalse(d.char_complete(d.char_parse(bad), CORNER[4]))

    def test_reducer_accepts_complete_retry_or_omits_corner(self):
        tag = d.tag_of(CORNER)
        with tempfile.TemporaryDirectory() as tmp:
            work = pathlib.Path(tmp)
            (work / "meta.json").write_text(json.dumps({tag: CORNER}))
            primary = work / "out" / tag / "stdout.bin"
            retry = work / "retry/out" / tag / "stdout.txt"
            for path in (primary, retry):
                path.parent.mkdir(parents=True)
            args = SimpleNamespace(work=work, out=work / "result.csv",
                                   sizing="0.5u,700u,0.25u,8u,45u,45u,36u,2", side=None)

            def reduce_rows():
                r.cmd_char_reduce(args)
                with args.out.open() as fh:
                    return list(csv.DictReader(fh))

            primary.write_text(char_stdout(n_v=56))
            self.assertEqual(reduce_rows(), [])
            with self.assertRaisesRegex(SystemExit, "No complete characterization"):
                r.cmd_char_search(SimpleNamespace(work=work))
            # Missing a current column also makes the retry unusable.
            retry.write_text(char_stdout().replace("im34", "unmeasured"))
            self.assertEqual(reduce_rows(), [])
            retry.write_text(char_stdout())
            row, = reduce_rows()
            self.assertEqual(row["corner_tag"], tag)
            self.assertAlmostEqual(float(row["i_rpu_at_vthp_a"]), 3e-6 * (1 - 2.4 / 3.3), places=12)
            self.assertAlmostEqual(float(row["50MHz_a_s"]) * 1e9,
                                   6.5 + 20 * 3e-6 * (1 - 2.4 / 3.3) / 24e-6, places=5)
            # A complete primary still takes precedence over a complete retry.
            primary.write_text(char_stdout().replace("vthp4               =  2.40000e+00", "vthp4 = 2.0"))
            self.assertEqual(float(reduce_rows()[0]["vth_rising_v"]), 2.0)

            args.sizing = args.sizing.replace("0.5u,", "1u,", 1)
            with self.assertRaisesRegex(SystemExit, "Unsupported XRPU width 1u"):
                r.cmd_char_reduce(args)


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

    def test_reducer_requires_complete_measurements_before_interpolating(self):
        tag = d.tag_of(CORNER)
        meta = {tag: dict(corner=CORNER, vthp=2.29, vthm=0.96, t_bare=4e-9,
                          t_loaded=4.2e-9, taus=[8.5, 9.0])}
        # Equal and opposite currents give a crossing halfway between the samples.
        primary_lines = [f"ih{i} = {v} from= 1.40000e-07 to= 2.00000e-07\n"
                         for i, v in enumerate([1e-6, 2e-6, -1e-6, -2e-6])]
        with tempfile.TemporaryDirectory() as tmp:
            work = pathlib.Path(tmp)
            (work / "meta.json").write_text(json.dumps(meta))
            primary = work / "out" / tag / "stdout.bin"
            retry = work / "retry/out" / tag / "stdout.txt"
            for path in (primary, retry):
                path.parent.mkdir(parents=True)
            args = SimpleNamespace(work=[work], out=work / "result.csv")

            def reduce_row():
                r.cmd_balance_reduce(args)
                with args.out.open() as fh:
                    return next(csv.DictReader(fh))

            for bad in ("".join(primary_lines).replace("2.00000e-07", "1.50000e-07"),
                        primary_lines[0].replace("1.40000e-07", "1.41000e-07")
                        + "".join(primary_lines[1:]), "".join(primary_lines[:-1])):
                primary.write_text(bad)
                row = reduce_row()
                self.assertEqual([row[k] for k in ("a_s", "d_s", "reach", "band")], ["NA"] * 4)

            # A complete retry shifts the first zero to one quarter of the interval.
            primary.write_text("".join(primary_lines).replace("2.00000e-07", "1.50000e-07"))
            retry.write_text("".join(primary_lines).replace("-1e-06", "-3e-06"))
            self.assertAlmostEqual(float(reduce_row()["a_s"]) * 1e9, 8.625)
            primary.write_text("".join(primary_lines))
            self.assertAlmostEqual(float(reduce_row()["a_s"]) * 1e9, 8.75)
            primary.with_name("stderr.bin").write_text("doAnalyses: TRAN: Timestep too small")
            self.assertAlmostEqual(float(reduce_row()["a_s"]) * 1e9, 8.625)
            retry.write_text(retry.read_text() + "tran simulation aborted\n")
            self.assertEqual(reduce_row()["hys_ok"], "NA")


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

    def test_build_uses_measured_rc_for_each_corner(self):
        cold = ("mos_tt", "res_wcs", "cap_typ", -40, 3.3)
        with tempfile.TemporaryDirectory() as tmp:
            work = pathlib.Path(tmp)
            netlist = HERE.parents[2] / "design/netlist/lock_detector.spice"
            spec = ";".join(",".join(map(str, cor)) + ":4.14" for cor in (CORNER, cold))
            r.cmd_ladder_build(SimpleNamespace(work=work, netlist=netlist, fref=50e6,
                                               spec=spec, rc="700,45", max_workers=8))
            meta = json.loads((work / "meta.json").read_text())
            self.assertEqual(len(meta), 2)
            for cor, rc in ((CORNER, 6.9022709613e-6), (cold, 10.036090580895e-6)):
                uid = d.tag_of(cor) + "_t0414"
                m = meta[uid]
                self.assertAlmostEqual(m["rc_s"] / rc, 1)
                start = m["tstop"] - 2 / m["fref"]
                self.assertGreaterEqual(start, 4 * rc)
                self.assertLess(start, 4 * rc + 1 / m["fref"])
                deck = (work / "request" / (uid + ".sp")).read_text()
                self.assertIn(f"from={start} to={m['tstop']}", deck)

    def test_unmeasured_geometry_refuses_a_settling_estimate(self):
        with self.assertRaisesRegex(ValueError, "Missing measured RC"):
            d.rc_time_constant(CORNER, 701, 45)


class SignLadder(unittest.TestCase):
    """issue #303: the two-sign ladder decks, their parser and the DR-015 bracket grades."""
    NETLIST = (HERE.parents[2] / "design/netlist/lock_detector.spice").read_text()

    def stdout_for(self, copies, t1, t2, t3, rail="OUT"):
        L = []
        for c in copies:
            v1, v2 = ("0.573301", "0.573381") if rail == "OUT" else ("2.1749", "2.1748")
            lo, hi = ("3.29856", "3.30049") if rail == "OUT" else ("-1.1e-03", "3.9e-04")
            L += [f"{c}_vwin1 = {v1} from= {t1:.6e} to= {t2:.6e}", f"{c}_vwin2 = {v2} from= {t2:.6e} to= {t3:.6e}",
                  f"{c}_lock_min = {lo} at= {t3:.6e}", f"{c}_lock_max = {hi} at= {t3:.6e}"]
        return "\n".join(L) + "\n"

    def test_deck_renders_both_signs_from_one_start(self):
        tstop = 27.66e-6
        dis = d.signladder_deck(CORNER, 4.8, 50e6, self.NETLIST, tstop, "discharged")
        chg = d.signladder_deck(CORNER, 4.8, 50e6, self.NETLIST, tstop, "charged")
        for text, copies, v0 in ((dis, ["pa", "na"], "0"), (chg, ["pb", "nb"], "3.3")):
            self.assertEqual(text.count(".subckt lock_detector UP DN LOCK VDD VSS"), 1)
            self.assertEqual(text.count("vdd 0 lock_detector\n"), len(copies))   # one instance per copy
            self.assertIn(".ic " + " ".join(f"v(x{c}.vwin)={v0}" for c in copies), text)
            self.assertEqual(text.count(".ic "), 1)
            self.assertIn("issue #303", text.splitlines()[0])
            self.assertIn(".options reltol=1e-3 abstol=1e-10 vntol=1e-5 chgtol=1e-13 itl4=5000 gmin=1e-11", text)
        # positive: UP leads (long UP pulse); negative: DN leads (long DN pulse); both end together
        self.assertIn("Vpa_up pa_up 0 pulse(0 3.3 'ttd' 'ttr' 'ttr' 'tau+trst' 'tref')", dis)
        self.assertIn("Vpa_dn pa_dn 0 pulse(0 3.3 'ttd+tau' 'ttr' 'ttr' 'trst' 'tref')", dis)
        self.assertIn("Vna_dn na_dn 0 pulse(0 3.3 'ttd' 'ttr' 'ttr' 'tau+trst' 'tref')", dis)
        self.assertIn("Vna_up na_up 0 pulse(0 3.3 'ttd+tau' 'ttr' 'ttr' 'trst' 'tref')", dis)
        self.assertNotIn("pb_", dis)
        t1, t2, t3 = d.signl_windows(tstop, 50e6)
        self.assertAlmostEqual(2 * (t3 - t2), 8e-8)
        self.assertAlmostEqual(t3 - t1, 8e-8)
        self.assertIn(f"meas tran pa_vwin1 avg v(xpa.vwin) from={t1!r} to={t2!r}", dis)
        self.assertIn(f"meas tran pa_lock_max max v(lk_pa) from={t2!r} to={t3!r}", dis)
        self.assertEqual(d.SIGNL_ANCHORS, {"discharged": [0.10, 0.12, 0.24, 0.26], "charged": [0.17, 0.19, 0.36, 0.38]})

    def test_parse_requires_every_copy_and_window(self):
        t1, t2, t3 = 1e-6, 1.2e-6, 1.4e-6
        good = self.stdout_for(["pa", "na"], t1, t2, t3)
        g = d.signl_parse(good, t1, t2, t3, ["pa", "na"])
        self.assertEqual(d.signl_copy_state(g, "pa", 3.3), "OUT")
        self.assertEqual(d.signl_copy_state(g, "na", 3.3), "OUT")
        self.assertIsNone(d.signl_parse(good.replace("na_vwin2", "nb_vwin2"), t1, t2, t3, ["pa", "na"]))
        self.assertIsNone(d.signl_parse(good + good, t1, t2, t3, ["pa", "na"]))
        self.assertIsNone(d.signl_parse(good.replace("from= 1.200000e-06 to= 1.400000e-06", "from= 1.100000e-06 to= 1.400000e-06"),
                                        t1, t2, t3, ["pa", "na"]))
        self.assertIsNone(d.signl_parse(good.replace("0.573381", "nan"), t1, t2, t3, ["pa", "na"]))

    def test_extrapolates_vwin_to_rest(self):
        rc, fref = 6.9e-6, 50e6
        # Consecutive residuals halve, approaching 2 V from either direction.
        half_life_rc = 2 / (fref * math.log(2))
        for v1, v2 in ((1.5, 1.75), (2.5, 2.25)):
            self.assertAlmostEqual(d.signl_extrapolated(v1, v2, half_life_rc, fref), 2.0)
        # the nominal 50 MHz probe's 0.18 mV drift extrapolates 31 mV further: still below V_TH+ (2.287 V)
        self.assertLess(d.signl_extrapolated(2.12234, 2.12252, rc, fref), 2.287)

    def test_bracket(self):
        T = 1 / 50e6
        pts = [(f * T, s) for f, s in ((0.10, "IN"), (0.12, "IN"), (0.24, "OUT"), (0.26, "OUT"))]
        self.assertEqual(r3.ladder_bracket(pts), (0.12 * T, 0.24 * T))
        self.assertEqual(r3.ladder_bracket(pts[:2]), (0.12 * T, None))        # nothing reached OUT: trip above the grid
        self.assertEqual(r3.ladder_bracket(pts[2:]), (0.0, 0.24 * T))         # nothing stayed IN: trip below the grid
        self.assertEqual(r3.ladder_bracket([]), (None, None))

    def test_band_grade(self):
        T = 1 / 50e6
        grade = lambda lo, hi, low, high: r3.band_grade(None if lo is None else lo * T, None if hi is None else hi * T, T, low, high)
        self.assertEqual(grade(0.12, 0.24, 0.11, 0.25), "pass")
        self.assertEqual(grade(0.26, 0.30, 0.11, 0.25), "miss")             # wholly above the assertion ceiling
        self.assertEqual(grade(0.0, 0.10, 0.11, 0.25), "miss")              # wholly below the assertion floor
        self.assertEqual(grade(0.24, 0.26, 0.11, 0.25), "unresolved")       # straddles the ceiling
        self.assertEqual(grade(0.10, 0.12, 0.11, 0.25), "unresolved")       # straddles the floor
        self.assertEqual(grade(0.30, None, 0.11, 0.25), "miss")             # unbracketed above a last IN past the ceiling
        self.assertEqual(grade(0.24, None, 0.11, 0.25), "unresolved")       # unbracketed above, last IN inside the band
        self.assertEqual(grade(None, 0.10, 0.11, 0.25), "miss")             # below the grid, under the floor
        self.assertEqual(grade(None, 0.12, 0.11, 0.25), "unresolved")
        self.assertEqual(grade(0.19, 0.36, 0.18, 0.37), "pass")
        self.assertEqual(grade(0.12, 0.17, 0.18, 0.37), "miss")             # release bracket wholly below its floor

    def render_ladder_fixture(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        work = pathlib.Path(temp.name)
        netlist = HERE.parents[2] / "design/netlist/lock_detector.spice"
        r3.cmd_signl_build(SimpleNamespace(work=work, fref=50e6, netlist=netlist, grid=None, corners=",".join(map(str, CORNER)),
                                          rc="700,45", settle_rc=4.0, refine=None, shard=(0, 1), max_workers=8, timeout=600))
        meta = json.loads((work / "meta.json").read_text())
        self.assertEqual(len(meta), 8)
        dut = json.loads((work / "dut.json").read_text())
        self.assertEqual(dut["sha256"], hashlib.sha256(netlist.read_bytes()).hexdigest())
        fracs = sorted(m["tau_frac"] for m in meta.values())
        self.assertEqual(fracs, sorted(sum(d.SIGNL_ANCHORS.values(), [])))
        # rails: assertion trip between 0.12 and 0.24 T, release between 0.19 and 0.36 T, both signs alike
        rails = {0.10: "IN", 0.12: "IN", 0.24: "OUT", 0.26: "OUT", 0.17: "IN", 0.19: "IN", 0.36: "OUT", 0.38: "OUT"}
        for uid, m in meta.items():
            out = work / "out" / uid
            out.mkdir(parents=True)
            t1, t2, t3 = m["windows"]
            (out / "stdout.bin").write_text(self.stdout_for(d.SIGNL_STARTS[m["start"]], t1, t2, t3, rails[m["tau_frac"]]))
        delay = work / "delay.csv"
        with delay.open("w", newline="") as fh:
            w = csv.writer(fh, lineterminator="\n")
            w.writerow(r3.DELAY_COLS)
            w.writerow([d.tag_of(CORNER), *CORNER, 4.2e-9, 4.3e-9, 2e-10, 1.4e-8, 1, "ok"])
        args = SimpleNamespace(raw=work / "raw.csv", out=work / "trips.csv", work=[work], delay=delay,
                               model=r3.HERE.parent / "corners/trip_model_50mhz.csv")
        r3.cmd_signl_reduce(args)
        return work, args, meta

    def test_build_and_reduce_grade_the_settled_rails(self):
        work, args, meta = self.render_ladder_fixture()
        with args.out.open() as fh:
            trips = list(csv.DictReader(fh))
        self.assertEqual([t["sign"] for t in trips], ["neg", "pos"])
        for t in trips:
            self.assertEqual((t["a_grade"], t["d_grade"]), ("pass", "pass"))
            self.assertEqual((float(t["a_lo_frac"]), float(t["a_hi_frac"])), (0.12, 0.24))
            self.assertEqual((float(t["d_lo_frac"]), float(t["d_hi_frac"])), (0.19, 0.36))
            self.assertEqual((t["floor"], t["reach"], t["steady"]), ("1", "1", "1"))
            # d_lo - a_hi = 3.8 - 4.8 < 0: the anchor brackets cannot bound the separation from
            # below, but d_hi - a_lo = 7.2 - 2.4 clears the floor, so hysteresis is unresolved
            self.assertEqual((t["hysteresis_lo_ns"], t["hys_ok"], t["verdict"]), ("-1", "unresolved", "unresolved"))
        # a still-drifting OUT copy at 0.24 T (VWIN rising toward V_TH+) grades nothing: pos loses
        # its upper assertion edge, (0.12, 0.26] straddles the ceiling; neg is unchanged
        uid = next(u for u, m in meta.items() if m["start"] == "discharged" and m["tau_frac"] == 0.24)
        (work / "out" / uid / "stdout.bin").write_text(
            self.stdout_for(["pa", "na"], *meta[uid]["windows"]).replace("pa_vwin1 = 0.573301", "pa_vwin1 = 0.373301"))
        r3.cmd_signl_reduce(args)
        with args.out.open() as fh:
            neg, pos = list(csv.DictReader(fh))
        self.assertEqual((pos["a_grade"], pos["a_hi_frac"], pos["verdict"]), ("unresolved", "0.26", "unresolved"))
        self.assertIn("drifting 4.8", pos["note"])
        self.assertEqual((neg["a_grade"], neg["verdict"]), ("pass", "unresolved"))
        # a VWIN creeping up far below V_TH+ with a clean IN rail is settled (RECORD-004's slow-corner case)
        (work / "out" / uid / "stdout.bin").write_text(
            self.stdout_for(["pa", "na"], *meta[uid]["windows"]).replace("pa_vwin1 = 0.573301", "pa_vwin1 = 0.373301")
            .replace("pa_lock_min = 3.29856", "pa_lock_min = 1e-06").replace("pa_lock_max = 3.30049", "pa_lock_max = 2e-06")
            .replace("pa_vwin2 = 0.573381", "pa_vwin2 = 3.22998"))
        r3.cmd_signl_reduce(args)
        with args.out.open() as fh:
            neg, pos = list(csv.DictReader(fh))
        self.assertEqual((pos["a_grade"], pos["a_hi_frac"], pos["note"]), ("unresolved", "0.26", ""))
        self.assertNotIn("drifting", neg["note"])
        (work / "out" / uid / "stdout.bin").write_text(self.stdout_for(["pa", "na"], *meta[uid]["windows"]))
        # a TOG rail at 0.26 T is chatter: a definite miss even though the bracket still passes
        uid = next(u for u, m in meta.items() if m["start"] == "discharged" and m["tau_frac"] == 0.26)
        (work / "out" / uid / "stdout.bin").write_text(
            self.stdout_for(["pa", "na"], *meta[uid]["windows"]).replace("na_lock_min = 3.29856", "na_lock_min = 0.5"))
        r3.cmd_signl_reduce(args)
        with args.out.open() as fh:
            neg, pos = list(csv.DictReader(fh))
        self.assertEqual((neg["steady"], neg["verdict"]), ("0", "miss"))
        self.assertIn("TOG 5.2", neg["note"])
        self.assertEqual((pos["steady"], pos["verdict"]), ("1", "unresolved"))
        # a unit with no output is reported, never graded
        shutil.rmtree(work / "out" / uid)
        r3.cmd_signl_reduce(args)
        with args.out.open() as fh:
            neg, pos = list(csv.DictReader(fh))
        self.assertEqual((pos["a_grade"], pos["a_hi_frac"], pos["verdict"]), ("pass", "0.24", "unresolved"))
        self.assertIn("missing 5.2", pos["note"])


    def test_regrade_floor_one_sided_and_inverted_brackets(self):
        work, args, _ = self.render_ladder_fixture()
        delay = args.delay
        with args.raw.open() as fh:
            raw = list(csv.DictReader(fh))
        replay = SimpleNamespace(input=work / "input.csv", raw=work / "replayed.csv",
                                 out=args.out, rc="700,45", delay=delay)

        def regrade(rows):
            with replay.input.open("w", newline="") as fh:
                writer = csv.DictWriter(fh, fieldnames=r3.RAW_COLS)
                writer.writeheader()
                writer.writerows(rows)
            log = io.StringIO()
            with redirect_stdout(log):
                r3.cmd_signl_regrade(replay)
            with replay.out.open() as fh:
                return list(csv.DictReader(fh)), log.getvalue()

        def at_tau(row, ns):
            return dict(row, tau_ns=str(ns), tau_frac=str(ns / 20))

        narrow = [at_tau(r, 2.6) if r["tau_frac"] == "0.2400" else r for r in raw]
        passed, log = regrade(narrow)
        self.assertEqual([r["verdict"] for r in passed], ["pass", "pass"])
        self.assertIn("verdict 2/0/0, a 2/0/0, d 2/0/0; reach 1/0/NA 2/0/0; steady 2; hys_ok 2", log)

        # A 2.4 ns bare delay fails even when both trip bands and separation pass.
        good_delay = delay.read_text()
        delay.write_text(good_delay.replace("4.2e-09", "2.4e-09").replace(",1,ok", ",0,ok"))
        failed, log = regrade(narrow)
        self.assertEqual([(r["floor"], r["verdict"]) for r in failed], [("0", "miss")] * 2)
        self.assertIn("verdict 0/2/0", log)
        delay.write_text(good_delay)

        # No release upper edge is needed for a separation lower bound.
        open_release = [r for r in narrow if r["start"] != "charged" or r["state"] == "IN"]
        bounded, _ = regrade(open_release)
        for row in bounded:
            self.assertEqual((row["d_hi_ns"], row["hysteresis_lo_ns"], row["hys_ok"]), ("NA", "1.2", "1"))
        # Conversely, an upper bound alone can prove a hysteresis miss.
        open_assert = [at_tau(r, 7) if r["tau_frac"] == "0.1200" else r for r in raw
                       if r["start"] != "discharged" or r["state"] == "IN"]
        bounded, _ = regrade(open_assert)
        for row in bounded:
            self.assertEqual((row["a_hi_ns"], row["hysteresis_lo_ns"], row["hys_ok"]), ("NA", "NA", "0"))

        # Move the last discharged IN past its first OUT. The charged ladder is independent.
        inverted = [at_tau(r, 5.4) if r["tau_frac"] == "0.1200" else r for r in raw]
        bounded, _ = regrade(inverted)
        for row in bounded:
            self.assertEqual((row["a_lo_ns"], row["a_hi_ns"], row["a_grade"]), ("NA", "NA", "unresolved"))
            self.assertEqual((row["d_grade"], row["hys_ok"], row["reach"]), ("pass", "NA", "NA"))
            self.assertIn("discharged: non-monotonic", row["note"])

class DelayFloors(unittest.TestCase):
    def test_deck_measures_bare_and_loaded_rising_delay_through_the_pfd(self):
        netlist = (HERE.parents[2] / "design/netlist/lock_detector.spice").read_text()
        t = d.delay_deck(CORNER, netlist)
        self.assertEqual(t.count(".subckt lock_detector UP DN LOCK VDD VSS"), 1)
        self.assertIn("Xw wstep wout vdd 0 delaywin_hv", t)
        self.assertIn("Xd up dn lkd vdd 0 lock_detector", t)
        self.assertIn("Vup up 0 pulse(0 3.3 60n 100p 100p 15n 1000n)", t)
        self.assertIn("Vdn dn 0 pulse(0 3.3 74n 100p 100p 1n 1000n)", t)
        self.assertIn("meas tran t_bare trig v(wstep) val=1.65 rise=1 targ v(wout) val=1.65 rise=1", t)
        self.assertIn("meas tran t_loaded trig v(xd.err) val=1.65 rise=1 targ v(xd.errd) val=1.65 rise=1", t)
        self.assertIn("meas tran w_err trig v(xd.err) val=1.65 rise=1 targ v(xd.err) val=1.65 fall=1", t)
        self.assertNotIn("fref", t)

    def test_reduce_grades_the_floor_and_flags_a_short_pulse(self):
        work = pathlib.Path(tempfile.mkdtemp())
        (work / "meta.json").write_text(json.dumps({d.tag_of(CORNER): list(CORNER), "other_27_3V": ["mos_tt", "res_typ", "cap_typ", 27, 3.0]}))
        out = work / "out" / d.tag_of(CORNER)
        out.mkdir(parents=True)
        lines = "t_bare = 4.15501e-09 targ= 1.4e-08 trig= 1.0e-08\nt_loaded = 4.20589e-09 targ= 6.4e-08 trig= 6.0e-08\n" \
                "t_xor = 2.09745e-10 targ= 6.0e-08 trig= 6.0e-08\nw_err = 1.41868e-08 targ= 7.4e-08 trig= 6.0e-08\n"
        (out / "stdout.bin").write_text(lines)
        def floor_of(path):
            with path.open() as fh:
                return {x["corner_tag"]: x for x in csv.DictReader(fh)}[d.tag_of(CORNER)]
        args = SimpleNamespace(work=work, out=work / "delay.csv", compare=None)
        r3.cmd_delay_reduce(args)
        with args.out.open() as fh:
            rows = list(csv.DictReader(fh))
        self.assertEqual(sorted(x["corner_tag"] for x in rows), sorted([d.tag_of(CORNER), "other_27_3V"]))
        by_tag = {x["corner_tag"]: x for x in rows}
        self.assertEqual((by_tag[d.tag_of(CORNER)]["floor"], by_tag[d.tag_of(CORNER)]["unit_status"]), ("1", "ok"))
        self.assertEqual((by_tag["other_27_3V"]["floor"], by_tag["other_27_3V"]["unit_status"]), ("NA", "missing"))
        (out / "stdout.bin").write_text(lines.replace("1.41868e-08", "4.0e-09"))
        r3.cmd_delay_reduce(args)
        self.assertEqual(floor_of(args.out)["floor"], "NA")   # ERR fell before ERRD crossed
        (out / "stdout.bin").write_text(lines.replace("4.15501e-09", "2.4e-09"))
        r3.cmd_delay_reduce(args)
        self.assertEqual(floor_of(args.out)["floor"], "0")
        (out / "stdout.bin").write_text(lines)
        (out / "stderr.txt").write_text("doAnalyses: TRAN: Timestep too small")
        r3.cmd_delay_reduce(args)
        self.assertEqual(floor_of(args.out)["unit_status"], "aborted")


if __name__ == "__main__":
    unittest.main(verbosity=2)
