# RECORD-003: bounded settling rule, saved-data replay and near-estimate PFD points at 50 MHz

## Verdict

Issue #762, [DR-021](../../../spec/decision-records/DR-021-lock-detector-current-ratio.md).
**Neither DR outcome is established.** No row is a measured miss, no row is a
pass, and coverage is incomplete. The decision stays open. RECORD-001,
RECORD-002 and their data are unchanged.

Combined grades: [trips_pfd_bounded.csv](../corners/trips_pfd_bounded.csv), one
row per frequency x corner x sign with brackets in fractions of `T_ref` and in
ns, delay pair, steady flag, grade and reason.

| MHz | Pass | Miss | Unresolved | Missing |
|---:|---:|---:|---:|---:|
| 3.5 | 0 | 0 | 219 | 51 |
| 24.4 | 0 | 0 | 4 | 266 |
| 50 | 0 | 0 | 37 | 233 |

A `missing` row lacks an observed trip bound on at least one side. An
`unresolved` row has observations but no qualifying grade; its `note` names the
cause (aborted or drifting point, bracket wider than 1%, ideal-pulse rows set
aside). A row can carry several causes:

| MHz | Aborted | Drifting | Wider than 1% | 1% brackets obtained (assertion / release) |
|---:|---:|---:|---:|---:|
| 3.5 | 40 | 22 | 12 | 1 / 0 |
| 24.4 | 2 | 4 | 6 | 0 / 0 |
| 50 | 8 | 136 | 164 | 9 / 3 |

## Settling rule

The RECORD-001/002 rule accepted a rail state only if the VWIN window average
had visibly moved toward that state. A node resting at equilibrium cannot show
that movement. The replacement rests on one property of this circuit: under a
constant error duty the net current into VWIN falls as VWIN rises, so VWIN
relaxes monotonically to one equilibrium. A copy whose LOCK is on one rail over
the final window is **settled** when either

- **(a)** VWIN is moving away from the Schmitt threshold that would flip it, by
  more than 0.1 mV between the two-period windows, or
- **(b)** `max(|drift|, 0.1 mV) * 40 us / (2 T_ref)`, plus the ripple bound
  `25 * 1.5 uA * tau / 5.48 pF`, plus 50 mV, is less than the distance from VWIN to
  that threshold.

Otherwise it is unresolved. A window with both rails (TOG) is unresolved, as
before. Thresholds are the per-corner `vth_rising_v` / `vth_falling_v` measured
by the balance decks.

The 5.48 pF is a lower bound on XCW (`cap_cmim` 45 u x 45 u x 2) alone. A one-capacitor
AC probe with the staged capacitor cards gives 5.480627 pF at `cap_bcs` -40 C, the
smallest of the three temperatures (125 C: 5.483939 pF); `cap_typ` and the other
non-statistical corner are larger. The nominal 6 pF would understate the ripple there.
Other loading on VWIN only adds capacitance.

The 40 us constant is about 3x the relaxation time seen in one local
single-corner probe (`mos_tt_res_typ_cap_typ_27_3p3V`, 3.5 MHz, ideal pulses,
release side at the estimate minus 0.01): the two-period averages approached
equilibrium with a time constant of about 14 us. That probe is one corner, so
the bound is not proven at cold, high-resistance corners; a slower corner would
make (b) optimistic. The ripple and unit-current numbers are hand bounds.

**Disclosure.** The rule was written after RECORD-002 had shown that the old one
left most rows unsettled. Its constants come from the circuit and the probe and
were fixed before the new fleet data came back.

| Required behaviour | Test in [test_run_tbr.py](../testbench/test_run_tbr.py) |
|---|---|
| Stable rail with zero drift is settled | `test_stable_rail_with_zero_drift_is_settled` |
| Clean rail that can still cross is rejected | `test_clean_rail_that_can_still_cross_is_not_settled` |
| Ambiguous late transition stays unresolved | `test_ambiguous_late_transition_is_unresolved` |

