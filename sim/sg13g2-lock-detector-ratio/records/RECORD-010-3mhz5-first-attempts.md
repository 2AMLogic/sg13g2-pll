# RECORD-010: 3.5 MHz first attempts and the last 24.4 MHz corners

## Qualification result

DR-021 remains proposed. Under the unchanged RECORD-004 settling rule the
810-row SG13G2 grid holds 29 passes, 0 measured misses, 443 unresolved rows and
338 missing rows.

| MHz | Pass | Miss | Unresolved | Missing |
|---:|---:|---:|---:|---:|
| 3.5 | 0 | 0 | 235 | 35 |
| 24.4 | 29 | 0 | 202 | 39 |
| 50 | 0 | 0 | 6 | 264 |

Every row now has a sustained PFD attempt at 3.5 and 24.4 MHz. The only rows
without one are the 264 at 50 MHz. Changes from the
[RECORD-009 grid](../corners/sustained-grid24b/trips.csv): 233 rows at 3.5 MHz
and 10 at 24.4 MHz move from missing to unresolved. No grade moved otherwise.

| Grid | Trip | In band | In band and at most 1% wide |
|---|---|---:|---:|
| RECORD-009 | Assertion | 187 | 185 |
| RECORD-009 | Release | 69 | 46 |
| RECORD-010 | Assertion | 345 | 343 |
| RECORD-010 | Release | 69 | 46 |

"In band" counts the grid's `a_grade` and `d_grade` passes. The smallest
measured lower bound on separation is unchanged: 2.010 ns at
`mos_ss_res_bcs_cap_bcs_125_3V`, 50 MHz, FB leading, against 1.472 ns. The
[combined grid](../corners/sustained-grid3p5/trips.csv) replays all earlier
checkpoints with the new ones and gives a reason for every gap.

## What ran

All runs use `--stim pfd --trace --gear --pwl --trtol 1`, both PFD polarities in
each deck, with the RECORD-009 DUT, PFD, models and settling rule.

| Jobs | Purpose | MHz | Run length | Decks per job | Deck timeout |
|---|---|---:|---:|---:|---:|
| m00, m01 | first attempt at the last 6 corners | 24.4 | 70 µs | 12 | 3450 s |
| s00, s01, s03, s05 | first attempt, 8 corners per job | 3.5 | 80 µs | 32 | 1700 s |
| b00-b06 | first attempt at the other 102 corners | 3.5 | 80 µs | 64 (b05: 24) | 850 s |

Widths were placed from the current-balance estimate plus, in thousandths of
`T_ref`, assertion 0.0 / +9.8 and release -9.0 / +0.8 (-40 °C), -2.8 / +6.9 and
-8.0 / +1.7 (27 °C), -5.0 / +4.7 and -6.4 / +3.2 (125 °C). The offsets come from
the RECORD-009 placement at 24.4 MHz. Placement grades nothing.

The 560 decks give 1,120 sign-traces: 1,076 completed, 36 aborted in the
simulator and 8 timed out. 669 settle under the rule. The PFD drive check passed
on all 370,472 observed cycles. Aborted and timed-out traces stay in the
checkpoints and bound no trip.

## What the results show

- **Cold and room assertion resolve at 3.5 MHz.** In band and at most 1% wide:
  71 of 90 rows at -40 °C and 78 of 90 at 27 °C.
- **Hot assertion does not.** No 125 °C row at 3.5 MHz has an assertion bracket
  that passes: 69 are unresolved and 21 missing.
- **The 3.5 MHz release widths were placed too high.** 246 rows have a confirmed
  release upper bound (OUT) and 2 a lower bound (IN). The lower widths mostly
  end with the flag low and too little `VWIN` margin. A next run needs release
  widths below the estimate minus 0.009. At the cold FF extremum, RECORD-004
  settled IN at the estimate minus 0.011 in a 121 µs run.
- **No misses.** No settled edge lies outside a DR-015 band.

## Remaining measurements

- 264 rows at 50 MHz need a first sustained attempt.
- 3.5 MHz: release lower bounds for almost every corner, hot assertion brackets,
  and the 35 missing rows (19 corners).
- 24.4 MHz: the 39 missing rows, then the gap widths named by RECORD-009.
- The cold FF brackets wider than 1%, the hot `res_bcs` release lower edge at
  50 MHz and the tolerance convergence check named by RECORD-006 and RECORD-007.

## Reproduction and provenance

- DUT, PFD, model and OSDI bytes as in RECORD-009; each staged request matched
  the [manifest](../corners/staged_pdk.sha256.csv). Candidate snapshot SHA-256
  `cfa49ac8e559f8489e7a8ce86d9f87c38d3b2c3484d40c82fd211e8ee244512d`, PFD export
  `8b5ae8e272b9607baceee735f7fbf8d83c5d02d48c061bf0d1b6ef5c137bd888`.
- PDK ihp-sg13g2 revision `5cccb161f7492697cfa52eb14dc03beb00bdca9e`, resting on
  the manifest match as in RECORD-007.
- ngspice 47 (binary SHA-256
  `8b94cdad49b3cf0e3ff5ce20421ac44e9051e6aa4f1756d1d6144542ac3aaa3c`) on the
  Spot batch fleet, klt 0.10.9 runner, client klt 0.10.18.dev56+g2996166aa5fb.
- Run 2026-12-31 UTC. [Checkpoints](../corners/sustained-grid3p5/checkpoints.csv.gz)
  (new runs only), [observations](../corners/sustained-grid3p5/observations.csv)
  and [grid](../corners/sustained-grid3p5/trips.csv) (cumulative),
  [request and receipt archive](../corners/sustained-grid3p5/requests-and-receipts.tar.xz)
  (native waveforms are not archived). Engine reports and job IDs are under
  [reports](../corners/sustained-grid3p5/reports/), named by job.
