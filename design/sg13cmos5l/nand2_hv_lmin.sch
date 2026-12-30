v {xschem version=3.4.8RC file_version=1.3
sg13g2-pll :: nand2_hv_lmin -- nand2_hv at the 3.3 V minimum gate lengths
(NFET 0.45 um, DRC Gat.a3; PFET 0.40 um, Gat.a4), same widths and pinout.
Used only by the divider's XD0..XD2 front end, per
spec/decision-records/DR-020-divider-front-end-min-length.md (issue #735).
nand2_hv itself stays at L = 0.5 um for every other block.
}
G {}
K {}
V {}
S {}
E {}
C {sg13cmos5l_pr/sg13_hv_pmos.sym} 0 -100 0 0 {name=MP1 model=sg13_hv_pmos w=5u l=0.4u ng=1 m=1 spiceprefix=X}
C {lab_pin.sym} -20 -100 0 0 {name=l1 lab=A1}
C {lab_pin.sym} 20 -70 0 0 {name=l2 lab=Y}
C {lab_pin.sym} 20 -130 0 0 {name=l3 lab=VDD}
C {lab_pin.sym} 20 -100 0 0 {name=l4 lab=VDD}
C {sg13cmos5l_pr/sg13_hv_pmos.sym} 150 -100 0 0 {name=MP2 model=sg13_hv_pmos w=5u l=0.4u ng=1 m=1 spiceprefix=X}
C {lab_pin.sym} 130 -100 0 0 {name=l5 lab=A2}
C {lab_pin.sym} 170 -70 0 0 {name=l6 lab=Y}
C {lab_pin.sym} 170 -130 0 0 {name=l7 lab=VDD}
C {lab_pin.sym} 170 -100 0 0 {name=l8 lab=VDD}
C {sg13cmos5l_pr/sg13_hv_nmos.sym} 0 150 0 0 {name=MN1 model=sg13_hv_nmos w=2u l=0.45u ng=1 m=1 spiceprefix=X}
C {lab_pin.sym} -20 150 0 0 {name=l9 lab=A1}
C {lab_pin.sym} 20 120 0 0 {name=l10 lab=Y}
C {lab_pin.sym} 20 180 0 0 {name=l11 lab=mid1}
C {lab_pin.sym} 20 150 0 0 {name=l12 lab=VSS}
C {sg13cmos5l_pr/sg13_hv_nmos.sym} 150 150 0 0 {name=MN2 model=sg13_hv_nmos w=2u l=0.45u ng=1 m=1 spiceprefix=X}
C {lab_pin.sym} 130 150 0 0 {name=l13 lab=A2}
C {lab_pin.sym} 170 120 0 0 {name=l14 lab=mid1}
C {lab_pin.sym} 170 180 0 0 {name=l15 lab=VSS}
C {lab_pin.sym} 170 150 0 0 {name=l16 lab=VSS}
C {opin.sym} -250 0 0 0 {name=p1 lab=Y}
C {ipin.sym} -250 300 0 0 {name=p2 lab=A1}
C {ipin.sym} -250 360 0 0 {name=p3 lab=A2}
C {iopin.sym} -250 -300 0 0 {name=p4 lab=VDD}
C {iopin.sym} -250 600 0 0 {name=p5 lab=VSS}
