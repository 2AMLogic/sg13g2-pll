# RECORD-018: the 32 planned 3.5 MHz widths and the four 50 MHz widths, two 50 MHz passes, and the measured-extreme candidate's first continuation test at 3.5 MHz

## Qualification result

DR-021 remains proposed. The 810-row SG13G2 grid holds 287 passes, 0 measured
misses, 523 unresolved rows and 0 missing rows.

| MHz | Pass | Miss | Unresolved | Missing |
|---:|---:|---:|---:|---:|
| 3.5 | 0 | 0 | 270 | 0 |
| 24.4 | 136 | 0 | 134 | 0 |
| 50 | 151 | 0 | 119 | 0 |

This [grid](../corners/sustained-r18/trips.csv) applies the RECORD-004 settling
rule with the RECORD-013 cycle-boundary call and the RECORD-014
checkpoint-drift bounded call, as the RECORD-017 grid does. No call of that
grid changed in this record. The same checkpoints give:

| Settling calls | Pass | Miss | Unresolved | Missing | Table |
|---|---:|---:|---:|---:|---|
| RECORD-004 | 29 | 0 | 781 | 0 | default replay, see the [README](../README.md) |
| RECORD-004 and cycle-boundary (RECORD-013) | 42 | 0 | 768 | 0 | [trips_record013_calls.csv](../corners/sustained-r18/trips_record013_calls.csv) |
| RECORD-004, cycle-boundary and checkpoint-drift | 287 | 0 | 523 | 0 | [trips.csv](../corners/sustained-r18/trips.csv) |
| Those three and the measured-extreme candidate | 366 | 0 | 444 | 0 | [trips_measured_extreme_candidate.csv](../corners/sustained-r18/trips_measured_extreme_candidate.csv) |

