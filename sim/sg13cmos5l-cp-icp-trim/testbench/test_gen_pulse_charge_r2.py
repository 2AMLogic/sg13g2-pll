#!/usr/bin/env python3
"""sg13g2-pll :: sim/sg13cmos5l-cp-icp-trim/testbench/test_gen_pulse_charge_r2.py
(issue #672, RECORD-010 of this slug).  Stdlib only; runs no simulation.

    python3 -I testbench/test_gen_pulse_charge_r2.py

Covers the pure functions of the RECORD-010 bench and its collector: the pulse
plan and integration windows, the PWL drive, the measurement cards against the
events, the `cp_idbuf` variant derivation, the FOFS rail's sign and scale, the
corner-id spelling klt uses, the offsets file the matched control is built
from, the per-mode charge fit (with the baseline correction), the equality of
a probe and its grid's unit over every measurement, and the reconciliation of
a report against its request.
"""
import csv
import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))  # python3 -I: no script dir
sys.path.insert(0, str(HERE.parents[2] / "sim" / "tools"))
import collect_pulse_r2 as col  # noqa: E402
import gen_pulse_charge_r2 as gen  # noqa: E402

CP_BLOCK = """.subckt cp UP DN IBP ICP IBN ICN VOUT VDD VSS
*.ipin UP
*.ipin DN
XIUP UP UPB VDD VSS inv_hv
XIDN DN DNB VDD VSS inv_hv
XLEGP IBP ICP UP UPB VOUT VDUMP VDD cp_leg_p
XLEGN IBN ICN DN DNB VOUT VDUMP VSS cp_leg_n
XBUF VOUT IBN IBP VDUMP VDD VSS cp_dumpbuf
XMBP nxp IBP VDD VDD sg13_hv_pmos w=24u l=1u ng=1 m=1
.ends
"""


class PulsePlan(unittest.TestCase):
    def test_events_follow_record_006_order_with_the_longer_spacing(self):
        ev = gen.EVENTS
        self.assertEqual(len(ev), gen.REPS * len(gen.MODES) * len(gen.WIDTHS_S))
        # explicit expectation: rep -> mode -> width, 100 ns apart from 100 ns
        expect, t = [], gen.T0_S
        for _ in range(gen.REPS):
            for mode in ("up", "dn", "both"):
                for w in (1.6e-9, 3.2e-9, 6.4e-9):
                    expect.append((mode, w, t))
                    t += 100e-9
        self.assertEqual(ev, expect)
        self.assertAlmostEqual(gen.TSTOP_S, 1920e-9)
        self.assertEqual((gen.SPACING_S, gen.POST_S, gen.PRE_S), (100e-9, 60e-9, 1e-9))

    def test_pwl_carries_only_its_modes_and_record_006_edges(self):
        up, dn, both = gen.pwl({"up"}), gen.pwl({"dn"}), gen.pwl({"both"})
        # tokens per PWL: the origin pair plus one (time, level) pair per edge point
        self.assertEqual([len(x.split()) for x in (up, dn, both)], [50, 50, 50])
        self.assertEqual(len(gen.pwl({"up", "both"}).split()), 98)
        self.assertEqual(gen.pwl({"up", "both"}), gen.STIMULUS.format(upw=gen.pwl({"up", "both"}),
                         dnw="x").split("pwl(")[1].split(")")[0])
        self.assertTrue(up.startswith("0.000000e+00 0 1.000000e-07 0 1.002500e-07 1 1.016000e-07 1 1.018500e-07 0"))
        self.assertNotIn("3.000000e-07 0 3.002500e-07 1", dn)   # the UP-only pulses are not in DN
        self.assertNotIn("4.000000e-07 0 4.002500e-07 1", up)   # nor the DN-only ones in UP
        self.assertIn("3.000000e-07 0 3.002500e-07 1 3.064000e-07 1 3.066500e-07 0", up)
        self.assertIn("7.000000e-07 0 7.002500e-07 1", both)    # the first simultaneous pulse

    def test_measurement_windows_close_before_the_next_pulse(self):
        meas = gen.measurements()
        names = [m["name"] for m in meas]
        self.assertEqual(len(names), len(set(names)))
        by = {m["name"]: m["spice"] for m in meas}
        for k, (mode, w, s) in enumerate(gen.EVENTS):
            end = s + w + gen.POST_S
            nxt = s + gen.SPACING_S
            self.assertLess(end, nxt)
            self.assertIn(f"q{k} integ i(Vpr) from={gen.ns(s - gen.PRE_S)} to={gen.ns(end)}", by[f"q{k}"])
            self.assertIn(f"qt{k} integ i(Vpr) from={gen.ns(end)} to={gen.ns(nxt - 1e-9)}", by[f"qt{k}"])
            self.assertEqual(f"ipl{k}" in by, w >= 3.2e-9)
            self.assertEqual(f"vdon{k}" in by, w == 6.4e-9)
        self.assertLess(gen.EVENTS[-1][2] + gen.EVENTS[-1][1] + gen.POST_S, gen.TSTOP_S)
        self.assertEqual(len(meas), 92)


