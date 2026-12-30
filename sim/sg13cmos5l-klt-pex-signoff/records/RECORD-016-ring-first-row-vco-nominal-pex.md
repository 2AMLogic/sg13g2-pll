# RECORD-016: nominal PEX of the ring-first `pll_vco` row for T1 item 7 (#759)

The default VCO generator now places the five switching pairs next to each
other in ring order, with the stage current sources either side of them.
Analog item 7 cites the [nominal PEX envelope](../reports/pex.vco.json)
measured on [layout record 20261230-024900-abed8d59-vco](../../../layout/sg13cmos5l-pll/reports/20261230-024900-abed8d59-vco/record.md).
The input GDS has SHA-256
`34262859ec52a5cbfe7fb3a7556e6b00cf8ccf0fb7bd72b1c3f27378585da8ef`.
This supersedes the [RECORD-015 envelope](../reports/refresh759/pex.vco.json)
for GDS `405d5a62…51039`.

## Measurement

Corner coverage: one nominal corner (`mos_tt`, 27 C, 3.3 V, `VCTRL` 1.65 V,
band `00`). The CLK period between rising edges 8 and 9 was **1.41402 ns
schematic** and **1.66397 ns extracted** (+17.677%). The extracted-to-schematic
frequency ratio is **0.850**, above the #759 target of greater than 0.78. The
extracted netlist has SHA-256
`8a455059825f5d93f4b7da5a6264403cb4a232d0dfeb5afb6822fb08e2a1033f`.
This is one nominal corner and is not a PVT or specification pass.

## Replay

klt 0.8.0, KLayout 0.30.12, ngspice-47, `--backend local`, deck `sg13cmos5l`
(`sha256:5a43b8eb…1738f`), `ihp-sg13cmos5l` revision
`f7bca32694fe3d58be0cc7d9df4b9f5db7161a14` and `ihp-sg13g2` release 0.3.0
(tag commit `5cccb161f7492697cfa52eb14dc03beb00bdca9e`). The model libraries
match [the cold-start sums](../../sg13cmos5l-vco-refloorplan/reports/nominal-models-cold-start.sha256).
The OSDI binaries differ from that list: OpenVAF-Reloaded could not run on this
host (no `libLLVM.so.21.1`), so the worker's installed objects were used
([their sums](../../sg13cmos5l-vco-refloorplan/reports/osdi-host-34262859.sha256)).
With those objects the previous GDS reproduces RECORD-015's two periods to the
printed precision.

```sh
OMP_THREAD_LIMIT=1 OMP_NUM_THREADS=1 sim/sg13cmos5l-klt-pex-signoff/run-klt-pex.sh vco
```