The last row is not a grid of record. It is the opt-in candidate of
[RECORD-017](RECORD-017-cold-160us-runs-and-measured-extreme-call.md), and this
record tests it on reruns of 64 traces it was chosen on: see
[The candidate on the longer 3.5 MHz runs](#the-candidate-on-the-longer-35-mhz-runs).

Changes from the [RECORD-017 grid](../corners/sustained-r17/trips.csv), listed
in [new_run_changes.csv](../corners/sustained-r18/new_run_changes.csv):

- **Verdicts.** Two rows at 50 MHz move from unresolved to pass, FB leading at
  `mos_fs_res_wcs_cap_wcs_125_3p3V` and `mos_ss_res_bcs_cap_bcs_m40_3V`. They
  are the two rows that the RECORD-017 continuation screen forecast. No verdict
  moves at 3.5 or 24.4 MHz, and no row there changes in any field.
- **Edges at 50 MHz.** Four rows change, in 30 graded fields. All four gain a
  release lower edge and an assertion upper edge (two new, two tightened by
  0.0002 `T_ref`), and so a separation lower bound.
- **Without the checkpoint-drift call.** Under the RECORD-013 calls the grid is
  unchanged at 42 passes: neither new pass settles without the checkpoint-drift
  call, since each needs a release copy that only that call settles.

No run removed a confirmed endpoint or produced a miss.

| Grid | Trip | In band | In band and at most 1% wide |
|---|---|---:|---:|
| RECORD-017 | Assertion | 597 | 590 |
| RECORD-017 | Release | 545 | 375 |
| RECORD-018 | Assertion | 599 | 592 |
| RECORD-018 | Release | 549 | 378 |

"In band" counts the grid's `a_grade` and `d_grade` passes. Confirmed edges in
the RECORD-018 grid, of 270 rows per frequency:

| MHz | Assertion lower | Assertion upper | Assertion ≤ 1% | Release lower | Release upper | Release ≤ 1% |
|---:|---:|---:|---:|---:|---:|---:|
| 3.5 | 266 | 178 | 174 | 170 | 270 | 58 |
| 24.4 | 263 | 252 | 242 | 248 | 232 | 162 |
| 50 | 270 | 180 | 176 | 169 | 270 | 158 |

The smallest measured lower bound on separation remains 2.010 ns at
`mos_ss_res_bcs_cap_bcs_125_3V`, 50 MHz, REF leading (`pos`), against 1.472 ns.
FB leading (`neg`) gives 2.110 ns there. Both rows remain unresolved.
Among the 151 passes at 50 MHz the smallest is 2.086 ns at
`mos_sf_res_bcs_cap_bcs_125_3V` against 1.177 ns. The least margin over the
limit occurs at `mos_ss_res_typ_cap_typ_125_3V`, 2.236 ns against 1.622 ns.
Both signs tie at each corner. The two new FB-leading passes give 2.462 ns
against 1.485 ns at `mos_fs_res_wcs_cap_wcs_125_3p3V` and 2.620 ns against
1.099 ns at `mos_ss_res_bcs_cap_bcs_m40_3V`. Both brackets of both rows are at most
1% wide: assertion 0.14450–0.15430 and 0.14510–0.15490, release
0.27740–0.28720 and 0.28590–0.29590.

28 unresolved rows have four confirmed edges in band, both brackets at most
1% wide, the separation met and the floor, steady and reach flags set, and are
blocked only by unsettled, aborted or timed-out attempts at other widths: 5 at
3.5 MHz, 21 at 24.4 MHz and 2 at 50 MHz, the same rows as in RECORD-017. Three
further rows meet those tests and also have conflicting LOCK states across
solver settings at 50 MHz, as in RECORD-014. The REF-leading rows at the two
new passes are not among them: each has four edges in band but one bracket
wider than 1%, held by a timed-out or margin-failing width.

## What ran

All runs use `--stim pfd --trace --gear --pwl --trtol 1 --split-signs`, one deck
per PFD polarity, with the RECORD-012 DUT, PFD, models and OSDI bytes.

| Jobs | MHz | Corners | Widths | Run length | Deck timeout | Decks | Completed | Aborted | Timed out |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `x27` | 50 | 2 | 4 | 60.1 to 68.1 µs | 3,000 s | 8 | 8 | 0 | 0 |
| `z00`, `z01` | 3.5 | 32 | 32 | 106.0 to 134.0 µs | 1,000 s | 64 | 63 | 1 | 0 |

These are all 36 widths that
[RECORD-017 left unlaunched](../corners/sustained-r17/unlaunched_points.csv).
The 32 widths at 3.5 MHz were planned as one job of 64 decks; they ran as two
jobs, because at 16 decks at a time a 64-deck job needs four rounds of up to
1,000 s against the fleet's 3,600 s ceiling. `z00` (34 decks) needs three rounds
and `z01` (30 decks) two. Every width is a repeat of an earlier, shorter run:
48.1 µs at 50 MHz and 81.1 µs at 3.5 MHz. The PFD drive
check passed on all 53,213 observed cycles of the 72 decks: 26,024 at 50 MHz
and 27,189 at 3.5 MHz, of which 225 are those that the aborted deck reached. The
idle period before the first REF/FB edge is not counted. Every completed copy
ends on the rail it started on.

| Sign-traces | Count | Completed | Settled by the grid's calls | Switched |
|---|---:|---:|---:|---:|
| 50 MHz, discharged start, assertion width | 4 | 4 | 4 | 0 |
| 50 MHz, charged start, release width | 4 | 4 | 4 | 0 |
| 3.5 MHz, charged start, release width | 64 | 63 | 0 | 0 |

| Supporting call | 50 MHz | 3.5 MHz |
|---|---:|---:|
| Checkpoint-drift bounded call, confirmed over 40 µs | 6 | 0 |
| RECORD-004 bounded call, confirmed over 40 µs | 2 | 0 |
| Final VWIN margin insufficient | 0 | 63 |
| Not settled: aborted | 0 | 1 |

The largest resolved decay time on a 50 MHz trace is 4.51 µs and the recorded
continuation after the supporting call is 44.1 to 48.1 µs. At 3.5 MHz the
grid's calls settle none of the 63 completed copies. Each fails the margin
test. The ripple bound spans 0.252 to 0.511 V on these copies and 0.23 to
0.70 V across all 3.5 MHz release observations that fail the margin test.

The completed decks took 1,009 to 1,164 s each at 50 MHz and 213 to 411 s each
at 3.5 MHz, up to 16 at a time on one 16-vCPU instance per job. Dividing each
completed 3.5 MHz deck's runtime by its simulated duration gives 1.66 to
3.50 s of fleet time per simulated µs, against
13.0 to 20.7 s at 24.4 MHz for the 160 µs decks of RECORD-017. `x27` took
1,177 s of the job, `z00` 1,029 s and `z01` 604 s.

One deck did not complete. It stays in the
[observations](../corners/sustained-r18/observations.csv) as an aborted attempt
and settles nothing.

| Copy | Outcome |
|---|---|
| `mos_ff_res_wcs_cap_wcs_m40_3V`, 3.5 MHz, release width 0.29140, FB leading | ngspice aborted at 64.6 µs, "Timestep too small" at node `xpnb.xed_up.d1`, after 225 observed cycles. Its earlier 81.1 µs run completed and is open only for want of continuation. |

`xpnb.xed_up.d1` is the node at which the 50 MHz release copy of
`mos_ff_res_typ_cap_typ_27_3V` aborted in RECORD-015 and RECORD-017. The
FB-leading copy of this width is one of the 64 forecast to close a row under
the candidate; its REF-leading twin completed.

### Fleet attempts

[fleet_attempts.csv](../corners/sustained-r18/fleet_attempts.csv) lists every
launch attempt with its fleet job ID and outcome. Each request was submitted
with `--submit-only` and a 600 s capacity wait, at most two waiting at a time,
and collected with `--attach`.

- `x27` launched on its first call, 2 min 19 s after submission.
- The first `z00` submission, made 22 s after `x27`, was refused five
  times and used up the 600 s wait. The refusals report 320 to 368 vCPU running
  and 672 to 736 vCPU "in flight (launches admitted but not yet in the
  inventory)" against the shared budget of 1,024. That job was withdrawn with
  `klt sim --cancel`, which reported it cancelled. The second submission came
  42 s after the first attempt ended.
