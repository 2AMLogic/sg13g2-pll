v {xschem version=3.4.8RC file_version=1.3
sg13g2-pll :: tgate_hv_lmin -- tgate_hv at the 3.3 V minimum gate lengths
(NFET 0.45 um, DRC Gat.a3; PFET 0.40 um, Gat.a4), same widths and pinout.
Used only by the divider's XD0..XD2 front end, per
spec/decision-records/DR-024-divider-front-end-min-length.md (issue #735).
tgate_hv itself stays at L = 0.5 um for every other block.
}
G {}
K {}
V {}
S {}
E {}
C {sg13cmos5l_pr/sg13_hv_nmos.sym} 0 -100 0 0 {name=MN model=sg13_hv_nmos w=2u l=0.45u ng=1 m=1 spiceprefix=X}
C {sg13cmos5l_pr/sg13_hv_pmos.sym} 0 100 0 0 {name=MP model=sg13_hv_pmos w=5u l=0.4u ng=1 m=1 spiceprefix=X}
C {lab_pin.sym} -20 -100 0 0 {name=l1 lab=NG}
C {lab_pin.sym} 20 -130 0 0 {name=l2 lab=A}
C {lab_pin.sym} 20 -70 0 0 {name=l3 lab=Y}
C {lab_pin.sym} 20 -100 0 0 {name=l4 lab=VSS}
C {lab_pin.sym} -20 100 0 0 {name=l5 lab=PG}
C {lab_pin.sym} 20 130 0 0 {name=l6 lab=Y}
C {lab_pin.sym} 20 70 0 0 {name=l7 lab=A}
C {lab_pin.sym} 20 100 0 0 {name=l8 lab=VDD}
C {ipin.sym} -250 -150 0 0 {name=p1 lab=A}
C {opin.sym} 250 150 0 0 {name=p2 lab=Y}
C {ipin.sym} -250 -50 0 0 {name=p3 lab=NG}
C {ipin.sym} -250 50 0 0 {name=p4 lab=PG}
C {iopin.sym} -250 -300 0 0 {name=p5 lab=VDD}
C {iopin.sym} -250 300 0 0 {name=p6 lab=VSS}
