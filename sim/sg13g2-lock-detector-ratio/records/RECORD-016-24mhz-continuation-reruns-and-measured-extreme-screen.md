# RECORD-016: 24.4 MHz reruns of forecast widths, and a margin screen on the measured VWIN extreme

## Qualification result

DR-021 remains proposed. The 810-row SG13G2 grid holds 279 passes, 0 measured
misses, 531 unresolved rows and 0 missing rows.

| MHz | Pass | Miss | Unresolved | Missing |
|---:|---:|---:|---:|---:|
| 3.5 | 0 | 0 | 270 | 0 |
| 24.4 | 136 | 0 | 134 | 0 |
| 50 | 143 | 0 | 127 | 0 |

This [grid](../corners/sustained-r16/trips.csv) applies the RECORD-004 settling
rule with the RECORD-013 cycle-boundary call and the RECORD-014
checkpoint-drift bounded call, as the RECORD-015 grid does. No rule changed in
this record. The same checkpoints give:

| Settling calls | Pass | Miss | Unresolved | Missing | Table |
|---|---:|---:|---:|---:|---|
| RECORD-004 | 29 | 0 | 781 | 0 | default replay, see the [README](../README.md) |
| RECORD-004 and cycle-boundary (RECORD-013) | 41 | 0 | 769 | 0 | [trips_record013_calls.csv](../corners/sustained-r16/trips_record013_calls.csv) |
| RECORD-004, cycle-boundary and checkpoint-drift | 279 | 0 | 531 | 0 | [trips.csv](../corners/sustained-r16/trips.csv) |

Changes from the [RECORD-015 grid](../corners/sustained-r15/trips.csv), listed
in [new_run_changes.csv](../corners/sustained-r16/new_run_changes.csv):

- **Verdicts.** 28 rows at 24.4 MHz move from unresolved to pass, at 18
  corners. No other verdict moved, and no row at 3.5 or 50 MHz changed in any
  field.
