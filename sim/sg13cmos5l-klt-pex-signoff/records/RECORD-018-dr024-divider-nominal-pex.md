# RECORD-018: Nominal PEX of the DR-024 divider

At `mos_tt`, 27 °C, 3.3 V, word `000000` and 100 MHz CKIN, the FB period is **639.637 ns
schematic and 640.005 ns extracted**. Digital T1 item 7 cites the
[nominal PEX envelope](../reports/pex.divider_chain.json). High-frequency results, including the
open misses, are in
[RECORD-015](../../sg13cmos5l-divider-max-frequency/records/RECORD-015-dr024-extracted-campaign.md).

## Inputs

| Input | SHA-256 |
|---|---|
| [Divider export](../../../design/sg13cmos5l/netlist/divider_chain.spice) | `6eddf71df79b0530137065495168d319a4d5b73da5c944e58c998bc1efe0050e` |
| [Flattened schematic leg](../dut/pll_divider_chain.schematic.sp) | `de663b92f581609144233f0a6b61b3e294558032aa3ced49baf855b0efbc77b4` |
| [Composed GDS](../../../layout/sg13cmos5l-pll/reports/20261230-155727-357e023a/pll_divider_chain.gds) | `ecdad0416394ded2e1817037e970ca95034bb73bcea4dfe8152ceaa2a1ee034e` |
| [Extracted DUT](../reports/refresh735/lmin/pll_divider_chain.pex.spice) | `60e7d4e34fd2a09524592ab13f6955236e50ef6fa704e38ff052e8a991f9feba` |

## Physical evidence

The [six-block record](../../../layout/sg13cmos5l-pll/reports/20261230-155727-357e023a/record.md) was built with
`--vco-floorplan locality`, klt 0.8.0. The divider matches 314 devices and 160 nets and passes
curated-deck DRC. The supply and well-tie ERC reports in
[`20261230-155727-357e023a-erc`](../../../layout/sg13cmos5l-pll/reports/20261230-155727-357e023a-erc/) bind to the GDS above with zero
findings. The five companion GDS streams match `20261230-122639-870e62d1` byte for byte.
VCO-only RECORD-016 still supplies analog item 7. RECORD-017's raw extraction stays in
`reports/refresh735/`; this record's is in `reports/refresh735/lmin/`.

Corner coverage: one nominal corner only (`mos_tt`, 27 °C, 3.3 V), `--backend local`, klt 0.8.0,
KLayout 0.30.12, ngspice-47. PDK revisions: `ihp-sg13cmos5l`
`f7bca32694fe3d58be0cc7d9df4b9f5db7161a14`, `ihp-sg13g2` `5cccb161f7492697cfa52eb14dc03beb00bdca9e`. To replay, follow
RECORD-017's commands and compare with the extracted DUT above.