- The second `z00` submission and the `z01` submission were each refused once
  during the capacity wait. From submission to the launch timestamp in
  `outcome`, they took 5 min 20 s and 5 min 02 s respectively.
- All three jobs returned reports. The `z00` report records one engine error
  for the aborted deck and 33 successful decks.

## Forecast against outcome

### 50 MHz

The [RECORD-017 continuation screen](../corners/sustained-r17/continuation_screen.csv)
forecast what a rerun shows if a copy stays where its earlier run ended.

| Forecast at 50 MHz | Rerun | Outcome |
|---|---:|---|
| Open copy settles when run past the forecast length | 8 | all 8 settled |
| Row passes once its open copies are confirmed | 2 | both pass |

The eight forecast lengths span 56.08 to 64.08 µs. Each copy ran 4 to 8 µs
past its forecast. Both FB-leading rows pass as forecast. Both REF-leading
rows remain unresolved.

- At `mos_fs_res_wcs_cap_wcs_125_3p3V` the release attempt at 0.28720 timed
  out in RECORD-011. The release bracket spans 0.27740–0.29020 (1.28% of `T_ref`).
- At `mos_ss_res_bcs_cap_bcs_m40_3V` the assertion attempt at 0.14510 failed
  the margin test. The assertion bracket spans 0.13210–0.15490 (2.28% of `T_ref`).

As before, this is a narrow test: every rerun repeats the first 48.1 µs of a
saved run with the same deck settings.

**Still open after this record.**
[continuation_screen.csv](../corners/sustained-r18/continuation_screen.csv) is
the screen of the checkpoints through RECORD-018 under the grid's calls.

| MHz | Open copies | Widths | Corners | Rows passing | Rows passing if confirmed |
|---:|---:|---:|---:|---:|---:|
| 3.5 | 23 | 13 | 13 | 0 | 0 |
| 24.4 | 14 | 9 | 8 | 136 | 136 |
| 50 | 106 | 56 | 41 | 151 | 151 |

The screen forecasts no further row at any frequency on continuation alone.

### 3.5 MHz: the candidate

The 32 widths at 3.5 MHz are the pilot that RECORD-017 chose for the
measured-extreme candidate: at every corner where the candidate's continuation
screen of the RECORD-016 checkpoints forecasts both signs to pass and lists a
single open width, that width, run 12.9 µs past the length the screen asks.
Eight of the 32 corners are -40 °C `res_wcs`. The checkpoints through
RECORD-016 include the 81.1 µs run that each of these copies repeats, so the
forecast is tested only by what each copy does after 81.1 µs.

| Candidate forecast per copy | Copies | Outcome |
|---|---:|---|
| Row passes if the copy stays where its earlier run ended | 64 | 62 pass; 1 aborted; 1 refused, resolved decay above 40 µs |

The [candidate grid](../corners/sustained-r18/trips_measured_extreme_candidate.csv)
at 3.5 MHz therefore holds 62 passes, the first under any set of calls. No
forecast copy that completed with a resolved decay of at most 40 µs failed to
settle, and no settled copy was contradicted by its continuation. Of the two
that did not close their row, one is a simulator abort and the other is the
rule refusing its own decay bound; neither is evidence about the detector.

## The candidate on the longer 3.5 MHz runs

RECORD-017 asked for the candidate to be tested on traces it was not screened
on, and for the 40 µs decay bound to be tested at 3.5 MHz, where the candidate
matters most. These 64 sign-traces answer the first request only in part: they
are reruns of traces it was screened on.

**What is new is the continuation past 81.1 µs.** Every copy repeats a
completed 81.1 µs run in
[sustained-grid3p5](../corners/sustained-grid3p5/checkpoints.csv.gz) at the same
corner, width, start and sign, and the candidate was chosen on those runs. Over
the 1,213 shared checkpoints the two VWIN means differ by at most 1.33 mV; the
median over the copies of the largest difference is 0.20 mV. On all 64 earlier
runs the candidate already makes its supporting call and lacks only the 40 µs
of confirmation. The 63 completed copies add 24.9 to 52.9 µs to the earlier
runs, 2.0 to 3.6 resolved decay times on the 62 that settle. This is therefore
a test of whether copies stay where the candidate predicted, not a test of its
calls on traces it had not seen.

**What the candidate settles.** Of the 63 completed copies the candidate
settles 62, each with the evidence `measured-extreme bounded call confirmed
over 40 us`, no rail change, a verified drive and no contradicted call. Their
resolved decay times are 9.05 to 21.56 µs, median 13.733 µs, and 49.7 to 57.7 µs
are recorded after the supporting call. That call falls at 52.3 to 80.3 µs,
inside the repeated 81.1 µs. With or without the 50 mV guard, the candidate
settles the same 62 copies and makes 249 prefix calls on them.
Each of those prefixes ends at 92.3 µs or later, so its continuation, 1.7
to 17.7 µs, is all new time. The grid's calls make no prefix call on any of
these traces.

