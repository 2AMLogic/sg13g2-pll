# RECORD-002: ring-first `pll_vco` row, nominal PEX (#759)

- **Layout record**: `layout/sg13cmos5l-pll/reports/20261230-024900-abed8d59-vco`.
  `pll_vco.gds` sha256
  `34262859ec52a5cbfe7fb3a7556e6b00cf8ccf0fb7bd72b1c3f27378585da8ef`.
  45/45 devices, block DRC clean, LVS `match`.
- **Schematic**: `design/sg13cmos5l/netlist/vco.spice`, unchanged since
  RECORD-001 (git blob at `abed8d59`), with `XCDECAP` 70 x 70 um across
  `VDD_VCO` and `GND_VCO`.
- **PDK**: `ihp-sg13cmos5l` `f7bca32694fe3d58be0cc7d9df4b9f5db7161a14`,
  `ihp-sg13g2` release 0.3.0 (`5cccb161f7492697cfa52eb14dc03beb00bdca9e`).
  Model libraries match
  [the cold-start sums](../reports/nominal-models-cold-start.sha256).
- **Tools**: klt 0.8.0, KLayout 0.30.12 for PEX, ngspice-47, `--backend local`,
  deck `sha256:5a43b8eb...1738f`.
- **Differences from the reference inputs**: the OSDI objects are the worker's
  installed ones ([sums](../reports/osdi-host-34262859.sha256)); `psp103` and
  `psp103_nqs` differ from the cold-start list, because OpenVAF-Reloaded could
  not run here (`libLLVM.so.21.1` missing). On the RECORD-001 GDS these objects
  give the same 1.41402 ns and 2.07947 ns. The sibling bench used klt
  `06e558f0`.

## Result

Corner coverage: one nominal corner (`mos_tt`, 27 C, 3.3 V, `VCTRL` 1.65 V,
band `00`). PVT results are reported separately.

| Layout | schematic ns | full PEX ns | PEX / schematic frequency |
|---|---:|---:|---:|
| RECORD-001 (`405d5a62…`) | 1.41402 | 2.07947 | 0.680 |
| This layout (`34262859…`) | 1.41402 | 1.66397 | **0.850** |

This meets the #759 target of greater than 0.78. The envelope is
[the signoff VCO report](../../sg13cmos5l-klt-pex-signoff/reports/pex.vco.json)
([RECORD-016](../../sg13cmos5l-klt-pex-signoff/records/RECORD-016-ring-first-row-vco-nominal-pex.md)).

## What changed

Only the left-to-right order of the device groups in the signal row. The five
switching pairs now abut in ring order, the stage current sources flank them,
and the bias circuit takes the row ends. `XCDECAP` is unchanged.

| Routing metric | before #761 | RECORD-001 | this layout |
|---|---:|---:|---:|
| First signal track above the row (um) | 72.0 | 7.4 | 7.4 |
| Total routed wire (um) | 13020.60 | 4396.19 | 5553.87 |
| `ring1` routed wire (um) | 526.22 | 75.08 | 64.86 |

## Diagnostics (not layouts)

[`reports/diagnostics-34262859.json`](../reports/diagnostics-34262859.json),
period in ns and netlist/schematic frequency:

| Netlist | period | ratio |
|---|---:|---:|
| full PEX | 1.66397 | 0.850 |
| `VDD_VCO`/`GND_VCO` series R set to 1 mohm | 1.66216 | 0.851 |
| all series R set to 1 mohm | 1.65201 | 0.856 |
| `vco_XCDECAP` removed before extraction | 1.66271 | 0.850 |
| MoM metal excluded from parasitics (klt 0.10.16 dev) | 1.66264 | 0.851 |
| signal-net ground C set to 1 aF | 1.43231 | 0.987 |

On this layout the result does not rest on how the lumped model treats the
capacitor's finger metal or the supply-rail resistance. What remains of the
slowdown is mostly capacitance on the signal nets.

## Limits

- The extractor is a first-order lumped model. Its per-terminal split of rail
  resistance follows device position, not the routed path.
- Divider compatibility of the upper edge is **pending** #735.
