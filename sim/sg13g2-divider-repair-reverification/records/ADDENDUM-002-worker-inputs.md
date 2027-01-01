# SG13G2 inputs to the RECORD-002 divider rerun

ADDENDUM-FOR: sg13g2-divider-repair-reverification/records/RECORD-002-divider-repair-reverification-rerun-pinned.md
ADDENDUM-KIND: note
ADDENDUM-SHA256: d3bbd5e77a7ce25e84b147dc5ab3ae09f09f471db824d8bdd1d0c2ff7d258319
ADDENDUM-EVIDENCE: ../testbench/check_record002_inputs.py compares 23 request/report pairs, the frozen DUT, four pinned model files and two independent image probes against ../../sg13g2-vco-kvco-table/corners/record002-inputs.csv (#801). The divider jobs supplied no worker file digests.

**For #217, the evidence supports attributing the divider rerun to the
SG13G2 v0.3.0 image inputs.** The requests and runner point to the installation documented in
[#801](../../sg13g2-vco-kvco-table/records/ADDENDUM-002-worker-inputs.md).
All eight required paths match its [SHA-256 ledger](../../sg13g2-vco-kvco-table/corners/record002-inputs.csv)
in the comparisons below. No files were missing or different. This inference
assumes the installed tree remained intact on each instance. The archive
cannot rule out a local substitution or certify each file read.
[RECORD-001's supersession](ADDENDUM-001-record-001-superseded.md) stands.
Its original environment remains unknown. Transferred CMOS5L `setup` and
`retime` belong to #233.

## What the divider jobs recorded

The [probe](../corners/reports/probe_func_tt27.klt-report.json)
`klt-sim-1bf42451d437` and [22 batch jobs](../corners/reports/batch-set-summary.json)
match the [RECORD-002 job table and commands](RECORD-002-divider-repair-reverification-rerun-pinned.md).
All 23 distinct instances reported `ami-095c25ae241a4d360` in `us-east-1`,
runner klt 0.9.0 and ngspice-46. The client was klt 0.9.2.dev661+g1de5c0432aad.

| Stage | Jobs | Executions | Pass | Error |
|---|---:|---:|---:|---:|
| `func` probe | 1 | 1 | 1 | 0 |
| `func` baseline, words, edges and tolerance | 17 | 26 | 24 | 2 |
| `hold` | 3 | 9 | 0 | 9 |
| `opconv` | 2 | 2 | 2 | 0 |
| Total | 23 | 38 | 27 | 11 |

All nine hold corners lack the falling `t_decay` crossing (out of interval),
with `q_end` and `s_end` at VDD. Both [`reltol=0.005` corners](../corners/reports/func_tol_0.005.klt-report.json)
aborted at `xdiv.xd0.nt` with `timestep_too_small` (mos_tt/27 C and mos_ss/125 C).
The summary's `refused: 4` [counts requests with error status](https://github.com/2AMLogic/klayout-tools/blob/1de5c0432aadd774f1d0088b9d3169df8f39766d/src/klayout_tools/sim_set.py#L449-L465).
All four have job IDs and corner results.

## How the requests select the image files

* **Client.** Each [request](../requests/) selects `ihp-sg13g2` and
  `libs.tech/ngspice/models/cornerMOShv.lib`. The [reports](../corners/reports/)
  give `models_lib_sha256_scope: client`. That digest matches the ledger.
  The CMOS5L copy has the same digest, so the hash alone cannot identify the tree. The client
  [forwards the models and options](https://github.com/2AMLogic/klayout-tools/blob/1de5c0432aadd774f1d0088b9d3169df8f39766d/src/klayout_tools/sim_remote.py#L747-L808)
  and [stages the netlist closure](https://github.com/2AMLogic/klayout-tools/blob/1de5c0432aadd774f1d0088b9d3169df8f39766d/src/klayout_tools/sim_staging.py#L507-L545).
  All four `$PDK_ROOT` preload entries appear in `osdi_preload_runner_resolved`
  with reason `env_var`.
* **Worker.** Every `environment.remote.worker_environment.pdk` gives
  root `/opt/pdk`, requested variant `ihp-sg13g2` and `models_staged: false`.
  [Preflight](https://github.com/2AMLogic/klayout-tools/blob/1de5c0432aadd774f1d0088b9d3169df8f39766d/src/klayout_tools/sim_batch_contract_worker.py#L95-L149)
  could not read `SOURCES` (`FileNotFoundError`) and hashes only staged models.
  Both `remote.runner_model_inputs` and `remote.worker_environment.model_inputs`
  are null. The reports name temporary `corner.cir` paths. Unlike the VCO
  archive, the divider archive contains no worker-expanded decks.
* **Resolution.** With no root override, runner 0.9.0
  [searches PDK_ROOT first](https://github.com/2AMLogic/klayout-tools/blob/5dbbad05ff42265c92a6f3d2f20d1bbcd2957d49/src/klayout_tools/pdk.py#L512-L533),
  [joins the library to the variant](https://github.com/2AMLogic/klayout-tools/blob/5dbbad05ff42265c92a6f3d2f20d1bbcd2957d49/src/klayout_tools/sim.py#L5033-L5051)
  and [selects the reported process section](https://github.com/2AMLogic/klayout-tools/blob/5dbbad05ff42265c92a6f3d2f20d1bbcd2957d49/src/klayout_tools/sim_param_file.py#L68-L76).
  It [expands and checks each OSDI path](https://github.com/2AMLogic/klayout-tools/blob/5dbbad05ff42265c92a6f3d2f20d1bbcd2957d49/src/klayout_tools/sim.py#L5148-L5204)
  before emitting `pre_osdi`. These rules point to `/opt/pdk/ihp-sg13g2/libs.tech/ngspice/`.
  The reports cannot independently exclude a fallback if PDK discovery failed there.

## Comparison with #801

At IHP-Open-PDK `5cccb161f7492697cfa52eb14dc03beb00bdca9e`, the selected
[cornerMOShv.lib](https://github.com/IHP-GmbH/IHP-Open-PDK/blob/5cccb161f7492697cfa52eb14dc03beb00bdca9e/ihp-sg13g2/libs.tech/ngspice/models/cornerMOShv.lib)
sections `mos_tt` (25 executions), `mos_ss` (6), `mos_ff` (3), `mos_sf` (2)
and `mos_fs` (2) each include `sg13g2_moshv_mod.lib` and
`sg13g2_svaricaphv_mod.lib`. The former includes `sg13g2_moshv_parm.lib`
in both NMOS and PMOS subcircuits. All four Git blobs match the ledger.
Statistical and mismatch branches and the VCO's resistor and capacitor
libraries are outside this selection.

Independent jobs [`klt-sim-11b2a47361c4`](../../sg13cmos5l-postlayout-pex-pvt/rerun325/pdk-probe/)
and [`klt-sim-9777fe1427c3`](../../sg13cmos5l-postlayout-pex-pvt/rerun326/pdk-probe/)
on this image each measured five of the eight files under the SG13G2 root.
The checker compares full hashes. Prefixes below identify the ledger entries.

| Path under `libs.tech/ngspice/` | SHA-256 prefix | Matches #801 in |
|---|---|---|
| `models/cornerMOShv.lib` | `5a1f862dc304` | Git pin, divider client, both probes |
| `models/sg13g2_moshv_mod.lib` | `d4b348b49499` | Git pin |
| `models/sg13g2_moshv_parm.lib` | `eea5bbed3918` | Git pin |
| `models/sg13g2_svaricaphv_mod.lib` | `1462f67e80da` | Git pin |
| `osdi/psp103.osdi` | `2e4299c46839` | Both probes |
| `osdi/psp103_nqs.osdi` | `839b16448320` | Both probes |
| `osdi/mosvar.osdi` | `25e64a374ab5` | Both probes |
| `osdi/r3_cmc.osdi` | `4fead17bc2e9` | Both probes |

For the other three model files the link is the [image build](../../sg13g2-vco-kvco-table/records/ADDENDUM-002-worker-inputs.md#from-the-vco-jobs-to-the-files-on-the-image).
The provisioner verified artifact SHA-256
`57405c669da987d81afa41e420170a85c108a3d3bc4738bc1085397081ebc28b`
and installed the unchanged release models. The OSDIs are compiled products.
[#801's rebuild](../../sg13g2-vco-kvco-table/testbench/REPLAY-002.md) from
the pinned Verilog-A with OpenVAF-Reloaded v24.0.1mob and target
`sapphirerapids` reproduced all four probe digests.

## Reproduce without a simulation

From the repository root with Git and Python 3.10 or newer, use an existing
IHP-Open-PDK clone containing the pin or fetch it into scratch space.

```bash
pin=$(mktemp -d)
git -C "$pin" init -q
git -C "$pin" remote add origin https://github.com/IHP-GmbH/IHP-Open-PDK
git -C "$pin" fetch --depth=1 --filter=blob:none origin 5cccb161f7492697cfa52eb14dc03beb00bdca9e
python3 -IB sim/sg13g2-divider-repair-reverification/testbench/check_record002_inputs.py "$pin"
```

The [checker](../testbench/check_record002_inputs.py) matches the job IDs
to RECORD-002 and joins each request to its same-stem report. It compares
process, temperature and parameters after exclusions, counting duplicates.
It checks both `netlist_closure` paths and SHA-256s against
the referenced body and [frozen DUT](../netlist-snapshots/divider_chain_repaired.spice).
Those hashes cover the submitted sources. The DUT SHA-256 is
`ecf87d14eebfb0b1c1c3447f56a35048bb2897e4f2a7ea8d6c549023ad505dc6`.
The checker prints each request, job, body, count and status and the full digests
for the pinned models and the SG13G2 entries in both `probe.out` files.