**Voltage margin.** On the 62 settled reruns the last checkpoint means end
269.6 to 481.4 mV from the flipping threshold. The closest measured VWIN
extreme is 200.6 mV from it. Each passes the candidate's margin test using
the measured extreme and fails the grid's test using the ripple bound.

**The travel after the supporting call is 15.3% to 28.9% of the projected
travel.** The call projects 5.48 to 9.20 mV of travel and the later checkpoint
means approach the flipping threshold by 0.90 to 2.18 mV. That is a larger
fraction than the 4.9% to 8.3% of the 160 µs traces at 24.4 MHz, because
these runs record 2.5 to 5.8 decay times after the call, against 25 to 38
there. Over the last 40 µs of a settled copy the checkpoint means lie within
0.646 mV. A single value in the recorded-time column applies to both signs.

| Corner | Width | Supporting call µs FB / REF | Recorded after it µs FB / REF | Projected travel mV FB / REF | Approach mV FB / REF | Margin at end mV FB / REF | Resolved decay µs FB / REF |
|---|---|---|---|---|---|---|---|
| `mos_ff_res_bcs_cap_bcs_m40_3p6V` | release 0.28810 | 52.3 / 52.3 | 53.7 | 8.29 / 7.61 | 1.39 / 1.28 | 459.4 / 458.4 | 9.23 / 9.34 |
| `mos_ff_res_typ_cap_typ_27_3p3V` | release 0.28540 | 68.3 / 68.3 | 53.7 | 7.28 / 7.79 | 1.67 / 1.80 | 397.4 / 395.5 | 14.09 / 14.09 |
| `mos_ff_res_typ_cap_typ_27_3p6V` | release 0.28710 | 64.3 / 64.3 | 53.7 | 7.18 / 7.4 | 1.60 / 1.65 | 432.9 / 430.8 | 11.68 / 11.69 |
| `mos_ff_res_typ_cap_typ_m40_3V` | release 0.28810 | 68.3 / 68.3 | 53.7 | 7.79 / 8.02 | 1.67 / 1.66 | 316.1 / 315.5 | 20.01 / 20.19 |
| `mos_ff_res_wcs_cap_wcs_m40_3V` | release 0.29140 | aborted at 64.6 µs / 80.3 | — / 53.7 | — / 6.02 | — / 1.48 | — / 269.6 | — / 21.56 |
| `mos_ff_res_wcs_cap_wcs_m40_3p3V` | release 0.29360 | 72.3 / 72.3 | 53.7 | 7.95 / 7.99 | 2.03 / 1.96 | 300.1 / 299.4 | 13.31 / 13.29 |
| `mos_fs_res_bcs_cap_bcs_m40_3p6V` | release 0.28710 | 56.3 / 56.3 | 49.7 | 5.48 / 5.49 | 0.90 / 0.91 | 466.3 / 464.7 | 9.05 / 9.07 |
| `mos_fs_res_typ_cap_typ_27_3p3V` | release 0.28480 | 72.3 / 72.3 | 53.7 | 5.85 / 6.02 | 1.36 / 1.34 | 390.8 / 388.7 | 14.85 / 14.86 |
| `mos_fs_res_typ_cap_typ_27_3p6V` | release 0.28630 | 64.3 / 64.3 | 53.7 | 7.94 / 7.98 | 1.70 / 1.70 | 433.0 / 432.4 | 11.95 / 11.95 |
| `mos_fs_res_typ_cap_typ_m40_3p3V` | release 0.28910 | 64.3 / 64.3 | 53.7 | 8.32 / 7.68 | 1.74 / 1.63 | 353.4 / 352.9 | 12.11 / 12.10 |
| `mos_fs_res_typ_cap_typ_m40_3p6V` | release 0.29120 | 64.3 / 64.3 | 53.7 | 5.98 / 6.06 | 1.27 / 0.93 | 382.1 / 380.9 | 10.68 / 10.70 |
| `mos_fs_res_wcs_cap_wcs_27_3p3V` | release 0.28760 | 80.3 / 80.3 | 53.7 | 6.16 / 6.25 | 1.65 / 1.73 | 333.2 / 331.7 | 16.03 / 16.04 |
| `mos_fs_res_wcs_cap_wcs_m40_3p3V` | release 0.29260 | 76.3 / 76.3 | 53.7 | 6.18 / 6.19 | 1.60 / 1.60 | 302.5 / 302.1 | 13.71 / 13.69 |
| `mos_fs_res_wcs_cap_wcs_m40_3p6V` | release 0.29480 | 72.3 / 72.3 | 53.7 | 6.02 / 5.86 | 1.41 / 1.44 | 332.9 / 331.4 | 12.45 / 12.48 |
| `mos_sf_res_bcs_cap_bcs_m40_3p3V` | release 0.28420 | 60.3 / 60.3 | 53.7 | 7.98 / 8.07 | 1.48 / 1.46 | 437.6 / 436.4 | 15.92 / 16.01 |
| `mos_sf_res_typ_cap_typ_27_3p3V` | release 0.28360 | 72.3 / 72.3 | 57.7 | 8.03 / 7.96 | 2.08 / 1.97 | 396.5 / 394.8 | 20.97 / 21.09 |
| `mos_sf_res_typ_cap_typ_m40_3p3V` | release 0.28760 | 68.3 / 68.3 | 53.7 | 6.89 / 6.93 | 1.64 / 1.65 | 358.8 / 358.3 | 20.17 / 15.34 |
| `mos_sf_res_typ_cap_typ_m40_3p6V` | release 0.28960 | 64.3 / 64.3 | 53.7 | 6.34 / 6.5 | 1.39 / 1.44 | 393.1 / 392.3 | 11.43 / 11.44 |
| `mos_sf_res_wcs_cap_wcs_27_3p3V` | release 0.28600 | 80.3 / 80.3 | 53.7 | 7.38 / 7.54 | 2.13 / 2.18 | 340.9 / 339.2 | 20.90 / 20.98 |
| `mos_sf_res_wcs_cap_wcs_27_3p6V` | release 0.28780 | 76.3 / 76.3 | 53.7 | 6.49 / 6.55 | 1.84 / 1.87 | 376.9 / 376.0 | 14.69 / 14.71 |
| `mos_sf_res_wcs_cap_wcs_m40_3p3V` | release 0.29080 | 76.3 / 76.3 | 53.7 | 6.77 / 6.84 | 1.81 / 1.82 | 305.7 / 305.6 | 16.12 / 16.19 |
| `mos_sf_res_wcs_cap_wcs_m40_3p6V` | release 0.29310 | 72.3 / 72.3 | 53.7 | 6.81 / 6.55 | 1.44 / 1.72 | 334.5 / 334.1 | 13.10 / 13.11 |
| `mos_ss_res_bcs_cap_bcs_m40_3p6V` | release 0.28500 | 56.3 / refused | 53.7 / — | 7.61 / — | 1.39 / — | 481.4 / — | 10.66 / 68.65 |
| `mos_ss_res_typ_cap_typ_27_3p6V` | release 0.28460 | 68.3 / 68.3 | 53.7 | 7.22 / 7.27 | 1.74 / 1.76 | 429.2 / 427.4 | 13.76 / 13.76 |
| `mos_ss_res_typ_cap_typ_m40_3p3V` | release 0.28670 | 68.3 / 68.3 | 53.7 | 8.09 / 8.09 | 1.86 / 1.86 | 361.5 / 360.9 | 16.97 / 17.12 |
| `mos_ss_res_typ_cap_typ_m40_3p6V` | release 0.28860 | 64.3 / 64.3 | 53.7 | 7.18 / 7.28 | 1.59 / 1.62 | 398.2 / 397.5 | 11.76 / 11.74 |
| `mos_ss_res_wcs_cap_wcs_27_3p6V` | release 0.28720 | 76.3 / 76.3 | 53.7 | 7.22 / 6.97 | 2.06 / 1.97 | 370.4 / 368.4 | 15.11 / 15.10 |
| `mos_ss_res_wcs_cap_wcs_m40_3p3V` | release 0.28980 | 76.3 / 76.3 | 53.7 | 7.86 / 7.88 | 2.12 / 2.06 | 310.9 / 310.1 | 17.59 / 17.73 |
| `mos_ss_res_wcs_cap_wcs_m40_3p6V` | release 0.29200 | 72.3 / 72.3 | 53.7 | 7.27 / 7.11 | 1.93 / 1.88 | 340.7 / 340.8 | 13.40 / 13.37 |
| `mos_tt_res_bcs_cap_bcs_m40_3p3V` | release 0.28480 | 56.3 / 60.3 | 57.7 / 53.7 | 9.2 / 5.87 | 1.50 / 1.04 | 431.4 / 430.0 | 12.82 / 12.82 |
| `mos_tt_res_typ_cap_typ_27_3p3V` | release 0.28420 | 72.3 / 72.3 | 53.7 | 6.92 / 6.75 | 1.66 / 1.62 | 392.5 / 390.6 | 17.13 / 17.14 |
| `mos_tt_res_typ_cap_typ_m40_3p3V` | release 0.28840 | 68.3 / 68.3 | 53.7 | 6.28 / 6.2 | 1.38 / 1.35 | 353.7 / 353.1 | 13.23 / 13.23 |

