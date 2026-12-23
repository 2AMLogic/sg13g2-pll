* klt pex testbench: cp DC output current at VOUT=1.65 V, Iref=10 uA, UP=3.3 DN=0.
* The p leg is steered to VOUT and the n leg to VDUMP, so the request also
* reads the dump buffer's tracking: VDUMP is an internal node of the 9-pin
* DUT on both legs (the flattened schematic leg and the extracted pll_cp,
* whose star hub keeps the net's name), probed hierarchically as
* v(xdut.vdump) -- a post-analysis vector read that adds no element and
* leaves the DUT pin contract unchanged. The measured i(Vout) is the steered
* leg's mirrored current, which the dump buffer does not carry.
.include pll_cp.schematic.sp
Xdut DN IBN IBP ICN ICP UP VDD VOUT VSS pll_cp
Vdd VDD 0 dc 3.3
Vss VSS 0 dc 0
Vsubs vsubs 0 dc 0
Irefbp IBP 0 dc 10u
Irefcp ICP 0 dc 10u
Irefbn 0 IBN dc 10u
Irefcn 0 ICN dc 10u
Vup UP 0 dc 3.3
Vdn DN 0 dc 0
Vout VOUT 0 dc 1.65
