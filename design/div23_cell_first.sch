v {xschem version=3.4.8RC file_version=1.3
sg13g2-pll :: div23_cell_first -- the /2//3 divider cell of the chain's FIRST stage (XD0)
The landed front end of issue #514 (sim/sg13cmos5l-divider-max-frequency
RECORD-004 to RECORD-007; DR-019): the design the batch fleet scored as
tspc_mstg_xd2, the first in that bench to divide exactly for every N from
64 to 127 at 1562.0 MHz at all nine corners.
Next state is the committed equation DQ = !(Q | (MODIN & P & MODOUT)), and
MODOUT' = P.Q: the one-shot of div23_cell (issue #515, DR-016) that limits
a swallow to one clock period, which RECORD-003 added for the first stage.
The cell is five instances instead of seven:
  XSW    swallow_aoi31   the NAND3 / inverter / NOR2 swallow path as one
                         static AOI31
  XDFFQ  dff_tspc        the toggle flop: positive-edge TSPC, no
                         complementary clock and no keepers
  XPB    inv_hv          P inverted for the launch gate
  XLAND  and_tg          the launch AND of Q and P through a transmission
                         gate controlled by P and its complement PB
  XDFFM  dff_dynamic_tg  the modulus flop: keeper-less transmission-gate
                         master/slave
Why (RECORD-001, RECORD-004, DR-012): the committed toggle flop
dff_tg_hv_first missed CKIN edges at the band top. DR-012 calculated
bounds of 1301 to 1332 MHz for opposite-edge XFRT retiming. RECORD-005
showed that XD1's modulus loop limits an XD0-only change, so XD1 and XD2
are div23_cell_fast (divider_chain.sch).
Carried margin (RECORD-006): the modulus flop's master node has no keeper
and charges only within the CKIN-low phase; at the band top it reaches 73
to 80 % of VDD at mos_ss, 125 C, mos_fs and 2.97 V. It is exact there, and
a keeper on that node is the first variant to screen if the extracted
chain loses a corner.
The DR-017/DR-018 _first gates this cell used to instantiate
(dff_tg_hv_first, inv1p25x_hv, nand2_hv_first, nand3_hv_first,
nor2_hv_first) are no longer instantiated by any block. Their removal,
and the layout/LVS/PEX refresh, is the follow-up issue of #514.
Device flavour: SG13G2 3.3V thick-oxide CMOS throughout (sg13_hv_nmos /
sg13_hv_pmos), per spec/decision-records/DR-002-supply-device-flavor.md
Connectivity is label-driven (lab_pin stubs on every device terminal),
matching the gf180-pll/sky130-pll fleet convention documented in
design/README.md.
Issue #735 (DR-024): every device in this cell is drawn at the 3.3 V minimum gate
length, 0.45 um NFET and 0.40 um PFET. L = 0.5 um figures quoted above are the
sizing DR-019 landed with.
}
G {}
K {}
V {}
S {}
E {}
C {swallow_aoi31.sym} 0 0 0 0 {name=XSW}
C {lab_pin.sym} -40 -60 0 0 {name=l1 lab=MODIN}
C {lab_pin.sym} -40 -20 0 0 {name=l2 lab=P}
C {lab_pin.sym} -40 20 0 0 {name=l3 lab=MODOUT}
C {lab_pin.sym} -40 60 0 0 {name=l4 lab=Q}
C {lab_pin.sym} 40 0 0 0 {name=l5 lab=dq}
C {lab_pin.sym} -20 -120 0 0 {name=l6 lab=VDD}
C {lab_pin.sym} 20 120 0 0 {name=l7 lab=VSS}
C {dff_tspc.sym} 250 0 0 0 {name=XDFFQ}
C {lab_pin.sym} 210 -20 0 0 {name=l8 lab=dq}
C {lab_pin.sym} 210 20 0 0 {name=l9 lab=CKIN}
C {lab_pin.sym} 290 0 0 0 {name=l10 lab=Q}
C {lab_pin.sym} 230 -80 0 0 {name=l11 lab=VDD}
C {lab_pin.sym} 270 80 0 0 {name=l12 lab=VSS}
C {inv_hv_lmin.sym} 500 0 0 0 {name=XPB}
C {lab_pin.sym} 460 0 0 0 {name=l13 lab=P}
C {lab_pin.sym} 540 0 0 0 {name=l14 lab=pb}
C {lab_pin.sym} 480 -40 0 0 {name=l15 lab=VDD}
C {lab_pin.sym} 520 40 0 0 {name=l16 lab=VSS}
C {and_tg.sym} 750 0 0 0 {name=XLAND}
C {lab_pin.sym} 710 -40 0 0 {name=l17 lab=Q}
C {lab_pin.sym} 710 0 0 0 {name=l18 lab=P}
C {lab_pin.sym} 710 40 0 0 {name=l19 lab=pb}
C {lab_pin.sym} 790 0 0 0 {name=l20 lab=dmodout}
C {lab_pin.sym} 730 -120 0 0 {name=l21 lab=VDD}
C {lab_pin.sym} 770 120 0 0 {name=l22 lab=VSS}
C {dff_dynamic_tg.sym} 1000 0 0 0 {name=XDFFM}
C {lab_pin.sym} 960 -20 0 0 {name=l23 lab=dmodout}
C {lab_pin.sym} 960 20 0 0 {name=l24 lab=CKIN}
C {lab_pin.sym} 1040 0 0 0 {name=l25 lab=MODOUT}
C {lab_pin.sym} 980 -80 0 0 {name=l26 lab=VDD}
C {lab_pin.sym} 1020 80 0 0 {name=l27 lab=VSS}
C {ipin.sym} -300 -300 0 0 {name=p1 lab=MODIN}
C {ipin.sym} -300 -360 0 0 {name=p2 lab=P}
C {ipin.sym} -300 -420 0 0 {name=p3 lab=CKIN}
C {opin.sym} -300 300 0 0 {name=p4 lab=Q}
C {opin.sym} -300 360 0 0 {name=p5 lab=MODOUT}
C {iopin.sym} -300 600 0 0 {name=p6 lab=VDD}
C {iopin.sym} -300 660 0 0 {name=p7 lab=VSS}
