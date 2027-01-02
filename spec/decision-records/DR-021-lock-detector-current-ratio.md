# DR-021: screen an ERR-steered current ratio for the lock detector

- **Status**: proposed
- **Date**: proposed 2026-12-29, evidence updated 2027-01-02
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
  [ratio RECORD-017](../../sim/sg13g2-lock-detector-ratio/records/RECORD-017-cold-160us-runs-and-measured-extreme-call.md),
  [ratio RECORD-018](../../sim/sg13g2-lock-detector-ratio/records/RECORD-018-planned-3mhz5-and-50mhz-widths-and-candidate-test.md),
  [ratio RECORD-019](../../sim/sg13g2-lock-detector-ratio/records/RECORD-019-3mhz5-continuation-near-trip-and-release-ceiling.md),
  [ratio RECORD-020](../../sim/sg13g2-lock-detector-ratio/records/RECORD-020-inside-starts-enclose-held-copies.md),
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

**Proposed outcome: carry forward**, for the decider of #296 to accept or refuse.
This record stays `proposed` until then. RECORD-020 meets the four conditions set for carrying forward:

- no measured miss in the 810-row grid;
- no missing row: each has at least one settled, drive-verified PFD endpoint at each trip;
- at the worst measured corner of each of the 12 band edges, both signs have a settled
  bracket of at most 1% of `T_ref`;
