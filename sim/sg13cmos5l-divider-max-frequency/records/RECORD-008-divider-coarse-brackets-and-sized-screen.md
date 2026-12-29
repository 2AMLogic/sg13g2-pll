# RECORD-008: Four additional tspc_mstg_xd2 coarse runs and the dynamic_tg_sized endpoint screen

Issue #514. Part of #16 (row 3 context). Bench: `sim/sg13cmos5l-divider-max-frequency/`. Continues
RECORD-007 (the all-code sweep and five of the nine coarse brackets of the landed design) and
RECORD-004 (the endpoint screen of the XD0 structural candidates). Decision records: DR-019 (the
landing), DR-012.

## What this record claims

1. **The four coarse corners left unmeasured in RECORD-007 now have observations.** At `mos_tt`/27 C/3.3 V,
   `mos_ss`/27 C/3.3 V, `mos_fs`/27 C/3.3 V and `mos_tt`/27 C/2.97 V, `tspc_mstg_xd2` divides exactly
   for N=64 and N=127 at every one of the 16 swept frequencies (640 to 1536 MHz in 64 MHz steps, then
   1562 MHz), five scored FB periods each. 128 of 128 requested units exact, 0 miscounting.
2. **With RECORD-007's five corners, the combined replay gives 288 of 288 exact observations.**
   All 18 corner/code cells are one-sided at the band top in the replay. RECORD-007
   reported its five corners against the model and OSDI manifest staged on the submit
   host. The archived reports lack worker-side hashes for all nine coarse jobs, so
   attribution of the bound to the historical PDK remains provisional at every corner.
3. **The `dynamic_tg_sized` endpoint screen (36 units) closes the candidate set RECORD-004 opened.**
   With DR-018's 1.25x widths on the AOI31 swallow gate, the design is exact at
   640 MHz for both codes at all 9 corners and at 1562 MHz for N=64 at all 9 corners, and miscounts for
   N=127 at 1562 MHz at 8 of 9 corners, exact only at `mos_tt`/-40 C, exactly as the unit-width
   `dynamic_tg` does. Two of the eight miscounts move (126 to 125 at `mos_ss`, 128 to 125 at 125 C); none
   closes. The per-stage counts show a missed swallow at XD1 in every 125-count period
   and a double swallow at XD0 in every 128-count period. The worker-side model and
   OSDI hashes for the endpoint screen are also unavailable.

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

### Model staging and executed-input evidence

On the submit host, the eleven model and OSDI files were staged from a scratch
`ihp-sg13cmos5l` tree whose `libs.tech/ngspice/{models,osdi}/` entries link to the
corresponding files in the sibling `ihp-sg13g2` installation at
`/home/ubuntu/share/pdk/ihp-sg13g2` (`v0.3.0`). The rendered
`staged_pdk.sha256.csv` matches all eleven file hashes and source paths in the
RECORD-007 and RECORD-001 manifests. This verifies the intended historical closure
at submission.

The four new coarse reports and the endpoint report each give
`models_lib_comparison.reason = runner_hash_unavailable`. All 164 units have
null `include_sha256`, including `n127_mos_tt_27c_2v97_f0640`. The available deck
hashes identify the top-level decks. The worker environment identifies an
installed `f7bca326` tree at `/opt/pdk`, while the archived reports leave the model
and OSDI bytes actually read by each deck unresolved. The 128 coarse and 36 endpoint
observations are archived with that qualification.

The five successful RECORD-007 coarse reports carry the same
`runner_hash_unavailable` reason, with null `include_sha256` for all 160 units.
RECORD-007 documents their eleven-file submit-host manifest. Worker-side model and
OSDI evidence is still needed for those five jobs as well as the four new coarse jobs.

### The requests

`coarse_<corner>.request.json` for `tt27c`, `ss27c`, `fs27c` and `tt2v97` are RECORD-007's committed
per-corner splits of the `coarse` grid (32 units each, both codes x 16 frequencies of one corner),
copied unchanged into the rendered scratch directory beside the decks. Each
receipt's `request_sha256` matches the canonical request digest computed by
KLT's `sim_batch_shards.request_sha256` (also for `detail` below).
`tt27c` has the same canonical digest (`edc52fcd…`) as RECORD-007's Spot-interrupted
launch `klt-sim-47a1f0ec9e1f`. Its 32 `engine-error` rows remain in RECORD-007.
The retry contributes measured rows to the RECORD-008 replay.

`detail.request.json` for `dynamic_tg_sized` is RECORD-004's committed request (36 units, 640 and
1562 MHz, both codes, nine corners), likewise copied beside its rendered decks.

