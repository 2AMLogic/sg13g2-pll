"""Regression tests for the XD0 sizing control on the extracted DUT."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from scale_devices import (
    GROUPS,
    PATH_GROUPS,
    TARGETS,
    logical_cards,
    scale_dut,
    targets_of,
)

R8 = Path(__file__).resolve().parents[2] / "compare640-r8"
R9 = Path(__file__).resolve().parents[2] / "compare640-r9"
R10 = Path(__file__).resolve().parents[2] / "compare640-r10"

DUT = """* header
.SUBCKT divider_chain CKIN VDD_DIV VSS
* device instance $13 r0 *1 2.3,3.11 nfet
X$13 XD0_XDFFQ_CLKB__t4 CKIN__t3 VSS__t76 VSS__t139 sg13_hv_nmos
+ L=0.5U W=2U AS=0.8P AD=0.8P PS=4.8U PD=4.8U
* device instance $22 r0 *1 9.1,3.11 nfet
X$22 ck1__t5 XD0_XDFFQ_SB__t5 VSS__t81 VSS__t148 sg13_hv_nmos
+ L=0.5U W=2U AS=0.8P AD=0.8P PS=4.8U PD=4.8U
* device instance $218 r0 *1 9.1,4.2 pfet
X$218 ck1__t4 XD0_XDFFQ_SB__t0 VDD_DIV__t116 VDD_DIV__t298 sg13_hv_pmos
+ L=0.5U W=5U AS=2P AD=2P PS=10.8U PD=10.8U
* device instance $40 r0 *1 12.0,3.11 nfet
X$40 XD0_XDFFQ_M__t2 XD0_XDFFQ_CLKB__t9 VSS__t90 VSS__t150 sg13_hv_nmos
+ L=0.5U W=2U AS=0.8P AD=0.8P PS=4.8U PD=4.8U
C XD0_XDFFQ_CLKB__t0 vsubs 1e-15
.ENDS
"""


class ScaleDevices(unittest.TestCase):
    def test_joins_continuation_lines(self):
        cards = logical_cards(DUT)
        self.assertEqual(len(cards), 12)
        self.assertTrue(cards[3].endswith("PD=4.8U"))
        self.assertFalse(any(c.startswith("+") for c in cards))

    def test_scales_exactly_the_target_devices_by_their_nets(self):
        text, count = scale_dut(DUT, 1.25)
        self.assertEqual(count, 3)
        lines = text.splitlines()
        self.assertEqual(lines[0], "* header")
        self.assertEqual(lines[2], "* device instance $13 r0 *1 2.3,3.11 nfet")
        self.assertEqual(lines[3], "X$13 XD0_XDFFQ_CLKB__t4 CKIN__t3 VSS__t76 VSS__t139 sg13_hv_nmos")
        self.assertEqual(lines[4], "+ L=0.5U W=2.5U AS=1P AD=1P PS=6U PD=6U")
        self.assertEqual(lines[7], "+ L=0.5U W=2.5U AS=1P AD=1P PS=6U PD=6U")
        self.assertEqual(lines[10], "+ L=0.5U W=6.25U AS=2.5P AD=2.5P PS=13.5U PD=13.5U")
        # the master-latch device (CLKB on its gate, not its drain) is untouched
        self.assertEqual(lines[13], "+ L=0.5U W=2U AS=0.8P AD=0.8P PS=4.8U PD=4.8U")
        self.assertEqual(lines[14], "C XD0_XDFFQ_CLKB__t0 vsubs 1e-15")
        self.assertTrue(text.endswith(".ENDS\n"))

    def test_a_named_target_set_can_narrow_the_control(self):
        text, count = scale_dut(DUT, 2.0, targets={"XBQ": TARGETS["XDFFQ.XBQ"]})
        self.assertEqual(count, 2)
        self.assertIn("+ L=0.5U W=4U AS=1.6P AD=1.6P PS=9.6U PD=9.6U", text)
        self.assertIn("+ L=0.5U W=10U AS=4P AD=4P PS=21.6U PD=21.6U", text)
        self.assertEqual(text.count("W=2U AS=0.8P"), 2)

    def test_alpha_one_preserves_logical_cards_on_archived_dut(self):
        dut = (R8 / "dut" / "divider_chain.pex.spice").read_text()
        text, count = scale_dut(dut, 1.0)
        self.assertEqual(count, 6)
        self.assertEqual(logical_cards(text), logical_cards(dut))

    def test_every_group_matches_its_own_devices_on_the_sized_extraction(self):
        """Each swallow-path group scales exactly the devices it names on the
        RECORD-009 extraction, and no device is in two of them."""
        dut = (R9 / "dut" / "divider_chain.pex.spice").read_text()
        seen: dict[str, set[str]] = {}
        for group in PATH_GROUPS:
            with self.subTest(group=group):
                text, count = scale_dut(dut, 1.5, targets_of([group]))
                changed = {o.split()[0] for o, n in zip(logical_cards(dut), logical_cards(text), strict=True) if o != n}
                self.assertEqual(count, len(changed))
                self.assertEqual(count, {"xdffq": 6, "xdffm": 6, "launch": 4, "term": 6, "xnor": 2}[group])
                seen[group] = changed
        names = [n for changed in seen.values() for n in changed]
        self.assertEqual(len(names), len(set(names)))
        # the sized devices are the default group, at the width the design carries
        self.assertIn("X$20", seen["xdffq"])
        self.assertNotIn("X$20", seen["xdffm"])

    def test_r10_groups_scale_their_own_devices_on_the_swallow_sized_extraction(self):
        """On the RECORD-010 extraction, whose design already carries the
        twenty-four 1.25x devices, the launch and release controls' groups
        each scale exactly the devices they name, and `xn2_q` and `xnor_t`
        together are the NAND2's Q branch and the NOR2's t1 branch."""
        dut = (R10 / "dut" / "divider_chain.pex.spice").read_text()
        seen: dict[str, set[str]] = {}
        for group, count in (("qb", 4), ("xdffq_qb", 2), ("xn2_q", 2), ("xnor_t", 2), ("xn2_p", 2), ("xn3_p", 2)):
            with self.subTest(group=group):
                text, scaled = scale_dut(dut, 1.2, targets_of([group]))
                changed = {o.split()[0] for o, n in zip(logical_cards(dut), logical_cards(text), strict=True) if o != n}
                self.assertEqual(scaled, len(changed))
                self.assertEqual(scaled, count)
                seen[group] = changed
        self.assertLess(seen["xdffq_qb"], seen["qb"])
        self.assertFalse(seen["xn2_q"] & seen["xn2_p"])
        self.assertFalse(seen["xnor_t"] & {o.split()[0] for o, n in zip(
            logical_cards(dut), logical_cards(scale_dut(dut, 1.2, targets_of(["xnor"]))[0]), strict=True) if o != n})

    def test_archived_controls_change_only_the_six_device_cards(self):
        dut = (R8 / "dut" / "divider_chain.pex.spice").read_text()
        for alpha in (1.25, 1.5, 2):
            with self.subTest(alpha=alpha):
                text, count = scale_dut(dut, alpha)
                self.assertEqual(count, 6)
                self.assertEqual(text, (R8 / "diag" / "size" / f"dut-size{alpha}.spice").read_text())
                changed = {
                    original.split()[0]
                    for original, sized in zip(logical_cards(dut), logical_cards(text), strict=True)
                    if original != sized
                }
                self.assertEqual(changed, {"X$13", "X$14", "X$22", "X$209", "X$211", "X$218"})


if __name__ == "__main__":
    unittest.main()
