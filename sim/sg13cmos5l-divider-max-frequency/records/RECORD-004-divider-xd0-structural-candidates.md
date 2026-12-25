# RECORD-004: XD0 structural candidates on the DR-018 chain — the nine-corner 640/1562 MHz endpoint screen of two dynamic front ends against the committed chain, with retimed-FB capture edges and VDD_DIV current

Issue #514. Part of #16 (row 3 context). Bench: `sim/sg13cmos5l-divider-max-frequency/`. Companion of
RECORD-001 (the per-corner bounds and the XD0 isolation) and RECORD-003 (the registered-modulus
repair, which the candidates keep). Decision record: DR-012, whose structural follow-up this is.

## What this record claims

1. **The committed DR-017/DR-018 chain divides exactly at 640 MHz for N=64 and N=127 at all 9
   corners, at schematic level, and miscounts at 1562 MHz at all 9 corners for both codes.** At
   1562 MHz `ck1` keeps its ideal count (32 for N=64, 63 for N=127) under a wrong CK count (128,
   160, 192 and 96 for N=64; 254, 317, 381 and 189 for N=127): XD0's capture rate, the failure
   RECORD-001 isolated at 1136 MHz, now at the band top across the star.
2. **Two structural XD0s, each with a single static AOI31 swallow gate, divide exactly at 1562
   MHz for N=64 at all 9 corners** on the batch fleet, 5 scored FB periods each, with the ideal
   cascade `64/32/16/8/4/2/1`: a dynamic transmission-gate flop (`dynamic_tg`) and a
   true-single-phase-clock flop (`tspc`).
3. **Both keep the 640 MHz floor**: exact for N=64 and N=127 at all 9 corners, so DR-018's
   requirement on whatever replaces XD0 is met at schematic level.
4. **Neither closes N=127 at 1562 MHz.** N=127 is exact at `mos_tt`/-40 C only. At the other 8
   corners every scored period miscounts the same way in both candidates: 125 at `mos_fs`,
   `mos_sf`, `mos_tt`/27 C and `mos_tt`/2.97 V; 126 at `mos_ss`; 128 at `mos_ff` and
   `mos_tt`/3.63 V; and at `mos_tt`/125 C 128 for `dynamic_tg` and 126 for `tspc`. `ck1` is the
   first count to depart (62, or 63 under a 128) and every later stage is at the N=127 ideal, so
   XD0 remains the limiting stage and the two flops do not tell apart: the limit is in the path
   the two candidates share, the AOI31 and the `XN2`/`XI2` launch.
5. **The retimed FB captures every settled DIVOUT edge at the next CK edge (k+1) at 6 of 9
   corners**, both polarities, both codes, both candidates. At `mos_ss`/27 C and `mos_tt`/125 C both
   polarities capture at k+2. At `mos_tt`/27 C/2.97 V `tspc` captures both at k+1 and
   `dynamic_tg` captures N=64 at k+1 and the N=127 falling edge at k+2: the duty distortion
   DR-012 recorded, on the unchanged `XFRT`.
6. **VDD_DIV current.** The candidates draw 0.950 to 1.318 mA (`dynamic_tg`) and 0.976 to 1.265 mA
   (`tspc`) at 640 MHz against 1.304 to 1.949 mA for the committed chain, 25 to 35 % less at every
   corner. At 1562 MHz they draw 2.280 to 2.999 mA and 2.379 to 3.125 mA while dividing
   exactly, against 1.960 to 3.270 mA for the committed chain dividing by 96 to 381.

Spec row 3 is unchanged: no design divides exactly for every N at 1562 MHz, so neither outcome (a)
nor the bound half of outcome (b) of #514 is complete. This record is the endpoint screen the
issue's scoring step asks for; the brackets and the all-code sweep remain open on #514.

## Method

### The DUTs

`testbench/gen_frontend_dut.py` renders each candidate from
`netlist-snapshots/divider_chain_swallow_sized.spice`, the byte-identical snapshot of the committed
`design/sg13cmos5l/netlist/divider_chain.spice` (DR-017's sized toggle flop and DR-018's 1.25x
swallow path). In XD0 only, the NAND3, inverter and NOR2 of the swallow path become one static AOI31
implementing the same next-state equation `DQ = !(Q | (MODIN & P & MODOUT))`, and both flops become
the candidate flop. `XN2` and `XI2`, the launch path DR-018 sized, keep their 1.25x widths; XD1 to
XD5 and `XFRT` are the committed cells; the registered modulus and all six programming bits are
untouched.

