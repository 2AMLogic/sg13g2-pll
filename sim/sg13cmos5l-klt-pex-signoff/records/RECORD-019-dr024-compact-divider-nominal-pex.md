# RECORD-019: Nominal PEX of the compact DR-024 divider

## Inputs

| Input | SHA-256 |
|---|---|
| [Production export](../../../design/sg13cmos5l/netlist/divider_chain.spice) | `6eddf71df79b0530137065495168d319a4d5b73da5c944e58c998bc1efe0050e` |
| [Flattened schematic leg](../dut/pll_divider_chain.schematic.sp) | `de663b92f581609144233f0a6b61b3e294558032aa3ced49baf855b0efbc77b4` |
| [Compact divider GDS](../../../layout/sg13cmos5l-pll/reports/20261230-184536-558d9e4a/pll_divider_chain.gds) | `bd41811103f555df14c0733dff683a96e1be0b3dea28ae7ea664c3e982b9ebfe` |
| [Raw extracted DUT](../reports/refresh735/compact-lmin/pll_divider_chain.pex.spice) | `1cc7a6db3180fc3d84bf0b14dea2a6591579d9f17bd48a8972fb6908352638b8` |

Digital T1 item 7 cites the [nominal PEX envelope](../reports/pex.divider_chain.json).
The [archived RECORD-018 envelope](../reports/refresh735/compact-lmin/pre-compact.pex.divider_chain.json)
retains the previous 6 µm layout result. Analog item 7 cites VCO-only RECORD-016.
The frequency bench stages the raw DUT above verbatim for its
[1562 MHz FB measurements](../../sg13cmos5l-divider-max-frequency/records/RECORD-016-dr024-compact-extracted-divider.md).

## Nominal corner

At `mos_tt`, 27 °C and 3.30 V, the [testbench](../dut/tb_divider_chain.sp)
ties CKIN_VCO to the 100 MHz CKIN source and sets N=64. Both legs measured a
10.000 ns CKIN period. The [request](../requests/divider_chain.request.json)
measures DIVOUT between its first two rising 1.65 V crossings. The period was
639.634 ns on the schematic and 640.006 ns on the extraction (+0.058%).

## Physical evidence

The [six-block record](../../../layout/sg13cmos5l-pll/reports/20261230-184536-558d9e4a/record.md)
uses `--vco-floorplan locality`. The five companion streams compare byte for byte with
`20261230-155727-357e023a`. The divider passes curated-deck DRC and LVS matches 314
devices and 160 nets against the reference flattened from the production export.
The [supply](../../../layout/sg13cmos5l-pll/reports/20261230-184536-558d9e4a-erc/erc.supply-spec.pll_divider_chain.json)
and [well-tie](../../../layout/sg13cmos5l-pll/reports/20261230-184536-558d9e4a-erc/erc.welltie-check.pll_divider_chain.json)
ERC checks each report zero findings. Antenna ratios are unchecked by those specs.

## Reproduction

PDK revisions are `ihp-sg13cmos5l` `f7bca32694fe3d58be0cc7d9df4b9f5db7161a14`
and `ihp-sg13g2` `5cccb161f7492697cfa52eb14dc03beb00bdca9e`.
The [cold-start model hashes](../../sg13cmos5l-vco-refloorplan/reports/nominal-models-cold-start.sha256)
identify the nominal model files and generic OpenVAF-Reloaded 24.0.1mob objects.
The CMOS5L checkout includes generated objects and a link to the separately pinned
SG13G2 sibling, so klt identifies it as dirty.

Using klt 0.8.0, KLayout 0.30.12 and ngspice-47, export `PDK_ROOT` as the parent of
the two cold-start trees. Follow the [RECORD-017 layout command](RECORD-017-dr019-divider-nominal-pex.md#replay).
For the nominal run, set `out` to a fresh directory and run from the repository root:

```sh
set -eu
signoff=sim/sg13cmos5l-klt-pex-signoff
KLT="$PWD/layout/.venv/bin/klt" PEX_WORK="$out" OMP_THREAD_LIMIT=1 OMP_NUM_THREADS=1 \
  "$signoff/run-klt-pex.sh" divider_chain
cmp "$out/pll_divider_chain.pex.spice" "$signoff/reports/refresh735/compact-lmin/pll_divider_chain.pex.spice"
```