class Variant(unittest.TestCase):
    def test_ideal_block_replaces_xbuf_and_adds_the_ofs_pin(self):
        block = gen.ideal_block(CP_BLOCK)
        self.assertIn(".subckt cp_idbuf OFS UP DN IBP ICP IBN ICN VOUT VDD VSS\n*.ipin OFS\n*.ipin UP\n", block)
        self.assertIn(gen.IDEAL_XBUF, block)
        self.assertNotIn("XBUF", block)
        self.assertIn("XMBP nxp IBP VDD VDD sg13_hv_pmos w=24u l=1u ng=1 m=1\n.ends\n", block)
        diff = gen.variant_diff("* header\n" + CP_BLOCK)
        self.assertIn("-XBUF VOUT IBN IBP VDUMP VDD VSS cp_dumpbuf", diff)
        self.assertIn("+EDUMP VDUMP vdofs VOUT VSS 1", diff)
        self.assertIn("+Eofs vdofs VSS OFS VSS 1e-4", diff)

    def test_ideal_block_refuses_a_block_without_the_six_pin_xbuf(self):
        old = CP_BLOCK.replace("XBUF VOUT IBN IBP VDUMP", "XBUF VOUT IBN VDUMP")   # the 2026-10-09 five-pin form
        with self.assertRaises(SystemExit):
            gen.ideal_block(old)
        with self.assertRaises(SystemExit):
            gen.cp_block(".subckt cp A B\n.ends\n")

    def test_decks_share_the_stimulus_and_differ_only_in_the_dut(self):
        actual, ideal = gen.deck_text("actual", "* h\n" + CP_BLOCK), gen.deck_text("ideal0", "* h\n" + CP_BLOCK)
        self.assertTrue(actual.endswith("XCP up dn ibp icp ibn icn vcp VDD 0 cp\nVpr vcp vo dc 0\n"))
        self.assertTrue(ideal.endswith("XCP fo up dn ibp icp ibn icn vcp VDD 0 cp_idbuf\nVpr vcp vo dc 0\n"))
        self.assertIn(f".include ../{gen.SNAPSHOT}\n", actual)
        self.assertIn(gen.SNAPSHOT_SHA256, actual)
        self.assertNotIn("cp_idbuf", actual)
        for text in (actual, ideal):
            for card in ("Vdd VDD 0 dc 3.3", "Vbias VBIAS 0 dc 10", "Vout vo 0 dc 1.2", "Vofs fo 0 dc 0",
                         "Brefbp ibp 0 I=v(Vbias)*1e-6", "Bup up 0 V=v(VDD)*v(ucmd)"):
                self.assertIn(card, text)
            self.assertNotIn("@", text)