| Design | XD0 flops | XD0 swallow gate | Snapshot | sha256 |
| --- | --- | --- | --- | --- |
| Committed chain (comparator) | `dff_tg_hv_first` | DR-018 NAND3/inv/NOR2 | `divider_chain_swallow_sized.spice` | `8a5c4401a295bf7d…` |
| `dynamic_tg` | dynamic transmission-gate master/slave, no keepers | `swallow_aoi31`, unit widths | `divider_chain_dynamic_tg.spice` | `d2a6a9b95491d26b…` |
| `tspc` | positive-edge true-single-phase-clock | `swallow_aoi31`, unit widths | `divider_chain_tspc.spice` | `852cf51b3efc36eb…` |
| `dynamic_tg_sized` | as `dynamic_tg` | `swallow_aoi31`, DR-018's 1.25x widths | `divider_chain_dynamic_tg_sized.spice` | `e3c8e2fd01723855…` |

The two flops are in `testbench/frontends/dynamic_tg.spice` and `tspc.spice`, the gates in
`swallow.spice` and `swallow_1p25x.spice`. Both flops keep the `M` and `S` state nodes the
template's `.ic` lines address, and both are rising-edge and non-inverting like the committed flop.

### The screen

The generator's `detail` phase (`testbench/frontends/README.md`): 36 units per design, N=64 and
N=127 at 640 and 1562 MHz across RECORD-001's 9-point PVT star (5 MOS corners at 27 C/3.3 V,
`mos_tt` at -40 C and 125 C, `mos_tt` at 2.97 V and 3.63 V), scored with RECORD-001's criterion and
window, with per-stage edge counts and the mean divider supply current measured over the scoring
window. The 1562 MHz units also dump both XFRT edge polarities and the internal master/slave
voltages. The decks do not depend on the DUT: every design's unit has the same deck sha256
(`136084ed…` for `n64_mos_tt_27c_3v3_f1562_detail`).

One shard per design ran the 36 units eight at a time (`options.max_workers: 8`) on a 16-vCPU
spot worker inside a caller-stated 3000 s job bound (`batch.job_timeout_s`), so a design needs one
fleet launch. Per-unit outputs are the committed `edges_*.json` under
`testbench/frontends/<design>/corners/`; the 1562 MHz wave dumps are the `waves-*.csv.gz` beside
them. All 108 units of the three completed screens passed as simulations (ngspice exit 0).

### Capture edges and current

`sim/sg13cmos5l-divider-retiming-sizing/testbench/analyze_waves.py` reads each unit's `waves.txt`:
for every DIVOUT edge it names the FB edge that follows and counts the CK rising edges between
them. The first four edges of each polarity are startup and are excluded; the tables report the
settled edges. `vdd_div_draw_a` is the `.meas tran i_vdd_avg` of the divider supply over the ratio
scoring window, sign-corrected by the collector.

## Results

### Verdicts at the four endpoints

Each cell is `exact` (every scored FB period counts N) or the miscount, with the per-stage counts
`ck/ck1` of every scored period. The complete per-period lists are in the `edges_*.json`.

Committed chain:

| Corner | N=64 @ 640 MHz | N=127 @ 640 MHz | N=64 @ 1562 MHz | N=127 @ 1562 MHz |
| --- | --- | --- | --- | --- |
| `mos_tt`/27 C/3.3 V | exact | exact | miscount (128/32) | miscount (254/63) |
| `mos_ss`/27 C/3.3 V | exact | exact | miscount (160/32) | miscount (317/63) |
| `mos_ff`/27 C/3.3 V | exact | exact | miscount (128/32) | miscount (254/63) |
| `mos_sf`/27 C/3.3 V | exact | exact | miscount (128/32) | miscount (254/63) |
| `mos_fs`/27 C/3.3 V | exact | exact | miscount (128/32) | miscount (254/63) |
| `mos_tt`/-40 C/3.3 V | exact | exact | miscount (96/32) | miscount (189/63) |
| `mos_tt`/125 C/3.3 V | exact | exact | miscount (192/32) | miscount (381/63) |
| `mos_tt`/27 C/2.97 V | exact | exact | miscount (160/32) | miscount (317/63) |
| `mos_tt`/27 C/3.63 V | exact | exact | miscount (128/32) | miscount (254/63) |

`dynamic_tg`:

