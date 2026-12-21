# RECORD-008: DR-010 tracking dump buffer across PVT and supply on the batch fleet, pinned model closure — 48 units; the 80 uA idle offset fails its 100 mV bound at two hot corners, everything else passes

- **Slug**: `sg13cmos5l-cp-icp-trim`
- **Issue**: #517 (T1 item 8). Append-only: RECORD-001..007, the four
  committed `otabuf_*.request.json` files, their circuit bodies, the
  `netlist-snapshots/` and every earlier `reports/` and `corners/` file are
  byte-identical to the implementation base `c190d3af` (= `origin/main` at
  build time). This record adds: the `.pinned` request files, their
  generator, the collector, five reports under `../reports/`, the
  `../reports/otabuf-pinned-batch-receipts/` directory and the new tag
  directory `../corners/otabuf-pvt/`.
- **DUT**: `../netlist-snapshots/cp_otabuf.spice` (sha256
  `c8a55d8d2234c4686f85054830d92eb4b41a256bfaeb44e039b1089033294452`), the
  frozen DR-010 `cp` RECORD-005 measured, unchanged. It differs from today's
  `design/sg13cmos5l/netlist/cp.spice` only by its 11-line provenance header,
  so these grids measure the current `cp`. Every report's
  `environment.netlist_closure` carries that same hash, and the runner's own
  closure (`remote.runner_netlist_closure`) repeats it: the DUT that ran is
  the frozen one.
- **Decks**: RECORD-005's three circuit bodies, byte-identical
  (`tb_cp_otabuf_dc.sp` sha256 `7d524861…ddfb`, `tb_cp_otabuf_cin.sp`
  `90f9f37e…dc86`, `tb_cp_otabuf_loopgain.sp` `1ee9fd40…9bcf`), with the same
  analyses, expressions and limits RECORD-005's generator defines.
- **Corner coverage**: 5 MOS corners (`mos_tt/ss/ff/sf/fs`) x {-40, 27, 125} C
  at 3.3 V for the DC tracking / trim grid (15 units) and for both AC grids
  (15 + 15 units), plus `mos_tt` / 27 C at VDD 3.0 and 3.6 V for the DC grid
  (2 units), plus one fleet probe unit at `mos_tt` / 27 C / 3.3 V: **48
  units, every one run and graded, none dropped, none errored, none
  inconclusive**. The resistor and MOM-cap axes do not apply (all-MOS DUT, as
  RECORD-005 states); the supply axis is applied to the DC grid only, which is
  the committed `otabuf_supply.request.json`'s own scope.

## What was run

| Request (`../testbench/`, all new) | Units | Backend | Batch job | Result | Report (`../reports/`) |
|---|---|---|---|---|---|
| `otabuf_probe.pinned.request.json` (DC, `mos_tt`/27 C/3.3 V) | 1 | batch fleet, pinned closure | `klt-sim-2fd50288bf39` | pass | `sim.otabuf_probe.pinned-batch.json` |
| `otabuf_pvt.pinned.request.json` (DC tracking + trim table, 5 MOS x 3 T) | 15 | batch fleet, pinned closure | `klt-sim-00952781bc54` | **13 pass, 2 fail** (`ofs_off_max_mv_80`) | `sim.otabuf_pvt.pinned-batch.json` |
| `otabuf_supply.pinned.request.json` (DC, `mos_tt`/27 C x VDD 3.0/3.6) | 2 | batch fleet, pinned closure | `klt-sim-645f40d42dcc` | pass | `sim.otabuf_supply.pinned-batch.json` |
| `otabuf_cin_pvt.pinned.request.json` (AC buffer loading, 5 MOS x 3 T) | 15 | batch fleet, pinned closure | `klt-sim-90e3d9001701` | pass (210 of 210 points) | `sim.otabuf_cin_pvt.pinned-batch.json` |
| `otabuf_lg_pvt.pinned.request.json` (AC buffer loop gain / PM, 5 MOS x 3 T) | 15 | batch fleet, pinned closure | `klt-sim-ca2ed60dcd15` | pass (75 of 75 points) | `sim.otabuf_lg_pvt.pinned-batch.json` |

These are the four grids RECORD-005 committed and could not run, plus one
corner of the first as the probe the host rules ask for. **No grid was run
locally** and no `ngspice` was started on the build host. Every job launched
on its first attempt: `capacity_wait` records `requested_s` 600 (the
`--wait-for-capacity 600` flag, which overrides the requests' own
`capacity_wait_s: 900`), `waited_s` 0.0, `attempts` 0 — no `batch_no_capacity`,
no runner skew, nothing retried, nothing resubmitted.

## Why the requests were re-issued as `.pinned` files, and how

The four committed requests name absolute model and OSDI paths under
`/home/ubuntu/share/pdk/ihp-sg13cmos5l`. On the host that wrote them
(RECORD-005) that directory was the git checkout at the `ihp-sg13cmos5l` pin.
On the build host of this record (loom-crew-6) it is the newer
artifact-broker install (`libs.tech` only, no git metadata; its
`.pdk-store.json` records `f7bca32694fe3d58be0cc7d9df4b9f5db7161a14`), and
`options.stage_model_inputs` ships whatever bytes are at those paths. Measured
on that host, the two installs differ in **four of the eight HV-MOS model
libraries** this DUT's closure reads (`sg13g2_moshv_mod.lib`,
`sg13g2_moshv_mod_mismatch.lib`, `sg13g2_svaricaphv_mod.lib`,
`sg13g2_svaricaphv_mod_mismatch.lib`) and in all three OSDI objects. Running
the committed requests there would have staged the newer bytes, and the
record could not have cited the pin.

