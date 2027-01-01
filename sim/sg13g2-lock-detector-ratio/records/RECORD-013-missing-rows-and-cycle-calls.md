# RECORD-013: runs for the missing rows, 3.5 MHz release widths and cycle-boundary calls

## Qualification result

DR-021 remains proposed. The 810-row SG13G2 grid holds 41 passes, 0 measured
misses, 769 unresolved rows and 0 missing rows.

| MHz | Pass | Miss | Unresolved | Missing |
|---:|---:|---:|---:|---:|
| 3.5 | 0 | 0 | 270 | 0 |
| 24.4 | 41 | 0 | 229 | 0 |
| 50 | 0 | 0 | 270 | 0 |

This [grid](../corners/sustained-r13/trips.csv) also accepts a moving-away call
at a cycle boundary of a monotone final dwell
([below](#cycle-boundary-calls)). With the RECORD-004 calls unchanged, the same
checkpoints give 29 passes, 0 misses, 781 unresolved rows and 0 missing
([table](../corners/sustained-r13/trips_checkpoint_calls.csv)).

Changes from the [RECORD-012 grid](../corners/sustained-cover50/trips.csv):

- **New runs, RECORD-004 calls.** Rows moving from missing to unresolved:
  7 at 3.5 MHz, 13 at 50 MHz. No other verdict moved.
- **Cycle-boundary calls on the same checkpoints.** Rows moving from unresolved
  to pass: 12 at 24.4 MHz. No other verdict moved.

Neither step removed a confirmed endpoint or produced a miss.

| Grid | Trip | In band | In band and at most 1% wide |
|---|---|---:|---:|
| RECORD-012 | Assertion | 434 | 421 |
| RECORD-012 | Release | 77 | 52 |
| RECORD-013, RECORD-004 calls | Assertion | 434 | 421 |
| RECORD-013, RECORD-004 calls | Release | 165 | 79 |
| RECORD-013 | Assertion | 447 | 440 |
| RECORD-013 | Release | 175 | 96 |

"In band" counts the grid's `a_grade` and `d_grade` passes. Confirmed edges in
the RECORD-013 grid, of 270 rows per frequency:

| MHz | Assertion lower | Assertion upper | Assertion ≤ 1% | Release lower | Release upper | Release ≤ 1% |
|---:|---:|---:|---:|---:|---:|---:|
| 3.5 | 266 | 178 | 174 | 90 | 270 | 32 |
| 24.4 | 263 | 221 | 213 | 117 | 232 | 60 |
| 50 | 270 | 59 | 53 | 6 | 270 | 4 |

The smallest measured lower bound on separation is unchanged: 2.010 ns at
`mos_ss_res_bcs_cap_bcs_125_3V`, 50 MHz, FB leading, against 1.472 ns.
That row is unresolved. Among the 41 passes the smallest is 4.332 ns at
`mos_sf_res_bcs_cap_bcs_125_3V`, 24.4 MHz, FB leading, against 1.177 ns.

25 further rows have four confirmed edges in band, both brackets at most 1%
wide, the separation met and the floor, steady and reach flags set (5 at 3.5
MHz, 16 at 24.4 MHz, 4 at 50 MHz). They stay unresolved because an attempt at
another width did not settle or was aborted, and the grader lets any such
attempt block a pass. On 20 of them (1 at 3.5 MHz, 16 at 24.4 MHz, 3 at 50 MHz)
every blocking attempt lies strictly inside a confirmed bracket. The grid names
each attempt in the row's note. This record does not change that policy.

No row grades missing. All 20 rows that graded missing in RECORD-012 now have a
confirmed endpoint on each trip and grade unresolved. The last to gain one was
`mos_ff_res_wcs_cap_wcs_27_3p6V`, 50 MHz, FB leading: every Gear attempt at its
release trip aborted, and the trapezoidal `t02` run settles OUT at 0.34010. The
`t02` run at 0.35510 aborted on that sign.

## What ran

All runs use `--stim pfd --trace --pwl --trtol 1 --split-signs`, one deck per
PFD polarity, with the RECORD-012 DUT, PFD, models and OSDI bytes.

| Jobs | Purpose | MHz | Integration | Run length | Deck timeout | Decks |
|---|---|---:|---|---:|---:|---:|
| `c11` | the four trips of RECORD-012's unlaunched `c11`, with new release widths | 50 | Gear | 48 µs | 3300 s | 16 |
| `t00`, `t01` | release widths at six corners where Gear runs had aborted | 50 | trapezoidal | 48 µs | 3300 s | 24 |
| `t02` | two more release widths at `mos_ff_res_wcs_cap_wcs_27_3p6V` | 50 | trapezoidal | 48 µs | 3300 s | 4 |
| `h00` | six release widths at the four 125 °C `res_bcs` 3.6 V corners | 3.5 | Gear | 80 µs | 850 s | 48 |
| `e00`, `e01`, `e03`, `e04` | two release widths per corner, 64 corners | 3.5 | Gear | 120 µs | 850 s | 256 |

Gear jobs add `--gear`. Of 13 planned jobs, 9 returned results. The fleet's
shared vCPU budget was full for most of the session. `e02` was refused after
the full 600 s capacity wait (`batch_no_capacity`). `e05`, `e06`, `e07` were
not submitted, to leave time to reduce the returned jobs. Those 4 jobs held two
3.5 MHz release widths at 63 corners;
[unlaunched_points.csv](../corners/sustained-r13/unlaunched_points.csv) lists
them in `ladder-build --points` order. The first `t02` submission
(`klt-sim-6d41db494e2f`) was stopped by the session's background limit during
its capacity wait. It had not launched, was cancelled and was submitted again.

The returned decks give 348 sign-traces: 333 completed, 15 aborted in the
simulator. 188 settle under the RECORD-004 calls and 4 more under
the cycle-boundary call. The PFD drive check passed on all 210,583 observed
cycles. Aborted traces stay in the checkpoints and bound no trip.

**Placement.** Placement grades nothing.

- `c11`: release widths 0.007 and 0.018 `T_ref` above the width at which a line
  through the two saved non-switching VWIN means meets the falling threshold.
  The assertion widths repeat the two RECORD-011 widths that timed out.
- `t00`, `t01`: 12 release widths that also have Gear runs, each on both signs.
  At 11 of them the Gear run aborted on at least one sign. At the twelfth,
  0.33180 at `mos_sf_res_bcs_cap_bcs_m40_3p6V`, both Gear runs completed.
  `t02`: two widths with no Gear run, on the switched side of the
  `mos_ff_res_wcs_cap_wcs_27_3p6V` release trip.
- `h00`: a fit of the first OUT cycle against width, `n = n0 + c / (w - w0)`,
  through the three saved switched widths of each corner. Four widths target a
  transition at cycle 21.5, 35.5, 49.5 or 63.5, six to seven cycles before a
  checkpoint ends, so that a RECORD-004 checkpoint call can see the copy move.
  Two more sit 0.0015 and 0.0030 below the saved non-switching width.
- The four `e` jobs that ran used two release widths per corner. The first
  was the midpoint of a saved IN and OUT pair, rounded to 0.0001 `T_ref`.
  The second was 0.00400 below the saved IN width at 61 of 64 corners.
  The other three placements, in fractions of `T_ref`, were as follows.

| Job | Corner | Saved IN | Saved OUT | First width | Second width | IN minus second |
|---|---|---:|---:|---:|---:|---:|
| `e00` | `mos_tt_res_typ_cap_typ_27_3p6V` | 0.28570 | 0.30150 | 0.29360 | 0.28380 | 0.00190 |
| `e00` | `mos_tt_res_wcs_cap_wcs_27_3p6V` | 0.28850 | 0.30430 | 0.29640 | 0.28660 | 0.00190 |
| `e03` | `mos_ff_res_wcs_cap_wcs_m40_3p6V` | 0.29885 | 0.30385 | 0.30140 | 0.29490 | 0.00395 |

**Integration settings.** `t00` to `t02` drop `--gear`, because Gear runs at
these corners had aborted with a time step too small in the PFD. 22 of their 28
sign-traces completed and 22 settle. Both signs were run at every width, so
some repeat a Gear run that had completed:

| Same width and sign under Gear | Trapezoidal sign-traces | Completed and settled | Aborted |
|---|---:|---:|---:|
| Aborted (`t00`, `t01`) | 15 | 12 | 3 |
| Completed (`t00`, `t01`) | 9 | 7 | 2 |
| Not run (`t02`) | 4 | 3 | 1 |

The 7 pairs that completed under both methods end on the same rail and settle
under both. All 7 are widths at which the copy switched to OUT.
RECORD-006 found four 50 MHz widths that ended on different rails between its
Gear settings and RECORD-005's trapezoidal ones, so this agreement does not
extend to widths closer to a trip. 7 rows take their release upper edge from a
trapezoidal run alone: `mos_ff_res_bcs_cap_bcs_m40_3p6V` FB leading,
`mos_ff_res_wcs_cap_wcs_27_3p6V` FB leading, `mos_ff_res_wcs_cap_wcs_27_3p6V`
REF leading, `mos_sf_res_bcs_cap_bcs_m40_3p6V` FB leading,
`mos_sf_res_wcs_cap_wcs_m40_3p6V` FB leading, `mos_tt_res_bcs_cap_bcs_m40_3p3V`
FB leading, `mos_tt_res_typ_cap_typ_m40_3p3V` REF leading. The `t` jobs ran
release widths only, so no assertion edge comes from them. The tolerance
convergence check named by RECORD-006 is still owed.

**3.5 MHz release trips.** `h00` and the `e` jobs give 227 completed
non-switching traces below a release trip. 88 confirm by the bounded call, 94
sit too close to the threshold for the margin test, 38 show resolved decay
times above 40 µs and 7 fail otherwise. 70 of 70 switched traces settle. Rows
with a confirmed release lower edge at 3.5 MHz rise from 2 to 90, and release
brackets in band and at most 1% wide from 1 to 32. In `h00`, 30 of the 32
timing-targeted traces settle under the RECORD-004 checkpoint call, and all
eight rows at those corners gain a two-sided release bracket under either grid.

## Cycle-boundary calls

Rule (a) of the settling rule accepts a copy on a clean rail whose two-cycle
VWIN mean is moving away from the threshold that would flip it. RECORD-004
evaluates it where a checkpoint ends, every 4 µs, on that checkpoint's last four
cycles. A copy that switches and finishes relaxing between two checkpoints is
never seen moving. Its trace is then flat, the rule finds no decay to time, and
the copy stays open at any run length. Which widths are affected depends on
where the transition falls in the checkpoint grid. At the four hot `res_bcs`
3.6 V corners at 3.5 MHz this left seven rows without a release endpoint in
RECORD-012. Their 28 saved charged sign-traces were:

- 21 that switched. Each first held OUT for a whole cycle between cycles 16 and
  43 of 283. From the eleventh cycle after that one, every two-cycle VWIN mean
  lies within 0.01 mV of the final one, 1.796 to 1.845 V from the flipping
  threshold. One cycle earlier the largest difference is 0.045 mV, in the
  FB-leading run at 0.28780 at `mos_ss_res_bcs_cap_bcs_125_3p6V`. All 21 stay
  open under the RECORD-004 calls and settle under the cycle-boundary call.
- 5 that completed without switching and fail the VWIN margin test.
- 2 that aborted.

`sustained.py replay --cycle-calls` evaluates the same test at every cycle
boundary, under these conditions:

- The copy is on its final rail for the four cycles of the call, and for the
  rest of the run.
- No window of that final dwell shows reverse drift above `DRIFT_RES`, at cycle
  or checkpoint scale. A dwell that reverses at any point keeps the RECORD-004
  checkpoint test only.
- The call precedes the final checkpoint block, as a checkpoint call must.
- The final VWIN margin test, the drive check, the chatter test and the
  contradiction test apply unchanged.

The default replay is unchanged. Every earlier grid still replays byte for
byte, and the earlier replay tests still run.

**Effect.** 168 observations settle that the RECORD-004 calls leave open
(93 at 3.5 MHz, 45 at 24.4 MHz, 30 at 50 MHz). Every one switched rail exactly once. Their final
VWIN sits 1.49 to 2.04 V from the flipping threshold, and the recorded
continuation after the call is 38.8 to 111.9 µs (median 68.0 µs). No
observation loses a settled call. [cycle_call_changes.csv](../corners/sustained-r13/cycle_call_changes.csv)
lists each of the 140 graded fields that differ, on 75 rows: 55 assertion lower
edges, 29 release upper edges, 13 assertion and 10 release band grades,
11 steady flags, 10 reach flags and 12 verdicts. All 12 verdict changes are
unresolved to pass at 24.4 MHz. One is the pass that RECORD-009 withdrew,
`mos_ss_res_bcs_cap_bcs_125_3p6V`, FB leading: its 120 µs run at 0.27530
switched once, and the cycle-boundary call settles it 111.4 µs before the run ends.

**Validation.** [prefix_check.py](../testbench/prefix_check.py) cuts every
completed, drive-verified trace at each checkpoint boundary and grades the
prefix as if the run had stopped there. It reads traces as the replay does and
checks each whole trace against its requested stop and drive data first, so a
completed trace with missing, conflicting or inconsistent checkpoints is an
error and is not cut. A settled prefix predicts that LOCK holds its rail.
The check uses the LOCK minimum and maximum of every block after the cut.
A mixed block contradicts either rail even if the per-cycle flags are absent.
Of 66,174 prefixes, 3,817 sit on a clean rail that the continuation later leaves.
The rule calls none of those settled.

| Call | Prefix calls | Contradicted by the continuation |
|---|---:|---:|
| Moving away at a checkpoint | 21,726 | 0 |
| Bounded, confirmed over 40 µs | 3,318 | 0 |
| Moving away at a cycle boundary | 2,416 | 0 |
| All | 27,460 | 0 |

At -40 °C `res_wcs` corners, 677 prefixes precede a rail change. The 2,538
settled calls there comprise 2,153 moving-away calls at checkpoints and 385
bounded calls. None used the new cycle-boundary call, so its validation at
these cold, high-resistance corners remains open for #762. The other -40 °C
corners account for 5,547 calls, including 111 cycle-boundary calls.
[prefix_check.csv](../corners/sustained-r13/prefix_check.csv) gives the counts
by frequency, corner class and call.

The check has limits. It tests a call only against the time that was recorded
after the cut. It covers the widths that were run, and it cannot show that a
copy holds its rail beyond the end of its trace. It tests rule (a) and the
confirmed bounded call as applied; it does not validate the 40 µs bound as a
general limit on VWIN relaxation. The new 3.5 MHz runs include 38 non-switching
traces whose resolved decay times exceed 40 µs, which the rule leaves open.

## Remaining measurements

- No row grades missing. Most rows still have a one-sided bracket on at least one trip.
- Release lower edges are absent on 180 rows at 3.5 MHz, 153 at 24.4 MHz and 264 at
  50 MHz. Assertion upper edges are absent on 92 rows at 3.5 MHz and 211 at 50 MHz.
- The 3.5 MHz release widths that did not run
  ([unlaunched_points.csv](../corners/sustained-r13/unlaunched_points.csv)).
- Non-switching widths near a trip. The margin test and the 40 µs decay bound
  decide most of them, and the RECORD-012 reach screen and the decay times seen
  here both say that longer runs will not close them. A settling bound for that
  side needs its own relaxation evidence. `prefix_check.py` can test a
  candidate bound against the saved continuations.
- A ruling on the 25 rows held only by an unsettled or aborted attempt.
- The cold FF brackets wider than 1%, the hot `res_bcs` release lower edge at
  50 MHz and the tolerance convergence check named by RECORD-006 and RECORD-007.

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
  0.10.19.dev28+ge492ab71b5db.
- Run 2027-01-01 UTC. [Checkpoints](../corners/sustained-r13/checkpoints.csv.gz)
  (new runs only), [observations](../corners/sustained-r13/observations.csv)
  and [grid](../corners/sustained-r13/trips.csv) (cumulative),
  [request and receipt archive](../corners/sustained-r13/requests-and-receipts.tar.xz)
  (native waveforms are not archived). Engine reports and job IDs are under
  [reports](../corners/sustained-r13/reports/), named by job.
- The [README](../README.md) gives the replay commands for both grids, the list
  of differences and the prefix check.