| Corner | N=64 @ 640 MHz | N=127 @ 640 MHz | N=64 @ 1562 MHz | N=127 @ 1562 MHz |
| --- | --- | --- | --- | --- |
| `mos_tt`/27 C/3.3 V | exact | exact | exact | miscount (125/62) |
| `mos_ss`/27 C/3.3 V | exact | exact | exact | miscount (126/62) |
| `mos_ff`/27 C/3.3 V | exact | exact | exact | miscount (128/63) |
| `mos_sf`/27 C/3.3 V | exact | exact | exact | miscount (125/62) |
| `mos_fs`/27 C/3.3 V | exact | exact | exact | miscount (125/62) |
| `mos_tt`/-40 C/3.3 V | exact | exact | exact | exact |
| `mos_tt`/125 C/3.3 V | exact | exact | exact | miscount (128/62) |
| `mos_tt`/27 C/2.97 V | exact | exact | exact | miscount (125/62) |
| `mos_tt`/27 C/3.63 V | exact | exact | exact | miscount (128/63) |

`tspc`:

| Corner | N=64 @ 640 MHz | N=127 @ 640 MHz | N=64 @ 1562 MHz | N=127 @ 1562 MHz |
| --- | --- | --- | --- | --- |
| `mos_tt`/27 C/3.3 V | exact | exact | exact | miscount (125/62) |
| `mos_ss`/27 C/3.3 V | exact | exact | exact | miscount (126/62) |
| `mos_ff`/27 C/3.3 V | exact | exact | exact | miscount (128/63) |
| `mos_sf`/27 C/3.3 V | exact | exact | exact | miscount (125/62) |
| `mos_fs`/27 C/3.3 V | exact | exact | exact | miscount (125/62) |
| `mos_tt`/-40 C/3.3 V | exact | exact | exact | exact |
| `mos_tt`/125 C/3.3 V | exact | exact | exact | miscount (126/62) |
| `mos_tt`/27 C/2.97 V | exact | exact | exact | miscount (125/62) |
| `mos_tt`/27 C/3.63 V | exact | exact | exact | miscount (128/63) |

`dynamic_tg_sized` was not simulated: every submit of its screen ended in `batch_no_capacity`.

### Mean VDD_DIV current (mA)

Committed chain:

| Corner | N=64 @ 640 MHz | N=127 @ 640 MHz | N=64 @ 1562 MHz | N=127 @ 1562 MHz |
| --- | --- | --- | --- | --- |
| `mos_tt`/27 C/3.3 V | 1.490 | 1.723 | 2.442 | 2.741 |
| `mos_ss`/27 C/3.3 V | 1.431 | 1.652 | 2.130 | 2.350 |
| `mos_ff`/27 C/3.3 V | 1.559 | 1.804 | 2.600 | 2.937 |
| `mos_sf`/27 C/3.3 V | 1.494 | 1.728 | 2.453 | 2.756 |
| `mos_fs`/27 C/3.3 V | 1.487 | 1.719 | 2.433 | 2.728 |
| `mos_tt`/-40 C/3.3 V | 1.479 | 1.709 | 2.821 | 3.270 |
| `mos_tt`/125 C/3.3 V | 1.523 | 1.759 | 2.139 | 2.428 |
| `mos_tt`/27 C/2.97 V | 1.304 | 1.504 | 1.960 | 2.159 |
| `mos_tt`/27 C/3.63 V | 1.682 | 1.949 | 2.781 | 3.141 |

`dynamic_tg`:

| Corner | N=64 @ 640 MHz | N=127 @ 640 MHz | N=64 @ 1562 MHz | N=127 @ 1562 MHz |
| --- | --- | --- | --- | --- |
| `mos_tt`/27 C/3.3 V | 1.086 | 1.165 | 2.628 | 2.824 |
| `mos_ss`/27 C/3.3 V | 1.043 | 1.120 | 2.499 | 2.678 |
| `mos_ff`/27 C/3.3 V | 1.136 | 1.218 | 2.779 | 2.942 |
| `mos_sf`/27 C/3.3 V | 1.090 | 1.167 | 2.641 | 2.836 |
| `mos_fs`/27 C/3.3 V | 1.084 | 1.164 | 2.617 | 2.812 |
| `mos_tt`/-40 C/3.3 V | 1.077 | 1.154 | 2.621 | 2.800 |
| `mos_tt`/125 C/3.3 V | 1.112 | 1.193 | 2.642 | 2.748 |
| `mos_tt`/27 C/2.97 V | 0.950 | 1.019 | 2.280 | 2.448 |
| `mos_tt`/27 C/3.63 V | 1.229 | 1.318 | 2.999 | 3.179 |

