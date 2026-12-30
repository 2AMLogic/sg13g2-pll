# RECORD-006: hot SS PFD trajectories with the GEAR/trtol=1 settings

## Qualification result

DR-021 remains proposed. Under the unchanged RECORD-004 settling rule the
810-row SG13G2 grid holds 0 passes, 0 measured misses, 12 unresolved rows and
798 missing rows.

| MHz | Pass | Miss | Unresolved | Missing |
|---:|---:|---:|---:|---:|
| 3.5 | 0 | 0 | 2 | 268 |
| 24.4 | 0 | 0 | 6 | 264 |
| 50 | 0 | 0 | 4 | 266 |

Changes from the [RECORD-005 grid](../corners/sustained-hot50/trips.csv):

- Four 24.4 MHz rows move from missing to unresolved.
- At `res_bcs`, 50 MHz, FB leading, both brackets meet the band and width
  criteria, the lower separation is 2.010 ns against 1.472 ns, and `steady` is 1.
  The row is still `unresolved` because other widths have unsettled attempts.

The grid's `a_grade` and `d_grade` fields grade the band. The bracket count
also applies DR-015's width limit of 1% of `T_ref`.

| Grid | Trip | In band | In band and at most 1% wide |
|---|---|---:|---:|
| RECORD-005 | Assertion | 4 | 3 |
| RECORD-005 | Release | 3 | 2 |
| RECORD-006 | Assertion | 8 | 7 |
| RECORD-006 | Release | 3 | 2 |

At the cold FF corner, two in-band brackets exceed the width limit in both
grids. The 50 MHz FB-leading assertion at 0.16830–0.19830 spans 3.000% of
`T_ref`, and the 3.5 MHz REF-leading release at 0.29385–0.30990 spans 1.605%.
The RECORD-006 assertion count includes the mixed-settings bracket identified
below.

The [combined grid](../corners/sustained-hot-gear/trips.csv) replays the
RECORD-004 and RECORD-005 checkpoints with the new ones and gives a reason for
every gap. Its `record003_*` columns are unchanged. The smallest lower
separation in the grid is 2.010 ns, at the `res_bcs` row above.

## Why a second solver setting

The RECORD-005 runs (PULSE clocks, TRAP, default `trtol`) left per-cycle VWIN
varying by up to 0.7 mV on flat tails, above the 0.1 mV drift resolution. That
variation reads as "reverse drift" and vetoes a moving-away call. These runs use
the grid settings from the bench README (`--gear --pwl --trtol 1`). The settling
rule, thresholds, DUT, PFD and models are unchanged.

## Operating points and attempted widths

`mos_ss_res_wcs_cap_wcs_125_3V` and `mos_ss_res_bcs_cap_bcs_125_3V` (125 °C,
3.0 V), one PFD polarity per deck, both polarities at every width, 60 µs. Delay
pairs, bare / loaded: 6.981 / 7.089 ns (`res_wcs`) and 5.779 / 5.887 ns
(`res_bcs`).

| Jobs | Corner, MHz | Discharged widths | Charged widths |
|---|---|---|---|
| bcs50, f50 | res_bcs, 50 | 0.1301, 0.1351, 0.1356, 0.1451 | 0.2456, 0.2506, 0.2556 |
| wcs50, f50 | res_wcs, 50 | 0.1298, 0.1299, 0.1348, 0.1398 | 0.2644, 0.2694, 0.2744 |
| m24, f24 | res_bcs, 24.4 | 0.1447, 0.1462, 0.1477, 0.1537 | 0.2604, 0.2612, 0.2702 |
| m24, f24 | res_wcs, 24.4 | 0.1442, 0.1532, 0.1541 | 0.2694, 0.2707, 0.2792, 0.2797 |

All 56 sign-traces completed. The PFD drive check passed on every one of 125,160
cycles. The rule settles 33 of them. The 24.4 MHz first-pass widths were placed
from the current-balance estimate, and the follow-up widths from the first-pass
margins. Placement grades nothing.

## Confirmed bounds on the hot rows

Widths are fractions of `T_ref` (ns in brackets). `neg` is FB leading. A
bracket passes this assessment when it meets the band and width criteria.

| Corner, MHz | Sign | Assertion IN / OUT | Release IN / OUT | Assertion / release |
|---|---|---|---|---|
| res_bcs, 50 | neg | 0.13560 (2.712) / 0.14510 (2.902) | 0.24560 (4.912) / 0.25560 (5.112) | pass / pass |
| res_bcs, 50 | pos | 0.13560 (2.712) / NA | NA / NA | unresolved / missing |
| res_wcs, 50 | neg | 0.13480 (2.696) / 0.14480 (2.896) | NA / 0.27440 (5.488) | pass / unresolved |
| res_wcs, 50 | pos | 0.12990 (2.598) GEAR / 0.13980 (2.796) TRAP | NA / 0.26940 (5.388) | pass (mixed settings) / unresolved |
| res_bcs, 24.4 | neg | 0.14770 (6.053) / 0.15370 (6.299) | NA / 0.27020 (11.074) | pass / unresolved |
| res_bcs, 24.4 | pos | 0.14620 (5.992) / 0.15370 (6.299) | NA / 0.27020 (11.074) | pass / unresolved |
| res_wcs, 24.4 | neg | 0.14420 (5.910) / NA | NA / 0.27920 (11.443) | unresolved / unresolved |
| res_wcs, 24.4 | pos | 0.14420 (5.910) / NA | NA / 0.27920 (11.443) | unresolved / unresolved |

Every confirmed edge is inside its DR-015 band.

## Limiting observations

- **Release IN side.** VWIN sits close to the falling threshold, and the 40 µs
  travel floor (100 mV at 50 MHz) plus ripple and guard exceeds the margin. No
  release IN edge was added. At 24.4 MHz, `res_bcs` 0.2604 either misses the
  margin or lacks a confirming continuation, and `res_wcs` 0.2694 misses it.
