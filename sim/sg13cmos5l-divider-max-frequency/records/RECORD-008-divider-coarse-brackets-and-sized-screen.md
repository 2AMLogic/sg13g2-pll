# RECORD-008: tspc_mstg_xd2 divides exactly for N=64 and N=127 at all 16 coarse frequencies at all 9 corners (the four brackets RECORD-007 left open completed, 288 of 288 units), and the dynamic_tg_sized nine-corner endpoint screen

Issue #514. Part of #16 (row 3 context). Bench: `sim/sg13cmos5l-divider-max-frequency/`. Continues
RECORD-007 (the all-code sweep and five of the nine coarse brackets of the landed design) and
RECORD-004 (the endpoint screen of the XD0 structural candidates). Decision records: DR-019 (the
landing), DR-012.

## What this record claims

1. **The four coarse corners RECORD-007 could not launch are measured**: at `mos_tt`/27 C/3.3 V,
   `mos_ss`/27 C/3.3 V, `mos_fs`/27 C/3.3 V and `mos_tt`/27 C/2.97 V, `tspc_mstg_xd2` divides exactly
   for N=64 and N=127 at every one of the 16 swept frequencies (640 to 1536 MHz in 64 MHz steps, then
   1562 MHz), five scored FB periods each. 128 of 128 requested units exact, 0 miscounting.
2. **With RECORD-007's five corners, the coarse grid is complete: 288 of 288 units exact, 9 of 9
   corners, both codes.** Every cell's bracket is one-sided, exact up to the band top: there is no
   first failure to interpolate (`refine`) and none to attribute (`firstfail`) anywhere on the star.
3. **The `dynamic_tg_sized` endpoint screen (36 units) closes the candidate set RECORD-004 opened.**
   DR-018's 1.25x widths on the AOI31 swallow gate change nothing that matters: the design is exact at
   640 MHz for both codes at all 9 corners and at 1562 MHz for N=64 at all 9 corners, and miscounts for
   N=127 at 1562 MHz at 8 of 9 corners, exact only at `mos_tt`/-40 C, exactly as the unit-width
   `dynamic_tg` does. Two of the eight miscounts move (126 to 125 at `mos_ss`, 128 to 125 at 125 C); none
   closes. `ck1` is the first stage count to depart at the 125s and every later stage is at the N=127
   ideal; at the 128s the cascade is the N=127 ideal under a wrong CK count. XD0 remains the limiting
   stage of this family, as RECORD-004 and RECORD-005 found, and it is not a candidate for the band top.

RECORD-007's 576 of 576 all-code result at 1562 MHz, its retimed-FB capture table and its `VDD_DIV`
currents are unchanged: this pass reruns nothing of theirs. Spec row 3's bound, R-3 and row 1's
1562.0 MHz ceiling are untouched.

## Method

### The DUTs

Unchanged. `tspc_mstg_xd2` is `netlist-snapshots/divider_chain_tspc_mstg_xd2.spice` (sha256
`20cdd1b3a0dcabe2…`), the netlist both committed `divider_chain.spice` exports equal block for block
since the landing (DR-019, RECORD-007). `dynamic_tg_sized` is `divider_chain_dynamic_tg_sized.spice`
(sha256 `e3c8e2fd01723855…`), re-rendered by `gen_frontend_dut.py` for this pass and byte-identical to
the committed snapshot.

Both were rendered from the DR-018 snapshot `divider_chain_swallow_sized.spice` with this repository's
generator on `origin/main` at `1ceaece5`. Every deck hash was compared with its committed
`decks.sha256.csv` before any submit: all 288 `coarse` decks and all 36 `detail` decks matched. After
#740 landed (`9c618178`) both renders were repeated with its generator and
`--expected-manifest testbench/maxfreq/staged_pdk.sha256.csv`, which checks the eleven staged files
against the recorded manifest before staging; the decks and the manifest came out identical again.

### The pinned closure on this host

The eleven model and OSDI files were staged from a scratch `ihp-sg13cmos5l` tree whose
`libs.tech/ngspice/{models,osdi}/` entries are per-file symlinks to the eleven pinned files of the
sibling `ihp-sg13g2` tree on this worker (`/home/ubuntu/share/pdk/ihp-sg13g2`, the `v0.3.0` install).
The rendered `staged_pdk.sha256.csv` equals RECORD-007's and RECORD-001's in all eleven rows, source
paths included, so the decks read the same `607e18d4...` closure every earlier record of this bench
read. As RECORD-007 found, the host's own `ihp-sg13cmos5l` install (`f7bca326`, artifact-broker copy)
differs from the pin in all eleven files and was not staged. On the fleet, each unit's `unit.json`
records the sha256 of every include it read; for the units of this pass those equal the committed
manifest (checked on `n127_mos_tt_27c_2v97_f0640` and the eleven includes of its directory).

