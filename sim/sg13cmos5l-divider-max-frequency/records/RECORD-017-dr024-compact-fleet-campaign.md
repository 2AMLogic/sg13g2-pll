# RECORD-017: compact DR-024 extraction, both nine-corner matrices on the batch fleet

All 612 units count exactly N rising CKIN edges in each of five complete scored
FB periods. This is the extraction of
[RECORD-016](RECORD-016-dr024-compact-extracted-divider.md), with no design or
layout change.

| Matrix | Units | Exact | Missed | Not measured | Fleet jobs |
|---|---:|---:|---:|---:|---:|
| `detail`: N=64 and 127 at 640 and 1562 MHz | 36 | 36 | 0 | 0 | 3 |
| `alln`: every N from 64 to 127 at 1562 MHz | 576 | 576 | 0 | 0 | 36 |

The nine conditions are `mos_tt`, `mos_ss`, `mos_ff`, `mos_sf` and `mos_fs` at
27 °C and 3.30 V, plus `mos_tt` at −40 and 125 °C at 3.30 V and at 2.97 and
3.63 V at 27 °C. CKIN and CKIN_VCO share an ideal clock with 80 ps edges. FB and
DIVOUT are unloaded. The scored window runs from `2N/f` through `7.5N/f`.

## Row 11: divider-domain current and power

The arithmetic mean over all 36 `detail` units is **1.841 mA** of `VDD_DIV`
current and **6.092 mW** of divider-domain power. Each unit's current is averaged
over `2N/f` through `7.5N/f`, and its power is that current times its own supply.
The 18 units at 640 MHz average 1.076 mA and 3.562 mW, and the 18 at 1562 MHz
average 2.605 mA and 8.623 mW. The range is 0.909 to 3.048 mA and 2.700 to
11.064 mW. This covers the divider alone under an ideal clock with no output
load. It is not a PLL total, and target-spec row 11 is unchanged.

Current in mA / power in mW:

| MOS corner | T (°C) | VDD_DIV (V) | N=64, 640 MHz | N=127, 640 MHz | N=64, 1562 MHz | N=127, 1562 MHz |
|---|---:|---:|---:|---:|---:|---:|
| `mos_tt` | 27 | 3.30 | 1.037 / 3.422 | 1.110 / 3.664 | 2.528 / 8.343 | 2.672 / 8.819 |
| `mos_ss` | 27 | 3.30 | 1.004 / 3.314 | 1.076 / 3.552 | 2.433 / 8.029 | 2.544 / 8.397 |
| `mos_ff` | 27 | 3.30 | 1.075 / 3.546 | 1.152 / 3.801 | 2.641 / 8.714 | 2.811 / 9.276 |
| `mos_sf` | 27 | 3.30 | 1.039 / 3.430 | 1.111 / 3.667 | 2.536 / 8.369 | 2.676 / 8.831 |
| `mos_fs` | 27 | 3.30 | 1.036 / 3.420 | 1.111 / 3.666 | 2.523 / 8.326 | 2.668 / 8.806 |
| `mos_tt` | −40 | 3.30 | 1.031 / 3.404 | 1.105 / 3.645 | 2.536 / 8.369 | 2.698 / 8.902 |
| `mos_tt` | 125 | 3.30 | 1.054 / 3.478 | 1.130 / 3.729 | 2.537 / 8.373 | 2.658 / 8.772 |
| `mos_tt` | 27 | 2.97 | 0.909 / 2.700 | 0.973 / 2.890 | 2.210 / 6.563 | 2.311 / 6.862 |
| `mos_tt` | 27 | 3.63 | 1.169 / 4.245 | 1.253 / 4.547 | 2.863 / 10.394 | 3.048 / 11.064 |

## Inputs

| Input | SHA-256 |
|---|---|
| [Production schematic export](../../../design/sg13cmos5l/netlist/divider_chain.spice) | `6eddf71df79b0530137065495168d319a4d5b73da5c944e58c998bc1efe0050e` |
| [Composed GDS](../../../layout/sg13cmos5l-pll/reports/20261230-184536-558d9e4a/pll_divider_chain.gds) | `bd41811103f555df14c0733dff683a96e1be0b3dea28ae7ea664c3e982b9ebfe` |
| [Raw extracted DUT](../../sg13cmos5l-klt-pex-signoff/reports/refresh735/compact-lmin/pll_divider_chain.pex.spice), staged verbatim | `1cc7a6db3180fc3d84bf0b14dea2a6591579d9f17bd48a8972fb6908352638b8` |

