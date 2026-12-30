v {xschem version=3.4.8RC file_version=1.3
sg13g2-pll :: swallow_aoi31 -- the /2//3 cell's next-state gate, one static AOI31
DQ = !(Q | (MODIN & P & MODOUT)), the same next-state equation div23_cell
and div23_cell_first build from NAND3, inverter and NOR2 (three gated
delays). One static gate removes two of them from the swallow's return
path: MODOUT's clk-to-Q through to the toggle flop's D must close inside
one CKIN period (issue #514, RECORD-004).
Sizing is the unit width of every committed gate and flop (inv_hv,
dff_tg_hv), the widths sim/sg13cmos5l-divider-max-frequency RECORD-006
scored on the batch fleet for `tspc_mstg_xd2`: 5u/0.5u PMOS, 2u/0.5u
NMOS. These cells are the issue-514 candidate's; the committed chain
does not instantiate them until every N in 64 to 127 divides exactly
at 1562 MHz at all nine corners.
Device flavour: SG13G2 3.3V thick-oxide CMOS throughout (sg13_hv_nmos /
sg13_hv_pmos), per spec/decision-records/DR-002-supply-device-flavor.md
Connectivity is label-driven (lab_pin stubs on every device terminal),
matching the gf180-pll/sky130-pll fleet convention documented in
design/README.md.

SG13CMOS5L port (issue #22, DR-004): device symbols resolved from sg13cmos5l_pr/ instead of sg13g2_pr/ -- no device-name or subcircuit-signature change (DR-003 Finding 1: sg13_hv_nmos/sg13_hv_pmos/rppd/rhigh are identical on both PDKs).
Issue #735 (DR-020): every device in this cell is drawn at the 3.3 V minimum gate
length, 0.45 um NFET and 0.40 um PFET. L = 0.5 um figures quoted above are the
sizing DR-019 landed with.
}
G {}
K {}
V {}
S {}
E {}
C {sg13cmos5l_pr/sg13_hv_pmos.sym} 0 -100 0 0 {name=MPQ model=sg13_hv_pmos w=5u l=0.4u ng=1 m=1 spiceprefix=X}
C {lab_pin.sym} 20 -70 0 0 {name=l1 lab=DQ}
C {lab_pin.sym} -20 -100 0 0 {name=l2 lab=Q}
C {lab_pin.sym} 20 -130 0 0 {name=l3 lab=PU}
C {lab_pin.sym} 20 -100 0 0 {name=l4 lab=VDD}
C {sg13cmos5l_pr/sg13_hv_pmos.sym} 150 -100 0 0 {name=MPM model=sg13_hv_pmos w=5u l=0.4u ng=1 m=1 spiceprefix=X}
C {lab_pin.sym} 170 -70 0 0 {name=l5 lab=PU}
C {lab_pin.sym} 130 -100 0 0 {name=l6 lab=MODIN}
C {lab_pin.sym} 170 -130 0 0 {name=l7 lab=VDD}
C {lab_pin.sym} 170 -100 0 0 {name=l8 lab=VDD}
C {sg13cmos5l_pr/sg13_hv_pmos.sym} 300 -100 0 0 {name=MPP model=sg13_hv_pmos w=5u l=0.4u ng=1 m=1 spiceprefix=X}
C {lab_pin.sym} 320 -70 0 0 {name=l9 lab=PU}
C {lab_pin.sym} 280 -100 0 0 {name=l10 lab=P}
C {lab_pin.sym} 320 -130 0 0 {name=l11 lab=VDD}
C {lab_pin.sym} 320 -100 0 0 {name=l12 lab=VDD}
C {sg13cmos5l_pr/sg13_hv_pmos.sym} 450 -100 0 0 {name=MPO model=sg13_hv_pmos w=5u l=0.4u ng=1 m=1 spiceprefix=X}
C {lab_pin.sym} 470 -70 0 0 {name=l13 lab=PU}
C {lab_pin.sym} 430 -100 0 0 {name=l14 lab=MODOUT}
C {lab_pin.sym} 470 -130 0 0 {name=l15 lab=VDD}
C {lab_pin.sym} 470 -100 0 0 {name=l16 lab=VDD}
C {sg13cmos5l_pr/sg13_hv_nmos.sym} 0 100 0 0 {name=MNQ model=sg13_hv_nmos w=2u l=0.45u ng=1 m=1 spiceprefix=X}
C {lab_pin.sym} 20 70 0 0 {name=l17 lab=DQ}
C {lab_pin.sym} -20 100 0 0 {name=l18 lab=Q}
C {lab_pin.sym} 20 130 0 0 {name=l19 lab=VSS}
C {lab_pin.sym} 20 100 0 0 {name=l20 lab=VSS}
C {sg13cmos5l_pr/sg13_hv_nmos.sym} 150 100 0 0 {name=MN1 model=sg13_hv_nmos w=2u l=0.45u ng=1 m=1 spiceprefix=X}
C {lab_pin.sym} 170 70 0 0 {name=l21 lab=DQ}
C {lab_pin.sym} 130 100 0 0 {name=l22 lab=MODIN}
C {lab_pin.sym} 170 130 0 0 {name=l23 lab=N1}
C {lab_pin.sym} 170 100 0 0 {name=l24 lab=VSS}
C {sg13cmos5l_pr/sg13_hv_nmos.sym} 300 100 0 0 {name=MN2 model=sg13_hv_nmos w=2u l=0.45u ng=1 m=1 spiceprefix=X}
C {lab_pin.sym} 320 70 0 0 {name=l25 lab=N1}
C {lab_pin.sym} 280 100 0 0 {name=l26 lab=P}
C {lab_pin.sym} 320 130 0 0 {name=l27 lab=N2}
C {lab_pin.sym} 320 100 0 0 {name=l28 lab=VSS}
C {sg13cmos5l_pr/sg13_hv_nmos.sym} 450 100 0 0 {name=MN3 model=sg13_hv_nmos w=2u l=0.45u ng=1 m=1 spiceprefix=X}
C {lab_pin.sym} 470 70 0 0 {name=l29 lab=N2}
C {lab_pin.sym} 430 100 0 0 {name=l30 lab=MODOUT}
C {lab_pin.sym} 470 130 0 0 {name=l31 lab=VSS}
C {lab_pin.sym} 470 100 0 0 {name=l32 lab=VSS}
C {ipin.sym} -300 -300 0 0 {name=p1 lab=MODIN}
C {ipin.sym} -300 -360 0 0 {name=p2 lab=P}
C {ipin.sym} -300 -420 0 0 {name=p3 lab=MODOUT}
C {ipin.sym} -300 -480 0 0 {name=p4 lab=Q}
C {opin.sym} -300 300 0 0 {name=p5 lab=DQ}
C {iopin.sym} -300 600 0 0 {name=p6 lab=VDD}
C {iopin.sym} -300 660 0 0 {name=p7 lab=VSS}
