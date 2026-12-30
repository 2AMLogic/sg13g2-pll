# RECORD-010: Comparison front ends, partial coarse and refined frequency bounds

Part of #514. Bench: `sim/sg13cmos5l-divider-max-frequency/`. Schematic level. Continues RECORD-004,
RECORD-005 (endpoint screens of these designs) and RECORD-009 (provisional history). This is a
**partial** increment: the shared batch budget ran out before the grid completed.

## What this record claims

1. **864 of the 1,440 coarse points are measured** for `dynamic_tg`, `tspc`, `dynamic_tg_xd2`,
   `tspc_xd2` and `committed` (the pre-DR-019 DR-017/DR-018 snapshot), plus 54 of the requested
   refinement points. The other 576 coarse points are `engine-error` rows (their shard had not
   delivered when collected) and are unmeasured.
2. **Worker-verified inputs.** All 918 measured units match their batch job assignments. For 702,
   the retained reports confirm the input hashes in the edge artifacts. For the 216 measured
   `committed/coarse` units, the shard map identifies the job and the edge artifacts retain the
   worker hashes. Each DUT hash matches its design's `staged_dut.sha256`, the eight model and
   three OSDI hashes match `testbench/maxfreq/staged_pdk.sha256.csv`, and each deck hash matches
   its phase's `*.decks.sha256.csv`. Each exact verdict has five scored FB periods of exactly
   N input edges.
3. **Cells (90):** 28 are exact at all 16 coarse frequencies; 17 are bracketed to 16 MHz;
   7 show a pass/fail boundary that is not yet refined; 38 are incomplete.
4. **No historical observation is mixed in.** RECORD-007/008 (`tspc_mstg_xd2`) and RECORD-009 have
   unverified worker closures, so this record shares no bracket with them and draws no attributed
   comparison against them.

## Results

Each boundary shows `last exact / lowest observed miscount (spacing)` in MHz. `≥ 1562` is exact at
all 16 coarse frequencies. At each `*`, lower refinement points are pending. The CSV records the
miscount in `observed_fail_mhz` and leaves `first_fail_mhz` and `resolution_mhz` empty.
Incomplete cells give no bound and retain any observed miscount. No cell recovered to exact above a
miscount among the measured points. The table is also available in `corners/frontends/record-010-cells.csv`.

