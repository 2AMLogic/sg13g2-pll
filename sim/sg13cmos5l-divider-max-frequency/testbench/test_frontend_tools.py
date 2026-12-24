"""Issue #514's structural-candidate tools: the DUT renderer and the swallow readout.

    python3 -B sim/sg13cmos5l-divider-max-frequency/testbench/test_frontend_tools.py

`gen_frontend_dut.py` renders every candidate RECORD-004 and RECORD-005 score from the
committed DR-018 snapshot; these tests keep the committed snapshot bytes reproducible and
the `_xd2` conversion confined to XD1 and XD2. `swallow_evidence.py` reads the per-stage
swallow vector RECORD-005's stage attribution rests on.
"""
import importlib.util
import re
import sys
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


if __name__ == "__main__":
    unittest.main()