### The requests

`coarse_<corner>.request.json` for `tt27c`, `ss27c`, `fs27c` and `tt2v97` are RECORD-007's committed
per-corner splits of the `coarse` grid (32 units each, both codes x 16 frequencies of one corner),
copied unchanged into the rendered scratch directory beside the decks; each `request_sha256` in the
launch receipts equals its committed file's. `tt27c` is the same request bytes (`edc52fcd…`) as
RECORD-007's Spot-interrupted launch `klt-sim-47a1f0ec9e1f`, whose 32 `engine-error` rows carried no
verdict; this pass replaces them.

`detail.request.json` for `dynamic_tg_sized` is RECORD-004's committed request (36 units, 640 and
1562 MHz, both codes, nine corners), likewise copied beside its rendered decks.

Scoring is RECORD-001's throughout, unchanged. `refine` renders nothing for a one-sided bracket and was
not run; `firstfail` had no failure to name. The [offline replay](../testbench/frontends/README.md#replay-record-007-offline)
rebuilds the coarse bounds from the archived phase CSV.

## Results

### tspc_mstg_xd2 per-corner brackets, N=64 and N=127

`corners/maxfreq-coarse.csv` and `corners/max-freq-by-corner.csv`, merged with `collect_maxfreq.py
--merge` over RECORD-007's rows. Every measured cell reads `exact at every swept frequency (up to
1562 MHz)`.

| Corner | N=64: exact frequencies of 16 | N=127: exact frequencies of 16 | Job |
| --- | --- | --- | --- |
| `mos_tt`/27 C/3.3 V | 16 (this pass) | 16 (this pass) | `klt-sim-36559e151c8f` |
| `mos_ss`/27 C/3.3 V | 16 (this pass) | 16 (this pass) | `klt-sim-5ff0f5d2d4fb` |
| `mos_ff`/27 C/3.3 V | 16 (RECORD-007) | 16 (RECORD-007) | `klt-sim-7fbc89a70646` |
| `mos_sf`/27 C/3.3 V | 16 (RECORD-007) | 16 (RECORD-007) | `klt-sim-8b5922045b60` |
| `mos_fs`/27 C/3.3 V | 16 (this pass) | 16 (this pass) | `klt-sim-f93ac158fe55` |
| `mos_tt`/-40 C/3.3 V | 16 (RECORD-007) | 16 (RECORD-007) | `klt-sim-257c045294c6` |
| `mos_tt`/125 C/3.3 V | 16 (RECORD-007) | 16 (RECORD-007) | `klt-sim-97829699b06e` |
| `mos_tt`/27 C/2.97 V | 16 (this pass) | 16 (this pass) | `klt-sim-73f80976b723` |
| `mos_tt`/27 C/3.63 V | 16 (RECORD-007) | 16 (RECORD-007) | `klt-sim-590f5cf8daee` |

Per corner and code the bound is one-sided: `last_exact_fin_mhz` 1562, `first_fail_fin_mhz` NA,
`resolution_mhz` 64 (the coarse step), in `brackets.json`; 18 of 18 cells. The 128 units of this pass:
every one `pass`, five scored periods each, every count equal to N; 94 to 378 s per unit on one
16-vCPU spot worker (`m6i.4xlarge`, eight units at a time), 790 s for `tt27c`, 803 s for `tt2v97`,
846 s for `fs27c` and 785 s for `ss27c`.

Against RECORD-001: the committed chain's last exact frequency for N=64 was 880 to 1312 MHz across the
star, and N=127 was exact only up to 656 to 880 MHz at eight corners with no exact point at
`mos_tt`/125 C. The landed chain has no failure on the 16-point grid at any corner, for either code,
so its schematic-level bound is the band top at every corner: 1562 MHz, one-sided.

### dynamic_tg_sized endpoint screen

Each cell is `exact` (every scored FB period counts N) or the miscount with the per-stage counts
`ck/ck1` of every scored period. `testbench/frontends/dynamic_tg_sized/corners/maxfreq-detail.csv`,
`edges_*.json` and the 1562 MHz `waves-*.csv.gz` beside it. All 36 units passed as simulations
(ngspice-47 exit 0), 112 to 527 s each; job `klt-sim-46799962df8a` on one `m6i.4xlarge`, 1288 s.

| Corner | N=64 @ 640 MHz | N=127 @ 640 MHz | N=64 @ 1562 MHz | N=127 @ 1562 MHz |
| --- | --- | --- | --- | --- |
| `mos_tt`/27 C/3.3 V | exact | exact | exact | miscount (125/62) |
| `mos_ss`/27 C/3.3 V | exact | exact | exact | miscount (125/62) |
| `mos_ff`/27 C/3.3 V | exact | exact | exact | miscount (128/63) |
| `mos_sf`/27 C/3.3 V | exact | exact | exact | miscount (125/62) |
| `mos_fs`/27 C/3.3 V | exact | exact | exact | miscount (125/62) |
| `mos_tt`/-40 C/3.3 V | exact | exact | exact | exact |
| `mos_tt`/125 C/3.3 V | exact | exact | exact | miscount (125/62) |
| `mos_tt`/27 C/2.97 V | exact | exact | exact | miscount (125/62) |
| `mos_tt`/27 C/3.63 V | exact | exact | exact | miscount (128/63) |

Against RECORD-004's `dynamic_tg` (unit-width AOI31): the same 8 corners miscount for N=127 at
1562 MHz and the same corner, `mos_tt`/-40 C, is exact. The 1.25x swallow gate moves `mos_ss` from 126
to 125 and 125 C from 128 to 125; `mos_ff` and 3.63 V stay at 128, the other four at 125. At every 125
`ck1` reads 62 where N=127 needs 63 and `ck2` to `fb` read 31, 15, 7, 3, 1, the N=127 ideal; at every
128 `ck1` to `fb` read 63, 31, 15, 7, 3, 1, the N=127 ideal, under one extra CK edge per FB period.
So the sizing of the swallow gate moves which edges are lost, not whether any is.

Mean `VDD_DIV` current over the scoring window (mA), from `vdd_div_draw_a`:

| Corner | N=64 @ 640 MHz | N=127 @ 640 MHz | N=64 @ 1562 MHz | N=127 @ 1562 MHz |
| --- | --- | --- | --- | --- |
| `mos_tt`/27 C/3.3 V | 1.096 | 1.179 | 2.650 | 2.857 |
| `mos_ss`/27 C/3.3 V | 1.052 | 1.133 | 2.519 | 2.715 |
| `mos_ff`/27 C/3.3 V | 1.146 | 1.232 | 2.802 | 2.977 |
| `mos_sf`/27 C/3.3 V | 1.099 | 1.181 | 2.662 | 2.869 |
| `mos_fs`/27 C/3.3 V | 1.093 | 1.178 | 2.639 | 2.846 |
| `mos_tt`/-40 C/3.3 V | 1.086 | 1.168 | 2.643 | 2.834 |
| `mos_tt`/125 C/3.3 V | 1.122 | 1.207 | 2.662 | 2.813 |
| `mos_tt`/27 C/2.97 V | 0.958 | 1.030 | 2.301 | 2.475 |
| `mos_tt`/27 C/3.63 V | 1.240 | 1.333 | 3.026 | 3.217 |

At 640 MHz that is 16 to 31 % below the committed chain's 1.304 to 1.949 mA at every corner, both
codes, as for `dynamic_tg` in RECORD-004 (25 to 35 %). At 1562 MHz the N=127 current is drawn while
the design divides by 125 or 128.

Retimed `FB` capture edge at 1562 MHz, `analyze_waves.py` on each band-top unit's wave dump, settled
edges only (the first four of each polarity dropped, as in RECORD-004); `rise`/`fall` is the capture
edge of the settled DIVOUT rising and falling edges. It is RECORD-004's `dynamic_tg` table, cell for
cell: `XFRT` is the committed cell and the sized gate does not move the DIVOUT edges across a CK rise.

| Corner | N=64 rise | N=64 fall | N=127 rise | N=127 fall |
| --- | --- | --- | --- | --- |
| `mos_tt`/27 C/3.3 V | k+1 | k+1 | k+1 | k+1 |
| `mos_ss`/27 C/3.3 V | k+2 | k+2 | k+2 | k+2 |
| `mos_ff`/27 C/3.3 V | k+1 | k+1 | k+1 | k+1 |
| `mos_sf`/27 C/3.3 V | k+1 | k+1 | k+1 | k+1 |
| `mos_fs`/27 C/3.3 V | k+1 | k+1 | k+1 | k+1 |
| `mos_tt`/-40 C/3.3 V | k+1 | k+1 | k+1 | k+1 |
| `mos_tt`/125 C/3.3 V | k+2 | k+2 | k+2 | k+2 |
| `mos_tt`/27 C/2.97 V | k+1 | k+2 | k+1 | k+2 |
| `mos_tt`/27 C/3.63 V | k+1 | k+1 | k+1 | k+1 |

### Fleet capacity in this pass

Every submit carried `--wait-for-capacity 600` through `submit_until_launched.sh`, five requests at
once from 12:08Z (the four coarse corners; the `dynamic_tg_sized` `detail` from 12:23Z). At 12:07Z the
fleet reported 80 vCPU in use and 224 vCPU reserved against the 224 budget, 7 launch reservations, the
oldest 34 h old; every launch in the first 600 s window of each request was refused
`batch_no_capacity`. Admissions came in a release around 12:29Z: `tt2v97` at 12:29:39Z on its second
window, `dynamic_tg_sized` at 12:31:01Z on its first, `tt27c` at 12:49:06Z on its fourth, `fs27c` at
13:02:36Z on its fifth and last. `ss27c` was refused through all five of its windows (12:08Z to
12:58Z, 21 launch refusals); resubmitted at 13:08Z, it launched at 13:17:24Z on its first. No grid was
run locally.

## What this record does not contain

- The 16-frequency brackets of `dynamic_tg`, `tspc`, `dynamic_tg_xd2`, `tspc_xd2` and the pre-DR-019
  `committed` baseline at the nine corners (RECORD-004 and RECORD-005 screen those designs at the two
  band ends only; this record adds `dynamic_tg_sized`'s endpoints). Those brackets stay open on #514.
  None of those designs is the landed chain, and each already has a measured N=127 failure at 1562 MHz
  at 8 of 9 corners, so its bracket is interior to the grid where those corners are concerned.
- Any extracted, layout, LVS or ERC evidence of the landed chain: #735.
- A ruling on the retimed `FB` capture edge: DR-012's RECORD-003 question is unchanged.

## Provenance

- **PDK**: PDK ihp-sg13cmos5l revision 607e18d4bd9214a52575c194b4181ef449f9252f — the closure every
  record of this bench cites, staged byte-exact beside the decks (per-file sha256 in the rendered
  `staged_pdk.sha256.csv`, names, source paths and hashes identical to RECORD-001's
  `testbench/maxfreq/staged_pdk.sha256.csv` and RECORD-007's
  `testbench/frontends/tspc_mstg_xd2/staged_pdk.sha256.csv`; closure into PDK ihp-sg13g2 revision
  5cccb161f7492697cfa52eb14dc03beb00bdca9e). That is the former `ihp-sg13cmos5l` pin, marked for this
  record by its `old-revision` addendum (`ADDENDUM-008`). The worker's `/opt/pdk` is the `f7bca326`
  install; the decks read the staged files, not it. Reruns on `f7bca326` are #250.
- **DUTs**: `netlist-snapshots/divider_chain_tspc_mstg_xd2.spice`, staged as `decks/divider_chain.spice`
  (sha256 `20cdd1b3a0dcabe2…`); `netlist-snapshots/divider_chain_dynamic_tg_sized.spice` (sha256
  `e3c8e2fd01723855…`), staged the same way for the `detail` request. Each scratch directory's
  `staged_dut.sha256` names its snapshot.
- **Tools**: ngspice-47 on the worker (banner in each report's `worker_environment`); runner klt
  0.10.0; client klt `0.10.13.dev160+g4218af15a28a`. Workers: spot, us-east-1, `m6i.4xlarge`,
  eight units at a time.
- **Batch route**: `coarse_tt27c` job `klt-sim-36559e151c8f` (launched 12:49:06Z, 790 s),
  `coarse_tt2v97` job `klt-sim-73f80976b723` (12:29:39Z, 803 s), `coarse_fs27c` job
  `klt-sim-f93ac158fe55` (13:02:36Z, 846 s), `coarse_ss27c` job `klt-sim-5ff0f5d2d4fb` (13:17:24Z,
  785 s), `dynamic_tg_sized` `detail` job `klt-sim-46799962df8a` (12:31:01Z, 1288 s). Receipts are in
  `run-<request>/submit.json` and `batch-receipt.json`; `coarse_<corner>.report.json` and
  `detail.report.json` name the job in `environment.remote`.
- **Scoring**: `testbench/collect_maxfreq.py --phase coarse` into `testbench/frontends/tspc_mstg_xd2/corners/`
  for each coarse corner (the same directory as RECORD-007's rows), then `--merge` for
  `max-freq-by-corner.csv` and `brackets.json`; `--phase detail` into
  `testbench/frontends/dynamic_tg_sized/corners/`.
