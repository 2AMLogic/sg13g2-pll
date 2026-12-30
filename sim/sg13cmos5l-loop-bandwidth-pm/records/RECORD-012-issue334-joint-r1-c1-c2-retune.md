# RECORD-012: joint R1/C1/C2 retune scan on the replacement PDK tree (issue #334)

- **Slug**: `sg13cmos5l-loop-bandwidth-pm`
- **Issue**: #334 (Part of #16). Follows #203 and #330, and
  [RECORD-010](RECORD-010-issue330-fast-slow-anchor-offset-cause.md),
  [RECORD-011](RECORD-011-amended-cp-pm.md).
- **Append-only.** No earlier record, script, request, snapshot, report or
  corners file is edited. DR-007, DR-008 and spec row 6a are unchanged. No
  schematic or netlist is edited.

## Result

`R1` `l` 810 -> 770 um and `C1` `l` 40 -> 48 um (C2 unchanged, 10 um) passes
row 6/6a (PM >= 45 deg, f_c < 450 kHz) for DR-008 band 00 / low and DR-007
band 00 / mid at f_ref = 4.5 MHz, at every bundle where the tuple is reachable,
unloaded and with the DR-010 Amendment 1 pump at all 14 VCTRL points. Decision:
[DR-020](../../../spec/decision-records/DR-020-loop-filter-r1-c1-retune.md)
(proposed). Pre-layout, AC, continuous-time.

Coverage:

| Tuple | Trim | Bundles (N) | VCTRL |
|---|---|---|---|
| DR-008 band 00 / low | 11 uA | `fast` -40 C (127), `typ` 27 C (114), `slow` 125 C (103) | own 0.3-0.9 V; full 0.3-2.9 V |
| DR-007 band 00 / mid | 3.75 uA | `slow` 125 C (119). `fast` / `typ` are not reachable: f_VCO / 4.5 MHz is about 147 / 132, outside N in [64,127] | own 0.9-1.5 V; full 0.3-2.9 V |

MOS / resistor sections: `fast` = `mos_ff` + `res_bcs`, `typ` = `mos_tt` +
`res_typ`, `slow` = `mos_ss` + `res_wcs`. VDD 3.3 V. In the "full" rows the
own-interval Kvco/fvco/N are held while only the pump bias voltage sweeps, as
in RECORD-011.

### Extrema, pump on VCTRL

| Filter | Tuple | Interval | min PM (deg) @ VCTRL | max f_c (Hz) @ VCTRL | Row 6/6a |
|---|---|---|---|---|---|
| original | DR-008 `fast` | own | 43.769 @ 0.7 | 361114 @ 0.5 | **fail** |
| original | DR-008 `fast` | full | 43.490 @ 2.7 | 361369 @ 2.1 | **fail** |
| original | DR-008 `typ` | own | 48.663 @ 0.7 | 384897 @ 0.3 | pass |
| original | DR-008 `typ` | full | 48.348 @ 2.7 | 385244 @ 2.1 | pass |
| original | DR-008 `slow` | own | 54.088 @ 0.7 | 448780 @ 0.3 | pass |
| original | DR-008 `slow` | full | 53.724 @ 2.7 | 449326 @ 2.1 | pass |
| original | DR-007 `slow` | own | 51.131 @ 0.9 | 369271 @ 1.5 | pass |
| original | DR-007 `slow` | full | 50.711 @ 2.9 | 369302 @ 2.3 | pass |
| **770/48/10** | DR-008 `fast` | own | 46.387 @ 0.7 | 338641 @ 0.5 | pass |
| **770/48/10** | DR-008 `fast` | full | **46.133** @ 2.7 | 338849 @ 2.1 | pass |
| **770/48/10** | DR-008 `typ` | own | 51.419 @ 0.7 | 363186 @ 0.3 | pass |
| **770/48/10** | DR-008 `typ` | full | 51.130 @ 2.7 | 363470 @ 2.1 | pass |
| **770/48/10** | DR-008 `slow` | own | 56.895 @ 0.7 | 427147 @ 0.3 | pass |
| **770/48/10** | DR-008 `slow` | full | 56.557 @ 2.7 | **427599** @ 2.1 | pass |
| **770/48/10** | DR-007 `slow` | own | 53.914 @ 0.9 | 349591 @ 1.5 | pass |
| **770/48/10** | DR-007 `slow` | full | 53.525 @ 2.9 | 349616 @ 2.3 | pass |

Limiting points at the chosen geometry: PM, DR-008 `fast` at 2.7 V (1.133 deg
margin); f_c, DR-008 `slow` at 2.1 V (22.4 kHz, 5.0 %, under the ceiling).
Per point: [`../corners/issue334-confirm.csv`](../corners/issue334-confirm.csv).
The CSV flags, limiting voltages and verdicts use the report values at full
precision. The tables round PM and crossover for display.

## Controls (original geometry, before using the baseline)

| Control | Points | Largest deviation |
|---|---|---|
| Unloaded vs RECORD-010 | DR-008 `fast` and `slow`, DR-007 `slow` | 0.0004 deg, 1.5 Hz |
| Loaded vs RECORD-011 | 42 tuple-voltage rows | 0.0005 deg, 0.0 Hz |

The PM differences are within half a digit of the controls, which report PM to
three decimals. The unloaded batch crossovers exceed RECORD-010's interpolated
local trace crossings by 1.0 Hz (DR-008 `fast`), 0.3 Hz (DR-008 `slow`) and
1.5 Hz (DR-007 `slow`, 371174.0 vs 371172.5 Hz). These are the same offsets
RECORD-010 found between its local reduction and the earlier batch measurements.
The loaded comparison uses the same batch measurement method on both sides.

