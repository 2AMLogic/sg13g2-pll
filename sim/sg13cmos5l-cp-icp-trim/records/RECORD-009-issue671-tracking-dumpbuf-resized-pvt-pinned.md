# RECORD-009: DR-010 tracking dump buffer re-sized (Amendment 1) across PVT and supply on the batch fleet, pinned model closure — 49 units; condition 1 now holds at every trim code at every corner, conditions 2 and 4 still hold, the follower control still fails

- **Slug**: `sg13cmos5l-cp-icp-trim`
- **Issue**: #671 (bounded re-sizing of `cp_dumpbuf`; decision in
  `spec/decision-records/DR-010-cp-dumpbuf-tracking-ota-pair.md`, Amendment 1).
  Append-only: RECORD-001..008, their decks, requests, snapshots, reports and
  `corners/` files are byte-identical to the implementation base `e2e41f8a`
  (= `origin/main` at build time). This record adds:
  `../netlist-snapshots/cp_otabuf_r2.spice`, `../testbench/gen_otabuf_r2_pinned.py`,
  `../testbench/collect_otabuf_r2.py`, the three `*_r2.sp` decks, the six new
  request files, six reports under `../reports/`,
  `../reports/otabuf-r2-pinned-batch-receipts/` and the tag directory
  `../corners/otabuf-pvt-r2/`.
- **DUT**: `../netlist-snapshots/cp_otabuf_r2.spice` (sha256
  `d251fd5edff40c3d21028598bed6bd806fba299b80d60f2767db7e8a63836d39`), frozen
  from `design/sg13cmos5l/netlist/cp.spice` at commit `46a02e0e` on
  `feature/issue-671` (the squash-merge sha on main will differ; the content
  will not). It differs from RECORD-005/008's `cp_otabuf.spice`
  (`c8a55d8d...`) in exactly six device lines of `cp_dumpbuf`, DR-010
  Amendment 1: `MN3`/`MN4` 24u/1u -> 96u/2u, `MP3`/`MP4` 16u/1u -> 64u/2u,
  `MP1`/`MP2` 6u/0.5u -> 9u/0.5u. `MTN`, `MTP`, `MN1`/`MN2`, `cp_leg_p`,
  `cp_leg_n`, the inverters and the DR-006 bias replica are byte-identical.
  Every report's `environment.netlist_closure` and the runner's own
  `remote.runner_netlist_closure` carry that hash
  (`../corners/otabuf-pvt-r2/dut-closure-check.json`): the DUT that ran is
  the frozen one.
- **Control DUT**: `../netlist-snapshots/cp.spice` (the pre-#165 source
  follower, sha256 `ebdb53ca...`), through RECORD-005's own
  `tb_cp_otabuf_dc_control.sp`, untouched.
- **Decks and limits**: RECORD-005's three circuit bodies, derived by
  `../testbench/gen_otabuf_r2_pinned.py` with every substitution
  occurrence-counted, so each r2 deck differs from its committed original
  only in the banner, the `.include` and, for the loop-gain deck, the six
  `cp_dumpbuf` device lines of its loop-broken copy. The analyses, the 45 /
  14 / 15 measurements with their expressions and the limits are RECORD-005's,
  and the requests are RECORD-008's `.pinned` files with only `netlist`
  repointed (`diff` of each pair is that one line). **No limit was changed.**
- **Corner coverage**: 5 MOS corners (`mos_tt/ss/ff/sf/fs`) x {-40, 27, 125} C
  at 3.3 V for the DC tracking grid (15 units) and for both AC grids (15 + 15
  units), plus `mos_tt` / 27 C at VDD 3.0 and 3.6 V for the DC grid (2 units),
  plus one fleet probe unit at `mos_tt` / 27 C / 3.3 V and the follower
  control at the same corner (1 + 1 unit): **49 units, every one run and
  graded, none dropped, none errored, none inconclusive**. The control's unit
  fails by design.
