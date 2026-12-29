# RECORD-001: nominal PEX after the `pll_vco` re-floorplan (#759)

- **Layout record**: `layout/sg13cmos5l-pll/reports/20261229-092856-fae7711e-vco`
  (VCO only). `pll_vco.gds` sha256
  `405d5a62a705c92daebdd787b46a7b1bef756fd105761c791e98e49b9f351039`.
  45/45 devices, block DRC clean, LVS `match`.
- **Schematic**: `design/sg13cmos5l/netlist/vco.spice` at `668b02bd`
  (unchanged from `025fdeaa`); leg `../sg13cmos5l-klt-pex-signoff/dut/pll_vco.schematic.sp`.
  Testbench and request are those of RECORD-014, unchanged.
- **PDK**: the [cold-start replay](../README.md#replay-the-nominal-point) uses
  `ihp-sg13cmos5l` revision `f7bca32694fe3d58be0cc7d9df4b9f5db7161a14` and
  `ihp-sg13g2` revision `5cccb161f7492697cfa52eb14dc03beb00bdca9e`.
  [Model library and OSDI SHA-256 sums](../reports/nominal-models-cold-start.sha256)
  cover the resolved files, including targets of the CMOS5L model symlinks.
- **Tools**: klt 0.8.0, KLayout 0.30.14, ngspice-47, `--backend local`,
  deck `sha256:5a43b8eb...1738f`, OpenVAF-Reloaded v24.0.1mob on Linux x86-64.
- **Changes from the reference comparison**: RECORD-014 used KLayout 0.30.12
  and recorded a different PDK revision attribution. The sibling bench used
  klt `06e558f0`.

## Result

Corner coverage: one nominal corner only; no PVT sweep.

Point: `mos_tt`, 27 C, 3.3 V, `VCTRL` 1.65 V, band `00`.
Replay envelope: [`reports/pex.vco.json`](../reports/pex.vco.json).

| Layout and model installation | schematic ns | full PEX ns | PEX / schematic frequency |
|---|---:|---:|---:|
| `20261225-163316-cc8284e2` (RECORD-014) | 1.41962 | 3.60963 | 0.393 |
| Re-floorplan with the cold-start PDK pair | 1.41402 | 2.07947 | **0.680** |
| Re-floorplan with the [broker comparison inputs](../README.md#reproduce-the-original-broker-periods) | 1.41962 | 2.08881 | **0.680** |

Both replays extracted the same netlist SHA-256
`90ae1a13a0acfacdbe59763fbcd5af3756989b5539c0a307e633ca56c341a32d`.
The separate broker comparison replay has its own
[model library and OSDI SHA-256 sums](../reports/nominal-models-f7bca326.sha256).
It reproduced both periods in the original
[broker envelope](https://github.com/2AMLogic/sg13g2-pll/blob/45ecf8c0c0bd1bb0fbea55a66a05acf5143fee0f/sim/sg13cmos5l-vco-refloorplan/reports/pex.vco.json)
to its reported precision. The original run recorded the broker installation's
`f7bca326` revision label. Its artifact digest and file checksums are unavailable.

**The 0.680 ratio falls short of the #759 target of greater than 0.78.**

## Diagnostics (not layouts)

[`reports/diagnostics.json`](../reports/diagnostics.json) records the original
broker run of the same bench.

| Netlist | period ns | netlist / schematic frequency |
|---|---:|---:|
| full PEX | 2.08881 | 0.680 |
| `VDD_VCO`/`GND_VCO` series R set to 1 mohm | 1.84100 | 0.771 |
| `vco_XCDECAP` removed before extraction | 1.84888 | 0.768 |

The frequency ratio is the schematic period divided by the netlist period.
Neither diagnostic reaches 0.78. For this placement, the `RVDD_VCO_t*` and
`RGND_VCO_t*` series resistors span 17.36–578.67 ohm per terminal in
[`layout-full.spice`](../netlist-snapshots/layout-full.spice) (74 terminals)
and 0.48–18.22 ohm after capacitor removal in
[`layout-nodecap.spice`](../netlist-snapshots/layout-nodecap.spice) (72 terminals).

The earlier scratch placement gave about 150 to 750 ohm with the capacitor
and about 3 to 16 ohm after removal. The lumped model takes rail R from the
merged area and perimeter, including the MoM fingers (klayout-tools#11794).
How much of it is physical is not established. A trial widening the Metal3
rail trunks to 2 um left the extracted R almost unchanged.

## Not done

- The 135-condition grid. The batch fleet refused launches
  (`batch_no_capacity`), and the submitting client was terminated with shards
  pending; the one schematic fill report it wrote had all 576 units errored.
  No common window and no upper edge are claimed.
- Divider compatibility of the upper edge: **pending** (#735 and the grid).
