# RECORD-019: the last 102 continuation widths at 3.5 MHz, near-trip runs at unseen widths, and a lower release ceiling at 50 MHz

## Qualification result

DR-021 remains proposed. The 810-row SG13G2 grid holds 287 passes, 0 measured
misses, 523 unresolved rows and 0 missing rows. No verdict of the grid changed.

| MHz | Pass | Miss | Unresolved | Missing |
|---:|---:|---:|---:|---:|
| 3.5 | 0 | 0 | 270 | 0 |
| 24.4 | 136 | 0 | 134 | 0 |
| 50 | 151 | 0 | 119 | 0 |

This [grid](../corners/sustained-r19/trips.csv) uses the same calls as the
RECORD-018 grid: the RECORD-004 rule, the RECORD-013 cycle-boundary call and
the RECORD-014 checkpoint-drift call. No call changed. The same checkpoints give:

| Settling calls | Pass | Unresolved | Table |
|---|---:|---:|---|
| RECORD-004 | 29 | 781 | default replay, see the [README](../README.md) |
| RECORD-004 and cycle-boundary | 42 | 768 | [trips_record013_calls.csv](../corners/sustained-r19/trips_record013_calls.csv) |
| Those and checkpoint-drift | 287 | 523 | [trips.csv](../corners/sustained-r19/trips.csv) |
| Those and the measured-extreme candidate | 391 | 419 | [trips_measured_extreme_candidate.csv](../corners/sustained-r19/trips_measured_extreme_candidate.csv) |

