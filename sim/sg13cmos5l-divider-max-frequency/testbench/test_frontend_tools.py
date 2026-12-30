"""Issue #514's structural-candidate tools: the DUT renderer and the swallow readout.

    python3 -B sim/sg13cmos5l-divider-max-frequency/testbench/test_frontend_tools.py

`gen_frontend_dut.py` renders every candidate RECORD-004 and RECORD-005 score from the
committed DR-018 snapshot; these tests keep the committed snapshot bytes reproducible and
the `_xd2` conversion confined to XD1 and XD2. `swallow_evidence.py` reads the per-stage
swallow vector RECORD-005's stage attribution rests on; `xd0_launch_evidence.py` reads the
XD0 one-shot and launch timing RECORD-006 reads on the committed `mech` dumps. `subset_request.py`
writes the per-corner requests the all-code sweep resumes with when the fleet is tight.
"""
import importlib.util
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
BENCH = HERE.parent
SNAPSHOTS = BENCH / "netlist-snapshots"
sys.path.insert(0, str(HERE / "frontends"))


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


gen = load("gen_frontend_dut", HERE / "gen_frontend_dut.py")
ev = load("swallow_evidence", HERE / "frontends" / "swallow_evidence.py")
xl = load("xd0_launch_evidence", HERE / "frontends" / "xd0_launch_evidence.py")
sr = load("subset_request", HERE / "frontends" / "subset_request.py")
sc = load("schematic_cells", HERE / "frontends" / "schematic_cells.py")
cx = load("compare_schematic_export", HERE / "frontends" / "compare_schematic_export.py")


def counts(ck, ck1, ck2, ck3, ck4, ck5):
    """stage_counts of one scored period, as collect_maxfreq.py writes them"""
    return {"ck": [ck], "ck1": [ck1], "ck2": [ck2], "ck3": [ck3], "ck4": [ck4], "ck5": [ck5],
            "fb": [1], "divout": [1]}


class RenderedSnapshots(unittest.TestCase):
    def test_every_committed_snapshot_renders_byte_identical(self):
        """The scored DUTs are the files the records hash: the renderer must return
        exactly those bytes for each of them."""
        for name in sorted(gen.TOPOLOGIES):
            snapshot = SNAPSHOTS / f"divider_chain_{name}.spice"
            with self.subTest(topology=name):
                self.assertEqual(gen.render(name), snapshot.read_text())

    def test_xd2_converts_xd1_and_xd2_only(self):
        text = gen.render("tspc_xd2")
        top = text[:text.index("\n.ends") + 1]
        self.assertIn("XD1 mod1 P1 ck1 ck2 mod0 VDD_DIV VSS div23_cell_fast\n", top)
        self.assertIn("XD2 mod2 P2 ck2 ck3 mod1 VDD_DIV VSS div23_cell_fast\n", top)
        for stage in ("XD3 mod3 P3 ck3 ck4 mod2", "XD4 mod4 P4 ck4 ck5 mod3",
                      "XD5 VDD_DIV P5 ck5 DIVOUT mod4"):
            self.assertIn(f"{stage} VDD_DIV VSS div23_cell\n", top)
        self.assertIn("XFRT DIVOUT CKIN_VCO FB VDD_DIV VSS dff_tg_hv\n", top)
        self.assertEqual(text.count("\n.subckt div23_cell "), 1)
        self.assertEqual(text.count("\n.subckt div23_cell_fast "), 1)

    def test_later_cells_keep_their_committed_text_and_their_launch_widths(self):
        base = gen.SNAPSHOT.read_text()
        start = base.index(".subckt div23_cell ")
        committed = base[start:base.index("\n.ends", start)]
        for name in ("dynamic_tg_xd2", "tspc_xd2", "tspc_mstg_xd2", "tg_static_xd2"):
            with self.subTest(topology=name):
                text = gen.render(name)
                self.assertIn(committed, text)
                fast = text[text.index(".subckt div23_cell_fast "):text.index("\n.ends", text.index(".subckt div23_cell_fast "))]
                self.assertIn("XN2 MODIN Q nm VDD VSS nand2_hv\nXI2 nm dmodout VDD VSS inv_hv", fast)
                self.assertIn("XSW MODIN P MODOUT Q dq VDD VSS swallow_aoi31\n", fast)
                self.assertNotIn("XN3 ", fast)

    def test_first_cell_launch_is_replaced_only_where_named(self):
        launch = "XPB P pb VDD VSS inv_hv\nXLAND Q P pb dmodout VDD VSS and_tg"
        self.assertIn(gen.LAUNCH, gen.render("dynamic_tg_xd2"))
        self.assertNotIn("XLAND", gen.render("tspc_xd2"))
        self.assertIn(launch, gen.render("tspc_mstg_xd2"))
        self.assertNotIn("XN2 P Q nm", gen.render("tspc_mstg_xd2"))
        # the mixed XD0: TSPC toggle flop, transmission-gate modulus flop
        self.assertIn("XDFFQ dq CKIN Q VDD VSS dff_tspc\n", gen.render("tspc_mstg_xd2"))
        self.assertIn("XDFFM dmodout CKIN MODOUT VDD VSS dff_dynamic_tg\n", gen.render("tspc_mstg_xd2"))

    def test_every_model_an_instance_uses_is_included(self):
        for name in sorted(gen.TOPOLOGIES):
            text = gen.render(name)
            defined = {line.split()[1] for line in text.splitlines() if line.startswith(".subckt ")}
            with self.subTest(topology=name):
                for line in text.splitlines():
                    fields = line.split()
                    if line.startswith("X") and not any(f.startswith("sg13_") for f in fields):
                        self.assertIn(fields[-1], defined, line)

    def test_unexpected_snapshot_is_refused(self):
        with self.assertRaises(ValueError):
            gen.convert(".subckt x\nXN3 MODIN P MODOUT nt VDD VSS nand3_hv\n.ends",
                        gen.SWALLOW, gen.FLOPS, gen.AOI31, "tspc")


