#!/usr/bin/env python3
"""Unit tests for gen_requests.py and collect.py (issue #846).  Stdlib only,
offline: no PDK, no ngspice, no klt.

    python3 -B sim/sg13cmos5l-pfd-cp-equal-pulse-charge/testbench/test_equal_pulse.py
"""
import copy
import json
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import collect  # noqa: E402
import gen_requests as gen  # noqa: E402

PULSE_RE = re.compile(r"pulse\(0 3\.3 (\S+) (\S+) (\S+) (\S+) (\S+)\)")


def crossings(card):
    """(50 % rise time, 50 % fall time) of a generated PULSE card."""
    td, tr, tf, pw, _per = (float(x) for x in PULSE_RE.search(card).groups())
    return td + tr / 2, td + tr + pw + tf / 2


class UnitTable(unittest.TestCase):
    def test_counts_and_ids(self):
        rows = gen.units()
        ids = [u[0] for u in rows]
        self.assertEqual(len(ids), 36)
        self.assertEqual(len(set(ids)), 36)
        groups = [u[6] for u in rows]
        self.assertEqual({g: groups.count(g) for g in set(groups)},
                         {"equal": 12, "delay": 12, "complement": 12})
        for uid in ids:
            self.assertRegex(uid, r"^[a-z0-9_]+$")

    def test_every_criterion_has_its_units(self):
        ids = {u[0] for u in gen.units()}
        for v in ("0p80", "1p19", "1p65", "2p10"):
            self.assertIn(f"pfd_v{v}_d0p00_t10", ids)
            self.assertIn(f"ideal_e100_v{v}_t10", ids)
            self.assertIn(f"ideal_epfd_v{v}_t10", ids)
            self.assertIn(f"pfdzc_v{v}_d0p00_t10", ids)
        for step in ("10", "5", "2p5"):
            for d in ("0p00", "1p00", "2p00", "2p25"):
                self.assertIn(f"pfd_v1p19_d{d}_t{step}", ids)

    def test_fine_units_run_two_cycles(self):
        self.assertEqual(gen.n_cycles(10.0), 3)
        self.assertEqual(gen.n_cycles(5.0), 2)
        self.assertAlmostEqual(gen.tstop(2.5), gen.window(2)[1] + gen.TAIL)
        names = {n for n, _ in gen.meas_cards("pfd", 2.5)}
        self.assertIn("q2", names)
        self.assertNotIn("q3", names)


class Timing(unittest.TestCase):
    def test_windows_tile_the_reference_period(self):
        a1, b1 = gen.window(1)
        a2, b2 = gen.window(2)
        self.assertAlmostEqual(a1, 15e-9)
        self.assertAlmostEqual(b1, a2)
        self.assertAlmostEqual(b2 - a2, 1 / 9.375e6)

    def test_ideal_pulses_are_750ps_and_coincide_for_both_edge_shapes(self):
        seen = set()
        for e in gen.EDGES:
            unit = (f"ideal_{e}", "ideal", "cp", 1.19, None, 10.0, "equal", e)
            cards = [ln for ln in gen.deck(unit).splitlines() if ln.startswith(("Vup ", "Vdn "))]
            self.assertEqual(len(cards), 2)
            self.assertEqual(cards[0].split(" ", 3)[3], cards[1].split(" ", 3)[3])
            rise, fall = crossings(cards[0])
            self.assertAlmostEqual(fall - rise, 750e-12, delta=1e-18)
            seen.add((round(rise * 1e15), round(fall * 1e15)))
        self.assertEqual(len(seen), 1)

    def test_fb_delay_shifts_only_fb(self):
        unit = ("x", "pfd", "cp", 1.19, 2.25, 10.0, "delay", "")
        text = gen.deck(unit)
        ref = crossings(next(ln for ln in text.splitlines() if ln.startswith("Vref ")))
        fb = crossings(next(ln for ln in text.splitlines() if ln.startswith("Vfb ")))
        self.assertAlmostEqual(fb[0] - ref[0], 2.25e-9, delta=1e-18)
        self.assertAlmostEqual(ref[0], 20.05e-9, delta=1e-18)

    def test_pulse_refuses_ramps_longer_than_the_width(self):
        with self.assertRaises(SystemExit):
            gen.pulse(0.0, 100e-12, 300e-12, 450e-12)


