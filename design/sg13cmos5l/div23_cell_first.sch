v {xschem version=3.4.8RC file_version=1.3
sg13g2-pll :: div23_cell_first -- the /2//3 divider cell of the chain's FIRST stage (XD0)
One change from div23_cell (issue #515, sim/sg13cmos5l-divider-max-frequency
RECORD-002 and RECORD-003): the AND gate before the MODOUT flop takes P
where div23_cell takes MODIN, so MODOUT' = P.Q instead of MODIN.Q.
Why: the swallow term is t1 = MODIN.P.MODOUT and MODOUT is the one-shot that
limits a swallow to one cycle -- it is 1 for exactly one clock period after a
Q high, then the flop reloads. In the first stage MODIN is launched by THIS
cell's Q (it is the next cell's MODOUT, clocked by ck1), so with MODOUT' =
MODIN.Q that reload has to see a signal which left one flop and passed
through another, two clk-to-Q delays plus NAND2 + INV, all inside one CKIN
period. Measured 1.65 ns at mos_tt/125 C against the 1.5625 ns period at
640 MHz: the capture misses, MODOUT stays low, the weight-1 swallow never
fires and N=127 divides by 126. With MODOUT' = P.Q the one-shot is high for
the same single period (Q is high for exactly one period before each
decision edge) and the next cell's modulus reaches the swallow term through
MODIN directly. In t1 = MODIN.P.MODOUT, MODOUT holds P.Q sampled at
the preceding active CK edge. It can still be high after Q has fallen.
With P = 0 the MODOUT flop holds 0: div23_cell's MODOUT follows MODIN.Q
there to no effect, since P = 0 already forces t1 = 0, so even words switch
no more than before. MODOUT of this cell has no downstream consumer (the
chain's first stage has no faster neighbour). Stages XD1..XD5 keep
div23_cell: their MODOUT feeds the previous stage and gets two or more CKIN
periods for that capture.
Sizing (issue #519, spec/decision-records/DR-017-divider-first-stage-flop-sizing.md
and DR-018-divider-first-stage-swallow-path-sizing.md): this cell is the
only one clocked at the full CKIN frequency that must also close a
feedback loop inside one CKIN period -- MODOUT's clk-to-Q through XN3,
XI1 and XNOR to the toggle flop's D, the swallow's return path. On the
extracted 125 C leg at 640 MHz that path reached D at the sampling edge
and N=127 counted 128 (RECORD-009 section 7), so the cells on it carry
DR-017's measured 1.25x widths: XDFFQ and XDFFM are dff_tg_hv_first, XI1
and XI2 inv1p25x_hv, XN2 nand2_hv_first (its Q branch), XN3
nand3_hv_first (its MODIN and MODOUT branches) and XNOR nor2_hv_first
(its Q branch). The unit-width gates and flops stay in use everywhere
else; the registered modulus above is unchanged.
Device flavour: SG13G2 3.3V thick-oxide CMOS throughout (sg13_hv_nmos /
sg13_hv_pmos), per spec/decision-records/DR-002-supply-device-flavor.md
Connectivity is label-driven (lab_pin stubs on every device terminal),
matching the gf180-pll/sky130-pll fleet convention documented in
design/README.md.
}
G {}
K {}
V {}
S {}
E {}
C {nand3_hv_first.sym} 0 -300 0 0 {name=XN3 }
C {lab_pin.sym} -40 -340 0 0 {name=l1 lab=MODIN}
C {lab_pin.sym} -40 -300 0 0 {name=l2 lab=P}
C {lab_pin.sym} -40 -260 0 0 {name=l3 lab=MODOUT}
C {lab_pin.sym} 40 -300 0 0 {name=l4 lab=nt}
C {lab_pin.sym} -20 -420 0 0 {name=l5 lab=VDD}
C {lab_pin.sym} 20 -180 0 0 {name=l6 lab=VSS}
C {inv1p25x_hv.sym} 350 -300 0 0 {name=XI1 }
C {lab_pin.sym} 310 -300 0 0 {name=l7 lab=nt}
C {lab_pin.sym} 390 -300 0 0 {name=l8 lab=t1}
C {lab_pin.sym} 330 -340 0 0 {name=l9 lab=VDD}
C {lab_pin.sym} 370 -260 0 0 {name=l10 lab=VSS}
C {nor2_hv_first.sym} 650 -100 0 0 {name=XNOR }
C {lab_pin.sym} 610 -120 0 0 {name=l11 lab=Q}
C {lab_pin.sym} 610 -80 0 0 {name=l12 lab=t1}
C {lab_pin.sym} 690 -100 0 0 {name=l13 lab=dq}
C {lab_pin.sym} 630 -180 0 0 {name=l14 lab=VDD}
C {lab_pin.sym} 670 -20 0 0 {name=l15 lab=VSS}
C {dff_tg_hv_first.sym} 1000 -300 0 0 {name=XDFFQ }
C {lab_pin.sym} 960 -320 0 0 {name=l16 lab=dq}
C {lab_pin.sym} 960 -280 0 0 {name=l17 lab=CKIN}
C {lab_pin.sym} 1040 -300 0 0 {name=l18 lab=Q}
C {lab_pin.sym} 980 -380 0 0 {name=l19 lab=VDD}
C {lab_pin.sym} 1020 -220 0 0 {name=l20 lab=VSS}
C {nand2_hv_first.sym} 0 300 0 0 {name=XN2 }
C {lab_pin.sym} -40 280 0 0 {name=l21 lab=P}
C {lab_pin.sym} -40 320 0 0 {name=l22 lab=Q}
C {lab_pin.sym} 40 300 0 0 {name=l23 lab=nm}
C {lab_pin.sym} -20 220 0 0 {name=l24 lab=VDD}
C {lab_pin.sym} 20 380 0 0 {name=l25 lab=VSS}
C {inv1p25x_hv.sym} 350 300 0 0 {name=XI2 }
C {lab_pin.sym} 310 300 0 0 {name=l26 lab=nm}
C {lab_pin.sym} 390 300 0 0 {name=l27 lab=dmodout}
C {lab_pin.sym} 330 260 0 0 {name=l28 lab=VDD}
C {lab_pin.sym} 370 340 0 0 {name=l29 lab=VSS}
C {dff_tg_hv_first.sym} 1000 300 0 0 {name=XDFFM }
C {lab_pin.sym} 960 280 0 0 {name=l30 lab=dmodout}
C {lab_pin.sym} 960 320 0 0 {name=l31 lab=CKIN}
C {lab_pin.sym} 1040 300 0 0 {name=l32 lab=MODOUT}
C {lab_pin.sym} 980 220 0 0 {name=l33 lab=VDD}
C {lab_pin.sym} 1020 380 0 0 {name=l34 lab=VSS}
C {ipin.sym} -300 -300 0 0 {name=p1 lab=MODIN}
C {ipin.sym} -300 -100 0 0 {name=p2 lab=P}
C {ipin.sym} -300 -700 0 0 {name=p3 lab=CKIN}
C {opin.sym} 1350 -300 0 0 {name=p4 lab=Q}
C {opin.sym} 1350 100 0 0 {name=p5 lab=MODOUT}
C {iopin.sym} -300 -1000 0 0 {name=p6 lab=VDD}
C {iopin.sym} -300 1000 0 0 {name=p7 lab=VSS}
