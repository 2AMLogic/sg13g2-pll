# DR-015: set a 50 MHz `f_ref` rework target for `lock_detector`, set the trip band, and state LOCK polarity (active-low)

- **Status**: proposed
- **Date**: 2026-11-06
- **Decided by**: Builder agent, issue #301 (operator ruling r7-q30 on #296,
  option 2). Not ratified: ratification needs the EE key, the market key, then
  the operator, tracked on #296. Agents do not mark this record ratified.
- **Related**: #296 (parent, operator ruling), #301 (this issue), #302
  (`lock_detector` rework, graded against the band below), #303 (full-PVT
  50 MHz bench), DR-005 (amended here), DR-006
  `lock-detector-fref-dependent-threshold` (restated here), Gate G5 of
  2AMLogic/sg13g2-lc-pll
- **Consumes**: `spec/target-spec.md` row 16;
  `sim/sg13cmos5l-lock-detector-window/records/RECORD-001-window-hysteresis-chatter.md`
  (line 268, in-window `LOCK` rail is `lo`; that record is the pre-fix block
  that chattered, so it is the weakest citation); the current-topology polarity
  evidence `sim/sg13cmos5l-lock-detector-window/corners/ladder_hystfix.csv`
  (`in_window_lock_rail` = `lo` at 21/21; the body-fixed `ladder_bodyfix_batch.csv`, RECORD-011, also reports `lo` at 21/21) and
  `sim/sg13g2-lock-detector-window/records/RECORD-001-resized-window-hysteresis-chatter.md`
  (`lo` at 21/21 and 36/36); DR-006's measured 3.5 / 24.4 MHz table (from
  RECORD-003, `mos_tt`/`res_typ`/27 C only)

---

## Context

DR-005 ratifies (proposed status; see `spec/target-spec.md` R-0) an `f_ref`
range of 3.5 to 24.4 MHz. DR-006 accepts the `T_ref`-proportional lock
threshold of `lock_detector` only inside that range, where it measured
11.7 to 24.4 % of `T_ref` (assert) and 18.7 to 36.6 % (de-assert), about
12 to 37 % overall (`spec/target-spec.md` row 16).

