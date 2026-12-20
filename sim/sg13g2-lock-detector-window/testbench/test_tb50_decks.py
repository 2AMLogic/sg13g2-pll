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


if __name__ == "__main__":
    unittest.main(verbosity=2)
