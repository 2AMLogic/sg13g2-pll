# DR-015: set a 50 MHz `f_ref` rework target for `lock_detector`, set the trip band, and state LOCK polarity (active-low)

- **Status**: proposed
- **Date**: 2026-11-06
- **Decided by**: Builder agent, issue #301 (operator ruling r7-q30 on #296,
  option 2). Not ratified: ratification needs the EE key, the market key, then
  the operator, tracked on #296. Agents do not mark this record ratified.
  **Ratification scope**: Decisions 1 (rework objective) and 4 (polarity
  contract) can be ratified independently. Decision 2 (DR-006 span retirement)
  is deferred alongside Decision 3 (numeric trip band) until consumer
  phase-error and jitter budgets are supplied. Both require explicit
  ratification on #296, informed by the #302 rework and #303 evidence.
- **Related**: #296 (parent, operator ruling), #301 (this issue), #302
  (`lock_detector` rework, graded against the band below), #303 (full-PVT
  50 MHz bench), DR-005 (amended here), DR-006
  `lock-detector-fref-dependent-threshold` (restated here), [Gate G5 of sg13g2-lc-pll](https://github.com/2AMLogic/sg13g2-lc-pll/blob/63d34ac3ae4440eb199946715352ffb24f88701e/spec/target-spec.md#L245)
- **Consumes**: `spec/target-spec.md` row 16;
  `sim/sg13cmos5l-lock-detector-window/records/RECORD-001-window-hysteresis-chatter.md`
  (line 268, in-window `LOCK` rail is `lo`; that record is the pre-fix block
  that chattered, so it is the weakest citation); the current-topology polarity
  evidence `sim/sg13cmos5l-lock-detector-window/corners/ladder_hystfix.csv`
  (`in_window_lock_rail` = `lo` at 21/21; the body-fixed `ladder_bodyfix_batch.csv`, RECORD-011, also reports `lo` at 21/21) and
  `sim/sg13g2-lock-detector-window/records/RECORD-002-resized-window-hysteresis-chatter-batch-rerun.md`
  (resized rerun, `lo` in all 21 samples); DR-006's measured 3.5 / 24.4 MHz table (from
  RECORD-003, `mos_tt`/`res_typ`/27 C only)

---

## Context

DR-005 proposes a 3.5 to 24.4 MHz reference range (target-spec R-0).
DR-006 accepts the detector's reference-dependent threshold over that
range. At its two endpoints, the largest in-lock widths sampled on
RECORD-003's nominal SG13CMOS5L ladder at 27 °C were 11.7–24.4 % of `T_ref` for assertion and 18.7–36.6 % for
de-assertion (target-spec row 16).

