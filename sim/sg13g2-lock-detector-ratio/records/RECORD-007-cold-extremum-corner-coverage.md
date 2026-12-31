# RECORD-007: cold FF extremum and 24.4 MHz corner coverage with PFD drive

## Qualification result

DR-021 remains proposed. Under the unchanged RECORD-004 settling rule the
810-row SG13G2 grid holds 1 pass, 0 measured misses, 64 unresolved rows and
745 missing rows.

| MHz | Pass | Miss | Unresolved | Missing |
|---:|---:|---:|---:|---:|
| 3.5 | 0 | 0 | 2 | 268 |
| 24.4 | 1 | 0 | 56 | 213 |
| 50 | 0 | 0 | 6 | 264 |

Changes from the [RECORD-006 grid](../corners/sustained-hot-gear/trips.csv):
52 rows move from missing to unresolved, one from missing to pass, and five
remain missing with more evidence attached. The first passing row is
`mos_tt_res_bcs_cap_bcs_125_3V`, 24.4 MHz, FB leading (`neg`): assertion
0.14640–0.15620 (6.000–6.402 ns), release 0.26310–0.27110
(10.783–11.111 ns), lower separation 4.381 ns against 1.260 ns, delays
4.944 / 5.038 ns bare / loaded.

| Grid | Trip | In band | In band and at most 1% wide |
|---|---|---:|---:|
| RECORD-006 | Assertion | 8 | 7 |
| RECORD-006 | Release | 3 | 2 |
| RECORD-007 | Assertion | 41 | 39 |
| RECORD-007 | Release | 34 | 12 |

The smallest measured lower bound on separation is unchanged: 2.010 ns at
`mos_ss_res_bcs_cap_bcs_125_3V`, 50 MHz, FB leading, against 1.472 ns. The
[combined grid](../corners/sustained-gear-r7/trips.csv) replays the
RECORD-004, -005 and -006 checkpoints with the new ones. Each row's `note`
gives the reason for its gap. Its `record003_*` columns are unchanged.

## What ran

All runs use `--stim pfd --trace --gear --pwl --trtol 1`, with the RECORD-006
DUT, PFD, models and settling rule.

| Jobs | Purpose | Run length | PFD polarity per deck |
|---|---|---:|---|
| c24a, c24d, c50a, c50d | `mos_ff_res_wcs_cap_wcs_m40_3p6V`, 24.4 and 50 MHz, the third estimated extremum | 80 µs | one |
| h50 | `res_bcs` 125 °C 3.0 V, 50 MHz: 0.1451, 0.2556, 0.2606 | 150 µs | one |
| g0–g3 | 16 further corners, 24.4 MHz (8 cold, 8 hot) | 70 µs | both |
| k0–k2 | 12 further corners, 24.4 MHz | 60 µs | both |
| q0–q2 | second widths for bracket gaps at 24.4 MHz | 70 µs | one |

Widths were placed from the current-balance estimate and, in q0–q2, from the
earlier results. Placement grades nothing. The 196 decks give 308
sign-traces: 284 completed and 24 aborted in the simulator. 204 settle under
the rule. The PFD drive check passed on all 553,938 observed cycles. Aborted
traces stay in the checkpoints and bound no trip.

## Rows with new evidence

Widths are fractions of `T_ref`. Edge times in ns are in the grid's `*_ns`
columns. `both` means the two signs have identical entries. `wide` means in
band with a bracket wider than 1% of `T_ref`. Corner is MOS, R/C corner,
temperature, supply.

