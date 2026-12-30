# RECORD-016: DR-024 divider with 1 µm between placement groups

The four codes that missed in [RECORD-015](RECORD-015-dr024-extracted-campaign.md)
each count exactly N rising CKIN edges in five consecutive FB periods on the new
extraction. Qualification of the full nine-corner matrices remains open.

## Slow-corner comparison

All four single-unit diagnostics used `mos_ss`, 27 °C, 3.30 V and 1562 MHz.
CKIN and CKIN_VCO share an ideal clock with 80 ps edges. FB and DIVOUT are unloaded.
The collector counts half-supply rising crossings in each complete FB period
inside the interval from `2N/f` through `7.5N/f`.

| N | P5..P0 | RECORD-015, 6 µm gap | This extraction, 1 µm gap |
|---:|:---:|---|---|
| 66 | 000010 | 65, 66, 66, 66, 66 | 66, 66, 66, 66, 66 |
| 75 | 001011 | 74, 76, 75, 74, 76 | 75, 75, 75, 75, 75 |
| 77 | 001101 | 76, 77, 78, 77, 77 | 77, 77, 77, 77, 77 |
| 79 | 001111 | 80, 79, 79, 78, 79 | 79, 79, 79, 79, 79 |

## Endpoint controls and row 11 current

Both controls use `mos_tt`, 27 °C, 1562 MHz and the same unloaded outputs.
The endpoint decks average the draw from VDD_DIV over `2N/f` through `7.5N/f`.
Each power value is that average times the supply voltage for its unit.

| N | Supply (V) | CKIN edges in five FB periods | RECORD-015 current (mA) | Compact current (mA) | Compact power (mW) |
|---:|---:|---|---:|---:|---:|
| 127 | 2.97 | 127, 127, 127, 127, 127 | 2.348 | 2.311 | 6.862 |
| 64 | 3.30 | 64, 64, 64, 64, 64 | 2.575 | 2.528 | 8.343 |

## Physical change

The 46 placement groups in the SG13CMOS5L divider row are now 1 µm apart. Re-running
placement and routing at that spacing reduced total routed wire from 23,675.66 to
21,917.38 µm. The extracted capacitance to substrate fell from 2,044.066 to 1,929.938 fF.
The CK1 route between XD0 and XD1 shortened from 375.355 to 330.355 µm, and XD0's
feedback net `dq` from 88.725 to 73.725 µm. The schematic is the DR-024 design whose
36 endpoints and 576 all-code units passed in [RECORD-014](RECORD-014-dr024-gate-length.md).
`compare_schematic_export.py` found zero differences between the [simulated
snapshot](../netlist-snapshots/divider_chain_tspc_mstg_xd2_lmin.spice) and each
committed divider export (SG13CMOS5L and SG13G2).

| Input | SHA-256 |
|---|---|
| [Composed GDS](../../../layout/sg13cmos5l-pll/reports/20261230-184536-558d9e4a/pll_divider_chain.gds) | `bd41811103f555df14c0733dff683a96e1be0b3dea28ae7ea664c3e982b9ebfe` |
| [Raw extracted SPICE](../../sg13cmos5l-klt-pex-signoff/reports/refresh735/compact-lmin/pll_divider_chain.pex.spice) | `1cc7a6db3180fc3d84bf0b14dea2a6591579d9f17bd48a8972fb6908352638b8` |
| [Production schematic export](../../../design/sg13cmos5l/netlist/divider_chain.spice) | `6eddf71df79b0530137065495168d319a4d5b73da5c944e58c998bc1efe0050e` |

## Fleet coverage

The [612-unit ledger](../corners/pex-dr024-compact/results.csv) records the local and fleet
status separately. Both complete requests rendered and all deck digests matched RECORD-015.
The endpoint submission failed during input upload because the worker lacked the
`batch-runner-submit` profile. Its [shard map](../corners/pex-dr024-compact/detail.batch-shards.json)
lists `klt-sim-dadf1fd12464`, `klt-sim-e5d6c4235409` and `klt-sim-392819628737`.
All three have null launch timestamps. The [submission error](../corners/pex-dr024-compact/detail.submit-error.json)
is `batch_launch_credentials`. The all-code request has no job ID. Both nine-corner
fleet matrices and the row 11 mean over all 36 extracted endpoints remain open in #735.

## Inputs and replay

PDK revisions are `ihp-sg13cmos5l` `f7bca32694fe3d58be0cc7d9df4b9f5db7161a14`
and `ihp-sg13g2` `5cccb161f7492697cfa52eb14dc03beb00bdca9e`.
The frequency bench used ngspice-47 and klt 0.10.15. All eight model libraries and three
OSDI binaries match [RECORD-015's staged inputs](../corners/pex-dr019-lmin/staged_pdk.sha256.csv)
byte for byte. Nominal PEX uses the separate cold-start closure in
[RECORD-019](../../sg13cmos5l-klt-pex-signoff/records/RECORD-019-dr024-compact-divider-nominal-pex.md).

To reproduce the frequency closure from the [cold-start pair](../../README.md#cold-start),
first compile the generic nominal objects as in the
[VCO nominal replay](../../sg13cmos5l-vco-refloorplan/README.md#replay-the-nominal-point).
For this frequency comparison, use a separate copy of the CMOS5L subtree beside the
same pinned SG13G2 sibling. Replace just the two PSP objects in the copy. Compile
`psp103.va` and `psp103_nqs.va` from **the unified tree at f7bca326**, in
`ihp-sg13g2/libs.tech/verilog-a/psp103/`, with OpenVAF-Reloaded v24.0.1mob and LLVM
21.1.8. From that source directory, with `freq_pdk` set to the copied CMOS5L tree:

```sh
for model in psp103 psp103_nqs; do
  openvaf-r -D__NGSPICE__ --target_cpu generic \
    -o "$freq_pdk/libs.tech/ngspice/osdi/$model.osdi" "$model.va"
done
```

From the repo root, set `out` to a fresh scratch directory. The generator verifies the
[staged hashes](../corners/pex-dr024-compact/staged_pdk.sha256.csv) before emitting the decks.
The following reproduces both request manifests and the diagnostic ledger.

```sh
set -eu
bench=sim/sg13cmos5l-divider-max-frequency
archive="$bench/corners/pex-dr024-compact"
dut=sim/sg13cmos5l-klt-pex-signoff/reports/refresh735/compact-lmin/pll_divider_chain.pex.spice
for phase in detail alln; do
  python3 -IB "$bench/testbench/gen_maxfreq_requests.py" "$phase" --pex \
    --dut-snapshot "$dut" --pinned-pdk "$freq_pdk" \
    --expected-manifest "$archive/staged_pdk.sha256.csv" --outdir "$out" \
    --timeout-s 3000 --max-units-per-job 16 --job-timeout-s 3600 --max-workers 8
  cmp "$out/$phase.decks.sha256.csv" "$archive/$phase.decks.sha256.csv"
done
python3 -IB "$bench/testbench/replay_record_012.py" \
  --local-dir "$archive/local" --dut "$dut" > "$out/replayed.csv"
cmp "$out/replayed.csv" "$archive/results.csv"
```

On a fleet-enabled host, submit each rendered request with `klt sim --backend batch`
and score it with `collect_maxfreq.py --comparison-pdk "$archive/staged_pdk.sha256.csv"`
as in [RECORD-012](RECORD-012-dr019-extracted-endpoints.md#fleet-submission-and-replay).