| Design | Corner | N=64 | N=127 |
|---|---|---|---|
| `dynamic_tg` | `mos_ff`/27 C/3.3 V | ≥ 1562 | 1536 / 1562 (26) * |
| `dynamic_tg` | `mos_fs`/27 C/3.3 V | ≥ 1562 | incomplete (16/16 missing) |
| `dynamic_tg` | `mos_sf`/27 C/3.3 V | ≥ 1562 | 1408 / 1472 (64) * |
| `dynamic_tg` | `mos_ss`/27 C/3.3 V | ≥ 1562 | 1216 / 1280 (64) * |
| `dynamic_tg` | `mos_tt`/-40 C/3.3 V | incomplete (16/16 missing) | incomplete (16/16 missing) |
| `dynamic_tg` | `mos_tt`/27 C/2.97 V | incomplete (16/16 missing) | incomplete (16/16 missing) |
| `dynamic_tg` | `mos_tt`/27 C/3.3 V | ≥ 1562 | 1344 / 1408 (64) * |
| `dynamic_tg` | `mos_tt`/27 C/3.63 V | incomplete (16/16 missing) | incomplete (16/16 missing) |
| `dynamic_tg` | `mos_tt`/125 C/3.3 V | incomplete (16/16 missing) | incomplete (16/16 missing) |
| `tspc` | `mos_ff`/27 C/3.3 V | incomplete (16/16 missing) | incomplete (16/16 missing) |
| `tspc` | `mos_fs`/27 C/3.3 V | incomplete (16/16 missing) | 1344 / 1408 (64) * |
| `tspc` | `mos_sf`/27 C/3.3 V | incomplete (16/16 missing) | incomplete (16/16 missing) |
| `tspc` | `mos_ss`/27 C/3.3 V | incomplete (16/16 missing) | incomplete (16/16 missing) |
| `tspc` | `mos_tt`/-40 C/3.3 V | ≥ 1562 | ≥ 1562 |
| `tspc` | `mos_tt`/27 C/2.97 V | ≥ 1562 | 1264 / 1280 (16) |
| `tspc` | `mos_tt`/27 C/3.3 V | incomplete (16/16 missing) | incomplete (16/16 missing) |
| `tspc` | `mos_tt`/27 C/3.63 V | ≥ 1562 | 1520 / 1536 (16) |
| `tspc` | `mos_tt`/125 C/3.3 V | ≥ 1562 | 1088 / 1152 (64) * |
| `dynamic_tg_xd2` | `mos_ff`/27 C/3.3 V | incomplete (8/16 missing) | incomplete (16/16 missing) |
| `dynamic_tg_xd2` | `mos_fs`/27 C/3.3 V | incomplete (16/16 missing) | ≥ 1562 |
| `dynamic_tg_xd2` | `mos_sf`/27 C/3.3 V | incomplete (16/16 missing) | incomplete (16/16 missing) |
| `dynamic_tg_xd2` | `mos_ss`/27 C/3.3 V | ≥ 1562 | ≥ 1562 |
| `dynamic_tg_xd2` | `mos_tt`/-40 C/3.3 V | ≥ 1562 | ≥ 1562 |
| `dynamic_tg_xd2` | `mos_tt`/27 C/2.97 V | incomplete (16/16 missing) | incomplete (16/16 missing) |
| `dynamic_tg_xd2` | `mos_tt`/27 C/3.3 V | ≥ 1562 | ≥ 1562 |
| `dynamic_tg_xd2` | `mos_tt`/27 C/3.63 V | incomplete (16/16 missing) | incomplete (16/16 missing) |
| `dynamic_tg_xd2` | `mos_tt`/125 C/3.3 V | 1408 / 1472 (64) * | incomplete (8/16 missing) |
| `tspc_xd2` | `mos_ff`/27 C/3.3 V | ≥ 1562 | ≥ 1562 |
| `tspc_xd2` | `mos_fs`/27 C/3.3 V | ≥ 1562 | incomplete (16/16 missing) |
| `tspc_xd2` | `mos_sf`/27 C/3.3 V | ≥ 1562 | ≥ 1562 |
| `tspc_xd2` | `mos_ss`/27 C/3.3 V | ≥ 1562 | 1424 / 1440 (16) |
| `tspc_xd2` | `mos_tt`/-40 C/3.3 V | incomplete (16/16 missing) | incomplete (16/16 missing) |
| `tspc_xd2` | `mos_tt`/27 C/2.97 V | ≥ 1562 | 1440 / 1456 (16) |
| `tspc_xd2` | `mos_tt`/27 C/3.3 V | ≥ 1562 | ≥ 1562 |
| `tspc_xd2` | `mos_tt`/27 C/3.63 V | ≥ 1562 | ≥ 1562 |
| `tspc_xd2` | `mos_tt`/125 C/3.3 V | incomplete (16/16 missing) | incomplete (8/16 missing), miscount seen at 1296 |
| `committed` | `mos_ff`/27 C/3.3 V | 1296 / 1312 (16) | 1248 / 1264 (16) |
| `committed` | `mos_fs`/27 C/3.3 V | 1168 / 1184 (16) | incomplete (16/16 missing) |
| `committed` | `mos_sf`/27 C/3.3 V | 1168 / 1184 (16) | 1136 / 1152 (16) |
| `committed` | `mos_ss`/27 C/3.3 V | 1040 / 1056 (16) | 1008 / 1024 (16) |
| `committed` | `mos_tt`/-40 C/3.3 V | incomplete (16/16 missing) | incomplete (16/16 missing) |
| `committed` | `mos_tt`/27 C/2.97 V | 1056 / 1072 (16) | 1024 / 1040 (16) |
| `committed` | `mos_tt`/27 C/3.3 V | 1168 / 1184 (16) | 1136 / 1152 (16) |
| `committed` | `mos_tt`/27 C/3.63 V | 1264 / 1280 (16) | 1232 / 1248 (16) |
| `committed` | `mos_tt`/125 C/3.3 V | incomplete (16/16 missing) | incomplete (8/16 missing), miscount seen at 1152 |

