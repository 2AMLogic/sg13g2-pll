# RECORD-008: 24.4 MHz PFD coverage at 77 further corners

## Qualification result

DR-021 remains proposed. Under the unchanged RECORD-004 settling rule the
810-row SG13G2 grid holds 28 passes, 0 measured misses, 152 unresolved rows and
630 missing rows.

| MHz | Pass | Miss | Unresolved | Missing |
|---:|---:|---:|---:|---:|
| 3.5 | 0 | 0 | 2 | 268 |
| 24.4 | 28 | 0 | 144 | 98 |
| 50 | 0 | 0 | 6 | 264 |

Changes from the [RECORD-007 grid](../corners/sustained-gear-r7/trips.csv):
88 rows move from missing to unresolved and 27 from missing to pass.

| Grid | Trip | In band | In band and at most 1% wide |
|---|---|---:|---:|
| RECORD-007 | Assertion | 41 | 39 |
| RECORD-007 | Release | 34 | 12 |
| RECORD-008 | Assertion | 148 | 146 |
| RECORD-008 | Release | 62 | 40 |

The smallest measured lower bound on separation is unchanged: 2.010 ns at
`mos_ss_res_bcs_cap_bcs_125_3V`, 50 MHz, FB leading, against 1.472 ns. The
[combined grid](../corners/sustained-grid24/trips.csv) replays all earlier
checkpoints with the new ones and gives the bounds, delays, separation, grade
and reason for every row.

## What ran

All runs use `--stim pfd --trace --gear --pwl --trtol 1 --timeout 3450` at
24.4 MHz, 70 µs, both PFD polarities in each deck, with the RECORD-007 DUT, PFD,
models and settling rule. The target was the 104 corners without a confirmed
24.4 MHz endpoint. Each got four widths: two per trip, 0.95-0.98% of `T_ref`
apart, three corners per job. 26 jobs (308 decks, 77 corners) ran. The other
nine jobs (27 corners) were not submitted: fleet launches were waiting on the
shared vCPU budget and the session's submission window closed.

Widths were placed from the current-balance estimate plus these offsets
(thousandths of `T_ref`), taken from the RECORD-007 brackets. Placement grades
nothing. After job `n01` showed release edges above its upper widths, jobs
`n11`, `n12` and `n22`-`n24` moved both release widths up (second figure).

| Temperature | Assertion IN / OUT | Release IN / OUT | Release shift in later jobs |
|---|---|---|---:|
| -40 °C | 0.0 / +9.8 | -12.8 / -3.0 | +2.8 |
| 27 °C | -2.8 / +6.9 | -10.5 / -0.8 | +2.5 |
| 125 °C | -5.0 / +4.7 | -8.0 / +1.6 | +2.2 |

The 616 sign-traces are 554 completed, 54 aborted in the simulator and 8 timed
out. 397 settle under the rule. The PFD drive check passed on all 962,440
observed cycles. Aborted and timed-out traces stay in the checkpoints and bound
no trip.

## Passing rows added or retained

Widths are fractions of `T_ref`; edge times in ns are in the grid. The table
lists all 28 passing rows, including the one from RECORD-007.