class Variant(unittest.TestCase):
    def test_cp_zc_moves_only_the_complement_drive(self):
        cp = (gen.SNAP / "cp.spice").read_text()
        zc = gen.cp_zc_variant(cp)
        self.assertIn(".subckt cp_zc UP DN IBP ICP IBN ICN VOUT VDD VSS", zc)
        self.assertIn("XIUP UP UPBX VDD VSS inv_hv", zc)
        self.assertIn("BUPB UPB VSS V=v(VDD,VSS)-v(UP,VSS)", zc)
        self.assertIn("BDNB DNB VSS V=v(VDD,VSS)-v(DN,VSS)", zc)
        self.assertEqual(zc.count(".ends"), 1)
        top = cp.split(".ends", 1)[0]
        kept = [ln for ln in top[top.index(".subckt cp "):].splitlines()
                if not ln.startswith((".subckt", "XIUP", "XIDN"))]
        for ln in kept:
            self.assertIn(ln, zc)

    def test_cp_zc_refuses_a_changed_snapshot(self):
        with self.assertRaises(SystemExit):
            gen.cp_zc_variant(".subckt cp UP DN\nXIUP UP UPB VDD VSS inv_hv\n.ends\n")

    def test_render_is_deterministic_and_matches_committed_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            gen.render(Path(tmp))
            for u in gen.units():
                self.assertEqual((Path(tmp) / "decks" / f"{u[0]}.sp").read_bytes(),
                                 (gen.RUN / "decks" / f"{u[0]}.sp").read_bytes())
            self.assertEqual((Path(tmp) / "request.json").read_bytes(),
                             (gen.RUN / "request.json").read_bytes())


class Collect(unittest.TestCase):
    def test_parse_reads_only_the_results_block(self):
        text = "q2 = 1.0e-15\nRESULTS-BEGIN\nq2 = -1.08783600000e-14\n\nwup2 = 7.5e-10\nRESULTS-END\nq2 = 3\n"
        self.assertEqual(collect.parse_results(text), {"q2": -1.087836e-14, "wup2": 7.5e-10})

    def test_progress_records_are_dropped_and_nothing_else(self):
        raw = b"a\n Reference value :  2.44e-07\r Reference value :  2.45e-07\rRESULTS-BEGIN\n"
        self.assertEqual(collect.PROGRESS_RE.sub(b"", raw), b"a\nRESULTS-BEGIN\n")

    def test_crossing_brackets_and_interpolates(self):
        rows = [{"fb_delay_ns": d, "q2_fc": q} for d, q in
                (("0.00", "-10.0"), ("1.00", "-7.0"), ("2.00", "-1.0"), ("2.25", "1.0"))]
        c = collect.crossing(rows)
        self.assertEqual(c["bracket_ns"], [2.0, 2.25])
        self.assertAlmostEqual(c["zero_crossing_ns"], 2.125)
        self.assertAlmostEqual(c["slope_fc_per_ns_in_bracket"], 8.0)

    def test_crossing_counts_an_exact_zero_at_any_tested_delay(self):
        for zero_at in (0, 1, 2):
            charges = [(-1.0 if i < zero_at else 1.0) for i in range(3)]
            charges[zero_at] = 0.0
            delays = (1.0, 2.0, 2.25)
            c = collect.crossing([{"fb_delay_ns": d, "q2_fc": q}
                                  for d, q in zip(delays, charges)])
            with self.subTest(zero_at=zero_at):
                self.assertEqual(c["zero_crossing_ns"], delays[zero_at])
                self.assertEqual(c["bracket_ns"], [delays[zero_at]] * 2)

    def test_no_crossing_is_reported_as_none(self):
        rows = [{"fb_delay_ns": d, "q2_fc": q} for d, q in (("0.00", "-3"), ("1.00", "-2"))]
        c = collect.crossing(rows)
        self.assertIsNone(c["bracket_ns"])
        self.assertIsNone(c["zero_crossing_ns"])

    def test_unit_row_arithmetic(self):
        unit = ("u", "pfd", "cp", 1.19, 0.0, 10.0, "equal", "")
        res = {"wup2": 7.5e-10, "wdn2": 7.6e-10, "q2": -1.1e-14, "vc_pre2": 1.18,
               "vswp_pre2": 1.29, "vdump_pre2": 1.18}
        row = collect.unit_row(unit, res)
        self.assertEqual(row["wdn2_minus_wup2_ps"], "10.00")
        self.assertEqual(row["q2_fc"], "-11.0000")
        self.assertEqual(row["vswp_minus_vdump_pre2_v"], "0.11000")
        self.assertEqual(row["q3_fc"], "")

    def test_cp_zc_changes_the_complement_edges_and_width_too(self):
        loaded, problems, _ = collect.load()
        self.assertEqual(problems, [])
        rows = {u[0]: collect.complement_row(u, res) for u, res, _ in loaded}
        drawn, ideal = rows["ideal_epfd_v1p19_t10"], rows["idealzc_epfd_v1p19_t10"]
        self.assertEqual((drawn["upb_fall_90_10_ps"], drawn["upb_rise_10_90_ps"],
                          drawn["upb_low_width_ps"]), ("68.5", "101.5", "782.0"))
        self.assertEqual((ideal["upb_fall_90_10_ps"], ideal["upb_rise_10_90_ps"],
                          ideal["upb_low_width_ps"]), ("240.0", "360.0", "750.0"))
        self.assertEqual(ideal["upb_fall_after_up_rise_ps"], "0.0")


