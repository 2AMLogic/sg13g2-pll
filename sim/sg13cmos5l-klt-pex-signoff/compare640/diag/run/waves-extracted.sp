* sg13g2-pll :: sim/sg13cmos5l-divider-max-frequency (issue #402)
* `divider_chain` maximum-input-frequency deck: the committed (repaired)
* divider_chain alone, ideal pulse clock at one frequency, one corner,
* one programming word. Counts -- via ngspice `.meas ... when rise=k` --
* the FIRST `1.65` crossing time of every rising edge of the clock (CKIN)
* and of the feedback clock (FB) within `8.200200e-07`; the collector
* (../testbench/collect_maxfreq.py) buckets the CKIN edges per FB period and
* scores each period against the programmed ratio N. Wave units
* (the generator's "waves" flag) additionally dump the internal stage nodes
* ck1..ck5 (plus CKIN/FB/DIVOUT) as text for the failing-stage isolation
* (AC 3); the collector gzips that dump into ../corners/.
*
* The deck is rendered per unit by ../testbench/gen_maxfreq_requests.py,
* which substitutes the corner (mos_tt), temperature (27), supply
* (3.3, with the 50 % crossing threshold 1.65 -- the supply corners
* make a hard-coded 1.65 V wrong), the clock period (1.562500e-09) and high time
* (7.012500e-10 = 1.562500e-09/2 - 80 p: 80 ps edges and ~50 % duty, the SAME drive shape
* tb_div_speed.sp.tmpl used for the 640 MHz / 1.28 GHz bracket this
* campaign anchors against), timestep, stop time, reltol, the programming
* word, the saved-node list, an optional waveform-dump control block and
* the emitted per-edge .meas lines.
*
* PDK provenance: the deck names the PINNED model files relative to itself
* (`/workspace/work/2amlogic-sg13g2-pll-6dedfc04/.loom/worktrees/2amlogic-sg13g2-pll-6dedfc04/issue-519/sim/sg13cmos5l-klt-pex-signoff/compare640/extracted/decks/models/`, `osdi/`). `klt sim`'s deck-list preservation contract stages
* those files from the submitting host -- the pinned
* `ihp-sg13cmos5l 607e18d4...` checkout's bytes (staged by the generator,
* which refuses to run without `--pinned-pdk`) -- so neither this deck nor
* the record may cite `$PDK_ROOT` (that resolves on the worker to the
* newer, unpinned fleet image). See ../records/RECORD-001.
*
* Both clock inputs of `divider_chain` are driven from the same source
* (`CKIN` = `CKIN_VCO` = `ck`): in the closed loop they are the same net,
* exactly as in tb_div_func.sp.tmpl. Driving them separately would invent
* a skew the design does not have.
*
* `divider_chain` has NO reset pin: its 13 `dff_tg_hv` state elements have
* no defined power-up state, so the DC operating point is indeterminate and
* ngspice's gmin/source stepping cannot resolve it. These `.ic` statements
* are the minimum symmetry break that makes an OP exist -- a TESTBENCH
* workaround for a DESIGN gap (Finding 1 of
* sim/sg13cmos5l-divider-nrange-retiming/records/RECORD-001), not a
* property of the block.
*
* The `.control` block deliberately contains NO `run`. With a `.control`
* present, ngspice executes the control block BEFORE the deck-level analyses
* (that is why `pre_osdi` works from here -- it must precede model
* resolution), so a bare `wrdata` in the control block would run before the
* transient's vectors exist. Wave units therefore render the POST block as a
* control-block `tran` command + `linearize` + `wrdata`: the analysis is
* started from the control block itself (the deck-level TRAN line is
* rendered empty for wave units), `linearize`/`wrdata` then see the
* transient vectors, and the deck-level `.meas` cards still evaluate (they
* hook the analysis regardless of how it was started; measured 2026-11-15:
* single transient, waves.txt written, .meas values identical to the
* deck-level-.tran form). Every non-wave unit keeps the deck-level TRAN.

.lib /workspace/work/2amlogic-sg13g2-pll-6dedfc04/.loom/worktrees/2amlogic-sg13g2-pll-6dedfc04/issue-519/sim/sg13cmos5l-klt-pex-signoff/compare640/extracted/decks/models/cornerMOShv.lib mos_tt
.option scale=1 temp=27
.options reltol=0.001 vntol=1e-4 abstol=1e-9 trtol=7
.global sub!

.include /workspace/work/2amlogic-sg13g2-pll-6dedfc04/.loom/worktrees/2amlogic-sg13g2-pll-6dedfc04/issue-519/sim/sg13cmos5l-klt-pex-signoff/compare640/extracted/decks/divider_chain.spice

Vdd vdd 0 dc 3.3
Vsub sub! 0 dc 0
Vck ck 0 pulse(0 3.3 0 80p 80p 7.012500e-10 1.562500e-09)
Vp0 p0 0 dc 0
Vp1 p1 0 dc 0
Vp2 p2 0 dc 0
Vp3 p3 0 dc 0
Vp4 p4 0 dc 0
Vp5 p5 0 dc 0

Xdiv ck ck p0 p1 p2 p3 p4 p5 fb divout vdd 0 divider_chain

.ic v(xdiv.XD0_XDFFQ_M)=0 v(xdiv.XD0_XDFFQ_S)=0 v(xdiv.XD0_XDFFM_M)=0 v(xdiv.XD0_XDFFM_S)=0
.ic v(xdiv.XD1_XDFFQ_M)=0 v(xdiv.XD1_XDFFQ_S)=0 v(xdiv.XD1_XDFFM_M)=0 v(xdiv.XD1_XDFFM_S)=0
.ic v(xdiv.XD2_XDFFQ_M)=0 v(xdiv.XD2_XDFFQ_S)=0 v(xdiv.XD2_XDFFM_M)=0 v(xdiv.XD2_XDFFM_S)=0
.ic v(xdiv.XD3_XDFFQ_M)=0 v(xdiv.XD3_XDFFQ_S)=0 v(xdiv.XD3_XDFFM_M)=0 v(xdiv.XD3_XDFFM_S)=0
.ic v(xdiv.XD4_XDFFQ_M)=0 v(xdiv.XD4_XDFFQ_S)=0 v(xdiv.XD4_XDFFM_M)=0 v(xdiv.XD4_XDFFM_S)=0
.ic v(xdiv.XD5_XDFFQ_M)=0 v(xdiv.XD5_XDFFQ_S)=0 v(xdiv.XD5_XDFFM_M)=0 v(xdiv.XD5_XDFFM_S)=0
.ic v(xdiv.XFRT_M)=0 v(xdiv.XFRT_S)=0

.save v(ck) v(xdiv.ck1) v(xdiv.ck2) v(xdiv.ck3) v(xdiv.ck4) v(xdiv.ck5) v(xdiv.mod0) v(xdiv.mod1) v(xdiv.net1) v(xdiv.xd0_nt) v(xdiv.xd0_t1) v(xdiv.xd0_dq) v(xdiv.xd0_xdffq_m) v(fb) v(divout)


.control
pre_osdi /workspace/work/2amlogic-sg13g2-pll-6dedfc04/.loom/worktrees/2amlogic-sg13g2-pll-6dedfc04/issue-519/sim/sg13cmos5l-klt-pex-signoff/compare640/extracted/decks/osdi/psp103.osdi
pre_osdi /workspace/work/2amlogic-sg13g2-pll-6dedfc04/.loom/worktrees/2amlogic-sg13g2-pll-6dedfc04/issue-519/sim/sg13cmos5l-klt-pex-signoff/compare640/extracted/decks/osdi/psp103_nqs.osdi
pre_osdi /workspace/work/2amlogic-sg13g2-pll-6dedfc04/.loom/worktrees/2amlogic-sg13g2-pll-6dedfc04/issue-519/sim/sg13cmos5l-klt-pex-signoff/compare640/extracted/decks/osdi/mosvar.osdi
set num_threads=2
tran 2e-11 64n 0 2e-11
linearize v(ck) v(xdiv.ck1) v(xdiv.ck2) v(xdiv.ck3) v(xdiv.ck4) v(xdiv.ck5) v(xdiv.mod0) v(xdiv.mod1) v(xdiv.net1) v(xdiv.xd0_nt) v(xdiv.xd0_t1) v(xdiv.xd0_dq) v(xdiv.xd0_xdffq_m) v(fb) v(divout)
wrdata '/workspace/work/2amlogic-sg13g2-pll-6dedfc04/.loom/worktrees/2amlogic-sg13g2-pll-6dedfc04/issue-519/sim/sg13cmos5l-klt-pex-signoff/compare640/diag/run/waves-extracted.txt' v(ck) v(xdiv.ck1) v(xdiv.ck2) v(xdiv.ck3) v(xdiv.ck4) v(xdiv.ck5) v(xdiv.mod0) v(xdiv.mod1) v(xdiv.net1) v(xdiv.xd0_nt) v(xdiv.xd0_t1) v(xdiv.xd0_dq) v(xdiv.xd0_xdffq_m) v(fb) v(divout)
quit

.endc
























































































































































































































































































































































































































































































































































.end
