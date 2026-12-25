v {xschem version=3.4.8RC file_version=1.3
sg13g2-pll :: inv1p25x_hv -- 1.25x-strength static CMOS inverter
Device flavour: SG13G2 3.3V thick-oxide CMOS throughout (sg13_hv_nmos /
sg13_hv_pmos), per spec/decision-records/DR-002-supply-device-flavor.md
Decision 0.
Sizing is measured, not provisional (issue #519,
spec/decision-records/DR-017-divider-first-stage-flop-sizing.md): inv_hv's
5u/2u scaled by 1.25 in W, the smallest tested width scale that restores the
640 MHz divide of the extracted first divider stage at mos_tt/125 C
(sim/sg13cmos5l-klt-pex-signoff RECORD-008 section 7). Only
dff_tg_hv_first instantiates this cell; inv_hv is unchanged.
Connectivity is label-driven (lab_pin stubs on every device terminal),
matching the gf180-pll/sky130-pll fleet convention documented in
design/README.md.
SG13CMOS5L port (issue #22, DR-004): device symbols resolved from sg13cmos5l_pr/ instead of sg13g2_pr/ -- no device-name or subcircuit-signature change (DR-003 Finding 1: sg13_hv_nmos/sg13_hv_pmos/rppd/rhigh are identical on both PDKs).
}
G {}
K {}
V {}
S {}
E {}
C {sg13cmos5l_pr/sg13_hv_pmos.sym} 0 -100 0 0 {name=MP model=sg13_hv_pmos w=6.25u l=0.5u ng=1 m=1 spiceprefix=X}
C {sg13cmos5l_pr/sg13_hv_nmos.sym} 0 100 0 0 {name=MN model=sg13_hv_nmos w=2.5u l=0.5u ng=1 m=1 spiceprefix=X}
C {ipin.sym} -300 0 0 0 {name=p1 lab=A}
C {opin.sym} 300 0 0 0 {name=p2 lab=Y}
C {iopin.sym} -300 -200 0 0 {name=p3 lab=VDD}
C {iopin.sym} -300 200 0 0 {name=p4 lab=VSS}
C {lab_pin.sym} -20 -100 0 0 {name=l1 lab=A}
C {lab_pin.sym} 20 -70 0 0 {name=l2 lab=Y}
C {lab_pin.sym} 20 -130 0 0 {name=l3 lab=VDD}
C {lab_pin.sym} 20 -100 0 0 {name=l4 lab=VDD}
C {lab_pin.sym} -20 100 0 0 {name=l5 lab=A}
C {lab_pin.sym} 20 70 0 0 {name=l6 lab=Y}
C {lab_pin.sym} 20 130 0 0 {name=l7 lab=VSS}
C {lab_pin.sym} 20 100 0 0 {name=l8 lab=VSS}
