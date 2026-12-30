v {xschem version=3.4.8RC file_version=1.3
sg13g2-pll :: div23_cell_fast -- the /2//3 divider cell with the issue-514 candidate
front end (AOI31 swallow gate, TSPC flops)
Same terminals and next-state equations as div23_cell; the launch path
(XN2, XI2) keeps the committed unit-width gates. Stages XD1 and XD2 of
the `tspc_mstg_xd2` candidate instantiate it (issue #514, RECORD-005).
Device flavour: SG13G2 3.3V thick-oxide CMOS throughout (sg13_hv_nmos /
sg13_hv_pmos), per spec/decision-records/DR-002-supply-device-flavor.md
Connectivity is label-driven (lab_pin stubs on every device terminal),
matching the gf180-pll/sky130-pll fleet convention documented in
design/README.md.

SG13CMOS5L port (issue #22, DR-004): pure hierarchy, no direct PDK device instance in this cell --
nothing to substitute here; see the leaf cells this composes for the actual device-symbol path changes.
Issue #735 (DR-020): every device in this cell is drawn at the 3.3 V minimum gate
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
C {nand2_hv_lmin.sym} 500 0 0 0 {name=XN2}
C {lab_pin.sym} 460 -20 0 0 {name=l13 lab=MODIN}
C {lab_pin.sym} 460 20 0 0 {name=l14 lab=Q}
C {lab_pin.sym} 540 0 0 0 {name=l15 lab=nm}
C {lab_pin.sym} 480 -80 0 0 {name=l16 lab=VDD}
C {lab_pin.sym} 520 80 0 0 {name=l17 lab=VSS}
C {inv_hv_lmin.sym} 650 0 0 0 {name=XI2}
C {lab_pin.sym} 610 0 0 0 {name=l18 lab=nm}
C {lab_pin.sym} 690 0 0 0 {name=l19 lab=dmodout}
C {lab_pin.sym} 630 -40 0 0 {name=l20 lab=VDD}
C {lab_pin.sym} 670 40 0 0 {name=l21 lab=VSS}
C {dff_tspc.sym} 800 0 0 0 {name=XDFFM}
C {lab_pin.sym} 760 -20 0 0 {name=l22 lab=dmodout}
C {lab_pin.sym} 760 20 0 0 {name=l23 lab=CKIN}
C {lab_pin.sym} 840 0 0 0 {name=l24 lab=MODOUT}
C {lab_pin.sym} 780 -80 0 0 {name=l25 lab=VDD}
C {lab_pin.sym} 820 80 0 0 {name=l26 lab=VSS}
C {ipin.sym} -300 -300 0 0 {name=p1 lab=MODIN}
C {ipin.sym} -300 -360 0 0 {name=p2 lab=P}
C {ipin.sym} -300 -420 0 0 {name=p3 lab=CKIN}
C {opin.sym} -300 300 0 0 {name=p4 lab=Q}
C {opin.sym} -300 360 0 0 {name=p5 lab=MODOUT}
C {iopin.sym} -300 600 0 0 {name=p6 lab=VDD}
C {iopin.sym} -300 660 0 0 {name=p7 lab=VSS}
