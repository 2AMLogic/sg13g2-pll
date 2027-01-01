# RECORD-015: 50 MHz reruns of rail-holding widths for confirming continuation

## Qualification result

DR-021 remains proposed. The 810-row SG13G2 grid holds 251 passes, 0 measured
misses, 559 unresolved rows and 0 missing rows.

| MHz | Pass | Miss | Unresolved | Missing |
|---:|---:|---:|---:|---:|
| 3.5 | 0 | 0 | 270 | 0 |
| 24.4 | 108 | 0 | 162 | 0 |
| 50 | 143 | 0 | 127 | 0 |

This [grid](../corners/sustained-r15/trips.csv) applies the RECORD-004 settling
rule with the RECORD-013 cycle-boundary call and the RECORD-014
checkpoint-drift bounded call, as the RECORD-014 grid does. No rule changed in
this record. The 143 passes at 50 MHz are the first at that frequency. Every
one of them depends on the checkpoint-drift call, which is opt-in and has been
checked against recorded continuations only. The same checkpoints give:

| Settling calls | Pass | Miss | Unresolved | Missing | Table |
|---|---:|---:|---:|---:|---|
| RECORD-004 | 29 | 0 | 781 | 0 | default replay, see the [README](../README.md) |
| RECORD-004 and cycle-boundary (RECORD-013) | 41 | 0 | 769 | 0 | [trips_record013_calls.csv](../corners/sustained-r15/trips_record013_calls.csv) |
| RECORD-004, cycle-boundary and checkpoint-drift | 251 | 0 | 559 | 0 | [trips.csv](../corners/sustained-r15/trips.csv) |

Changes from the [RECORD-014 grid](../corners/sustained-r14/trips.csv), listed
in [new_run_changes.csv](../corners/sustained-r15/new_run_changes.csv):

- **Verdicts.** 143 rows at 50 MHz move from unresolved to pass. No other
  verdict moved, and no row at 3.5 or 24.4 MHz changed in any field.
- **Edges.** 146 rows at 50 MHz change, in 1,199 graded fields. All 146 gain
  or tighten an assertion upper edge (96 new, 50 tightened) and a release
  lower edge (142 new, 4 raised).
- **Without the checkpoint-drift call.** The new runs add 25 assertion upper
  edges and tighten 38 under the RECORD-013 calls, through RECORD-004 bounded
  calls. No release edge and no verdict moves there, because every new release
  lower edge rests on the checkpoint-drift call.

No run removed a confirmed endpoint or produced a miss.

| Grid | Trip | In band | In band and at most 1% wide |
|---|---|---:|---:|
| RECORD-014 | Assertion | 486 | 479 |
| RECORD-014 | Release | 381 | 215 |
| RECORD-015 | Assertion | 582 | 575 |
| RECORD-015 | Release | 523 | 354 |

"In band" counts the grid's `a_grade` and `d_grade` passes. Confirmed edges in
the RECORD-015 grid, of 270 rows per frequency:

| MHz | Assertion lower | Assertion upper | Assertion ≤ 1% | Release lower | Release upper | Release ≤ 1% |
|---:|---:|---:|---:|---:|---:|---:|
| 3.5 | 266 | 178 | 174 | 170 | 270 | 58 |
| 24.4 | 263 | 247 | 237 | 235 | 232 | 147 |
| 50 | 270 | 168 | 164 | 156 | 270 | 149 |

The smallest measured lower bound on separation is unchanged: 2.010 ns at
`mos_ss_res_bcs_cap_bcs_125_3V`, 50 MHz, REF leading, against 1.472 ns. That
row is unresolved. Among the 143 passes at 50 MHz the smallest is 2.086 ns at
`mos_sf_res_bcs_cap_bcs_125_3V`, FB leading, against 1.177 ns. The pass with
the least margin over its own limit is `mos_ss_res_typ_cap_typ_125_3V`, FB
leading: 2.236 ns against 1.622 ns. Among the 108 passes at 24.4 MHz the
smallest is still 4.332 ns at `mos_sf_res_bcs_cap_bcs_125_3V`, FB leading,
against 1.177 ns.

40 unresolved rows have four confirmed edges in band, both brackets at most
1% wide, the separation met and the floor, steady and reach flags set.