**Grade changes.** [measured_extreme_changes.csv](../corners/sustained-r18/measured_extreme_changes.csv)
lists the 532 graded fields in 171 rows where the candidate differs from the
grid of record. In RECORD-017's candidate grid all 62 new 3.5 MHz passes
already met the numeric tests. Their release lower edges (0.28840 to 0.29970)
come from earlier 121.14 µs traces. The reruns closed open attempts 0.00480
to 0.00490 `T_ref` below those edges. For example, both signs at
`mos_tt_res_bcs_cap_bcs_m40_3p3V` reran at 0.28480 with a lower edge of
0.28970. The release brackets stayed 0.0048 to 0.0049 wide and the assertion
brackets 0.0097 to 0.0098 wide.

| MHz | Pass, grid | Pass, candidate | Observations the candidate settles | Release lower edges | Release ≤ 1% | Numeric tests met, held by open attempts |
|---:|---:|---:|---:|---:|---:|---:|
| 3.5 | 0 | 62 | 179 | 197 | 172 | 52 |
| 24.4 | 136 | 153 | 93 | 260 | 195 | 33 |
| 50 | 151 | 151 | 3 | 171 | 158 | 5 |

RECORD-017 counted 117, 93 and 3 observations, and 114 rows at 3.5 MHz held by
open attempts. The last column counts the 50 MHz rows with solver conflicts
too.

