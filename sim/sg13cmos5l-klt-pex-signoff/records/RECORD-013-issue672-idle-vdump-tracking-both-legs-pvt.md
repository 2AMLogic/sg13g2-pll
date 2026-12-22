# RECORD-013: the #672 idle VDUMP tracking grid on both cp legs — RECORD-009's DC grid reproduced on the flattened Amendment 1 schematic and on the matched #683 extraction, pinned model closure, batch fleet; 34 units, 102/102 verdicts per leg against 100 mV, extracted binding 80.28 mV at mos_ss/125 C

- **Slug**: `sg13cmos5l-klt-pex-signoff`
- **Issue**: #672 (post-layout tracking across PVT, owed after
  `../sg13cmos5l-cp-icp-trim` RECORD-009 and this slug's RECORD-012).
  Append-only: RECORD-001..012, `dut/`, `requests/`, `reports/` and the
  `compare640*` trees are byte-identical to the implementation base
  `897d2257` (= `origin/main` at build time). This record adds the
  self-contained campaign directory `track672/` and nothing else under this
  slug.
- **Legs** (`track672/leg-equivalence.json`): the flattened Amendment 1
  schematic `dut/pll_cp.schematic.sp` (sha256
  `c4d695cb1795c7e1629681ec9f2329caae23e316bacbbf061ef4882b0bfccb6c`) and
  the matched extraction `reports/refresh683/pll_cp.pex.spice` (sha256
  `cae95b24a584e665d504e6608e3c528f86b992fadeba6bec6e92376502441b50`),
  RECORD-012's two legs, **not re-extracted**. Before emitting anything the
  generator refused unless (a) those two files and the two RECORD-012 cp
  testbenches `dut/tb_cp_up.sp` (`016fba7e...`) and `dut/tb_cp_dn.sp`
  (`ef59bb34...`) hash to the values `reports/pex.cp.json` records (the
  check #693 is automating), and (b) the two legs carry the same multiset of
  (model, W, L) over their 28 devices and the schematic leg's ten `XXBUF_*`
  devices are the DR-010 Amendment 1 sizes of the sibling bench's frozen
  snapshot `cp_otabuf_r2.spice` (sha256 `d251fd5e...`): `MN3`/`MN4` 96u/2u,
  `MP3`/`MP4` 64u/2u, `MP1`/`MP2` 9u/0.5u. Both legs expose the same 9-pin
  `pll_cp DN IBN IBP ICN ICP UP VDD VOUT VSS`; VDUMP stays an internal node,
  read hierarchically.
- **Decks and limits**: one deck per leg, `{schematic,extracted}/tb_cp_track_dc.sp`
  (sha256 `0e0d41af0876...` / `8108cd85e605...`), derived by
  `track672/gen_track672.py` from RECORD-009's `tb_cp_otabuf_dc_r2.sp` with
  every substitution occurrence-counted: the banner, the `.include`, the six
  `Xoff<code>` instance lines re-pinned from `cp` onto `pll_cp` (node names
  unchanged, so every measurement expression is RECORD-009's byte for byte)
  and one `Vsubs` source for the extracted leg's `.GLOBAL vsubs`. Only the
  six IDLE instances are taken; the up/dn/both instances exist for the trim
  table, not for idle tracking. The requests are RECORD-009's own
  `.r2.pinned` probe / PVT / supply files with `netlist` repointed, the model
  paths pinned, and the 30 trim-table measurements dropped because their
  instances are not in the deck (`track672/request-derivation.json`: the 15
  kept measurements are RECORD-009's verbatim, the 6 limited ones among
  them). **No limit, expression or corner was changed.**
- **Corner coverage**: per leg, 5 MOS corners (`mos_tt/ss/ff/sf/fs`) x
  {-40, 27, 125} C at 3.3 V (15 units) plus `mos_tt`/27 C at VDD 3.0 and
  3.6 V (2 units), plus one fleet probe unit at `mos_tt`/27 C/3.3 V:
  **18 units per leg, 36 in all, every one run and graded, none dropped,
  none errored, none inconclusive.** This is RECORD-009's idle DC grid
  exactly, on both legs.
- **PDK**: `ihp-sg13cmos5l` revision `607e18d4bd9214a52575c194b4181ef449f9252f`
  and `ihp-sg13g2` revision `5cccb161f7492697cfa52eb14dc03beb00bdca9e`
  (`sim/README.md`'s pins), staged as the same 11-file closure RECORD-008/009
  verified (`track672/pinned-closure.csv`; the generator imports the sibling
  bench's own `verify_pinned_closure`). RECORD-012's nominal envelopes ran
  `--backend local` against the host install; this record ships the bytes.
- **Tooling**: `klt` client `0.10.11.dev144+g8143b8dd646c`, fleet runner
  `0.10.0`, `ngspice-47` (KLU) on the fleet worker.

## What was run

Probe first, then the grid, each leg (`track672/results/set-reports/`):

| Leg | Request (`track672/<leg>/`) | Units | Batch job | Elapsed | Capacity wait | Result | Report (`track672/results/`) |
|---|---|---|---|---|---|---|---|
| schematic | `track_probe.request.json` (DC, `mos_tt`/27 C/3.3 V) | 1 | `klt-sim-7972b4069b91` | 13 s | 67.7 s / 2 | pass | `schematic/probe.report.json` |
| extracted | `track_probe.request.json` | 1 | `klt-sim-fb8998d36cef` | 13 s | 78.4 s / 2 | pass | `extracted/probe.report.json` |
| schematic | `track_pvt.request.json` (15 units) | 15 | `klt-sim-1b2e1b81d732` | 31 s | 0 / 0 | **15 pass** | `schematic/pvt.report.json` |
| schematic | `track_supply.request.json` (3.0 / 3.6 V) | 2 | `klt-sim-2217e48d0498` | 15 s | 0 / 0 | pass | `schematic/supply.report.json` |
| extracted | `track_pvt.request.json` | 15 | `klt-sim-069756268008` | 12 s | 0 / 0 | **15 pass** | `extracted/pvt.report.json` |
| extracted | `track_supply.request.json` | 2 | `klt-sim-acf64065a3f3` | 11 s | 0 / 0 | pass | `extracted/supply.report.json` |

All six on `c7i.4xlarge` spot instances in `us-east-1`, `aws-batch-fleet`,
`runner_compatibility: match`; per unit 0.6-2.1 s; `--wait-for-capacity
600` absorbed the two probes' `batch_no_capacity` refusals (2 attempts
each). Per-unit runtime, the DC solve on every unit reports
`dc_homotopy_recovery` (recovered via `dynamic_gmin_stepping`, severity
`info`): the 0.30 V end of the sweep drives the buffer into its headroom
limit and ngspice recovers the operating point; the values are graded and
finite. **No grid ran locally and no `ngspice` was started on the build
host for this record.**

Two attempts are retained for the record. A first layout kept each deck
under `<leg>/decks/`, which `collect_otabuf_pvt.reconcile` refuses (it
compares the report's netlist basename with the request's `netlist` field,
RECORD-009's convention being deck beside request); that layout's six runs
gave the same numbers and are superseded by the six above
(`track672/results/set-reports/superseded-layout-grid-first-attempt.json`).
In that first grid one member, `extracted/track_pvt`, was refused with
`batch_launch_credentials` (an IMDS timeout on this host during launch, job
`klt-sim-e38018ba0909` uploaded but never launched); it was resubmitted
once and is not evidence here.

## Command

From `sim/sg13cmos5l-klt-pex-signoff/track672` (`RUN` is a scratch
directory, not committed; `KLT_SIM_BACKEND=batch` is exported by the host
daemon):

```
python3 -I gen_track672.py --pinned-pdk /home/ubuntu/share/pdk/ihp-sg13g2
klt sim --batch-set schematic/track_probe.request.json \
    extracted/track_probe.request.json --wait-for-capacity 600 \
    --capacity-retries 3 --portable-paths -o RUN/probes/out \
    --format json --report-out RUN/probes/set-report.json
klt sim --batch-set schematic/track_pvt.request.json schematic/track_supply.request.json \
    extracted/track_pvt.request.json extracted/track_supply.request.json \
    --wait-for-capacity 600 --capacity-retries 3 --portable-paths \
    -o RUN/grid/out --format json --report-out RUN/grid/set-report.json
python3 -I collect_track672.py --out-dir results/collected \
    sch_probe=results/schematic/probe.report.json \
    sch_pvt=results/schematic/pvt.report.json \
    sch_supply=results/schematic/supply.report.json \
    pex_probe=results/extracted/probe.report.json \
    pex_pvt=results/extracted/pvt.report.json \
    pex_supply=results/extracted/supply.report.json
```

The six committed reports are the per-member report files, byte-identical
(`--portable-paths`). Batch receipts per job under
`track672/results/batch-receipts/`.

## Limits (unchanged from RECORD-005 / RECORD-009 / DR-010; graded by `klt sim`)

| Quantity | Bound | Graded |
|---|---|---|
| idle max \|VDUMP - VOUT\|, `VOUT` 0.30-2.70 V, each of the six trim codes | **<= 100 mV** | 6 per DC unit: 17 units x 6 = 102 checks per leg, **all pass on both legs** (204 of 204) |

Report-only (no limits, as before): the 0.30-2.90 V diagnostic offset, the
signed offsets at 1.65 and 2.40 V, the 10 uA supply current.

## Provenance checks (`collect_track672.py`, exit 0; `results/collected/`)

- **Bench hashes** (`bench-hashes.json`): the two legs and the two RECORD-012
  testbenches hash to `reports/pex.cp.json`'s recorded values (4 of 4).
- **Leg equivalence** (`leg-equivalence.json`): 28 devices per leg, identical
  (model, W, L) multisets, nothing on either side only; the schematic leg's
  buffer equals the Amendment 1 snapshot device for device.
- **Reconciliation** (`grid-reconciliation.json`): each report against the
  request that defines its grid. 36 of 36 units (2 x [1 + 15 + 2]; 0 missing,
  0 duplicated, 0 unexpected), 540 of 540 measurement rows (2 x [15 + 225 +
  30]), header totals equal to the rows counted in every grid.
- **Staged PDK** (`staged-pdk-check.json`): in all six reports every one of
  the 11 `staged_model_inputs` has a `source_sha256` equal to the pinned
  value, and every runner carried the staged list. The fleet image's PDK
  contributed no model byte (`models_staged`).
- **DUT closure** (`dut-closure-check.json`): the three schematic reports
  carry `pll_cp.schematic.sp` at `c4d695cb...`, the three extracted reports
  `pll_cp.pex.spice` at `cae95b24...`, each beside its own deck at its
  committed sha256, on both the client and the runner side.
- **Probe = grid unit** (`probe-consistency.json`): each leg's probe is
  identical, measurement for measurement, to that leg's PVT grid's
  `mos_tt`/27 C unit.
- **The schematic leg is RECORD-009's DUT** (`record9-delta.json`): over the
  17 common units x 15 measurements, every graded quantity (the 6 limited
  offsets, the signed offsets, the supply current) agrees with RECORD-009 to
  **2.1e-7** (mV / uA); the six report-only 0.30-2.90 V diagnostics agree to
  0.23 % relative, the residual sitting in the VDD = 3.0 V unit, where the
  out-of-range diagnostic lands on a different homotopy path. Flattening
  changed the node names, not the circuit.
- **Extrema vs klt**: every limited measurement's binding value and corner
  agree with klt's own `worst_case`.

## Results

Every value is in `results/collected/units.csv` (540 rows); min, max and the
binding value with its corner, per leg x grid x measurement, in
`extrema.csv`; per-unit verdicts in `verdicts.csv` (204 rows); extracted
minus schematic per unit x measurement in `leg-delta.csv` (255 rows); jobs
in `batch-jobs.csv` (6 rows).

### Condition 1 — tracking: max \|VDUMP - VOUT\| idle over `VOUT` 0.30-2.70 V (mV), per trim code, 3.3 V

| `mos` / T (3.3 V) | 2.5 uA | 5 uA | 10 uA | 20 uA | 40 uA | 80 uA | signed @2.40 V, 10 uA | Idd @2.40 V, 10 uA (uA) |
|---|---|---|---|---|---|---|---|---|
| **Schematic leg** | | | | | | | | |
| `mos_tt/-40C` | 7.83 | 8.60 | 9.15 | 12.20 | 21.43 | 39.84 | -9.15 | 61.54 |
| `mos_tt/27C` | 7.90 | 8.65 | 9.32 | 13.62 | 26.09 | 51.34 | -9.05 | 61.80 |
| `mos_tt/125C` | 8.47 | 9.20 | 9.99 | 17.58 | 36.16 | 72.78 | -9.01 | 61.74 |
| `mos_ss/-40C` | 7.43 | 8.08 | 8.57 | 13.25 | 23.00 | 42.52 | -8.41 | 58.42 |
| `mos_ss/27C` | 7.43 | 8.15 | 8.75 | 14.77 | 27.92 | 54.58 | -8.75 | 60.29 |
| `mos_ss/125C` | 8.00 | 8.71 | 9.39 | 18.98 | 38.54 | **76.95** | -8.97 | 61.31 |
| `mos_ff/-40C` | 8.37 | 9.19 | 9.80 | 11.11 | 19.82 | 37.13 | -9.32 | 62.57 |
| `mos_ff/27C` | 8.38 | 9.20 | 9.89 | 12.43 | 24.20 | 48.03 | -9.09 | 62.32 |
| `mos_ff/125C` | 8.71 | 9.76 | 10.60 | 16.10 | 33.64 | 68.41 | -9.02 | 62.00 |
| `mos_sf/-40C` | 8.00 | 8.72 | 9.26 | 12.80 | 22.31 | 41.23 | -9.02 | 62.04 |
| `mos_sf/27C` | 8.01 | 8.78 | 9.43 | 14.33 | 27.16 | 53.04 | -8.87 | 61.96 |
| `mos_sf/125C` | 8.55 | 9.36 | 10.09 | 18.53 | 37.65 | 75.02 | -8.83 | 61.76 |
| `mos_fs/-40C` | 7.84 | 8.59 | 9.12 | 11.66 | 20.66 | 38.64 | -9.12 | 60.47 |
| `mos_fs/27C` | 7.83 | 8.60 | 9.23 | 12.99 | 25.16 | 49.84 | -9.18 | 61.41 |
| `mos_fs/125C` | 8.32 | 9.12 | 9.85 | 16.76 | 34.84 | 70.76 | -9.20 | 61.70 |
| **Extracted leg** | | | | | | | | |
| `mos_tt/-40C` | 7.86 | 8.65 | 9.22 | 12.64 | 22.49 | 42.51 | -9.22 | 61.43 |
| `mos_tt/27C` | 7.93 | 8.70 | 9.39 | 14.11 | 27.28 | 54.30 | -9.11 | 61.70 |
| `mos_tt/125C` | 8.49 | 9.25 | 10.07 | 18.13 | 37.52 | 76.08 | -9.06 | 61.66 |
| `mos_ss/-40C` | 7.45 | 8.12 | 8.65 | 13.70 | 24.07 | 45.23 | -8.54 | 58.31 |
| `mos_ss/27C` | 7.46 | 8.19 | 8.83 | 15.26 | 29.13 | 57.58 | -8.83 | 60.19 |
| `mos_ss/125C` | 8.03 | 8.74 | 9.48 | 19.54 | 39.92 | **80.28** | -9.03 | 61.23 |
| `mos_ff/-40C` | 8.39 | 9.24 | 9.89 | 11.55 | 20.87 | 39.76 | -9.37 | 62.46 |
| `mos_ff/27C` | 8.40 | 9.25 | 9.99 | 12.90 | 25.37 | 50.96 | -9.14 | 62.22 |
| `mos_ff/125C` | 8.73 | 9.80 | 10.67 | 16.64 | 34.98 | 71.68 | -9.06 | 61.92 |
| `mos_sf/-40C` | 8.02 | 8.76 | 9.35 | 13.24 | 23.36 | 43.89 | -9.08 | 61.92 |
| `mos_sf/27C` | 8.03 | 8.82 | 9.51 | 14.81 | 28.34 | 55.99 | -8.92 | 61.86 |
| `mos_sf/125C` | 8.58 | 9.41 | 10.19 | 19.07 | 39.01 | 78.32 | -8.88 | 61.68 |
| `mos_fs/-40C` | 7.86 | 8.63 | 9.21 | 12.11 | 21.74 | 41.34 | -9.21 | 60.36 |
| `mos_fs/27C` | 7.86 | 8.64 | 9.32 | 13.48 | 26.36 | 52.83 | -9.24 | 61.31 |
| `mos_fs/125C` | 8.35 | 9.16 | 9.92 | 17.31 | 36.21 | 74.07 | -9.24 | 61.61 |

Binding corner per code over the 15 corners, schematic / extracted, against
the 100 mV bound:

- 2.5 uA: **8.71 / 8.73 mV** (`mos_ff`/125C on both legs), worst margin 91.27 mV
- 5 uA: **9.76 / 9.80 mV** (`mos_ff`/125C), worst margin 90.20 mV
- 10 uA: **10.60 / 10.67 mV** (`mos_ff`/125C), worst margin 89.33 mV
- 20 uA: **18.98 / 19.54 mV** (`mos_ss`/125C), worst margin 80.46 mV
- 40 uA: **38.54 / 39.92 mV** (`mos_ss`/125C), worst margin 60.08 mV
- 80 uA: **76.95 / 80.28 mV** (`mos_ss`/125C), worst margin **19.72 mV** (extracted), 23.05 (schematic)

At the supply endpoints (`mos_tt`/27 C), schematic / extracted:

| VDD | 2.5 uA | 10 uA | 40 uA | 80 uA |
|---|---|---|---|---|
| 3.0 V | 6.74 / 6.76 | 8.14 / 8.70 | 26.13 / 27.54 | 66.02 / **71.75** |
| 3.6 V | 7.74 / 7.76 | 10.63 / 10.68 | 26.07 / 27.26 | 51.25 / 54.22 |

- **Post-layout, condition 1 holds at every trim code at every corner and
  both supply endpoints**: 102 of 102 checks per leg, 204 of 204 in all. The
  extracted 80 uA binding value is **80.28 mV at `mos_ss`/125 C, 3.3 V,
  19.72 mV (20 %) inside the bound**. The second-smallest extracted margin
  is 21.68 mV at `mos_sf`/125 C (78.32 mV, 80 uA, 3.3 V). The 80 uA
  result at 3.0 V ranks fifth (71.75 mV, 28.25 mV inside).
- **The extraction costs offset in proportion to the systematic offset.**
  Extracted minus schematic, idle max |offset|: +0.02 to +0.03 mV at 2.5 uA,
  +0.06 to +0.56 mV at 10 uA, +2.63 to +5.73 mV at 80 uA over the 17 common
  units (ratio 1.0023 to 1.0868). The largest delta is the 80 uA code at the
  VDD = 3.0 V unit (+5.73 mV, 66.02 -> 71.75 mV). The signed offset at 2.40 V
  and the supply current at 10 uA move by under 0.43 mV and 0.12 uA on every
  unit. The redrawn `pll_cp` parasitics (RECORD-012: 5293.66 um of wire) do
  not change the tracking picture; they scale it.
- **RECORD-012's nominal point is placed.** Its -76.3 / +72.2 mV extracted
  figures were single-steered (UP, then DN) at 10 uA and a held VOUT of
  1.65 V; this record measures the idle state, where at that corner and code
  the signed offset at 1.65 V is -2.05 mV extracted (-2.01 schematic) and
  the worst offset over the 0.30-2.70 V window is 9.39 mV (9.32). The two
  quantities are different operating states of the same buffer and are not
  in conflict.
- **What this does not establish**: the Monte Carlo offset
  (`../sg13cmos5l-cp-icp-trim-mc` RECORD-005 covers the schematic leg only),
  the dynamic `Icp x T_ref` consequence of the level error, and any
  closed-loop (row 7) behaviour. No spec row is edited.

## Still owed (tracked in #672)

Low `Icp x T_ref` (adapt RECORD-006's pulse-charge method to the amended
DUT), row 7 (static phase error) across PVT on the amended cp and the
current sized divider, and Monte Carlo on the extracted leg.