Two things changed (#296):

1. **sg13g2-lc-pll targets a 50 MHz reference.** Its Gate G5 cites this
   block's 3.5 to 24.4 MHz range. `REUSE.md` says a block is designed once, so
   the 50 MHz target is set here rather than forking a second lock
   detector.
2. **The consumer simulated the SG13G2 detector at 50 MHz** (#296). Its
   pre-layout bench held `VWIN` at several voltages and estimated the trip
   from the zero of the cycle-averaged current. The phase sweep ran from
   −10 to +10 ns (±`T_ref`/2) with 0.5 to 2 ns spacing. At nominal it
   estimated assertion at +7.63 and −7.81 ns (38 to 39 % of `T_ref`) and
   de-assertion at +9.98 ns (49.9 %). The negative sweep ended before it
   bracketed de-assertion. Two nominal closed-loop spot checks complemented
   the quasi-static estimates. The minimum delay-window time across both
   grids was 2.70 ns against the 2.5 ns floor.
   [Method and simulation records](https://github.com/2AMLogic/sg13g2-lc-pll/tree/63d34ac3ae4440eb199946715352ffb24f88701e/sim/lock-detector).

Terms used below, to avoid the active-low ambiguity: **assert** = the block
declares lock (phase error falls inside the threshold); **de-assert** = the
block declares lock lost. Thresholds are phase-error magnitudes in % of
`T_ref`.

## Decision

### 1. `lock_detector` `f_ref` range: 3.5 to 24.4 MHz supported, 3.5 to 50 MHz a rework target

DR-005's `f_ref` range for the **`lock_detector` block only** (a reused block,
consumer 2AMLogic/sg13g2-lc-pll) gets a **rework target of 3.5 to 50 MHz**.
The consumer's 50 MHz quasi-static sweep ended at +10 ns without bracketing
de-assertion in 24 of 45 corners at 3.3 V and 9 of 18 supply-endpoint
corners. On the negative side the corresponding counts were 25 of 45 and
9 of 18. Behavior outside the swept interval is unmeasured.
The PFD latches the leading edge until the other input arrives and the
common reset fires (`design/netlist/pfd.spice`), so an UP or DN pulse can
exceed half a period. The 3.3 V positive-side assert crossings that were
bracketed spanned 27.7 to 49.6 % of `T_ref` (43 of 45 corners). The 24.9 %
minimum came from the supply-endpoint grid. [3.3 V grid][grid1] and
[supply-endpoint grid][grid2].

The SG13CMOS5L ladder stops at 24.4 MHz and uses a different sizing from
the consumer (Decision 3a). The detector's evidenced range stays 3.5 to
24.4 MHz pending #302 and #303. To establish 50 MHz support, #303 must
bracket both trips for each sign of phase error at each required corner
and check the resulting `LOCK` transitions. If a sweep ends first, record
its endpoint and the missing crossing.

The PLL's own reference-input range (`spec/target-spec.md`
and `spec/porting-plan.md` row 2) **stays 3.5 to 24.4 MHz**; those rows only
note the `lock_detector` extension. The 3.5 MHz floor and the DR-005 derivation
of the 24.4 MHz figure (VCO ceiling 1562.0 MHz over N = 64) are not touched by
this record.

[grid1]: https://github.com/2AMLogic/sg13g2-lc-pll/blob/63d34ac3ae4440eb199946715352ffb24f88701e/sim/lock-detector/records/20261103-013402-7fb70bf-dirty-grid1.md
[grid2]: https://github.com/2AMLogic/sg13g2-lc-pll/blob/63d34ac3ae4440eb199946715352ffb24f88701e/sim/lock-detector/records/20261103-015150-7fb70bf-dirty-grid2.md

The 3.5 to 24.4 MHz figure is a **corner union** (floor from the `slow`
bundle, ceiling from the `fast`). The PVT intersection the `Det` row 2 requires
is **4.317 to 17.403 MHz** (DR-014, target-spec R-13); wherever this record
states the PLL's range, it means the union as an upper bound on arithmetic and
the intersection as the PVT-qualified window.

The PLL as a whole cannot lock above 24.4 MHz under the current rows: row 1
(`f_vco` <= 1562.0 MHz) and row 3 (N >= 64) force `N x f_ref` <= 1562.0 MHz, so
`f_ref` <= 24.4 MHz (50 MHz x 64 = 3.2 GHz is out of band). This is arithmetic
on rows 1 and 3, not an open question. Reaching a higher whole-PLL `f_ref`
would need a change to row 1 (faster VCO band) or row 3 (smaller N), which is
its own decision record and is not made here.

### 2. DR-006 restated for 3.5 to 50 MHz

DR-006 accepts the `f_ref` dependence over the evidenced 3.5 to 24.4 MHz.
DR-015 proposes the same disclosure for the rework target through 50 MHz. A
consumer treats the thresholds as `f_ref`-dependent fractions of `T_ref`, not
a fixed phase-error number. What changes is the **number** accepted: the
`mos_tt`/`res_typ`/27 C figure of 12 to 37 % does not describe the block over
PVT or at 50 MHz, so the band below replaces it as the pass/fail criterion.

**Decision 2 and Decision 3 are in tension** (see the Decision 3 feasibility
note): the DR-006 topology is re-accepted as a disclosure of its `f_ref`
dependence, **not** as a claim that it can land in the Decision 3 band. If the
band proves unreachable with the accepted `XRPU`/`XMPD` integrator, meeting it
needs a different threshold mechanism (what the band physically requires is
stated in Decision 3) and a superseding record is owed. DR-006's
reference-gated alternative is **not** that mechanism: it gives a fixed-time,
`T_ref`-independent threshold (Decision 3).

The sky130-pll behavioral contract uses absolute-time acquisition and
release windows, edge counting and a clock-loss watchdog. The gf180-pll
design grades the flag itself and selects delay trim to reduce its window
spread. Neither sibling establishes a fractional trip limit for this cell.
[sky130-pll DR-007](https://github.com/2AMLogic/sky130-pll/blob/main/spec/decision-records/DR-007-lock-detector-provisional-contract.md),
[gf180-pll DR-013](https://github.com/2AMLogic/gf180-pll/blob/main/spec/decision-records/DR-013-lock-detector-t2-reach-and-window-spread.md)
and [gf180-pll DR-014](https://github.com/2AMLogic/gf180-pll/blob/main/spec/decision-records/DR-014-lock-detector-window-trim-mechanism.md).

### 3. Numeric trip band, % of `T_ref`, for 3.5 to 50 MHz, all PVT corners (a target)

**Status of this decision: open.** The numeric band is a proposed target with
its own open status, separate from Decisions 1 and 4. Ratifying the 50 MHz
rework objective (Decision 1) or the polarity contract (Decision 4) does not
ratify these percentages. T1 item 5 (corner coverage) remains open. The
historical ladder has 9 of 21 points outside the band. The body-fixed ladder
has 10 of 21 on the resistor model used in RECORD-011 (below). At 50 MHz
even the consumer's nominal positive-side estimates of 38 % and 49.9 %
exceed the proposed 25 % and 37 % ceilings.

| Trip | Lower bound | Upper bound |
|---|---|---|
| Assert (lock declared) | 11 % of `T_ref`, and not below the 2.5 ns window floor (12.5 % at 50 MHz) | 25 % of `T_ref` |
| De-assert (lock lost) | 18 % of `T_ref` | 37 % of `T_ref` |

Plus, at every corner: de-assert is above assert by at least 25 % of the
comparator window (row 16 hysteresis, unchanged), and no chatter (unchanged).
The assert and de-assert ranges overlap (assert up to 25 %, de-assert from
18 %); they are only consistent together with this per-corner hysteresis
constraint. At 50 MHz with a window near 2.5 ns it is about 0.63 ns, about 3 %
of `T_ref`.

**Basis, stated honestly.**

- The edges are the **single-corner** `mos_tt`/`res_typ`/27 C values at the
  two range ends (assert 11.7 to 24.4 %, de-assert 18.7 to 36.6 % at 3.5 and
  24.4 MHz, RECORD-003), rounded outward by under one point. They are **not** an
  all-PVT span.
- The historical 21-corner ladder
  (`sim/sg13cmos5l-lock-detector-window/corners/ladder_hystfix.csv`, RECORD-003
  topology, pre-bodyfix netlist) spans **assert 6.1 to 46.0 %** and
  **de-assert 12.3 to 58.3 %** of `T_ref` at 3.5 to 24.4 MHz. 9 of 21 corners
  fall outside the band. At 3.5 MHz alone the assert trip spans 6.1 to 22.3 %
  (about 3.6x) against a band that allows 2.3x.
- The local ladder drives modeled UP/DN pulses beyond half a period. At
  24.4 MHz it reports de-assert at 57.5 % of `T_ref` for `mos_ss`/`res_bcs`/125 C
  and 58.3 % for `mos_tt`/`res_bcs`/125 C. Both exceed the 37 % target.
  Each ladder reports the largest tested pulse still in lock for its start
  state. Its phase steps limit the precision of the inferred trip.
- **Body-fixed ladder (current netlist).** RECORD-011
  (`sim/sg13cmos5l-lock-detector-window/records/RECORD-011-bodyfix-full-grid-batch.md`,
  `corners/ladder_bodyfix_batch.csv`) is the full 21-corner grid of the frozen
  body-fixed netlist (`rhigh` body on VSS), which matches the current
  committed design apart from its provenance comment. Dividing each
  `tau_assert_s` / `tau_deassert_s` by that row's `tref_s` gives **assert
  7.17 to 45.98 %** and **de-assert 12.30 to 58.26 %** of `T_ref`; **10 of 21
  corners fall outside the band**, and two de-assert trips are above 50 %.
  These counts describe that run. RECORD-011 inferred SG13CMOS5L PDK
  `f7bca326` from nominal resistor extraction. The `cornerRES.lib` card
  differs from the `sim/README.md` pin (`607e18d4`). At 3.5 MHz nominal,
  the pinned RECORD-006 body-fixed run gives 2.267 MΩ and de-assert at
  18.7 % of `T_ref`. RECORD-011 gives 2.070 MΩ and 23.3 % for the same
  DUT and corner. A full ladder of the body-fixed DUT on the pinned model
  is still needed to grade its trip band over PVT. Neither ladder covers
  local device mismatch (T1 item 6).

Justification for the edges:

- **The 37 % de-assert ceiling** rounds the historical nominal 36.6 % trip
  outward. It asks the reworked detector to flag loss by 7.4 ns at 50 MHz,
  leaving 2.6 ns before the consumer bench's 10 ns endpoint. That margin
  is a design choice. Reachability requires observing the flag on both
  sides of each trip.
- **The window floor sets the lower assert edge at 50 MHz.** 2.5 ns is 0.9 % of
  `T_ref` at 3.5 MHz, so it does not bind there, but it is 12.5 % at 50 MHz.
  Row 16 requires the 2.5 ns assert window and this record does not relax it.

**Feasibility is not shown, and looks unlikely for the accepted topology.**
Nothing was simulated for this record. A derivation (not a measurement) from
DR-006's relation `assert ~ t_win + k x T_ref`, with `k` about 8 to 9 %
nominal:

1. Assert >= 11 % at 3.5 MHz needs `k` >= about 8 to 10 % at every corner.
2. Assert <= 25 % at 50 MHz with `t_win` >= 2.5 ns needs `t_win + k x 20 ns`
   <= 5 ns, so `t_win` <= about 3 ns and `k` <= about 12.5 % at every corner.
3. So `t_win` (an inverter-chain delay) would have to hold to about 2.5 to
   3 ns and `k` to about +/-10 % over PVT.
4. Measured `t_win` spans 3.688 to 11.24 ns (about 3x). On the historical
   ladder, `R` spans 1.351 to 3.297 MOhm. Back-calculating
   `k = (tau_assert − t_win) / T_ref` from that ladder's sampled trips
   gives about 3 to 23 %. The widest window (11.24 ns) is 56 % of
   `T_ref` at 50 MHz.

For the `XRPU`/`XMPD` integrator that Decision 2 re-accepts, the band therefore
looks unreachable by sizing alone. **Expectation: #302 needs a topology change
and a superseding record is owed.** What the band physically requires:

- **A threshold that stays proportional to `T_ref` with a PVT-stable ratio.**
  Today `k` is `(VDD - V_trip) / (R(rhigh) x I_sat(XMPD))`, a ratio of
  unmatched devices. `k` would instead be set by matched or mirrored currents
  (pull-up and pull-down mirrored from one bias, or a pull-up built from the
  same device type as `XMPD`).
- **A delay window small against 25 % of `T_ref` at 50 MHz**: `t_win` at most
  about 3 ns. Today's SG13G2 nominal `twin` is 5.20 ns rise (sg13g2-lc-pll
  nominal record), which exceeds the 5 ns assert ceiling on its own, so the
  window-delay element needs work under any integrator.
- **PVT tracking of that delay** (bias-tracked or reference-derived). At 50 MHz
  the floor (2.5 ns) and ceiling (5 ns) leave a 2x span for the whole assert
  trip, and the measured `t_win` spread is about 3x.

**DR-006's reference-gated integrator is not the remedy and is not reopened by
this band.** It delivers a fixed charge per reference period, so
`tau = t_win + Q0 / I_sat`: a fixed time, independent of `f_ref` (DR-006's
"`T_ref`-independent by construction"). As a fraction of `T_ref` that spans
50 / 3.5 = 14.3x over 3.5 to 50 MHz, against the 25 / 11 = 2.27x the assert band
allows; no single design point lands in it. It could serve only with a
per-`f_ref` band or an absolute-time band, which changes the band's form rather
than meeting it, and would need its own record.

The 11 % and 18 % lower edges and the 25 % assert ceiling preserve the
historical nominal ladder as a design objective. At a corner with a
de-assert/assert ratio of 2, as in 11 of the 21 RECORD-011 samples, the
37 % ceiling also limits assert to 18.5 %. #303 must grade both trips and
hysteresis together at each corner. Row 16 independently requires a
window at least twice the worst static phase offset. For example, R-2's
8.204 % observation would require 16.4 % at that operating point. The
11 % target alone cannot establish that the window meets this condition.

The alternative is to re-derive a band (or a per-`f_ref` band) from the corner
data with stated physical justification. **Before this record is ratified** the
band is new and not previously ratified, so changing it is not a relaxation of
the spec. **Once ratified** the band is a ratified value, and any later
widening, or a move to per-`f_ref` or absolute-time bands, is a
relax-after-measured-FAIL change that goes through the market key's Step 5
(still competitive against named public parts, or escalate to
`loom:operator`). Either way the 2.5 ns floor, hysteresis and no-chatter
targets are not loosened to make results pass, and #302 comes back with a
superseding record rather than silently missing the band.

### 3a. Netlist the band governs

The band and the polarity evidence above come from the **target flavor**,
`design/sg13cmos5l/netlist/lock_detector.spice` (`XRPU` l=700u, `XMPD` l=16u,
MOM cap). The 50 MHz report on #296 measured the **SG13G2 sizing**,
`design/netlist/lock_detector.spice` (`XRPU` l=500u, `sub!` body, `XMPD`
l=12u, MIM-type cap). Topology and the `schmitt_hv` stage are the same in both.
The band is a requirement on the block, so **both flavors are graded against
it**; #302 and #303 must state which netlist each result is for.
sg13g2-lc-pll consumes `design/netlist/lock_detector.spice` (the SG13G2
sizing): its `sim/lock-detector/method.md` benches `rhigh` 500 um into a
45x45 MIM cap. The `lock_detector.spice` SHA-256 in both consumer grids
(`c55bcfa4…`) matches the SG13G2 file here.

The "window >= 2x worst static phase offset" half of row 16 stays unmeasured
(`spec/target-spec.md` R-2) and this record does not change it.

### 4. LOCK polarity contract: active-low, as netlisted

`LOCK` is **active-low**: `LOCK` = 0 means locked (phase error inside the
assert threshold); `LOCK` = VDD means not locked. No output inverter is
added. The pin keeps the name `LOCK` to avoid netlist and schematic churn
outside this issue; consumers must read it as active-low.

Why:

- It is the behaviour every existing record measured. For the current topology,
  `ladder_hystfix.csv` has the in-window `LOCK` rail `lo` at 21/21 corners and
  `sg13g2-lock-detector-window` RECORD-001 has it at 21/21 and 36/36; the
  netlist agrees (in lock `WIDE` = 0, `XMPD` is off, `XRPU` charges `VWIN` to
  VDD, and the inverting `schmitt_hv` drives `LOCK` low). The cell has
  no reset. A discharged `VWIN` initially indicates unlocked once the
  supply is valid, but with UP and DN both idle `XRPU` can charge `VWIN`
  until `LOCK` goes low. The pin alone cannot qualify power-up or clock
  presence. The pre-fix RECORD-001 line 268 (`lo` at 92/92) agrees but is
  the weakest citation, since that block chattered. The 50 MHz nominal
  closed-loop spot check also observed `LOCK` go low.
- **Departure from the parent.** `2AMLogic/gf180-pll` `design/lock_detector.sch`
  is active-high: its Schmitt drives `LOCKB` and an inverter `XILK` gives
  `LOCK` (power-on `LOCK` = 0). The SG13G2 port dropped `XILK`. Dropping it is
  now a deliberate contract, not an accident of the port.
- Adding an inverter changes the output stage that RECORD-003 (hysteresis),
  RECORD-004 (crowbar current) and RECORD-005 sized and measured, and adds
  delay and current to a block whose rework (#302) already has to move the trip
  points. It is more change for the same information.
- Nothing in the ratified spec demands active-high. A consumer wanting
  active-high adds an inverter at its own boundary.
- **Integration risk, stated.** Public lock-detect outputs surveyed in the
  market review (TI LMX2572, CDCE62005) are high when locked, and an active-low
  signal would usually be named `LOCK_N`/`LOCKB`. The pin here is called `LOCK`
  and reads 0 when locked. A chip-level wrapper or `pll_top` (none exists yet)
  should either export the signal as `LOCK_N`/`LOCKB` or invert it so the
  product pin is active-high. Until then the `*.opin LOCK` note in the source
  schematic should say "(active-low)".

This is not a PO-level call (no policy or cost trade-off beyond the
reversibility below), so it is recorded here rather than routed through
`operator-decision`. Reversal is cheap: a superseding record plus one
inverter, if the ratifiers prefer active-high.

The contract is stated in `spec/target-spec.md` row 16 and in
`design/README.md`, each citing this record.

## Alternatives considered

- **Keep 3.5 to 24.4 MHz (#296 option 1).** The Curator recommended it; the
  operator ruled option 2 instead, and sg13g2-lc-pll needs the 50 MHz
  reference. Not chosen.
- **Fork a separate 50 MHz lock detector in sg13g2-lc-pll.** Violates the
  design-once reuse rule and leaves two blocks to maintain. Not chosen.
- **Add an output inverter to make `LOCK` active-high.** Valid, but invalidates
  the measured output-stage records and costs delay and current for no
  spec-driven benefit (see Decision 4). Not chosen now; remains available via a
  superseding record.
- **Relax the 2.5 ns window floor to fit 50 MHz.** Rejected outright: agents do
  not relax the ratified spec, and the floor passes (>= 2.70 ns) so there is no
  reason to.
- **A per-frequency band (a different % at each `f_ref`).** More precise but
  gives the rework no single pass/fail and a consumer a table to carry. Not
  chosen; one band over the whole range is simpler. (The existing
  single-corner span does not make the band safe over PVT, see Decision 3. A per-`f_ref` band is the fallback named there if the single
  band proves unreachable.)

## Consequences

- #302 reworks `lock_detector` to land both trips inside the Decision 3 band
  over PVT at **both** 50 MHz (45 corners) **and** the existing 3.5 to 24.4 MHz
  range (10/21 outside on RECORD-011's unpinned resistor model). A topology change and
  a superseding record are likely (Decision 3). #303 benches it. Neither is
  started by this record.
- `spec/target-spec.md` and `spec/porting-plan.md` f_ref row 2 and row 16 are
  amended as this record directs; every edit cites DR-015. The row 16 measured
  figure (12 to 37 % over 3.5 to 24.4 MHz) is left as the measurement it is,
  next to the new band.
- Gate G5 of 2AMLogic/sg13g2-lc-pll can close only after this record is
  ratified (EE key, market key, then operator) and #302/#303 land. Until then
  nothing here counts as ratified.
- The whole PLL stays at 3.5 to 24.4 MHz (Decision 1). Reaching a higher
  whole-PLL `f_ref`, including the common 25 MHz reference value (the PLL tops
  out 2.4 % below it, predating this record, DR-005), needs a row 1 or row 3
  change under its own record; the operator ruling on #296 should cover it.
- DR-005 is not edited to point forward to this record while both are
  `proposed`; add an "amended by DR-015" line at ratification so a reader of
  DR-005 alone does not take 24.4 MHz as the lock-detector limit.
- The 50 MHz figures come from the consumer's archived simulations. #303
  supplies the reworked detector's evidence on the declared PDK pins.
- Bad consequence: the band is wide (a factor of about 2 on each trip), which
  is what the topology gives (DR-006), so a consumer still cannot treat the
  trips as a precise phase-error number.