The offline check allows an absolute PM difference of 0.0011 deg for both
controls, as in RECORD-011. The absolute crossover tolerances are 1.5 Hz
unloaded (the documented batch/local spread) and 0.1 Hz loaded (one digit in
RECORD-011's CSV). DR-008 `typ` is a first measurement on these broker inputs.
The 18 staged and worker model hashes of each report equal RECORD-011's.

## Scan

60 geometries: R1 `l` {730, 750, 770, 790, 810} um x C1 `l` {40, 44, 48, 52} um
x C2 `l` {8, 10, 12} um (widths fixed at 0.6 / 40 / 10 um). Each was run for
the four tuple-bundle points, unloaded and with the pump at 2.7 V (the
minimum-PM voltage of DR-008 in RECORD-011; DR-007's is 2.9 V). 28 of 60 pass.
The original (810/40/10) fails at 43.490 deg / 451931 Hz. All rows:
[`../corners/issue334-scan.csv`](../corners/issue334-scan.csv). The rejected
alternatives are listed in DR-020.

## PDK identity

- The broker install label is PDK ihp-sg13cmos5l revision `f7bca32694fe3d58be0cc7d9df4b9f5db7161a14`.
  As in RECORD-011, the model hashes identify the actual inputs used.
- `cornerRES.lib`: source sha256
  `c6d749e72cfa2e06e4a14fac3f5662541bf6197b89265ecbedd632fd3503c425`, staged =
  worker `bd2fdd7cf19ec817c23c1539c7ab013612e959b8b0698e0a482a7af5ca91d0f9`.
- Other inputs: the RECORD-011 "Input identity" table.
- Pump: `cp_otabuf_r2.spice`, sha256
  `d251fd5edff40c3d21028598bed6bd806fba299b80d60f2767db7e8a63836d39`.
- Engine: ngspice-47.

## Reproduce and receipts

From `../testbench/` (the requests and decks are committed):

    python3 gen_issue334_retune_requests.py {scan|tuples|confirm}
    klt sim retune_issue334_<stage>.request.json --backend batch --wait-for-capacity 600 \
        --report-out ../reports/issue334/sim.<stage>.batch.json -o ../reports/issue334/<stage>
    python3 summarize_issue334.py --check
    python3 test_issue334_summary.py

The wait actually passed for some submissions was 1500 s or more, because the
fleet was at its shared cap; refused submissions were resubmitted unchanged.
No local simulation was run.

| Stage | Loops | Fleet job | Instance | State | Receipt |
|---|---|---|---|---|---|
| `scan` | 480 | `klt-sim-d11e78160758` | `c6i.4xlarge` | done, 3/3 corners pass | `../reports/issue334/scan/batch-receipt.json` |
| `confirm` | 120 | `klt-sim-3ea6a0d80b39` | `c7i.4xlarge` | done, 3/3 corners pass | `../reports/issue334/confirm/batch-receipt.json` |
| `tuples` | 852 | none completed | - | **not run** | - |

Each corner reports the `dc_homotopy_recovery` info diagnostic (DC operating
point recovered by gmin stepping).

`tuples` (every RECORD-002 row, unloaded, original and retuned filter) was
refused on every submission between about 08:28 and 10:22 UTC on 2026-12-29
(`batch_no_capacity` / `batch_concurrency_cap`: shared vCPU and instance caps).
The last job, `klt-sim-5a494ebade54`, was still pending when its launcher was
stopped and was then cancelled.

## Disposition of RECORD-001 to 004 tuples

| Record | Tuples (band, interval, f_ref in MHz) | Disposition for the retuned filter |
|---|---|---|
| RECORD-001 | all (as-drawn filter, R1 `w=4u l=120u`) | Not re-run: that geometry left the design with DR-006. |
| RECORD-003 | 00 mid 4.5 | New results above (`slow`, 3.75 uA). |
| RECORD-004 | 00 low 4.5 | New results above (`fast`, `typ`, `slow`, 11 uA). |
| RECORD-002 | 00 low 4.5; 00 mid 4.5 | As RECORD-004 / RECORD-003. The other ladder codes at these two tuples are unchecked. |
| RECORD-002 | 00 low 5.5, 6.5, 7.5 | **Unchecked** |
| RECORD-002 | 00 mid 5.5, 6.5, 7.5, 9 | **Unchecked** |
| RECORD-002 | 00 top 6.5, 7.5, 9, 11, 13 | **Unchecked** |
| RECORD-002 | 11 low 4.5, 5.5, 6.5, 7.5, 9 | **Unchecked** |
| RECORD-002 | 11 mid 5.5, 6.5, 7.5, 9, 11 | **Unchecked** |
| RECORD-002 | 11 top 9, 11, 13, 16, 19, 22 | **Unchecked** |

Reason for all **unchecked** rows (28 tuples): the `tuples` job never got fleet
capacity. Its request is committed and ready to submit. The change moves the
loop for every tuple (at the four points above, maximum f_c fell by 4.8 to
6.2 %), so their RECORD-002 pass results must not be carried over, and a tuple
may need a different trim code. Rows 6/6a are **not** closed for the full range.

## Not covered

- The 28 tuples above; a trim table for the retuned filter.
- Kvco, fvco, N and Icp are RECORD-002 to 004's, measured on the previous PDK
  tree and not re-measured on this one.
- Supply, mismatch, MOM-cap band, layout parasitics (PEX), closed-loop lock.
