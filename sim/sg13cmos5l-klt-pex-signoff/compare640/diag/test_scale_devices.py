"""Regression tests for the XD0 sizing control on the extracted DUT."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from scale_devices import TARGETS, logical_cards, scale_dut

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

    def test_alpha_one_is_the_identity(self):
        text, count = scale_dut(DUT, 1.0)
        self.assertEqual(count, 3)
        self.assertEqual(text, DUT)


if __name__ == "__main__":
    unittest.main()
