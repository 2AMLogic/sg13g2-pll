v {xschem version=3.4.8RC file_version=1.3
sg13g2-pll :: dff_dynamic_tg -- rising-edge master/slave flop without keepers
The master tracks D through a transmission gate while CK is low; during
CK high the slave tracks MB and the second inverter restores polarity.
M and S hold capacitively during the other half-cycle. Issue #514's
first-stage modulus flop (RECORD-006): no keeper loops and no second
clock inverter, so D must be valid one transmission gate before CK.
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
C {inv_hv_lmin.sym} 0 0 0 0 {name=XICK}
C {lab_pin.sym} -40 0 0 0 {name=l1 lab=CK}
C {lab_pin.sym} 40 0 0 0 {name=l2 lab=CKB}
C {lab_pin.sym} -20 -40 0 0 {name=l3 lab=VDD}
C {lab_pin.sym} 20 40 0 0 {name=l4 lab=VSS}
C {tgate_hv_lmin.sym} 200 0 0 0 {name=XMASTER}
C {lab_pin.sym} 160 -40 0 0 {name=l5 lab=D}
C {lab_pin.sym} 240 0 0 0 {name=l6 lab=M}
C {lab_pin.sym} 160 0 0 0 {name=l7 lab=CKB}
C {lab_pin.sym} 160 40 0 0 {name=l8 lab=CK}
C {lab_pin.sym} 180 -120 0 0 {name=l9 lab=VDD}
C {lab_pin.sym} 220 120 0 0 {name=l10 lab=VSS}
C {inv_hv_lmin.sym} 400 0 0 0 {name=XIM}
C {lab_pin.sym} 360 0 0 0 {name=l11 lab=M}
C {lab_pin.sym} 440 0 0 0 {name=l12 lab=MB}
C {lab_pin.sym} 380 -40 0 0 {name=l13 lab=VDD}
C {lab_pin.sym} 420 40 0 0 {name=l14 lab=VSS}
C {tgate_hv_lmin.sym} 600 0 0 0 {name=XSLAVE}
C {lab_pin.sym} 560 -40 0 0 {name=l15 lab=MB}
C {lab_pin.sym} 640 0 0 0 {name=l16 lab=S}
C {lab_pin.sym} 560 0 0 0 {name=l17 lab=CK}
C {lab_pin.sym} 560 40 0 0 {name=l18 lab=CKB}
C {lab_pin.sym} 580 -120 0 0 {name=l19 lab=VDD}
C {lab_pin.sym} 620 120 0 0 {name=l20 lab=VSS}
C {inv_hv_lmin.sym} 800 0 0 0 {name=XIQ}
C {lab_pin.sym} 760 0 0 0 {name=l21 lab=S}
C {lab_pin.sym} 840 0 0 0 {name=l22 lab=Q}
C {lab_pin.sym} 780 -40 0 0 {name=l23 lab=VDD}
C {lab_pin.sym} 820 40 0 0 {name=l24 lab=VSS}
C {ipin.sym} -300 -300 0 0 {name=p1 lab=D}
C {ipin.sym} -300 -360 0 0 {name=p2 lab=CK}
C {opin.sym} -300 300 0 0 {name=p3 lab=Q}
C {iopin.sym} -300 600 0 0 {name=p4 lab=VDD}
C {iopin.sym} -300 660 0 0 {name=p5 lab=VSS}
