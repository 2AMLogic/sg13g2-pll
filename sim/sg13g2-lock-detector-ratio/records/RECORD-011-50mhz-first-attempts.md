# RECORD-011: 50 MHz first attempts

## Qualification result

DR-021 remains proposed. Under the unchanged RECORD-004 settling rule the
810-row SG13G2 grid holds 29 passes, 0 measured misses, 587 unresolved rows and
194 missing rows.

| MHz | Pass | Miss | Unresolved | Missing |
|---:|---:|---:|---:|---:|
| 3.5 | 0 | 0 | 235 | 35 |
| 24.4 | 29 | 0 | 202 | 39 |
| 50 | 0 | 0 | 150 | 120 |

Every row now has a sustained PFD attempt at all three frequencies. Changes from
the [RECORD-010 grid](../corners/sustained-grid3p5/trips.csv): 144 rows at
50 MHz move from missing to unresolved. No grade moved otherwise and no
previously confirmed endpoint was removed. The
[combined grid](../corners/sustained-grid50/trips.csv) replays all earlier
checkpoints with the new ones and gives a reason for every gap. A missing grade
still means a trip has no confirmed endpoint.

| Grid | Trip | In band | In band and at most 1% wide |
|---|---|---:|---:|
| RECORD-010 | Assertion | 345 | 343 |
| RECORD-010 | Release | 69 | 46 |
| RECORD-011 | Assertion | 345 | 343 |
| RECORD-011 | Release | 69 | 46 |

"In band" counts the grid's `a_grade` and `d_grade` passes. The new runs added
no two-sided bracket: they supply one-sided bounds. The smallest measured lower
bound on separation is unchanged: 2.010 ns at `mos_ss_res_bcs_cap_bcs_125_3V`,
50 MHz, FB leading, against 1.472 ns.

## What ran

All runs use `--stim pfd --trace --gear --pwl --trtol 1 --split-signs` at
50 MHz, 48 µs, `--timeout 1750`, with the RECORD-010 DUT, PFD, models and
settling rule. The target was the 132 corners with no 50 MHz attempt, two widths
per trip and one deck per PFD polarity.

| Jobs | Trip | Corners per job | Decks per job | Returned / planned jobs |
|---|---|---:|---:|---|
| a00-a16 | assertion | 8 (a16: 4) | 32 (a16: 16) | 17 / 17 |
| d00-d16 | release | 8 (d16: 4) | 32 (d16: 16) | 16 / 17 |

Job `d08` (`klt-sim-41d29549752e`) was interrupted by a spot reclamation and was
not re-run. It held the release widths of these corners: `mos_ff_res_wcs_cap_wcs_27_3V`, `mos_ff_res_wcs_cap_wcs_27_3p6V`, `mos_ff_res_wcs_cap_wcs_125_3p3V`, `mos_ff_res_wcs_cap_wcs_125_3V`, `mos_ff_res_wcs_cap_wcs_125_3p6V`, `mos_ff_res_bcs_cap_bcs_m40_3p3V`, `mos_ff_res_bcs_cap_bcs_m40_3V`, `mos_ff_res_bcs_cap_bcs_m40_3p6V`.

Widths were placed from the current-balance estimate plus, in thousandths of
`T_ref`, assertion 0.0 / +9.8 and release -12.0 / -2.0 (-40 °C), -1.5 / +8.3 and
-11.0 / -1.2 (27 °C), -2.5 / +7.3 and -8.5 / +1.3 (125 °C). Placement grades
nothing.

The 1,024 returned decks give 1,024 sign-traces: 883 completed, 19 aborted in
the simulator and 122 timed out. 391 settle under the rule. The PFD drive check
passed on all 2,134,520 observed cycles. Aborted and timed-out traces stay in
the checkpoints and bound no trip.

## What the results show

Counts are rows with a confirmed endpoint at 50 MHz, of 90 rows per temperature.

| Temperature | Assertion IN | Assertion OUT | Release IN | Release OUT |
|---|---:|---:|---:|---:|
| -40 °C | 65 | 2 | 2 | 38 |
| 27 °C | 84 | 0 | 0 | 70 |
| 125 °C | 72 | 4 | 1 | 74 |

- **Each trip resolved on one side only.** The lower assertion width and the
  upper release width often settle. The upper assertion width and the lower
  release width almost never do in a 48 µs run.
- **No new passing row and no miss.** No settled edge lies outside a DR-015
  band.
- **The deck limit was tight.** 122 decks reached 1750 s with 16 decks running
  concurrently on a 16-vCPU host. A repeat should use a shorter deck list per
  job or a longer limit with fewer decks.

## Collector change

A timed-out deck can leave `trace.tsv` cut in the middle of its last number.
`sustained.py collect` stopped on job `a11` for this reason. It now drops an
unterminated last row of an interrupted trace. A successful trace must still
parse whole. `test_interrupted_trace_drops_only_its_cut_last_row` covers both.

## Remaining measurements

- 120 rows at 50 MHz, 39 at 24.4 MHz and 35 at 3.5 MHz grade missing.
- 50 MHz: assertion upper and release lower endpoints. The rule's projected
  travel term is at least 100 mV at this frequency, so widths farther from the
  trip (assertion above the estimate plus 0.0098 of `T_ref`, release below the
  estimate minus 0.012) are the next placement to try, followed by refinement to
  the 1% width limit.
- 3.5 and 24.4 MHz: the gaps named by RECORD-009 and RECORD-010.
- The cold FF brackets wider than 1%, the hot `res_bcs` release lower edge at
  50 MHz and the tolerance convergence check named by RECORD-006 and RECORD-007.

## Reproduction and provenance

- DUT, PFD, model and OSDI bytes as in RECORD-010. The collector matched every
  receipt's model and OSDI hashes to the
  [manifest](../corners/staged_pdk.sha256.csv). Candidate snapshot SHA-256
  `cfa49ac8e559f8489e7a8ce86d9f87c38d3b2c3484d40c82fd211e8ee244512d`, PFD export
  `8b5ae8e272b9607baceee735f7fbf8d83c5d02d48c061bf0d1b6ef5c137bd888`.
- PDK ihp-sg13g2 revision `5cccb161f7492697cfa52eb14dc03beb00bdca9e`, resting on
  the manifest match as in RECORD-007.
- ngspice 47 (binary SHA-256
  `8b94cdad49b3cf0e3ff5ce20421ac44e9051e6aa4f1756d1d6144542ac3aaa3c`) on the
  Spot batch fleet, klt 0.10.9 runner. The reports record client klt
  0.10.18.dev58+ge5b93e124d5d.
- Run 2027-01-01 UTC. [Checkpoints](../corners/sustained-grid50/checkpoints.csv.gz)
  (new runs only), [observations](../corners/sustained-grid50/observations.csv)
  and [grid](../corners/sustained-grid50/trips.csv) (cumulative),
  [request and receipt archive](../corners/sustained-grid50/requests-and-receipts.tar.xz)
  (native waveforms are not archived). Engine reports and job IDs are under
  [reports](../corners/sustained-grid50/reports/), named by job.
