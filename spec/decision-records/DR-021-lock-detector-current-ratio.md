# DR-021: screen an ERR-steered current ratio for the lock detector

- **Status**: proposed
- **Date**: proposed 2026-12-29, evidence updated 2027-01-01
- **Decided by**: pending #296, proposed under #762
- **Evidence**: [ratio RECORD-001](../../sim/sg13g2-lock-detector-ratio/records/RECORD-001-ratio-current-screen.md),
  [ratio RECORD-002](../../sim/sg13g2-lock-detector-ratio/records/RECORD-002-delay-balance-pfd.md),
  [ratio RECORD-003](../../sim/sg13g2-lock-detector-ratio/records/RECORD-003-settling-rule-50mhz-near.md),
  [ratio RECORD-004](../../sim/sg13g2-lock-detector-ratio/records/RECORD-004-cold-pfd-trajectories.md),
  [ratio RECORD-005](../../sim/sg13g2-lock-detector-ratio/records/RECORD-005-hot-ss-50mhz-pfd.md),
  [ratio RECORD-006](../../sim/sg13g2-lock-detector-ratio/records/RECORD-006-hot-ss-gear-pfd.md),
  [ratio RECORD-007](../../sim/sg13g2-lock-detector-ratio/records/RECORD-007-cold-extremum-corner-coverage.md),
  [ratio RECORD-008](../../sim/sg13g2-lock-detector-ratio/records/RECORD-008-24mhz-corner-coverage.md),
  [ratio RECORD-009](../../sim/sg13g2-lock-detector-ratio/records/RECORD-009-24mhz-gaps-and-longer-runs.md),
  [ratio RECORD-010](../../sim/sg13g2-lock-detector-ratio/records/RECORD-010-3mhz5-first-attempts.md),
  [ratio RECORD-011](../../sim/sg13g2-lock-detector-ratio/records/RECORD-011-50mhz-first-attempts.md),
  [ratio RECORD-012](../../sim/sg13g2-lock-detector-ratio/records/RECORD-012-switched-side-coverage.md),
  [ratio RECORD-013](../../sim/sg13g2-lock-detector-ratio/records/RECORD-013-missing-rows-and-cycle-calls.md),
  [ratio RECORD-014](../../sim/sg13g2-lock-detector-ratio/records/RECORD-014-checkpoint-drift-call-and-unlaunched-widths.md),
  [ratio RECORD-015](../../sim/sg13g2-lock-detector-ratio/records/RECORD-015-50mhz-continuation-reruns.md),
  [ratio RECORD-016](../../sim/sg13g2-lock-detector-ratio/records/RECORD-016-24mhz-continuation-reruns-and-measured-extreme-screen.md),
  [window RECORD-003](../../sim/sg13g2-lock-detector-window/records/RECORD-003-50mhz-trip-band.md)
  and [window RECORD-004](../../sim/sg13g2-lock-detector-window/records/RECORD-004-fullpvt-two-sign-trip-ladder.md)

## Context

[DR-006](DR-006-lock-detector-fref-dependent-threshold.md) accepts the original
SG13CMOS5L detector's frequency dependence. At 50 MHz the proposed 25%
assertion ceiling is 5 ns. The four-inverter delay spread prevents a single
swept capacitor sizing from meeting that ceiling at the slow end and the
2.5 ns floor at the fast end. The measured two-sign ladder also shows
out-of-band trips at 3.5 MHz after resizing.

## Decision

Screen direct XOR error duty with matched currents. ERR steers a 25-unit
sink between the integrating capacitor and a dump node. A four-unit pull-up
charges the capacitor. Active-low LOCK adds three units while locked.
At balance the error duty approaches the charge/discharge current ratio.
Switching delay, compliance, ripple and feedback move both crossings.