class Units(unittest.TestCase):
    def test_grid_is_306_distinct_units_spelled_as_klt_spells_them(self):
        units = gen.units_for("actual")
        self.assertEqual(len(units), 306)
        ids = [col.corner_id(u) for u in units]
        self.assertEqual(len(set(ids)), 306)
        self.assertEqual(ids[0], "mos_tt/Vbias=2.500_Vdd=3.300_Vofs=0.000_Vout=0.500V/-40C")
        self.assertEqual(col.corner_id(gen.probe_unit()[0]),
                         "mos_ss/Vbias=2.500_Vdd=3.300_Vofs=0.000_Vout=1.200V/125C")
        codes = sorted({u["supply_v"]["Vbias"] for u in units})
        self.assertEqual(codes, [2.5, 5.0, 10.0, 20.0, 40.0, 80.0])
        self.assertEqual(sorted({u["supply_v"]["Vout"] for u in units}), [0.5, 1.2, 2.4])
        self.assertEqual(sum(1 for u in units if u["supply_v"]["Vdd"] != 3.3), 36)   # two supply endpoints

    def test_fofs_rail_sign_and_scale(self):
        self.assertEqual(gen.fofs_of("actual", 0.003), 0.0)
        self.assertEqual(gen.fofs_of("ideal0", -0.009), 0.0)
        self.assertEqual(gen.fofs_of("matched", 0.00305), 30.5)
        self.assertEqual(gen.fofs_of("matched", -0.00905), -90.5)
        for bad in (None, float("nan"), 2.0):
            with self.assertRaises(SystemExit):
                gen.fofs_of("matched", bad)
        # the deck's VCVS: VDUMP - vdofs = VOUT, vdofs = 1e-4 FOFS -> VDUMP = VOUT + 1e-4 FOFS
        self.assertIn("EDUMP VDUMP vdofs VOUT VSS 1\nEofs vdofs VSS OFS VSS 1e-4\n", gen.IDEAL_XBUF)
        self.assertAlmostEqual(0.00305 - gen.OFS_SCALE * gen.fofs_of("matched", 0.00305), 0.0)

    def test_measured_idle_levels_compare_both_polarities_even_with_a_correct_rail(self):
        for offset in (0.034082, -0.00905):
            with self.subTest(offset=offset):
                actual = {"ofs_v": offset, "vdump_quiet_v": 0.5 + offset}
                matched = {"vofs_v": gen.fofs_of("matched", offset), "vdump_quiet_v": 0.5 + offset}
                rail, level = col.matched_errors(actual, matched)
                self.assertLessEqual(rail, col.RAIL_TOL_V)
                self.assertEqual(level, 0)
                matched["vdump_quiet_v"] = 0.5 - offset
                self.assertGreater(col.matched_errors(actual, matched)[1], col.LEVEL_TOL_V)

    def test_load_offsets_refuses_an_incomplete_or_non_finite_table(self):
        with tempfile.TemporaryDirectory() as d:
            p = pathlib.Path(d) / "o.csv"
            p.write_text("mos,temp_c,vdd_v,code_ua,vout_v,ofs_v\nmos_tt,27,3.3,2.5,0.5,0.001\n")
            with self.assertRaises(SystemExit):
                gen.load_offsets(p)
            rows = ["mos,temp_c,vdd_v,code_ua,vout_v,ofs_v"] + [
                f"{m},{t},{v},{c},{o},0.001" for (m, t, v, c, o) in gen.condition_points()]
            p.write_text("\n".join(rows) + "\n")
            offs = gen.load_offsets(p)
            self.assertEqual(len(offs), 306)
            units = gen.units_for("matched", offs)
            self.assertTrue(all(abs(u["supply_v"]["Vofs"] - 10.0) < 1e-9 for u in units))
            rows[1] = rows[1].rsplit(",", 1)[0] + ",nan"
            p.write_text("\n".join(rows) + "\n")
            with self.assertRaises(SystemExit):
                gen.load_offsets(p)