`../testbench/gen_otabuf_pvt_pinned.py` (stdlib only) therefore copies each
committed request and changes exactly two fields, `models.lib` and
`options.osdi_preload`, to point at the `ihp-sg13g2` tree that holds the
pinned bytes; it asserts every other field equal to the committed request
before writing. At the `ihp-sg13cmos5l` pin every file of this closure — the
eight model libraries and the OSDI paths — is a symlink
(`../../../../ihp-sg13g2/libs.tech/ngspice/{models,osdi}/<name>`), so the
pinned bytes *are* that sibling tree's bytes; this was read off the split
repository's tree at the pin commit (see below), not assumed. The generator
refuses to emit anything unless every file it will stage hashes to the value
the two committed pinned-closure manifests record
(`../../sg13cmos5l-vco-kvco-table/corners/staged_pdk_rerun318.sha256.csv` and
`../../sg13cmos5l-closed-loop-real-divider/testbench/pvt/pinned-closure.csv`,
both produced from git-verified checkouts). Pointed at the newer
`ihp-sg13cmos5l` install it aborts naming the seven files that differ; the
11 verified rows are written to `../testbench/pinned-closure.csv`.

## PDK revisions

- **PDK `ihp-sg13cmos5l` revision `607e18d4bd9214a52575c194b4181ef449f9252f`**
  — `sim/README.md`'s pin for this bench's tree. The commit is in the split
  `IHP-GmbH/ihp-sg13cmos5l` repository (commit date 2026-08-25, "Merge pull
  request #98"); it is not reachable from `IHP-GmbH/IHP-Open-PDK` (a fetch by
  hash is refused as "not our ref"). `git ls-tree` at that commit shows every
  file of this bench's closure as mode `120000` pointing into the sibling
  `ihp-sg13g2` tree, so this bench's model content at the pin is entirely the
  next bullet's.
- **PDK `ihp-sg13g2` revision `5cccb161f7492697cfa52eb14dc03beb00bdca9e`** —
  `sim/README.md`'s pin for the sibling tree, = upstream tag `v0.3.0`. The
  bytes that ran were read from the host's release install
  (`/home/ubuntu/share/pdk/ihp-sg13g2`, `.fetched-version` `0.3.0`). Its pin
  identity was re-established on the build host by the method `sim/README.md`
  § "Cold start" describes: a user-space sparse clone of `IHP-Open-PDK` at
  tag `v0.3.0` (`git rev-parse HEAD` = the pin above, under a scratch
  directory, nothing host-wide touched) and `diff -rq` of its
  `ihp-sg13g2/libs.tech/ngspice/models` against the installed tree: **0
  differing files**.
- **What is *not* established by a commit**: the three OSDI binaries are
  host-local build products of that tree's Verilog-A, which neither commit
  tracks. They are identified by sha256 only, and those are the bytes that
  ran: `psp103` `2e4299c4683997e26469410dc1ab36b02ced924b1ac0972d6c4eae360e1fc796`,
  `psp103_nqs` `839b164483205601c09032951f6c41d3580f15e506dc40a7202950d3afbdfc7d`,
  `mosvar` `25e64a374ab523dbfeb7ffed75dcb8b086ee10f06120a9074bd68b92d7b0fb41` —
  the same three hashes RECORD-005's own nominal report records in
  `environment.osdi_preload`, and whose `models_lib_sha256`
  (`5a1f862d…9341a`, `cornerMOShv.lib`) is also the pinned-closure value every
  `.pinned` report repeats.

**Evidence that the models resolved from the pinned closure, per report**
(`../corners/otabuf-pvt/staged-pdk-check.json`, written by the collector,
which exits non-zero on any miss): in all five reports every one of the 11
`environment.staged_model_inputs[]` entries has a `source_sha256` equal to
the pinned-closure value (0 missing, 0 extra, 0 mismatch), and the runner's
own list, `remote.runner_model_inputs[]`, is compared whole against the staged
one: the same 11 names on both sides (0 on the runner only, 0 staged but
absent from the runner, 0 repeated) and every hash equal to the staged
`sha256` klt reported (0 differ) — what the worker read is exactly what was
staged, with nothing beside it. klt rewrote three libraries on staging
(`include-path-rewrite`, the
`.include` lines only: `cornerMOShv.lib`, `sg13g2_moshv_mod.lib`,
`sg13g2_moshv_mod_mismatch.lib`); the rewrite is klt's own and is recorded per
file. `remote.worker_environment.pdk.models_staged` is `true` and
`models_lib_comparison` is `not_comparable` / `models_staged`: the fleet
image's own PDK tree contributed no model byte.

## Tools, host and fleet jobs

- **Engine**: `ngspice-47` on the fleet worker (`/usr/local/bin/ngspice`, KLU
  build, banner creation date 2026-12-07, binary sha256 `b53a1e33…c9e`),
  reported as `engine_version` "47", `engine_host: worker`. RECORD-005 ran
  `ngspice-46` locally; no identity between the two binaries is claimed, and
  none is needed — the probe below reproduces RECORD-005's nominal to the last
  digit across the two.
