# RECORD-017: 160 µs traces at -40 °C `res_wcs` corners, six 50 MHz passes, and the measured-extreme call inside the settling rule

## Qualification result

DR-021 remains proposed. The 810-row SG13G2 grid holds 285 passes, 0 measured
misses, 525 unresolved rows and 0 missing rows.

| MHz | Pass | Miss | Unresolved | Missing |
|---:|---:|---:|---:|---:|
| 3.5 | 0 | 0 | 270 | 0 |
| 24.4 | 136 | 0 | 134 | 0 |
| 50 | 149 | 0 | 121 | 0 |

This [grid](../corners/sustained-r17/trips.csv) applies the RECORD-004 settling
rule with the RECORD-013 cycle-boundary call and the RECORD-014
checkpoint-drift bounded call, as the RECORD-016 grid does. No call of that
grid changed in this record. The same checkpoints give:

| Settling calls | Pass | Miss | Unresolved | Missing | Table |
|---|---:|---:|---:|---:|---|
| RECORD-004 | 29 | 0 | 781 | 0 | default replay, see the [README](../README.md) |
| RECORD-004 and cycle-boundary (RECORD-013) | 42 | 0 | 768 | 0 | [trips_record013_calls.csv](../corners/sustained-r17/trips_record013_calls.csv) |
| RECORD-004, cycle-boundary and checkpoint-drift | 285 | 0 | 525 | 0 | [trips.csv](../corners/sustained-r17/trips.csv) |
| Those three and the measured-extreme candidate | 302 | 0 | 508 | 0 | [trips_measured_extreme_candidate.csv](../corners/sustained-r17/trips_measured_extreme_candidate.csv) |