- **Verdicts.** 62 rows at 3.5 MHz move from unresolved to pass, 31 FB leading
  and 31 REF leading, at 32 corners, 30 of them with both signs. They lie at
  -40 °C and 27 °C only: 16 rows at -40 °C `res_typ`, 15 at -40 °C `res_wcs`,
  9 at -40 °C `res_bcs`, 14 at 27 °C `res_typ` and 8 at 27 °C `res_wcs`. The
  smallest separation among them is 29.71 ns against 7.857 ns on both signs
  at `mos_sf_res_bcs_cap_bcs_m40_3p3V` and on FB leading at
  `mos_ss_res_bcs_cap_bcs_m40_3p6V`. No verdict moves the other way and no
  edge is removed.
- **Observations.** Of 5,371 observations, 275 settle under the candidate that
  the grid's calls leave open: 179 at 3.5 MHz, 93 at 24.4 MHz and 3 at 50 MHz,
  RECORD-017's 213 and the 62 new ones. No observation that the grid's calls
  settle differs in any field.
- **Unsettled observations at 3.5 MHz.** The table counts two reasons in the
  `evidence` column of `W/points_candidate.csv` from the [replay](../README.md).
  The last two columns split each total by the reason in the grid of record's
  [observations](../corners/sustained-r18/observations.csv). These counts
  include earlier attempts even when a longer run has since settled.

| Candidate evidence | Total | Same reason under grid's calls | Insufficient margin under grid's calls |
|---|---:|---:|---:|
| `40 us decay bound unsupported on final rail` | 94 | 72 | 22 |
| `settling call lacks confirming continuation` | 264 | 23 | 241 |

### A resolved decay above 40 µs on one rerun

One completed copy refuses the candidate:
`mos_ss_res_bcs_cap_bcs_m40_3p6V`, release width 0.28500, REF leading, run for
110.0 µs. The rule resolves a decay time of 68.65 µs on its final rail, above
the 40 µs bound, and reports `40 us decay bound unsupported on final rail`. It
is 315 mV from the flipping threshold on its measured VWIN extreme and 479 mV
on its last mean, and it holds LOCK low throughout.

The replay's `sustained.decay_times` resolves 18 triples of consecutive
checkpoint means on this rail. At cycles 211, 225 and 239 the means drop by
0.316 mV and then 0.298 mV over successive 4 µs intervals. Their ratio of
0.943 gives 68.648 µs. The other 17 resolved triples give 8.4 to 14.1 µs.
The change ending at cycle 295 is only 0.0684 mV, below the 0.1 mV resolution
floor, so that triple contributes no decay estimate.

The rule takes the largest resolved decay on the final rail. The triple that
sets it spans 60.3 to 68.3 µs, inside the repeated time. The earlier 81.1 µs
run differs by at most 0.47 mV at those three checkpoints and resolves at most
10.66 µs. The FB-leading rerun resolves 8.5 to 10.7 µs and settles, with a
final mean within 2 mV of the REF-leading rerun.

DR-021 leaves open whether one of 18 resolved triples should set the bound
for this trace. The REF-leading row remains unresolved under both sets of
calls. The candidate has no role in qualification.

### What this test shows and what it does not

- **The test covers continuation.** The candidate was
  chosen on the checkpoints through RECORD-016, which include the first 81.1 µs
  of all 64 sign-traces and every supporting call. What was not among them is
  the 24.9 to 52.9 µs that the completed copies add. Over that time the forecast
  held for every copy that completed with a resolved decay of at most 40 µs.
  How the candidate calls a width or corner it has not seen is still untested.
- **62 of the 63 completed copies meet the 40 µs decay bound.** Those 62
  resolve at most 21.56 µs and record 2.5 to 5.8 decay times after the call,
  with no rail change and no contradicted prefix call. The longest resolved
  decay among 3.5 MHz observations settled by RECORD-017's measured-extreme
  call was 39.985 µs. The refused rerun reaches 68.648 µs.
- **Independent near-trip validation is still open.** Earlier traces supply
  the release edges and the rerun widths were part of the candidate's
  selection data. The new continuation tests whether those copies stay on
  their rail. It gives no independent check of a near-trip call at 3.5 MHz.