**Outcome remains open.** All 135 SG13G2 delay pairs clear both 2.5 ns
floors. RECORD-004 tests the two PFD polarities cycle by cycle at
`mos_ff_res_wcs_cap_wcs_m40_3p6V`, where the estimated 50 MHz release
lies 44 ps below the ceiling. RECORD-005 adds 50 MHz traces at
`mos_ss_res_wcs_cap_wcs_125_3V` and `mos_ss_res_bcs_cap_bcs_125_3V`, the
estimated assertion and release minima. RECORD-006 repeats those corners
with GEAR and `trtol=1` and adds 24.4 MHz. RECORD-007 adds the cold FF
extremum at 24.4 and 50 MHz and 24.4 MHz runs at 28 further corners.
RECORD-008 adds 24.4 MHz runs at 77 further corners. RECORD-009 adds first
attempts at 21 more, bracket-gap widths and 120 µs runs. RECORD-010 adds
first attempts at the other 134 corners at 3.5 MHz and the last six at
24.4 MHz. RECORD-011 adds first attempts at the other 132 corners at
50 MHz. RECORD-012 adds widths for the rows that lacked an endpoint.
RECORD-013 adds runs for the 20 rows that graded missing and 3.5 MHz release
widths at 68 corners. RECORD-014 adds the 3.5 MHz release widths at the other
63 corners and 50 MHz runs at three worst corners. RECORD-015 repeats, for
60 to 76 µs, the 50 MHz widths that had held their rail at 73 corners.
RECORD-016 repeats, for 74 to 90 µs, 29 such widths at 18 corners at 24.4 MHz. Its
[combined grid](../../sim/sg13g2-lock-detector-ratio/corners/sustained-r16/trips.csv)
gives the measured bounds and outstanding evidence for every operating point.
It applies the RECORD-004 settling rule with two opt-in calls: RECORD-013's
moving-away call at a cycle boundary of a monotone final dwell, and
RECORD-014's bounded call with its drift taken over a whole checkpoint.

| MHz | Pass | Miss | Unresolved | Missing |
|---:|---:|---:|---:|---:|
| 3.5 | 0 | 0 | 270 | 0 |
| 24.4 | 136 | 0 | 134 | 0 |
| 50 | 143 | 0 | 127 | 0 |

Without the checkpoint-drift call the same checkpoints give 41 passes, 0
misses, 769 unresolved rows and 0 missing
([table](../../sim/sg13g2-lock-detector-ratio/corners/sustained-r16/trips_record013_calls.csv)).
With the RECORD-004 calls alone they give 29, 0, 781 and 0. Under those two
sets of calls every pass is at 24.4 MHz. The 143 passes at 50 MHz all need the
checkpoint-drift call.

The missing column counts grades. Every row has a sustained PFD attempt at all
three frequencies; a missing row has a trip with no confirmed endpoint. No row
grades missing. Under the RECORD-004 calls one RECORD-008 pass is unresolved: a
longer run above its release OUT bound ended unsettled (RECORD-009). The
cycle-boundary call settles that run, and the row is one of the 12 further
passes. Of RECORD-009's 96 sign-traces run for 120 µs at 24.4 MHz, 27 settle
under the RECORD-004 calls alone and 36 with the RECORD-013 cycle-boundary
call enabled.

587 assertion and 536 release brackets lie in band; 580 and 367 of them are also
at most 1% of `T_ref` wide. A release lower edge is confirmed on 170 rows at
3.5 MHz, 248 at 24.4 MHz and 156 at 50 MHz. At the cold FF extremum at 50 MHz both signs
bracket the release trip at 0.35030–0.36280, 1.25% wide and so over the limit
(0.33780–0.36280 without the checkpoint-drift call). The upper
edge is 0.0072 period (144 ps) under the 0.37 ceiling. It replaces
RECORD-004's REF-leading bound of 0.35780: the 32.08 µs TRAP/PULSE run at
that width settled OUT, while RECORD-007's 80.08 µs GEAR/PWL/`trtol=1` run
ended IN with insufficient VWIN margin. The two runs differ in solver
settings and length. The grid records conflicting states and takes no bound
from 0.35780. The evidence-supported outcome is still open: there is no
measured miss, no row grades missing and 531 rows are unresolved.

At the two hot corners at 50 MHz the final LOCK rails of RECORD-005's 40
first-pass traces (TRAP) change over between 0.1298 and 0.1401 periods for assertion and between 0.2456 and
0.2744 for release, inside both bands. These are screening observations where
the settling rule does not accept the point. The rule also has a structural
limit at 50 MHz: its projected-travel term is at least 100 mV, so a width that
does not switch must sit that far from the threshold, plus ripple and guard.
A flat VWIN tail does not remove this limit, because a slow relaxation can
still cross the threshold. RECORD-005 lists flat tails as screening
observations; they bound no trip.

The smallest measured lower bound on separation is 2.01 ns at
`mos_ss_res_bcs_cap_bcs_125_3V`, 50 MHz, REF leading, against 1.472 ns required.
The FB-leading row there has 2.11 ns. Both rows meet the bracket, separation
and steady-flag tests. Unsettled attempts at other widths keep both open.
The REF-leading row also has solver conflicts at 0.13510 and 0.25060.
No verified requirement failure excludes the ratio candidate.

