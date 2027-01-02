# RECORD-020: inside starts enclose the resting level of held copies, and every worst band edge has a two-sided bracket

## Qualification result

The 810-row SG13G2 grid holds 524 passes, 0 measured misses, 286 unresolved rows
and 0 missing rows. RECORD-019 had 287 passes. No row lost its pass.

| MHz | Pass | Miss | Unresolved | Missing | Pass in RECORD-019 |
|---:|---:|---:|---:|---:|---:|
| 3.5 | 198 | 0 | 72 | 0 | 0 |
| 24.4 | 166 | 0 | 104 | 0 | 136 |
| 50 | 160 | 0 | 110 | 0 | 151 |

At the worst measured corner of all 12 band edges, both signs now have a settled
bracket of at most 1% of `T_ref` ([table](#worst-measured-corner-at-each-band-edge)).

The gain comes from a new kind of run and a new opt-in settling call, the
enclosure call. The [grid](../corners/sustained-r20/trips.csv) uses it together
with the three sets of calls of the RECORD-019 grid. What each set of calls gives
on the same checkpoints:

| Settling calls | 3.5 MHz | 24.4 MHz | 50 MHz | Table |
|---|---:|---:|---:|---|
| RECORD-019's, no enclosure | 0 | 138 | 152 | [trips_record014_calls.csv](../corners/sustained-r20/trips_record014_calls.csv) |
| RECORD-004, cycle-boundary and enclosure, no checkpoint-drift | 198 | 56 | 8 | [trips_record013_calls_enclosure.csv](../corners/sustained-r20/trips_record013_calls_enclosure.csv) |
| All, the grid | 198 | 166 | 160 | [trips.csv](../corners/sustained-r20/trips.csv) |

Every 3.5 MHz pass therefore stands without the checkpoint-drift call. Most
24.4 and 50 MHz passes still need it. The measured-extreme candidate of
RECORD-017 plays no part in any of these tables.

## Why a second start

Near a trip, a copy that holds LOCK rests close to the flipping threshold. The
earlier calls had to show from one side that it would not drift across, using an
assumed 40 µs decay bound, a worst-case ripple, a threshold from the balance decks
and a 50 mV guard. At 3.5 MHz the ripple bound alone is 0.23 to 0.70 V, so no run
length could settle those copies.

An **inside start** is a second run of the same width whose VWIN begins between
the flipping threshold and the level where the first copy rests. Under constant
drive and one LOCK rail, the net charge per cycle falls as VWIN rises, so there is
one resting level, both copies approach it, and neither can pass the other. If the
inside start holds LOCK and moves *away* from the threshold until it meets the
first copy, the resting level is enclosed by measurements on both sides. The
inside start has also held LOCK from closer to the threshold than that level.

`sustained.enclosure` requires all of this on two completed, drive-verified runs
of the same corner, sign, width and frequency:

- both hold the starting rail on every driven cycle, the inside start for 40 µs or more;
- the inside start moves away from the threshold by at least 2 mV and does not turn
  back by more than 10% of that movement;
- the two end within 10% of that movement of each other;
- the inside start's closest VWIN extreme is in its first checkpoint, and is closer to the
  threshold than the last checkpoint of either copy by more than the remaining gap.

It uses no threshold, decay time, ripple bound or guard. Its limits were committed
in `1a9f54e0`, after three local probes and before any fleet result, and have not
changed. It settles only the ordinary copy, and only when every other call has left
it open. Inside starts are never trip observations themselves.

**What it assumes.** That VWIN is the one slow state. LOCK is a second state close
to a trip: in the local probes it lifted to 0.4 V and then regenerated with VWIN
still about 11 to 13 mV from the static threshold. The test covers this by requiring a
clean rail on every cycle and no turning back, and the controls below test it.
Like every call here, it covers recorded time and a simulation without noise.

## Deck

`ladder-build --inside-points` adds three lines to an ordinary traced PFD deck and
changes nothing else (a test compares the two). A source holds VWIN at the chosen
level through the idle first period and its conductance falls to exactly zero at
0.995 `T_ref`, before the first PFD edge. An `.ic` picks the LOCK state, because
the level lies inside the Schmitt hysteresis. `inside_start.py place` chooses the level from
the last checkpoint of the ordinary copy: half the remaining room, at most 60 mV
nearer the threshold. Thresholds are used for that placement only.
Of 1,357 open sign-widths in the RECORD-019 grid, 57 had less than 21 mV of room and could
not be placed. Of the rest, the jobs cover those whose row could then pass, and the release ceiling corners.

## What ran

[planned_points.csv](../corners/sustained-r20/planned_points.csv) lists every deck.
Each list was committed before its job returned.

| Jobs | Purpose | MHz | Decks | Completed |
|---|---|---:|---:|---:|
| `n50a` | inside starts at the release ceiling corners, and others | 50 | 16 | 16 |
| `n50b` | inside starts | 50 | 32 | 31 |
| `f50` | ordinary starts at `mos_tt`, either side of its release trip | 50 | 4 | 4 |
| `c50t` | solver check of the three ceiling brackets, and four aborted widths | 50 | 22 | 22 |
| `c50g` | one more width at the `mos_ff` ceiling corner, both starts | 50 | 4 | 4 |
| `n24a` | inside starts | 24.4 | 32 | 32 |
| `n24b` | inside starts | 24.4 | 25 | 25 |
| `a24` | aborted widths that alone held a row, both starts | 24.4 | 40 | 40 |
| `s35a` | inside starts and the 60 controls | 3.5 | 254 | 252 |
| `s35b1` | inside starts | 3.5 | 97 | 96 |
| `s35b2` | inside starts | 3.5 | 96 | 95 |
| `s35c` | inside starts | 3.5 | 193 | 192 |
| `a35r` | aborted widths that alone held a row, both starts | 3.5 | 55 | 52 |
| `l35a` | longer pairs at slow widths (170 and 100 µs) | 3.5 | 46 | 46 |
| `l35b` | longer pairs at slow widths (170 and 100 µs) | 3.5 | 44 | 44 |
| `e24a` | release upper edges at corners that had none | 24.4 | 16 | 14 |

All decks use `--stim pfd --trace --pwl --trtol 1`, one PFD polarity each. `a35r`, `a24`,
`c50t` and `e24a` are trapezoidal, the others Gear. The drive check passed on
all 500,692 observed cycles. [inside_outcomes.csv](../corners/sustained-r20/inside_outcomes.csv)
has one row per inside start.

| Inside start, controls excluded | 3.5 MHz | 24.4 MHz | 50 MHz |
|---|---:|---:|---:|
| encloses | 606 | 65 | 52 |
| copies still apart | 28 | 1 | 0 |
| incomplete | 4 | 0 | 1 |
| per-cycle continuation unavailable | 4 | 0 | 0 |
| inside start did not move away | 0 | 1 | 3 |
| no completed far copy | 1 | 0 | 0 |

Where the two copies are still apart, they were closing on each other from both
sides when the runs ended, at slow corners. The longer pairs `l35a` and `l35b` closed
most of them.

## Checks on the call

- **Controls.** 60 inside starts were placed at 3.5 MHz widths where an earlier copy
  held its rail for at least 20 µs and then left it. This is the case the call must refuse.
  59 completed. All 59 left the rail and none supports a call at any cut.
- **Cut runs.** Both copies were cut at every checkpoint (the inside start from 40 µs
  on) and the cut pair was graded. 76,423 pairs of cuts satisfy the call and no recorded
  continuation contradicts one.
- **Agreement.** On the pairs that enclose, the two copies end at most 5.2 mV apart
  after starting on opposite sides.

## Solver check at the 50 MHz release ceiling

`c50t` repeats the three worst release brackets with trapezoidal integration.

| Corner (`res_wcs_cap_wcs`, -40 °C, 3.6 V) | Width | Gear | Trapezoidal |
|---|---:|---|---|
| `mos_ff` | 0.35550 | both signs hold, enclosed | both signs hold, enclosed |
| `mos_ff` | 0.36280 | both signs OUT (RECORD-007) | both signs OUT |
| `mos_fs` | 0.35450 | both signs hold, enclosed | both signs hold, enclosed |
| `mos_fs` | 0.36100 | both signs OUT (RECORD-019) | both signs OUT |
| `mos_tt` | 0.35000 | both signs hold, enclosed | both signs hold; REF leading enclosed, FB leading moved only 0.9 mV |
| `mos_tt` | 0.35800 | both signs OUT | both signs OUT |

Every width ends on the same rail under both methods. The resting VWIN of the held
copies differs by at most 4.2 mV. From the measured slope of about 6.9 V per `T_ref`
at these corners, that shifts a trip by about 0.0006 `T_ref` (12 ps). The largest
confirmed edge is 144 ps under the ceiling. At `mos_ff`, 0.35780, REF leading, the
short RECORD-004 run (trapezoidal, pulse sources, default `trtol`) still settles on
the other rail, so the grid excludes that width and uses 0.35550 to 0.36280.

## Worst measured corner at each band edge

| MHz | Band edge | Corner | Edge | Distance | FB leading bracket | REF leading bracket |
|---:|---|---|---:|---:|---|---|
| 3.5 | assertion ≥ 0.11 | `mos_ss_res_wcs_cap_wcs_125_3V` | 0.16670 | 0.0567 | 0.16670–0.17640 | 0.16670–0.17640 |
| 3.5 | assertion ≤ 0.25 | `mos_ff_res_wcs_cap_wcs_m40_3p6V` | 0.18990 | 0.0601 | 0.17990–0.18990 | 0.17990–0.18990 |
| 3.5 | release ≥ 0.18 | `mos_ss_res_bcs_cap_bcs_125_3V` | 0.27610 | 0.0961 | 0.27610–0.28090 | 0.27610–0.28090 |
| 3.5 | release ≤ 0.37 | `mos_ff_res_wcs_cap_wcs_m40_3p6V` | 0.30990 | 0.0601 | 0.30200–0.30385 | 0.30200–0.30990 |
| 24.4 | assertion ≥ 0.11 | `mos_ss_res_wcs_cap_wcs_125_3V` | 0.14420 | 0.0342 | 0.14420–0.15320 | 0.14420–0.15320 |
| 24.4 | assertion ≤ 0.25 | `mos_ff_res_wcs_cap_wcs_m40_3p6V` | 0.18940 | 0.0606 | 0.17940–0.18940 | 0.17940–0.18940 |
| 24.4 | release ≥ 0.18 | `mos_sf_res_bcs_cap_bcs_125_3V` | 0.26070 | 0.0807 | 0.26070–0.27050 | 0.26070–0.27050 |
| 24.4 | release ≤ 0.37 | `mos_ff_res_wcs_cap_wcs_m40_3p6V` | 0.34280 | 0.0272 | 0.33780–0.34280 | 0.33780–0.34280 |
| 50 | assertion ≥ 0.11 | `mos_ss_res_wcs_cap_wcs_125_3V` | 0.12990 | 0.0199 | 0.13480–0.13980 | 0.12990–0.13980 |
| 50 | assertion ≤ 0.25 | `mos_fs_res_wcs_cap_wcs_m40_3p6V` | 0.18530 | 0.0647 | 0.17550–0.18530 | 0.17550–0.18530 |
| 50 | release ≥ 0.18 | `mos_ss_res_bcs_cap_bcs_125_3V` | 0.24560 | 0.0656 | 0.24560–0.25560 | 0.24560–0.25560 |
| 50 | release ≤ 0.37 | `mos_ff_res_wcs_cap_wcs_m40_3p6V` | 0.36280 | 0.0072 | 0.35780–0.36280 | 0.35550–0.36280 |

The largest confirmed 50 MHz release edge moves from 0.36320 (`mos_tt`) to 0.36280
(`mos_ff`), because `mos_tt` now switches at 0.35800. No 50 MHz row can miss the release
ceiling or the assertion floor: every one has a confirmed release upper edge and
assertion lower edge in band. The smallest measured separation is still 2.010 ns against 1.472 ns, at
`mos_ss_res_bcs_cap_bcs_125_3V`, 50 MHz, REF leading, an unresolved row.

Edges with no confirmed endpoint cannot appear in that table:

| MHz | Assertion lower | Assertion upper | Release lower | Release upper |
|---:|---:|---:|---:|---:|
| 3.5 | 4 | 11 | 11 | 0 |
| 24.4 | 7 | 18 | 16 | 24 |
| 50 | 0 | 77 | 85 | 0 |

## Unresolved rows and validation owed

The `note` column of the [grid](../corners/sustained-r20/trips.csv) gives the reason for each of the 286
unresolved rows. 66 of them (36 at 3.5, 21 at 24.4, 9 at 50 MHz) meet every bracket, band,
separation and flag test and are held only by an unsettled attempt at another width.
The grader was not changed.

- 50 MHz: 77 rows lack an assertion upper edge and 85 a release lower edge. These were
  not placed here, because few of those rows would have passed on inside starts alone.
- 3.5 and 24.4 MHz: the edges in the table above, mostly where the ordinary run aborted.
- The solver check covers the 50 MHz release ceiling only. Hot SS at 50 MHz
  still has widths with opposite settled rails (RECORD-006, RECORD-014).
- The checkpoint-drift call, which most 24.4 and 50 MHz passes use, is still checked
  against recorded time only.
- No mismatch, layout or noise. Nothing has been measured for this mechanism on SG13CMOS5L.

## Reproduction and provenance

- DUT, PFD, model and OSDI bytes as in RECORD-012. Every staged request matched the
  [manifest](../corners/staged_pdk.sha256.csv), and the collector matched every receipt to it.
  Candidate snapshot SHA-256 `cfa49ac8e559f8489e7a8ce86d9f87c38d3b2c3484d40c82fd211e8ee244512d`,
  PFD export `8b5ae8e272b9607baceee735f7fbf8d83c5d02d48c061bf0d1b6ef5c137bd888`.
- PDK ihp-sg13g2 revision `5cccb161f7492697cfa52eb14dc03beb00bdca9e`, resting on the manifest match as in RECORD-007.
- ngspice 47 on the Spot batch fleet. Instance types, client versions and deck times are in the
  [reports](../corners/sustained-r20/reports/). [fleet_attempts.csv](../corners/sustained-r20/fleet_attempts.csv)
  lists each launch. Spot reclaimed two jobs (`s35b`, `a35`), which were rerun as `s35b1`, `s35b2` and `a35r`.
  `e24b`, 16 more release upper edges at 24.4 MHz, finished with an error status after the cutoff for this record. Its results
  were not collected or read. Its widths are in [uncollected_points.csv](../corners/sustained-r20/uncollected_points.csv) and
  `klt sim --attach klt-sim-8d5180ee00cc` can still fetch it while the fleet keeps the job.
  `n50b` reached the 3,600 s job ceiling with 31 of 32 decks complete.
- A first version of the hold released VWIN at 0.8 to 0.9 `T_ref`. A local probe showed VWIN rising past its
  resting level before the first pulse, so its two submissions were withdrawn before launch.
  The probes ran locally, one deck at a time, and grade nothing.
- Run 2027-01-02 UTC. [Ordinary](../corners/sustained-r20/checkpoints.csv.gz) and
  [inside-start](../corners/sustained-r20/inside_checkpoints.csv.gz) checkpoints hold new runs only;
  [observations](../corners/sustained-r20/observations.csv) and grids are cumulative.
  [Requests and receipts](../corners/sustained-r20/requests-and-receipts.tar.xz) are archived, native waveforms are not.
- The [README](../README.md) gives the replay commands.
