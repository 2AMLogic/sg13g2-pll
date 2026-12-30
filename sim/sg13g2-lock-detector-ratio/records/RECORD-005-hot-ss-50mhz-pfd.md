# RECORD-005: 50 MHz PFD trajectories at the two hot SS corners

## Qualification result

DR-021 remains proposed. Under the RECORD-004 settling rule the 810-row SG13G2
grid holds 0 passes, 0 measured misses, 8 unresolved rows and 802 missing rows.

| MHz | Pass | Miss | Unresolved | Missing |
|---:|---:|---:|---:|---:|
| 3.5 | 0 | 0 | 2 | 268 |
| 24.4 | 0 | 0 | 2 | 268 |
| 50 | 0 | 0 | 4 | 266 |

Three rows move from missing to unresolved. No RECORD-004 bound changes. The
[combined grid](../corners/sustained-hot50/trips.csv) replays the RECORD-004
checkpoints together with the new ones. Its `record003_*` columns are unchanged.

## Operating points

`mos_ss_res_wcs_cap_wcs_125_3V` and `mos_ss_res_bcs_cap_bcs_125_3V` at 50 MHz
(125 °C, 3.0 V), the estimated assertion and release minima. Delay pairs, bare /
loaded: 6.981 / 7.089 ns (`res_wcs`) and 5.779 / 5.887 ns (`res_bcs`). Required
separation: 1.772 and 1.472 ns. PFD drive as in RECORD-004, one sign per deck.

## Confirmed bounds, RECORD-004 rule

Widths are fractions of `T_ref` (ns in brackets). `neg` is FB leading.

| Corner | Sign | Assertion IN / OUT | Release IN / OUT | Assertion / release grade | Lower separation |
|---|---|---|---|---|---:|
| res_wcs | neg | 0.13480 (2.696) / 0.14480 (2.896) | NA / 0.27440 (5.488) | pass / unresolved | NA |
| res_wcs | pos | NA / 0.13980 (2.796) | NA / 0.26940 (5.388) | unresolved / unresolved | NA |
| res_bcs | neg | NA / 0.14510 (2.902) | 0.24560 (4.912) / 0.25560 (5.112) | unresolved / pass | 2.010 ns |
| res_bcs | pos | NA / NA | NA / NA | missing / missing | NA |

Every confirmed edge is inside its DR-015 band. No row passes: each lacks an
edge or carries an unsettled attempt. `steady` is unresolved on all four rows.
The reason for each gap is in the grid's `note` column.

## Attempted widths

Each width ran both signs.

| Corner | Start | 60 µs | 100 µs |
|---|---|---|---|
| res_wcs | discharged | 0.1248, 0.1298, 0.1348, 0.1398, 0.1448 | 0.1298, 0.1348, 0.1398, 0.1448 |
| res_wcs | charged | 0.2594, 0.2644, 0.2694, 0.2744, 0.2794 | 0.2644, 0.2694, 0.2744 |
| res_bcs | discharged | 0.1251, 0.1301, 0.1351, 0.1401, 0.1451 | 0.1301, 0.1351, 0.1401, 0.1451 |
| res_bcs | charged | 0.2456, 0.2506, 0.2556, 0.2606, 0.2656 | 0.2456, 0.2506, 0.2556 |

The 68 sign-traces (40 at 60 µs, 28 at 100 µs) all completed, with correct drive on
every one of 260,204 checked cycles. The RECORD-004 rule confirms 17 of them.

## Where the flag changes over (screening only)

The final LOCK rail of the 60 µs traces is monotonic in width and changes over
in these intervals. Points the settling rule rejects do not bound a trip.

| Corner | Sign | Assertion | Release |
|---|---|---|---|
| res_wcs | neg | 0.1348–0.1398 | 0.2694–0.2744 |
| res_wcs | pos | 0.1298–0.1348 | 0.2644–0.2694 |
| res_bcs | neg | 0.1351–0.1401 | 0.2506–0.2556 |
| res_bcs | pos | 0.1301–0.1351 | 0.2456–0.2506 |

The measured assertion changeover matches the current-balance estimate (0.1348
and 0.1351) to 0.005. No measured value here is worse than the RECORD-004 cold
corner for the release ceiling.

## Why the rule rejects these points

- **Projected travel floor.** The bounded call requires the margin to the
  flipping threshold to exceed `max(|drift|, 0.1 mV) × 40 µs × f_ref / 2`, plus
  ripple and a 50 mV guard. At 50 MHz the first term is at least 100 mV. A width
  that does not switch and sits within 0.01 `T_ref` of the trip has less margin
  than that at several of these points, however flat its trace.
- **Ringing after the transition.** VWIN reverses by a few millivolts just after
  LOCK switches, then stops. A reverse drift above 0.1 mV vetoes the
  moving-away test, and a stopped trace has no decay left to measure.

## Opt-in stationary-tail check