## Jobs and DUT identity

| Design | Phase | Batch jobs | DUT sha256 prefix |
|---|---|---|---|
| `dynamic_tg` | coarse | `klt-sim-8fbfd18ff80a`, `klt-sim-e7be9ec91764` | `d2a6a9b95491d26b` |
| `tspc` | coarse | `klt-sim-426a5ec71c33`, `klt-sim-fee2727b9fa3` | `852cf51b3efc36eb` |
| `tspc` | refine | `klt-sim-03621a02d114` | `852cf51b3efc36eb` |
| `dynamic_tg_xd2` | coarse | `klt-sim-c457e5f839c0`, `klt-sim-fd8c5a37d174` | `61ad9c6c9f1157f6` |
| `tspc_xd2` | coarse | `klt-sim-3ab3aa4fbb42`, `klt-sim-65fabc8fac1b`, `klt-sim-ed398d5a7e16` | `3d9b3b0e5d74cfbb` |
| `tspc_xd2` | refine | `klt-sim-1b63af0e293b` | `3d9b3b0e5d74cfbb` |
| `committed` | coarse | `klt-sim-265e68b34f81`, `klt-sim-3c1dcff3c1a7`, `klt-sim-975ac5cbe35b` | `8a5c4401a295bf7d` |
| `committed` | refine | `klt-sim-8e56718e6848` | `8a5c4401a295bf7d` |

Full DUT and deck hashes are in each `testbench/frontends/<design>/record-010/`
(`staged_dut.sha256`, `*.decks.sha256.csv`). Shard maps (`coarse.batch-shards.json`) name the jobs
of the undelivered shards. `committed/record-010` has no `coarse.report.json`: the last report
download was overwritten by an S3 timeout; its rows and per-unit worker hashes are in `corners/`.

## Not done

- 576 coarse points and the 38 cells they leave incomplete.
- Refinement of the 7 `*` boundaries.
- **All per-stage first-failure diagnostics** (17 cells have a refined first failure). The three
  `firstfail` launches were refused `batch_no_capacity`; no first departing stage is claimed.
- No grid or unit was run locally.

## Replay

```bash
python3 -IB sim/sg13cmos5l-divider-max-frequency/testbench/replay_record_010.py \
  | cmp - sim/sg13cmos5l-divider-max-frequency/corners/frontends/record-010-cells.csv
```

It re-merges each design under the common manifest, recounting the archived crossings, and requires
the archived bounds and brackets byte for byte.

## Provenance

- **PDK (staged, worker-verified by file hash):** PDK ihp-sg13cmos5l revision 607e18d4bd9214a52575c194b4181ef449f9252f
  and PDK ihp-sg13g2 revision 5cccb161f7492697cfa52eb14dc03beb00bdca9e. The eleven files were staged
  from the `ihp-sg13g2` v0.3.0 installation that the former CMOS5L tree linked to. The worker image's
  own installed tree is `f7bca326`; the decks do not read its models. The CMOS5L revision is the
  former pin (ADDENDUM-010).
- The workers ran ngspice-47 with runner klt 0.10.0. The seven archived reports identify their
  clients in `client_klt_version`. The client version for the missing `committed/coarse` report is unknown.

| Client klt version | Archived reports (design/phase) |
|---|---|
| `0.10.16.dev580+g6ee8a0b20c5a` | `committed/refine`, `dynamic_tg/coarse`, `tspc/refine`, `tspc_xd2/coarse`, `tspc_xd2/refine` |
| `0.10.17.dev176+gc5ec5c2239c1` | `dynamic_tg_xd2/coarse`, `tspc/coarse` |