The grader also now enforces the issue's 1% bracket limit: a row whose trip is
bracketed wider than 0.01 `T_ref`, compared at the 5-decimal width precision, can be
a miss but not a pass.
`replay --rule drift-sign` still reproduces `trips.csv` and
`trips_pfd_delay.csv` byte for byte.

## Replay of the saved PFD observations

No new simulation; [trips_saved_bounded.csv](../corners/trips_saved_bounded.csv).
Completed copy rows that changed from unsettled to settled:

| File | Completed rows | Unsettled to settled | Settled under both | Unsettled under both |
|---|---:|---:|---:|---:|
| `ladder_raw_pfd_3p5mhz_shard0.csv` | 494 | 467 | 10 | 17 |
| `ladder_raw_pfd_extremes.csv` | 62 | 34 | 20 | 8 |

No row went from settled to unsettled. Row verdicts changed only from missing to
unresolved (216 at 3.5 MHz, 2 at 24.4 MHz, 3 at 50 MHz). No pass or miss
appeared. Many single-trip band grades became `pass`, on brackets too wide to
count.

## New PFD points

Widths at the current-balance estimate - 0.01, + 0.00 and + 0.01 `T_ref` for
both starts and both signs, `--stim pfd`, 14 us. VWIN now starts at 1.0 V
(discharged) and 2.2 V (charged), outside the hysteresis band at every corner.
The grid was split by point index, so **a subset of shards gives a subset of
widths at every corner**, not all widths at some corners.

| Fleet job | Content | Decks passed / errored | Raw file |
|---|---|---|---|
| `klt-sim-3a6f8a017745` | 50 MHz shard 0/10 | 78 / 3 | `ladder_raw_pfd_50mhz_near.csv` |
| `klt-sim-8e61688e7b25` | 50 MHz shard 7/10 | 81 / 0 | same |
| `klt-sim-64908f441b7a` | 50 MHz shard 8/10 | 80 / 1 | same |
| `klt-sim-1c1631faa336` | 3.5 MHz, three extreme corners, estimate +/-0.005 and +/-0.015, 20 us | 20 / 4 | `ladder_raw_pfd_extremes_near_3p5mhz.csv` |
| `klt-sim-88966fdfe2fc` | three balance estimates, `trtol=1` | 3 / 0 | `balance_estimate_err_retry3.csv` |

Not run: the other seven 50 MHz shards, all 24.4 MHz shards, the 3.5 MHz
near-estimate grid, the 3.5 MHz shard 1/2 that RECORD-002 lacked, and the 24.4
and 50 MHz extreme-corner jobs. The shared fleet's vCPU budget was full
(`batch_no_capacity`); the queued jobs were cancelled at the session deadline.

What the returned 50 MHz points show. "Estimate" here is the value that placed the
width: the `partial` and `remaining` balance files, with `mos_tt` borrowed at the three
corners that had none. It is not the later `retry3` value for those corners. These
inputs reproduce all 243 committed widths.

- At the release estimate itself, 91 completed copies read settled OUT and 11
  read IN while still moving. Where OUT is settled, the PFD-driven release trip
  lies below the estimate, which moves away from the 0.37 ceiling.
- No returned release upper bound exceeds 0.37 `T_ref`.
- At the release estimate - 0.01, all 54 completed copies read IN, but only 3
  are settled; the other 51 were still moving at 14 us.
- At assertion, every completed estimate - 0.01 copy reads IN and is settled. At
  estimate + 0.01, 39 are settled OUT and 69 were still moving.
- The 486 completed or aborted copy rows include 320 settled, 158 unsettled and
  8 aborted. A second round needs longer runs or widths farther from the trip
  on the slow side.

## Three missing balance estimates