The last row is not a grid of record. The candidate grades nothing until
DR-021's decider rules on it. Under it, 3.5 MHz goes from 62 passes to 87
(40 gained, 15 lost). See
[More evidence removed candidate passes](#more-evidence-removed-candidate-passes).

What changed in the grid of record ([every field](../corners/sustained-r19/new_run_changes.csv)):

- **50 MHz release ceiling.** At `mos_fs_res_wcs_cap_wcs_m40_3p6V` the confirmed
  release upper edge falls from 0.36790 to 0.36100 on both signs. The largest
  one in the grid is now 0.36320, at `mos_tt_res_wcs_cap_wcs_m40_3p6V`. That is
  136 ps under the 0.37 limit, against 42 ps before.
- **3.5 MHz assertion.** 19 rows gain an assertion upper edge.
- **3.5 MHz release.** 28 upper edges fall and 4 lower edges rise.

Confirmed edges, of 270 rows per frequency:

| Calls | MHz | Assertion lower | Assertion upper | Assertion ≤ 1% | Release lower | Release upper | Release ≤ 1% |
|---|---:|---:|---:|---:|---:|---:|---:|
| Grid | 3.5 | 266 | 197 | 193 | 170 | 270 | 58 |
| Grid | 50 | 270 | 180 | 176 | 169 | 270 | 158 |
| Candidate | 3.5 | 266 | 248 | 244 | 221 | 270 | 219 |
| Candidate | 50 | 270 | 180 | 176 | 171 | 270 | 158 |

The 24.4 MHz rows did not change. The smallest measured lower bound on
separation is still 2.010 ns against 1.472 ns, at
`mos_ss_res_bcs_cap_bcs_125_3V`, 50 MHz, REF leading, an unresolved row.

## What ran

[planned_points.csv](../corners/sustained-r19/planned_points.csv) lists every
width. The lists for `y00`-`y03`, `n35`, `n50` and `m35` were committed before those jobs
returned. `t35` was added after it had returned; its widths are simply those with an
incomplete copy. Every deck uses `--stim pfd --trace
--pwl --trtol 1 --split-signs`, one PFD polarity per deck.

| Jobs | Purpose | MHz | Widths | Run length | Integration | Decks | Completed |
|---|---|---:|---:|---:|---|---:|---:|
| `y00`-`y03` | the 102 continuation widths RECORD-018 left | 3.5 | 102 | 98 to 146 µs | Gear | 204 | 199 |
| `n35` | release, midpoint of the candidate's bracket at the 15 -40 °C `res_wcs` corners | 3.5 | 15 | 301 µs | Gear | 30 | 27 |
| `n50` | release, near the 50 MHz ceiling at two corners | 50 | 3 | 80 µs | Gear | 6 | 6 |
| `t35` | repeat of the six continuation widths with an incomplete copy | 3.5 | 6 | 118 to 134 µs | trapezoidal | 12 | 12 |
| `m35` | release, just above the candidate's lower edge at the same 15 corners, and two repeats from `n35` | 3.5 | 17 | 301 µs | trapezoidal | 34 | 33 |

The drive check passed on all 177,829 observed cycles. The incomplete decks stay
in the [observations](../corners/sustained-r19/observations.csv) as unsettled
attempts. In `y00`-`y03` four aborted with "Timestep too small" inside the PFD's
`xed_up` edge cell and one reached its 850 s limit with no output. In `n35` both
copies at `mos_ss_res_wcs_cap_wcs_m40_3V` reached 1,700 s with no output and one
aborted after 7 cycles. In `m35` one aborted after 24 cycles.

Trapezoidal integration completed all six widths that Gear had not, including
the copy that aborted in RECORD-018, and both `n35` widths. Six `t35` copies completed under both settings
at the same width. They hold the same rail, and their checkpoint means differ by
at most 3.5 mV, on copies 269 mV or more from the threshold.

[run_outcomes.csv](../corners/sustained-r19/run_outcomes.csv) has one row per
sign-trace: the calls it satisfies, its resolved decay, projected and observed
travel, final margin and prefix calls.

## Continuation at 3.5 MHz

These 204 copies repeat 81.1 µs runs that the candidate was chosen on, as
RECORD-018's did. They test whether a copy stays where the candidate predicted.

- All 199 completed copies hold their rail and settle under the candidate: 174
  by the measured-extreme call and 25 by the grid's calls. Resolved decay times
  are 9.5 to 39.6 µs, and 45.7 to 61.7 µs are recorded after the call.
- On the 174, the later means approach the threshold by at most 32% of the
  projected travel.
- RECORD-018's screen forecast 44 further rows to pass. 43 do once `t35` is
  included. The other, `mos_ss_res_bcs_cap_bcs_125_3p6V`, REF leading, release
  0.27820, is refused for its decay time (below).
- The [candidate's continuation screen](../corners/sustained-r19/continuation_screen_measured_extreme.csv)
  lists no 3.5 MHz copy any more, so it forecasts no further pass there from
  longer runs alone.

## Near the trip, at widths not seen before

RECORD-017 and RECORD-018 left open whether the candidate holds at widths it was
not chosen on and close to the trip. `n35` and `m35` put 30 new widths inside
the release brackets at all 15 -40 °C `res_wcs` corners and run them for 301 µs.

**Midpoints (`n35`).** 25 of the 27 completed copies leave the locked rail, 48 to
72 µs into the run, and settle OUT with 229 to 249 µs recorded afterwards. Their
widths become the new release upper edges. Neither the candidate nor the grid
called any of them settled before it left. This is weaker evidence than it
looks: those copies were still drifting when they crossed, so no checkpoint of
theirs reached the margin test. They show that the rule waits, not that the
candidate's margin is right. The other two, both signs at
`mos_ff_res_wcs_cap_wcs_m40_3p6V`, 0.30260, hold LOCK low for 301 µs at 104 mV
from the threshold. The candidate refuses them. They would need the 50 mV guard
removed to settle.
The two widths with an incomplete copy were repeated in `m35`, and all four of those
copies leave and settle OUT as well.

**Just above the lower edge (`m35`).** These widths sit 0.0006 or 0.0012 `T_ref`
above the candidate's release lower edge; `mos_ss_res_wcs_cap_wcs_m40_3V` has
none, so its width is 0.0013 below the midpoint. All 29 completed copies hold
LOCK low for 301 µs and end 100 to 132 mV from the threshold. The candidate
settles none of them. At these widths the recorded VWIN ripple and the 50 mV
guard use up the margin.

Removing the guard shows what the candidate's margin is worth there. Without it,
the 29 near-trip copies that hold with a usable decay (27 from `m35`, two from
`n35`) get 1,342 measured-extreme prefix calls. Recorded time of 4.9 to 189 µs
follows each call and contradicts none. These are the first calls of this kind
at widths and run lengths the candidate was not chosen on.

What this supports, and what it does not:

- With its guard, the candidate made no wrong call near the trip, because it made
  none on a copy that holds. So its settled grades near the trip remain untested.
- Its margin, without the guard, was right every time it was used on these unseen
  widths. This is no case for dropping the guard: RECORD-017 found eight copies
  elsewhere that pass the guard-free margin and then leave their rail.
- Together the two jobs place the release trip between the `m35` width (holds,
  screening only) and the `n35` width (confirmed OUT), 0.0012 to 0.0013 `T_ref`
  apart at 14 of the 15 corners. The confirmed brackets are
  about twice as wide.

## More evidence removed candidate passes

Without `m35` the candidate grid would hold 105 passes at 3.5 MHz. With it there
are 87. The 18 rows that drop out, at ten corners, keep all four edges and so
both brackets and the separation. They are now held by the new copy inside the
release bracket: on 17 rows it holds its rail but fails the margin test, and on
one it aborted. The grader leaves a row unresolved when any attempt at any width is
unsettled, even one strictly inside a confirmed bracket. A bench that samples near the trip
therefore loses passes for doing so. The grid of record is unaffected: 3.5 MHz
has no pass there either way. I left the grader unchanged. This adds to the
case for the ruling that RECORD-013 first asked for.

## The 40 µs decay bound mostly measures the start-up ramp

The rule refuses a copy when any decay time resolved on the final rail exceeds
40 µs. [decay_refusals.csv](../corners/sustained-r19/decay_refusals.csv) lists
the traces that the candidate refuses for this, cumulatively: 95 at 3.5 MHz and ten
at the other frequencies. At 3.5 MHz:

- On 93 of them every value above 40 µs ends within the first 36.3 µs, while
  VWIN still ramps down from its charged start by 19.5 mV or more per 4 µs. A
  ramp is not a decay, so the ratio of its steps says little about the final
  approach. Later values on those traces stay within the bound.
- On the other two, the excess comes from one or two triples whose means move by
  0.3 mV, close to the 0.1 mV resolution floor. One is RECORD-018's refused copy.
  The other is `mos_ss_res_bcs_cap_bcs_125_3p6V`, 0.27820, REF leading, in `t35`:
  21 of 23 triples give 10.7 to 19.7 µs, two give 81.1 and 177 µs, and the
  FB-leading copy resolves at most 19.7 µs.
- The 301 µs runs show the same pattern near the trip. At
  `mos_ss_res_wcs_cap_wcs_m40_3V`, 0.29370, the triple ending at 12 µs gives 41
  and 42 µs on the two signs, and every later one falls to a steady 12.5 µs.

As a what-if, the bench tests replay the candidate at 3.5 MHz with triples
that end in the first 40 µs ignored. 75 of the 95 traces then settle, 72 of them by the
RECORD-004 call, and 12 more rows pass with none lost. Under the grid's calls the
same change adds no pass. A one-off prefix check of the what-if made 35,603 calls and
found none contradicted.
This is a screen of saved traces and changes no grade.

## 50 MHz release ceiling

| Corner | Width | Both signs |
|---|---:|---|
| `mos_fs_res_wcs_cap_wcs_m40_3p6V` | 0.35800 | hold IN for 80 µs, 29 to 32 mV from the threshold, unsettled |
| `mos_fs_res_wcs_cap_wcs_m40_3p6V` | 0.36100 | leave by 12 µs and settle OUT |
| `mos_ff_res_wcs_cap_wcs_m40_3p6V` | 0.36000 | hold IN for 80 µs, 22 mV from the threshold, unsettled |

The FS trip therefore lies between 0.34850 (confirmed) and 0.36100, a bracket
1.25% wide, down from 1.94%. The held widths suggest it lies above 0.35800, but
they are screening evidence only. No held copy that close can settle: the 50 mV
guard alone exceeds its margin. A bracket of at most 1% needs a confirmed hold
at 0.35100 or above, or a switch at 0.35850 or below, and the runs at 0.35800
did not switch.

## Checks against recorded continuations

| Rule | Prefix calls | Measured-extreme calls | At -40 °C `res_wcs` | Contradicted |
|---|---:|---:|---:|---:|
| Grid's calls ([table](../corners/sustained-r19/prefix_check.csv)) | 32,895 | 0 | 0 | 0 |
| With the candidate ([table](../corners/sustained-r19/prefix_check_measured_extreme.csv)) | 34,630 | 1,735 | 222 | 0 |
| With the candidate and no guard ([table](../corners/sustained-r19/prefix_check_measured_extreme_no_guard.csv)) | 36,648 | 3,788 | 1,665 | 0 |

The [margin screen](../corners/sustained-r19/margin_screen_measured_extreme.csv)
still has 65 checkpoints at rest that precede a rail change, and the candidate
margin passes none of them. At 3.5 MHz they are all at corners other than -40 °C
`res_wcs`.

**Limits.** All of this covers recorded time. The 40 µs decay bound is checked
against each trace's own resolved decay and is otherwise assumed. The near-trip
runs at 3.5 MHz cover the release trip at -40 °C `res_wcs` only. No new run tests
the assertion trip at an unseen width.

## Worst measured corners at each band edge

| MHz | Band edge | Worst measured corner | Edge | Distance to the limit |
|---:|---|---|---:|---:|
| 3.5 | assertion ≥ 0.11 | `mos_ss_res_wcs_cap_wcs_125_3V` | 0.16670 | 0.0567 |
| 3.5 | assertion ≤ 0.25 | `mos_ff_res_wcs_cap_wcs_m40_3p6V` | 0.18990 | 0.0601 |
| 3.5 | release ≥ 0.18 | `mos_ss_res_bcs_cap_bcs_125_3V` | 0.27210 | 0.0921 |
| 3.5 | release ≤ 0.37 | `mos_ff_res_wcs_cap_wcs_m40_3p6V` | 0.30990 | 0.0601 |
| 24.4 | assertion ≥ 0.11 | `mos_ss_res_wcs_cap_wcs_125_3V` | 0.14420 | 0.0342 |
| 24.4 | assertion ≤ 0.25 | `mos_ff_res_wcs_cap_wcs_m40_3p6V` | 0.18940 | 0.0606 |
| 24.4 | release ≥ 0.18 | `mos_ss_res_bcs_cap_bcs_125_3V` | 0.25860 | 0.0786 |
| 24.4 | release ≤ 0.37 | `mos_ff_res_wcs_cap_wcs_m40_3p6V` | 0.34780 | 0.0222 |
| 50 | assertion ≥ 0.11 | `mos_ss_res_wcs_cap_wcs_125_3V` | 0.12990 | 0.0199 |
| 50 | assertion ≤ 0.25 | `mos_fs_res_wcs_cap_wcs_m40_3p6V` | 0.18530 | 0.0647 |
| 50 | release ≥ 0.18 | `mos_ss_res_bcs_cap_bcs_125_3V` | 0.24560 | 0.0656 |
| 50 | release ≤ 0.37 | `mos_tt_res_wcs_cap_wcs_m40_3p6V` | 0.36320 | 0.0068 |

## Remaining measurements and rulings

- **Ruling on the measured-extreme candidate.** Without it no row passes at
  3.5 MHz, and the grid's ripple bound of 0.23 to 0.70 V there means more runs
  will not change that.
- **Ruling on attempts at other widths.** Under the candidate, 114 rows at
  3.5 MHz meet every bracket, band, separation and flag test and are held only by
  an unsettled, aborted or timed-out attempt at another width. Under the
  grid's calls that holds for 30 rows over all frequencies.
- **Ruling on the decay bound**: whether it should skip the start-up ramp, and
  triples whose steps are near the resolution floor.
- **Ruling on the grid of record** and on verdicts that turn on the length of
  the last checkpoint, as in RECORD-016.
- **50 MHz.** 119 rows are unresolved and longer runs forecast no further pass
  under the grid's calls. A release lower edge is absent on 101 rows and an
  assertion upper edge on 90. The solver-convergence check is still owed.
- **24.4 MHz.** 134 rows are unresolved. The two incomplete RECORD-017 copies
  were not rerun.
- **SG13CMOS5L.** Nothing has been measured for this mechanism.

## Reproduction and provenance

- DUT, PFD, model and OSDI bytes as in RECORD-012. Every staged request matched
  the [manifest](../corners/staged_pdk.sha256.csv), and the collector matched every
  receipt to it. Candidate snapshot SHA-256
  `cfa49ac8e559f8489e7a8ce86d9f87c38d3b2c3484d40c82fd211e8ee244512d`, PFD export
  `8b5ae8e272b9607baceee735f7fbf8d83c5d02d48c061bf0d1b6ef5c137bd888`.
- PDK ihp-sg13g2 revision `5cccb161f7492697cfa52eb14dc03beb00bdca9e`, resting on
  the manifest match as in RECORD-007.
- ngspice 47 on the Spot batch fleet, klt 0.10.15 runner. Instance types, client
  versions and deck times are in the [reports](../corners/sustained-r19/reports/).
  [fleet_attempts.csv](../corners/sustained-r19/fleet_attempts.csv) lists each
  launch. One submission used up its 600 s capacity wait, was withdrawn and
  launched on the second try.
- Run 2027-01-02 UTC. [Checkpoints](../corners/sustained-r19/checkpoints.csv.gz)
  (new runs only), [observations](../corners/sustained-r19/observations.csv) and
  grids (cumulative), [request and receipt archive](../corners/sustained-r19/requests-and-receipts.tar.xz)
  (native waveforms are not archived).
- The [README](../README.md) gives the replay commands.