| Corner (MOS, R/C, °C, V) | MHz | Sign | Assertion IN / OUT | Release IN / OUT | A / R meets band and width | Lower sep. ns | Grade |
|---|---:|---|---|---|---|---:|---|
| ff, typ, -40, 3.6V | 24.4 | both | 0.17650 / 0.18570 | 0.31030 / 0.32830 | yes / wide | 5.107 | unresolved |
| ff, wcs, -40, 3V | 24.4 | both | 0.16540 / NA | 0.31040 / 0.32840 | no / wide | NA | unresolved |
| ff, wcs, -40, 3.3V | 24.4 | both | 0.17290 / 0.18260 | 0.31810 / 0.33610 | yes / wide | 5.553 | unresolved |
| ff, wcs, -40, 3.6V | 24.4 | neg | 0.17940 / 0.18940 | 0.31780 / 0.34280 | yes / wide | 5.262 | unresolved |
| ff, wcs, -40, 3.6V | 24.4 | pos | 0.17940 / 0.18940 | 0.31780 / 0.34780 | yes / wide | 5.262 | unresolved |
| fs, bcs, 125, 3V | 24.4 | both | 0.14770 / 0.15750 | NA / 0.27530 | yes / no | NA | unresolved |
| fs, typ, -40, 3.6V | 24.4 | both | 0.17360 / 0.18320 | 0.30940 / 0.32740 | yes / wide | 5.172 | unresolved |
| fs, wcs, -40, 3V | 24.4 | both | 0.16260 / NA | 0.30830 / 0.32630 | no / wide | NA | unresolved |
| fs, wcs, -40, 3.3V | 24.4 | both | 0.17050 / 0.18030 | 0.31640 / 0.33440 | yes / wide | 5.578 | unresolved |
| fs, wcs, -40, 3.6V | 24.4 | both | 0.17770 / 0.18740 | 0.32330 / NA | yes / no | 5.57 | unresolved |
| sf, bcs, 125, 3V | 24.4 | neg | NA / 0.15500 | 0.26070 / 0.27050 | no / yes | 4.332 | unresolved |
| sf, bcs, 125, 3V | 24.4 | pos | NA / 0.15500 | NA / 0.27050 | no / no | NA | unresolved |
| sf, bcs, 125, 3.3V | 24.4 | neg | 0.14770 / 0.15750 | 0.26400 / NA | yes / no | 4.365 | unresolved |
| sf, bcs, 125, 3.3V | 24.4 | pos | NA / 0.15750 | 0.26400 / NA | no / no | 4.365 | unresolved |
| sf, typ, 125, 3V | 24.4 | both | 0.14500 / 0.15480 | 0.26350 / 0.27330 | yes / yes | 4.455 | unresolved |
| sf, typ, 125, 3.3V | 24.4 | both | 0.14820 / NA | NA / 0.27920 | no / no | NA | unresolved |
| sf, wcs, 125, 3V | 24.4 | neg | 0.14490 / NA | 0.26820 / 0.27800 | no / yes | NA | unresolved |
| sf, wcs, 125, 3V | 24.4 | pos | 0.14490 / 0.15470 | NA / 0.27800 | yes / no | NA | unresolved |
| sf, wcs, 125, 3.3V | 24.4 | both | 0.14880 / NA | NA / 0.28460 | no / no | NA | unresolved |
| sf, wcs, -40, 3.3V | 24.4 | both | 0.16400 / NA | 0.30620 / NA | no / no | NA | unresolved |
| sf, wcs, -40, 3.6V | 24.4 | both | 0.17120 / 0.18100 | 0.31320 / 0.33120 | yes / wide | 5.418 | unresolved |
| ss, bcs, 125, 3V | 24.4 | neg | 0.14770 / 0.15370 | 0.25860 / 0.27020 | yes / wide | 4.299 | unresolved |
| ss, bcs, 125, 3V | 24.4 | pos | 0.14620 / 0.15370 | 0.25860 / 0.26840 | yes / yes | 4.299 | unresolved |
| ss, bcs, 125, 3.3V | 24.4 | neg | 0.14690 / 0.15670 | 0.26370 / NA | yes / no | 4.385 | unresolved |
| ss, bcs, 125, 3.3V | 24.4 | pos | NA / 0.15670 | NA / NA | no / no | NA | missing |
| ss, typ, 125, 3V | 24.4 | both | 0.14440 / 0.15420 | 0.26310 / 0.27290 | yes / yes | 4.463 | unresolved |
| ss, typ, 125, 3.3V | 24.4 | both | 0.14710 / NA | NA / 0.27890 | no / no | NA | unresolved |
| ss, wcs, 125, 3.3V | 24.4 | both | 0.14740 / NA | NA / 0.28430 | no / no | NA | unresolved |
| tt, bcs, 125, 3V | 24.4 | neg | 0.14640 / 0.15620 | 0.26310 / 0.27110 | yes / yes | 4.381 | pass |
| tt, bcs, 125, 3V | 24.4 | pos | 0.14640 / 0.15620 | 0.26130 / 0.27110 | yes / yes | 4.307 | unresolved |
| tt, bcs, 125, 3.3V | 24.4 | both | 0.14900 / 0.15880 | 0.26630 / NA | yes / no | 4.406 | unresolved |
| tt, typ, 125, 3V | 24.4 | neg | 0.14640 / 0.15620 | 0.26640 / 0.27620 | yes / yes | 4.516 | unresolved |
| tt, typ, 125, 3V | 24.4 | pos | 0.14640 / 0.15620 | NA / 0.27620 | yes / no | NA | unresolved |
| tt, typ, 125, 3.3V | 24.4 | both | 0.14990 / NA | NA / NA | no / no | NA | missing |
| tt, typ, -40, 3.6V | 24.4 | both | NA / NA | NA / 0.32260 | no / no | NA | missing |
| tt, wcs, 125, 3V | 24.4 | both | 0.14650 / NA | NA / 0.28310 | no / no | NA | unresolved |
| tt, wcs, -40, 3.3V | 24.4 | both | 0.16730 / NA | 0.31120 / NA | no / no | NA | unresolved |
| tt, wcs, -40, 3.6V | 24.4 | both | 0.17450 / 0.18430 | 0.31810 / 0.33610 | yes / wide | 5.484 | unresolved |
| ff, wcs, -40, 3.6V | 50 | both | 0.17830 / 0.19830 | 0.33780 / 0.36280 | wide / wide | 2.79 | unresolved |
| ss, bcs, 125, 3V | 50 | neg | 0.13560 / 0.14510 | 0.24560 / 0.25560 | yes / yes | 2.01 | unresolved |
| ss, bcs, 125, 3V | 50 | pos | 0.13560 / 0.14510 | NA / 0.25560 | yes / no | NA | unresolved |