- **Confirmation time is limited.** These runs record 49.7 to 57.7 µs
  after the supporting call, of which 24.9 to 52.9 µs is new. The longer
  24.4 MHz traces recorded 25 to 38 resolved decay times after the call.
- **The remaining widths are untested.** 102 of the 134 widths that the
  candidate's screen lists did not run. The candidate's continuation screen of
  the checkpoints through RECORD-018,
  [continuation_screen_measured_extreme.csv](../corners/sustained-r18/continuation_screen_measured_extreme.csv),
  still lists 201 open copies at 103 widths at 81 corners, needing runs of 85.1
  to 133.1 µs, and forecasts 44 further rows to pass if those copies stay where
  they ended. The one listed width at a corner this record ran is the aborted
  copy above, by its earlier run.

| MHz | Open copies | Widths | Corners | Rows passing | Rows passing if confirmed |
|---:|---:|---:|---:|---:|---:|
| 3.5 | 201 | 103 | 81 | 62 | 106 |
| 24.4 | 8 | 5 | 4 | 153 | 154 |
| 50 | 117 | 62 | 44 | 151 | 155 |

- **A ruling.** The candidate grades nothing until DR-021's decider rules on
  it, as for the checkpoint-drift call. Its case still rests on the traces it
  was chosen on, now with 24.9 to 52.9 µs of further continuation on 63 of them.

## Checks against recorded continuations

The three RECORD-014 screens were rerun on the checkpoints through RECORD-018,
under the grid's calls. They use the traces that the calls grade and cover
recorded time only.

| Call | Prefix calls | At -40 °C `res_wcs` | Contradicted by the continuation |
|---|---:|---:|---:|
| Moving away at a checkpoint | 22,301 | 2,153 | 0 |
| Bounded, confirmed over 40 µs | 4,587 | 599 | 0 |
| Moving away at a cycle boundary | 2,492 | 0 | 0 |
| Checkpoint-drift bounded, confirmed over 40 µs | 1,422 | 236 | 0 |
| Bounded, final margin by checkpoint drift | 239 | 0 | 0 |
| All | 31,041 | 2,988 | 0 |

The nine prefix calls that the grid gains over RECORD-017 are all at 50 MHz,
on the eight `x27` traces. The new 3.5 MHz traces add none. Of 81,180
prefixes, 4,238 sit on a clean rail that the continuation later leaves; the
rule calls none of those settled. [prefix_check.csv](../corners/sustained-r18/prefix_check.csv)
gives the counts by frequency, corner class and call.

With the candidate enabled the prefix check makes 32,027 calls, 986 of them
measured-extreme calls: 393 at -40 °C on other corners, 181 at -40 °C
`res_wcs` corners and 412 elsewhere, 252 more than in RECORD-017. With the
guard removed it makes 32,674, of which 1,668 are measured-extreme calls. No
call is contradicted under either. With the guard every other kind of call
keeps its count in every class; without it 35 moving-away calls go, as in
RECORD-017, for the reason given there.

| Rule | Prefix calls | Measured-extreme calls | At -40 °C | At -40 °C `res_wcs` | Contradicted |
|---|---:|---:|---:|---:|---:|
| Grid's calls ([table](../corners/sustained-r18/prefix_check.csv)) | 31,041 | 0 | 0 | 0 | 0 |
| With the candidate ([table](../corners/sustained-r18/prefix_check_measured_extreme.csv)) | 32,027 | 986 | 574 | 181 | 0 |
| With the candidate and no guard ([table](../corners/sustained-r18/prefix_check_measured_extreme_no_guard.csv)) | 32,674 | 1,668 | 845 | 262 | 0 |

The new traces all hold their rail, so the 42 sign-traces that leave it and
their smallest shortfall under the present margin, 59 mV, are those of
RECORD-014. The margin screen passes 22,558 checkpoints under the present
margin and 27,487 under the candidate margin, 1,046 more than in RECORD-017;
none of the 65 that precede a rail change passes either. The guard-free
analysis of RECORD-017 is unchanged: 23 guard-free candidate margins on eight
copies precede a rail change, each within 28.9 µs, and the rule flags all
eight.

The [reach screen](../corners/sustained-r18/settle_reach.csv) is unchanged. The
largest `reach_low_frac` of a fitted release trip is still 0.0096, at
`mos_fs_res_wcs_cap_wcs_m40_3p6V`, 50 MHz.

**Limits.**

- The checkpoint-drift call has 124 to 136 µs of recorded time after it at
  four -40 °C `res_wcs` corners at 24.4 MHz. Everywhere else it is tested
  against the shorter recorded time only. It makes no prefix call at 3.5 MHz,
  so the new runs there do not validate it.
- The measured-extreme candidate has 49.7 to 57.7 µs of recorded time after its
  supporting call at 32 corners at 3.5 MHz, 53.7 µs at the eight of them that
  are -40 °C `res_wcs`. All of those calls are on traces it was chosen on.