The [`detail`](../corners/pex-dr024-compact-fleet/detail.decks.sha256.csv) and
[`alln`](../corners/pex-dr024-compact-fleet/alln.decks.sha256.csv) deck digests
are byte-identical to the ones RECORD-016 rendered. The
[staged model manifest](../corners/pex-dr024-compact-fleet/staged_pdk.sha256.csv)
lists eight model libraries and three OSDI objects, with the same names and
hashes as RECORD-016's. PDK revisions from [sim/README.md](../../README.md#cold-start):
`ihp-sg13cmos5l` `f7bca32694fe3d58be0cc7d9df4b9f5db7161a14` and `ihp-sg13g2`
`5cccb161f7492697cfa52eb14dc03beb00bdca9e`. The model libraries were fetched
from the upstream `ihp-sg13g2` tree at that commit. The OSDI objects are the
submitting host's `ihp-sg13cmos5l` builds, whose hashes match the manifest.
Workers reported those input hashes for every unit.

## Fleet jobs

Spot batch fleet, ngspice-47, runner klt 0.10.0, client klt
0.10.17.dev582+ge0d6057244f4, submitted 2026-12-30. All jobs completed.

- `detail` (3): `klt-sim-6ebe2368552a`, `klt-sim-0da7a9c53129`, `klt-sim-bd72031711ac`
- `alln` (36): `klt-sim-76d515e2f2ed`, `klt-sim-3cc9ff4251a5`, `klt-sim-b0c2858cc029`, `klt-sim-6b5a676e388c`, `klt-sim-10a2188cf094`, `klt-sim-781ba31b3d8c`, `klt-sim-dccc81ecbaaf`, `klt-sim-4692e55f0f62`, `klt-sim-3e749a683be5`, `klt-sim-5a5dcb0f3b35`, `klt-sim-a415cfa1ca73`, `klt-sim-4d4f5ad3db84`, `klt-sim-b19f1721ac72`, `klt-sim-f97a6e53ae3f`, `klt-sim-98cd786d2277`, `klt-sim-8558e568265f`, `klt-sim-3c9c2c3d976f`, `klt-sim-078b81157f7e`, `klt-sim-fb8b8096647e`, `klt-sim-863c4be9ec4d`, `klt-sim-9925d002c832`, `klt-sim-c18ee27d110d`, `klt-sim-1fd61ef5f836`, `klt-sim-76f2179f5511`, `klt-sim-c139c4c595b0`, `klt-sim-2bca261221cc`, `klt-sim-5993d61f4b34`, `klt-sim-99c7d01f4ef0`, `klt-sim-ba06b4171c30`, `klt-sim-437c71c42ccf`, `klt-sim-186a77937622`, `klt-sim-d11804cadbda`, `klt-sim-4c09d4784614`, `klt-sim-2a9be3951282`, `klt-sim-8bb11b57d94c`, `klt-sim-478bd4c5d45c`

## Archive and replay

[`results.csv`](../corners/pex-dr024-compact-fleet/results.csv) has one row per
unit: verdict, five counts, job ID and, for `detail`, current and power. Beside
it are the phase tables, shard maps, batch reports and, in `*.edges.json.gz`,
each unit's CKIN and FB crossing times with the worker's input hashes. Raw engine
logs and waveforms are not committed. The reports carry their SHA-256 digests.

From the repo root, this re-renders every deck, checks it and the worker inputs,
and recounts every verdict from the crossings:

```sh
bench=sim/sg13cmos5l-divider-max-frequency
python3 -IB "$bench/testbench/replay_record_017.py" |
  cmp - "$bench/corners/pex-dr024-compact-fleet/results.csv"
```

To simulate again, follow
[RECORD-016's replay](RECORD-016-dr024-compact-extracted-divider.md#inputs-and-replay),
submit both requests with `--backend batch --wait-for-capacity 600`, and score
them with `collect_maxfreq.py --comparison-pdk`.

## Limits

This is nominal-parasitic extraction on five MOS corners with no resistance or
capacitance corner and no Monte Carlo. The bench has an ideal clock and unloaded
outputs. R-3, the ruling on the k+1/k+2 capture of FB at 1562 MHz (DR-012), is
still open.
