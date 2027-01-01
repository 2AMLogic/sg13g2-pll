# RECORD-012: switched-side widths for the rows without an endpoint

## Qualification result

DR-021 remains proposed. Under the unchanged RECORD-004 settling rule the
810-row SG13G2 grid holds 29 passes, 0 measured misses, 761 unresolved rows
and 20 missing rows.

| MHz | Pass | Miss | Unresolved | Missing |
|---:|---:|---:|---:|---:|
| 3.5 | 0 | 0 | 263 | 7 |
| 24.4 | 29 | 0 | 241 | 0 |
| 50 | 0 | 0 | 257 | 13 |

Changes from the [RECORD-011 grid](../corners/sustained-grid50/trips.csv):
28 rows at 3.5 MHz, 39 at 24.4 MHz and 107 at 50 MHz move from missing to unresolved. No grade moved otherwise and no
previously confirmed endpoint was removed. The
[combined grid](../corners/sustained-cover50/trips.csv) replays all earlier
checkpoints with the new ones and gives a reason for every gap.

| Grid | Trip | In band | In band and at most 1% wide |
|---|---|---:|---:|
| RECORD-011 | Assertion | 345 | 343 |
| RECORD-011 | Release | 69 | 46 |
| RECORD-012 | Assertion | 434 | 421 |
| RECORD-012 | Release | 77 | 52 |

"In band" counts the grid's `a_grade` and `d_grade` passes. The smallest
measured lower bound on separation is unchanged: 2.010 ns at
`mos_ss_res_bcs_cap_bcs_125_3V`, 50 MHz, FB leading, against 1.472 ns.
Some rows now have both brackets in band and within 1% and stay unresolved,
because an unsettled attempt at another width blocks the pass.

## What ran

All runs use `--stim pfd --trace --gear --pwl --trtol 1 --split-signs`, one deck
per PFD polarity, with the RECORD-011 DUT, PFD, models and settling rule.

| Jobs | Purpose | MHz | Run length | Deck timeout |
|---|---|---:|---:|---:|
| a00-a02 | two switched-side widths per missing trip | 24.4 | 48 µs | 1700 s |
| b00-b01 | two switched-side widths per missing trip | 3.5 | 80 µs | 850 s |
| c00-c20 | two switched-side widths per missing trip | 50 | 48 µs | 3300 s |
| p00-p03 | the other edge of a one-sided or wide bracket | 24.4 | 70 µs | 3300 s |
| q00-q04 | the other edge of a one-sided or wide bracket | 50 | 72 µs | 3300 s |
| r00 | the other edge of a one-sided or wide bracket | 3.5 | 82 µs | 850 s |

Of 36 planned jobs, 35 returned results. At 50 MHz, 84 trips in RECORD-011 had
at least one sign with no confirmed endpoint. The returned `c` jobs attempted
80 of them. Fleet capacity refusals and a launch timeout kept `c11` from
starting, and its submissions were cancelled. The 16 planned decks specified
two widths and both signs for each of the four remaining trips.

| Job | 50 MHz corner | Trip |
|---|---|---|
| `c11` | `mos_sf_res_bcs_cap_bcs_m40_3V` | Release |
| `c11` | `mos_sf_res_bcs_cap_bcs_m40_3p3V` | Release |
| `c11` | `mos_sf_res_bcs_cap_bcs_m40_3p6V` | Release |
| `c11` | `mos_sf_res_typ_cap_typ_27_3p6V` | Assertion |

After a Spot reclamation, the [resubmitted `c19`](../corners/sustained-cover50/reports/c19.json)
ran all 16 decks at four `mos_tt` corners. At `mos_tt_res_typ_cap_typ_m40_3p3V`,
the simulator aborted both new `pos` release attempts (0.33420 and 0.34520 `T_ref`),
leaving that sign without a confirmed release endpoint.

**Placement.** The trip width was estimated per corner by fitting the converged
VWIN of earlier non-switching widths against width and reading off the measured
Schmitt threshold. A corner without such data took the current-balance estimate
plus the median offset of the corners that had it. Switched-side widths sit
0.007 and 0.018 `T_ref` past that estimate. Other-edge widths sit 0.0100 from
the confirmed endpoint (or at the predicted settling reach when that is
farther), and wide brackets take their midpoint. Placement grades nothing.

