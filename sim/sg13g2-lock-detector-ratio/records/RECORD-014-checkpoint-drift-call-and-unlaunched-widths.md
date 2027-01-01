# RECORD-014: unlaunched 3.5 MHz release widths, worst-corner 50 MHz runs and a checkpoint-drift bounded call

## Qualification result

DR-021 remains proposed. The 810-row SG13G2 grid holds 108 passes, 0 measured
misses, 702 unresolved rows and 0 missing rows.

| MHz | Pass | Miss | Unresolved | Missing |
|---:|---:|---:|---:|---:|
| 3.5 | 0 | 0 | 270 | 0 |
| 24.4 | 108 | 0 | 162 | 0 |
| 50 | 0 | 0 | 270 | 0 |

This [grid](../corners/sustained-r14/trips.csv) accepts two calls beyond the
RECORD-004 settling rule: the RECORD-013 cycle-boundary call and a bounded call
that takes its drift over a whole checkpoint, introduced
[below](#checkpoint-drift-bounded-call). Both are opt-in and the new one has
only been tested against the traces it grades. The same checkpoints give:

| Settling calls | Pass | Miss | Unresolved | Missing | Table |
|---|---:|---:|---:|---:|---|
| RECORD-004 | 29 | 0 | 781 | 0 | default replay, see the [README](../README.md) |
| RECORD-004 and cycle-boundary (RECORD-013) | 41 | 0 | 769 | 0 | [trips_record013_calls.csv](../corners/sustained-r14/trips_record013_calls.csv) |
| RECORD-004, cycle-boundary and checkpoint-drift | 108 | 0 | 702 | 0 | [trips.csv](../corners/sustained-r14/trips.csv) |

Changes from the [RECORD-013 grid](../corners/sustained-r13/trips.csv):

- **New runs, RECORD-013 calls.** No verdict moved. At 3.5 MHz, 80 rows gain a
  confirmed release lower edge and 34 a tighter release upper edge. None of
  the new 50 MHz traces settles under these calls.
- **Checkpoint-drift call on the same checkpoints.** 67 rows at 24.4 MHz move
  from unresolved to pass. No other verdict moved. Eight of the ten new 50 MHz
  traces settle under it, at three corners.

Neither step removed a confirmed endpoint or produced a miss.

| Grid | Trip | In band | In band and at most 1% wide |
|---|---|---:|---:|
| RECORD-013 | Assertion | 447 | 440 |
| RECORD-013 | Release | 175 | 96 |
| RECORD-014, RECORD-013 calls | Assertion | 447 | 440 |
| RECORD-014, RECORD-013 calls | Release | 255 | 122 |
| RECORD-014 | Assertion | 486 | 479 |
| RECORD-014 | Release | 381 | 215 |

"In band" counts the grid's `a_grade` and `d_grade` passes. Confirmed edges in
the RECORD-014 grid, of 270 rows per frequency:

| MHz | Assertion lower | Assertion upper | Assertion ≤ 1% | Release lower | Release upper | Release ≤ 1% |
|---:|---:|---:|---:|---:|---:|---:|
| 3.5 | 266 | 178 | 174 | 170 | 270 | 58 |
| 24.4 | 263 | 247 | 237 | 235 | 232 | 147 |
| 50 | 270 | 72 | 68 | 14 | 270 | 10 |

The smallest measured lower bound on separation is unchanged: 2.010 ns at
`mos_ss_res_bcs_cap_bcs_125_3V`, 50 MHz, against 1.472 ns. With the
checkpoint-drift call the REF-leading row takes that value and the FB-leading
row 2.110 ns. Both rows are unresolved. Among the 108 passes the smallest is
4.332 ns at `mos_sf_res_bcs_cap_bcs_125_3V`, 24.4 MHz, FB leading, against
1.177 ns.

44 unresolved rows have four confirmed edges in band, both brackets at most
1% wide, the separation met and the floor, steady and reach flags set.

- On 41 rows (5 at 3.5 MHz, 30 at 24.4 MHz and 6 at 50 MHz) only unsettled
  or aborted attempts at other widths block a pass. On 30 of these (1, 24
  and 5) every blocking attempt lies strictly inside a confirmed bracket.
  Under the RECORD-013 calls the counts are 25 and 20.
- The other three rows also have conflicting LOCK states across solver
  settings at 50 MHz. These are REF leading at hot SS `res_bcs` and both
  signs at hot SS `res_wcs`. They need a [convergence check](#solver-conflicts).

## What ran

All runs use `--stim pfd --trace --gear --pwl --trtol 1 --split-signs`, one deck
per PFD polarity, with the RECORD-012 DUT, PFD, models and OSDI bytes.

| Jobs | Purpose | MHz | Run length | Deck timeout | Decks |
|---|---|---:|---:|---:|---:|
| `e02`, `e05`, `e06`, `e07` | the two release widths per corner that RECORD-013 left unlaunched, 63 corners | 3.5 | 120 µs | 850 s | 252 |
| `w00` | assertion and release widths at three worst corners | 50 | 80 and 100 µs | 3,300 s | 10 |

The `e` jobs rebuild
[unlaunched_points.csv](../corners/sustained-r13/unlaunched_points.csv) without
change: per corner, the midpoint of a saved IN and OUT pair and a width 0.00400
below the saved IN width. All five jobs launched on the first submission.

Job `w00` runs five widths at 50 MHz on both signs. Four are at the two
-40 °C, 3.6 V `res_wcs` corners with the largest confirmed release upper edges
(`mos_fs` and `mos_tt`), run for 80 µs. One is at
`mos_ss_res_wcs_cap_wcs_125_3V`, which has the smallest confirmed assertion
lower edge, run for 100 µs. The assertion widths 0.18530 and 0.18060 and the
release width 0.25940 repeat widths whose earlier 48 or 60 µs runs held their
starting rail and ended before 40 µs of confirming continuation. The release
widths 0.34850 and 0.34500 are new. They lie below widths that had failed the
margin test or had not completed.

The 252 decks at 3.5 MHz give 244 completed sign-traces, 7 that aborted in the
simulator and 1 that reached its 850 s limit before writing a trace. The PFD
drive check passed on all 104,417 observed cycles. Aborted traces stay in the
checkpoints and bound no trip.

| 3.5 MHz sign-traces | Count | Settled |
|---|---:|---:|
| Completed without switching | 209 | 80 |
| Completed after switching once | 35 | 34 |

Of the 129 that did not switch and stay open, 87 fail the VWIN margin test, 32
show resolved decay times above 40 µs and 10 travelled further than their
bounded call projected. The longest decay time resolved on a new trace is
133.8 µs. The switched trace that stays open
ends in a mixed block. Four of the 34 settle by the RECORD-013 cycle-boundary
call and 30 by a RECORD-004 checkpoint call. The checkpoint-drift call settles
none of the new 3.5 MHz traces.

All ten 50 MHz sign-traces completed without switching, and the drive check
passed on all 42,030 observed cycles. None settles under the RECORD-013 calls:
the RECORD-003 travel floor alone is 100 mV there. Eight settle under the
checkpoint-drift call described below.

| Corner | Start, width | Run | VWIN margin at the end, FB / REF | Outcome |
|---|---|---:|---:|---|
| `mos_fs_res_wcs_cap_wcs_m40_3p6V` | discharged, 0.18530 | 80 µs | 109 / 116 mV | settled; assertion bracket 0.17550–0.18530 (0.98%) |
| `mos_fs_res_wcs_cap_wcs_m40_3p6V` | charged, 0.34850 | 80 µs | 98 / 94 mV | settled; release bracket 0.34850–0.36790 (1.94%) |
| `mos_tt_res_wcs_cap_wcs_m40_3p6V` | discharged, 0.18060 | 80 µs | 112 / 116 mV | settled; assertion bracket 0.17080–0.18060 (0.98%) |
| `mos_tt_res_wcs_cap_wcs_m40_3p6V` | charged, 0.34500 | 80 µs | 70 / 67 mV | open; the margin test needs at least 77 mV |
| `mos_ss_res_wcs_cap_wcs_125_3V` | charged, 0.25940 | 100 µs | 126 / 118 mV | settled; REF-leading release bracket 0.25940–0.26940 (1.00%) |

The margin is the distance of the last two-cycle VWIN mean from the flipping
threshold. The requirement at 0.34500 is the 26 mV ripple bound, the 50 mV
guard and the 0.985 mV floor for the final block. The FB-leading release
bracket at the `mos_ss` corner remains 0.26440–0.27440. The decks took
1,917 to 2,869 s each and the job 2,884 s.

## Checkpoint-drift bounded call

Rule (b) of the settling rule accepts a copy that has not moved away from its
flipping threshold when the travel it can still make, plus ripple and a 50 mV
guard, is less than its distance to that threshold. For a relaxation with time
constant at most 40 µs, a change `d` of the two-cycle VWIN mean over a span `D`
leaves at most `d × 40 µs / D` to travel. RECORD-003 takes `d` between two
adjacent two-cycle means, so `D` is two reference periods, and replaces a
change below 0.1 mV by 0.1 mV. That floor stands for 7 mV of travel at 3.5 MHz,
48.8 mV at 24.4 MHz and 100 mV at 50 MHz. At 50 MHz it exceeds the ripple bound
(16 to 49 mV at a width of 0.28) and the guard together. DR-021 and the
RECORD-012 reach screen name this term as the reason the rule cannot confirm a
width that does not switch close to a trip.

`sustained.py replay --checkpoint-drift` applies the same bound over a longer
span. Where the adjacent means show no change above 0.1 mV, it takes `d`
between the two-cycle means that close consecutive checkpoints. Replay uses
the actual time `D` between them. The travel floor is `0.1 mV × 40 µs / D`.
For a nominal 4 µs checkpoint this is about 1 mV. At 24.4 MHz the nominal
block rounds to 98 cycles (0.996 mV), but 158 of the newly settled observations
end with just 44 cycles (1.803 µs, 2.218 mV). At 50 MHz all 34 newly settled
observations end with 203 cycles (4.06 µs, 0.985 mV).

- The bound and its constants are those of RECORD-003: 40 µs, 0.1 mV, the
  per-corner ripple bound and the 50 mV guard. No constant was added or fitted.
- Both checkpoints must lie wholly on one clean rail.
- A resolved drift over the checkpoint raises the projected travel. A copy that
  creeps 0.5 mV in 4 µs is projected to travel 5 mV.
- A call by the RECORD-003 test is kept. The new test applies only where that
  test fails.
- A supporting call or final margin that relies on checkpoint drift requires
  a resolved decay on the final rail, none slower than 40 µs, and 40 µs of
  recorded continuation within the projected travel. Earlier motion away
  from the threshold, whether at or between checkpoints, cannot waive these
  checks. A flat trace with no decay to time stays open.
- The drive check, the chatter test and the contradiction test apply unchanged.

On the saved checkpoints the default replay is unchanged. Every earlier
grid still replays byte for byte, including both RECORD-013 grids.

**Effect.** 234 observations settle that the RECORD-013 calls leave open: 200
at 24.4 MHz and 34 at 50 MHz, at 82 corners. None switched. 183 take the new
test for the supporting call. The other 51 have a RECORD-003 supporting call
and need the new test only for the final margin; the observation table marks
them `final margin by checkpoint drift`. The largest resolved decay time on
any of them is 6.88 µs, and the recorded continuation after the call is 40.0
to 104.1 µs (median 46.0 µs). No observation loses a settled call.
[checkpoint_drift_changes.csv](../corners/sustained-r14/checkpoint_drift_changes.csv)
lists 831 graded fields that differ across 163 rows. They include 50 assertion
upper edges, 143 release lower edges, 39 assertion and 126 release band
grades, 133 separation bounds, 117 separation flags, 117 steady flags, 39
reach flags and 67 verdicts. All 67 verdict changes are unresolved to pass at
24.4 MHz. No 3.5 MHz field changes: the ripple bound there is 0.23 to 0.70 V
and the floor was already 7 mV.

**Validation against recorded continuations.**
`prefix_check.py --checkpoint-drift` cuts every completed, drive-verified trace
at each checkpoint boundary, grades the prefix with all three calls and
compares a settled call with the cycles recorded after the cut.

| Call | Prefix calls | At -40 °C `res_wcs` | Contradicted by the continuation |
|---|---:|---:|---:|
| Moving away at a checkpoint | 22,301 | 2,153 | 0 |
| Bounded, confirmed over 40 µs | 4,388 | 527 | 0 |
| Moving away at a cycle boundary | 2,492 | 0 | 0 |
| Checkpoint-drift bounded, confirmed over 40 µs | 757 | 76 | 0 |
| Bounded, final margin by checkpoint drift | 195 | 0 | 0 |
| All | 30,133 | 2,756 | 0 |

Of 73,196 prefixes, 4,238 sit on a clean rail that the continuation later
leaves. The rule calls none of those settled. The 952 calls that depend on the
new test are at 24.4 MHz (793) and 50 MHz (159). 76 of them are at -40 °C
`res_wcs` corners, 20 at 24.4 MHz and 56 at 50 MHz. The RECORD-013
cycle-boundary call still has no call at those corners.
[prefix_check.csv](../corners/sustained-r14/prefix_check.csv) gives the counts
by frequency, corner class and call.

**How close a switching copy comes.** The prefix check requires 40 µs of
continuation for a checkpoint-drift call, so it says little about the margin
test itself.
[margin_screen.py](../testbench/margin_screen.py) applies the margin test
alone. It takes every checkpoint at which a copy is still on its starting rail
and its adjacent means show no resolved change, and asks whether that copy
later left the rail.

| Continuation | Sign-traces | Cycle-flat checkpoints | Pass the margin test |
|---|---:|---:|---:|
| Holds the rail to the end of the trace | 2,207 | 23,828 | 17,412 |
| Leaves the rail later | 42 | 65 | 0 |

No checkpoint that passes is followed by a rail change. The copies that later
switch sit 20 to 36 mV from the threshold at 24.4 and 50 MHz, and 111 to 141
mV at 3.5 MHz. After accounting for projected travel, ripple and the 50 mV
guard, the smallest shortfall is 59 mV
(`mos_ff_res_wcs_cap_wcs_27_3p3V`, 50 MHz, FB leading, width 0.31920, 24 µs
into a 48 µs run that switched later), 67 mV at 24.4 MHz and 283 mV at
3.5 MHz. At -40 °C `res_wcs` corners the smallest shortfalls are 101 mV at
24.4 MHz and 108 mV at 50 MHz, on 6 checkpoints. [margin_screen.csv](../corners/sustained-r14/margin_screen.csv)
gives the counts, the range of mean margins and the recorded time after the
passing checkpoints by frequency and corner class. That time reaches 134 µs.

**Sustained near-trip traces at the cold FF extremum.** At
`mos_ff_res_wcs_cap_wcs_m40_3p6V`, 50 MHz, the saved runs at 0.34780 (80 µs)
and 0.35030 (72 µs) hold LOCK low on both signs to the end. Their
resolved decay time is 2.5 µs, and VWIN ends 107 and 89 mV above the falling
threshold. RECORD-003 needs 177 mV there, of which 100 mV is the floor. The
new call settles all four, 52 to 60 µs before the run ends. The 80 µs run at
0.35780 ends 37 mV above the threshold and stays open under either test.

**Reach.** [settle_reach.py](../testbench/settle_reach.py) `--checkpoint-drift`
repeats the RECORD-012 screen with the nominal checkpoint floor (about 1 mV)
([settle_reach.csv](../corners/sustained-r14/settle_reach.csv)). The closest
width to a trip at which a copy that does not switch can pass the margin test
(`reach_low_frac`) exceeded 1% of `T_ref` in 22 of 37 fitted release trips at
24.4 MHz and 20 of 21 at 50 MHz. It now exceeds 1% in none. The largest are
0.0096 at `mos_fs_res_wcs_cap_wcs_m40_3p6V`, fitted with this record's run,
and 0.0095 at the cold FF extremum, both at 50 MHz. VWIN falls 69 to 70 mV per
1% of width there and the ripple bound, guard and floor need 79 mV. Measured
from the width at which the VWIN mean meets the threshold (`reach_frac`) the
distances are 0.0114 and 0.0113. A bracket of at most 1% at those corners is at
the limit of this test.

**Limits.** These checks do not make the call a validated bound.

- The prefix check and the margin screen use the traces that the call grades.
  They test it only against recorded time, 134 µs at most, and cannot show that
  a copy holds its rail beyond the end of its trace.
- Only 42 sign-traces contain a cycle-flat checkpoint before a rail change. The
  margin that separates them from a passing copy, 59 mV at the least, is close
  to the 50 mV guard. The guard and the ripple bound do that work, not the
  travel term.
- The 40 µs bound on the decay time is still assumed. The call checks it
  against each trace's own resolved decay. A slower component that moves VWIN
  less than 0.1 mV per nominal 4 µs block can escape detection. A drift of
  0.1 mV per 4 µs amounts to 1 mV in 40 µs.
- The thresholds come from the balance-estimate decks, one measurement per
  corner for all 135.

## Solver conflicts

The [prefix check](../corners/sustained-r14/prefix_check.csv) compares each
trace with its own continuation. It cannot resolve disagreement between
solver settings. If drive-verified runs at one width settle on opposite
rails, the grader flags `conflicting states` and excludes that width from
both bounds regardless of duration.

At `mos_ss_res_wcs_cap_wcs_125_3V`, 50 MHz, REF leading, the discharged
copy at 0.13480 settles OUT on the 100.08 µs TRAP/PULSE run under checkpoint
drift and IN on the 60.08 µs GEAR/PWL/`trtol=1` run. Both pass the drive
check. The remaining edges are 0.12990 (GEAR IN) and 0.13980 (TRAP OUT),
0.99% apart. With release IN at 0.25940, the separation lower bound is
`(0.25940 − 0.13980) × 20 ns = 2.392 ns`. The row stays unresolved.

At the other three widths in [RECORD-006](RECORD-006-hot-ss-gear-pfd.md#solver-setting-sensitivity)
with different final rails, at least one setting remains unsettled. These
are 0.13510 and 0.25060 at hot SS `res_bcs` (REF leading) and 0.26940 at
hot SS `res_wcs` (FB leading). None supplies a bound. Measuring a trip shift
requires two-sided settled brackets under each setting.

## Worst measured corners at each band edge

From the RECORD-014 grid. An edge value is the confirmed edge nearest the
limit. A bracket is given for each sign with its width in percent of `T_ref`.

| MHz | Band edge | Worst measured corner | Edge value | Distance to the limit | FB leading | REF leading |
|---:|---|---|---:|---:|---|---|
| 3.5 | assertion ≥ 0.11 | `mos_ss_res_wcs_cap_wcs_125_3V` | 0.16670 | 0.0567 | 0.16670–NA | 0.16670–NA |
| 3.5 | assertion ≤ 0.25 | `mos_ff_res_wcs_cap_wcs_m40_3p6V` | 0.18990 | 0.0601 | 0.17990–0.18990 (1.00%) | 0.17990–0.18990 (1.00%) |
| 3.5 | release ≥ 0.18 | `mos_ss_res_bcs_cap_bcs_125_3V` | 0.27210 | 0.0921 | 0.27210–0.28090 (0.88%) | 0.27210–0.28090 (0.88%) |
| 3.5 | release ≤ 0.37 | `mos_ff_res_wcs_cap_wcs_m40_3p6V` | 0.30990 | 0.0601 | 0.29385–0.30385 (1.00%) | 0.29385–0.30990 (1.61%) |
| 24.4 | assertion ≥ 0.11 | `mos_ss_res_wcs_cap_wcs_125_3V` | 0.14420 | 0.0342 | 0.14420–0.15400 (0.98%) | 0.14420–0.15400 (0.98%) |
| 24.4 | assertion ≤ 0.25 | `mos_ff_res_wcs_cap_wcs_m40_3p6V` | 0.18940 | 0.0606 | 0.17940–0.18940 (1.00%) | 0.17940–0.18940 (1.00%) |
| 24.4 | release ≥ 0.18 | `mos_ss_res_bcs_cap_bcs_125_3V` | 0.25860 | 0.0786 | 0.25860–0.26840 (0.98%) | 0.25860–0.26840 (0.98%) |
| 24.4 | release ≤ 0.37 | `mos_ff_res_wcs_cap_wcs_m40_3p6V` | 0.34780 | 0.0222 | 0.32780–0.34280 (1.50%) | 0.32780–0.34780 (2.00%) |
| 50 | assertion ≥ 0.11 | `mos_ss_res_wcs_cap_wcs_125_3V` | 0.12990 | 0.0199 | 0.13480–0.13980 (0.50%) | 0.12990–0.13980 (0.99%) |
| 50 | assertion ≤ 0.25 | `mos_fs_res_wcs_cap_wcs_m40_3p6V` | 0.18530 | 0.0647 | 0.17550–0.18530 (0.98%) | 0.17550–0.18530 (0.98%) |
| 50 | release ≥ 0.18 | `mos_ss_res_bcs_cap_bcs_125_3V` | 0.24560 | 0.0656 | 0.24560–0.25560 (1.00%) | 0.24560–0.25560 (1.00%) |
| 50 | release ≤ 0.37 | `mos_fs_res_wcs_cap_wcs_m40_3p6V` | 0.36790 | 0.0021 | 0.34850–0.36790 (1.94%) | 0.34850–0.36790 (1.94%) |

The binding edge is the release ceiling at 50 MHz. The largest confirmed
release upper edge there is 0.36790 at `mos_fs_res_wcs_cap_wcs_m40_3p6V`,
0.0021 `T_ref` (42 ps) under 0.37 on both signs. That is above the 0.36280
measured at DR-021's estimated extremum, `mos_ff_res_wcs_cap_wcs_m40_3p6V`. An
upper edge is the narrowest tested width that switched, so this ordering
reflects where widths were placed. RECORD-012's Gear runs at 0.36450 at the FS
corner aborted after LOCK had switched and bound nothing. Every 50 MHz row has
a confirmed release upper edge at or below 0.36790 and a confirmed assertion
lower edge at or above 0.12990, so no row can miss the release ceiling or the
assertion floor. The other two limits are at least 0.06 `T_ref` from any
confirmed edge.

This record's 80 µs run at 0.34850 gives the FS corner a release lower edge,
so its bracket is 0.34850–0.36790 (1.94%) on both signs. At
`mos_tt_res_wcs_cap_wcs_m40_3p6V`, where the upper edge is 0.36320, the run at
0.34500 held LOCK low for 80 µs and stays open 7 to 10 mV short of the margin
test. The ten release brackets of at most 1% at 50 MHz have upper edges of
0.27440 or less, so none is near the ceiling.

## Remaining measurements

- **50 MHz.** 227 rows have an assertion width and 201 a release width that did
  not switch, ends with enough margin and lacks 40 µs of confirming
  continuation. Most ran for 48 µs. Re-running those widths for 80 µs is the
  next step at 50 MHz. All six traces of that kind in job `w00` settled. They
  settle only under the checkpoint-drift call. Ten 80 to 100 µs decks took
  2,884 s as one job; RECORD-007's 80 µs jobs took 1,637 to 2,409 s for 8 to
  10 decks.
- **3.5 MHz.** 262 rows have a release width that fails the margin test. The
  ripple bound is 0.23 to 0.70 V there and the checkpoint-drift call changes
  nothing. 72 rows have a release width whose resolved decay time exceeds
  40 µs. A margin taken from the measured VWIN minimum of each checkpoint, in
  place of the ripple bound, is a candidate that needs its own validation.
- **A ruling on the 41 rows** held only by an unsettled or aborted attempt.
  The three additional rows with solver conflicts need tolerance convergence.
- **A bracket of at most 1% at the release ceiling.** The margin test is at its
  limit at the cold FF extremum at 50 MHz. A run that starts VWIN just inside
  the threshold would let the moving-away test decide those widths.
- **Validation of the checkpoint-drift call beyond recorded time**, for example
  runs of several hundred µs at widths within 1% of a trip at -40 °C `res_wcs`
  corners, and the tolerance convergence check.
- One-sided brackets: a release lower edge is absent on 100 rows at 3.5 MHz,
  35 at 24.4 MHz and 256 at 50 MHz; an assertion upper edge on 92, 23 and 198.

## Reproduction and provenance

- DUT, PFD, model and OSDI bytes as in RECORD-012. Every staged request matched
  the [manifest](../corners/staged_pdk.sha256.csv), and the collector matched
  every receipt's model and OSDI hashes to it. Candidate snapshot SHA-256
  `cfa49ac8e559f8489e7a8ce86d9f87c38d3b2c3484d40c82fd211e8ee244512d`, PFD export
  `8b5ae8e272b9607baceee735f7fbf8d83c5d02d48c061bf0d1b6ef5c137bd888`.
- PDK ihp-sg13g2 revision `5cccb161f7492697cfa52eb14dc03beb00bdca9e`, resting on
  the manifest match as in RECORD-007. The submitting host reports the tree as
  fetched release 0.3.0.
- ngspice 47 on the Spot batch fleet, klt 0.10.9 runner, client klt
  0.10.19.dev27+g613616fd7ee7.
- Run 2027-01-01 UTC. [Checkpoints](../corners/sustained-r14/checkpoints.csv.gz)
  (new runs only), [observations](../corners/sustained-r14/observations.csv)
  and [grid](../corners/sustained-r14/trips.csv) (cumulative),
  [request and receipt archive](../corners/sustained-r14/requests-and-receipts.tar.xz)
  (native waveforms are not archived). Engine reports and job IDs are under
  [reports](../corners/sustained-r14/reports/), named by job.
- The [README](../README.md) gives the replay commands for both grids, the list
  of differences, the prefix check, the margin screen and the reach screen.