- **Fast assertion transitions.** At `res_bcs` several IN widths (for example
  24.4 MHz 0.1447, and 50 MHz FB leading 0.1351) cross and go flat within about
  one checkpoint. There is then no moving-away call and no resolved decay, so the
  rule rejects a trace whose VWIN is more than 1 V from the threshold. Choosing a
  different nearby width avoids this at some points. A rule that evaluates these
  calls between checkpoints would be a rule change and was not made.
- **Assertion OUT side, `res_wcs` 24.4 MHz.** 0.1541 is on the OUT rail but
  lacks a confirming continuation.

## Solver-setting sensitivity

Four 50 MHz widths end on a different LOCK rail between the record's
GEAR/PWL/`trtol=1` settings and RECORD-005's TRAP/PULSE settings. At each width,
the TRAP attempt is unsettled. The settled observations agree wherever both
settings settle at the same width.

| Corner | Sign | Start | Width | RECORD-005 (TRAP) | This record (GEAR) |
|---|---|---|---|---|---|
| res_bcs | pos | discharged | 0.1351 | OUT, unsettled | IN, settled |
| res_bcs | pos | charged | 0.2506 | OUT, unsettled | IN, unsettled |
| res_wcs | pos | discharged | 0.1348 | OUT, unsettled | IN, settled |
| res_wcs | neg | charged | 0.2694 | IN, unsettled | OUT, settled |

At hot `res_wcs`, 50 MHz, REF leading, replaying TRAP/PULSE alone gives the
settled assertion bounds `[NA, 0.13980]`, and replaying GEAR/PWL/`trtol=1`
alone gives `[0.13480, NA]`. At 0.13480 the two 60 µs attempts end on
opposite rails. The combined replay records this disagreement and selects
the longer, drive-verified 100 µs TRAP run. It ends OUT with insufficient
VWIN margin, so the grader excludes that width from the bracket.

Omitting the 60 µs GEAR run removes the rail disagreement and leaves the
margin failure. Omitting the 100 µs TRAP run leaves the two 60 µs attempts
as the longest runs, so the grader excludes the width for conflicting
repeats at equal duration. All three replays use the GEAR IN edge at 0.12990
and the TRAP OUT edge at 0.13980. The bracket spans 0.990% of `T_ref` inside
the DR-015 band. The row remains unresolved.

The rail difference at 0.13480 measures sensitivity of the observed endpoint
to the run settings. Quantifying a shift in the settled trip requires
two-sided settled bounds under each setting. A carry-forward decision
still needs a tolerance convergence check at the bracketing widths.

## Longer runs take precedence

The grader takes the longest valid run at each width. Where RECORD-005 ran a
width for 100 µs and it did not settle, a settled 60 µs run from this record is
not used. This affects, among others, the `res_bcs` REF-leading upper assertion
edge at 0.1451: a GEAR run longer than 100 µs there is the direct next step
toward a passing REF-leading assertion bracket.

## Remaining measurements

- Release IN edges on all eight hot rows except `res_bcs` 50 MHz FB leading.
- The `res_bcs` 50 MHz REF-leading upper assertion and release edges.
- `res_wcs` 24.4 MHz upper assertion edges.
- Unsettled attempts that block a pass on otherwise bracketed rows.
- 3.5 MHz at the two hot corners, the remaining PVT combinations and the
  RECORD-004 cold-corner edges.

## Reproduction and provenance

- DUT, PFD, model and OSDI bytes as in RECORD-004 and RECORD-005
  ([manifest](../corners/staged_pdk.sha256.csv)); candidate snapshot SHA-256
  `cfa49ac8e559f8489e7a8ce86d9f87c38d3b2c3484d40c82fd211e8ee244512d`, PFD export
  `8b5ae8e272b9607baceee735f7fbf8d83c5d02d48c061bf0d1b6ef5c137bd888`.
- PDK ihp-sg13g2 revision `5cccb161f7492697cfa52eb14dc03beb00bdca9e`. The
  submitting host's PDK tree has no git metadata, so the revision rests on its
  staged files (store 0.3.0) matching the manifest used in RECORD-005.
- ngspice 47 (binary SHA-256
  `8b94cdad49b3cf0e3ff5ce20421ac44e9051e6aa4f1756d1d6144542ac3aaa3c`) on the
  Spot batch fleet, klt 0.10.9 runner. Client klt
  0.10.17.dev543+g2047b0dfc48f (bcs50, wcs50, m24) and
  0.10.17.dev582+ge0d6057244f4 (f24, f50).
- 2026-12-30 UTC. [Checkpoints](../corners/sustained-hot-gear/checkpoints.csv.gz)
  (new runs only), [observations](../corners/sustained-hot-gear/observations.csv)
  and [grid](../corners/sustained-hot-gear/trips.csv) (cumulative),
  [request and receipt archive](../corners/sustained-hot-gear/requests-and-receipts.tar.xz)
  (native waveforms are not archived).

| Report | Decks | Job |
|---|---:|---|
| [bcs50](../corners/sustained-hot-gear/reports/bcs50.json) | 12 | klt-sim-5124c152e2e9 |
| [wcs50](../corners/sustained-hot-gear/reports/wcs50.json) | 12 | klt-sim-51807a8ab583 |
| [m24](../corners/sustained-hot-gear/reports/m24.json) | 16 | klt-sim-6d34d442973b |
| [f24](../corners/sustained-hot-gear/reports/f24.json) | 12 | klt-sim-100c6641c48c |
| [f50](../corners/sustained-hot-gear/reports/f50.json) | 4 | klt-sim-6e6a76fa568d |