Scoring follows RECORD-001. Each replayed coarse cell is one-sided, so the coarse
observations provide no first failure for `refine` or `firstfail`. The
[RECORD-008 offline replay](../testbench/frontends/README.md#replay-record-008-offline)
recounts the new coarse and endpoint edges and rebuilds the combined coarse brackets
using the preserved RECORD-007 rows.

## Results

### tspc_mstg_xd2 per-corner brackets, N=64 and N=127

`testbench/frontends/tspc_mstg_xd2/record-008/corners/` holds `maxfreq-coarse.csv` and
`max-freq-by-corner.csv`, with `collect_maxfreq.py --merge` applied to the recovered
coarse observations. Every cell reads `exact at every swept frequency (up to 1562 MHz)`.
Historical PDK attribution is provisional for every job in the table.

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

In RECORD-001, the committed chain's last exact frequency for N=64 was 880 to 1312 MHz
across the star. For N=127 it was 656 to 880 MHz at eight corners, with no exact
point at `mos_tt`/125 C. The landed chain's observed schematic-level result across
the nine corners is one-sided at 1562 MHz for both codes. Attribution of that
bound to a common PDK closure requires worker-side evidence from all nine jobs.

### dynamic_tg_sized endpoint screen

Each cell is `exact` (every scored FB period counts N) or the miscount with the per-stage counts
`ck/ck1` of every scored period. `testbench/frontends/dynamic_tg_sized/corners/maxfreq-detail.csv`,
`edges_*.json` and the 1562 MHz `waves-*.csv.gz` beside it. All 36 units passed as simulations
(ngspice-47 exit 0), 112 to 527 s each, in job `klt-sim-46799962df8a` on one
`m6i.4xlarge`, 1288 s. Its model and OSDI closure is unverified on the worker.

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
to 125 and 125 C from 128 to 125. `mos_ff` and 3.63 V stay at 128, the other four at 125.
At 125, the counts from CK through `ck5` are 125/62/31/15/7/3. At 128, they are
128/63/31/15/7/3. Applying `swallow_evidence.py` to each scored period gives
XD0..XD4 = `[1,0,1,1,1]` for all 30 periods at 125 (XD1 misses a swallow) and
`[2,1,1,1,1]` for all 10 periods at 128 (XD0 swallows twice). As RECORD-005
explains, `ck1=62` in the shorter FB period is consistent with a single XD0
swallow (`125 - 2*62 = 1`).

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

At 640 MHz the sized design draws 26.32 to 31.70 % less than the committed chain across
the 18 matched corner/code pairs, using the unrounded values in the archived edges.
At 1562 MHz the N=127 current is measured while the design divides by 125 or 128
at eight corners and by 127 at `mos_tt`/-40 C.

Retimed `FB` capture edge at 1562 MHz, `analyze_waves.py` on each band-top unit's wave dump, settled
edges only (the first four of each polarity dropped, as in RECORD-004); `rise`/`fall` is the capture
edge of the settled DIVOUT rising and falling edges. At `mos_tt`/27 C/2.97 V and
N=64, the falling edge moves from k+1 in RECORD-004's unit-width `dynamic_tg` to
k+2 with sizing. The other capture entries agree with that table.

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
  The archived N=127 screens at 1562 MHz record miscounts at eight of nine corners
  for each of `dynamic_tg` and `tspc`, one of nine for `dynamic_tg_xd2`, three of nine
  for `tspc_xd2`, and nine of nine for `committed`. At each failing corner the endpoint
  evidence supplies an upper failure observation for a future sweep.
- Any extracted, layout, LVS or ERC evidence of the landed chain: #735.
- A ruling on the retimed `FB` capture edge: DR-012's RECORD-003 question is unchanged.

## Provenance

- **PDK**: PDK ihp-sg13cmos5l revision 607e18d4bd9214a52575c194b4181ef449f9252f is the intended
  closure staged beside the decks on the submit host (per-file sha256 in the rendered
  `staged_pdk.sha256.csv`, names, source paths and hashes identical to RECORD-001's
  `testbench/maxfreq/staged_pdk.sha256.csv` and RECORD-007's
  `testbench/frontends/tspc_mstg_xd2/staged_pdk.sha256.csv`; closure into PDK ihp-sg13g2 revision
  5cccb161f7492697cfa52eb14dc03beb00bdca9e). That is the former `ihp-sg13cmos5l` pin, marked for this
  record by its `old-revision` addendum (`ADDENDUM-008`). The executed closure remains
  unverified for the nine coarse jobs and the sized endpoint job. Reruns on
  `f7bca326` are tracked in #250.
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
  `run-<request>/submit.json` and `batch-receipt.json` under
  `testbench/frontends/tspc_mstg_xd2/record-008/` for the four coarse jobs and
  `testbench/frontends/dynamic_tg_sized/` for the endpoint job. The adjacent
  `coarse_<corner>.report.json` and `detail.report.json` name the job in `environment.remote`.
- **Scoring**: `collect_maxfreq.py --phase coarse` for each coarse job and
  `--phase detail` for the endpoint job. RECORD-008's coarse replay overlays
  the new observations on RECORD-007's published rows and runs `--merge` to
  produce `max-freq-by-corner.csv` and `brackets.json`. The archived input files
  for the earlier record remain in their original locations.
