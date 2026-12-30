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
| 3.5 | 0 | 0 | 222 | 48 |
| 24.4 | 0 | 0 | 4 | 266 |
| 50 | 0 | 0 | 39 | 231 |

**Most saved PFD observations have not had their drive checked** (see
[PFD drive check](#pfd-drive-check)). The brackets below are provisional on that
account, and such a row cannot be graded pass or miss.

A `missing` row lacks an observed trip bound on at least one side. An
`unresolved` row has observations but no qualifying grade; its `note` names the
cause (aborted or drifting point, bracket wider than 1%, ideal-pulse rows set
aside). A row can carry several causes:

| MHz | Aborted | Drifting | Wider than 1% | 1% brackets obtained (assertion / release) |
|---:|---:|---:|---:|---:|
| 3.5 | 40 | 12 | 8 | 1 / 0 |
| 24.4 | 2 | 4 | 6 | 0 / 0 |
| 50 | 8 | 138 | 167 | 9 / 1 |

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
  `I_max * tau / 5.48 pF`, plus 50 mV, is less than the distance from VWIN to
  that threshold.

Otherwise it is unresolved. A window with both rails (TOG) is unresolved, as
before. Thresholds are the per-corner `vth_rising_v` / `vth_falling_v` measured
by the balance decks.

The 5.48 pF is a lower bound on XCW (`cap_cmim` 45 u x 45 u x 2) alone. A one-capacitor
AC probe with the staged capacitor cards gives 5.480627 pF at `cap_bcs` -40 C, the
smallest of the three temperatures (125 C: 5.483939 pF); `cap_typ` and the other
non-statistical corner are larger. The nominal 6 pF would understate the ripple there.
Other loading on VWIN only adds capacitance.

`I_max` is measured at each of the 135 corners
([discharge_imax.csv](../corners/discharge_imax.csv), fleet job
`klt-sim-859bfcf49640`): a DC operating point of the DUT with ERR high, VWIN
clamped at VDD and a zero-volt sense source in the drain of XMSA. VDD is the
highest VWIN can reach, and the switch current rises with VWIN. It spans 15.6 to
48.3 uA. The charging leg is ignored, which only enlarges the bound. The earlier
hand bound of 25 x 1.5 uA = 37.5 uA was wrong: a local DC probe at
`mos_fs_res_bcs_cap_bcs_125_3p6V` with VWIN at 1.63197 V reads 46.758 uA.
Replacing 37.5 uA with the measured values, with the same drive exclusions,
newly settles 29 copy rows and unsettles 2.

The 40 us constant is about 3x the relaxation time seen in one local
single-corner probe (`mos_tt_res_typ_cap_typ_27_3p3V`, 3.5 MHz, ideal pulses,
release side at the estimate minus 0.01): the two-period averages approached
equilibrium with a time constant of about 14 us. That probe is one corner, so
the bound is not proven at cold, high-resistance corners; a slower corner would
make (b) optimistic. The 50 mV guard is a hand bound.

**Disclosure.** The rule was written after RECORD-002 had shown that the old one
left most rows unsettled. `TAU_MAX`, the drift resolution and the guard were
fixed before the new fleet data came back. The ripple inputs were not: the
capacitance (6 pF to 5.48 pF), the discharge current (37.5 uA to the measured
values) and the PFD drive check were all revised in review, after the run.

The `state` and `settled` columns of the raw ladder files are those computed at
collection time and are kept as collected. In
`ladder_raw_pfd_50mhz_near.csv` five `settled` bits differ from the current
rule. `replay`, and every table and count here, recomputes both columns.

## PFD drive check

A settled LOCK rail bounds a trip only if the PFD delivered the requested width.
Under the default solver tolerances a PFD copy can switch to the complementary
pulse during a run, giving an ERR duty near `1 - tau/T_ref`. PFD decks now
measure the average of ERR/VDD over the four final periods, and a copy more than
0.05 away from the requested fraction is excluded from the brackets. Its raw row
is kept. `trtol=1` is reported by review to remove the flip in one case; that run
is not recorded here.

The review found six such observations. Their decks were rebuilt with the
original start voltages (`--legacy-starts` for the five older ones) and rerun
with the ERR measurement: fleet jobs `klt-sim-c2c29c905732` and
`klt-sim-4b94a92c88ab`. The final VWIN averages equal the committed ones for all
12 copies, and [pfd_drive_check.csv](../corners/pfd_drive_check.csv) has six
failed and six good copies.

| Corner (3.5 MHz) and copy | Start | Requested | ERR duty |
|---|---|---:|---:|
| `ff_wcs` -40 C 3.6 V neg | discharged | 0.1859 | 0.8147 |
| `ff_wcs` -40 C 3.6 V neg | charged | 0.2849 | 0.7157 |
| `ff_wcs` -40 C 3.0 V neg | discharged | 0.1180 | 0.8826 |
| `fs_bcs` -40 C 3.3 V neg | discharged | 0.1180 | 0.8826 |
| `sf_bcs` -40 C 3.3 V neg | discharged | 0.1180 | 0.8827 |
| `ss_typ` 27 C 3.6 V pos | charged | 0.2726 | 0.7281 |

**No other saved PFD observation has been checked.** The six are not known to be
the only failures, at 3.5 MHz or elsewhere. Unchecked observations still enter
the brackets, the row's `note` says `PFD drive unchecked`, and the row cannot be
a pass or a miss.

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
| `ladder_raw_pfd_3p5mhz_shard0.csv` | 494 | 477 | 10 | 7 |
| `ladder_raw_pfd_extremes.csv` | 62 | 34 | 20 | 8 |

No row went from settled to unsettled. Row verdicts changed only from missing to
unresolved (220 at 3.5 MHz, 2 at 24.4 MHz, 3 at 50 MHz). No pass or miss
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
| `klt-sim-859bfcf49640` | DC maximum discharge current, 135 corners | 135 / 0 | `discharge_imax.csv` |
| `klt-sim-c2c29c905732`, `klt-sim-4b94a92c88ab` | drive check of six saved decks | 6 / 0 | `pfd_drive_check.csv` |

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
- At the release estimate - 0.01, all 54 completed copies read IN, but only 2
  are settled; the other 52 were still moving at 14 us.
- At assertion, every completed estimate - 0.01 copy reads IN and is settled. At
  estimate + 0.01, 42 are settled OUT and 66 were still moving.
- The 486 completed or aborted copy rows include 322 settled, 156 unsettled and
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
| `ff_wcs` -40 C 3.6 V | 3.5 | NA; 0-0.320 | NA; 0.290-0.320 |
| `ss_bcs` 125 C 3.0 V | 24.4 | 0.118-0.170; 0-0.287 | same |
| `ss_wcs` 125 C 3.0 V | 24.4 | 0.118-0.169; 0-0.297 | same |
| `ff_wcs` -40 C 3.6 V | 24.4 | 0.118-0.199; NA | same |
| `ss_bcs` 125 C 3.0 V | 50 | 0.118-0.155; 0.236-0.266 | same |
| `ss_wcs` 125 C 3.0 V | 50 | 0.125-0.155; 0.249-0.289 | 0.125-0.145; 0-0.289 |
| `ff_wcs` -40 C 3.6 V | 50 | 0.168-0.198; 0-0.370 | same |

The high extreme still aborts: 4 of the 24 new 3.5 MHz decks, all on
`mos_ff` cold. Those jobs were built without `trtol=1`.

The `neg` copy at `mos_ff` cold 3.5 MHz, width 0.2849, which read OUT while its
`pos` twin read IN, is one of the failed drive observations above and no longer
bounds the release trip.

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
- A drive check of every saved PFD observation that bounds a trip (rerun the
  deck with the ERR measurement, or replace it with a new point).
- A relaxation-time check at cold, high-resistance corners for rule (b).
- Schematic rework, paired mismatch, layout, wrapper qualification and every
  SG13CMOS5L result.