The 3.5 MHz discharged-start trace at 0.18990 period supports the 40 µs
projection at that width. A charged-start trace at 0.28490 period has
local effective decay times up to 105.4 µs. Both signs held LOCK low for
353 driven cycles, but the bounded rule alone cannot qualify this width.
At 3.5 MHz both assertion brackets span exactly 0.01000 period. The
FB-leading release bracket also meets that width at 0.29385–0.30385.
Other near-trip widths still lack confirmed rail stability. RECORD-004 put
the cold FF 50 MHz REF-leading release upper bound at 0.35780 period and left
the FB-leading edge open: its flag switched high at 0.37000, then drifted in
reverse. RECORD-007 supersedes both with the 0.36280 upper edge above. At 24.4 MHz the 0.21500-period REF-leading assertion trial
also reversed drift while LOCK stayed high.

Four hot SS widths at 50 MHz end on different LOCK rails between TRAP/PULSE
and GEAR/PWL/`trtol=1` (RECORD-006). With checkpoint drift, two drive-verified
runs at 0.13480 settle on opposite rails at `mos_ss_res_wcs_cap_wcs_125_3V`,
REF leading, discharged. The 100.08 µs TRAP run settles OUT and the 60.08 µs
GEAR run settles IN. Duration cannot resolve the conflict. Excluding that
width leaves an assertion bracket of 0.12990 (GEAR) to 0.13980 (TRAP),
0.99% wide, and a separation lower bound of 2.392 ns. At the other three
widths at least one setting remains unsettled. Measuring a trip shift
requires two-sided settled bounds under both settings.

The RECORD-012 reach screen estimates the closest width to a trip at which a
non-switching copy can pass the margin test. It exceeds 1% of `T_ref` in 22 of
37 fitted release trips at 24.4 MHz and 19 of 20 at 50 MHz (64 fits in all, of
810 trips). For those, the RECORD-004 settling rule is predicted not to produce a
passing bracket at any run length. This limits the qualification method and
excludes no candidate. A carry-forward decision at those corners needs a
settling bound justified by relaxation evidence, with every grade change
reported.

RECORD-013 evaluates the moving-away test at every cycle boundary of a final
dwell that shows no reverse drift. The RECORD-004 calls test it only where a
4 µs checkpoint ends, so a copy that switches and finishes relaxing between two
checkpoints stays open at any run length. 168 observations settle under the
added call, all on copies that switched once and ended 1.49 V or more from
the flipping threshold. 12 rows at 24.4 MHz move from unresolved to pass and
no other verdict changes. A prefix check cut every completed trace at each
checkpoint boundary and compared each settled call with the recorded
continuation. None of 27,460 calls was contradicted. All 2,538 calls at
-40 °C `res_wcs` corners used the RECORD-004 rules. The new cycle-boundary
call still needs validation there. The check covers recorded time only and
does not validate the 40 µs decay bound. At 3.5 MHz, 38 new non-switching
traces show resolved decay times above 40 µs and stay open.

RECORD-014 measures drift between consecutive checkpoint ends where adjacent
two-cycle VWIN means show no resolved change. Even when only the final margin
needs this test, a bounded call must have measured decay on the final rail
and 40 µs of confirmation within the projected travel. The ripple bound and
50 mV guard are unchanged. The 100 mV floor at 50 MHz and 48.8 mV floor at
24.4 MHz fall to about 1 mV for a nominal 4 µs block. Replay uses the actual
span. For 158 newly settled observations at 24.4 MHz the last block spans
44 cycles, giving a 2.218 mV floor.

The test settles 234 observations left open by the RECORD-013 calls. None
of them switched. At 24.4 MHz, 67 rows move from unresolved to pass. No other
verdict changes. The prefix check found no contradictions in 30,133 calls.
Of these, 952 depend on the new
test, 76 at -40 °C `res_wcs` corners. A second screen applied the margin test
alone to 23,893 checkpoints of copies that had not switched. None of the
17,412 that pass is followed by a rail change, and the 65 that precede one
fall short by 59 mV or more. Both checks use the traces that the call grades
and cover recorded time only, 134 µs at most. The 40 µs bound is still
assumed. With the nominal checkpoint floor the reach screen no longer predicts
a release trip whose bracket must exceed 1%. At the cold FF and FS corners
at 50 MHz the test is at its limit, 0.0095 to 0.0114 `T_ref` from the trip.

