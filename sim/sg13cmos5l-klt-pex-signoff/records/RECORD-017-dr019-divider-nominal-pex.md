# RECORD-017: Nominal PEX of the DR-019 divider

At the nominal `mos_tt` corner, 27 °C, 3.3 V, word `000000` and 100 MHz CKIN, the FB period
was **640.011 ns schematic and 640.000 ns extracted**. The measured input period
was 10.000 ns on both legs. Digital T1 item 7 cites the [nominal PEX envelope](../reports/pex.divider_chain.json).
[RECORD-012](../../sg13cmos5l-divider-max-frequency/records/RECORD-012-dr019-extracted-endpoints.md) gives the high-frequency counts and divider-domain power.

| Input | SHA-256 |
|---|---|
| [Current divider export](../../../design/sg13cmos5l/netlist/divider_chain.spice) | `38d700beef5fe89011d398b9cf34fd32a25e2c93d65fe20843bad01cd9e92d4c` |
| [Flattened schematic leg](../dut/pll_divider_chain.schematic.sp) | `628499f3ebdd2279325efa4e52ace48f348346c8ea143b380426fe6318a94088` |
| [Composed GDS](../../../layout/sg13cmos5l-pll/reports/20261230-122639-870e62d1/pll_divider_chain.gds) | `b3b06e8f0053de86fd7ad38f0d6524c1c02bf98564cef242df06509f78c895ca` |
| [Extracted DUT used verbatim in the frequency bench](../reports/refresh735/pll_divider_chain.pex.spice) | `c07fceff47c85e402336c1498d330f2a4913bb891b87392a2b53b48aecd0c6b5` |

## Physical evidence

The [six-block record](../../../layout/sg13cmos5l-pll/reports/20261230-122639-870e62d1/record.md) compares the divider
to a reference derived from the export. LVS matched all 314 devices and 160 nets.
All 46 placement groups and the composed divider passed curated-deck DRC.
The [supply](../../../layout/sg13cmos5l-pll/reports/20261230-122639-870e62d1-erc/erc.supply-spec.pll_divider_chain.json) and
[well-tie](../../../layout/sg13cmos5l-pll/reports/20261230-122639-870e62d1-erc/erc.welltie-check.pll_divider_chain.json)
reports bind to the GDS digest above. Each reports zero ERC findings. VDD_DIV and VSS
each form one island and the pfet-row n-well tie is checked.

The five companion GDS streams compare byte-for-byte with
`20261225-163316-cc8284e2`. The full record uses the locality VCO floorplan.
The independently measured VCO-only [RECORD-016](RECORD-016-ring-first-row-vco-nominal-pex.md)
continues to supply analog item 7. The [sized-divider envelope](../reports/refresh735/pre-dr019.pex.divider_chain.json)
preserves the previous digital measurement.

## Replay

PDK revisions: `ihp-sg13cmos5l` `f7bca32694fe3d58be0cc7d9df4b9f5db7161a14`
and `ihp-sg13g2` `5cccb161f7492697cfa52eb14dc03beb00bdca9e`.
klt 0.8.0, KLayout 0.30.12 and ngspice-47. The model libraries and six generic
OpenVAF-Reloaded 24.0.1mob OSDI objects match all 20 [cold-start hashes](../../sg13cmos5l-vco-refloorplan/reports/nominal-models-cold-start.sha256).
The PEX envelope reports the CMOS5L tree as dirty because its sibling SG13G2
model path was linked to the separately pinned checkout. The staged content
hashes identify the exact bytes used by the simulator.

From the repository root, with the layout venv installed, `PDK_ROOT` naming the
parent of the two pinned trees and `out` naming a fresh output directory:

```sh
layout/.venv/bin/python layout/bin/pll_cmos5l_layout.py \
  --netlist-dir design/sg13cmos5l/netlist --out-dir "$out" \
  --klt "$PWD/layout/.venv/bin/klt" --pdk ihp-sg13cmos5l --deck sg13cmos5l \
  --pdk-root "$PDK_ROOT" --vco-floorplan locality
layout/.venv/bin/klt erc "$out/pll_divider_chain.gds" layout/sg13cmos5l-pll/erc-supply-spec.json --format json
layout/.venv/bin/klt erc "$out/pll_divider_chain.gds" layout/sg13cmos5l-pll/erc-welltie-check-spec.json --format json
KLT="$PWD/layout/.venv/bin/klt" PEX_WORK="$out/pex" OMP_THREAD_LIMIT=1 OMP_NUM_THREADS=1 \
  sim/sg13cmos5l-klt-pex-signoff/run-klt-pex.sh divider_chain
cmp "$out/pex/pll_divider_chain.pex.spice" sim/sg13cmos5l-klt-pex-signoff/reports/refresh735/pll_divider_chain.pex.spice
```

The nominal runner selects the published GDS through the manifest. Both ERC
commands also report unchecked antenna ratios under the supplied ERC specs
(klt exit 4). Their ERC findings and rule coverage are retained in the JSON.
