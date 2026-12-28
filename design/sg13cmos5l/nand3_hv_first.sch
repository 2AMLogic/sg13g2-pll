v {xschem version=3.4.8RC file_version=1.3
sg13g2-pll :: nand3_hv_first -- 3-input static CMOS NAND, sized for the divider's first stage
nand3_hv with its A1 and A3 branches on the 1.25x widths (issue #519,
spec/decision-records/DR-018-divider-first-stage-swallow-path-sizing.md):
in div23_cell_first A1 is MODIN and A3 is MODOUT, the two inputs the
swallow term t1 = MODIN.P.MODOUT follows (RECORD-009 section 7: MODOUT's
clk-to-Q through this gate is the first leg of the swallow's return
path). The A2 branch (P) keeps the unit widths. Topology, instance
names and the pin interface are nand3_hv's; only div23_cell_first's XN3
instantiates it.
Device flavour: SG13G2 3.3V thick-oxide CMOS throughout (sg13_hv_nmos /
sg13_hv_pmos), per spec/decision-records/DR-002-supply-device-flavor.md
Decision 0.
SG13CMOS5L port (issue #22, DR-004): device symbols resolved from sg13cmos5l_pr/ instead of sg13g2_pr/ -- no device-name or subcircuit-signature change (DR-003 Finding 1: sg13_hv_nmos/sg13_hv_pmos/rppd/rhigh are identical on both PDKs).
Sizing is measured, not provisional (issue #519,
spec/decision-records/DR-018-divider-first-stage-swallow-path-sizing.md):
the widened branch(es) carry DR-017's 1.25x widths (inv_hv's 5u/2u scaled
by 1.25 in W), the scale that restores the N=127 swallow at mos_tt/125 C
and 640 MHz on the extracted first stage when the whole swallow path is
widened (sim/sg13cmos5l-klt-pex-signoff RECORD-009 section 7). The shared
gate is unchanged.
Connectivity is label-driven (lab_pin stubs on every device terminal),
matching the gf180-pll/sky130-pll fleet convention documented in
design/README.md.
}
G {}
K {}
V {}
S {}
E {}
C {sg13cmos5l_pr/sg13_hv_pmos.sym} 0 -100 0 0 {name=MP1 model=sg13_hv_pmos w=6.25u l=0.5u ng=1 m=1 spiceprefix=X}
C {lab_pin.sym} -20 -100 0 0 {name=l1 lab=A1}
C {lab_pin.sym} 20 -70 0 0 {name=l2 lab=Y}
C {lab_pin.sym} 20 -130 0 0 {name=l3 lab=VDD}
C {lab_pin.sym} 20 -100 0 0 {name=l4 lab=VDD}
C {sg13cmos5l_pr/sg13_hv_pmos.sym} 150 -100 0 0 {name=MP2 model=sg13_hv_pmos w=5u l=0.5u ng=1 m=1 spiceprefix=X}
C {lab_pin.sym} 130 -100 0 0 {name=l5 lab=A2}
C {lab_pin.sym} 170 -70 0 0 {name=l6 lab=Y}
C {lab_pin.sym} 170 -130 0 0 {name=l7 lab=VDD}
C {lab_pin.sym} 170 -100 0 0 {name=l8 lab=VDD}
C {sg13cmos5l_pr/sg13_hv_pmos.sym} 300 -100 0 0 {name=MP3 model=sg13_hv_pmos w=6.25u l=0.5u ng=1 m=1 spiceprefix=X}
C {lab_pin.sym} 280 -100 0 0 {name=l9 lab=A3}
C {lab_pin.sym} 320 -70 0 0 {name=l10 lab=Y}
C {lab_pin.sym} 320 -130 0 0 {name=l11 lab=VDD}
C {lab_pin.sym} 320 -100 0 0 {name=l12 lab=VDD}
C {sg13cmos5l_pr/sg13_hv_nmos.sym} 0 150 0 0 {name=MN1 model=sg13_hv_nmos w=2.5u l=0.5u ng=1 m=1 spiceprefix=X}
C {lab_pin.sym} -20 150 0 0 {name=l13 lab=A1}
C {lab_pin.sym} 20 120 0 0 {name=l14 lab=Y}
C {lab_pin.sym} 20 180 0 0 {name=l15 lab=mid1}
C {lab_pin.sym} 20 150 0 0 {name=l16 lab=VSS}
C {sg13cmos5l_pr/sg13_hv_nmos.sym} 150 150 0 0 {name=MN2 model=sg13_hv_nmos w=2u l=0.5u ng=1 m=1 spiceprefix=X}
C {lab_pin.sym} 130 150 0 0 {name=l17 lab=A2}
C {lab_pin.sym} 170 120 0 0 {name=l18 lab=mid1}
C {lab_pin.sym} 170 180 0 0 {name=l19 lab=mid2}
C {lab_pin.sym} 170 150 0 0 {name=l20 lab=VSS}
C {sg13cmos5l_pr/sg13_hv_nmos.sym} 300 150 0 0 {name=MN3 model=sg13_hv_nmos w=2.5u l=0.5u ng=1 m=1 spiceprefix=X}
C {lab_pin.sym} 280 150 0 0 {name=l21 lab=A3}
C {lab_pin.sym} 320 120 0 0 {name=l22 lab=mid2}
C {lab_pin.sym} 320 180 0 0 {name=l23 lab=VSS}
C {lab_pin.sym} 320 150 0 0 {name=l24 lab=VSS}
C {opin.sym} -250 0 0 0 {name=p1 lab=Y}
C {ipin.sym} -250 300 0 0 {name=p2 lab=A1}
C {ipin.sym} -250 360 0 0 {name=p3 lab=A2}
C {ipin.sym} -250 420 0 0 {name=p4 lab=A3}
C {iopin.sym} -250 -300 0 0 {name=p5 lab=VDD}
C {iopin.sym} -250 600 0 0 {name=p6 lab=VSS}