- **PDK**: `ihp-sg13cmos5l` revision `607e18d4bd9214a52575c194b4181ef449f9252f`
  and `ihp-sg13g2` revision `5cccb161f7492697cfa52eb14dc03beb00bdca9e`
  (`sim/README.md`'s pins), staged as the same 11-file closure RECORD-008
  verified (`../testbench/pinned-closure.r2.csv` is byte-identical to
  `pinned-closure.csv`; the three OSDI objects are RECORD-008's sha256s).
- **Tooling**: `klt` client `0.10.11.dev31+g0e5917d1ac8d`, fleet runner
  `0.10.0`, `ngspice-47` (KLU) on the fleet worker.

## What was run

| Request (`../testbench/`, all new) | Units | Batch job | Result | Report (`../reports/`) |
|---|---|---|---|---|
| `otabuf_probe.r2.pinned.request.json` (DC, `mos_tt`/27 C/3.3 V) | 1 | `klt-sim-e2280ad00984` | pass | `sim.otabuf_probe.r2.pinned-batch.json` |
| `otabuf_pvt.r2.pinned.request.json` (DC tracking + trim table, 5 MOS x 3 T) | 15 | `klt-sim-ea86e077ffff` | **15 pass** (RECORD-008: 13 pass, 2 fail) | `sim.otabuf_pvt.r2.pinned-batch.json` |
| `otabuf_supply.r2.pinned.request.json` (DC, `mos_tt`/27 C x VDD 3.0/3.6) | 2 | `klt-sim-fa0667363866` | pass | `sim.otabuf_supply.r2.pinned-batch.json` |
| `otabuf_cin_pvt.r2.pinned.request.json` (AC buffer loading) | 15 | `klt-sim-ee3dd5772b25` | pass (210 of 210 points) | `sim.otabuf_cin_pvt.r2.pinned-batch.json` |
| `otabuf_lg_pvt.r2.pinned.request.json` (AC buffer loop gain / PM) | 15 | `klt-sim-08a36040d841` | pass (75 of 75 points) | `sim.otabuf_lg_pvt.r2.pinned-batch.json` |
| `otabuf_control.pinned.request.json` (the pre-#165 follower, same corner) | 1 | `klt-sim-52545638abbd` | **fails condition 1 at all six codes, as it must** | `sim.otabuf_control.r2.pinned-batch.json` |

Every job launched on its first attempt (`capacity_wait` records
`requested_s` 600 from `--wait-for-capacity 600`, `waited_s` 0.0,
`attempts` 0): no `batch_no_capacity`, nothing retried. All six ran on
`c7i.4xlarge` spot instances in `us-east-1`, `aws-batch-fleet`, concurrency 1
on 8 physical cores, `runner_compatibility: match`. Elapsed 34 / 21 / 14 / 30 /
13 / 13 s; per unit 2.9–5.1 s (DC), 2.0–2.9 s (loading), 0.37–0.54 s (loop
gain). The control job's fleet state is `failed` because `klt sim` exited 3
(a measurement failed its limit); the report's `remote.exit_reason` says so in
as many words. **No grid ran locally and no `ngspice` was started on the build
host for this record**; the design exploration that preceded the decision
(DR-010 Amendment 1) used single-corner scratch probes at the binding corner
and is not evidence here.

## Command

From `sim/sg13cmos5l-cp-icp-trim` (`RUN` is a scratch directory, not
committed; `KLT_SIM_BACKEND=batch` is exported by the host daemon):

```
python3 -I testbench/gen_otabuf_r2_pinned.py \
    --pinned-pdk /home/ubuntu/share/pdk/ihp-sg13g2
klt sim testbench/otabuf_probe.r2.pinned.request.json --backend batch \
    --wait-for-capacity 600 --portable-paths -o RUN/probe/out \
    --format json --report-out RUN/probe/report.json
klt sim --batch-set testbench/otabuf_pvt.r2.pinned.request.json \
    testbench/otabuf_supply.r2.pinned.request.json \
    testbench/otabuf_cin_pvt.r2.pinned.request.json \
    testbench/otabuf_lg_pvt.r2.pinned.request.json \
    --wait-for-capacity 600 --capacity-retries 3 --portable-paths \
    -o RUN/grids/out --format json --report-out RUN/grids/set-report.json
klt sim testbench/otabuf_control.pinned.request.json --backend batch \
    --wait-for-capacity 600 --portable-paths -o RUN/control/out \
    --format json --report-out RUN/control/report.json
python3 -I testbench/collect_otabuf_r2.py \
    --pinned-closure testbench/pinned-closure.r2.csv \
    --baseline corners/otabuf-pvt/extrema.csv --out-dir corners/otabuf-pvt-r2 \
    probe=reports/sim.otabuf_probe.r2.pinned-batch.json \
    dc_pvt=reports/sim.otabuf_pvt.r2.pinned-batch.json \
    supply=reports/sim.otabuf_supply.r2.pinned-batch.json \
    cin_pvt=reports/sim.otabuf_cin_pvt.r2.pinned-batch.json \
    lg_pvt=reports/sim.otabuf_lg_pvt.r2.pinned-batch.json \
    control=reports/sim.otabuf_control.r2.pinned-batch.json
```

The six committed reports are the `--report-out` / per-member report files,
byte-identical (`--portable-paths`: no client host path in any of them).
sha256: probe
`177dccac7ec2534e5edb654b079ced1caf1c30526f8ef07d2c8307e04dabccc5`, DC PVT
`cccd50a04bad38c3275ad8a77442d0c4672c5cdcc508611836537fd4c31bbf59`, supply
`7b8345f2910b021428e51f87f00a86f10945966c5dff9a78538f34841a23a0d8`, loading
`607093b0b6776a95fd58f39c2cb950d4b956bcd1440196b33891df02110ea271`, loop
gain `bebc93d9995ea732b1f55c996d303de2e41fafaf4ca2ac73ac16a46deced82a3`,
control `b0cc7829d2eab81093a75ce63813837fd8d04470838f5ae83d5975f471d0f072`.
Request sha256: DC PVT
`e28c9e6e78ae6520beee9265b8178c37f1a56a863dc6274b7580a55483e57733`, supply
`647cf7d64f91b1e56ea3e26099950ba47d54c650b68152a1301c6cc96d2dfd45`, loading
`bae51201e3d20a02fee001a097906d31ffab5edbe5f2875a134cdeada5652d69`, loop
gain `93465c16b82ec7a147d23416e87fdf4e9b9fed17e7671198b3eacf33cff6d83f`,
probe `b4ac78726da7c9026ffb78adb735a82e8a37de71cea2b0943f85748fa689edb6`,
control `5df36089501db519a4d869290915576740cb0259ed7dd8835357403c78177a9b`.
Deck sha256: `tb_cp_otabuf_dc_r2.sp` `b913d0dd...`, `tb_cp_otabuf_cin_r2.sp`
`6773e5fa...`, `tb_cp_otabuf_loopgain_r2.sp` `7ec4ea37...`.

## Limits (unchanged from RECORD-005 / DR-010; graded by `klt sim`)

| Quantity | Bound | Graded |
|---|---|---|
| idle max \|VDUMP - VOUT\|, `VOUT` 0.30–2.70 V, each of the six trim codes | **<= 100 mV** | 6 per DC unit: 17 units x 6 = 102 checks, all pass |
| buffer-added VOUT capacitance, 14 `VOUT` points | **<= 16.9 fF** | 14 per loading unit: 15 x 14 = 210 checks, all pass |
| buffer loop PM, 5 `VOUT` points | **>= 45 deg** (0.785398 rad) | 5 per loop-gain unit: 15 x 5 = 75 checks, all pass |

Report-only (no limits, as before): the 0.30–2.90 V diagnostic offset, the
one-sided (acquisition) offsets, supply current, the whole trim table and
up/dn mismatch.

## Provenance checks (`collect_otabuf_r2.py`, exit 0)

- **Reconciliation** (`grid-reconciliation.json`): each report against the
  request that defines its grid. 49 of 49 units (1 + 15 + 2 + 15 + 15 + 1; 0
  missing, 0 duplicated, 0 unexpected), 1290 of 1290 measurement rows (45 +
  675 + 90 + 210 + 225 + 45), and header totals equal to the rows counted in
  every grid (DC PVT: 15 pass, 0 fail; control: 0 pass, 1 fail).
- **Staged PDK** (`staged-pdk-check.json`): in all six reports every one of
  the 11 `staged_model_inputs` has a `source_sha256` equal to the pinned value
  (0 missing, 0 extra, 0 mismatch), and the runner's own list is the staged
  one (0 names on either side only, 0 repeated, 0 sha256 differing). The
  fleet image's PDK contributed no model byte (`models_staged`).
- **DUT closure** (`dut-closure-check.json`): the five re-sized reports carry
  `cp_otabuf_r2.spice` at `d251fd5e...` on both the client and the runner
  side; the control carries `cp.spice` at `ebdb53ca...`.
- **Probe = grid unit** (`probe-consistency.json`): the probe's 45
  measurements are identical to the DC grid's `mos_tt`/27 C unit's 45.
- **Extrema vs klt**: every limited measurement's binding value and corner
  agree with klt's own `worst_case`.
- **Baseline delta** (`baseline-delta.json`): every grid x measurement's
  RECORD-008 binding value and corner beside this run's.

## Results

Every value is in `../corners/otabuf-pvt-r2/units.csv` (1290 rows); min, max
and the binding value with its corner, per grid x measurement, are in
`extrema.csv` (209 rows); jobs in `batch-jobs.csv` (6 rows).

### Condition 1 — tracking: max \|VDUMP - VOUT\| idle over `VOUT` 0.30–2.70 V (mV), per trim code

| `mos` / T (3.3 V) | 2.5 uA | 5 uA | 10 uA | 20 uA | 40 uA | 80 uA | 80 uA, RECORD-008 | signed @2.40 V, 10 uA | Idd @2.40 V, 10 uA (uA) |
|---|---|---|---|---|---|---|---|---|---|
| `mos_tt/-40C` | 7.83 | 8.60 | 9.15 | 12.20 | 21.43 | **39.84** | 55.38 | -9.15 | 61.54 |
| `mos_tt/27C` | 7.90 | 8.65 | 9.32 | 13.62 | 26.09 | **51.34** | 70.21 | -9.05 | 61.80 |
| `mos_tt/125C` | 8.47 | 9.20 | 9.99 | 17.58 | 36.16 | **72.78** | 97.57 | -9.01 | 61.74 |
| `mos_ss/-40C` | 7.43 | 8.08 | 8.57 | 13.25 | 23.00 | **42.52** | 59.06 | -8.41 | 58.42 |
| `mos_ss/27C` | 7.43 | 8.15 | 8.75 | 14.77 | 27.92 | **54.58** | 74.58 | -8.75 | 60.29 |
| `mos_ss/125C` | 8.00 | 8.71 | 9.39 | 18.98 | 38.54 | **76.95** | 103.12 | -8.97 | 61.31 |
| `mos_ff/-40C` | 8.37 | 9.19 | 9.80 | 11.11 | 19.82 | **37.13** | 51.68 | -9.32 | 62.57 |
| `mos_ff/27C` | 8.38 | 9.20 | 9.89 | 12.43 | 24.20 | **48.03** | 65.79 | -9.09 | 62.32 |
| `mos_ff/125C` | 8.71 | 9.76 | 10.60 | 16.10 | 33.64 | **68.41** | 91.81 | -9.02 | 62.00 |
| `mos_sf/-40C` | 8.00 | 8.72 | 9.26 | 12.80 | 22.31 | **41.23** | 57.63 | -9.02 | 62.04 |
| `mos_sf/27C` | 8.01 | 8.78 | 9.43 | 14.33 | 27.16 | **53.04** | 73.00 | -8.87 | 61.96 |
| `mos_sf/125C` | 8.55 | 9.36 | 10.09 | 18.53 | 37.65 | **75.02** | 101.35 | -8.83 | 61.76 |
| `mos_fs/-40C` | 7.84 | 8.59 | 9.12 | 11.66 | 20.66 | **38.64** | 53.52 | -9.12 | 60.47 |
| `mos_fs/27C` | 7.83 | 8.60 | 9.23 | 12.99 | 25.16 | **49.84** | 67.86 | -9.18 | 61.41 |
| `mos_fs/125C` | 8.32 | 9.12 | 9.85 | 16.76 | 34.84 | **70.76** | 94.30 | -9.20 | 61.70 |

Binding corner per code over the 15 corners, against RECORD-008:

- 2.5 uA: **8.71 mV** (`mos_ff/125C/3.3V`, was 15.13 at `mos_ff/125C/3.3V`), worst margin 91.29 mV, lowest 7.43 (`mos_ss/-40C/3.3V`)
- 5 uA: **9.76 mV** (`mos_ff/125C/3.3V`, was 16.26 at `mos_ff/125C/3.3V`), worst margin 90.24 mV, lowest 8.08 (`mos_ss/-40C/3.3V`)
- 10 uA: **10.60 mV** (`mos_ff/125C/3.3V`, was 17.02 at `mos_ff/125C/3.3V`), worst margin 89.40 mV, lowest 8.57 (`mos_ss/-40C/3.3V`)
- 20 uA: **18.98 mV** (`mos_ss/125C/3.3V`, was 28.50 at `mos_ss/125C/3.3V`), worst margin 81.02 mV, lowest 11.11 (`mos_ff/-40C/3.3V`)
- 40 uA: **38.54 mV** (`mos_ss/125C/3.3V`, was 54.09 at `mos_ss/125C/3.3V`), worst margin 61.46 mV, lowest 19.82 (`mos_ff/-40C/3.3V`)
- 80 uA: **76.95 mV** (`mos_ss/125C/3.3V`, was 103.12 at `mos_ss/125C/3.3V`), worst margin 23.05 mV, lowest 37.13 (`mos_ff/-40C/3.3V`)

- **The 80 uA code passes at all 15 corners** with a worst case of **76.95 mV
  at `mos_ss`/125 C, 23.05 mV (23 %) inside the bound**; RECORD-008's two
  failures are `mos_ss`/125 C 103.12 -> 76.95 mV and `mos_sf`/125 C 101.35 ->
  75.02 mV, and its near miss `mos_tt`/125 C 97.57 -> 72.78 mV. **102 of 102
  condition-1 checks pass** (RECORD-008: 100 of 102).
- The other five codes' worst margins are 61.5 mV (40 uA) to 91.3 mV (2.5
  uA); every code's offset fell at every corner. At the **10 uA code** the
  closed-loop records operate the offset is now **8.57–10.60 mV** over the
  grid (RECORD-008: 13.6–17.0 mV); the signed value at `VOUT` = 2.40 V is
  -8.41 to -9.32 mV (was -12.8 to -15.5 mV).
- The trend RECORD-008 measured keeps its shape: negative above about 1.1 V,
  positive at the bottom, largest at the top code, the slow-NMOS hot corners
  binding. Its size is what the amendment changed (DR-010 Amendment 1 names
  the mechanism: the N leg's sink compliance at the top code, converted by the
  buffer's transconductance, plus the PMOS OTA's mirror-level term).
- **Diagnostic window 0.30–2.90 V (no limit)**: at 3.3 V the 80 uA maximum
  equals the graded one at every corner (the maximum lies inside 0.30–2.70 V).

**One-sided (acquisition) load, 10 uA code (report-only)**: with UP alone
asserted, max \|VDUMP - VOUT\| over 0.30–2.70 V is 118.2–161.8 mV (binding
`mos_ss`/125 C; RECORD-008 135.8–182.5 mV); with DN alone, 130.6–173.9 mV
(binding `mos_ss`/27 C; RECORD-008 152.4–204.5 mV). At 2.40 V the UP case is
-70.8 to -100.1 mV and the DN case +52.5 to +83.7 mV. The wider PMOS pair
raised the buffer's transconductance, so the sustained-load error fell; the
tail stays 1.5x `Icp` at every code.

**Supply current (DR-010 condition 3, report-only)**: whole-`cp` idle current
at `VOUT` = 2.40 V, 10 uA code, is **58.42 uA** (`mos_ss`/-40 C) to **62.57
uA** (`mos_ff`/-40 C) across the grid, against RECORD-008's 56.82–62.74 uA:
+1.60 uA at `mos_ss`/-40 C, -0.17 uA at `mos_ff`/-40 C, nominal 61.56 ->
61.80 uA (+0.24 uA, +0.4 %). At the supply endpoints 47.94 -> 48.32 uA (3.0 V)
and 62.80 -> 62.48 uA (3.6 V). The buffer's own share moved by under 2 uA at
the code the loop runs: the wider mirror devices carry the same current at a
lower overdrive.

### Supply endpoints (DC grid, `mos_tt` / 27 C)

| VDD | 2.5 uA | 10 uA | 40 uA | 80 uA | 80 uA, RECORD-008 | 80 uA over 0.30-2.90 V (no limit) | signed @2.40 V, 10 uA | Idd @2.40 V (uA) | max abs mismatch 0.90-2.90 V, 10 uA | net both @2.70 V (nA) |
|---|---|---|---|---|---|---|---|---|---|---|
| 3.0 V | 6.74 | 8.14 | 26.13 | 66.02 | 74.43 | 156.1 | -4.58 | 48.32 | 24.062 % | -91.11 |
| 3.3 V (the PVT grid's unit) | 7.90 | 9.32 | 26.09 | 51.34 | 70.21 | 51.3 | -9.05 | 61.80 | 0.583 % | -39.14 |
| 3.6 V | 7.74 | 10.63 | 26.07 | 51.25 | 70.14 | 51.2 | -7.67 | 62.48 | 0.500 % | -38.90 |

The graded tracking bound passes at both endpoints at every code (80 uA:
66.02 mV at 3.0 V, was 74.43; 51.25 mV at 3.6 V, was 70.14). The two
report-only features RECORD-008 disclosed for the 3.0 V unit persist with the
same reading: the 0.30–2.90 V diagnostic offset at 80 uA is 156.1 mV (was
173.6) because `VOUT` = 2.9 V leaves the PMOS tail 100 mV below a 3.0 V rail,
and the 10 uA code's worst \|up/dn mismatch\| over 0.90–2.90 V reads 24.06 %
at 3.0 V while it is -0.17 / -0.30 % at the 1.65 V and 2.40 V readout points.
Both are `cp_leg_p` headroom figures that this record does not touch.

### Icp trim table and up/dn mismatch across PVT, 10 uA code

The trim table is **unchanged**: over the 15 DC units the 390 `iup`, `idn`,
`mm` and `inet` rows agree with RECORD-008's to a maximum relative deviation
of **1.7e-6** (solver tolerance; the buffer's different operating point
changes the DC iteration path, not the current, because no measured `VOUT`
current flows through it). Worst \|mismatch\| over 0.90–2.90 V at the 10 uA
code is 0.538–0.721 % (RECORD-008: 0.538–0.721 %), the binding corner
`mos_fs`/125 C as before; the net `both` current at 2.70 V is -47.96 to
-31.14 nA against RECORD-008's -47.96 to -31.14 nA. RECORD-002's code rows
still stand.

### Condition 2 — loading on the loop-filter node: buffer-added VOUT capacitance (fF) at 1 MHz, idle, 10 uA code

| `mos` / T (3.3 V) | 0.3 | 0.5 | 0.7 | 0.9 | 1.1 | 1.3 | 1.5 | 1.7 | 1.9 | 2.1 | 2.3 | 2.5 | 2.7 | 2.9 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `mos_tt/-40C` | 5.57 | 5.27 | 7.47 | 6.37 | 4.62 | 4.40 | 4.32 | 4.27 | 4.23 | 4.21 | 4.34 | 11.76 | 13.27 | 11.67 |
| `mos_tt/27C` | 5.69 | 5.58 | 7.42 | 6.30 | 4.69 | 4.43 | 4.34 | 4.28 | 4.24 | 4.22 | 4.29 | 9.34 | 14.05 | 11.84 |
| `mos_tt/125C` | 5.99 | 6.96 | 7.29 | 6.19 | 4.80 | 4.48 | 4.38 | 4.31 | 4.27 | 4.23 | 4.25 | 5.75 | 12.48 | 13.65 |
| `mos_ss/-40C` | 5.47 | 5.15 | 7.04 | 6.71 | 4.73 | 4.34 | 4.25 | 4.20 | 4.16 | 4.15 | 4.93 | 13.37 | 11.52 | 11.50 |
| `mos_ss/27C` | 5.59 | 5.27 | 7.21 | 6.60 | 4.83 | 4.37 | 4.27 | 4.21 | 4.17 | 4.15 | 4.48 | 11.59 | 13.29 | 11.62 |
| `mos_ss/125C` | 5.85 | 6.27 | 7.21 | 6.44 | 4.94 | 4.44 | 4.31 | 4.25 | 4.20 | 4.17 | 4.26 | 8.01 | 13.15 | 12.68 |
| `mos_ff/-40C` | 5.68 | 5.51 | 7.63 | 5.84 | 4.61 | 4.47 | 4.40 | 4.35 | 4.31 | 4.28 | 4.31 | 8.56 | **14.69** | 11.86 |
| `mos_ff/27C` | 5.81 | 6.34 | 7.49 | 5.85 | 4.66 | 4.49 | 4.41 | 4.36 | 4.32 | 4.29 | 4.30 | 6.23 | 13.92 | 12.38 |
| `mos_ff/125C` | 6.20 | 7.48 | 7.30 | 5.84 | 4.75 | 4.54 | 4.45 | 4.39 | 4.34 | 4.31 | 4.30 | 4.71 | 11.13 | 14.23 |
| `mos_sf/-40C` | 5.63 | 5.27 | 7.36 | 6.62 | 4.71 | 4.43 | 4.34 | 4.29 | 4.25 | 4.22 | 4.28 | 10.40 | 14.10 | 11.73 |
| `mos_sf/27C` | 5.76 | 5.47 | 7.38 | 6.52 | 4.80 | 4.46 | 4.36 | 4.30 | 4.26 | 4.23 | 4.26 | 7.75 | 14.10 | 11.99 |
| `mos_sf/125C` | 6.06 | 6.70 | 7.31 | 6.38 | 4.92 | 4.52 | 4.40 | 4.34 | 4.29 | 4.25 | 4.25 | 5.05 | 11.90 | 13.98 |
| `mos_fs/-40C` | 5.53 | 5.29 | 7.53 | 6.07 | 4.55 | 4.37 | 4.30 | 4.25 | 4.21 | 4.20 | 4.50 | 12.72 | 12.25 | 11.62 |
| `mos_fs/27C` | 5.65 | 5.81 | 7.42 | 6.04 | 4.61 | 4.40 | 4.32 | 4.26 | 4.22 | 4.20 | 4.35 | 10.62 | 13.77 | 11.75 |
| `mos_fs/125C` | 5.97 | 7.19 | 7.26 | 5.97 | 4.71 | 4.45 | 4.36 | 4.29 | 4.25 | 4.22 | 4.26 | 6.80 | 12.90 | 13.22 |

max 14.69 fF (RECORD-008 10.84); binding per VOUT: 0.3 V `mos_ff/125C/3.3V`; 0.5 V `mos_ff/125C/3.3V`; 0.7 V `mos_ff/-40C/3.3V`; 0.9 V `mos_ss/-40C/3.3V`; 1.1 V `mos_ss/125C/3.3V`; 1.3 V `mos_ff/125C/3.3V`; 1.5 V `mos_ff/125C/3.3V`; 1.7 V `mos_ff/125C/3.3V`; 1.9 V `mos_ff/125C/3.3V`; 2.1 V `mos_ff/125C/3.3V`; 2.3 V `mos_ss/-40C/3.3V`; 2.5 V `mos_ss/-40C/3.3V`; 2.7 V `mos_ff/-40C/3.3V`; 2.9 V `mos_ff/125C/3.3V`

**210 of 210 points pass the 16.9 fF bound.** The maximum is **14.69 fF at
`mos_ff`/-40 C, `VOUT` = 2.7 V**, the same corner and point as RECORD-008's
10.84 fF: 0.87 % of C1 = 1691 fF, 2.21 fF (13 %) inside the bound. The minimum
is 4.15 fF (`mos_ss`/-40 C, 2.1 V). The increase is the PMOS pair's gate
capacitance (6u -> 9u of the same 0.5 um channel), which appears
unbootstrapped where that OTA's tail runs out of headroom; in mid-range the
added capacitance rose by 0.4-0.6 fF.

### Condition 4 — buffer stability: unity-feedback loop, measured in situ

| `mos` / T (3.3 V) | A0 @0.5 V (dB) | @1.65 V | @2.7 V | UGF @0.5 V (MHz) | @1.65 V | @2.7 V | PM @0.5 V | @1.0 V | @1.65 V | @2.4 V | @2.7 V |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `mos_tt/-40C` | 36.3 | 38.7 | 36.9 | 73 | 98 | 50 | 74.4 | 84.2 | 79.6 | 83.6 | 74.6 |
| `mos_tt/27C` | 36.3 | 38.7 | 37.3 | 65 | 86 | 54 | 74.7 | 84.1 | 79.7 | 81.5 | 82.1 |
| `mos_tt/125C` | 34.3 | 38.1 | 37.4 | 55 | 71 | 63 | 77.0 | 84.0 | 79.9 | 80.3 | 87.9 |
| `mos_ss/-40C` | 36.2 | 38.8 | 36.8 | 71 | 94 | 46 | 74.2 | 84.9 | 79.3 | 86.7 | 72.2 |
| `mos_ss/27C` | 36.2 | 38.8 | 37.0 | 63 | 83 | 43 | 74.4 | 84.6 | 79.4 | 85.1 | 76.3 |
| `mos_ss/125C` | 33.9 | 38.4 | 37.4 | 51 | 69 | 50 | 75.9 | 84.4 | 79.6 | 81.2 | 86.2 |
| `mos_ff/-40C` | 36.3 | 38.6 | 37.2 | 76 | 101 | 64 | 74.6 | 83.4 | 79.9 | 80.5 | 81.2 |
| `mos_ff/27C` | 36.4 | 38.5 | 37.6 | 69 | 89 | 73 | 75.4 | 83.4 | 80.0 | 80.2 | 86.4 |
| `mos_ff/125C` | 34.5 | 37.8 | 37.2 | 60 | 74 | 75 | 78.5 | 83.4 | 80.2 | 80.3 | 88.0 |
| `mos_sf/-40C` | 36.3 | 38.8 | 37.2 | 74 | 98 | 54 | 74.3 | 84.5 | 79.5 | 81.4 | 77.5 |
| `mos_sf/27C` | 36.2 | 38.7 | 37.6 | 66 | 86 | 61 | 74.5 | 84.4 | 79.6 | 80.4 | 84.8 |
| `mos_sf/125C` | 34.0 | 38.1 | 37.4 | 54 | 71 | 68 | 76.4 | 84.1 | 79.8 | 80.0 | 88.1 |
| `mos_fs/-40C` | 36.2 | 38.6 | 36.7 | 73 | 97 | 49 | 74.5 | 83.8 | 79.6 | 85.7 | 73.1 |
| `mos_fs/27C` | 36.3 | 38.6 | 37.0 | 65 | 86 | 49 | 75.0 | 83.8 | 79.8 | 83.3 | 79.1 |
| `mos_fs/125C` | 34.5 | 38.1 | 37.3 | 56 | 71 | 58 | 77.7 | 83.8 | 80.0 | 80.7 | 87.2 |

PM min 72.2 deg (RECORD-008 72.3), max 88.1 (`mos_tt/-40C` at 2.7 V); A0 33.9-38.8 dB (RECORD-008 30.2-36.1); UGF 43.0-117.7 MHz (RECORD-008 98.6-277.9)

**75 of 75 points pass the 45 deg bound.** The minimum is **72.2 deg at
`mos_ss`/-40 C, `VOUT` = 2.7 V** (RECORD-008: 72.3 deg at `mos_fs`/-40 C),
1.60x the bound. DC loop gain rose from 30.2–36.1 to 33.9–38.8 dB with the
longer mirror loads, which is the condition-1 improvement at the low codes.
UGF fell from 98.6–277.9 MHz to **43.0–117.7 MHz** (binding low `mos_ss`/27 C
at 2.7 V) because the larger mirror devices load `VDUMP`: still 1.76x the
highest reference frequency in row 2 (24.4 MHz), and the settling time
constant stays a few ns against a 41–286 ns period. The loop-break caveat
RECORD-005 states (the feedback gates' own load is absent from `VDUMP`)
applies unchanged.

## The negative control, re-run

`tb_cp_otabuf_dc_control.sp` (the pre-#165 NMOS source follower) fails
condition 1 **at all six trim codes**: 930.4 / 954.7 / 983.7 / 1019.5 / 1065.4
/ 1126.0 mV, **identical to the last digit** of RECORD-005's
`sim.otabuf_control_nominal.json` (`control-check.json`). The bound still
separates the tracking buffer from the follower, on the pinned closure and
the fleet engine, and the follower's supply current (35.97 uA) and trim
figures reproduce as well.

## Diagnostics, disclosed

- Every one of the 49 units carries the info-level diagnostic
  `dc_homotopy_recovery` ("DC operating point recovered via dynamic gmin
  stepping"), on the AC grids too, as in RECORD-008. The control's values are
  digit-for-digit RECORD-005's, so the recovery did not move a digit.
- One warning per report, `batch_ngspice_init_unverified`, as in RECORD-008;
  the stored values carry 12 significant digits, which the default `numdgt` 6
  could not have produced.

## What this does and does not establish

- **Establishes** (schematic, pre-layout, systematic only, one run per
  corner, pinned closure verified per report): on the DR-010 Amendment 1
  `cp`, condition 1 holds at every one of the six trim codes at all 15 PVT
  corners and at both supply endpoints, worst 76.95 mV against 100 mV;
  condition 2 holds at all 210 points, worst 14.69 fF against 16.9 fF;
  condition 3's supply current is 58.4–62.6 uA over PVT (+0.4 % at nominal);
  condition 4 holds at all 75 points, worst 72.2 deg against 45 deg; the Icp
  trim table and up/dn mismatch are unchanged; and the follower control still
  fails condition 1 by about 1 V.
- **Does not bound**, each tracked in #672: the buffer's **random (Monte
  Carlo) offset** (the PMOS pair's 1.5x area improves its matching by about
  `sqrt(1.5)` by area alone, unmeasured); **low `Icp x T_ref`**;
  **post-layout tracking** (#195's `cp` layout predates this sizing; #683
  redraws it and refreshes its LVS, ERC and PEX, and until then
  `manifests/check_pex_coverage.py` carries `cp` as `STALE_PENDING`); **row 7
  across PVT**. The
  closed-loop records (RECORD-007 here, `sg13cmos5l-closed-loop-real-divider`)
  ran the 2026-10-09 sizing; a closed-loop re-run on Amendment 1 is not part
  of this record.
- **Not claimed**: any spec-row number (none is proposed, amended or
  relaxed); any equivalence between the `ngspice-47` fleet binary and the
  `ngspice-46` of RECORD-005 beyond the control's digit-for-digit agreement
  measured above.

## Outputs (all new; nothing earlier is modified)

- `../reports/sim.otabuf_{probe,pvt,supply,cin_pvt,lg_pvt,control}.r2.pinned-batch.json`
  — the six `klt sim` reports, byte-identical to `--report-out` / the
  per-member report.
- `../reports/otabuf-r2-pinned-batch-receipts/` — the six per-job batch
  receipts and the `--batch-set` aggregate envelope (`set-report.json`),
  verbatim.
- `../corners/otabuf-pvt-r2/`: `units.csv` (1290 rows), `extrema.csv` (209
  rows), `batch-jobs.csv` (6 rows), `grid-reconciliation.json`,
  `staged-pdk-check.json`, `dut-closure-check.json`, `baseline-delta.json`,
  `control-check.json`, `probe-consistency.json`.
- `../netlist-snapshots/cp_otabuf_r2.spice`;
  `../testbench/gen_otabuf_r2_pinned.py`, `collect_otabuf_r2.py`,
  `tb_cp_otabuf_{dc,cin,loopgain}_r2.sp`, the five `*.r2.pinned.request.json`
  files, `otabuf_control.pinned.request.json`, `pinned-closure.r2.csv`.
- `characterization/sources.json`: the dataset `cp-tracking-dumpbuf-pvt-resized`
  (this record) and the updated gap `cp-dumpbuf-nominal-only`;
  `characterization/SUMMARY.md` regenerated.