- On 37 rows (5 at 3.5 MHz, 30 at 24.4 MHz and 2 at 50 MHz) only unsettled
  or aborted attempts at other widths block a pass. On 26 of these (1, 24
  and 1) every blocking attempt lies strictly inside a confirmed bracket.
  RECORD-014 counted 41 and 30; four of its 50 MHz rows pass now that their
  widths have settled.
- The other three rows also have conflicting LOCK states across solver
  settings at 50 MHz, as in [RECORD-014](RECORD-014-checkpoint-drift-call-and-unlaunched-widths.md#solver-conflicts).
  No run in this record touches those widths.

## What ran

All runs use `--stim pfd --trace --gear --pwl --trtol 1 --split-signs`, one deck
per PFD polarity, at 50 MHz, with the RECORD-012 DUT, PFD, models and OSDI
bytes.

| Jobs | Corners | Widths | Run length | Deck timeout | Decks |
|---|---:|---:|---:|---:|---:|
| `x00`-`x11` | 36 | 72 | 64 to 76 µs | 3,300 s | 144 |
| `x12`-`x23` | 34 | 68 | 60 to 72 µs | 3,000 s | 136 |
| `x25` | 3 | 6 | 60 to 64 µs | 3,000 s | 12 |

Every width is a repeat. RECORD-011 or RECORD-012 ran it for 48 µs, the copy
held its starting rail with enough VWIN margin, and the run ended before any
bounded call had 40 µs of continuation.
[continuation_forecast.csv](../corners/sustained-r15/continuation_forecast.csv),
the [screen](#continuation-screen) of the checkpoints through RECORD-014, lists
428 such copies at 50 MHz and forecasts 151 rows at 81 corners to pass if all
of them are confirmed.

- Jobs `x00`-`x23` rerun both widths at each of the 70 corners where both
  signs are forecast to pass. `x00`-`x11` hold the 36 corners whose forecast
  edges or separation lie nearest a limit.
- Job `x25` reruns both widths at three of the 11 corners where one sign is
  forecast to pass.
- Jobs `x24`, `x26` and `x27`, the other eight of those corners, did not run.
  The shared fleet vCPU budget was exhausted at 13:04 UTC while `x24` and
  `x27` waited for capacity. Both submissions were withdrawn and `x26` was not
  submitted. [unlaunched_points.csv](../corners/sustained-r15/unlaunched_points.csv)
  lists their 16 widths, with a header row and the job name in front.

Each width ran on both signs for one to three 4 µs checkpoints beyond its
forecast length. The run lengths are 60 to 76 µs against 52 to 68 µs forecast.

All 292 decks completed: no abort, no timeout and no lost job. The PFD drive
check passed on all 965,676 observed cycles. The decks took 916 to 2,282 s
each, at most 12 per 16-vCPU instance, and the jobs 1,099 to 2,298 s.

| 50 MHz sign-traces | Count | Settled | Switched |
|---|---:|---:|---:|
| Discharged start, assertion width | 146 | 146 | 0 |
| Charged start, release width | 146 | 146 | 0 |

| Supporting call | Discharged | Charged |
|---|---:|---:|
| Checkpoint-drift bounded call, confirmed over 40 µs | 75 | 144 |
| RECORD-004 bounded call, confirmed over 40 µs | 63 | 0 |
| RECORD-004 bounded call, final margin by checkpoint drift | 8 | 2 |

Every copy ends on the rail it started on, with no rail change and no
contradicted call. The largest resolved decay time on any of these traces is
5.11 µs. The recorded continuation after the supporting call is 44.1 to
52.1 µs (median 48.1 µs). 63 assertion copies settle by a RECORD-004 bounded
call and do not need the checkpoint-drift call. All 146 release copies need
it, 144 for the supporting call and 2 for the final margin.

The 73 corners are 35 at 125 °C, 35 at 27 °C and 3 at -40 °C. None is a -40 °C
`res_wcs` corner.

## Continuation screen

[continuation_screen.py](../testbench/continuation_screen.py) is new in this
record. It takes every completed, drive-verified copy whose observation is open
only as "settling call lacks confirming continuation" under the three sets of
calls. Such a copy has held its rail, ends with enough VWIN margin and shows a
measured decay, and none of its bounded calls yet has 40 µs of recorded
continuation. The screen appends whole checkpoints that repeat the last
recorded two-cycle VWIN mean and LOCK rail, one at a time, and asks the
unchanged settling rule to grade the lengthened trace. The shortest trace that
the rule settles gives `needed_us`. A copy that no flat continuation of up to
44 µs settles gets `NA`; a copy with no resolved decay is one such case. The
screen then regrades the grid with every assumed continuation in place and
reports each row's verdict before and after.

The assumed checkpoints carry marked deck and trace digests and exist only
inside the screen. It writes no observation and grades no trip. Its output is
a forecast of what a rerun would show if the copy stays where it ended.

**Forecast.** On the checkpoints through RECORD-014 the screen gives:

| MHz | Open copies | Would settle | Run needed | Rows passing | Rows passing if confirmed |
|---:|---:|---:|---:|---:|---:|
| 3.5 | 23 | 23 | 85 to 121 µs | 0 | 0 |
| 24.4 | 65 | 65 | 52 to 80 µs | 108 | 135 |
| 50 | 428 | 428 | 52 to 68 µs | 0 | 151 |

Where a width has several completed runs the screen takes the longest, the
one the grid grades.

**Measured outcome.** The runs in this record repeat 292 of the 428 copies at
50 MHz.

| Forecast | Rerun | Outcome |
|---|---:|---|
| Copy settles by the forecast length | 292 | all 292 settled |
| Row passes, all of its open copies rerun | 143 | all 143 pass |
| Row passes, widths unlaunched | 8 | unresolved, not rerun |
| Row stays unresolved, copies rerun with the other sign | 3 | unresolved |

No forecast failed. The test is narrow: every rerun repeats the first 48 µs of
a saved run with the same deck settings, and the resolved decay times are
5.11 µs or less, so little motion is left after the saved run ends. The screen
forecasts run length for a copy that is already at rest. It says nothing about
a width that has not been tried, or about a copy still moving at the end of
its run.

**Still open after this record.**
[continuation_screen.csv](../corners/sustained-r15/continuation_screen.csv) is
the screen of the checkpoints through RECORD-015.

| MHz | Open copies | Widths | Corners | Rows passing | Rows passing if confirmed |
|---:|---:|---:|---:|---:|---:|
| 3.5 | 23 | 13 | 13 | 0 | 0 |
| 24.4 | 65 | 40 | 28 | 108 | 135 |
| 50 | 136 | 72 | 49 | 143 | 151 |

The eight further rows at 50 MHz are at the eight unlaunched corners. The 27
at 24.4 MHz need 29 widths at 18 corners, for 52 to 80 µs.

## Checks against recorded continuations

The three RECORD-014 screens were rerun on the checkpoints through RECORD-015.
They use the traces that the calls grade and cover recorded time only.

| Call | Prefix calls | At -40 °C `res_wcs` | Contradicted by the continuation |
|---|---:|---:|---:|
| Moving away at a checkpoint | 22,301 | 2,153 | 0 |
| Bounded, confirmed over 40 µs | 4,490 | 527 | 0 |
| Moving away at a cycle boundary | 2,492 | 0 | 0 |
| Checkpoint-drift bounded, confirmed over 40 µs | 1,096 | 76 | 0 |
| Bounded, final margin by checkpoint drift | 214 | 0 | 0 |
| All | 30,593 | 2,756 | 0 |

Of 77,436 prefixes, 4,238 sit on a clean rail that the continuation later
leaves. The rule calls none of those settled. The calls that depend on the
checkpoint-drift test rise from 952 to 1,310: 793 at 24.4 MHz and 517 at
50 MHz. The 76 at -40 °C `res_wcs` corners are unchanged, because no rerun is
at such a corner. [prefix_check.csv](../corners/sustained-r15/prefix_check.csv)
gives the counts by frequency, corner class and call.

| Continuation | Sign-traces | Cycle-flat checkpoints | Pass the margin test |
|---|---:|---:|---:|
| Holds the rail to the end of the trace | 2,499 | 27,737 | 21,056 |
| Leaves the rail later | 42 | 65 | 0 |

No checkpoint that passes the margin test is followed by a rail change. The
new traces all hold their rail, so the 42 sign-traces that leave it and their
smallest shortfall, 59 mV, are those of RECORD-014
([margin_screen.csv](../corners/sustained-r15/margin_screen.csv)). The recorded
time after a passing checkpoint still reaches 134 µs at most.

The [reach screen](../corners/sustained-r15/settle_reach.csv) is unchanged.
The largest `reach_low_frac` of a fitted release trip is 0.0096, at
`mos_fs_res_wcs_cap_wcs_m40_3p6V`, 50 MHz.

**Limits.** These runs extend the evidence and do not change its kind.

- The checkpoint-drift call is still tested only against recorded time. The
  longest new trace is 76 µs.
- The reruns add no -40 °C `res_wcs` corner, where the issue asks for the
  settling rule to be validated.
- The 40 µs bound on the decay time is still assumed. Each call checks it
  against its own trace's resolved decay.
- The thresholds come from the balance-estimate decks, one measurement per
  corner.

## Worst measured corners at each band edge

From the RECORD-015 grid. An edge value is the confirmed edge nearest the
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

The table is that of RECORD-014: none of the four corners it names was rerun
here, and none of the 73 rerun corners has an edge nearer a limit. The binding
edge is still the release ceiling at 50 MHz, 0.0021 `T_ref` (42 ps) under 0.37
at `mos_fs_res_wcs_cap_wcs_m40_3p6V`, with a bracket 1.94% wide on both signs.
Every 50 MHz row has a confirmed release upper edge at or below 0.36790 and a
confirmed assertion lower edge at or above 0.12990, so no row can miss the
release ceiling or the assertion floor. The 149 release brackets of at most
1% at 50 MHz have upper edges of 0.33400 or less. Across the 143 passes at
50 MHz the assertion brackets lie between 0.13250 and 0.17240 and the release
brackets between 0.24850 and 0.33400.

## Remaining measurements

- **50 MHz, unlaunched.** The 16 widths in
  [unlaunched_points.csv](../corners/sustained-r15/unlaunched_points.csv), at
  eight corners, are forecast to add eight passes. They are ready for
  `ladder-build --points` once the job column and header are dropped.
- **50 MHz, other rows.** 81 rows still have an assertion width and 55 a
  release width that lacks 40 µs of confirming continuation. Apart from the
  eight unlaunched rows, the screen does not forecast them to pass: another
  width of the row timed out, aborted, fails the margin test or leaves a
  bracket one-sided. A release
  lower edge is absent on 114 rows and an assertion upper edge on 102. 47 rows
  have a release width that fails the margin test.
- **24.4 MHz.** 29 widths at 18 corners, run for 52 to 80 µs, are forecast to
  add 27 passes.
- **3.5 MHz.** Unchanged from RECORD-014. 262 rows have a release width that
  fails the margin test and 72 one whose resolved decay time exceeds 40 µs.
  The 23 open copies the screen lists there complete no row.
- **A bracket of at most 1% at the release ceiling** at 50 MHz. The margin
  test is at its limit at the cold FF and FS corners. Starting VWIN inside the
  Schmitt hysteresis band would let the moving-away test decide those widths.
  The present starts, 1.0 V and 2.2 V, lie outside that band so that the DC
  operating point has one Schmitt state. A start inside it must also set the
  Schmitt state, and needs its own validation.
- **Validation of the checkpoint-drift call beyond recorded time**, and at
  -40 °C `res_wcs` corners. A 50 MHz deck takes about 15 to 30 s of fleet time per
  simulated µs, so one job under the 3,600 s ceiling reaches about 100 µs.
  Several hundred µs needs a longer job ceiling or a lower frequency.
- **Rulings**: which set of settling calls gives the grid of record, and the
  37 rows held only by an unsettled or aborted attempt at another width. The
  three rows with solver conflicts need the tolerance convergence check.
- One-sided brackets at the other frequencies are those of RECORD-014: a
  release lower edge is absent on 100 rows at 3.5 MHz and 35 at 24.4 MHz, an
  assertion upper edge on 92 and 23.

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
  0.10.19.dev47+g265d4114bcfb. Instances were `c7i.4xlarge` and `m6i.4xlarge`.
- Run 2027-01-01 UTC. [Checkpoints](../corners/sustained-r15/checkpoints.csv.gz)
  (new runs only), [observations](../corners/sustained-r15/observations.csv)
  and [grid](../corners/sustained-r15/trips.csv) (cumulative),
  [request and receipt archive](../corners/sustained-r15/requests-and-receipts.tar.xz)
  (native waveforms are not archived). Engine reports and job IDs are under
  [reports](../corners/sustained-r15/reports/), named by job.
- The [README](../README.md) gives the replay commands for both grids, the
  lists of differences, both continuation screens, the prefix check, the margin
  screen and the reach screen.