`trtol=1` completed all three corners RECORD-002 listed as aborted
([balance_estimate_err_retry3.csv](../corners/balance_estimate_err_retry3.csv),
estimate only, excluded from pass/miss). Estimates now cover 135/135. Their
values lie inside the previous extrema, so the predicted worst corners stay
`mos_ff_res_wcs_cap_wcs_m40_3p6V` (both edges high),
`mos_ss_res_wcs_cap_wcs_125_3V` and `mos_ss_res_bcs_cap_bcs_125_3V` (low).

## Worst-case corners

**Not confirmed.** Brackets in fractions of `T_ref` (assertion; release). `NA`
or a zero lower edge means that side has no settled observation.

| Corner | MHz | neg | pos |
|---|---:|---|---|
| `ss_bcs` 125 C 3.0 V | 3.5 | 0.167-0.187; 0.268-0.288 | 0.167-0.177; 0.268-0.288 |
| `ss_wcs` 125 C 3.0 V | 3.5 | 0.157-0.187; 0.271-0.301 | 0.157-0.187; 0.271-0.301 |
| `ff_wcs` -40 C 3.6 V | 3.5 | 0-0.186; 0-0.285 | NA; 0-0.320 |
| `ss_bcs` 125 C 3.0 V | 24.4 | 0.118-0.170; 0-0.287 | same |
| `ss_wcs` 125 C 3.0 V | 24.4 | 0.118-0.169; 0-0.297 | same |
| `ff_wcs` -40 C 3.6 V | 24.4 | 0.118-0.199; NA | same |
| `ss_bcs` 125 C 3.0 V | 50 | 0.118-0.155; 0.236-0.266 | same |
| `ss_wcs` 125 C 3.0 V | 50 | 0.125-0.155; 0.249-0.289 | 0.125-0.145; 0-0.289 |
| `ff_wcs` -40 C 3.6 V | 50 | 0.168-0.198; 0-0.370 | same |

The high extreme still aborts: 4 of the 24 new 3.5 MHz decks, all on
`mos_ff` cold. Those jobs were built without `trtol=1`.

**One saved observation is suspect.** On `mos_ff` cold at 3.5 MHz, the
`ladder_raw_pfd_extremes.csv` point at width 0.2849 (charged start) reads OUT at
0.03 V on the `neg` copy, which rule (b) accepts, while the `pos` copy of the
same deck reads IN at 2.58 V and the new 0.2899 and 0.2999 points are still IN.
The cause is not known. Treat the `neg` release upper bound of 0.2849 as
unconfirmed and rerun it with `trtol=1`; the row is unresolved either way.

## DUT, PDK, models and engine

- DUT: [lock_detector_ratio](../netlist-snapshots/lock_detector_ratio.spice),
  SHA256 `cfa49ac8e559f8489e7a8ce86d9f87c38d3b2c3484d40c82fd211e8ee244512d`.
- PFD: `design/netlist/pfd.spice`, SHA256 `8b5ae8e272b9607baceee735f7fbf8d83c5d02d48c061bf0d1b6ef5c137bd888`.
- PDK: ihp-sg13g2 `5cccb161f7492697cfa52eb14dc03beb00bdca9e`. `cornerMOShv.lib`,
  `cornerRES.lib`, `cornerCAP.lib` (selected per corner) and the psp103,
  psp103_nqs, mosvar and r3_cmc OSDI objects were staged per job, with digests
  equal to [the manifest](../corners/staged_pdk.sha256.csv).
- Delay pairs: reused from `delay_candidate_135.csv` (same DUT and model bytes).
- Engine: ngspice 47, fleet runner klt 0.10.9. Per-job reports are
  `corners/engine_<job>.json`.

## Still owed

- The remaining 24.4 and 50 MHz shards and the 3.5 MHz near-estimate grid,
  split by corner so that each returned job brackets whole corners.
- Second-round widths where a bracket is one-sided or wider than 1%.
- Retry of aborted decks with `ladder-build --trtol 1`.
- Settled confirmation at the three extreme corners, both signs.
- A relaxation-time check at cold, high-resistance corners for rule (b).
- Schematic rework, paired mismatch, layout, wrapper qualification and every
  SG13CMOS5L result.
