v {xschem version=3.4.8RC file_version=1.3
sg13g2-pll :: and_tg -- two-input AND through one transmission gate (the first cell's
modulus launch dmodout = Q & P)
One transmission gate passes Q while the static P is high; while P is
low the gate is off and an NMOS held on by the inverted P ties Y low. Q
reaches Y one gate delay after the toggle flop's output, where
div23_cell_first's NAND2/inverter launch needs two and its PMOS pull-up
is the slow edge at 125 C (issue #514, RECORD-006).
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
C {tgate_hv_lmin.sym} 0 0 0 0 {name=XTG}
C {lab_pin.sym} -40 -40 0 0 {name=l1 lab=Q}
C {lab_pin.sym} 40 0 0 0 {name=l2 lab=Y}
C {lab_pin.sym} -40 0 0 0 {name=l3 lab=P}
C {lab_pin.sym} -40 40 0 0 {name=l4 lab=PB}
C {lab_pin.sym} -20 -120 0 0 {name=l5 lab=VDD}
C {lab_pin.sym} 20 120 0 0 {name=l6 lab=VSS}
C {sg13cmos5l_pr/sg13_hv_nmos.sym} 200 100 0 0 {name=MN model=sg13_hv_nmos w=2u l=0.45u ng=1 m=1 spiceprefix=X}
C {lab_pin.sym} 220 70 0 0 {name=l7 lab=Y}
C {lab_pin.sym} 180 100 0 0 {name=l8 lab=PB}
C {lab_pin.sym} 220 130 0 0 {name=l9 lab=VSS}
C {lab_pin.sym} 220 100 0 0 {name=l10 lab=VSS}
C {ipin.sym} -300 -300 0 0 {name=p1 lab=Q}
C {ipin.sym} -300 -360 0 0 {name=p2 lab=P}
C {ipin.sym} -300 -420 0 0 {name=p3 lab=PB}
C {opin.sym} -300 300 0 0 {name=p4 lab=Y}
C {iopin.sym} -300 600 0 0 {name=p5 lab=VDD}
C {iopin.sym} -300 660 0 0 {name=p6 lab=VSS}