`tspc`:

| Corner | N=64 @ 640 MHz | N=127 @ 640 MHz | N=64 @ 1562 MHz | N=127 @ 1562 MHz |
| --- | --- | --- | --- | --- |
| `mos_tt`/27 C/3.3 V | 1.116 | 1.120 | 2.738 | 2.780 |
| `mos_ss`/27 C/3.3 V | 1.072 | 1.077 | 2.612 | 2.514 |
| `mos_ff`/27 C/3.3 V | 1.167 | 1.170 | 2.893 | 2.900 |
| `mos_sf`/27 C/3.3 V | 1.120 | 1.123 | 2.750 | 2.791 |
| `mos_fs`/27 C/3.3 V | 1.115 | 1.119 | 2.729 | 2.772 |
| `mos_tt`/-40 C/3.3 V | 1.107 | 1.111 | 2.731 | 2.763 |
| `mos_tt`/125 C/3.3 V | 1.143 | 1.145 | 2.760 | 2.582 |
| `mos_tt`/27 C/2.97 V | 0.976 | 0.981 | 2.379 | 2.409 |
| `mos_tt`/27 C/3.63 V | 1.263 | 1.265 | 3.125 | 3.128 |

At 1562 MHz the committed chain's currents are drawn while it divides by 96 to 381.

### Retimed FB capture edge at 1562 MHz

`rise`/`fall` is the capture edge of the settled DIVOUT rising and falling edges.

`dynamic_tg`:

| Corner | N=64 rise | N=64 fall | N=127 rise | N=127 fall |
| --- | --- | --- | --- | --- |
| `mos_tt`/27 C/3.3 V | k+1 | k+1 | k+1 | k+1 |
| `mos_ss`/27 C/3.3 V | k+2 | k+2 | k+2 | k+2 |
| `mos_ff`/27 C/3.3 V | k+1 | k+1 | k+1 | k+1 |
| `mos_sf`/27 C/3.3 V | k+1 | k+1 | k+1 | k+1 |
| `mos_fs`/27 C/3.3 V | k+1 | k+1 | k+1 | k+1 |
| `mos_tt`/-40 C/3.3 V | k+1 | k+1 | k+1 | k+1 |
| `mos_tt`/125 C/3.3 V | k+2 | k+2 | k+2 | k+2 |
| `mos_tt`/27 C/2.97 V | k+1 | k+1 | k+1 | k+2 |
| `mos_tt`/27 C/3.63 V | k+1 | k+1 | k+1 | k+1 |

`tspc`:

| Corner | N=64 rise | N=64 fall | N=127 rise | N=127 fall |
| --- | --- | --- | --- | --- |
| `mos_tt`/27 C/3.3 V | k+1 | k+1 | k+1 | k+1 |
| `mos_ss`/27 C/3.3 V | k+2 | k+2 | k+2 | k+2 |
| `mos_ff`/27 C/3.3 V | k+1 | k+1 | k+1 | k+1 |
| `mos_sf`/27 C/3.3 V | k+1 | k+1 | k+1 | k+1 |
| `mos_fs`/27 C/3.3 V | k+1 | k+1 | k+1 | k+1 |
| `mos_tt`/-40 C/3.3 V | k+1 | k+1 | k+1 | k+1 |
| `mos_tt`/125 C/3.3 V | k+2 | k+2 | k+2 | k+2 |
| `mos_tt`/27 C/2.97 V | k+1 | k+1 | k+1 | k+1 |
| `mos_tt`/27 C/3.63 V | k+1 | k+1 | k+1 | k+1 |

Every settled edge of a cell is the same; no cell alternates. At `mos_tt`/27 C/3.3 V, N=64, the FB
edge follows its DIVOUT edge by 988 ps (rise) and 1014 ps (fall) for `dynamic_tg` and 987 ps and
1012 ps for `tspc`, and its capture CK edge by 427 ps and 500 ps for both. `XFRT` is the committed
`dff_tg_hv`, so the k+2 cells locate the retimer's setup limit at the slow corners; they do not
change the divide ratio, since a uniform one-period shift of FB moves no CK count.

## What still bounds N=127 at 1562 MHz