class SwallowVectors(unittest.TestCase):
    def test_record_004_miscounts_name_xd1(self):
        self.assertEqual(ev.swallow_vectors(counts(125, 62, 31, 15, 7, 3)), [[1, 0, 1, 1, 1]])
        self.assertEqual(ev.swallow_vectors(counts(126, 62, 31, 15, 7, 3)), [[2, 0, 1, 1, 1]])
        self.assertEqual(ev.swallow_vectors(counts(128, 63, 31, 15, 7, 3)), [[2, 1, 1, 1, 1]])

    def test_exact_periods_swallow_once_per_programmed_stage(self):
        self.assertEqual(ev.swallow_vectors(counts(127, 63, 31, 15, 7, 3)), [[1, 1, 1, 1, 1]])
        self.assertEqual(ev.swallow_vectors(counts(64, 32, 16, 8, 4, 2)), [[0, 0, 0, 0, 0]])

    def test_first_departing_stage_uses_each_cells_own_edge_ratio(self):
        for sequence, expected in (((125, 62, 31, 15, 7, 3), "XD1"),
                                   ((128, 63, 31, 15, 7, 3), "XD0"),
                                   ((127, 63, 31, 15, 7, 3), None)):
            self.assertEqual(ev.first_departing_stages(counts(*sequence), 127), [expected])
        missed_divout = dict(counts(127, 63, 31, 15, 7, 3), divout=[0])
        self.assertEqual(ev.first_departing_stages(missed_divout, 127), ["XD5"])
        double_divout = dict(counts(128, 64, 32, 16, 8, 4), divout=[2])
        self.assertEqual(ev.first_departing_stages(double_divout, 64), ["XFRT"])
        # Two correct N=127 cycles: every cell swallows twice.
        two_cycles = dict(counts(254, 126, 62, 30, 14, 6), divout=[2])
        self.assertEqual(ev.first_departing_stages(two_cycles, 127), ["XFRT"])
        # One extra DIVOUT edge after one correct cycle is XD5's departure,
        # not evidence that every upstream cell should have swallowed twice.
        extra_edge = dict(counts(127, 63, 31, 15, 7, 3), divout=[2])
        self.assertEqual(ev.first_departing_stages(extra_edge, 127), ["XD5"])
        # Two correct cycles with a missed DIVOUT edge.
        lost_edge = dict(counts(254, 126, 62, 30, 14, 6), divout=[1])
        self.assertEqual(ev.first_departing_stages(lost_edge, 127), ["XD5"])
        # One of the two cycles misses a swallow in XD1.
        one_bad = dict(counts(252, 125, 62, 30, 14, 6), divout=[2])
        self.assertEqual(ev.first_departing_stages(one_bad, 127), ["XD1"])

    def test_report_lists_every_scored_period_and_the_clk_to_q(self):
        art = {"unit": "u", "verdict": "miscount", "counts": [125, 125],
               "stage_counts": {k: v * 2 for k, v in counts(125, 62, 31, 15, 7, 3).items()}}
        lines = ev.report(art)
        self.assertEqual(lines[0], "u: miscount, counts [125, 125]")
        self.assertEqual(lines[1], "  period 0: swallows XD0..XD4 = [1, 0, 1, 1, 1]  (counts 125/62/31/15/7/3)")
        self.assertEqual(lines[2], "  period 1: swallows XD0..XD4 = [1, 0, 1, 1, 1]  (counts 125/62/31/15/7/3)")
        # a 1 GHz CK (rises at 500, 1500, 2500 ps), ck1 rising 200 ps after every
        # other CK rise; ideal steps interpolate to the same half sample for both
        step = 50e-12
        ck = [1.0 if (50 * i // 500) % 2 else 0.0 for i in range(401)]
        ck1 = [1.0 if (50 * i - 700) % 2000 < 1000 else 0.0 for i in range(401)]
        waves = {"t": [i * step for i in range(401)], "ck": ck, "ck1": ck1}
        out = ev.report(art, waves, 1000.0)
        self.assertIn("  T = 1000.0 ps; clk->Q of each stage output after its clock (min/med/max ps)", out)
        self.assertIn("    XD0 output ck1: 200/200/200", out)
        for name in ("XD1", "XD2", "XD3", "XD4"):
            self.assertFalse(any(line.strip().startswith(name + " ") for line in out))


class SubsetRequest(unittest.TestCase):
    """`subset_request.py` names exactly the units a refused shard never ran."""

    DUT = HERE / "frontends" / "tspc_mstg_xd2"
    REST = ("ff", "sf", "fs", "m40")

    def test_incomplete_units_remain_eligible_for_a_retry(self):
        with tempfile.TemporaryDirectory() as tmp:
            csv = Path(tmp) / "maxfreq-alln.csv"
            csv.write_text("unit,verdict\na,exact\nb,engine-error\nc,miscount\nd,insufficient-periods\n")
            self.assertEqual(sr.scored_units([csv]), {"a", "c"})

    def test_select_keeps_request_order_and_drops_scored_units(self):
        source = {"engine": "ngspice", "backend": "batch", "decks": [
            {"id": "n64_mos_ff_27c_3v3_f1562_alln", "deck": "decks/a.sp"},
            {"id": "n64_mos_tt_27c_3v3_f1562_alln", "deck": "decks/b.sp"},
            {"id": "n65_mos_ff_27c_3v3_f1562_alln", "deck": "decks/c.sp"}]}
        scored = {"n64_mos_tt_27c_3v3_f1562_alln"}
        self.assertEqual([d["id"] for d in sr.subset(source, ["_mos_ff_", "_mos_tt_"], scored)],
                         ["n64_mos_ff_27c_3v3_f1562_alln", "n65_mos_ff_27c_3v3_f1562_alln"])
        self.assertEqual(sr.subset(source, ["_mos_ss_"]), [])

    def test_rest_requests_are_the_unmeasured_corners_of_the_alln_request(self):
        source = json.loads((self.DUT / "alln.request.json").read_text())
        decks = {d["id"]: d for d in source["decks"]}
        head = {k: v for k, v in source.items() if k not in ("decks", "batch")}
        ids = []
        for corner in self.REST:
            rest = json.loads((self.DUT / f"alln_rest_{corner}.request.json").read_text())
            self.assertEqual({k: v for k, v in rest.items() if k not in ("decks", "batch")}, head)
            self.assertEqual(rest["batch"], dict(source["batch"], max_units_per_job=64))
            self.assertEqual(len(rest["decks"]), 64)
            for deck in rest["decks"]:
                self.assertEqual(decks[deck["id"]], deck)
            ids += [d["id"] for d in rest["decks"]]
        self.assertEqual(len(set(ids)), 256)
        self.assertEqual({i.split("_")[0] for i in ids}, {f"n{n}" for n in range(64, 128)})
        self.assertEqual({"_".join(i.split("_")[2:5]) for i in ids},
                         {"ff_27c_3v3", "sf_27c_3v3", "fs_27c_3v3", "tt_m40c_3v3"})


class CandidateCells(unittest.TestCase):
    """The #514 candidate cells committed under design/ read as the netlist the fleet simulated."""

    REPO = HERE.parents[2]
    TREES = (REPO / "design" / "sg13cmos5l", REPO / "design")
    SNAPSHOT = SNAPSHOTS / "divider_chain_tspc_mstg_xd2.spice"
    CHAIN = ("divider_chain", "div23_cell_first", "div23_cell_fast", "div23_cell", "dff_tg_hv",
             "swallow_aoi31", "dff_tspc", "inv_hv", "and_tg", "dff_dynamic_tg", "nand2_hv",
             "nand3_hv", "nor2_hv", "tgate_hv")

    def spice(self, tree, cells):
        return "\n".join(sc.spice(tree / f"{cell}.sch", [tree]) for cell in cells)

    def test_reader_reproduces_xschem_s_export_of_the_committed_chain(self):
        """Every block of both committed divider_chain netlists, the floating
        XD0 MODOUT (`net1`) included: the reader is xschem's equal on label-driven cells."""
        for tree in self.TREES:
            with self.subTest(tree=tree.name):
                differences, unused = cx.compare(
                    self.spice(tree, self.CHAIN), (tree / "netlist" / "divider_chain.spice").read_text())
                self.assertEqual((differences, unused), ([], []))

    def test_landed_exports_match_the_simulated_front_end(self):
        """The snapshot also defines the five sized cells retired by DR-019."""
        snapshot = self.SNAPSHOT.read_text()
        retired = ["dff_tg_hv_first", "inv1p25x_hv", "nand2_hv_first", "nand3_hv_first",
                   "nor2_hv_first"]
        for tree in self.TREES:
            with self.subTest(tree=tree.name):
                export = (tree / "netlist" / "divider_chain.spice").read_text()
                self.assertEqual(cx.compare(export, snapshot), ([], retired))

    def test_compare_reports_each_kind_of_difference(self):
        a = ".subckt t A B VDD VSS\nX1 A B VDD VSS inv_hv\n.ends\n"
        self.assertEqual(cx.compare(a, a), ([], []))
        differences, unused = cx.compare(a, a + ".subckt u X VDD VSS\nX2 X VDD VSS inv_hv\n.ends\n")
        self.assertEqual((differences, unused), ([], ["u"]))
        differences, _ = cx.compare(a, ".subckt t A C VDD VSS\nX1 A B VSS VSS inv_hv\n.ends\n")
        self.assertEqual(differences, ["t: header\n  export   .subckt t A B VDD VSS\n  snapshot .subckt t A C VDD VSS",
                                       "t: export only   X1 A B VDD VSS inv_hv",
                                       "t: snapshot only X1 A B VSS VSS inv_hv"])
        differences, _ = cx.compare(a, "")
        self.assertEqual(differences, ["t: not in the snapshot"])


SUBMIT_STUB = """#!/usr/bin/env bash
n=$(( $(wc -l < "$STUB_CALLS") + 1 ))
echo "$n $*" >> "$STUB_CALLS"
case "$n" in
%s
esac
"""


class SubmitUntilLaunched(unittest.TestCase):
    """`submit_until_launched.sh` retries only the two capacity refusals."""

    SCRIPT = HERE / "frontends" / "submit_until_launched.sh"

    def run_script(self, *args, outcomes):
        with tempfile.TemporaryDirectory() as tmp:
            stub = Path(tmp) / "klt"
            calls = Path(tmp) / "calls"
            calls.touch()
            stub.write_text(SUBMIT_STUB % outcomes)
            stub.chmod(0o755)
            env = dict(os.environ, PATH=tmp + os.pathsep + os.environ["PATH"], STUB_CALLS=str(calls))
            run = subprocess.run(["bash", str(self.SCRIPT), *args, "req.json", f"{tmp}/run"],
                                 env=env, capture_output=True, text=True)
            log = Path(tmp) / "run/submit.log"
            return run, calls.read_text().splitlines(), log.read_text() if log.exists() else ""

    def test_retries_a_capacity_refusal_and_stops_at_the_launch(self):
        run, calls, _ = self.run_script(
            "--max-attempts", "5",
            outcomes='  1) echo \'{"error": {"code": "batch_no_capacity"}}\' >&2; exit 1 ;;\n'
                     '  2) echo \'{"error": {"code": "batch_concurrency_cap"}}\' >&2; exit 1 ;;\n'
                     '  3) echo \'{"status": "submitted", "job_id": "klt-sim-0123456789ab"}\'; exit 0 ;;')
        self.assertEqual((run.returncode, len(calls)), (0, 3))
        self.assertIn("klt-sim-0123456789ab", run.stdout)
        self.assertIn("launched on attempt 3", run.stderr)
        self.assertIn("--submit-only --wait-for-capacity 600", calls[0])

    def test_any_other_failure_ends_the_loop_with_klt_s_status(self):
        run, calls, _ = self.run_script(
            outcomes='  1) echo \'{"error": {"code": "resume_fingerprint_mismatch"}}\'; exit 4 ;;')
        self.assertEqual((run.returncode, len(calls)), (4, 1))
        self.assertIn("other than capacity", run.stderr)

    def test_permanent_failure_after_capacity_refusal_stops_on_that_attempt(self):
        run, calls, log = self.run_script(
            "--max-attempts", "3",
            outcomes="  1) echo batch_no_capacity >&2; exit 1 ;;\n"
                     "  *) echo resume_fingerprint_mismatch >&2; exit 4 ;;")
        self.assertEqual((run.returncode, len(calls)), (4, 2))
        self.assertEqual(log.splitlines(), ["batch_no_capacity", "resume_fingerprint_mismatch"])

    def test_max_attempts_bounds_an_endless_refusal(self):
        run, calls, _ = self.run_script(
            "--max-attempts", "2",
            outcomes='  *) echo \'{"error": {"code": "batch_no_capacity"}}\'; exit 1 ;;')
        self.assertEqual((run.returncode, len(calls)), (1, 2))
        self.assertIn("every launch refused for capacity", run.stderr)

    def test_invalid_limits_are_rejected_before_submitting(self):
        for args in (("--max-attempts",), ("--max-attempts", "1x"),
                     ("--max-attempts", "0"), ("--max-attempts", "-1"),
                     ("--max-attempts", "9223372036854775808")):
            with self.subTest(args=args):
                run, calls, log = self.run_script(
                    *args, outcomes="  *) echo resume_fingerprint_mismatch >&2; exit 4 ;;")
                self.assertEqual((run.returncode, calls, log), (2, [], ""))
                self.assertIn("--max-attempts requires a positive integer", run.stderr)


SUBCKT_RE = re.compile(r"(?ms)^\.subckt (\S+)[^\n]*\n(.*?)^\.ends")


def subckts(text):
    return {m.group(1): m.group(2) for m in SUBCKT_RE.finditer(text)}


def resolves(text, probe):
    """True if `xdiv.a.b.c` names a net of the DUT: each part but the last is an
    instance (descend into its model), and the last is a token of that scope."""
    scope = subckts(text)
    body = scope["divider_chain"]
    parts = probe.upper().split(".")[1:]      # SPICE names are case-insensitive
    for i, part in enumerate(parts):
        if part not in body.upper().split():
            return False
        inst = [line for line in body.splitlines() if line.upper().startswith(part + " ")]
        if inst and i + 1 < len(parts):
            body = scope[inst[0].split()[-1]]
    return True


class MechPhase(unittest.TestCase):
    def setUp(self):
        spec = importlib.util.spec_from_file_location(
            "gen_maxfreq_requests", HERE / "gen_maxfreq_requests.py")
        self.gen = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.gen)

    def test_units_cover_the_star_and_the_hot_floor_with_the_probes(self):
        units = self.gen.frontend_units("mech", None)
        self.assertEqual(len(units), 11)
        floor = [u for u in units if u["fin_mhz"] == self.gen.BOTTOM_MHZ]
        self.assertEqual({(u["mos"], u["temp"], u["vdd"], u["n_nominal"]) for u in floor},
                         {(*self.gen.MECH_FLOOR, 64), (*self.gen.MECH_FLOOR, 127)})
        self.assertEqual(len([u for u in units if u["n_nominal"] == 127]), 10)
        for u in units:
            self.assertEqual(len(u["wave_names"]), 8 + len(self.gen.MECH_PROBES))
            self.assertEqual(len(set(u["wave_names"])), len(u["wave_names"]))
            self.assertTrue(u["stage_counts"] and u["supply_current"] and u["waves"])
            self.assertLess(u["wave_window_s"][0], u["wave_window_s"][1])

    def test_probes_exist_in_the_committed_chain_and_in_every_candidate(self):
        probes = [node for node, _ in self.gen.MECH_PROBES]
        self.assertIn("xdiv.net1", probes)
        for snapshot in sorted(SNAPSHOTS.glob("divider_chain_*.spice")):
            with self.subTest(snapshot=snapshot.name):
                text = snapshot.read_text()
                for probe in probes:
                    self.assertTrue(resolves(text, probe), probe)


class Xd0LaunchEvidence(unittest.TestCase):
    """`xd0_launch_evidence.py` on synthetic dumps and on RECORD-006's committed mech waves."""

    STEP = 10e-12

    def square(self, low_from, high_for, period, n=4000):
        """0 before low_from, then high for high_for every period (integer ps)"""
        out = []
        for i in range(n + 1):
            ph = (i * 10 - low_from) % period
            out.append(1.0 if 0 <= ph < high_for else 0.0)
        return out

    def low_windows(self, start, end, period, n=4000):
        """1 except inside [start, end) of every period (integer ps)"""
        return [0.0 if start <= (i * 10) % period < end else 1.0 for i in range(n + 1)]

    def waves(self, net1, dmodout):
        # CK rises at 995 ps and every 1000 ps (ideal steps interpolate to the
        # half sample); dq copies CK; the modulus flop master node peaks at 0.5 V
        ck = self.square(0, 500, 1000)
        return {"t": [i * self.STEP for i in range(len(ck))], "ck": ck, "net1": net1,
                "xd0_dmodout": dmodout, "xd0_dq": ck[:],
                "xd0_dffq_m": ck[:], "xd0_dffq_s": ck[:],
                "xd0_dffm_m": [0.5 * v for v in ck], "xd0_dffm_s": ck[:]}

    IDEAL_LAUNCH = (1, 1000, 3000, 1300, 2300, 4000)

    def test_period_one_shot_and_launch_delay_of_an_ideal_unit(self):
        # net1 rises 10 ps after every third CK rise and stays high one period;
        # dmodout falls and rises 300 ps after a CK rise
        a, b, c, d, e, f = self.IDEAL_LAUNCH
        w = self.waves(self.square(a, b, c), self.low_windows(d, e, f))
        period, widths, gaps = xl.one_shot(w)
        self.assertAlmostEqual(period, 1000.0, places=0)
        for width in widths:
            self.assertAlmostEqual(width, 1.0, places=2)
        for gap in gaps:
            self.assertAlmostEqual(gap, 2.0, places=2)
        lvl = 0.5
        cks = xl.crossings(w["t"], w["ck"], lvl, True)
        falls = xl.after(cks, xl.crossings(w["t"], w["xd0_dmodout"], lvl, False))
        rises = xl.after(cks, xl.crossings(w["t"], w["xd0_dmodout"], lvl, True))
        self.assertTrue(falls and rises)
        for delay in falls + rises:
            self.assertAlmostEqual(delay, 300.0, places=0)
        self.assertEqual(xl.after(cks[:0], [1e-9]), [])

    def test_a_stuck_one_shot_is_one_long_run(self):
        w = self.waves([1.0] * 4001, [0.0] * 4001)
        _, widths, gaps = xl.one_shot(w)
        self.assertEqual((len(widths), gaps), (1, []))
        self.assertAlmostEqual(widths[0], 40.0)  # the whole 40-period window
        self.assertEqual(xl.high_runs(w["t"], [0.0] * 4001, 0.5), [])

    def test_report_names_each_quantity(self):
        a, b, c, d, e, f = self.IDEAL_LAUNCH
        w = self.waves(self.square(a, b, c), self.low_windows(d, e, f))
        lines = xl.report(w)
        self.assertEqual(lines[0], "T = 1000 ps")
        self.assertIn("net1 high, CK periods (min/med/max): 1.00/1.00/1.00; gaps: 2.00/2.00/2.00", lines[1])
        self.assertIn("xd0_dq after its CK rise (ps, min/med/max): fall 500.00/500.00/500.00, rise 0.00/0.00/0.00",
                      lines[2])
        self.assertIn("xd0_dmodout after its CK rise (ps, min/med/max): fall 300.00/300.00/300.00, "
                      "rise 300.00/300.00/300.00", lines[3])
        self.assertIn("  xd0_dffm_m low/high (V): 0.00/0.50", lines)

    def test_record_006_one_shot_never_sticks_at_any_corner(self):
        root = HERE / "frontends" / "tspc_mstg_xd2" / "corners"
        waves = sorted(root.glob("waves-n127_*_f1562_mech.csv.gz"))
        if not waves:
            self.skipTest("tspc_mstg_xd2 mech waves not collected here")
        self.assertEqual(len(waves), 9)
        for path in waves:
            with self.subTest(unit=path.name):
                _, widths, _ = xl.one_shot(xl.load_waves(path))
                self.assertTrue(widths)
                self.assertLess(max(widths), 1.25)
                self.assertGreater(min(widths), 0.7)


if __name__ == "__main__":
    unittest.main()
