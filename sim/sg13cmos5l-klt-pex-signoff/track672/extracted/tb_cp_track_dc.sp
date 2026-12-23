* sg13g2-pll :: sim/sg13cmos5l-klt-pex-signoff/track672 (issue #672, RECORD-013)
* DERIVED by gen_track672.py from RECORD-009's tb_cp_otabuf_dc_r2.sp -- do not
* edit by hand.  LEG: extracted (reports/refresh683/pll_cp.pex.spice).  The six IDLE (off<code>) instances of
* RECORD-009's DC deck, re-pinned onto `pll_cp` (the flattened Amendment 1 leg and
* the matched extraction share its 9-pin contract; VDUMP stays an internal node,
* read hierarchically).  Every reference current, switch source, ammeter and
* measurement expression is RECORD-009's byte for byte; the up/dn/both instances
* (the trim table) are not taken.  Vsubs ties the extracted leg's .GLOBAL vsubs
* (a no-op node on the schematic leg).
.include ../../reports/refresh683/pll_cp.pex.spice

Vdd VDD 0 dc 3.3
Vs vs 0 dc 1.65
Vsubs vsubs 0 dc 0

* --- off2p5: UP=0 DN=0 Iref=2.5u
Xoff2p5 dn_off2p5 ibn_off2p5 ibp_off2p5 icn_off2p5 icp_off2p5 up_off2p5 VDD vo_off2p5 0 pll_cp
Irbp_off2p5 ibp_off2p5 0 dc 2.5u
Ircp_off2p5 icp_off2p5 0 dc 2.5u
Irbn_off2p5 0 ibn_off2p5 dc 2.5u
Ircn_off2p5 0 icn_off2p5 dc 2.5u
Bup_off2p5 up_off2p5 0 V=0
Bdn_off2p5 dn_off2p5 0 V=0
Vm_off2p5 vo_off2p5 vs dc 0
* --- off5: UP=0 DN=0 Iref=5u
Xoff5 dn_off5 ibn_off5 ibp_off5 icn_off5 icp_off5 up_off5 VDD vo_off5 0 pll_cp
Irbp_off5 ibp_off5 0 dc 5u
Ircp_off5 icp_off5 0 dc 5u
Irbn_off5 0 ibn_off5 dc 5u
Ircn_off5 0 icn_off5 dc 5u
Bup_off5 up_off5 0 V=0
Bdn_off5 dn_off5 0 V=0
Vm_off5 vo_off5 vs dc 0
* --- off10: UP=0 DN=0 Iref=10u
Vmdd_off10 VDD vdd_off10 dc 0
Xoff10 dn_off10 ibn_off10 ibp_off10 icn_off10 icp_off10 up_off10 vdd_off10 vo_off10 0 pll_cp
Irbp_off10 ibp_off10 0 dc 10u
Ircp_off10 icp_off10 0 dc 10u
Irbn_off10 0 ibn_off10 dc 10u
Ircn_off10 0 icn_off10 dc 10u
Bup_off10 up_off10 0 V=0
Bdn_off10 dn_off10 0 V=0
Vm_off10 vo_off10 vs dc 0
* --- off20: UP=0 DN=0 Iref=20u
Xoff20 dn_off20 ibn_off20 ibp_off20 icn_off20 icp_off20 up_off20 VDD vo_off20 0 pll_cp
Irbp_off20 ibp_off20 0 dc 20u
Ircp_off20 icp_off20 0 dc 20u
Irbn_off20 0 ibn_off20 dc 20u
Ircn_off20 0 icn_off20 dc 20u
Bup_off20 up_off20 0 V=0
Bdn_off20 dn_off20 0 V=0
Vm_off20 vo_off20 vs dc 0
* --- off40: UP=0 DN=0 Iref=40u
Xoff40 dn_off40 ibn_off40 ibp_off40 icn_off40 icp_off40 up_off40 VDD vo_off40 0 pll_cp
Irbp_off40 ibp_off40 0 dc 40u
Ircp_off40 icp_off40 0 dc 40u
Irbn_off40 0 ibn_off40 dc 40u
Ircn_off40 0 icn_off40 dc 40u
Bup_off40 up_off40 0 V=0
Bdn_off40 dn_off40 0 V=0
Vm_off40 vo_off40 vs dc 0
* --- off80: UP=0 DN=0 Iref=80u
Xoff80 dn_off80 ibn_off80 ibp_off80 icn_off80 icp_off80 up_off80 VDD vo_off80 0 pll_cp
Irbp_off80 ibp_off80 0 dc 80u
Ircp_off80 icp_off80 0 dc 80u
Irbn_off80 0 ibn_off80 dc 80u
Ircn_off80 0 icn_off80 dc 80u
Bup_off80 up_off80 0 V=0
Bdn_off80 dn_off80 0 V=0
Vm_off80 vo_off80 vs dc 0