- **klt**: client `0.10.10.dev224+g6ef075de1b30`, fleet runner `0.10.0`,
  `runner_compatibility: match`, `runner_request_features.status:
  supported` (required: `measurements[].expr`, `options.ngspice_init`,
  `options.osdi_preload`, `options.stage_model_inputs`; missing: none). The
  three upstream blockers RECORD-005 named (klayout-tools#2727, #2851, #2901)
  did not recur.
- **Jobs**: all five spot instances in `us-east-1`, `aws-batch-fleet`,
  concurrency 1 on 8 physical cores, `runner_netlist_closure` verified by the
  worker. Probe `c6i.4xlarge`, 49 s; DC PVT `c6i.4xlarge`, 22 s; supply
  `m7i.4xlarge`, 13 s; loading `m7i.4xlarge`, 15 s; loop gain `m7i.4xlarge`,
  11 s. Per-unit wall time 3.9–5.8 s (DC), 2.0–2.7 s (loading), 0.38–0.54 s
  (loop gain). The DC PVT job's fleet state is `failed` because `klt sim`
  exited 3 (a measurement failed its limit); the report's own
  `remote.exit_reason` says so: "not a runner crash and not the whole-job
  ceiling". Submitted from `loom-crew-6`; ids, instances and timestamps are
  tabulated in `../corners/otabuf-pvt/batch-jobs.csv` and the per-job
  receipts are committed verbatim under
  `../reports/otabuf-pinned-batch-receipts/`.
- **Disclosed warning, not a failure**: `klt sim` warned that the 15-unit
  jobs' conservative serial bound (900 s x 15 + 120 s = 13620 s) exceeds the
  fleet's 3600 s whole-job ceiling (`job_ceiling.check: warn`). The bound is a
  worst case, not a runtime estimate; the jobs finished in 11–22 s and no unit
  approached its 900 s `timeout_s`. The jobs were kept at the committed
  requests' shape (one job per grid) rather than split.

## Command

From `sim/sg13cmos5l-cp-icp-trim` (`RUN` is a scratch directory, not
committed; `KLT_SIM_BACKEND=batch` is exported by the host daemon):

```
python3 -I testbench/gen_otabuf_pvt_pinned.py \
    --pinned-pdk /home/ubuntu/share/pdk/ihp-sg13g2
klt sim testbench/otabuf_probe.pinned.request.json --backend batch \
    --wait-for-capacity 600 --portable-paths -o RUN/probe/out \
    --format json --report-out RUN/probe/report.json
klt sim --batch-set testbench/otabuf_pvt.pinned.request.json \
    testbench/otabuf_supply.pinned.request.json \
    testbench/otabuf_cin_pvt.pinned.request.json \
    testbench/otabuf_lg_pvt.pinned.request.json \
    --wait-for-capacity 600 --capacity-retries 3 --portable-paths \
    -o RUN/grids --format json --report-out RUN/grids.report.json
python3 -I testbench/collect_otabuf_pvt.py \
    --pinned-closure testbench/pinned-closure.csv --out-dir corners/otabuf-pvt \
    probe=reports/sim.otabuf_probe.pinned-batch.json \
    dc_pvt=reports/sim.otabuf_pvt.pinned-batch.json \
    supply=reports/sim.otabuf_supply.pinned-batch.json \
    cin_pvt=reports/sim.otabuf_cin_pvt.pinned-batch.json \
    lg_pvt=reports/sim.otabuf_lg_pvt.pinned-batch.json
```

The five committed reports are the `--report-out` files byte-identical
(`--portable-paths` omits the client binary path, so they carry no host
path). sha256: probe `a517d9ffdda219d44fd7db38572a7aabd890b3785fd4189bc1d5b92022c3c692`,
DC PVT `ee364c2c239fc8b6b8e3b53294cae1eeabed08dbadf0b29222c99512a42c9e3c`,
supply `6ca1332c7574833249a94a6402b932a3680c0edbb9adf059ba2c15f8ae33a528`,
loading `d6c7956e5da93b00f325cf350108f6927bf832656c1fddf4ace42674275fd978`,
loop gain `6968866d6a95c61e9dcc42b892163c731efd1e463fdaa1e5b6af10c4bd5d54ff`.
Request sha256: DC PVT `6a331dd47f83bc9b189c52f3011ca9109d7c58299137b9e554778c8415ffd899`,
supply `c868b1f2ab5351ae8782ecb58ae2f9c2646097f1f420aef87fce1b9c23f86835`,
loading `441a676c29a4f64c363d6b12f67fccb53d48ab7986c73013965aa49c663a561d`,
loop gain `01eb68bcdce7b75fd9c7192342444b4f15ec16789ff7c8f032512574b85d36e5`,
probe `fb83d6437b136b9e615ae2b6648f8bed6405ef9a1f0270c8011f7d5904f10080`.

### Same bench: how the `.pinned` requests differ from the committed ones, exhaustively

`diff otabuf_X.request.json otabuf_X.pinned.request.json` replaces four lines
with four for each of the four grids: the one `models.lib` path and the three
`options.osdi_preload` paths, `ihp-sg13cmos5l` → `ihp-sg13g2` under the same
`/home/ubuntu/share/pdk` root. Nothing else: same `netlist`, `analysis`, all
45 / 14 / 15 `measurements` with their expressions and limits, same
`options` (`stage_model_inputs`, `ngspice_init`, `timeout_s` 900), same
`corners`, same `batch` block. The probe is the DC PVT request with
`corners` cut to `mos_tt` / 27 C. The generator asserts this equality on
every run (`collect_otabuf_pvt.py` is independent of it).

## Limits (unchanged from RECORD-005 / DR-010; graded by `klt sim`)

| Quantity | Bound | Graded |
|---|---|---|
| idle max \|VDUMP - VOUT\|, `VOUT` 0.30–2.70 V, each of the six trim codes | **<= 100 mV** | 6 per DC unit: 17 units x 6 = 102 checks |
| buffer-added VOUT capacitance, 14 `VOUT` points | **<= 16.9 fF** | 14 per loading unit: 15 x 14 = 210 checks |
| buffer loop PM, 5 `VOUT` points | **>= 45 deg** (0.785398 rad) | 5 per loop-gain unit: 15 x 5 = 75 checks |

Report-only (no limits, as in RECORD-005): the 0.30–2.90 V diagnostic offset,
the one-sided (acquisition) offsets, supply current, the whole trim table and
up/dn mismatch. No limit was changed; the committed requests are untouched.

## Probe: the fleet run reproduces RECORD-005's nominal exactly

Job `klt-sim-2fd50288bf39` (`mos_tt`/27 C/3.3 V) returns **45 of 45
measurements identical to the last digit** of RECORD-005's local
`sim.otabuf_nominal.json` (`../corners/otabuf-pvt/nominal-crosscheck.json`),
across the engine change 46 → 47 and the host change. The same holds inside
the grids: the DC grid's `mos_tt`/27 C unit is 45/45 identical to
`sim.otabuf_nominal.json`, the loading grid's to `sim.otabuf_cin_nominal.json`
(14/14) and the loop-gain grid's to `sim.otabuf_lg_nominal.json` (15/15). So
the pinned closure is the one RECORD-005 ran against, and the PVT numbers
below extend that record rather than re-basing it.

## Results

Every value is in `../corners/otabuf-pvt/units.csv` (1245 rows: one per
unit x measurement, with corner identity); min, max and the **binding** value
(the one closest to its limit, or the largest magnitude where there is no
limit) with its corner, per grid x measurement, are in
`../corners/otabuf-pvt/extrema.csv`. The collector cross-checks its own
binding value and corner against `klt`'s per-measurement `worst_case` for
every limited measurement (all agree).

Before any total is published the collector reconciles each report with the
`.pinned` request that defines its grid
(`../corners/otabuf-pvt/grid-reconciliation.json`) and exits non-zero on any
difference: the units the request's corner axes define against the units the
report carries, every declared measurement against every unit's rows, and the
report header's unit totals against the rows counted. All five reports
reconcile: 48 of 48 units (1 + 15 + 2 + 15 + 15; 0 missing, 0 duplicated,
0 unexpected), 1245 of 1245 measurement rows (45 + 675 + 90 + 210 + 225), and
header totals equal to the rows counted in every grid (DC PVT: 13 pass,
2 fail, 0 errored, 0 inconclusive).

### Tracking: max |VDUMP - VOUT| idle over VOUT 0.30–2.70 V (mV), per trim code

| `mos` / T (3.3 V) | 2.5 uA | 5 uA | 10 uA | 20 uA | 40 uA | 80 uA | signed @2.40 V, 10 uA | Idd @2.40 V, 10 uA |
|---|---|---|---|---|---|---|---|---|
| `mos_tt/-40C` | 13.51 | 14.22 | 14.48 | 19.17 | 31.50 | 55.38 | -14.48 | 60.78 |
| `mos_tt/27C` | 13.62 | 14.50 | 14.92 | 21.23 | 37.76 | 70.21 | -14.87 | 61.56 |
| `mos_tt/125C` | 14.41 | 15.38 | 16.04 | 26.55 | 50.92 | 97.57 | -15.23 | 61.85 |
| `mos_ss/-40C` | 12.71 | 13.31 | 13.61 | 20.72 | 33.71 | 59.06 | -12.82 | 56.82 |
| `mos_ss/27C` | 12.88 | 13.61 | 13.95 | 22.89 | 40.28 | 74.58 | -13.88 | 59.05 |
| `mos_ss/125C` | 13.69 | 14.51 | 15.36 | 28.50 | 54.09 | **103.12** | -14.89 | 61.01 |
| `mos_ff/-40C` | 14.26 | 15.10 | 15.53 | 17.57 | 29.23 | 51.68 | -15.20 | 62.74 |
| `mos_ff/27C` | 14.34 | 15.36 | 15.97 | 19.49 | 35.16 | 65.79 | -15.24 | 62.54 |
| `mos_ff/125C` | 15.13 | 16.26 | 17.02 | 24.48 | 47.57 | 91.81 | -15.41 | 62.23 |
| `mos_sf/-40C` | 13.54 | 14.24 | 14.45 | 20.14 | 32.96 | 57.63 | -14.45 | 61.83 |
| `mos_sf/27C` | 13.69 | 14.51 | 15.00 | 22.44 | 39.59 | 73.00 | -14.64 | 62.00 |
| `mos_sf/125C` | 14.52 | 15.44 | 16.13 | 28.30 | 53.60 | **101.35** | -14.89 | 61.92 |
| `mos_fs/-40C` | 13.36 | 14.11 | 14.47 | 18.34 | 30.30 | 53.52 | -14.22 | 59.18 |
| `mos_fs/27C` | 13.46 | 14.39 | 14.92 | 20.22 | 36.26 | 67.86 | -14.92 | 60.71 |
| `mos_fs/125C` | 14.23 | 15.30 | 15.93 | 25.14 | 48.71 | 94.30 | -15.54 | 61.67 |

Binding corner per code (max over the 15 corners): 2.5 uA **15.13 mV**
(`mos_ff`/125 C), 5 uA **16.26 mV** (`mos_ff`/125 C), 10 uA **17.02 mV**
(`mos_ff`/125 C), 20 uA **28.50 mV** (`mos_ss`/125 C), 40 uA **54.09 mV**
(`mos_ss`/125 C), 80 uA **103.12 mV (`mos_ss`/125 C, FAILS)**. The lowest
value at any code is 12.71 mV (`mos_ss`/-40 C, 2.5 uA).

- **The 2.5, 5, 10, 20 and 40 uA codes pass the 100 mV bound at all 15
  corners** — 75 of 75 checks — with a worst margin of 45.9 mV (40 uA,
  `mos_ss`/125 C). At the 10 uA code the closed-loop records operate
  (RECORD-003 of `sg13cmos5l-closed-loop-real-divider` draws `i_cp` ≈ 61.6 uA,
  this record's 10 uA supply current) the offset is **13.6–17.0 mV** over the
  whole grid.
- **The 80 uA code fails at two corners**: `mos_ss`/125 C at **103.12 mV**
  (+3.1 % over the bound) and `mos_sf`/125 C at **101.35 mV** (+1.4 %).
  `mos_tt`/125 C passes by 2.43 mV (97.57 mV); the fast-NMOS corners
  (`mos_ff`, `mos_fs`) stay at 91.8–94.3 mV at 125 C. 13 of 15 checks pass at
  this code, 100 of 102 over the family.
- **Trend**: the offset is negative (`VDUMP` below `VOUT`) and grows with the
  trim code, with temperature, and with slow NMOS — the same mechanism
  RECORD-005 named at nominal (the buffer tails mirror the trim-code
  reference, `MTN` 12u/1u = 1.5x the 8u/1u NMOS mirror device and `MTP`
  36u/1u = 1.5x the 24u/1u PMOS mirror device per DR-010, so the input pairs'
  overdrive and the 1:1 mirror loads' systematic Vds error both scale with
  the code), now measured across PVT instead of inferred.
- **Diagnostic window 0.30–2.90 V (no limit)**: identical to the graded
  window at every 3.3 V corner and code (the maximum lies inside 0.30–2.70 V
  everywhere); the 80 uA maximum is the same 103.12 mV at `mos_ss`/125 C.

**One-sided (acquisition) load, 10 uA code (report-only)**: with UP alone
asserted, max |VDUMP - VOUT| over 0.30–2.70 V is 135.8–182.5 mV (binding
`mos_ss`/125 C, 182.5 mV); with DN alone, 152.4–204.5 mV (binding
`mos_ss`/125 C, 204.5 mV). At 2.40 V the UP case is -81.2 to -112.9 mV and the
DN case +51.3 to +86.7 mV. Finite output impedance under a sustained load,
not a turn-on level, exactly as RECORD-005 reported at nominal (155.6 /
173.5 mV).

**Supply current (DR-010 condition 3, report-only)**: whole-`cp` idle current
at `VOUT` = 2.40 V, 10 uA code, is **56.82 uA** (`mos_ss`/-40 C) to **62.74
uA** (`mos_ff`/-40 C) across the grid; 47.94 uA at 3.0 V and 62.80 uA at
3.6 V.

### Supply endpoints (DC grid, `mos_tt` / 27 C)

| VDD | 2.5 uA | 10 uA | 40 uA | 80 uA | 80 uA over 0.30–2.90 V (no limit) | signed @2.40 V, 10 uA | Idd @2.40 V (uA) | mismatch @1.65 / @2.40 V, 10 uA | max abs mismatch 0.90–2.90 V, 10 uA | net both @2.70 V (nA) |
|---|---|---|---|---|---|---|---|---|---|---|
| 3.0 V | 11.52 | 12.51 | 37.79 | 74.43 | 173.6 | -6.41 | 47.94 | -0.172 / -0.302 % | 24.062 % | -91.11 |
| 3.3 V (the PVT grid's unit) | 13.62 | 14.92 | 37.76 | 70.21 | 70.2 | -14.87 | 61.56 | -0.170 / -0.298 % | 0.583 % | -39.14 |
| 3.6 V | 14.19 | 17.49 | 37.74 | 70.14 | 70.1 | -13.51 | 62.80 | -0.169 / -0.297 % | 0.500 % | -38.90 |

The graded tracking bound passes at both endpoints at every code (80 uA:
74.43 mV at 3.0 V, 70.14 mV at 3.6 V). Two report-only features of the 3.0 V
unit are disclosed rather than hidden: (a) the 0.30–2.90 V diagnostic offset
rises to 173.6 mV at 80 uA (102.9 mV at 40 uA) because `VOUT` = 2.9 V leaves
the buffer's PMOS tail 100 mV of headroom below a 3.0 V rail — the graded
window ends at 2.7 V for exactly this reason (the VCO's characterised
`VCTRL` range), and inside it the buffer tracks to 12.5 mV at the 10 uA code;
(b) the 10 uA code's worst |up/dn mismatch| over 0.90–2.90 V reads 24.06 % at
3.0 V against 0.50–0.58 % at 3.3 / 3.6 V, while at the 1.65 V and 2.40 V
readout points it is -0.172 % / -0.302 % — the same as at 3.3 V. The maximum
therefore lies near the top of the window, where the P leg's own compliance
under a 3.0 V rail runs out (the 0.25–3.10 V compliance DR-010 cites was
measured at 3.3 V); the raw sweep is not kept, so the exact `VOUT` of the
maximum is not read here. It is a `cp_leg_p` headroom figure, not a tracking
effect, and it carries no limit.

### Icp trim table and up/dn mismatch across PVT, 10 uA code

| `mos` / T (3.3 V) | I_up @1.65 V (uA) | I_dn @1.65 V (uA) | mismatch @1.65 V | @2.40 V | max abs mismatch 0.90–2.90 V | net both @2.70 V (nA) |
|---|---|---|---|---|---|---|
| `mos_tt/-40C` | 10.0004 | -10.0192 | -0.188 % | -0.340 % | 0.595 % | -45.05 |
| `mos_tt/27C` | 10.0005 | -10.0175 | -0.170 % | -0.298 % | 0.583 % | -39.14 |
| `mos_tt/125C` | 10.0009 | -10.0169 | -0.160 % | -0.260 % | 0.690 % | -33.27 |
| `mos_ss/-40C` | 10.0004 | -10.0174 | -0.170 % | -0.317 % | 0.538 % | -42.33 |
| `mos_ss/27C` | 10.0004 | -10.0159 | -0.154 % | -0.279 % | 0.551 % | -36.70 |
| `mos_ss/125C` | 10.0007 | -10.0150 | -0.143 % | -0.240 % | 0.695 % | -31.14 |
| `mos_ff/-40C` | 10.0005 | -10.0213 | -0.208 % | -0.364 % | 0.631 % | -47.96 |
| `mos_ff/27C` | 10.0005 | -10.0194 | -0.189 % | -0.321 % | 0.606 % | -41.77 |
| `mos_ff/125C` | 10.0011 | -10.0193 | -0.181 % | -0.285 % | 0.698 % | -35.91 |
| `mos_sf/-40C` | 10.0004 | -10.0183 | -0.178 % | -0.328 % | 0.569 % | -43.65 |
| `mos_sf/27C` | 10.0005 | -10.0167 | -0.162 % | -0.288 % | 0.557 % | -37.86 |
| `mos_sf/125C` | 10.0010 | -10.0159 | -0.149 % | -0.248 % | 0.664 % | -31.89 |
| `mos_fs/-40C` | 10.0004 | -10.0202 | -0.198 % | -0.352 % | 0.618 % | -46.54 |
| `mos_fs/27C` | 10.0004 | -10.0185 | -0.180 % | -0.310 % | 0.607 % | -40.52 |
| `mos_fs/125C` | 10.0008 | -10.0180 | -0.172 % | -0.274 % | 0.721 % | -34.82 |

Per code, the worst (most negative) mismatch over the 15 corners, with
RECORD-002's own code row for comparison (RECORD-002 measured the DR-006 `cp`
over 3.3 V plus a ±10 % supply sub-axis; this grid is 3.3 V only):

| Trim code | worst mismatch @1.65 V (corner) | worst @2.40 V (corner) | RECORD-002 code row |
|---|---|---|---|
| 2.5 uA | -0.384 % (`mos_ff/-40C`) | -0.676 % (`mos_ff/-40C`) | -0.384 ... -0.281 % |
| 5 uA | -0.284 % (`mos_ff/-40C`) | -0.500 % (`mos_ff/-40C`) | -0.284 ... -0.192 % |
| 10 uA | -0.208 % (`mos_ff/-40C`) | -0.364 % (`mos_ff/-40C`) | -0.170 / -0.298 % nominal; 0.720 % worst |
| 20 uA | -0.185 % (`mos_ff/125C`) | -0.261 % (`mos_ff/125C`) | -0.185 ... -0.113 % |
| 40 uA | -0.368 % (`mos_ff/125C`) | -0.540 % (`mos_fs/125C`) | -0.368 ... -0.084 % |
| 80 uA | -0.886 % (`mos_fs/125C`) | -1.714 % (`mos_fs/125C`) | -0.887 ... -0.081 % |

At the 10 uA code and `VOUT` = 1.65 V the two legs are not equally close to
10 uA: over the 15 corners the UP leg delivers 10.0004–10.0011 uA, +0.004 to
+0.011 % (largest at `mos_ff`/125 C), and the DN leg 10.0150–10.0213 uA in
magnitude, +0.150 to +0.213 % (largest at `mos_ff`/-40 C); the mismatch is
-0.143 to -0.208 % at 1.65 V and -0.240 to
-0.364 % at 2.40 V; the worst |mismatch| over 0.90–2.90 V is 0.538 %
(`mos_ss`/-40 C) to **0.721 % (`mos_fs`/125 C)** — RECORD-002's 0.720 % worst
over its full matrix, reproduced; the net `both` current at 2.70 V is -31.1 to
-48.0 nA against RECORD-002's -39.1 nA nominal. The per-code worst values at
3.3 V equal RECORD-002's code rows to the printed digit where the corner sets
overlap (the 0.001 % at 80 uA is RECORD-002's supply sub-axis, which this
grid does not carry). **The DR-010 buffer does not move the trim table**: no
measured `VOUT` current flows through it, as RECORD-005 argued at nominal and
this grid confirms at 15 corners and two supplies.

### Loading on the loop-filter node (DR-010 condition 2): buffer-added VOUT capacitance (fF) at 1 MHz, idle, 10 uA code

| `mos` / T (3.3 V) | 0.3 V | 0.5 | 0.7 | 0.9 | 1.1 | 1.3 | 1.5 | 1.7 | 1.9 | 2.1 | 2.3 | 2.5 | 2.7 | 2.9 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `mos_tt/-40C` | 5.04 | 4.76 | 7.03 | 5.92 | 4.13 | 3.91 | 3.83 | 3.78 | 3.74 | 3.72 | 3.96 | 9.73 | 9.88 | 8.60 |
| `mos_tt/27C` | 5.17 | 5.40 | 6.97 | 5.85 | 4.20 | 3.94 | 3.85 | 3.79 | 3.75 | 3.73 | 3.86 | 8.48 | 10.46 | 8.85 |
| `mos_tt/125C` | 5.51 | 6.56 | 6.84 | 5.73 | 4.32 | 4.00 | 3.89 | 3.83 | 3.78 | 3.75 | 3.79 | 6.07 | 9.94 | 10.15 |
| `mos_ss/-40C` | 4.96 | 4.66 | 6.61 | 6.29 | 4.27 | 3.87 | 3.78 | 3.72 | 3.68 | 3.67 | 5.22 | 10.37 | 8.99 | 8.48 |
| `mos_ss/27C` | 5.08 | 4.83 | 6.76 | 6.17 | 4.36 | 3.90 | 3.80 | 3.74 | 3.70 | 3.68 | 4.37 | 9.52 | 9.84 | 8.57 |
| `mos_ss/125C` | 5.36 | 6.11 | 6.77 | 6.00 | 4.48 | 3.97 | 3.85 | 3.78 | 3.73 | 3.70 | 3.88 | 7.68 | 10.11 | 9.75 |
| `mos_ff/-40C` | 5.13 | 5.13 | 7.18 | 5.35 | 4.10 | 3.95 | 3.88 | 3.83 | 3.80 | 3.77 | 3.81 | 8.19 | **10.84** | 8.73 |
| `mos_ff/27C` | 5.27 | 6.19 | 7.03 | 5.37 | 4.15 | 3.98 | 3.90 | 3.85 | 3.81 | 3.78 | 3.80 | 6.54 | 10.67 | 9.72 |
| `mos_ff/125C` | 5.79 | 6.97 | 6.83 | 5.36 | 4.25 | 4.03 | 3.94 | 3.88 | 3.83 | 3.80 | 3.80 | 4.58 | 9.39 | 10.58 |
| `mos_sf/-40C` | 5.10 | 4.75 | 6.89 | 6.16 | 4.22 | 3.92 | 3.84 | 3.79 | 3.75 | 3.72 | 3.82 | 9.10 | 10.35 | 8.63 |
| `mos_sf/27C` | 5.25 | 5.10 | 6.91 | 6.06 | 4.30 | 3.96 | 3.86 | 3.80 | 3.76 | 3.73 | 3.79 | 7.63 | 10.63 | 9.22 |
| `mos_sf/125C` | 5.60 | 6.39 | 6.85 | 5.91 | 4.43 | 4.02 | 3.91 | 3.84 | 3.79 | 3.75 | 3.77 | 5.20 | 9.71 | 10.35 |
| `mos_fs/-40C` | 5.01 | 4.82 | 7.11 | 5.62 | 4.07 | 3.89 | 3.82 | 3.77 | 3.73 | 3.72 | 4.34 | 10.13 | 9.50 | 8.57 |
| `mos_fs/27C` | 5.13 | 5.77 | 6.99 | 5.59 | 4.13 | 3.92 | 3.84 | 3.78 | 3.74 | 3.72 | 4.02 | 9.09 | 10.18 | 8.70 |
| `mos_fs/125C` | 5.49 | 6.73 | 6.82 | 5.52 | 4.24 | 3.98 | 3.88 | 3.82 | 3.77 | 3.74 | 3.83 | 6.94 | 10.08 | 9.96 |

**210 of 210 points pass the 16.9 fF bound.** The maximum is **10.84 fF at
`mos_ff`/-40 C, `VOUT` = 2.7 V** (0.64 % of C1 = 1691 fF), 1.6x inside the
bound; the minimum is 3.67 fF (`mos_ss`/-40 C, 2.1 V). Per `VOUT` point the
binding corner is `mos_ff`/125 C at 0.3 and 0.5 V, `mos_ff`/-40 C at 0.7 and
2.7 V, `mos_ss`/-40 C at 0.9, 2.3 and 2.5 V, `mos_ss`/125 C at 1.1 V and
`mos_ff`/125 C from 1.3 to 2.1 V and at 2.9 V. The shape RECORD-005 saw at
nominal (a floor near 3.7–4.5 fF in mid-range, rising where the PMOS-input
OTA's tail runs out of headroom) is the same at every corner; the peak moves
between 2.5 and 2.9 V with the corner and never exceeds 10.84 fF.

### Buffer stability (DR-010 condition 4): unity-feedback loop, measured in situ

| `mos` / T (3.3 V) | A0 @0.5 V (dB) | @1.65 V | @2.7 V | UGF @0.5 V (MHz) | @1.65 V | @2.7 V | PM @0.5 V | @1.0 V | @1.65 V | @2.4 V | @2.7 V |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `mos_tt/-40C` | 31.9 | 35.8 | 36.0 | 176 | 214 | 119 | 73.8 | 76.7 | 73.1 | 76.1 | 72.9 |
| `mos_tt/27C` | 31.9 | 35.7 | 35.8 | 155 | 188 | 116 | 74.5 | 77.1 | 73.5 | 75.0 | 76.0 |
| `mos_tt/125C` | 30.5 | 35.3 | 35.2 | 125 | 155 | 118 | 77.7 | 77.3 | 73.8 | 74.0 | 79.8 |
| `mos_ss/-40C` | 31.9 | 35.8 | 36.1 | 170 | 208 | 112 | 74.2 | 78.0 | 73.4 | 77.9 | 72.4 |
| `mos_ss/27C` | 31.8 | 35.8 | 35.9 | 149 | 183 | 101 | 74.9 | 78.1 | 73.8 | 77.5 | 74.1 |
| `mos_ss/125C` | 30.2 | 35.5 | 35.4 | 117 | 151 | 99 | 77.9 | 78.2 | 74.1 | 75.7 | 79.3 |
| `mos_ff/-40C` | 32.0 | 35.7 | 35.8 | 182 | 220 | 138 | 73.4 | 75.5 | 72.7 | 73.0 | 74.9 |
| `mos_ff/27C` | 32.0 | 35.6 | 35.6 | 163 | 193 | 140 | 74.3 | 76.0 | 73.1 | 73.0 | 77.6 |
| `mos_ff/125C` | 30.9 | 35.0 | 34.8 | 137 | 160 | 138 | 77.8 | 76.5 | 73.5 | 73.3 | 79.6 |
| `mos_sf/-40C` | 32.0 | 35.8 | 36.0 | 177 | 214 | 124 | 73.6 | 77.1 | 72.9 | 74.6 | 73.9 |
| `mos_sf/27C` | 31.9 | 35.7 | 35.8 | 156 | 188 | 124 | 74.3 | 77.4 | 73.4 | 73.9 | 77.1 |
| `mos_sf/125C` | 30.3 | 35.3 | 35.1 | 124 | 155 | 125 | 77.4 | 77.6 | 73.7 | 73.6 | 79.9 |
| `mos_fs/-40C` | 31.8 | 35.7 | 35.9 | 174 | 213 | 118 | 74.0 | 76.3 | 73.2 | 77.1 | **72.3** |
| `mos_fs/27C` | 31.9 | 35.6 | 35.8 | 155 | 188 | 110 | 74.7 | 76.7 | 73.6 | 76.3 | 74.7 |
| `mos_fs/125C` | 30.7 | 35.3 | 35.2 | 128 | 155 | 110 | 78.0 | 77.0 | 73.9 | 74.6 | 79.5 |

PM is in degrees (the requests grade `pm_rad` against 0.785398 rad).
**75 of 75 points pass the 45 deg bound.** The minimum is **72.3 deg at
`mos_fs`/-40 C, `VOUT` = 2.7 V** (1.26194 rad, 1.61x the bound); the maximum
is 79.9 deg (`mos_sf`/125 C, 2.7 V). DC loop gain is 30.2–36.1 dB (binding
low: `mos_ss`/125 C at 0.5 V) and UGF 98.6–277.9 MHz (`mos_ss`/125 C at 2.7 V
to `mos_ff`/-40 C at 1.0 V), far above the 20 MHz reference and its
harmonics. The loop-break caveat RECORD-005 states (the feedback gates' own
load is absent from `VDUMP`, a small optimistic error) applies unchanged.

## The failure, kept visible

**DR-010 condition 1 does not hold at the 80 uA trim code at `mos_ss`/125 C
(103.12 mV) and `mos_sf`/125 C (101.35 mV).** It is a result, not a re-run
candidate: the limit is unchanged, no corner was dropped, and the two units
are in every table above. The bounded `cp_dumpbuf` re-sizing follow-up is
filed as **#671** (tail scaling and device lengths of the buffer only; legs,
switches and bias replicas untouched; same decks, same limits, both hot
corners and the `mos_tt`/125 C near miss to be re-measured). The loop's
closed-loop records run the 10 uA code, where the offset is 13.6–17.0 mV over
this grid, so no closed-loop consequence of the 80 uA failure is claimed or
needed here.

## Diagnostics, disclosed

- Every one of the 48 units carries the info-level diagnostic
  `dc_homotopy_recovery` ("DC operating point recovered via dynamic gmin
  stepping"), on the AC grids too, whose operating point precedes the AC
  analysis. It is the same solver path RECORD-002 of
  `sg13cmos5l-vco-kvco-table` disclosed for its cold units. All 48 units
  exited 0, and the nominal unit's values are identical to RECORD-005's, so
  the recovery did not move a digit.
- One top-level warning per report, `batch_ngspice_init_unverified`: the
  worker does not confirm that `options.ngspice_init`
  (`set numdgt=12`, `set num_threads=1`) was applied. The stored values carry
  12 significant digits (RECORD-005's `numdgt=12` values, matched to the last
  digit), which the default `numdgt` 6 could not have produced; the init
  applied. Per-unit runtimes (about 4–6 s for 24 `cp` instances) are
  consistent with one solver thread.

## What this does and does not establish

- **Establishes** (schematic, pre-layout, systematic only, one run per
  corner, pinned closure verified per report): on the frozen DR-010 `cp`,
  DR-010 condition 1 holds at the 2.5–40 uA codes at all 15 PVT corners and
  at the 80 uA code at 13 of 15 and at both supply endpoints, and fails at
  the 80 uA code at `mos_ss`/125 C and `mos_sf`/125 C; condition 2 holds at
  all 210 points; condition 3's supply current is 56.8–62.7 uA over PVT;
  condition 4 holds at all 75 points; and the Icp trim table and up/dn
  mismatch reproduce RECORD-002 across PVT.
- **Does not bound**, each tracked in **#672**: the buffer's **random
  (Monte Carlo) offset** — the input pairs are small (2u/1u, 6u/0.5u) and no
  draw was made here; **low `Icp x T_ref`** — this is a DC and small-signal
  record, and the switching charge a given level error costs at the lowest
  charge per cycle is not measured; **post-layout tracking** — the #195 `cp`
  layout's nominal PEX bench measures the output current and does not observe
  `VDUMP`; and **row 7 across PVT** — #516's real-divider campaign locks 16 of
  17 PVT corners at the 600 MHz tuple with `mos_ss`/125 C failing in the
  divider (#514), a partial, warm-started result at one operating point from
  which no row-7 number is ratified. The `ofs_off_max_mv_to2p9_*` diagnostic
  quantities at the 3.0 V unit are headroom figures, not bound failures.
- **Not claimed**: any spec-row number (none is proposed, amended or
  relaxed); any equivalence between the `ngspice-47` fleet binary and the
  `ngspice-46` of RECORD-005 beyond the digit-for-digit agreement measured
  above.

## Outputs (all new; nothing earlier is modified)

- `../reports/sim.otabuf_{probe,pvt,supply,cin_pvt,lg_pvt}.pinned-batch.json`
  — the five `klt sim` reports, byte-identical to `--report-out`.
- `../reports/otabuf-pinned-batch-receipts/` — the five per-job batch receipts
  and the `--batch-set` aggregate envelope (`set-report.json`), verbatim.
- `../corners/otabuf-pvt/units.csv` (1245 rows), `extrema.csv` (164 rows),
  `batch-jobs.csv` (5 rows), `grid-reconciliation.json`,
  `staged-pdk-check.json`, `nominal-crosscheck.json`.
- `../testbench/gen_otabuf_pvt_pinned.py`, `collect_otabuf_pvt.py`,
  `pinned-closure.csv` and the five `*.pinned.request.json` files.
- `characterization/sources.json`: the dataset `cp-tracking-dumpbuf-pvt` (this
  record, the `extrema` and `batch-jobs` tables) and the updated gap
  `cp-dumpbuf-nominal-only`; `characterization/SUMMARY.md` regenerated.