- The 40 µs bound on the decay time is still assumed. Each call checks it
  against its own trace's resolved decay, and one rerun shows that check
  refusing a copy.
- The thresholds come from the balance-estimate decks, one measurement per
  corner.

## Worst measured corners at each band edge

No entry changed from RECORD-017. None of the new runs is at a worst corner of
a band edge.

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

The binding edge is still the release ceiling at 50 MHz, 0.0021 `T_ref` (42 ps)
under 0.37 at `mos_fs_res_wcs_cap_wcs_m40_3p6V`, with a bracket 1.94% wide on
both signs. Across the 151 passes at 50 MHz the assertion brackets lie between
0.13250 and 0.17240 and the release brackets between 0.24850 and 0.33400.

## Remaining measurements

- **The other 3.5 MHz widths the candidate lists**: 102 widths at 80 corners,
  85.1 to 133.1 µs, 204 decks. That is six jobs of 17 widths (34 decks) like
  `z00`, each three rounds of up to 16 decks and so at most 3,000 s at a 1,000 s deck
  timeout. The candidate's screen forecasts 43 further rows to pass if those
  copies stay where they ended. The aborted copy below is not among them; with
  it the screen's totals are the 103 widths, 81 corners and 44 rows given above.
- **The aborted copy**: `mos_ff_res_wcs_cap_wcs_m40_3V`, 3.5 MHz, release
  0.29140, FB leading, aborted at 64.6 µs on its first rerun. It needs a rerun
  or another solver setting. Its row is the 44th that the candidate's screen
  forecasts to pass.
- **Reruns of the three decks that did not complete in RECORD-017**: the 50 MHz
  release copy at `mos_ff_res_typ_cap_typ_27_3V` has aborted twice on the
  FB-leading sign, and the two 24.4 MHz copies need the `simlong` profile or a
  shorter run.
- **50 MHz.** 119 rows are unresolved and the screen forecasts none of them to
  pass on continuation alone. A release lower edge is absent on 101 rows and an
  assertion upper edge on 90.
- **24.4 MHz.** 134 rows are unresolved and the screen forecasts none of them
  to pass on continuation alone. A release lower edge is absent on 22 rows and
  an assertion upper edge on 18. 21 rows meet every numeric test and are held
  by an unsettled, aborted or timed-out attempt at another width.
- **3.5 MHz.** No row passes under the grid's calls. Under the candidate 62
  pass and 52 meet every numeric test but have an open attempt. Of the 94
  observations that fail the candidate's decay bound, 22 failed the grid's
  margin test.
- **Validation of the checkpoint-drift call** at the other 11 -40 °C
  `res_wcs` corners at 24.4 MHz, at 3.5 and 50 MHz there, at a width closer
  to the trip, and beyond 136 µs of recorded time.
- **A test of the measured-extreme candidate on traces it has not seen**: widths
  or corners at 3.5 MHz with no run among the checkpoints through RECORD-016.
  The remaining 102 widths do not provide it, since each repeats such a run.
- **Independent validation of the measured-extreme candidate** near the trip
  at 3.5 MHz, continuation on the remaining 102 widths and tests with more
  than 60 µs recorded after the call.
- **Rulings are pending** on the choice of settling calls for qualification,
  whether the measured-extreme candidate may grade, whether one resolved
  triple of checkpoint means may bound a trace's decay time, whether a verdict
  may turn on the length of the last checkpoint, and the 28 rows held only by
  an unsettled, aborted or timed-out attempt at another width. The three rows
  with solver conflicts need the tolerance convergence check.
- One-sided brackets under the grid's calls: a release lower edge is absent on
  100 rows at 3.5 MHz, 22 at 24.4 MHz and 101 at 50 MHz, an assertion upper
  edge on 92, 18 and 90.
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
- ngspice 47 on the Spot batch fleet, klt 0.10.15 runner, client klt
  0.10.19.dev196+g24795d255fd2. The instances were one `c6i.4xlarge` (`z00`)
  and two `c7i.4xlarge` (`x27`, `z01`).
- Run 2027-01-01 UTC. [Checkpoints](../corners/sustained-r18/checkpoints.csv.gz)
  (new runs only), [observations](../corners/sustained-r18/observations.csv)
  and [grid](../corners/sustained-r18/trips.csv) (cumulative),
  [request and receipt archive](../corners/sustained-r18/requests-and-receipts.tar.xz)
  (native waveforms are not archived). Engine reports and job IDs are under
  [reports](../corners/sustained-r18/reports/), named by job.
- The [README](../README.md) gives the replay commands for the grids, the
  candidate grid, the lists of differences, both continuation screens, the
  three prefix checks, both margin screens and the reach screen. The bench
  tests rebuild the three disjoint requests from the archived point lists,
  replay the grids, the candidate grid and the lists of differences,
  check the counts of the screens, and recompute the 3.5 MHz table, the
  forecast comparison, the overlap with the earlier runs and the refused copy.