## What the results show

- **Hot `res_bcs`, 50 MHz, REF leading.** The 150 µs GEAR run at 0.14510
  settles OUT. The assertion bracket 0.13560–0.14510 now meets the band and
  width criteria, which closes the gap RECORD-006 named. The release lower
  edge is still missing: at 0.24560 the VWIN margin is insufficient.
- **Cold FF extremum.** Both signs have in-band assertion and release
  brackets at 24.4 and 50 MHz. At 50 MHz the upper release edge is 0.36280
  (7.256 ns) against the 0.37 ceiling (7.4 ns). Its brackets are wider than
  1%: assertion 2.0%, release 2.5%. The 50 MHz widths 0.18330 and 0.18830
  (assertion) and 0.34780 and 0.35780 (release) end with insufficient VWIN
  margin.
- **Change from RECORD-004 at 0.35780.** RECORD-004 used its 32.08 µs
  TRAP/PULSE run, which settled OUT, as the REF-leading release upper bound at
  50 MHz. The 80.08 µs GEAR/PWL/`trtol=1` run here ends IN, unsettled. The
  grid records conflicting states and takes no bound from that width. The upper
  edge for both signs is now 0.36280, 0.0072 `T_ref` (144 ps) under the
  ceiling. The runs differ in solver settings and length, so neither difference
  is isolated as the cause.
- **Cold release width.** The first-pass cold release widths were 1.8% of
  `T_ref` apart, so those brackets fail the width limit by construction and
  need a midpoint. At the FF extremum the widths nearer the trip
  (0.32780–0.33780 at 24.4 MHz) do not settle, so a midpoint there may not
  settle either.
- **A row passes only when every attempted width on it settles.** Near-trip
  widths that fail the margin test therefore hold rows at `unresolved` even
  where both brackets, the separation and the steady flag pass, as in the
  `res_bcs` rows.
- **No misses.** No settled edge lies outside a DR-015 band.

## Remaining measurements

- 3.5 MHz beyond the two cold FF rows: 268 rows.
- 208 rows at 24.4 MHz and 264 at 50 MHz without sustained PFD attempts.
  With the 268 rows at 3.5 MHz, 740 rows need a first sustained attempt.
- Five further 24.4 MHz rows have attempts but grade missing, for 745 missing
  rows in all. Their next runs can target the unconfirmed endpoints:

  | Corner (MOS, R/C, °C, V) | Sign | Unconfirmed endpoints |
  |---|---|---|
  | ss, bcs, 125, 3.3V | pos | assertion IN, release IN and OUT |
  | tt, typ, 125, 3.3V | both | assertion OUT, release IN and OUT |
  | tt, typ, -40, 3.6V | both | assertion IN and OUT, release IN |
- The `NA` and `wide` edges in the table above.
- The tolerance convergence check at bracketing widths named by RECORD-006.

## Reproduction and provenance

- DUT, PFD, model and OSDI bytes as in RECORD-006
  ([manifest](../corners/staged_pdk.sha256.csv)); every job's staged names and
  digests match it. Candidate snapshot SHA-256
  `cfa49ac8e559f8489e7a8ce86d9f87c38d3b2c3484d40c82fd211e8ee244512d`, PFD export
  `8b5ae8e272b9607baceee735f7fbf8d83c5d02d48c061bf0d1b6ef5c137bd888`.
- PDK ihp-sg13g2 revision `5cccb161f7492697cfa52eb14dc03beb00bdca9e`. The
  submitting host's PDK tree has no git metadata, so the revision rests on the
  manifest match.
- ngspice 47 (binary SHA-256
  `8b94cdad49b3cf0e3ff5ce20421ac44e9051e6aa4f1756d1d6144542ac3aaa3c`) on the
  Spot batch fleet, klt 0.10.9 runner, client klt
  0.10.17.dev609+g068168ed8d3f.
- Run 2026-12-30/31 UTC. [Checkpoints](../corners/sustained-gear-r7/checkpoints.csv.gz)
  (new runs only), [observations](../corners/sustained-gear-r7/observations.csv)
  and [grid](../corners/sustained-gear-r7/trips.csv) (cumulative),
  [request and receipt archive](../corners/sustained-gear-r7/requests-and-receipts.tar.xz)
  (native waveforms are not archived). Engine reports and job IDs are under
  [reports](../corners/sustained-gear-r7/reports/), named by job.