class Provenance(unittest.TestCase):
    """`load` refuses a report that does not identify every unit's inputs."""

    @classmethod
    def setUpClass(cls):
        cls.report = json.loads((collect.REPORTS / "sim.equal-pulse.json").read_text())
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.reports = Path(tmp.name) / "reports"
        shutil.copytree(collect.REPORTS, cls.reports)

    def problems(self, mutate):
        """`load`'s problems for a mutated copy of the committed report; the
        table writer must refuse whenever there are any."""
        rep = copy.deepcopy(self.report)
        mutate(rep["units"])
        (self.reports / "sim.equal-pulse.json").write_text(json.dumps(rep))
        with mock.patch.object(collect, "REPORTS", self.reports):
            problems = collect.load()[1]
            if problems:
                with self.assertRaises(SystemExit):
                    collect.check()
        return problems

    def test_committed_report_passes(self):
        self.assertEqual(self.problems(lambda units: None), [])

    def test_expected_inputs_are_the_files_the_deck_loads(self):
        with gen.CLOSURE.open() as f:
            self.assertEqual(len(f.read().splitlines()) - 1, 18)
        for unit in gen.units():
            want = collect.expected_includes(unit)
            text = gen.deck(unit)
            self.assertEqual({n for n in want if n.startswith("dut/")},
                             set(re.findall(r"^\.include (dut/\S+)$", text, re.M)))
            self.assertEqual({n for n in want if n.startswith("osdi/")},
                             set(re.findall(r"^pre_osdi (\S+)$", text, re.M)))
            self.assertLessEqual(set(re.findall(r"^\.(?:lib|include) (models/\S+)", text, re.M)),
                                 set(want))

    def test_missing_hash_map_is_refused(self):
        def drop_all(units):
            for u in units:
                del u["include_sha256"]
        bad = self.problems(drop_all)
        for unit in gen.units():
            self.assertIn(f"{unit[0]}: no sha256 reported for dut/cp.spice", bad)
        for empty in (None, {}):
            self.assertTrue(self.problems(lambda units: units[0].update(include_sha256=empty)))

    def test_each_single_missing_or_changed_hash_is_refused(self):
        uid = "pfdzc_v1p19_d0p00_t10"           # loads all four dut files
        i = next(i for i, u in enumerate(self.report["units"]) if u["id"] == uid)
        names = sorted(self.report["units"][i]["include_sha256"])
        self.assertEqual(len(names), 22)
        for name in names:
            with self.subTest(name=name):
                self.assertEqual(
                    self.problems(lambda units: units[i]["include_sha256"].pop(name)),
                    [f"{uid}: no sha256 reported for {name}"])
                self.assertEqual(
                    self.problems(lambda units: units[i]["include_sha256"].update({name: "0"})),
                    [f"{uid}: staged {name} is 0"])

    def test_unexpected_input_is_refused(self):
        uid = "ideal_e100_v1p19_t10"            # has no pfd in its deck
        i = next(i for i, u in enumerate(self.report["units"]) if u["id"] == uid)
        digest = gen.SNAPSHOTS["pfd.spice"]
        self.assertEqual(
            self.problems(lambda units: units[i]["include_sha256"].update({"dut/pfd.spice": digest})),
            [f"{uid}: unexpected input dut/pfd.spice"])

    def test_duplicate_rows_are_refused_in_either_order(self):
        uid = self.report["units"][0]["id"]
        want = [f"{uid}: 2 rows in the report, expected 1"]
        for status in ("fail", "pass"):
            dup = dict(self.report["units"][0], status=status)
            with self.subTest(status=status):
                self.assertEqual(self.problems(lambda units: units.insert(0, dup)), want)
                self.assertEqual(self.problems(lambda units: units.append(dup)), want)

    def test_missing_failed_and_unknown_units_are_refused(self):
        uid = self.report["units"][0]["id"]
        self.assertEqual(self.problems(lambda units: units.pop(0)),
                         [f"{uid}: 0 rows in the report, expected 1"])
        self.assertEqual(self.problems(lambda units: units[0].update(status="error")),
                         [f"{uid}: status error"])
        self.assertEqual(self.problems(lambda units: units.append(dict(units[0], id="other"))),
                         ["other: in the report but not in the unit table"])

    def test_host_resolved_inputs_are_refused(self):
        for change in ({"host_resolved": ["models/cornerRES.lib"]}, {"host_resolved": None},
                       {"host_resolved_files": [{"target": "x"}]}):
            with self.subTest(change=change):
                bad = self.problems(lambda units: units[0].update(change))
                self.assertEqual(len(bad), 1)
                self.assertIn("host_resolved", bad[0])

    def test_missing_deck_hash_is_refused(self):
        bad = self.problems(lambda units: units[0].pop("deck_sha256"))
        self.assertEqual(len(bad), 1)
        self.assertIn("deck sha256", bad[0])


if __name__ == "__main__":
    unittest.main()