- the unresolved rows are listed with their reasons, in the `note` column of the
  [grid](../../sim/sg13g2-lock-detector-ratio/corners/sustained-r20/trips.csv), and the validation still owed is [below](#still-owed).

| MHz | Pass | Miss | Unresolved | Missing |
|---:|---:|---:|---:|---:|
| 3.5 | 198 | 0 | 72 | 0 |
| 24.4 | 166 | 0 | 104 | 0 |
| 50 | 160 | 0 | 110 | 0 |

The tightest edge is the 50 MHz release ceiling. The largest confirmed release edge is
0.36280 at `mos_ff_res_wcs_cap_wcs_m40_3p6V`, 144 ps under 0.37, with brackets of
0.35780 to 0.36280 (FB leading) and 0.35550 to 0.36280 (REF leading). Gear and trapezoidal
integration put the FF, FS and TT brackets at that ceiling on the same rails.

**What accepting this outcome accepts.** RECORD-020 adds an opt-in settling call, the
enclosure call. A second run starts VWIN between the flipping threshold and the level where
the held copy rests, and moves away from the threshold until the two meet. The resting level is then
measured from both sides, with no assumed decay time, ripple, threshold or guard. It does
assume that VWIN is the one slow state. Its controls, 59 runs at widths whose copy
later left its rail, all left the rail and support no call. 76,423 calls on cut runs have no
contradiction. The three ceiling brackets and every 3.5 MHz pass depend on it. Without it the same
checkpoints give 0, 138 and 152 passes. Most 24.4 and 50 MHz passes also depend on
RECORD-014's checkpoint-drift call: without that one the counts are 198, 56 and 8.

The enclosure call removes the need for three rulings that RECORD-019 asked for: on
the measured-extreme candidate, which no longer has a use; on the start-up ramp in the 40 µs
decay bound; and on 3.5 MHz rows held by attempts inside a confirmed bracket, for most of those rows.
The decider still has to accept the set of settling calls behind the grid.

### How the evidence was built

All 135 SG13G2 delay pairs clear both 2.5 ns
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
RECORD-016 repeats, for 74 to 90 µs, 29 such widths at 18 corners at 24.4 MHz.
RECORD-017 repeats six widths at -40 °C `res_wcs` corners at 24.4 MHz for
160 µs and 12 widths at six corners at 50 MHz. RECORD-018 runs the 36 widths
that RECORD-017 could not launch: four at 50 MHz and 32 release widths at
3.5 MHz, longer reruns that test the measured-extreme candidate's forecast.
RECORD-019 runs the other 102 such widths at 3.5 MHz, 30 unseen widths near the
release trip and three at the 50 MHz release ceiling. RECORD-020 adds the inside
starts. The rest of this section gives the state at RECORD-019, before them. Its
[combined grid](../../sim/sg13g2-lock-detector-ratio/corners/sustained-r19/trips.csv)
gives the measured bounds and outstanding evidence for every operating point.
It applies the RECORD-004 settling rule with two opt-in calls: RECORD-013's
moving-away call at a cycle boundary of a monotone final dwell, and
RECORD-014's bounded call with its drift taken over a whole checkpoint.

| MHz | Pass | Miss | Unresolved | Missing |
|---:|---:|---:|---:|---:|
| 3.5 | 0 | 0 | 270 | 0 |
| 24.4 | 136 | 0 | 134 | 0 |
| 50 | 151 | 0 | 119 | 0 |

Without the checkpoint-drift call the same checkpoints give 42 passes, 0
misses, 768 unresolved rows and 0 missing
([table](../../sim/sg13g2-lock-detector-ratio/corners/sustained-r19/trips_record013_calls.csv)).
With the RECORD-004 calls alone they give 29, 0, 781 and 0, every pass at
24.4 MHz. Of the 151 passes at 50 MHz, 150 need the checkpoint-drift call.

The missing column counts grades. Every row has a sustained PFD attempt at all
three frequencies; a missing row has a trip with no confirmed endpoint. No row
grades missing. Under the RECORD-004 calls one RECORD-008 pass is unresolved: a
longer run above its release OUT bound ended unsettled (RECORD-009). The
cycle-boundary call settles that run, and the row is one of the 12 further
passes. Of RECORD-009's 96 sign-traces run for 120 µs at 24.4 MHz, 27 settle
under the RECORD-004 calls alone and 36 with the RECORD-013 cycle-boundary
call enabled.

618 assertion and 549 release brackets lie in band; 611 and 378 of them are also
at most 1% of `T_ref` wide. A release lower edge is confirmed on 170 rows at
3.5 MHz, 248 at 24.4 MHz and 169 at 50 MHz. At the cold FF extremum at 50 MHz both signs
bracket the release trip at 0.35030–0.36280, 1.25% wide and so over the limit
(0.33780–0.36280 without the checkpoint-drift call). The upper
edge is 0.0072 period (144 ps) under the 0.37 ceiling. It replaces
RECORD-004's REF-leading bound of 0.35780: the 32.08 µs TRAP/PULSE run at
that width settled OUT, while RECORD-007's 80.08 µs GEAR/PWL/`trtol=1` run
ended IN with insufficient VWIN margin. The two runs differ in solver
settings and length. The grid records conflicting states and takes no bound
from 0.35780.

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

RECORD-017 changes no call of the grid. It runs 18 of the 22 widths that
RECORD-016 left unlaunched. Of 36 decks 33 completed, each with a verified
drive on every cycle and each on the rail it started on. Two aborted in
ngspice and one reached its deck timeout; all three stay in the observations
as unsettled attempts. At 50 MHz the 22 copies that the RECORD-016 screen
listed all settled and the six rows it forecast all pass, at six corners. One
of them, `mos_sf_res_bcs_cap_bcs_125_3p6V`, FB leading, passes under the
RECORD-013 calls too. Among the six the smallest separation is 2.128 ns,
against 0.982 ns. No verdict moves at 3.5 or 24.4 MHz.

The 24.4 MHz runs extend the recorded time after a call at -40 °C `res_wcs`
corners: from 60 to 136 µs for the checkpoint-drift call and from 96 to 136 µs
for a RECORD-004 bounded call. Ten sign-traces at six of the 15 such
corners ran for 160 µs, each at the confirmed edge on the held side of its
bracket. All ten held their rail. After the supporting call, 124 to 136 µs are
recorded. In that time the VWIN mean approached the flipping threshold by
4.9% to 8.3% of the travel that the call projects, which is what one decay of
the resolved 3.6 to 5.1 µs gives, and over the last 80 µs the checkpoint means
agree within 1 µV. None of 232 settled prefixes of those traces is
contradicted. Seven of the ten settle by the checkpoint-drift call and three
by a RECORD-004 bounded call. One of the six corners is a worst corner of a
band edge, `mos_ff_res_wcs_cap_wcs_m40_3p6V` at the 24.4 MHz release ceiling;
its release lower edge of 0.32780 held on both signs. The prefix check now
finds no contradiction in 31,032 calls, 1,654 of which depend on the
checkpoint-drift test, 236 of those at -40 °C `res_wcs` corners. This covers
six corners, four of them for the checkpoint-drift call, one width each, at
one frequency, and recorded time only.

RECORD-017 also puts RECORD-016's measured-extreme candidate inside the
settling rule as an opt-in call, `sustained.py replay --measured-extreme`.
Where the checkpoint-drift margin fails, the candidate takes the margin from
the VWIN extreme that the checkpoint recorded, with the same projected travel,
guard, decay test and 40 µs of confirmation. The grid's calls are tried first,
so no observation that they settle changes in any field. The candidate grades
nothing. Its [candidate grid](../../sim/sg13g2-lock-detector-ratio/corners/sustained-r17/trips_measured_extreme_candidate.csv)
has 302 passes: 17 more at 24.4 MHz, all at `res_wcs` corners and nine of them
at -40 °C, and still none at 3.5 MHz. At 3.5 MHz it settles 117 release
observations and raises the rows that meet every numeric test from 5 to 114;
each is still held by a copy that needs a run of 85 to 133 µs. No prefix call
of the candidate is contradicted by its recorded continuation, with the 50 mV
guard (734 calls) or with the guard removed (1,414 calls). With no guard the
candidate margin alone passes 23 checkpoints that precede a rail change, on
eight copies. Each of those copies is off its rail within 28.9 µs, so the
40 µs of confirmation refuses every one. The confirmation therefore keeps
every settled candidate call from a contradiction, by 11 µs on the recorded
traces. The guard is still needed: without it the rule flags those 23
margins as contradicted calls and settles nothing on the eight copies, seven
of which the grid's calls settle on the rail they moved to. The candidate was chosen on
these same traces. The 32 widths planned to test its forecast on new 3.5 MHz
runs were refused for fleet capacity on three attempts and did not run;
RECORD-018 runs them below. At 3.5 MHz it settles copies whose resolved decay
time reaches 39.98 µs.

RECORD-018 changes no call of the grid either. At 50 MHz the four widths that
RECORD-015 left unlaunched close the two rows that the continuation screen
forecast, both FB leading, and all eight copies settle under the grid's calls.
No other verdict moves at 50 MHz, and no row at 24.4 MHz changes in any field.

At 3.5 MHz RECORD-018 is the measured-extreme candidate's first continuation
test. The 32 widths are the pilot that RECORD-017 chose: at every corner where
the candidate's screen forecasts both signs to pass from one open width, that
width, for 106 to 134 µs. Each copy repeats an 81.1 µs run used to choose the
candidate. Every supporting call falls inside that repeated time. Of 64 copies,
63 completed with verified drive and stayed on their starting rail for another
24.9 to 52.9 µs. One aborted in ngspice. All 63 completed copies fail the
grid's margin test, with ripple bounds of 0.252 to 0.511 V on these reruns.
The candidate settles 62, with resolved decay times of 9.1 to 21.6 µs and
49.7 to 57.7 µs recorded after the call.

On the remaining REF-leading copy at `mos_ss_res_bcs_cap_bcs_m40_3p6V`,
width 0.28500, one of 18 resolved triples of checkpoint means gives 68.648 µs,
above the 40 µs bound. The other 17 give 8.4 to 14.1 µs. The FB-leading rerun
and the earlier REF-leading run both resolve at most 10.66 µs.

No settled prefix was contradicted by its continuation, with the candidate's
50 mV guard or without it. The 62 settled reruns closed attempts 0.00480 to
0.00490 periods below the release lower edges from earlier 121.14 µs traces.
Independent validation near the trip remains open. The
[candidate grid](../../sim/sg13g2-lock-detector-ratio/corners/sustained-r18/trips_measured_extreme_candidate.csv)
now holds 366 passes, the first 62 at 3.5 MHz, at 32 corners between -40 and
27 °C with a smallest separation of 29.71 ns against 7.857 ns. It still grades
nothing. The prefix check finds no contradiction in 31,041 calls of the grid,
32,027 with the candidate and 32,674 with the candidate and no guard.

RECORD-019 changes no call and no verdict of the grid. It narrows what is open:

- **50 MHz release ceiling.** At `mos_fs_res_wcs_cap_wcs_m40_3p6V` both signs
  settle OUT at 0.36100, so the confirmed upper edge there falls from 0.36790. The
  largest one is now 0.36320 at `mos_tt_res_wcs_cap_wcs_m40_3p6V`, 136 ps under
  the ceiling. Both signs at 0.35800 hold for 80 µs, 29 to 32 mV from the
  threshold, too close to settle.
- **Continuation at 3.5 MHz.** All 199 copies that completed of 204 settle under
  the candidate and hold their rail. The candidate's screen forecasts no further
  pass at 3.5 MHz from longer runs.
- **Near the release trip**, at 30 unseen widths at the 15 -40 °C `res_wcs`
  corners, for 301 µs. 29 copies leave their rail and none was called settled
  first, but all were still drifting when they left. 31 hold, 100 to 132 mV from
  the threshold, and the candidate refuses all of them. Without its 50 mV guard
  it would make 1,342 calls on 29 of those, none contradicted. So the candidate's
  margin has independent support near the trip, and its settled grades there
  remain untested because it makes none.
- **The decay bound.** Of 95 traces at 3.5 MHz that the candidate refuses for a
  decay time above 40 µs, 93 exceed it only in the first 36.3 µs, while VWIN ramps
  from its charged start. The other two do so on steps of 0.3 mV, near the
  resolution floor.
- **Other attempts.** The candidate grid has 87 passes at 3.5 MHz. It would have
  105 without the runs just above the lower edge: 18 rows lost their pass to a
  new unsettled attempt inside an already confirmed bracket.

RECORD-003 provides the earlier provisional grid. Six saved observations
had complementary PFD pulses. The remaining saved widths that lacked a
drive check still require a measurement before they can bound a trip.

RECORD-020 then placed inside starts at widths whose copies these calls had left open. Of those
that completed, 723 enclose the resting level of their copy. With the new ordinary runs, that moves 237 rows from
unresolved to pass and narrows the brackets at the worst corners to at most 1%.

### Still owed

- **Unresolved rows.** 286 of 810. 66 of them meet every bracket, band, separation and flag
  test and are held only by an unsettled attempt at another width. At 50 MHz, 77 rows lack a confirmed
  assertion upper edge and 85 a release lower edge. At 24.4 MHz, 24 rows lack a release upper edge, so
  the worst corner of that ceiling is the worst of those measured. Eight of those corners are listed in `corners/sustained-r20/uncollected_points.csv`.
- **Hot SS at 50 MHz.** Widths at the assertion floor and release floor corners still settle on opposite rails under
  different solver settings. The grid excludes them, and the brackets on either side are in band. The solver check of
  RECORD-020 covers the release ceiling only.
- **The checkpoint-drift call** is checked against recorded time only, up to 136 µs.
- **The smallest separation**, 2.010 ns against 1.472 ns required, is on an unresolved row
  (`mos_ss_res_bcs_cap_bcs_125_3V`, 50 MHz, REF leading).
- **SG13CMOS5L**, mismatch, noise and layout: nothing is measured for this mechanism.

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