The last row is not a grid of record. It is the opt-in candidate of
[Measured-extreme margin inside the settling rule](#measured-extreme-margin-inside-the-settling-rule),
published for the ruling that DR-021 asks for.

Changes from the [RECORD-016 grid](../corners/sustained-r16/trips.csv), listed
in [new_run_changes.csv](../corners/sustained-r17/new_run_changes.csv):

- **Verdicts.** Six rows at 50 MHz move from unresolved to pass, one at each
  of six corners. No verdict moved at 3.5 or 24.4 MHz, and no row at 3.5 MHz
  changed in any field.
- **Edges at 50 MHz.** 12 rows change, in 87 graded fields. All 12 gain or
  tighten an assertion upper edge (10 new, 2 tightened) and 11 a release lower
  edge (9 new, 2 raised).
- **Edges at 24.4 MHz.** Five rows change, in 10 graded fields, all at
  -40 °C `res_wcs` corners. Three assertion upper edges tighten by 0.0002
  `T_ref`. Both release lower edges at `mos_ss_res_wcs_cap_wcs_m40_3p3V` rise
  from 0.30970 to 0.31350.
- **Without the checkpoint-drift call.** Under the RECORD-013 calls one row
  passes at 50 MHz, the first there: `mos_sf_res_bcs_cap_bcs_125_3p6V`, FB
  leading. Every copy it needs settles by a RECORD-004 call.

No run removed a confirmed endpoint or produced a miss.

| Grid | Trip | In band | In band and at most 1% wide |
|---|---|---:|---:|
| RECORD-016 | Assertion | 587 | 580 |
| RECORD-016 | Release | 536 | 367 |
| RECORD-017 | Assertion | 597 | 590 |
| RECORD-017 | Release | 545 | 375 |

"In band" counts the grid's `a_grade` and `d_grade` passes. Confirmed edges in
the RECORD-017 grid, of 270 rows per frequency:

| MHz | Assertion lower | Assertion upper | Assertion ≤ 1% | Release lower | Release upper | Release ≤ 1% |
|---:|---:|---:|---:|---:|---:|---:|
| 3.5 | 266 | 178 | 174 | 170 | 270 | 58 |
| 24.4 | 263 | 252 | 242 | 248 | 232 | 162 |
| 50 | 270 | 178 | 174 | 165 | 270 | 155 |

The smallest measured lower bound on separation is unchanged: 2.010 ns at
`mos_ss_res_bcs_cap_bcs_125_3V`, 50 MHz, REF leading, against 1.472 ns. That
row is unresolved. Among the 149 passes at 50 MHz the smallest is 2.086 ns at
`mos_sf_res_bcs_cap_bcs_125_3V`, FB leading, against 1.177 ns, and the pass
with the least margin over its own limit is `mos_ss_res_typ_cap_typ_125_3V`,
FB leading: 2.236 ns against 1.622 ns. Both rows passed before this record.
Among the six new passes the smallest is 2.128 ns at
`mos_sf_res_bcs_cap_bcs_125_3p6V`, FB leading, against 0.982 ns. The 24.4 MHz
passes are those of RECORD-016.

28 unresolved rows have four confirmed edges in band, both brackets at most
1% wide, the separation met and the floor, steady and reach flags set, and are
blocked only by unsettled, aborted or timed-out attempts at other widths: 5 at
3.5 MHz, 21 at 24.4 MHz and 2 at 50 MHz. RECORD-016 counted 26 (5, 19 and 2).
Both rows at `mos_ss_res_wcs_cap_wcs_m40_3p3V` joined at 24.4 MHz, where the
release bracket is now 0.31350–0.32330. At 50 MHz
`mos_sf_res_bcs_cap_bcs_125_3p6V`, FB leading, left the list by passing and
`mos_tt_res_typ_cap_typ_m40_3p3V`, REF leading, joined it. Three more rows meet
those tests and also have conflicting LOCK states across solver settings at
50 MHz, as in [RECORD-014](RECORD-014-checkpoint-drift-call-and-unlaunched-widths.md#solver-conflicts).
No run in this record touches those widths.

## What ran

All runs use `--stim pfd --trace --gear --pwl --trtol 1 --split-signs`, one deck
per PFD polarity, with the RECORD-012 DUT, PFD, models and OSDI bytes.

| Jobs | MHz | Corners | Widths | Run length | Deck timeout | Decks | Completed | Aborted | Timed out |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `v00` | 24.4 | 6 | 6 | 160.2 µs | 3,450 s | 12 | 10 | 1 | 1 |
| `x24`, `x26` | 50 | 6 | 12 | 60.1 or 64.1 µs | 3,000 s | 24 | 23 | 1 | 0 |

These are 18 of the 22 widths that
[RECORD-016 left unlaunched](../corners/sustained-r16/unlaunched_points.csv).
Every width is a repeat of an earlier, shorter run. The PFD drive check passed
on all 111,139 observed cycles of the 33 completed decks: 39,070 at 24.4 MHz
and 72,069 at 50 MHz. It also passed on every cycle that the two aborted decks
reached.

| Sign-traces | Count | Completed | Settled | Switched |
|---|---:|---:|---:|---:|
| 24.4 MHz, discharged start, assertion width | 4 | 3 | 3 | 0 |
| 24.4 MHz, charged start, release width | 8 | 7 | 7 | 0 |
| 50 MHz, discharged start, assertion width | 12 | 12 | 12 | 0 |
| 50 MHz, charged start, release width | 12 | 11 | 11 | 0 |

| Supporting call | 24.4 MHz | 50 MHz |
|---|---:|---:|
| Checkpoint-drift bounded call, confirmed over 40 µs | 7 | 18 |
| RECORD-004 bounded call, confirmed over 40 µs | 3 | 4 |
| RECORD-004 bounded call, final margin by checkpoint drift | 0 | 1 |
| Not settled: aborted | 1 | 1 |
| Not settled: timed out | 1 | 0 |

Every completed copy ends on the rail it started on, with no rail change and
no contradicted call. The largest resolved decay time on a settled trace is
5.08 µs at 24.4 MHz and 3.52 µs at 50 MHz. The recorded continuation after the
supporting call is 124.0 to 136.0 µs at 24.4 MHz and 44.1 to 48.1 µs at
50 MHz.

The completed decks took 2,079 to 3,318 s each at 24.4 MHz, which is 13.0 to
20.7 s of fleet time per simulated µs, and 1,245 to 2,163 s at 50 MHz. Each job
ran 12 decks on one 16-vCPU instance. `v00` took 3,477 s of the 3,600 s job
ceiling.

Three decks did not complete. Each stays in the
[observations](../corners/sustained-r17/observations.csv) as an aborted or
timed-out attempt and settles nothing.

| Copy | Outcome |
|---|---|
| `mos_ff_res_typ_cap_typ_27_3V`, 50 MHz, release width 0.28970, FB leading | ngspice aborted at 1.38 µs, "Timestep too small" at node `xpnb.xed_up.d1`, after 68 observed cycles. The same copy aborted in its earlier 48.1 µs run. |
| `mos_fs_res_wcs_cap_wcs_m40_3V`, 24.4 MHz, assertion width 0.17240, FB leading | ngspice aborted at 31.7 µs, "Timestep too small" at node `xpna.xed_up.d4`, after 772 observed cycles. Its earlier 60.2 µs run completed. |
| `mos_sf_res_wcs_cap_wcs_m40_3V`, 24.4 MHz, release width 0.30340, REF leading | Killed at the 3,450 s deck timeout with no trace written. Its earlier 70.1 µs run completed and is settled. |

The second abort is at a time that the same copy passed when it ran to
60.2 µs, so it is a solver event and no evidence about the detector.

### Planned and not run

[unlaunched_points.csv](../corners/sustained-r17/unlaunched_points.csv) lists
36 planned widths that did not run, with a header row and the job name in
front.

- `x27`: four widths at two corners at 50 MHz,
  `mos_fs_res_wcs_cap_wcs_125_3p3V` and `mos_ss_res_bcs_cap_bcs_m40_3V`. They
  are the last of the widths that RECORD-015 left unlaunched and are forecast
  to add two passes.
- `z00`: 32 release widths at 3.5 MHz, one at each of 32 corners, eight of
  them -40 °C `res_wcs` corners, for 105 to 133 µs. They were planned as a
  first test of the measured-extreme candidate on traces that it was not
  screened on. See [What the candidate still lacks](#what-the-candidate-still-lacks).

### Fleet attempts

[fleet_attempts.csv](../corners/sustained-r17/fleet_attempts.csv) lists every
launch attempt with its fleet job ID and outcome. Each request was submitted
with `--submit-only` and a 600 s capacity wait, at most two waiting at a time,
and collected with `--attach`.

- `v00` launched on its first call. `x24` was refused three times inside its
  capacity wait, once with `batch_concurrency_cap` and twice with
  `batch_no_capacity`, and then launched. `x26` was refused once and then
  launched.
- `x27` was submitted twice and `z00` three times between 18:21 and 19:02 UTC.
  All five attempts used up the 600 s capacity wait on `batch_no_capacity`.
  The refusals report 352 to 512 vCPU running and 480 to 672 vCPU "in flight
  (launches admitted but not yet in the inventory)" against the shared budget
  of 1,024 vCPU.
- Each refused attempt left a submitted job. All five were withdrawn with
  `klt sim --cancel`, and every cancel reported the job cancelled.

The session ended before a further attempt. Nothing was simulated on the
submitting host.

## Forecast against outcome

The [RECORD-016 continuation screen](../corners/sustained-r16/continuation_screen.csv)
forecasts what a rerun shows if a copy stays where its earlier run ended. The
50 MHz runs test it at six of the eight corners where it forecast a pass.

| Forecast at 50 MHz | Rerun | Outcome |
|---|---:|---|
| Open copy settles when run past the forecast length | 22 | all 22 settled |
| Row passes once its open copies are confirmed | 6 | all 6 pass |
| Copy not listed: timed out in its earlier run | 1 | completed and settled |
| Copy not listed: aborted in its earlier run | 1 | aborted again |

Each copy ran 4.0 to 8.0 µs past its forecast length of 52.1 to 60.1 µs. At
each of the six corners the screen forecast one sign to pass, and that sign
passes. The other sign is held by another attempt: a release width that fails
the final margin test at three corners, an aborted release width at two, and a
timed-out assertion width at one.

As before, this is a narrow test. Every rerun repeats the first 48.1 µs of a
saved run with the same deck settings, and the resolved decay times are
3.52 µs or less.

**Still open after this record.**
[continuation_screen.csv](../corners/sustained-r17/continuation_screen.csv) is
the screen of the checkpoints through RECORD-017.

| MHz | Open copies | Widths | Corners | Rows passing | Rows passing if confirmed |
|---:|---:|---:|---:|---:|---:|
| 3.5 | 23 | 13 | 13 | 0 | 0 |
| 24.4 | 14 | 9 | 8 | 136 | 136 |
| 50 | 114 | 60 | 43 | 149 | 151 |

The two rows at 50 MHz are the FB-leading rows at the two `x27` corners. The
screen forecasts no further row at 24.4 MHz.

## 160 µs traces at -40 °C `res_wcs` corners

The issue asks for the settling rule to be validated at cold, high-resistance
corners from observed relaxation or sustained near-trip traces. Every bounded
call assumes that a copy's decay time is at most 40 µs. Until now the longest
recorded time after a call at a -40 °C `res_wcs` corner was 60 µs for a
checkpoint-drift call and 96 µs for a RECORD-004 bounded call.

`v00` reruns six widths for 160.2 µs at 24.4 MHz, at six of the 15 -40 °C
`res_wcs` corners. Each width is the confirmed edge on the held side of its
bracket, or became that edge in this record, so a width at which the other
rail is confirmed lies 0.98% to 2.00% of `T_ref` away. One of the six corners
is a worst corner of a band edge: `mos_ff_res_wcs_cap_wcs_m40_3p6V`, at the 24.4 MHz
release ceiling.

Ten of the 12 sign-traces completed. "Supporting call" is the end of the
checkpoint whose call settles the copy. "Projected travel" is the travel that
the checkpoint-drift call allows from that checkpoint: the drift over one
checkpoint, continued for 40 µs. "Approach" is the largest movement
of a later checkpoint mean toward the flipping threshold. "Margin at end" is
the distance of the last VWIN mean from that threshold.

| Corner | Width | Leading | Supporting call | Recorded after it | Projected travel | Approach | Margin at end | Resolved decay |
|---|---|---|---:|---:|---:|---:|---:|---:|
| `mos_ff_res_wcs_cap_wcs_m40_3p6V` | release 0.32780 | FB | 24.1 µs | 136.0 µs | 16.59 mV | 0.81 mV | 141.0 mV | 3.60 µs |
| | | REF | 24.1 µs | 136.0 µs | 16.70 mV | 0.81 mV | 140.5 mV | 3.60 µs |
| `mos_sf_res_wcs_cap_wcs_m40_3V` | release 0.30340 | FB | 28.2 µs | 132.0 µs | 13.78 mV | 0.77 mV | 115.0 mV | 3.93 µs |
| | | REF | timed out | | | | | |
| `mos_ss_res_wcs_cap_wcs_m40_3V` | release 0.30280 | FB | 28.2 µs | 132.0 µs | 14.96 mV | 0.83 mV | 115.2 mV | 4.00 µs |
| | | REF | 28.2 µs | 132.0 µs | 14.98 mV | 0.83 mV | 115.1 mV | 4.00 µs |
| `mos_ss_res_wcs_cap_wcs_m40_3p3V` | release 0.31350 | FB | 32.2 µs | 128.0 µs | 3.35 mV | 0.18 mV | 95.5 mV | 3.81 µs |
| | | REF | 36.2 µs | 124.0 µs | 1.17 mV | 0.06 mV | 94.4 mV | 3.80 µs |
| `mos_fs_res_wcs_cap_wcs_m40_3V` | assertion 0.17240 | FB | aborted at 31.7 µs | | | | | |
| | | REF | 24.1 µs | 136.0 µs | 59.21 mV | 4.93 mV | 124.4 mV | 5.08 µs |
| `mos_sf_res_wcs_cap_wcs_m40_3p3V` | assertion 0.17380 | FB | 24.1 µs | 136.0 µs | 71.81 mV | 5.78 mV | 135.1 mV | 4.97 µs |
| | | REF | 24.1 µs | 136.0 µs | 70.98 mV | 5.70 mV | 136.3 mV | 4.96 µs |

The seven release copies settle by the checkpoint-drift call and the three
assertion copies by a RECORD-004 bounded call. For the assertion copies the
projected travel is computed the same way, for comparison; their call does not
use it.

- **No trace left its rail** in 160 µs, and no settled prefix of any trace is
  contradicted by its continuation: 232 prefix calls on the ten traces.
- **The travel after the supporting call is 4.9% to 8.3% of the projected
  travel.** That is what one exponential with the resolved decay time gives.
  With a 4.0 µs decay and 4.0 µs checkpoints, the travel still to come is 0.58
  of the last checkpoint's drift, and the call projects ten times that drift.
- **Nothing slower appears.** Over the last 80 µs of every trace the
  checkpoint means of VWIN differ by less than 1 µV.
- **The earlier, shorter runs made the same call.** Five of the ten copies
  were already settled after 70 or 80 µs, and their 160 µs runs have the
  supporting call at the same checkpoint. The other five lacked only
  confirming continuation and now have 124 to 136 µs of it.

**Limits.** The runs cover six of 15 -40 °C `res_wcs` corners, one width each,
at 24.4 MHz only, and the checkpoint-drift call at four of the six. They record 3.1 to 3.4 times the assumed 40 µs bound after
the supporting call and no more. They show a single fast decay at these widths.
They do not show it for a width closer to the trip than these, and no long
trace exists at such a corner at 3.5 or 50 MHz. The measured-extreme candidate
gives the same observation as the grid's calls on all ten traces, so these
runs test the checkpoint-drift call and not the candidate.

## Measured-extreme margin inside the settling rule

RECORD-016 screened a candidate for the margin test and asked for it to be
put inside the settling rule as an opt-in call, with validation that does not
rest on the guard. `sustained.py replay --measured-extreme` does that. It
needs `--checkpoint-drift`, and without it every replay above is unchanged.

**The call.** The checkpoint-drift call (RECORD-014) accepts a checkpoint
whose adjacent two-cycle VWIN means show no resolved change when the VWIN mean
lies further from the flipping threshold than the travel projected from one
checkpoint of drift, plus a worst-case ripple `i_max · t_ERR / C_WIN_MIN`,
plus the 50 mV guard. Where that margin fails, the candidate measures the
margin from the extreme VWIN that the checkpoint itself recorded on the side
of the flipping threshold, and allows the same projected travel and guard.
Nothing else differs. A candidate call must still have a measured decay of at
most 40 µs on the final rail, no later mean beyond its projected travel and
40 µs of recorded continuation, and a run whose last margin passes only by
the candidate cannot be settled by a moving-away call.

**Existing calls come first.** A copy that a RECORD-004, cycle-boundary or
checkpoint-drift call settles keeps that call, its evidence and its
confirmation time. Replay tries the candidate only after every one of them.
An observation that depends on the candidate says so in its evidence
(`measured-extreme bounded call confirmed over 40 us`, or an existing call
with `final margin by measured extreme`).

**Grade changes.** The issue asks that a changed rule keep the existing replay
checks and report the grade changes. The three replays above are unchanged,
and the bench tests still compare each with its committed table.
[measured_extreme_changes.csv](../corners/sustained-r17/measured_extreme_changes.csv)
lists every graded field in which the candidate grid differs from the grid:
470 fields in 171 rows.

| MHz | Pass, grid | Pass, candidate | Observations newly settled | Release lower edges | Release ≤ 1% | Numeric tests met, held by open attempts |
|---:|---:|---:|---:|---:|---:|---:|
| 3.5 | 0 | 0 | 117 | 170 → 197 | 58 → 172 | 5 → 114 |
| 24.4 | 136 | 153 | 93 | 248 → 260 | 162 → 195 | 21 → 33 |
| 50 | 149 | 149 | 3 | 165 → 167 | 155 → 155 | 5 → 5 |

The last column counts the 50 MHz rows with solver conflicts too.

- **Verdicts.** 17 rows at 24.4 MHz move from unresolved to pass, at ten
  corners. All ten are `res_wcs` corners: nine rows at -40 °C, four at 27 °C
  and four at 125 °C. Two are the REF-leading rows at
  `mos_ss_res_wcs_cap_wcs_125_3V` and `mos_tt_res_wcs_cap_wcs_125_3p3V`, whose
  release copies RECORD-016 found within 3 mV of the margin limit. The
  smallest separation among the 17 is 4.816 ns at
  `mos_ss_res_wcs_cap_wcs_125_3V`, REF leading, against 1.772 ns. No verdict
  moves the other way and no edge is removed.
- **No pass at 3.5 MHz.** 117 release observations settle there, all at
  -40 °C or 27 °C, and the count of rows that meet every numeric test rises
  from 5 to 114. Each of those rows is still held by an attempt that is open.
- **Observations.** Of 5,299 observations, 213 settle that did not, each with
  the evidence `measured-extreme bounded call confirmed over 40 us`, no rail
  change, a verified drive and a resolved decay of at most 40 µs. No
  observation that the grid's calls settle differs in any field.
- **What moves without settling.** 255 observations pass the candidate margin
  and lack 40 µs of confirming continuation: 241 at 3.5 MHz, 1 at 24.4 MHz and
  13 at 50 MHz. At 3.5 MHz 21 more now stop at a resolved decay time above
  40 µs and two at a missing per-cycle continuation.

### What rests on the guard and what does not

RECORD-016 found that its margin screen of the candidate was carried by the
guard: without the 50 mV guard, checkpoints that pass the candidate margin are
followed by a rail change. Inside the rule the margin is one of four
conditions. This section asks what the rule's result rests on. On the recorded
traces no settled call needs the guard. The grid's existing observations do.

**Prefix check with and without the guard.** `prefix_check.py
--measured-extreme` cuts every completed, drive-verified trace after each
checkpoint, grades the prefix with the candidate enabled and compares the
call with the recorded continuation. `--candidate-guard 0` removes the guard
from the candidate margin only.

| Rule | Prefix calls | Measured-extreme calls | At -40 °C | At -40 °C `res_wcs` | Contradicted |
|---|---:|---:|---:|---:|---:|
| Grid's calls ([table](../corners/sustained-r17/prefix_check.csv)) | 31,032 | 0 | 0 | 0 | 0 |
| With the candidate ([table](../corners/sustained-r17/prefix_check_measured_extreme.csv)) | 31,766 | 734 | 414 | 121 | 0 |
| With the candidate and no guard ([table](../corners/sustained-r17/prefix_check_measured_extreme_no_guard.csv)) | 32,411 | 1,414 | 685 | 202 | 0 |

The -40 °C columns count the measured-extreme calls. Those calls are 322 at
3.5 MHz, 345 at 24.4 MHz and 67 at 50 MHz with the guard, and 460, 704 and 250
without it. With its guard the candidate leaves the count of every other call
unchanged at every frequency and corner class. Without the guard 35 prefixes
lose a moving-away call, for the reason given below. No count of a
checkpoint-drift call changes.

**What the guard does.**
[margin_screen_measured_extreme.csv](../corners/sustained-r17/margin_screen_measured_extreme.csv)
applies the candidate margin alone to every cycle-flat checkpoint, and
[margin_screen.csv](../corners/sustained-r17/margin_screen.csv) the present
margin.

| Continuation | Sign-traces | Cycle-flat checkpoints | Pass the present margin | Pass the candidate margin |
|---|---:|---:|---:|---:|
| Holds the rail to the end of the trace | 2,590 | 29,279 | 22,461 | 26,441 |
| Leaves the rail later | 42 | 65 | 0 | 0 |

At 3.5 MHz the candidate margin passes 6,146 of 6,755 checkpoints that hold,
against 3,461. Of the 65 that precede a rail change it passes none, and the
closest falls short by 36.2 mV. That is less than the guard. With no guard 23
of the 65 pass, on eight copies, by up to 13.8 mV. 21 of the 23 are at
3.5 MHz.

In each of the 23 cases the copy is off its rail by the end of a checkpoint
that closes at most 28.9 µs after the passing checkpoint. The rule needs 40 µs
on the rail after a call, so it settles no such prefix. Of the 66 prefixes
between those checkpoints and the rail change, the rule with no guard leaves
39 unsettled for a resolved decay above 40 µs and 27 for want of confirming
continuation. The bench tests recompute the 23 checkpoints, the 13.8 mV and
the 28.9 µs from the checkpoints, and check that no settled prefix of those
copies is contradicted and that the rule flags all eight.

The guard still matters. The rule marks each of those 23 margins as a bounded
call, and a bounded call that a rail change follows is a contradicted call.
With no guard the rule therefore reports `earlier settled call contradicted`
on all eight copies and settles nothing on them. The grid's calls settle seven
of the eight on the rail they moved to, so seven observations and 35 settled
prefixes would be lost. With the guard none of the 23 margins passes, and no
trace that changes rail differs in any field.

So on the recorded traces the 40 µs of confirmation keeps every settled
candidate call from a contradiction, with or without the guard. The guard
keeps the candidate margin from passing ahead of a rail change at all, and the
candidate needs it to leave the grid's observations as they are.

**What this does not show.**

- **It is the same set of traces.** The candidate was chosen on the
  checkpoints through RECORD-016. The 36 new sign-traces are the only ones it
  had not seen, and none of them needs it.
- **The margin of the confirmation is 11 µs.** The latest rail change after a
  guard-free pass is complete 28.9 µs later, against 40 µs, on eight copies. A
  copy that left its rail more than 40 µs after such a pass would contradict
  the candidate with no guard. None is recorded. The guard's own margin is
  36.2 mV of its 50 mV.
- **At 3.5 MHz the candidate settles slow copies.** The 117 observations that
  it settles there have resolved decay times up to 39.98 µs, with a median of
  12.7 µs and nine above 30 µs, and 40.9 to 68.9 µs of recorded time after the
  call. At 24.4 and 50 MHz the decay times are at most 6.6 µs. A copy whose
  decay time is near 40 µs has had about one decay time of confirmation.

### What the candidate still lacks

- **A test on traces it was not screened on.** The candidate was designed on
  the checkpoints through RECORD-016, and every count above comes from those
  same traces and the 36 new ones. The 32 `z00` widths were chosen to test its
  forecast on new 3.5 MHz runs. They did not launch.
- **Longer runs at 3.5 MHz.**
  [continuation_screen_measured_extreme.csv](../corners/sustained-r17/continuation_screen_measured_extreme.csv)
  is the candidate's continuation screen of the checkpoints through
  RECORD-017.

  | MHz | Open copies | Widths | Corners | Rows passing | Rows passing if confirmed |
  |---:|---:|---:|---:|---:|---:|
  | 3.5 | 264 | 134 | 112 | 0 | 107 |
  | 24.4 | 8 | 5 | 4 | 153 | 154 |
  | 50 | 125 | 66 | 46 | 149 | 155 |

  The open copies at 3.5 MHz need runs of 85 to 133 µs. The 107 rows are at 58
  corners, 49 of them with both signs. The 3.5 MHz part of this screen is the
  same as in the
  [forecast](../corners/sustained-r17/continuation_forecast_measured_extreme.csv)
  from the checkpoints through RECORD-016, which placed the `z00` widths.


- **A measured extreme is what one trace did.** It is no bound on ripple under
  a different pulse width, supply or solver setting, and the checkpoint
  records it from solver time points.
- **The 40 µs decay bound is still assumed.** No long trace tests it at
  3.5 MHz, where the candidate matters most.
- **A ruling.** The candidate grades nothing until DR-021's decider rules on
  it, as for the checkpoint-drift call.

## Checks against recorded continuations

The three RECORD-014 screens were rerun on the checkpoints through RECORD-017,
under the grid's calls. They use the traces that the calls grade and cover
recorded time only.

| Call | Prefix calls | At -40 °C `res_wcs` | Contradicted by the continuation |
|---|---:|---:|---:|
| Moving away at a checkpoint | 22,301 | 2,153 | 0 |
| Bounded, confirmed over 40 µs | 4,585 | 599 | 0 |
| Moving away at a cycle boundary | 2,492 | 0 | 0 |
| Checkpoint-drift bounded, confirmed over 40 µs | 1,415 | 236 | 0 |
| Bounded, final margin by checkpoint drift | 239 | 0 | 0 |
| All | 31,032 | 2,988 | 0 |

Of 79,230 prefixes, 4,238 sit on a clean rail that the continuation later
leaves. The rule calls none of those settled. The calls that depend on the
checkpoint-drift test rise from 1,475 to 1,654: 1,118 at 24.4 MHz and 536 at
50 MHz. Those at -40 °C rise from 233 to 405, and those at -40 °C `res_wcs`
corners from 76 to 236, through the new traces.
[prefix_check.csv](../corners/sustained-r17/prefix_check.csv) gives the counts
by frequency, corner class and call.

The new traces all hold their rail, so the 42 sign-traces that leave it and
their smallest shortfall under the present margin, 59 mV, are those of
RECORD-014. The longest recorded time after a checkpoint that passes the
present margin is now 136 µs.

The [reach screen](../corners/sustained-r17/settle_reach.csv) gains the fits
at the new edges. The largest `reach_low_frac` of a fitted release trip is
still 0.0096, at `mos_fs_res_wcs_cap_wcs_m40_3p6V`, 50 MHz.

**Limits.**

- The checkpoint-drift call has 124 to 136 µs of recorded time after it at
  four -40 °C `res_wcs` corners at 24.4 MHz. Everywhere else it is tested
  against less, and always against recorded time only.
- The 40 µs bound on the decay time is still assumed. Each call checks it
  against its own trace's resolved decay.
- The thresholds come from the balance-estimate decks, one measurement per
  corner.

## Worst measured corners at each band edge

From the RECORD-017 grid. An edge value is the confirmed edge nearest the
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

No entry changed from RECORD-016. One corner of the table was rerun:
`mos_ff_res_wcs_cap_wcs_m40_3p6V`, the worst corner of the release ceiling at
24.4 MHz. Its release lower edge, 0.32780, held LOCK high for 160 µs on both
signs, so its release brackets stay 1.50% and 2.00% wide. The binding edge is
still the release ceiling at 50 MHz, 0.0021 `T_ref` (42 ps) under 0.37 at
`mos_fs_res_wcs_cap_wcs_m40_3p6V`, with a bracket 1.94% wide on both signs.
Across the 149 passes at 50 MHz the assertion brackets lie between 0.13250 and
0.17240 and the release brackets between 0.24850 and 0.33400. Across the 136
at 24.4 MHz they lie between 0.14420 and 0.17890 and between 0.26070 and
0.31930.

## Remaining measurements

- **Unlaunched.** The four `x27` widths at 50 MHz, forecast to add two passes,
  and the 32 `z00` widths at 3.5 MHz. All 36 rows of
  [unlaunched_points.csv](../corners/sustained-r17/unlaunched_points.csv) are
  ready for `ladder-build --points` once the job column and header are
  dropped. `z00` needs `--timeout 1000` or more per deck and 64 decks.
- **Three decks that did not complete**, in the table under
  [What ran](#what-ran). The 50 MHz release copy at
  `mos_ff_res_typ_cap_typ_27_3V` has now aborted twice on the FB-leading sign
  and needs another width or solver setting. The two 24.4 MHz copies need a
  rerun, and 160 µs at 20.7 s per simulated µs leaves no room under the
  3,600 s job ceiling: use the fleet's `simlong` profile (7,200 s), which was
  not used here, or a shorter run.
- **50 MHz.** 121 rows are unresolved. The screen forecasts two of them to
  pass on continuation alone, at the two `x27` corners. A release lower edge is
  absent on 105 rows and an assertion upper edge on 92.
- **24.4 MHz.** 134 rows are unresolved and the screen forecasts none of them
  to pass on continuation alone. A release lower edge is absent on 22 rows and
  an assertion upper edge on 18. 21 rows meet every numeric test and are held
  by an unsettled, aborted or timed-out attempt at another width.
- **3.5 MHz.** No row passes under the grid's calls. 262 rows have a release
  width that fails the margin test and 72 one whose resolved decay time
  exceeds 40 µs, as in RECORD-014. Under the candidate the open copies need
  runs of 85 to 133 µs at 134 widths, and its
  screen forecasts 107 rows to pass if those copies stay where they ended.
- **Validation of the checkpoint-drift call** at the other 11 -40 °C
  `res_wcs` corners, at 3.5 and 50 MHz, at a width closer to the trip, and
  beyond 136 µs of recorded time.
- **Validation of the measured-extreme candidate** on traces it was not
  screened on, as listed under
  [What the candidate still lacks](#what-the-candidate-still-lacks).
- **Rulings**: which set of settling calls gives the grid of record, whether
  the measured-extreme candidate may grade, whether a verdict may turn on the
  length of the last checkpoint, and the 28 rows held only by an unsettled,
  aborted or timed-out attempt at another width. The three rows with solver
  conflicts need the tolerance convergence check.
- One-sided brackets: a release lower edge is absent on 100 rows at 3.5 MHz,
  22 at 24.4 MHz and 105 at 50 MHz, an assertion upper edge on 92, 18 and 92.
- **A bracket of at most 1% at the release ceiling** at 50 MHz, as in
  RECORD-015.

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
  0.10.19.dev147+ge529ab2cdb5c. All three instances were `m6i.4xlarge`.
- Run 2027-01-01 UTC. [Checkpoints](../corners/sustained-r17/checkpoints.csv.gz)
  (new runs only), [observations](../corners/sustained-r17/observations.csv)
  and [grid](../corners/sustained-r17/trips.csv) (cumulative),
  [request and receipt archive](../corners/sustained-r17/requests-and-receipts.tar.xz)
  (native waveforms are not archived). Engine reports and job IDs are under
  [reports](../corners/sustained-r17/reports/), named by job.
- The [README](../README.md) gives the replay commands for the grids, the
  candidate grid, the lists of differences, the continuation screens, the
  prefix checks, both margin screens and the reach screen. The bench tests
  replay the grids, the candidate grid and the lists of differences, check the
  counts of the screens, and recompute the long-trace table and the guard-free
  analysis.