- **One of the 28 was not forecast and is marginal.** At
  `mos_fs_res_typ_cap_typ_27_3V`, REF leading, the release copy at 0.29000
  passes the final margin test by 0.43 mV. The same copy failed it by 0.48 mV
  on its earlier, shorter run. See
  [Forecast against outcome](#forecast-against-outcome).
- **Edges.** 29 rows at 24.4 MHz change, in 150 graded fields. 17 gain or
  tighten an assertion upper edge (5 new, 12 tightened) and 20 a release lower
  edge (13 new, 7 raised).
- **Without the checkpoint-drift call.** The new runs tighten four assertion
  upper edges under the RECORD-013 calls, through RECORD-004 bounded calls. No
  verdict moves there.

No run removed a confirmed endpoint or produced a miss.

| Grid | Trip | In band | In band and at most 1% wide |
|---|---|---:|---:|
| RECORD-015 | Assertion | 582 | 575 |
| RECORD-015 | Release | 523 | 354 |
| RECORD-016 | Assertion | 587 | 580 |
| RECORD-016 | Release | 536 | 367 |

"In band" counts the grid's `a_grade` and `d_grade` passes. Confirmed edges in
the RECORD-016 grid, of 270 rows per frequency:

| MHz | Assertion lower | Assertion upper | Assertion ≤ 1% | Release lower | Release upper | Release ≤ 1% |
|---:|---:|---:|---:|---:|---:|---:|
| 3.5 | 266 | 178 | 174 | 170 | 270 | 58 |
| 24.4 | 263 | 252 | 242 | 248 | 232 | 160 |
| 50 | 270 | 168 | 164 | 156 | 270 | 149 |

The smallest measured lower bound on separation is unchanged: 2.010 ns at
`mos_ss_res_bcs_cap_bcs_125_3V`, 50 MHz, REF leading, against 1.472 ns. That
row is unresolved. Among the 136 passes at 24.4 MHz the smallest is still
4.332 ns at `mos_sf_res_bcs_cap_bcs_125_3V`, FB leading, against 1.177 ns, and
the pass with the least margin over its own limit is
`mos_ss_res_typ_cap_typ_125_3V`, FB leading: 4.537 ns against 1.622 ns. Among
the 28 new passes the smallest is 4.426 ns at `mos_fs_res_bcs_cap_bcs_125_3V`,
REF leading, against 1.351 ns. The 50 MHz passes are those of RECORD-015.

26 unresolved rows have four confirmed edges in band, both brackets at most
1% wide, the separation met and the floor, steady and reach flags set, and are
blocked only by unsettled or aborted attempts at other widths: 5 at 3.5 MHz,
19 at 24.4 MHz and 2 at 50 MHz. RECORD-015 counted 37 (5, 30 and 2). Eleven of
its 24.4 MHz rows pass now and no row joined the list. Three more rows meet
those tests and also have conflicting LOCK states across solver settings at
50 MHz, as in [RECORD-014](RECORD-014-checkpoint-drift-call-and-unlaunched-widths.md#solver-conflicts).
No run in this record touches those widths.

## What ran

All runs use `--stim pfd --trace --gear --pwl --trtol 1 --split-signs`, one deck
per PFD polarity, at 24.4 MHz, with the RECORD-012 DUT, PFD, models and OSDI
bytes.

| Jobs | Corners | Widths | Run length | Deck timeout | Decks |
|---|---:|---:|---:|---:|---:|
| `y00`-`y04` | 18 | 29 | 74 to 90 µs | 3,300 s | 58 |

Every width is a repeat: 15 assertion widths and 14 release widths. Each had
one earlier run, of 60.2 or 70.1 µs, in RECORD-006 to RECORD-012. The
[RECORD-015 continuation screen](../corners/sustained-r15/continuation_screen.csv)
lists 65 copies at 24.4 MHz that are open only for want of confirming
continuation, and forecasts 27 rows at 18 corners to pass if they are
confirmed. The 29 widths are every open width of those 27 rows. Each ran on
both signs for 9.9 to 10.0 µs beyond the longer forecast length of its two
signs: two whole 4 µs checkpoints and part of a third.

**Correction to RECORD-015.** That record says the 29 widths need 52 to 80 µs.
They need 64.2 to 80.2 µs. The 52 µs figure is the shortest need among all 65
open copies, and belongs to a copy whose row the screen does not forecast to
pass. The published screen table was right; only the sentence was wrong.

All 58 decks completed: no abort, no timeout and no lost job. The PFD drive
check passed on all 118,046 observed cycles. The decks took 629 to 1,481 s
each, at most 12 per 16-vCPU instance, and the jobs 1,126 to 1,496 s.

| 24.4 MHz sign-traces | Count | Settled | Switched |
|---|---:|---:|---:|
| Discharged start, assertion width | 30 | 30 | 0 |
| Charged start, release width | 28 | 26 | 0 |

| Supporting call | Discharged | Charged |
|---|---:|---:|
| Checkpoint-drift bounded call, confirmed over 40 µs | 18 | 26 |
| RECORD-004 bounded call, confirmed over 40 µs | 6 | 0 |
| RECORD-004 bounded call, final margin by checkpoint drift | 6 | 0 |
| Not settled: final VWIN margin insufficient | 0 | 2 |

Every copy ends on the rail it started on, with no rail change and no
contradicted call. The largest resolved decay time on a settled trace is
7.16 µs. The recorded continuation after the supporting call is 47.95 to
55.98 µs (median 51.97 µs). Six assertion copies settle by a RECORD-004
bounded call and do not need the checkpoint-drift call. All 26 settled
release copies need it.

The 18 corners are 15 at 125 °C and 3 at 27 °C. Twelve are `res_wcs` corners.
None is at -40 °C.

### Planned and not run

[unlaunched_points.csv](../corners/sustained-r16/unlaunched_points.csv) lists
22 planned widths that did not run, with a header row and the job name in
front.

- `x24`, `x26` and `x27`: the 16 widths at eight corners at 50 MHz that
  RECORD-015 left unlaunched, forecast to add eight passes.
- `v00`: six widths at six -40 °C `res_wcs` corners at 24.4 MHz, for 160 µs.
  They were chosen to test the checkpoint-drift call over a longer recorded
  time at the corners where the issue asks for the settling rule to be
  validated. This record adds no evidence there.

### Fleet attempts

[fleet_attempts.csv](../corners/sustained-r16/fleet_attempts.csv) lists every
launch attempt with its fleet job ID and outcome.

- **14:52 to 15:03 UTC.** Nine requests were submitted side by side: the five
  24.4 MHz jobs, the three 50 MHz jobs and `v00`. Four were refused with
  `batch_no_capacity` after the 600 s capacity wait. On the other five the
  launch call timed out after 900 s with the outcome unknown
  (`batch_launch_unknown`); `v00` had been refused once before that.
- **15:11 UTC.** The four refused requests were resubmitted together. All four
  launch calls timed out after 900 s.
- Each of these 13 fleet jobs was withdrawn with `klt sim --cancel`, and every
  cancel reported the job cancelled. A fleet listing at 15:17 showed none of
  their IDs, with 384 of the 1,024 shared vCPU in use.
- **From 15:21 UTC** the five 24.4 MHz jobs were launched from two queues, one
  launch per queue at a time, with `--submit-only`, and collected with
  `--attach`. The launches succeeded at 15:31, 15:46, 15:47, 15:50 and 15:55,
  and the last job returned at 16:21. The staged requests of `y01` and `y03`
  carried `batch.launch_timeout_s: 1800` for these launches. It is a client
  setting and is not in the archived requests.

The 50 MHz jobs and `v00` were not relaunched, for lack of time in the
session. The cause of the refusals was not isolated. Each waiting launch holds
a reservation of up to 32 vCPU against the shared budget, so nine side by side
may have refused one another. Nothing ran on the submitting host.

## Forecast against outcome

The [continuation screen](RECORD-015-50mhz-continuation-reruns.md#continuation-screen)
forecasts what a rerun shows if a copy stays where its earlier run ended.

| Forecast | Rerun | Outcome |
|---|---:|---|
| Open copy settles when run past the forecast length | 46 | all 46 settled |
| Row passes once its open copies are confirmed | 27 | all 27 pass |
| Copy not listed: settled already | 9 | all 9 settled again |
| Copy not listed: failed the final margin test | 3 | 2 fail again, 1 passes |

Splitting the signs reran 12 copies that the screen does not list. The one
that now passes completes a row the screen did not forecast:
`mos_fs_res_typ_cap_typ_27_3V`, REF leading.

| Release copy, REF leading | Run | Last checkpoint | VWIN mean from the threshold | Final margin left |
|---|---:|---:|---:|---:|
| `mos_fs_res_typ_cap_typ_27_3V`, 0.29000 | 70.1 µs | 44 cycles | 102.1 mV | -0.48 mV |
| | 88.2 µs | 92 cycles | 101.8 mV | +0.43 mV |
| `mos_ss_res_wcs_cap_wcs_125_3V`, 0.27070 | 60.2 µs | 95 cycles | 96.9 mV | -0.26 mV |
| | 90.2 µs | 43 cycles | 96.9 mV | -1.50 mV |
| `mos_tt_res_wcs_cap_wcs_125_3p3V`, 0.27930 | 70.1 µs | 44 cycles | 104.7 mV | -2.66 mV |
| | 88.2 µs | 92 cycles | 104.8 mV | -1.42 mV |

"Final margin left" is the VWIN margin after projected travel, ripple and
guard at the last checkpoint; the test needs it positive. Each copy's VWIN
mean ended within 0.3 mV of where its earlier run ended. The margins changed
because the run ended at a different point within a 4 µs checkpoint.
The projected travel has a floor of `DRIFT_RES · TAU_MAX · f_ref / span`,
where the span is the length of the last checkpoint in cycles: 2.22 mV over
44 cycles and 1.06 mV over 92.

So the unforecast pass is decided by 0.43 mV and by where its run stopped. It
is a pass under the unchanged rule, and the grid counts it. It is also
evidence that the rule's verdict on a copy this close to the margin limit
depends on run length modulo the checkpoint length, which the ruling on the
settling calls should take into account. The three rows are listed under
[Remaining measurements](#remaining-measurements).

As in RECORD-015, the forecast itself is a narrow test. Every rerun repeats
the first 60 or 70 µs of a saved run with the same deck settings, and the
resolved decay times are 7.16 µs or less.

**Still open after this record.**
[continuation_screen.csv](../corners/sustained-r16/continuation_screen.csv) is
the screen of the checkpoints through RECORD-016.

| MHz | Open copies | Widths | Corners | Rows passing | Rows passing if confirmed |
|---:|---:|---:|---:|---:|---:|
| 3.5 | 23 | 13 | 13 | 0 | 0 |
| 24.4 | 19 | 11 | 10 | 136 | 136 |
| 50 | 136 | 72 | 49 | 143 | 151 |

The screen now forecasts no further row at 24.4 MHz. The eight at 50 MHz are
at the eight unlaunched corners.

## Margin screen on the measured VWIN extreme

No row passes at 3.5 MHz, and 262 of its 270 rows have a release width that
fails the margin test (RECORD-014). The test takes the two-cycle VWIN mean and
subtracts a worst-case ripple, `i_max · t_ERR / C_WIN_MIN`: the charge the
largest current could move during one error pulse, on the smallest window
capacitance. At 3.5 MHz that allowance is 0.23 to 0.70 V.

Each checkpoint already records the smallest and largest VWIN reached during
it. `margin_screen.py --measured-extreme` screens a candidate margin that
takes this measured extreme, on the side of the flipping threshold, in place
of the mean less the ripple allowance. The projected travel and the 50 mV
guard are unchanged. Like the [margin screen](RECORD-014-checkpoint-drift-call-and-unlaunched-widths.md),
it applies the test alone to every cycle-flat checkpoint of a completed,
drive-verified copy that is still on its starting rail, and then looks at the
recorded continuation. A passing checkpoint that is followed by a rail change
would contradict the candidate.

The option is opt-in. It grades no trip and no grid reads it. Without it the
margin screen's output is unchanged.

[margin_screen_measured_extreme.csv](../corners/sustained-r16/margin_screen_measured_extreme.csv)
is the candidate screen of the checkpoints through RECORD-016, and
[margin_screen.csv](../corners/sustained-r16/margin_screen.csv) the present
test on the same checkpoints.

| Continuation | Sign-traces | Cycle-flat checkpoints | Pass the present test | Pass the candidate |
|---|---:|---:|---:|---:|
| Holds the rail to the end of the trace | 2,557 | 28,628 | 21,847 | 25,811 |
| Leaves the rail later | 42 | 65 | 0 | 0 |

| MHz | Checkpoints that hold | Pass, present | Pass, candidate | Checkpoints that leave | Closest, present | Closest, candidate |
|---:|---:|---:|---:|---:|---:|---:|
| 3.5 | 6,755 | 3,461 | 6,146 | 21 | -282.9 mV | -36.2 mV |
| 24.4 | 11,528 | 9,365 | 10,382 | 15 | -66.5 mV | -46.4 mV |
| 50 | 10,345 | 9,021 | 9,283 | 29 | -59.2 mV | -40.1 mV |

"Closest" is the largest margin left on a checkpoint whose copy later leaves
the rail; a positive value would be a contradiction. No checkpoint that passes
either test is followed by a rail change. At 3.5 MHz the candidate passes every
one of the 3,031 cycle-flat checkpoints at -40 °C (852 of them at `res_wcs`
corners) and 3,115 of 3,724 elsewhere.

**Limits.** This is a screen of recorded traces, and it supports less than
the counts suggest.

- **The guard carries the result.** Under the candidate the closest
  later-switching checkpoint at each frequency falls short by 36 to 46 mV,
  less than the 50 mV guard. Without the guard those checkpoints would pass
  with 4 to 14 mV to spare, and the candidate would be contradicted. The
  present test falls short by 59 mV or more and is not contradicted even
  without the guard.
- **A measured extreme is what one trace did.** It is no bound on ripple under
  a different pulse width, supply or solver setting, and the checkpoint
  records it from solver time points.
- **Recorded time only.** The recorded time after a passing checkpoint reaches
  134 µs at most. The 40 µs decay bound is still assumed.
- **No grade and no row forecast.** The screen counts checkpoints. It does not
  say how many rows at 3.5 MHz would pass under the candidate; that needs the
  candidate inside the settling rule, with the 40 µs confirmation and every
  grade change reported.

The candidate is a direction for the 3.5 MHz margin test and no more. Adopting
it needs its own validation and a ruling, like the checkpoint-drift call.

## Checks against recorded continuations

The three RECORD-014 screens were rerun on the checkpoints through RECORD-016.
They use the traces that the calls grade and cover recorded time only.

| Call | Prefix calls | At -40 °C `res_wcs` | Contradicted by the continuation |
|---|---:|---:|---:|
| Moving away at a checkpoint | 22,301 | 2,153 | 0 |
| Bounded, confirmed over 40 µs | 4,508 | 527 | 0 |
| Moving away at a cycle boundary | 2,492 | 0 | 0 |
| Checkpoint-drift bounded, confirmed over 40 µs | 1,237 | 76 | 0 |
| Bounded, final margin by checkpoint drift | 238 | 0 | 0 |
| All | 30,776 | 2,756 | 0 |

Of 78,536 prefixes, 4,238 sit on a clean rail that the continuation later
leaves. The rule calls none of those settled. The calls that depend on the
checkpoint-drift test rise from 1,310 to 1,475: 958 at 24.4 MHz and 517 at
50 MHz. The 233 at -40 °C, 76 of them at `res_wcs` corners, are unchanged,
because no rerun is at such a corner.
[prefix_check.csv](../corners/sustained-r16/prefix_check.csv) gives the counts
by frequency, corner class and call.

The new traces all hold their rail, so the 42 sign-traces that leave it and
their smallest shortfall under the present test, 59 mV, are those of
RECORD-014.

The [reach screen](../corners/sustained-r16/settle_reach.csv) is unchanged.
The largest `reach_low_frac` of a fitted release trip is 0.0096, at
`mos_fs_res_wcs_cap_wcs_m40_3p6V`, 50 MHz.

**Limits.** These runs extend the evidence and do not change its kind.

- The checkpoint-drift call is still tested only against recorded time. The
  longest new trace is 90 µs.
- The reruns add no -40 °C corner. The six `v00` widths planned for the
  -40 °C `res_wcs` corners did not run.
- The 40 µs bound on the decay time is still assumed. Each call checks it
  against its own trace's resolved decay.
- The thresholds come from the balance-estimate decks, one measurement per
  corner.

## Worst measured corners at each band edge

From the RECORD-016 grid. An edge value is the confirmed edge nearest the
limit. A bracket is given for each sign with its width in percent of `T_ref`.

| MHz | Band edge | Worst measured corner | Edge value | Distance to the limit | FB leading | REF leading |
|---:|---|---|---:|---:|---|---|
| 3.5 | assertion ≥ 0.11 | `mos_ss_res_wcs_cap_wcs_125_3V` | 0.16670 | 0.0567 | 0.16670–NA | 0.16670–NA |
| 3.5 | assertion ≤ 0.25 | `mos_ff_res_wcs_cap_wcs_m40_3p6V` | 0.18990 | 0.0601 | 0.17990–0.18990 (1.00%) | 0.17990–0.18990 (1.00%) |
| 3.5 | release ≥ 0.18 | `mos_ss_res_bcs_cap_bcs_125_3V` | 0.27210 | 0.0921 | 0.27210–0.28090 (0.88%) | 0.27210–0.28090 (0.88%) |
| 3.5 | release ≤ 0.37 | `mos_ff_res_wcs_cap_wcs_m40_3p6V` | 0.30990 | 0.0601 | 0.29385–0.30385 (1.00%) | 0.29385–0.30990 (1.61%) |
| 24.4 | assertion ≥ 0.11 | `mos_ss_res_wcs_cap_wcs_125_3V` | 0.14420 | 0.0342 | 0.14420–0.15320 (0.90%) | 0.14420–0.15320 (0.90%) |
| 24.4 | assertion ≤ 0.25 | `mos_ff_res_wcs_cap_wcs_m40_3p6V` | 0.18940 | 0.0606 | 0.17940–0.18940 (1.00%) | 0.17940–0.18940 (1.00%) |
| 24.4 | release ≥ 0.18 | `mos_ss_res_bcs_cap_bcs_125_3V` | 0.25860 | 0.0786 | 0.25860–0.26840 (0.98%) | 0.25860–0.26840 (0.98%) |
| 24.4 | release ≤ 0.37 | `mos_ff_res_wcs_cap_wcs_m40_3p6V` | 0.34780 | 0.0222 | 0.32780–0.34280 (1.50%) | 0.32780–0.34780 (2.00%) |
| 50 | assertion ≥ 0.11 | `mos_ss_res_wcs_cap_wcs_125_3V` | 0.12990 | 0.0199 | 0.13480–0.13980 (0.50%) | 0.12990–0.13980 (0.99%) |
| 50 | assertion ≤ 0.25 | `mos_fs_res_wcs_cap_wcs_m40_3p6V` | 0.18530 | 0.0647 | 0.17550–0.18530 (0.98%) | 0.17550–0.18530 (0.98%) |
| 50 | release ≥ 0.18 | `mos_ss_res_bcs_cap_bcs_125_3V` | 0.24560 | 0.0656 | 0.24560–0.25560 (1.00%) | 0.24560–0.25560 (1.00%) |
| 50 | release ≤ 0.37 | `mos_fs_res_wcs_cap_wcs_m40_3p6V` | 0.36790 | 0.0021 | 0.34850–0.36790 (1.94%) | 0.34850–0.36790 (1.94%) |

One corner of this table was rerun: `mos_ss_res_wcs_cap_wcs_125_3V`, the worst
corner of the assertion floor. At 24.4 MHz its assertion bracket narrows from
0.14420–0.15400 to 0.14420–0.15320 on both signs, and its FB-leading row
passes. Its REF-leading row stays unresolved: the release copy at 0.27070 is
one of the two that fail the final margin test. Every other entry is that of
RECORD-015. The binding edge is still the release ceiling at 50 MHz, 0.0021
`T_ref` (42 ps) under 0.37 at `mos_fs_res_wcs_cap_wcs_m40_3p6V`, with a bracket
1.94% wide on both signs. Across the 136 passes at 24.4 MHz the assertion
brackets lie between 0.14420 and 0.17890 and the release brackets between
0.26070 and 0.31930.

## Remaining measurements

- **50 MHz, unlaunched.** The 16 widths of `x24`, `x26` and `x27` in
  [unlaunched_points.csv](../corners/sustained-r16/unlaunched_points.csv) are
  still forecast to add eight passes.
- **-40 °C `res_wcs`, unlaunched.** The six `v00` widths, for 160 µs at
  24.4 MHz. All 22 rows of that file are ready for `ladder-build --points`
  once the job column and header are dropped.
- **24.4 MHz.** 134 rows are unresolved and the screen forecasts none of them
  to pass on continuation alone. A release lower edge is absent on 22 rows and
  an assertion upper edge on 18. 19 rows meet every numeric test and are held
  by an unsettled or aborted attempt at another width.
- **Three release copies within 3 mV of the margin limit**, in the table
  under [Forecast against outcome](#forecast-against-outcome). Rerunning the
  same width for a different length moves the margin by about 1 mV either
  way. The REF-leading rows at `mos_ss_res_wcs_cap_wcs_125_3V` and
  `mos_tt_res_wcs_cap_wcs_125_3p3V` need a release width further from the
  trip, or the ruling below.
- **3.5 MHz.** Unchanged from RECORD-014. 262 rows have a release width that
  fails the margin test and 72 one whose resolved decay time exceeds 40 µs.
  The measured-extreme candidate needs to be put inside the settling rule as
  an opt-in call, validated and ruled on before any grade uses it.
- **50 MHz, other rows**, and **a bracket of at most 1% at the release
  ceiling**: as in RECORD-015.
- **Validation of the checkpoint-drift call beyond recorded time**, and at
  -40 °C `res_wcs` corners. A 24.4 MHz deck took 8.5 to 17.7 s of fleet time
  per simulated µs here, at hot and room-temperature corners, so one job under
  the 3,600 s ceiling reaches about 200 µs at the slowest of those rates. The
  fleet's `simlong` image profile has a 7,200 s ceiling and was not used here.
- **Rulings**: which set of settling calls gives the grid of record, whether a
  verdict may turn on the length of the last checkpoint, and the 26 rows held
  only by an unsettled or aborted attempt at another width. The three rows
  with solver conflicts need the tolerance convergence check.
- One-sided brackets at the other frequencies are those of RECORD-015: a
  release lower edge is absent on 100 rows at 3.5 MHz and 114 at 50 MHz, an
  assertion upper edge on 92 and 102.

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
  0.10.19.dev89+g06bb4cc12fd0. Instances were `m6i.4xlarge` and `c7i.4xlarge`.
- Run 2027-01-01 UTC. [Checkpoints](../corners/sustained-r16/checkpoints.csv.gz)
  (new runs only), [observations](../corners/sustained-r16/observations.csv)
  and [grid](../corners/sustained-r16/trips.csv) (cumulative),
  [request and receipt archive](../corners/sustained-r16/requests-and-receipts.tar.xz)
  (native waveforms are not archived). Engine reports and job IDs are under
  [reports](../corners/sustained-r16/reports/), named by job.
- The [README](../README.md) gives the replay commands for both grids, the
  lists of differences, the continuation screen, the prefix check, both margin
  screens and the reach screen. The bench tests replay the grids, the lists of
  differences and the measured-extreme screen, check the counts of the other
  screens, and recompute the final margins in the table under
  [Forecast against outcome](#forecast-against-outcome).
