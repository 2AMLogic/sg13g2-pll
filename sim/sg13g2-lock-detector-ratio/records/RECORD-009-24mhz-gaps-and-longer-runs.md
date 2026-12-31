# RECORD-009: 24.4 MHz first attempts, bracket gaps and longer runs

## Qualification result

DR-021 remains proposed. Under the unchanged RECORD-004 settling rule the
810-row SG13G2 grid holds 29 passes, 0 measured misses, 200 unresolved rows and
581 missing rows.

| MHz | Pass | Miss | Unresolved | Missing |
|---:|---:|---:|---:|---:|
| 3.5 | 0 | 0 | 2 | 268 |
| 24.4 | 29 | 0 | 192 | 49 |
| 50 | 0 | 0 | 6 | 264 |

Changes from the [RECORD-008 grid](../corners/sustained-grid24/trips.csv):
47 rows move from missing to unresolved, 2 from missing to pass and **1 from
pass to unresolved**. No previously confirmed endpoint was removed.

| Grid | Trip | In band | In band and at most 1% wide |
|---|---|---:|---:|
| RECORD-008 | Assertion | 148 | 146 |
| RECORD-008 | Release | 62 | 40 |
| RECORD-009 | Assertion | 187 | 185 |
| RECORD-009 | Release | 69 | 46 |

Here "In band" counts the grid's `a_grade` and `d_grade` passes. The smallest
measured lower bound on separation is unchanged: 2.010 ns at
`mos_ss_res_bcs_cap_bcs_125_3V`, 50 MHz, FB leading, against 1.472 ns. The
[combined grid](../corners/sustained-grid24b/trips.csv) replays all earlier
checkpoints with the new ones and gives a reason for every gap.

### The withdrawn pass

`mos_ss_res_bcs_cap_bcs_125_3p6V`, 24.4 MHz, FB leading passed in RECORD-008
with release 0.26550 / 0.27510. A 120 µs release-start run at 0.27530, placed to
fill a bracket gap and carrying both signs, changed LOCK rail once on this sign
and ended with no resolved decay. That width is above the
confirmed OUT bound. The rule treats the unsettled attempt as ambiguity and
grades the row unresolved. The rule is applied as written.

## What ran

All runs use `--stim pfd --trace --gear --pwl --trtol 1 --timeout 3450` at
24.4 MHz, both PFD polarities in each deck, with the RECORD-008 DUT, PFD, models
and settling rule.

| Jobs | Purpose | Run length | Decks per job | Run / planned |
|---|---|---:|---:|---|
| n00-n06 | first attempt at 21 of the 27 untried corners | 70 µs | 12 | 7 / 9 |
| f00-f04 | a new width for a missing or wide bracket edge | 70 µs | 10 | 5 / 5 |
| l00-l05 | a gap width within 0.0006 of one already tried, run longer | 120 µs | 8 | 6 / 15 |

The 11 other jobs were not submitted: fleet launches were refused for capacity
for long stretches and the session's submission window closed. New-corner widths
were placed from the current-balance estimate plus, in thousandths of `T_ref`,
assertion 0.0 / +9.8 and release -9.0 / +0.8 (-40 °C), -2.8 / +6.9 and
-8.0 / +1.7 (27 °C), -5.0 / +4.7 and -6.4 / +3.2 (125 °C). Gap widths sit 0.0098
from the row's confirmed endpoint. Placement grades nothing.

The 182 decks give 364 sign-traces: 306 completed, 48 aborted in the simulator
and 10 timed out. 147 settle under the rule. The PFD drive check passed on all
640,314 observed cycles. Aborted and timed-out traces stay in the checkpoints
and bound no trip.

**Longer runs at nearly the same widths helped little.** Of 96 sign-traces at 120 µs,
27 settled, 59 did not and 10 aborted. Extending the run is not by itself a way
to close the remaining edges at these widths.

## New passing rows

Both signs of `mos_tt_res_bcs_cap_bcs_27_3p6V` at 24.4 MHz: assertion
0.16000 / 0.16970 (6.557 / 6.955 ns), release 0.28490 / 0.29460
(11.676 / 12.074 ns), lower separation 4.721 ns against 1.127 ns, delays
3.471 / 3.527 ns bare / loaded.

## Remaining measurements

- 544 rows need a first sustained attempt: 268 at 3.5 MHz, 264 at 50 MHz and
  12 at 24.4 MHz (6 corners: `mos_fs_res_typ_cap_typ` at -40 °C 3.0 V and 125 °C
  3.0 and 3.6 V; `mos_sf_res_typ_cap_typ` at -40 °C 3.0 and 3.6 V and 125 °C
  3.6 V).
- 37 further 24.4 MHz rows have attempts but grade missing, for 581 missing rows.
- The cold FF brackets wider than 1%, the hot `res_bcs` release lower edge at
  50 MHz and the tolerance convergence check named by RECORD-006 and RECORD-007.

## Reproduction and provenance

- DUT, PFD, model and OSDI bytes as in RECORD-007; each staged request matched
  the [manifest](../corners/staged_pdk.sha256.csv). Candidate snapshot SHA-256
  `cfa49ac8e559f8489e7a8ce86d9f87c38d3b2c3484d40c82fd211e8ee244512d`, PFD export
  `8b5ae8e272b9607baceee735f7fbf8d83c5d02d48c061bf0d1b6ef5c137bd888`.
- PDK ihp-sg13g2 revision `5cccb161f7492697cfa52eb14dc03beb00bdca9e`, resting on
  the manifest match as in RECORD-007.
- ngspice 47 (binary SHA-256
  `8b94cdad49b3cf0e3ff5ce20421ac44e9051e6aa4f1756d1d6144542ac3aaa3c`) on the
  Spot batch fleet, klt 0.10.9 runner. Client klt was 0.10.18.dev48+g30d7b743d3bd
  or, after a host upgrade during the session, 0.10.18.dev54+g37f1e0ba92c4; each
  report records its own.
- Run 2026-12-31 UTC. [Checkpoints](../corners/sustained-grid24b/checkpoints.csv.gz)
  (new runs only), [observations](../corners/sustained-grid24b/observations.csv)
  and [grid](../corners/sustained-grid24b/trips.csv) (cumulative),
  [request and receipt archive](../corners/sustained-grid24b/requests-and-receipts.tar.xz)
  (native waveforms are not archived). Engine reports and job IDs are under
  [reports](../corners/sustained-grid24b/reports/), named by job.