At every miscounting corner of both candidates the per-stage cascade is `125/62/31/15/7/3/1`,
`126/62/31/15/7/3/1` or `128/63/31/15/7/3/1`, against the ideal `127/63/31/15/7/3/1`. `ck1` is
the first count to depart and `ck2` to `divout` are exact, so the loss is inside XD0. N=127 is the
word `111111`: every stage swallows once per FB period, so XD0 must capture `mod0` and update its
modulus every CK period. Under N=64 (`000000`) XD0 never swallows and is exact at every corner.

The structural change therefore removed the toggle-rate failure RECORD-001 measured (80 CK edges
for 32 toggles; here 128, 160 and 192 for 32) and left the one-period modulus loop: MODOUT's
clk-to-Q through the AOI31 to the toggle flop's D, with the launch from Q through `XN2` and `XI2`.
At 640 MHz that loop closes at every corner; at 1562 MHz it closes only at `mos_tt`/-40 C. Two
flops with different clk-to-Q paths miscount alike, which points past the flops to the shared AOI31
and launch path. The next candidate follows: DR-018's lever, 1.25x widths on the swallow path,
applied to the new topology's AOI31 (`dynamic_tg_sized` in this record). Its screen is rendered
and unscored.

## What this record does not contain

- The per-corner exact-N brackets (the `coarse` and `refine` phases) of any design. This screen
  has two frequencies per corner; between 640 MHz, where every design is exact, and 1562 MHz, where
  the committed chain is not, no bound was measured.
- The `dynamic_tg_sized` screen.
- The all-code sweep at 1562 MHz (`alln`, 576 units, rendered for both candidates). Since no
  candidate is exact for N=127 at 8 corners, none is carried forward to landing in this pass, and
  the N=64 result alone does not show that the other 62 codes divide exactly.
- Any layout, extraction or LVS evidence. The candidates are schematic netlists.

## Provenance

- **PDK**: PDK ihp-sg13cmos5l revision 607e18d4bd9214a52575c194b4181ef449f9252f — the
  `sim/README.md` pin, staged byte-exact beside the decks (per-file sha256 in each design's
  `testbench/frontends/<design>/staged_pdk.sha256.csv`, identical to RECORD-001's
  `testbench/maxfreq/staged_pdk.sha256.csv`; closure into PDK ihp-sg13g2 revision
  5cccb161f7492697cfa52eb14dc03beb00bdca9e). The eleven staged files came back from the `dynamic_tg`
  worker with the same hashes. The fleet image's own `/opt/pdk` tree was never read
  (`models_lib_comparison: not_comparable, runner_hash_unavailable`).
- **DUTs**: the four snapshots of the table above, staged as `decks/divider_chain.spice` with
  their sha256 in each design's `staged_dut.sha256`.
- **Tools**: ngspice-47 on every worker (banner in each report's `worker_environment`; KLU solver);
  runner klt 0.10.0 (`runner_compatibility: match`); client klt
  `0.10.11.dev938+gcd3c57e858b3`. Workers: spot, us-east-1; `c7i.4xlarge` for `dynamic_tg`,
  `m6i.4xlarge` for the committed chain and `tspc` (Xeon Platinum 8488C and 8375C).
- **Batch route**: `dynamic_tg` screen, job `klt-sim-bc12856b803e` (launched 2026-12-24T00:03Z,
  967 s); committed screen, job `klt-sim-a7e13f73ba26` (launched 00:24Z, 1433 s); `tspc` screen,
  job `klt-sim-3bff2e4d4794` (launched 00:26Z, 1288 s); each 36 units in one shard, receipt in the
  design's `run-detail/batch-receipt.json`. An earlier 12-shard submit of the committed screen got
  one shard launched, job `klt-sim-b4b9627f8e25` (launched 2026-12-23T23:49Z, the `mos_tt`/-40 C
  units; shard map `run-detail-shard7/batch-shards.json`, collected with `--collect-partial` into
  `detail-shard7.report.json`); its three units count the same as the later full screen and the
  full screen is the evidence. The `dynamic_tg_sized` screen was refused with
  `batch_no_capacity` after its 600 s capacity wait (six launch attempts) and has no job; a
  refused single-shard submit writes no receipt. `detail-shard7.report.json` is the committed
  record of a capacity refusal: its 33 unfinished units are the shards of that submit the fleet
  never launched.
- **Scoring**: `testbench/collect_maxfreq.py --phase detail` into each design's `corners/`; the
  collector's `vdd_div_draw_a` is covered by `testbench/test_collect_maxfreq.py`.
