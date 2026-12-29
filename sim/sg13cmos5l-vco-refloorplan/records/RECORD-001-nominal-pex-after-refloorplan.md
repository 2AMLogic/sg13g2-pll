# RECORD-001: nominal PEX after the `pll_vco` re-floorplan (#759)

- **Layout record**: `layout/sg13cmos5l-pll/reports/20261229-035409-668b02bd-vco`
  (VCO only). `pll_vco.gds` sha256
  `405d5a62a705c92daebdd787b46a7b1bef756fd105761c791e98e49b9f351039`.
  45/45 devices, block DRC clean, LVS `match`.
- **Schematic**: `design/sg13cmos5l/netlist/vco.spice` at `668b02bd`
  (unchanged from `025fdeaa`); leg `../sg13cmos5l-klt-pex-signoff/dut/pll_vco.schematic.sp`.
  Testbench and request are those of RECORD-014, unchanged.
- **PDK**: PDK ihp-sg13cmos5l revision f7bca32694fe3d58be0cc7d9df4b9f5db7161a14
  (artifact-broker install, per its `.pdk-store.json`).
- **Tools**: klt 0.8.0, KLayout 0.30.14, ngspice-47, `--backend local`,
  deck `sha256:5a43b8eb...1738f`.
- **Changes from the reference comparison**: RECORD-014 used KLayout 0.30.12
  and recorded a different PDK revision attribution. The sibling bench used
  klt `06e558f0`. Models were not edited here.

## Result

Corner coverage: one nominal corner only; no PVT sweep.

Point: `mos_tt`, 27 C, 3.3 V, `VCTRL` 1.65 V, band `00`.
Envelope: [`reports/pex.vco.json`](../reports/pex.vco.json).

| Layout | schematic ns | full PEX ns | PEX / schematic frequency |
|---|---:|---:|---:|
| `20261225-163316-cc8284e2` (RECORD-014) | 1.41962 | 3.60963 | 0.393 |
| this layout | 1.41962 | 2.08881 | **0.680** |

**The #759 target of a ratio greater than 0.78 is not met.**

## Diagnostics (not layouts)

[`reports/diagnostics.json`](../reports/diagnostics.json), same bench.

| Netlist | period ns | schematic / netlist frequency |
|---|---:|---:|
| full PEX | 2.08881 | 0.680 |
| `VDD_VCO`/`GND_VCO` series R set to 1 mohm | 1.84100 | 0.771 |
| `vco_XCDECAP` removed before extraction | 1.84888 | 0.768 |

Neither diagnostic reaches 0.78. The extracted supply-rail series R is
about 150 to 750 ohm per terminal with the capacitor and about 3 to 16 ohm in
a decap-removed scratch extraction of an earlier placement: the lumped model
takes rail R from the merged area and perimeter, including the MoM fingers
(klayout-tools#11794). How much of it is physical is not established. A trial
widening the Metal3 rail trunks to 2 um left the extracted R almost unchanged.

## Not done

- The 135-condition grid. The batch fleet refused launches
  (`batch_no_capacity`), and the submitting client was terminated with shards
  pending; the one schematic fill report it wrote had all 576 units errored.
  No common window and no upper edge are claimed.
- Divider compatibility of the upper edge: **pending** (#735 and the grid).