`replay --flat-tail` additionally settles a copy whose per-cycle VWIN means all
lie within 0.1 mV over the last 40 µs while LOCK holds one rail. It never
applies to a failed run, wrong drive or observed switching. A first-order
relaxation that moved at most 0.1 mV in 40 µs with `tau <= 40 µs` has under
0.06 mV left. It is **not** the headline rule: it was written after the first
traces were seen, and needs review before it grades a trip.

It changes 7 of the hot-corner observations and no RECORD-004 observation or
grade. The [grid](../corners/sustained-hot50/trips_flat.csv) then reads:

| Corner | Sign | Assertion IN / OUT | Release IN / OUT | Assertion / release grade | Lower separation |
|---|---|---|---|---|---:|
| res_wcs | neg | 0.13480 / 0.13980 | 0.26940 / 0.27440 | pass / pass | 2.592 ns |
| res_wcs | pos | NA / 0.13480 | 0.26440 / 0.26940 | unresolved / pass | 2.592 ns |
| res_bcs | neg | 0.13510 / 0.14510 | 0.24560 / 0.25560 | pass / pass | 2.010 ns |
| res_bcs | pos | NA / NA | NA / NA | missing / missing | NA |

The overall totals do not change, because unsettled attempts at other widths
still block a row pass. Several 100 µs tails vary by 0.1 to 0.7 mV per cycle,
above the 0.1 mV resolution. The resolution was not widened to admit them.
Whether that variation is solver noise at default tolerances is untested.

## Remaining measurements

- The rows above, in particular both signs of the `res_bcs` FB/REF pairs that
  lack an edge. A tighter solver tolerance or `method=gear` run would test the
  cycle-to-cycle variation.
- The other 3.5 and 24.4 MHz frequencies at these two corners.
- The remaining PVT combinations, and the RECORD-004 open cold-corner edges.

## Reproduction and provenance

- DUT, PFD, model and OSDI bytes as in RECORD-004
  ([manifest](../corners/staged_pdk.sha256.csv)); candidate snapshot SHA-256
  `cfa49ac8e559f8489e7a8ce86d9f87c38d3b2c3484d40c82fd211e8ee244512d`, PFD export
  `8b5ae8e272b9607baceee735f7fbf8d83c5d02d48c061bf0d1b6ef5c137bd888`.
- PDK ihp-sg13g2 revision `5cccb161f7492697cfa52eb14dc03beb00bdca9e`. The
  submitting host's PDK tree has no git metadata, so the revision rests on its
  20 staged files matching the manifest. The runner reports PDK store 0.3.0.
- ngspice 47 (binary SHA-256
  `8b94cdad49b3cf0e3ff5ce20421ac44e9051e6aa4f1756d1d6144542ac3aaa3c`) on the
  Spot batch fleet, klt 0.10.9 runner, klt 0.10.17.dev543+g2047b0dfc48f client.
- PULSE clocks, TRAP, default `trtol`, `--split-signs`, 16 workers.
- 2026-12-30 UTC. [Checkpoints](../corners/sustained-hot50/checkpoints.csv.gz),
  [observations](../corners/sustained-hot50/observations.csv),
  [request and receipt archive](../corners/sustained-hot50/requests-and-receipts.tar.gz)
  (native waveforms are not archived).

| Report | Width set | Duration | Decks | Job |
|---|---|---:|---:|---|
| [wcs_a](../corners/sustained-hot50/reports/wcs_a.json) | res_wcs assertion | 60 µs | 10 | klt-sim-b72d7ddbba47 |
| [wcs_d](../corners/sustained-hot50/reports/wcs_d.json) | res_wcs release | 60 µs | 10 | klt-sim-bd066b82f053 |
| [bcs_a](../corners/sustained-hot50/reports/bcs_a.json) | res_bcs assertion | 60 µs | 10 | klt-sim-5b284775ddef |
| [bcs_d](../corners/sustained-hot50/reports/bcs_d.json) | res_bcs release | 60 µs | 10 | klt-sim-6d4695910375 |
| [l_wa](../corners/sustained-hot50/reports/l_wa.json) | res_wcs assertion | 100 µs | 8 | klt-sim-1bf7a88410db |
| [l_wd](../corners/sustained-hot50/reports/l_wd.json) | res_wcs release | 100 µs | 6 | klt-sim-08d442796d2b |
| [l_ba](../corners/sustained-hot50/reports/l_ba.json) | res_bcs assertion | 100 µs | 8 | klt-sim-adbb888c7a93 |
| [l_bd](../corners/sustained-hot50/reports/l_bd.json) | res_bcs release | 100 µs | 6 | klt-sim-da609c96d056 |

Jobs that returned no data: klt-sim-f6be16e64d0b and klt-sim-24613ff79eb7 (Spot
reclaim, resubmitted as l_wa and l_wd); klt-sim-14abe850d11d and
klt-sim-5afe781a48c6 (20 decks each, cancelled before running because they
risked the 3600 s job ceiling; the fleet reported it could not terminate their
instances).