| Corner (MOS, R/C, °C, V) | Sign | Assertion IN / OUT | Release IN / OUT | Lower sep. / required ns |
|---|---|---|---|---|
| ff, bcs, 125, 3VV | both | 0.14880 / 0.15850 | 0.26500 / 0.27460 | 4.365 / 1.127 |
| ff, bcs, 27, 3VV | both | 0.15560 / 0.16530 | 0.27860 / 0.28830 | 4.643 / 1.127 |
| ff, typ, 125, 3.3VV | both | 0.15300 / 0.16270 | 0.27470 / 0.28430 | 4.59 / 1.127 |
| fs, bcs, 125, 3.6VV | neg | 0.15330 / 0.16300 | 0.27070 / 0.28030 | 4.414 / 1.141 |
| fs, bcs, 27, 3.3VV | both | 0.15820 / 0.16790 | 0.28220 / 0.29190 | 4.684 / 1.127 |
| fs, typ, 125, 3.3VV | both | 0.15170 / 0.16140 | 0.27420 / 0.28380 | 4.623 / 1.359 |
| fs, typ, 27, 3.3VV | neg | 0.15990 / 0.16960 | 0.29200 / 0.30170 | 5.016 / 1.142 |
| sf, bcs, 125, 3.6VV | neg | 0.15020 / 0.15990 | 0.26610 / 0.27570 | 4.352 / 1.127 |
| sf, bcs, 27, 3VV | both | 0.15040 / 0.16010 | 0.27230 / 0.28200 | 4.598 / 1.127 |
| sf, typ, 27, 3.3VV | both | 0.15530 / 0.16500 | 0.28500 / 0.29470 | 4.918 / 1.127 |
| sf, wcs, 125, 3.6VV | neg | 0.15250 / 0.16220 | 0.27810 / 0.28770 | 4.75 / 1.18 |
| ss, bcs, 125, 3.6VV | neg | 0.14910 / 0.15880 | 0.26550 / 0.27510 | 4.373 / 1.261 |
| ss, bcs, 27, 3.3VV | both | 0.15300 / 0.16270 | 0.27600 / 0.28570 | 4.643 / 1.143 |
| ss, bcs, -40, 3.3VV | pos | 0.16020 / 0.17000 | 0.28960 / 0.29940 | 4.902 / 1.127 |
| ss, typ, 27, 3VV | neg | 0.14930 / 0.15900 | 0.27880 / 0.28850 | 4.91 / 1.372 |
| tt, bcs, 125, 3VV | neg | 0.14640 / 0.15620 | 0.26310 / 0.27110 | 4.381 / 1.26 |
| tt, bcs, 27, 3.3VV | both | 0.15630 / 0.16600 | 0.27920 / 0.28890 | 4.639 / 1.127 |
| tt, typ, 27, 3.3VV | both | 0.15760 / 0.16730 | 0.28840 / 0.29810 | 4.963 / 1.127 |

## What the results show

- **No misses.** No settled edge lies outside a DR-015 band.
- **Assertion placement held.** 146 assertion brackets now meet band and width.
- **Cold release is still open.** Of the 46 rows at -40 °C among the 77 new
  corners, 35 have a passing assertion grade, 2 a passing release grade and 1
  passes. Only 9 have a release upper bound, so cold release widths need to move
  up in the next run.
- **Room and hot release.** At 27 °C 16 of 72 rows pass and at 125 °C 10 of 36.
  Most of the rest lack a settled release edge.

## Remaining measurements

- 586 rows need a first sustained attempt: 268 at 3.5 MHz, 264 at 50 MHz and
  54 (27 corners) at 24.4 MHz.
- 44 further 24.4 MHz rows have attempts but grade missing, for 630 missing rows.
- Release upper edges at 24.4 MHz, mainly at -40 °C.
- The cold FF brackets wider than 1%, the hot `res_bcs` release lower edge at
  50 MHz and the tolerance convergence check named by RECORD-006 and RECORD-007.

## Reproduction and provenance

- DUT, PFD, model and OSDI bytes as in RECORD-007
  ([manifest](../corners/staged_pdk.sha256.csv)). Candidate snapshot SHA-256
  `cfa49ac8e559f8489e7a8ce86d9f87c38d3b2c3484d40c82fd211e8ee244512d`, PFD export
  `8b5ae8e272b9607baceee735f7fbf8d83c5d02d48c061bf0d1b6ef5c137bd888`.
- PDK ihp-sg13g2 revision `5cccb161f7492697cfa52eb14dc03beb00bdca9e`, resting on
  the manifest match as in RECORD-007.
- ngspice 47 (binary SHA-256
  `8b94cdad49b3cf0e3ff5ce20421ac44e9051e6aa4f1756d1d6144542ac3aaa3c`) on the
  Spot batch fleet, klt 0.10.9 runner. Client klt was 0.10.18.dev37+gb68c90200fa5
  or, after a host upgrade during the session, 0.10.18.dev19+gfea19da94d5e; each
  report records its own.
- Run 2026-12-31 UTC. [Checkpoints](../corners/sustained-grid24/checkpoints.csv.gz)
  (new runs only), [observations](../corners/sustained-grid24/observations.csv)
  and [grid](../corners/sustained-grid24/trips.csv) (cumulative),
  [request and receipt archive](../corners/sustained-grid24/requests-and-receipts.tar.xz)
  (native waveforms are not archived). Engine reports and job IDs are under
  [reports](../corners/sustained-grid24/reports/), named by job.
