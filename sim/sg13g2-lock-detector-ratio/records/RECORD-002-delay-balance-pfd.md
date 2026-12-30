# RECORD-002: delay pairs, remaining balance estimates and partial PFD-driven ladder

## Verdict

Issue #762, [DR-021](../../../spec/decision-records/DR-021-lock-detector-current-ratio.md).
**Neither DR outcome is established.** No PFD-driven row is a settled miss and
none is a pass. Most of the grid is still missing, so the candidate is neither
qualified nor rejected. This record adds to RECORD-001 and does not edit it.

Combined grades are in [trips_pfd_delay.csv](../corners/trips_pfd_delay.csv)
(135 corners x 2 signs x 3 frequencies; every unresolved and missing row is
listed there with its reason). DUT aborts are listed per unit in the raw files.

| MHz | Pass | Miss | Unresolved | Missing |
|---:|---:|---:|---:|---:|
| 3.5 | 0 | 0 | 2 | 268 |
| 24.4 | 0 | 0 | 2 | 268 |
| 50 | 0 | 0 | 3 | 267 |

## DUT, PDK, models and engine

- DUT: hand-written [lock_detector_ratio](../netlist-snapshots/lock_detector_ratio.spice),
  SHA256 `cfa49ac8e559f8489e7a8ce86d9f87c38d3b2c3484d40c82fd211e8ee244512d`
  (unchanged since RECORD-001), with `design/netlist/pfd.spice`.
- PDK: ihp-sg13g2 `5cccb161f7492697cfa52eb14dc03beb00bdca9e`. The model cards
  (`cornerMOShv.lib`, `cornerRES.lib`, `cornerCAP.lib`, selected per corner) and
  the psp103, psp103_nqs, mosvar and r3_cmc OSDI objects were staged with each
  job. Their digests matched [the manifest](../corners/staged_pdk.sha256.csv)
  before submission.
- Engine: ngspice 47, fleet runner klt 0.10.9, client klt
  0.10.16.dev285+gf591fef18ab6. Engine reports are `corners/engine_<job>.json`.

| Fleet job | Content | Result |
|---|---|---|
| `klt-sim-33495f579caf` | 135 delay, 40 balance, 36 extreme PFD decks | returned, 7 decks errored |
| `klt-sim-a82bc2560604` | 3.5 MHz PFD shard 0/2 (270 decks) | returned, 23 decks errored |
| `klt-sim-5ecc85936caf` | 24.4 MHz PFD shard 1/2 | cancelled at the session deadline |
| `klt-sim-ba9b29508b03` | 50 MHz PFD shard 0/2 | cancelled at the session deadline |

The other PFD shards (3.5 MHz 1/2, 24.4 MHz 0/2, 50 MHz 1/2) never launched:
fleet vCPU budget, instance cap or launch timeout. Shard 0/2 holds one width
per start at each corner, so on its own it brackets no trip, and its 3.5 MHz
corners stay `missing` until shard 1/2 runs.

## Delay pairs (complete)

[delay_candidate_135.csv](../corners/delay_candidate_135.csv): 135/135 corners,
PFD-driven loaded delay and bare step. Bare 2.603 to 6.981 ns, loaded 2.643 to
7.089 ns, loaded minus bare 40 to 108 ps. **All 135 clear both 2.5 ns floors.**
The chain still provides no pulse filtering in the flag path (DR-021).

## Balance estimates (estimate only, grade nothing)

[balance_estimate_err_remaining.csv](../corners/balance_estimate_err_remaining.csv)
adds 37 of the 40 corners RECORD-001 lacked, for 132/135. Three corners aborted:
`mos_fs_res_typ_cap_typ_m40_3p6V`, `mos_fs_res_wcs_cap_wcs_27_3p3V` and
`mos_sf_res_wcs_cap_wcs_m40_3V`. Over the 132:

| MHz | assertion / T | release / T |
|---:|---:|---:|
| 3.5 | 0.1717 to 0.1809 | 0.2825 to 0.3049 |
| 24.4 | 0.1492 to 0.1794 | 0.2672 to 0.3428 |
| 50 | 0.1348 to 0.1783 | 0.2556 to 0.3678 |

The band extremes are still the three corners RECORD-001 named. The thinnest
margin is still release at 50 MHz, 0.0022 T (44 ps), on
`mos_ff_res_wcs_cap_wcs_m40_3p6V`.

The reducer's interval check, added after the RECORD-001 estimates, rejected
every corner: ngspice reports the averaging end at the first solver point past
the request (up to one 100 ps step late). It now allows that one-sided
overshoot, and a short window still fails. The partial estimate of RECORD-001
was not re-checked, because its outputs were not kept.

## Worst-case corners, PFD-driven

[ladder_raw_pfd_extremes.csv](../corners/ladder_raw_pfd_extremes.csv): four
widths, both signs, three corners, three frequencies, about 20 us each.

- The two `mos_ss` corners at 125 C and 3.0 V simulated at every point. Their
  settled OUT points give upper bounds on release of 0.276 to 0.306 T, and on
  assertion at some frequencies of 0.155 to 0.192 T. The IN side mostly counts
  as drifting, so no trip is bracketed by two settled points.
- `mos_ff_res_wcs_cap_wcs_m40_3p6V`, the high extreme, aborted ("timestep too
  small") in 5 of its 12 decks and has no usable bracket.

So the acceptance requirement that the worst-case corner of each band limit be
confirmed by settled transitions for both signs is **not met**.

## The settling rule is a binding limit of this bench

A rail state counts as settled only if the printed VWIN mean moved toward that
state between two windows. Across the PFD raw files of the jobs listed above,
526 of 556 completed copy rows are unsettled, and 397 of those moved by
100 uV or less (290 printed identical averages).
A node resting at its rail cannot show that movement, so longer runs will not
turn those points into passes. The rule was not changed here, after seeing the
data. A follow-up should define and justify a criterion (for example a rail
margin plus a drift tolerance), commit it, and only then regrade; the raw VWIN
averages allow that with no new simulation.

## Still owed

- Missing PFD ladder shards, and follow-up widths and durations.
- Retry of aborted decks (`signl-retry-build`, trtol=1), mainly `mos_ff` cold.
- A settling criterion as above, and near-trip chatter at all three frequencies.
- Three balance estimates, schematic rework, paired mismatch, layout,
  wrapper qualification and every SG13CMOS5L result.