RECORD-015 changes no rule. A continuation screen takes each copy that is
open only for want of continuation, appends checkpoints that repeat its last
VWIN mean and LOCK rail, and asks the unchanged rule how long a repeat must
run. It grades no trip. On the RECORD-014 checkpoints it forecast 151 rows at
50 MHz to pass. The 146 widths behind 143 of those rows, at 73 corners, were
repeated on both signs for 60 to 76 µs. All 292 sign-traces completed with a
verified drive on every cycle and settled on the rail they had held, and all
143 rows pass. No other verdict changes. The widths of the other eight rows
did not launch. The smallest separation among the 50 MHz passes is 2.086 ns
at `mos_sf_res_bcs_cap_bcs_125_3V`, FB leading, against 1.177 ns. The least
margin over the limit is 0.61 ns, at `mos_ss_res_typ_cap_typ_125_3V`, FB
leading (2.236 ns against 1.622 ns). Their assertion brackets lie between
0.13250 and 0.17240 and their release brackets between 0.24850 and 0.33400.
All 146 new release lower edges rest on the checkpoint-drift call, and 63 of
the 146 new assertion upper edges need only a RECORD-004 bounded call. None
of the 73 corners is a -40 °C `res_wcs` corner and none is a worst corner of
a band edge, so these runs add no validation of the call there and leave the
binding edge as RECORD-014 found it. The prefix check then found no
contradiction in 30,593 calls, 1,310 of which depend on the checkpoint-drift
test.

RECORD-016 changes no rule either. The RECORD-015 screen forecast 27 rows at
24.4 MHz to pass. The 29 widths behind them, at 18 corners, were repeated on
both signs for 74 to 90 µs. All 58 sign-traces completed with a verified drive
on every cycle and ended on the rail they had held. All 46 copies that the
screen listed settled, and all 27 rows pass. A 28th row passes that the screen
did not forecast. At `mos_fs_res_typ_cap_typ_27_3V`, REF leading, the release
copy at 0.29000 passes the final margin test by 0.43 mV; its earlier, shorter
run failed it by 0.48 mV. Its VWIN mean ended within 0.3 mV of where the
earlier run ended. The new run stopped 92 cycles into a checkpoint where the
earlier one stopped 44 cycles in, and the floor on projected travel scales
with the inverse of that span. Two other rerun release copies fail the margin
again, by 1.4 and 1.5 mV. A verdict this close to the margin limit depends on
where the run stops, and the ruling on the settling calls has to cover that.
No other verdict changes, and no row at 3.5 or 50 MHz changes in any field.
Among the 28 new passes the smallest separation is 4.426 ns at
`mos_fs_res_bcs_cap_bcs_125_3V`, REF leading, against 1.351 ns. None of the 18
corners is at -40 °C. One is a worst corner of a band edge:
`mos_ss_res_wcs_cap_wcs_125_3V`, at the assertion floor. Its 24.4 MHz
assertion bracket narrows to 0.14420–0.15320 and its FB-leading row passes.
The prefix check now finds no contradiction in 30,776 calls, 1,475 of which
depend on the checkpoint-drift test.

RECORD-016 also screens a candidate for the margin test, which grades nothing.
The present test subtracts a worst-case ripple from the VWIN mean, 0.23 to
0.70 V at 3.5 MHz. The candidate takes the extreme VWIN that a checkpoint
recorded, with the same projected travel and 50 mV guard. Of 28,628 cycle-flat
checkpoints on copies that hold their rail it passes 25,811, against 21,847
for the present test; at 3.5 MHz, 6,146 of 6,755 against 3,461. It passes none
of the 65 that precede a rail change. The closest of those falls short by
36 mV, which is inside the guard, where the present test falls short by 59 mV
or more. The guard alone therefore keeps the candidate from a contradiction.
The screen covers recorded time only and forecasts no row.

RECORD-003 provides the earlier provisional grid. Six saved observations
had complementary PFD pulses. The remaining saved widths that lacked a
drive check still require a measurement before they can bound a trip.