class Collector(unittest.TestCase):
    def test_actual_grid_uses_the_correcting_leg_and_shard_counts(self):
        with tempfile.TemporaryDirectory() as tmp:
            cmd = [sys.executable, "-I", str(HERE / "collect_pulse_r2.py"), "--out-dir", tmp,
                   "actual=reports/sim.pulse_r2_actual.json"]
            subprocess.run(cmd, capture_output=True, check=True)
            with (pathlib.Path(tmp) / "per-cycle.csv").open() as fh:
                rows = [r for r in csv.DictReader(fh) if r["fref_name"] == "union_ceiling"]
            self.assertEqual(len(rows), 306)
            self.assertEqual(sum(float(r["q0_both_c"]) > 0 for r in rows), 25)
            for r in rows:
                q0 = float(r["q0_both_c"])
                leg = "dn" if q0 > 0 else "up"
                self.assertEqual(r["correcting_leg"], leg)
                for suffix in ("", "_pl"):
                    current = float(r[f"i_{leg}{suffix}_a"])
                    expected = -100 * q0 / (current * float(r["t_ref_s"]))
                    self.assertAlmostEqual(float(r[f"phase_err{suffix}_pct"]), expected)
            with (pathlib.Path(tmp) / "batch-jobs.csv").open() as fh:
                counts = {r["job_id"]: int(r["unit_count"]) for r in csv.DictReader(fh)}
            self.assertEqual(counts["klt-sim-96b945007788"], 77)
            self.assertEqual(sum(counts.values()), 306)

    def test_incomplete_replay_replaces_prior_success(self):
        probe = col.BENCH / "reports/sim.pulse_r2_probe_actual.json"
        with tempfile.TemporaryDirectory() as tmp:
            out = pathlib.Path(tmp) / "tables"
            cmd = [sys.executable, "-I", str(HERE / "collect_pulse_r2.py"), "--out-dir", str(out)]
            subprocess.run(cmd + [f"probe_actual={probe}"], capture_output=True, check=True)
            scratch = pathlib.Path(tmp) / "probe.json"
            report = json.loads(probe.read_text())
            rows = report["corners"][0]["measurements"]
            rows[:] = [m for m in rows if m["name"] != "q0"]
            scratch.write_text(json.dumps(report))
            failed = subprocess.run(cmd + [f"probe_actual={scratch}"], capture_output=True, text=True)
            self.assertEqual(failed.returncode, 1)
            summary = json.loads((out / "summary.json").read_text())
            self.assertFalse(summary["ok"])
            self.assertTrue(any("measurement_rows_missing" in p and p.endswith(":q0") for p in summary["problems"]))
            self.assertFalse((out / "fits.csv").exists())
            self.assertFalse(json.loads((out / "grid-reconciliation.json").read_text())["probe_actual"]["ok"])

    def test_zero_correcting_current_replaces_prior_success(self):
        probe = col.BENCH / "reports/sim.pulse_r2_probe_actual.json"
        with tempfile.TemporaryDirectory() as tmp:
            out = pathlib.Path(tmp) / "tables"
            scratch = pathlib.Path(tmp) / "probe.json"
            cmd = [sys.executable, "-I", str(HERE / "collect_pulse_r2.py"), "--out-dir", str(out)]
            for leg in ("up", "dn"):
                for source in ("fit slope", "6.4 ns plateau"):
                    with self.subTest(leg=leg, source=source):
                        subprocess.run(cmd + [f"probe_actual={probe}"], capture_output=True, check=True)
                        self.assertTrue(json.loads((out / "summary.json").read_text())["ok"])
                        self.assertTrue((out / "per-cycle.csv").is_file())
                        report = json.loads(probe.read_text())
                        corner = report["corners"][0]
                        measurements = {m["name"]: m for m in corner["measurements"]}
                        for k, (mode, width, _) in enumerate(gen.EVENTS):
                            if mode == "both" and leg == "dn":
                                # A positive simultaneous intercept selects the DN leg.
                                measurements[f"q{k}"]["value"] = 1e-15
                                measurements[f"ip{k}"]["value"] = 0.0
                            if mode == leg and source == "fit slope":
                                measurements[f"q{k}"]["value"] = 0.0
                                measurements[f"ip{k}"]["value"] = 0.0
                            if mode == leg and source == "6.4 ns plateau" and width == gen.WIDTHS_S[-1]:
                                measurements[f"ipl{k}"]["value"] = 0.0
                        scratch.write_text(json.dumps(report))
                        failed = subprocess.run(cmd + [f"probe_actual={scratch}"], capture_output=True, text=True)
                        self.assertEqual(failed.returncode, 1)
                        summary = json.loads((out / "summary.json").read_text())
                        self.assertFalse(summary["ok"])
                        message = f"probe_actual/{corner['corner_id']}: {leg.upper()} {source} current"
                        self.assertIn(message, "\n".join(summary["problems"]))
                        self.assertIn(message, failed.stderr)
                        self.assertFalse((out / "per-cycle.csv").exists())

    def test_probe_differences_cover_every_name_on_either_side(self):
        names, differing = col.probe_differences({"q0": 1.0, "ipl2": 2.0, "x": 0.0},
                                                 {"q0": 1.0, "ipl2": 1.0, "y": 0.0})
        self.assertEqual(names, ["q0", "ipl2", "x", "y"])
        self.assertEqual(differing, ["ipl2", "x", "y"])
        self.assertEqual(col.probe_differences({"q0": 1.0}, {"q0": 1.0}), (["q0"], []))

    def test_probe_differing_only_in_a_plateau_fails_and_is_named(self):
        # The 18 integrated charges stay equal; only 6.4 ns plateau readings move
        # (both UP repetitions on the actual pair, one DN reading on the ideal one).
        cases = (("probe_actual", "actual", ("ipl2", "ipl11")), ("probe_ideal0", "ideal0", ("ipl5",)))
        for pgid, ggid, halved in cases:
            with self.subTest(probe=pgid), tempfile.TemporaryDirectory() as tmp:
                out = pathlib.Path(tmp) / "tables"
                probe = col.BENCH / f"reports/sim.pulse_r2_{pgid}.json"
                cmd = [sys.executable, "-I", str(HERE / "collect_pulse_r2.py"), "--out-dir", str(out),
                       f"{ggid}=reports/sim.pulse_r2_{ggid}.json"]
                subprocess.run(cmd + [f"{pgid}={probe}"], capture_output=True, check=True)
                check = json.loads((out / "probe-consistency.json").read_text())[pgid]
                self.assertEqual((check["ok"], check["measurements_compared"], check["measurements_differing"]),
                                 (True, 92, []))
                report = json.loads(probe.read_text())
                pairs = {}
                for m in report["corners"][0]["measurements"]:
                    if m["name"] in halved:
                        pairs[m["name"]] = (m["value"] / 2, m["value"])
                        m["value"] /= 2
                self.assertEqual(tuple(pairs), halved)
                scratch = pathlib.Path(tmp) / "probe.json"
                scratch.write_text(json.dumps(report))
                failed = subprocess.run(cmd + [f"{pgid}={scratch}"], capture_output=True, text=True)
                self.assertEqual(failed.returncode, 1)
                summary = json.loads((out / "summary.json").read_text())
                self.assertFalse(summary["ok"])
                check = json.loads((out / "probe-consistency.json").read_text())[pgid]
                self.assertFalse(check["ok"])
                self.assertTrue(check["q_identical"])
                self.assertEqual(check["measurements_differing"], list(halved))
                self.assertIn(check["at"], halved)
                problem = "\n".join(summary["problems"])
                self.assertIn(f"{pgid}: {len(halved)} of 92 measurements differ from the {ggid} grid's unit", problem)
                for name, (got, want) in pairs.items():
                    self.assertIn(f"{name} (probe {got}, grid {want})", problem)
                    self.assertIn(f"{name} (probe {got}, grid {want})", failed.stderr)

    def test_fit_recovers_the_line_and_subtracts_the_baseline(self):
        i_up, q0, b = 2.5e-6, -9.5e-15, 27e-12
        prs = []
        for k, (mode, w, s) in enumerate(gen.EVENTS):
            length = w + gen.PRE_S + gen.POST_S
            q = (i_up * w + q0 if mode == "up" else -i_up * w + 2 * q0 if mode == "dn" else q0) + b * length
            prs.append({"k": k, "mode": mode, "rep": k // 9, "width_s": w, "start_s": s, "q_c": q,
                        "q_corr_c": q - b * length, "qt_c": 0.0, "ip_a": b,
                        "ipl_a": i_up if w == 6.4e-9 else None})
        up, dn, both = (col.fit(prs, m) for m in ("up", "dn", "both"))
        self.assertAlmostEqual(up["i_fit_a"], i_up, places=18)
        self.assertAlmostEqual(up["q0_c"], q0, places=28)
        self.assertLess(up["max_resid_c"], 1e-28)   # exact line, round-off only
        self.assertNotEqual(up["q0_raw_c"], up["q0_c"])           # the baseline is removed by the fit input
        self.assertAlmostEqual(up["q0_raw_c"] - up["q0_c"], b * (gen.PRE_S + gen.POST_S), places=28)
        self.assertAlmostEqual(dn["q0_c"], 2 * q0, places=28)
        self.assertAlmostEqual(both["i_fit_a"], 0.0, places=18)
        self.assertEqual(both["i_plateau_a"], i_up)
        self.assertEqual(both["n"], 6)
        self.assertAlmostEqual(up["q0_rep0_c"], q0, places=28)
        self.assertAlmostEqual(up["q0_rep1_c"], q0, places=28)
        # pulses.csv's corrected charge is the fit's input
        rows = col.pulse_rows({f"q{k}": p["q_c"] for k, p in enumerate(prs)} |
                             {f"qt{k}": 0.0 for k in range(18)} | {f"ip{k}": b for k in range(18)})
        self.assertAlmostEqual(rows[0]["q_corr_c"], prs[0]["q_c"] - b * (1.6e-9 + 61e-9), places=28)

    def test_as_staged_rewrites_the_include_as_klt_does(self):
        self.assertEqual(col.as_staged("x\n.include ../netlist-snapshots/cp_otabuf_r2.spice\ny"),
                         'x\n.include "cp_otabuf_r2.spice"\ny')

    def test_reconcile_names_missing_duplicated_and_undeclared_rows(self):
        req = {"netlist": "tb.sp", "measurements": [{"name": "a"}, {"name": "b"}],
               "corners": {"units": gen.probe_unit() * 1 + [
                   {"process": "mos_tt", "temperature_c": 27,
                    "supply_v": {"Vdd": 3.3, "Vbias": 10, "Vout": 1.2, "Vofs": 0.0}}]}}
        good = {"netlist": {"path": "x/tb.sp"}, "measurements": req["measurements"],
                "corner_count": 2, "passed": 2, "failed": 0, "errored": 0, "inconclusive": 0,
                "corners": [{"corner_id": col.corner_id(u), "process": u["process"], "temperature_c": u["temperature_c"],
                             "supply_v": u["supply_v"], "status": "pass",
                             "measurements": [{"name": "a", "status": "pass", "value": 1.0}, {"name": "b", "status": "pass", "value": 1.0}]}
                            for u in req["corners"]["units"]]}
        entry, problems = col.reconcile("g", "r.json", req, good)
        self.assertEqual(problems, [])
        self.assertTrue(entry["ok"])
        bad = json.loads(json.dumps(good))
        bad["corners"][1]["measurements"] = [{"name": "a", "status": "pass", "value": 1.0}, {"name": "a", "status": "pass", "value": 1.0},
                                             {"name": "c", "status": "pass", "value": 1.0}]
        bad["corners"][1]["supply_v"]["Vout"] = 2.4
        bad["corners"][1]["status"] = "fail"
        _, problems = col.reconcile("g", "r.json", req, bad)
        self.assertTrue(any("measurement_rows_missing: " in p and p.endswith(":b") for p in problems))
        self.assertTrue(any("measurement_rows_duplicated: " in p and ":a" in p for p in problems))
        self.assertTrue(any("measurement_rows_undeclared: " in p and ":c" in p for p in problems))
        self.assertTrue(any("units_identity_differs_from_request" in p for p in problems))
        self.assertTrue(any("units_status_differs_from_measurements" in p for p in problems))


if __name__ == "__main__":
    unittest.main()
