# RECORD-011: Comparison front ends, complete frequency bounds and first failing stage

Closes the sweep of #514. Bench: `sim/sg13cmos5l-divider-max-frequency/`. Schematic level. Continues
RECORD-010, whose measurements are unchanged and counted here; `record-011/` under each design holds
only what RECORD-010 lacked. N = 64 and N = 127, the nine-corner star, 640 to 1562 MHz.

## What this record claims

1. **All 1,440 coarse points are measured** (5 designs x 9 corners x 2 codes x 16 frequencies):
   864 from RECORD-010 and 576 here. With them are 113 refinement points (54 and 59) and 39
   first-failure units.
2. **Worker-verified inputs.** Every measured unit's DUT, model and OSDI hashes come from its batch
   worker and match the common manifest `testbench/maxfreq/staged_pdk.sha256.csv`; every deck hash
   matches the deck manifest. An exact verdict has five scored FB periods of exactly N input edges.
3. **Cells (90):** 51 are exact at all 16 coarse frequencies (one-sided bound, at least 1562 MHz).
   39 have a first failure bracketed to 16 MHz. None is incomplete or unrefined, none fails at the
   grid floor, and no cell is exact again above a measured miscount.
4. **In all 39 bracketed cells the first stage to depart from its expected count is XD0**, at the
   first failing frequency.

## Results

Each entry is `last exact / first failure` in MHz (resolution 16 MHz; first departing stage XD0).
`≥1562` is exact at all 16 coarse frequencies; it is not a claim above 1562 MHz. The table with every
column is `corners/frontends/record-011-cells.csv`.

| Corner | N | `committed` | `dynamic_tg` | `tspc` | `dynamic_tg_xd2` | `tspc_xd2` |
|---|---|---|---|---|---|---|
| `mos_ff`/27 C/3.3 V | 64 | 1296/1312 | ≥1562 | ≥1562 | ≥1562 | ≥1562 |
| `mos_ff`/27 C/3.3 V | 127 | 1248/1264 | 1536/1552 | 1536/1552 | ≥1562 | ≥1562 |
| `mos_fs`/27 C/3.3 V | 64 | 1168/1184 | ≥1562 | ≥1562 | ≥1562 | ≥1562 |
| `mos_fs`/27 C/3.3 V | 127 | 1120/1136 | 1392/1408 | 1392/1408 | ≥1562 | ≥1562 |
| `mos_sf`/27 C/3.3 V | 64 | 1168/1184 | ≥1562 | ≥1562 | ≥1562 | ≥1562 |
| `mos_sf`/27 C/3.3 V | 127 | 1136/1152 | 1408/1424 | 1408/1424 | ≥1562 | ≥1562 |
| `mos_ss`/27 C/3.3 V | 64 | 1040/1056 | ≥1562 | ≥1562 | ≥1562 | ≥1562 |
| `mos_ss`/27 C/3.3 V | 127 | 1008/1024 | 1248/1264 | 1248/1264 | ≥1562 | 1424/1440 |
| `mos_tt`/-40 C/3.3 V | 64 | 1376/1392 | ≥1562 | ≥1562 | ≥1562 | ≥1562 |
| `mos_tt`/-40 C/3.3 V | 127 | 1344/1360 | ≥1562 | ≥1562 | ≥1562 | ≥1562 |
| `mos_tt`/27 C/2.97 V | 64 | 1056/1072 | ≥1562 | ≥1562 | ≥1562 | ≥1562 |
| `mos_tt`/27 C/2.97 V | 127 | 1024/1040 | 1264/1280 | 1264/1280 | ≥1562 | 1440/1456 |
| `mos_tt`/27 C/3.3 V | 64 | 1168/1184 | ≥1562 | ≥1562 | ≥1562 | ≥1562 |
| `mos_tt`/27 C/3.3 V | 127 | 1136/1152 | 1392/1408 | 1408/1424 | ≥1562 | ≥1562 |
| `mos_tt`/27 C/3.63 V | 64 | 1264/1280 | ≥1562 | ≥1562 | ≥1562 | ≥1562 |
| `mos_tt`/27 C/3.63 V | 127 | 1232/1248 | 1520/1536 | 1520/1536 | ≥1562 | ≥1562 |
| `mos_tt`/125 C/3.3 V | 64 | 928/944 | ≥1562 | ≥1562 | 1456/1472 | ≥1562 |
| `mos_tt`/125 C/3.3 V | 127 | 896/912 | 1120/1136 | 1120/1136 | 1424/1440 | 1280/1296 |