Carrying forward needs zero measured misses and zero missing PFD rows, settled
confirmation at the extremes and an explicit unresolved list. Returning to #296
needs a named binding requirement that the screened candidates fail, with
evidence identifying the condition. The RECORD-016 grid has no measured miss
and no missing row, and RECORD-016 lists the worst measured corner at each band
edge. Apart from the narrower 24.4 MHz assertion bracket above, they are those
of RECORD-014. The binding edge is the release ceiling at 50 MHz. The largest confirmed
release upper edge there is 0.36790 at `mos_fs_res_wcs_cap_wcs_m40_3p6V`, 42 ps
under the ceiling and above the 0.36280 at the estimated extremum.
RECORD-014's 80 µs run at 0.34850 held LOCK low there on both signs and settles
under the checkpoint-drift call only, so that corner's release bracket is
0.34850–0.36790, 1.94% wide.
Every 50 MHz row has a confirmed release upper edge at or below 0.36790 and a
confirmed assertion lower edge at or above 0.12990, so no 50 MHz row can miss
the release ceiling or the assertion floor. Settled two-sided brackets of at
most 1% are still absent at the 50 MHz release ceiling, and the checkpoint-drift
call has not been validated beyond recorded time. No requirement failure has
been identified, so neither outcome is reached. Still owed:

- At 50 MHz, the 16 unlaunched widths at eight corners, forecast to add eight
  passes. They were submitted again for RECORD-016 and withdrawn. 81 rows
  still have an assertion width and 55 a release width that lacks 40 µs of
  confirming continuation. At 24.4 MHz the screen forecasts no further pass.
- At 3.5 MHz, a margin test that the ripple bound of 0.23 to 0.70 V does not
  dominate, with its own validation. 262 rows have a release width that fails
  the present test, and 72 one whose resolved decay time exceeds 40 µs.
  RECORD-016's measured-extreme candidate is screened only. It has to enter
  the settling rule as an opt-in call, with validation that does not rest on
  the guard.
- A release lower edge on 100 rows at 3.5 MHz, 22 at 24.4 MHz and 114 at
  50 MHz, and an assertion upper edge on 92, 18 and 102 rows.
- A ruling on the 26 rows that meet the bracket, band, separation and flag
  tests and are held only by an unsettled or aborted attempt at another width
  (25 without the checkpoint-drift call). Three more rows meet those tests
  but also need solver convergence at 50 MHz, REF leading at hot SS `res_bcs`
  and both signs at hot SS `res_wcs`.
- Validation of the checkpoint-drift call beyond recorded time and at -40 °C
  `res_wcs` corners, and a ruling on which set of settling calls gives the grid
  of record and on whether a verdict may turn on the length of the last
  checkpoint. One 50 MHz job under the 3,600 s fleet ceiling reaches about
  100 µs. Six 160 µs widths at -40 °C `res_wcs` corners were planned for
  RECORD-016 and did not run.
- Two-sided brackets of at most 1% for both signs at the worst corners of the
  50 MHz release ceiling, and the tolerance convergence check between
  integration settings.

DR-006 accepts that the committed detector's trip
depends on f_ref because it is an absolute delay window. This mechanism
replaces that absolute time with a current ratio, a fraction of T_ref, so it
would supersede that acceptance for SG13G2 only if adopted. It aims at
DR-015's provisional band and changes none of its limits. This proposal preserves [DR-015](DR-015-lock-detector-fref-50mhz-and-lock-polarity.md)
Decisions 3 and 4, row 16 and the ratified DR-006 baseline.

Retain XDW with XNW connected to measure row 16's rising delay pair on
the actual candidate. WIDE no longer controls discharge. The chain thus
provides a delay measurement and contributes load and switching power.
It provides no minimum-pulse filtering in the new flag path. Require both
2.5 ns floors and the full delay-dependent separation test. The consumer
must decide if a functional minimum pulse window is required before adoption.

## Alternatives considered

- The fixed-delay resizing screen excluded 8,400 choices at 50 MHz.
- Steering the same currents with WIDE reintroduces the absolute time window.
  At 24.4 MHz its estimated assertion reaches 0.3375 and estimated release
  exceeds 0.37 throughout the 95 measured balance corners.

## Consequences

Budget roughly 75 µA static bias pending measurement. Check current matching
and compliance, the narrowed Schmitt feedback and late transitions on both
signs. Complete the two-sign PFD ladders and confirm the measured worst
cases at all three frequencies before selecting a schematic. Layout, paired
mismatch and wrapper qualification follow separately. The current ratio
principle carries over to SG13CMOS5L. Rebuild its mirrors, resistor,
capacitor and Schmitt sizing for that process, then repeat the complete
two-sign and delay grids on the declared pins under DR-015 Decision 3a.
All SG13CMOS5L results for this mechanism are outstanding.