The returned decks give 664 sign-traces: 634 completed and 30 aborted in the simulator. 532 settle under the rule. The PFD
drive check passed on all 1,203,338 observed cycles. Aborted traces stay in the
checkpoints and bound no trip.

## Settling reach

A copy that switches can settle by moving away from the flipping threshold. A
copy that does not switch settles only by the margin test, which requires VWIN
to sit at least travel + ripple + 50 mV from the threshold. Dividing that margin
by the measured slope of VWIN against width gives the closest width, in `T_ref`,
at which the non-switching side of a bracket can be confirmed.
[settle_reach.py](../testbench/settle_reach.py) computes this from the saved
checkpoints; [settle_reach.csv](../corners/sustained-cover50/settle_reach.csv)
holds the result. `reach_low_frac` also subtracts the whole observed VWIN
peak-to-peak ripple, to allow for LOCK switching before the mean arrives.

The fits cover few trips: 64 of the 810 (corner, frequency, trip) combinations.

| MHz | Trip | Fits | `reach_low_frac` range | Above 0.01 |
|---:|---|---:|---|---:|
| 3.5 | Assertion | 1 | 0.0029 | 0 |
| 3.5 | Release | 1 | 0.0061 | 0 |
| 24.4 | Assertion | 2 | 0.0052 to 0.0083 | 0 |
| 24.4 | Release | 37 | 0.0047 to 0.0142 | 22 |
| 50 | Assertion | 3 | 0.0040 to 0.0143 | 1 |
| 50 | Release | 20 | 0.0054 to 0.0236 | 19 |

At each width the screen takes the longest completed trace across signs,
repeats and solver settings (first in replay order for ties). The 50 MHz
release fit at `mos_ss_res_wcs_cap_wcs_125_3V` uses only TRAP traces. The slopes
between adjacent widths are −6.4 and −14.5 V per `T_ref`. Excluding TRAP traces
leaves 18 of 19 release fits above 0.01 at 50 MHz and 22 of 37 at 24.4 MHz.

Where `reach_low_frac` exceeds 0.01, the screen predicts that the present rule
cannot produce a bracket at most 1% of `T_ref` wide, however long the run. None
of those trips has such a bracket in the grid. This is a screen, not a proof: it
fits one straight line per corner and covers only corners with two or more
converged non-switching widths. It grades no trip, and it is not a failure of
the candidate against a requirement. It concerns what the qualification method
can show. Changing the rule is a separate step that needs its own validation and
a report of every grade change.

## Remaining measurements

- 20 rows grade missing.
- The other edge of most one-sided brackets. Release lower edges are nearly unmeasured at 3.5 MHz (2 rows) and 50 MHz (6 rows); the assertion upper edge is confirmed on 59 rows at 50 MHz.
- Trips that the reach screen puts beyond the 1% limit need a settling bound
  justified by longer relaxation evidence before a bracket can pass.
- The cold FF brackets wider than 1%, the hot `res_bcs` release lower edge at
  50 MHz and the tolerance convergence check named by RECORD-006 and RECORD-007.

## Reproduction and provenance

- DUT, PFD, model and OSDI bytes as in RECORD-011. Every staged request matched
  the [manifest](../corners/staged_pdk.sha256.csv), and the collector matched
  every receipt's model and OSDI hashes to it. Candidate snapshot SHA-256
  `cfa49ac8e559f8489e7a8ce86d9f87c38d3b2c3484d40c82fd211e8ee244512d`, PFD export
  `8b5ae8e272b9607baceee735f7fbf8d83c5d02d48c061bf0d1b6ef5c137bd888`.
- PDK ihp-sg13g2 revision `5cccb161f7492697cfa52eb14dc03beb00bdca9e`, resting on
  the manifest match as in RECORD-007.
- ngspice 47 on the Spot batch fleet, klt 0.10.9 runner, client klt
  0.10.18.dev58+ge5b93e124d5d.
- Run 2027-01-01 UTC. [Checkpoints](../corners/sustained-cover50/checkpoints.csv.gz)
  (new runs only), [observations](../corners/sustained-cover50/observations.csv)
  and [grid](../corners/sustained-cover50/trips.csv) (cumulative),
  [request and receipt archive](../corners/sustained-cover50/requests-and-receipts.tar.xz)
  (native waveforms are not archived). Engine reports and job IDs are under
  [reports](../corners/sustained-cover50/reports/), named by job.