The number of N = 127 corners miscounting at 1562 MHz (`committed` 9, `dynamic_tg` 8, `tspc` 8,
`tspc_xd2` 3, `dynamic_tg_xd2` 1) equals the endpoint screens of RECORD-004 and RECORD-005.

## Comparison with the landed `tspc_mstg_xd2`

RECORD-007 and RECORD-008 report `tspc_mstg_xd2` exact up to 1562 MHz. Their worker model and OSDI
hashes are unavailable, so those observations are **provisional**. They share no bracket with this
record, and no difference between the landed design and these five is attributed to a stage here.

## Jobs and DUT identity

RECORD-010 lists its own jobs. New in this record:

| Design | DUT sha256 prefix | Coarse | Refine | First failure |
|---|---|---|---|---|
| `committed` | `8a5c4401a295bf7d` | `klt-sim-f15c8cc4ba6d` (72) | `klt-sim-81e68c352036` (15) | `klt-sim-b9519650f874`, `klt-sim-c533fdb04b1a` (18) |
| `dynamic_tg` | `d2a6a9b95491d26b` | `klt-sim-189be9a3b189`, `klt-sim-abeddb1e9d49` (144) | `klt-sim-5e2b5bdf738c`, `klt-sim-a64fa6c900ed`, `klt-sim-d8b74b0b5ad5` (22) | `klt-sim-5bf565c18596`, `klt-sim-710f6b992be2` (8) |
| `tspc` | `852cf51b3efc36eb` | `klt-sim-4bc18cbe98a2`, `klt-sim-bfc06b8bb07c` (144) | `klt-sim-431c8ecfb021`, `klt-sim-8cfbd1460e46` (16) | `klt-sim-52dd83e165ce`, `klt-sim-5578ac1e903c`, `klt-sim-7e8ac329fcc3` (8) |
| `dynamic_tg_xd2` | `61ad9c6c9f1157f6` | `klt-sim-9fd02bbe2394`, `klt-sim-b77aa2f98214` (144) | `klt-sim-4f4697759c8c`, `klt-sim-e0c731d7045f` (6) | `klt-sim-6da49e63918a`, `klt-sim-df2e7d6e18ee` (2) |
| `tspc_xd2` | `3d9b3b0e5d74cfbb` | `klt-sim-cbc0cfee63fe` (72) | none | `klt-sim-80ec50e0d3be`, `klt-sim-a93bb48eafe6` (3) |

Full DUT and deck hashes are in each `testbench/frontends/<design>/record-011/`, with every report
and launch receipt. `klt-sim-f15c8cc4ba6d` was launched for RECORD-010 and collected here by
attaching its shard map. Launches that were refused or timed out returned no measurement.
No grid or unit was run locally.

## Replay

```bash
python3 -IB sim/sg13cmos5l-divider-max-frequency/testbench/replay_record_011.py \
  | cmp - sim/sg13cmos5l-divider-max-frequency/corners/frontends/record-011-cells.csv
```

It first runs RECORD-010's replay, then checks each new row against its launch and worker report,
re-merges both archives under the common manifest and requires the archived bounds byte for byte.
Per-stage counts are in each `record-011/corners/edges_*_firstfail.json`.

## Provenance

- **PDK (staged, worker-verified by file hash):** PDK ihp-sg13cmos5l revision 607e18d4bd9214a52575c194b4181ef449f9252f
  and PDK ihp-sg13g2 revision 5cccb161f7492697cfa52eb14dc03beb00bdca9e. The eleven files are the
  same bytes as RECORD-010's (ADDENDUM-011).
- The workers ran ngspice-47 with runner klt 0.10.0. The submit host's klt was
  `0.10.17.dev216+g4ac442252d42`.