Two things changed (#296):

1. **sg13g2-lc-pll targets a 50 MHz reference.** Its Gate G5 cites this
   block's 3.5 to 24.4 MHz range. `REUSE.md` says a block is designed once, so
   the 50 MHz target is set here rather than forking a second lock
   detector.
2. **The consumer simulated the SG13G2 detector at 50 MHz** (#296). Its
   pre-layout bench held `VWIN` at several voltages and estimated the trip
   from the zero of the cycle-averaged current. Every trip figure from that
   bench below is therefore an **interpolated current-balance estimate**, not
   a graded `LOCK` transition. The phase sweep ran from
   −10 to +10 ns (±`T_ref`/2) with 0.5 to 2 ns spacing. At nominal it
   estimated assertion at +7.63 and −7.81 ns (38 to 39 % of `T_ref`) and
   de-assertion at +9.98 ns (49.9 %). The negative sweep ended before it
   bracketed de-assertion. Two nominal closed-loop spot checks complemented
   the quasi-static estimates. The minimum rising-edge delay-window time
   (`twin rise`, the column the floor is graded on) was 3.98 ns across the 45
   nominal-supply corners and 3.65 ns across the 18 supply-endpoint corners
   (FAST, −40 °C, 3.63 V), against the 2.5 ns floor. The 2.70 ns minimum in the
   same tables is the falling-edge delay (SLOW, 27 °C, 2.97 V, where the
   rising delay is 7.16 ns) and is not the floor's quantity.
   [Method and simulation records](https://github.com/2AMLogic/sg13g2-lc-pll/tree/63d34ac3ae4440eb199946715352ffb24f88701e/sim/lock-detector).

Terms used below, to avoid the active-low ambiguity: **assert** = the block
declares lock (phase error falls inside the threshold); **de-assert** = the
block declares lock lost. Thresholds are phase-error magnitudes in % of
`T_ref`.

## Decision

### 1. `lock_detector` `f_ref` range: 3.5 and 24.4 MHz characterized, 3.5 to 50 MHz a rework target

DR-005's `f_ref` range for the **`lock_detector` block only** (a reused block,
consumer 2AMLogic/sg13g2-lc-pll) gets a **rework target of 3.5 to 50 MHz**.
The consumer's 50 MHz quasi-static sweep ended at +10 ns without bracketing
de-assertion in 24 of 45 corners at 3.3 V and 9 of 18 supply-endpoint
corners. On the negative side the corresponding counts were 25 of 45 and
9 of 18. Behavior outside the swept interval is unmeasured.
The PFD latches the leading edge until the other input arrives and the
common reset fires (`design/netlist/pfd.spice`), so an UP or DN pulse can
exceed half a period. The 3.3 V positive-side assert crossings that were
bracketed (current-balance estimates, 43 of 45 corners, each sign) spanned
27.7 to 49.6 % of `T_ref`. The 24.9 %
minimum came from the supply-endpoint grid. [3.3 V grid][grid1] and
[supply-endpoint grid][grid2].

The SG13CMOS5L ladder stops at 24.4 MHz and uses a different sizing from
the consumer (Decision 3a). The detector is characterized only at its two
endpoints, 3.5 and 24.4 MHz: both SG13CMOS5L trip ladders contain exactly
those two reference frequencies and drive the reference-leading sign only.
RECORD-011 establishes a low in-window rail in 21/21 samples and a delay
table that clears 2.5 ns in 102/102; its two trip brackets pass in 7 of 19
real-DUT samples. The opposite-sign trip response and the paired
static-offset margin remain open, and nothing is characterized between the
endpoints. The 3.5 to 50 MHz range stays the rework objective, pending #302
and #303. To establish 50 MHz support, #303 must
bracket both trips for each sign of phase error at each required corner
on each flavor, including its supply endpoints. Sweep in both directions
and observe settled `LOCK` transitions. If needed, extend the leading
or lagging edge displacement toward a full period, tracking the PFD edge
pair and actual UP/DN pulse width through phase wrap. Report the last
tested width and mark any missing crossing ungraded. Refine each bracket
to at most 1 % of `T_ref` (0.2 ns at 50 MHz), and further if it straddles
a grading limit.

For the whole PLL, row 2 retains DR-005's **3.5 to 24.4 MHz corner union**.
The measured open-loop VCO minimum comes from the slow bundle and the
maximum from the fast bundle. With N = 64 to 127, the common tuning
envelope of the measured bundles is **4.317 to 17.403 MHz** (548.2/127
to 1113.8/64 MHz, DR-014 and target-spec R-13). This arithmetic gives a
necessary tuning condition. Closed-loop acquisition and divider timing
require verification at the selected frequency, divider ratio and corner.

[grid1]: https://github.com/2AMLogic/sg13g2-lc-pll/blob/63d34ac3ae4440eb199946715352ffb24f88701e/sim/lock-detector/records/20261103-013402-7fb70bf-dirty-grid1.md
[grid2]: https://github.com/2AMLogic/sg13g2-lc-pll/blob/63d34ac3ae4440eb199946715352ffb24f88701e/sim/lock-detector/records/20261103-015150-7fb70bf-dirty-grid2.md

Rows 1 and 3 impose `N × f_ref ≤ 1562.0 MHz` with `N ≥ 64`, giving a
whole-PLL ceiling of 1562.0/64 = 24.40625 MHz from the stated values.
The pinned fast-bundle VCO table ends at 1561.972 MHz (band `11`,
`VCTRL` = 2.7 V). A 25 MHz reference at N = 64 needs 1600 MHz, about 38 MHz
above that last sample, so 25 MHz lies outside the documented tuning
envelope. Whether the VCO reaches 1600 MHz above `VCTRL` = 2.7 V is open.
A 50 MHz reference would require at least 3.2 GHz. Reaching a higher whole-PLL `f_ref`
would need a change to row 1 (faster VCO band) or row 3 (smaller N), which is
its own decision record and is not made here.

### 2. Proposed retirement of the DR-006 trip span and retention of reference-period scaling

On 2026-12-18, @rjwalters authorized Decision 2 to retire ratified DR-006's
consumer-facing 12–37 % span and specified a single band in fractions of
the reference period across the 3.5–50 MHz rework range. The nanosecond
values in Decision 3 are conversions at individual frequencies.
[Operator ruling, round `decide-20261218T201909Z`, question `r3-f8`](https://github.com/2AMLogic/sg13g2-pll/pull/304#issuecomment-7855099179).

**Status of this decision: deferred alongside Decision 3.** The consumer,
2AMLogic/sg13g2-lc-pll, must publish the maximum tolerable REF-to-feedback
phase-error magnitude while qualified ready is high, including its jitter
allowance, and the allowable acquisition error and jitter. Specify the
bounds across the proposed frequency range in ns or fractions of `T_ref`
and identify the jitter metric. The consumer's lock-time settling criterion
and integrated output RMS jitter target give no such ready-high bound.
[Consumer target spec, rows 8 and 10](https://github.com/2AMLogic/sg13g2-lc-pll/blob/7a43783a5cd212952820b74923f77c9aad0a4479/spec/target-spec.md#L87-L89).
Under the operator's 2026-12-19 scoped cycle grant, both decisions stay open
pending those inputs. [Operator ruling, round `decide-20261219T142700Z`,
question `d19-f27`](https://github.com/2AMLogic/sg13g2-pll/pull/304#issuecomment-7869352264).

DR-006 accepts the detector's reference dependence over 3.5 to 24.4 MHz.
DR-015 proposes extending that disclosure to the rework target. The span
summarizes only the nominal last-in-lock widths of RECORD-003's two
ladders at the two endpoints (3.5 and 24.4 MHz, `mos_tt`/`res_typ`/27 °C):
11.7–24.4 % for assertion and 18.7–36.6 % for de-assertion. It is not a
measured bound between the endpoints or over PVT, and the PVT ladders
exceed it (Decision 3). DR-006's ratified consumer-facing disclosure
remains in force while Decision 2 is deferred. Its proposed addendum takes
effect only when the consumer budgets and measured trip results support a
replacement contract and Decisions 2 and 3 are explicitly ratified on #296.
The measured misses remain open. Evaluate the consumer's budget against the
worst-case release trip (the provisional 37 % ceiling is 105.71 ns at
3.5 MHz) and acquisition trip, including jitter, before retirement.
[Market review on #304](https://github.com/2AMLogic/sg13g2-pll/pull/304#issuecomment-7857150170).

Decision 3 supplies provisional pass/fail limits for the #302/#303 rework
and bench. These targets can guide the rework while ratification is deferred.

**Decision 2 and Decision 3 are in tension** (see the Decision 3 feasibility
note): the DR-006 topology is re-accepted as a disclosure of its `f_ref`
dependence, **not** as a claim that it can land in the Decision 3 band. If the
band proves unreachable with the accepted `XRPU`/`XMPD` integrator, meeting it
needs a different threshold mechanism (what the band physically requires is
stated in Decision 3) and a superseding record is owed. DR-006's
reference-gated alternative is **not** that mechanism: it gives a fixed-time,
`T_ref`-independent threshold (Decision 3).

sky130-pll DR-007 proposes an active-high flag with asynchronous reset,
one feedback edge per reference cycle and an independent clock-loss watchdog
inside the detector. Its nominal acquisition and release windows are 2.5 and
6.0 ns. Its proposed hardware bands are 1.5–4.0 and 4.5–10.0 ns, with the
acquisition window required to cover locked static offset plus feedback jitter.
That design grades absolute-time windows on a digital phase and frequency
detector. Here the PFD-driven analog integrator charges over each reference
period. Decision 3 grades the resulting flag trips as fractions of that period
and requires a paired offset measurement. The consumer must supply its jitter
and phase-error budget before the numeric edges can be ratified. Decision 4
assigns clock presence to the wrapper. GF180 uses the flag trip to assess the
integrator and selects delay trim to reduce window spread.
[sky130-pll DR-007](https://github.com/2AMLogic/sky130-pll/blob/0fc541bd5a0455ff3db9e08406bbf848a8613946/spec/decision-records/DR-007-lock-detector-provisional-contract.md),
[gf180-pll DR-013](https://github.com/2AMLogic/gf180-pll/blob/70d78eeb287550b6b44301523e3a22bbd0fe7765/spec/decision-records/DR-013-lock-detector-t2-reach-and-window-spread.md)
and [gf180-pll DR-014](https://github.com/2AMLogic/gf180-pll/blob/6c7d885a/spec/decision-records/DR-014-lock-detector-window-trim-mechanism.md).

### 3. Numeric trip band, % of `T_ref`, for 3.5 to 50 MHz, all PVT corners (a target)

**Status of this decision: open alongside Decision 2, pending the
consumer's phase-error and jitter budgets, the #302 rework and #303
evidence.** The numeric band remains a proposed rework target. Decisions 1
(50 MHz rework objective) and 4 (polarity contract) can be ratified
independently of the deferred decisions.
No trip limit binds until the evidence gates below are met: both committed
benches re-run on declared model revisions (Decision 3a), actual `LOCK`
transitions graded on both sweep directions and both signs, and the paired
assertion-trip/offset mismatch distribution reported (T1 item 6).
T1 item 5 (corner coverage) remains open on both flavors. Include interior
reference frequencies as well as the endpoints of the claimed range. Report
the frequencies and PVT combinations covered by settled flag sweeps and
identify gaps before claiming continuous coverage. The historical and
body-fixed SG13CMOS5L ladders both miss the proposed band
below 25 MHz. At 50 MHz even the consumer's nominal positive-side
estimates of 38 % and 49.9 % exceed the proposed 25 % and 37 % ceilings.

For #303, record three observables on each flavor at each operating point.

1. Measure **bare rising delay** (`t_bare`) across the isolated `delaywin_hv`,
   from the rising half-supply crossing at `IN` to the corresponding rising
   crossing at `OUT`, with its own timing capacitor.
2. Measure **loaded rising delay** (`t_loaded`) between the same crossings at
   `ERR` and `ERRD` on `XDW` inside the complete `lock_detector`. Drive it
   through the PFD and XOR with a pulse wide enough for both crossings.
   Keep the `XNW` load connected. Report both readings of `twin_r` and their
   difference at matched PVT.
3. Measure **flag trips** with the integrator free to settle. For each sign of
   REF-to-feedback phase error, start unlocked and sweep its magnitude inward
   until settled `LOCK` goes low (assertion, `a`). Start locked and sweep
   outward until settled `LOCK` goes high (release, `d`). Use the displacement
   between paired PFD input edges for each trip bracket. Record both brackets
   in ns and as fractions of the same `T_ref`.

| Measurement | Requirement at the same operating point |
|---|---|
| Comparator delay floor | Both `t_bare ≥ 2.5 ns` and `t_loaded ≥ 2.5 ns` |
| Static-offset margin (Stat, row 16, R-2) | On each mismatch draw, each sign’s settled assertion trip must cover twice that draw’s worst absolute locked-loop static phase offset, in ns |
| Assertion phase error | `0.11 ≤ a / T_ref ≤ 0.25` (proposed) |
| De-assertion phase error | `0.18 ≤ d / T_ref ≤ 0.37` (proposed) |
| Hysteresis | Each sign's `d − a ≥ max(0.25 × t_bare, 0.25 × t_loaded, 0.0275 × T_ref)` |
| Chatter | The settled flag stays on the expected rail at constant phase error near each trip |

The 2.5 ns floor protects the comparator window. The offset margin tests
whether the detector can **acquire** at the locked loop's residual error.
`WIDE` can pulse and `XMPD` can conduct while `LOCK` stays low. At 3.5 MHz
nominal the historical discharged-start ladder still indicates lock at
33.3 ns with a 6.67 ns comparator delay. At the GF180 slow corner the bare and
loaded delays were 1.956 and 1.965 ns, while the flag trip lay between 2.0
and 2.1 ns. The reported excess of up to 7 % includes the integrator response.
Likewise, the SG13G2 [50 MHz grid][grid1] gives 5.20 ns loaded delay and a
7.63 ns nominal positive assertion *estimate* from current balance. Only a
settled flag transition grades the trip.

The proposed period-based separation uses 25 % of the smallest proposed
assertion window, `0.25 × 0.11 T_ref = 0.0275 T_ref`. This preserves the
delay-based minimum and gives an explicit minimum separation even at low
reference frequency. At 3.5 MHz it requires 7.86 ns, where 25 % of a 6.67 ns
delay alone would require 1.67 ns. At 50 MHz the period term is 0.55 ns and
a 2.5 ns delay requires 0.625 ns. This additional fractional limit is a
rework target subject to the same evidence and ratification as the trip bands.

**Proposed phase-error limits in ns**, rounded from the fractions above.
For each frequency, flavor, sign and corner, #303 must report the two trip
brackets, their grades, the separation `d − a` in ns and the settled flag
near each trip. Report the smallest observed separation and its operating
point. Use the lower edge of the assertion bracket for offset margin and
the lower release edge minus the upper assertion edge for minimum separation.
Refine a bracket that straddles a grading limit or report the result unresolved.

| Reference | Assertion | De-assertion |
|---|---|---|
| 3.5 MHz | 31.43–71.43 ns | 51.43–105.71 ns |
| 24.4 MHz | 4.51–10.25 ns | 7.38–15.16 ns |
| 50 MHz | 2.20–5.00 ns | 3.60–7.40 ns |

**Evidence for the proposed band**

The proposed edges round outward from the largest widths that still
indicated lock in RECORD-003 at `mos_tt`/`res_typ`/27 °C. Those sampled
endpoints were 11.7–24.4 % of `T_ref` for assertion and 18.7–36.6 % for
release across 3.5 and 24.4 MHz. The actual transition can occur between
steps. At nominal 24.4 MHz, for example, the body-fixed assertion bracket
is **24.41–28.47 %** and the release bracket is **36.61–40.68 %**. Each
straddles its proposed ceiling.

For each reference-leading ladder, bracket assertion from the last `IN`
to the next `OUT` width for the discharged start, and release the same way
for the charged start. A pair passes the two trip limits when both brackets
are wholly inside their respective bands. It misses when either bracket
is wholly outside. All other pairs are unresolved. Each ladder has 19
real-DUT operating points and two ±20 % ideal-capacitor controls.

| SG13CMOS5L raw ladder, 3.5–24.4 MHz | Real DUT pass | Real DUT miss | Real DUT unresolved | Ideal-capacitor controls |
|---|---:|---:|---:|---|
| [RECORD-011, body-fixed][raw-bodyfix] | 7 | 6 | 6 | 2 pass |
| [RECORD-003, historical][raw-hystfix] | 7 | 5 | 7 | 2 pass |

[raw-bodyfix]: ../../sim/sg13cmos5l-lock-detector-window/corners/ladder_raw_bodyfix_batch.csv
[raw-hystfix]: ../../sim/sg13cmos5l-lock-detector-window/corners/ladder_raw_hystfix.csv

- In the historical ladder the last in-lock widths span 6.1–46.0 % for
  assertion and 12.3–58.3 % for release. At 24.4 MHz, `mos_ss/res_bcs`
  and `mos_tt/res_bcs` at 125 °C still indicate lock on the charged start
  at 57.5 % and 58.3 %, respectively, both above the 37 % release ceiling.
- On the current SG13CMOS5L netlist (`rhigh` body on VSS), RECORD-011's
  last in-lock widths span 7.17–45.98 % for assertion and 12.30–58.26 %
  for release. Comparing just those endpoints with the bands puts 10/19
  real points outside on RECORD-011 and 9/19 on RECORD-003. The table
  grades the full brackets.
  RECORD-011 inferred SG13CMOS5L PDK
  `f7bca326` from nominal resistor extraction. The `cornerRES.lib` card
  differs from the `sim/README.md` pin (`607e18d4`). At 3.5 MHz nominal,
  the pinned RECORD-006 body-fixed run gives 2.267 MΩ and a last in-lock
  release sample at 18.7 % of `T_ref`. RECORD-011 gives 2.070 MΩ and
  23.3 % for the same
  DUT and corner. A full ladder of the body-fixed DUT on the pinned model
  is still needed to grade its trip band over PVT.
- RECORD-003 scored the discharged-start flag steady at all 21 samples
  of its synthetic, reference-leading deep-error test at 20× comparator
  delay. At nominal 24.4 MHz the bench requests a 133.36 ns phase width
  every 40.98 ns. At 10×, the historical 3.5 MHz `mos_tt/res_bcs`/125 °C,
  3.3 V discharged-start sample is `TOG` (−0.093 to 3.300 V). That
  observation window leaves eventual settling unresolved. #303 must
  extend the transient at that point and check whether successive settled
  cycles hold a rail. RECORD-011, the body-fixed netlist this band governs,
  has a second such sample, inside the proposed 11–25 % assertion band: at
  3.5 MHz `mos_tt/res_bcs`/27 °C/3.3 V the discharged start at 7× the
  comparator delay (46.68 ns, 16.3 % of `T_ref`) is `TOG` with `LOCK`
  spanning −0.046 to 3.109 V
  ([raw ladder][raw-bodyfix], `ladder_raw_bodyfix_batch.csv`). The
  settling check extends to this sample too. The 21/21 steady count
  above is a deep-error probe at 20× the delay and says nothing about
  behavior near the trips. On each flavor, test chatter near both trips with
  realizable PFD-generated UP/DN pulses for both signs of phase error.
  [Raw flag measurements][raw-hystfix] and [pulse generator](../../sim/tools/gen_lock_ladder.py).
- The 50 MHz consumer grids pair the resistor and MIM corner by name.
  Opposite combinations such as `res_wcs` with `cap_bcs` remain untested.
  The two ideal-capacitor controls in the local ladder do not cover a
  capacitor process axis. Report untested combinations on each flavor.

- Grade the delay floors and settled flag behavior on the pinned PVT grid
  (#303, T1 item 5). The offset margin has a separate statistical gate
  (R-2, T1 item 6). For each flavor, run local-mismatch Monte Carlo at
  each claimed locked operating point (frequency, divider ratio, band and
  PVT). Use the same device realization for both signs’ flag trips, both
  comparator delays and the locked-loop static offset. To compute the margin
  in ns, take the smaller of the signs’ lower assertion-bracket edges
  (magnitudes) and subtract twice that draw’s worst absolute static offset.
  A nonnegative lower bound passes. A draw fails if either sign’s upper
  assertion-bracket edge falls below twice that absolute offset.
  Refine a bracket that straddles the limit or mark it unresolved. Report
  the paired margin distribution, passing draws out of total draws, misses,
  unresolved brackets and failures to lock. A draw that never locks has
  no measured static offset and cannot count as a pass. The required
  population yield remains open for ratification. The archived ladders
  omit these paired measurements.

The **37 % release ceiling is provisional**. It rounds the nominal
36.6 % result outward. The 2.6 ns between the 7.4 ns target and the
10 ns sweep endpoint at 50 MHz is a property of the bench. Before
ratification of Decisions 2 and 3, the consumer must specify the maximum
phase error it can tolerate while qualified ready is high, including at
3.5 MHz where 37 % is 105.71 ns. The consumer must also specify the error it
can accept on acquisition and the jitter allowance at both trips. Use those budgets and the
pinned per-flavor data to derive the final edges. Until then the percentages
grade rework against the proposal.
A selectable absolute window on a commercial part supplies no equivalent
all-corner fractional bound.

**Feasibility is not shown, and looks unlikely for the accepted topology.**
Nothing was simulated for this record. A derivation (not a measurement) from
DR-006's relation `a ≈ t_win + k × T_ref` uses the loaded comparator
delay for `t_win` and a dimensionless integrator coefficient `k` (about
8 to 9 % nominal).

For a fixed `t_win` and `k` at one PVT point, the 3.5 MHz assertion
floor requires `k ≥ 0.11 − t_win / 285.7 ns`. The 50 MHz assertion
ceiling requires `k ≤ 0.25 − t_win / 20 ns`. These bounds overlap only
for `t_win` up to about 3.01 ns. At the 2.5 ns floor they allow `k`
from about 10.1 to 12.5 %. The historical bare-chain measurements span
3.688 to 11.24 ns (about 3×), and the historical ladder's `R` spans
1.351 to 3.297 MΩ. Using its bare delay as a proxy for the loaded delay
and the last in-lock assertion sample gives an estimated
`k = (tau_assert − t_bare) / T_ref` of about 3 to 23 % across the ladder.

At the 2.5 ns floor that historical spread extends past both ends of the
10.1–12.5 % interval. Together with the measured delay spread, this makes
a topology change and a superseding record likely for #302.

- **A threshold that stays proportional to `T_ref` with a PVT-stable ratio.**
  Today `k` is `(VDD - V_trip) / (R(rhigh) x I_sat(XMPD))`, a ratio of
  unmatched devices. `k` would instead be set by matched or mirrored currents
  (pull-up and pull-down mirrored from one bias, or a pull-up built from the
  same device type as `XMPD`).
- **A delay window small against 25 % of `T_ref` at 50 MHz.** The fixed-delay,
  fixed-ratio model requires `t_win` at most about 3.01 ns. Today's SG13G2 nominal `twin` is 5.20 ns rise (sg13g2-lc-pll
  nominal record), which exceeds the 5 ns assert ceiling on its own, so the
  window-delay element needs work under any integrator.
- **Control of delay spread.** Options for #302 include a bias-tracked or
  reference-derived delay and a fixed process trim set at production test.
  GF180 DR-014 projects about 1.55× spread against its 1.65× target
  from measured within-bundle variation and trim quantization. The same
  trim principle would require a trim input here. Each SG13 sizing needs
  its own evidence for code range, step size and residual voltage and
  temperature variation. Trimming the delay alone leaves the integrator
  ratio `k` to be checked.

**DR-006's reference-gated integrator is not the remedy and is not reopened by
this band.** It delivers a fixed charge per reference period, so
`tau = t_win + Q0 / I_sat`: a fixed time, independent of `f_ref` (DR-006's
"`T_ref`-independent by construction"). As a fraction of `T_ref` that spans
50 / 3.5 = 14.3x over 3.5 to 50 MHz, against the 25 / 11 = 2.27x the assert band
allows; no single design point lands in it. It could serve only with a
per-`f_ref` band or an absolute-time band, which changes the band's form rather
than meeting it, and would need its own record.

The 11 % and 18 % lower edges and the 25 % assert ceiling preserve the
historical nominal sampled endpoints as a design objective. At a corner with a
de-assert/assert ratio of 2, as estimated from the last in-lock widths
for 11 of the 21 RECORD-011 samples, the
37 % ceiling also limits assert to 18.5 % for that ratio.

The [SG13CMOS5L real-divider PVT run](../../sim/sg13cmos5l-closed-loop-real-divider/corners/pvt1/pvt_units.csv)
records lock at 9.375 MHz, N = 64, band `00`, `mos_tt`/27 °C/3.6 V.
Its final-20-cycle mean phase fraction of 0.01945034 corresponds to
2.075 ns. Even this mean requires an **assertion trip of at least
4.15 ns at that point**. R-2 requires both signs’ assertion trips and the
worst absolute offset on each mismatch draw. This corner run contains
no paired trip or 50 MHz offset.

As a feasibility check, *if* a 50 MHz consumer also required 4.15 ns,
the intersection with its 2.20–5.00 ns assertion band would be
4.15–5.00 ns. For example, `t_win = 2.5 ns` and `k = 0.11` give
`a = 4.70 ns` at 50 MHz, 14.23 ns at 9.375 MHz and 33.93 ns at
3.5 MHz. All three fall in the fractional assertion band. The 3.01 ns
ceiling applies to the delay. The assertion trip includes both the delay and
the integrated charge term, so these constraints admit a fixed delay at one
modeled PVT point. The delay and integrator-ratio spreads motivate #302's
topology work. Pinned per-flavor data on both trips and paired offsets must decide
whether a candidate meets the full contract.

For comparison, R-2's 8.204 % at 20 MHz / band `11` would require
an 8.204 ns assertion trip under the same 2× rule if it governed. That
loop missed its lock criterion.

The alternative is to re-derive a band (or a per-`f_ref` band) from the corner
data with stated physical justification. **Until Decision 3 is itself ratified**
(after the consumer budgets and rework evidence, alongside Decision 2), the
band is a provisional target. DR-006's ratified disclosure remains in force.
**Once Decision 3 is ratified** the band is a ratified value, and any later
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
(`c55bcfa4…`) matches the SG13G2 file here. Both grids identify their
source as `7fb70bf-dirty` and give cell and generator hashes, but omit
the PDK revision. The [original report](https://github.com/2AMLogic/sg13g2-pll/issues/296)
names IHP-Open-PDK v0.3.0. For each #303 run, record the DUT revision,
the exact PDK commit and the model cards loaded for that flavor. The body-fixed SG13CMOS5L full grid
(RECORD-011) also used a resistor card (`cornerRES.lib`) that differs from the
`sim/README.md` pin. **Before any trip limit binds,** both committed
benches (the SG13CMOS5L ladder and the consumer's 50 MHz bench) must be
re-run on declared, pinned model revisions, and the results graded against
Decision 3 on those revisions. Until then the pass/miss counts here are
evidence about unpinned models only.

The assertion-trip margin over twice the worst static phase offset remains
open for both flavors (target-spec R-2).

### 4. LOCK polarity contract: active-low, as netlisted

With valid clocks, the settled **active-low** `LOCK` pin goes low on
acquisition at the inward assertion trip. It can stay low between the
assertion and release trips as error grows. It returns to VDD on release at
the outward trip. At nominal 3.5 MHz and the same 46.68 ns phase error,
the [body-fixed ladder][raw-bodyfix] reads `OUT` from a discharged start
and `IN` from a charged start. The cell keeps its netlisted pin name and
polarity. An idle cell can also drive `LOCK` low.

Why:

- It is the behaviour every existing record measured. For the current topology,
  `ladder_hystfix.csv` has the in-window `LOCK` rail `lo` in all 21 samples.
  For resized SG13G2, RECORD-002's `ladder_resized_rerun236.csv` reproduces
  the low rail in 21/21 samples. The 36/36 figure in the superseded
  RECORD-001 is the historical pre-resize comparison. At zero error `WIDE` stays low,
  `XMPD` is off and `XRPU` charges `VWIN` until the inverting Schmitt drives
  `LOCK` low. At nonzero error the duty cycle matters. For example, at 3.5 MHz nominal, RECORD-003's ladder is
  still in lock at a 33.3 ns error (5.00 × the 6.67 ns delay), where
  `WIDE` is already out of window. `XMPD` can therefore pulse while the
  loop is locked. Charge balance on `VWIN` keeps it above the Schmitt
  release threshold as long as the pulse width stays below the de-assert
  trip, so the inverting `schmitt_hv` keeps `LOCK` low. `LOCK` low means
  "inside the de-assert threshold", not "zero phase error". The cell has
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
  must export the signal as `LOCK_N`/`LOCKB` or invert it for a high-true
  product pin. Idle false lock is a property of this cell, not only of its
  consumer: with UP and DN idle `LOCK` reads low (locked). Owner and gates:
  (1) the cell's pin documentation, delivered by #302, states that `LOCK`
  is meaningful only while both clocks are present and that the cell has no
  presence or reset input; #302 is not complete without that text.
  (2) The consumer wrapper owns independent reference- and feedback-clock
  presence detection and must discard prior acquisition at startup, on clock
  loss, on phase release and on sustained loss of one-to-one edge pairing.
  To close **row 16**, the consumer must document its clock-loss timeout,
  its maximum response time from settled raw `LOCK` high to ready low,
  its maximum response time from the first unmatched rising edge to ready low
  under sustained mismatch, its fresh acquisition criterion and its qualification
  interval.
  Throughout fresh acquisition, pair every REF rising edge with exactly one
  feedback rising edge, in order, using every edge of both clocks once.
  An unmatched edge on either clock invalidates the interval. Complete a full
  new interval of consecutive one-to-one pairs inside the measured inward
  assertion trip before asserting ready. Trace both clocks, mark each pair
  and its phase error and identify any unmatched edge. Trace raw `LOCK`,
  the acquisition qualifier and ready alongside them.

  - **Startup.** Check that ready stays inactive with neither clock and with
    each clock alone. For the precharge test, hold both clocks idle until
    raw `LOCK` is low. Start both clocks at equal frequency with a fixed
    phase error strictly between that sign’s assertion and release trips. Use 46.68 ns for the archived
    nominal 3.5 MHz case above. For a different DUT or corner, choose an
    error between its own settled trip brackets. Hold this error longer than
    the qualification interval. Ready must stay inactive even with fresh
    edges on both clocks and raw `LOCK` continuously low.
  - **Acquisition.** Move the paired edges inside the measured assertion
    trip and hold them there. Demonstrate that the wrapper qualifies fresh
    acquisition and asserts ready with settled `LOCK` low. The measured edge
    errors provide an independent check on when acquisition became possible.
  - **Aligned 2:1 and 1:2 clocks after idle precharge.** In each of two runs, hold
    both clocks idle until raw `LOCK` is low. Start REF at 20 MHz and feedback
    at 10 MHz in the first run and swap the rates in the second. Align every
    rising edge of the slower clock with a rising edge of the faster clock.
    Hold each ratio longer than the qualification interval. Each intervening
    edge on the faster clock is unmatched, and ready must stay low throughout.
    Restore 1:1 clocks with phase error inside the measured assertion trip.
    Verify that ready stays low for a full fresh qualification interval after
    restoration and then asserts with settled `LOCK` low.
  - **Sustained clock mismatch after acquisition.** In two separate runs, start
    with qualified 1:1 clocks and ready high. Keep both clocks running and
    transition to the same aligned 20/10 MHz and 10/20 MHz REF/feedback
    pairs used in the idle-precharge tests. Hold each ratio past the documented
    mismatch deadline and longer than the qualification interval. Mark the first
    unmatched rising edge on either clock and the ready falling edge in each
    trace. For each ratio, report the elapsed time in ns. Both times must
    be at or below the consumer’s published worst-case deadline from that
    first edge. The deadline and measured latencies remain open for Gate G5.
    Exercise both transitions at the wrapper with raw `LOCK`
    held low through the mismatch to verify that the bound applies independently
    of raw phase release. Ready must stay low throughout the rest of the mismatch.
    Restore 1:1 clocks inside the measured assertion trip. Verify that ready
    stays low for a full fresh qualification interval and then reasserts with
    settled `LOCK` low.
  - **Phase loss with both clocks running.** Start with qualified ready high.
    Keep REF and feedback running throughout. Move the paired-edge error
    beyond the measured outward release bracket for that sign. Hold that
    error while raw `LOCK` settles high and for the documented response
    time thereafter. Ready must be low by that deadline. Return to the
    between-trip error and hold it longer than the qualification interval.
    Ready must stay low until the edges again satisfy the fresh acquisition
    criterion inside the assertion trip. Verify that ready then reasserts with settled
    `LOCK` low. For the nominal 3.5 MHz [RECORD-011 ladder][raw-bodyfix],
    use 20.00 ns to acquire, 93.35 ns to release (beyond the first
    charged-start OUT at 80.02 ns), 46.68 ns for the between-trip hold,
    and 20.00 ns to reacquire.
  - **Clock loss and restart.** Starting ready, stop REF alone, feedback
    alone and both in separate runs. Ready must drop within the documented
    timeout and stay inactive throughout each outage. Restart each run at
    the between-trip error, then move inside the assertion trip. Apply the
    same negative and positive checks as at startup. Include a both-clocks-idle
    interval long enough to precharge the cell and show raw `LOCK` low before
    restarting. A ready pulse before fresh acquisition fails row 16.

  (3) Gate G5 of sg13g2-lc-pll also needs this wrapper qualification.
  A missing-clock detector inside the
  `lock_detector` contract, as in sky130-pll DR-007, is the alternative
  if the ratifiers prefer; it would be a superseding record.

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
  not relax the ratified spec, and the floor passes (rising-edge minimum >= 3.65 ns) so there is no
  reason to.
- **A per-frequency band (a different % at each `f_ref`).** More precise but
  gives the rework no single pass/fail and a consumer a table to carry. Not
  chosen; one band over the whole range is simpler. (The existing
  single-corner span does not make the band safe over PVT, see Decision 3. A per-`f_ref` band is the fallback named there if the single
  band proves unreachable.)

## Consequences

- #302 reworks `lock_detector` to land both trips inside the Decision 3 band
  over PVT at **both** 50 MHz (including supply endpoints) **and** the
  existing 3.5 to 24.4 MHz range. The RECORD-011 trip brackets on the
  unpinned resistor model give 7 passes, 6 misses and 6 unresolved
  real-DUT points (Decision 3). A topology change and
  a superseding record are likely (Decision 3). #303 benches it. Neither is
  started by this record.
- `spec/target-spec.md` and `spec/porting-plan.md` f_ref row 2 and row 16 are
  amended as this record directs. Row 16 reports the historical nominal
  last-in-lock widths alongside the proposed band and bracket grades.
  Decisions 2 and 3 remain deferred until the consumer supplies its
  phase-error and jitter budgets and the evidence supports ratification on
  #296. The DR-006 span retirement remains proposed.
- Gate G5 of 2AMLogic/sg13g2-lc-pll can close only after this record is
  ratified (EE key, market key, then operator) and #302/#303 land. Until then
  nothing here counts as ratified.
- The whole-PLL tuning union stays at 3.5 to 24.4 MHz (Decision 1). Reaching a higher
  whole-PLL `f_ref`, including the common 25 MHz reference value (the PLL tops
  out 2.4 % below it, predating this record, DR-005; whether the VCO reaches
  1600 MHz above `VCTRL` = 2.7 V is open), needs a row 1 or row 3 change under
  its own record if it does not; the operator ruling on #296 should cover it.
- DR-005 is not edited to point forward to this record while both are
  `proposed`; add an "amended by DR-015" line at ratification so a reader of
  DR-005 alone does not take 24.4 MHz as the lock-detector limit.
- The 50 MHz figures come from the consumer's archived simulations. #303
  supplies the reworked detector's evidence on the declared PDK pins.
- Bad consequence: the band is wide (a factor of about 2 on each trip), which
  is what the topology gives (DR-006), so a consumer still cannot treat the
  trips as a precise phase-error number.
