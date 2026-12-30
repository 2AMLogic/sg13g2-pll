# RECORD-015: nominal PEX of the re-floorplanned VCO for T1 item 7 (#759)

The default VCO generator places `XCDECAP` above the routing channel. Analog
item 7 cites the [nominal PEX envelope](../reports/pex.vco.json) measured on
[layout record 20261229-092856-fae7711e-vco](../../../layout/sg13cmos5l-pll/reports/20261229-092856-fae7711e-vco/record.md).
The input GDS has SHA-256
`405d5a62a705c92daebdd787b46a7b1bef756fd105761c791e98e49b9f351039`.
This supersedes the [RECORD-014 envelope](../reports/refresh356/pex.vco.json)
for GDS `72577aed…5dd30`.

## Measurement

At the single nominal corner (`mos_tt`, 27 °C, 3.3 V, `VCTRL` 1.65 V and band `00`), the CLK period
between rising edges 8 and 9 was **1.41402 ns schematic** and **2.07947 ns
extracted** (+47.061%). The extracted-to-schematic frequency ratio was
**0.680**, below the #759 target of greater than 0.78. The extracted netlist
had SHA-256 `90ae1a13a0acfacdbe59763fbcd5af3756989b5539c0a307e633ca56c341a32d`.
The envelope reports one passing comparison and zero unbiased devices.
The 135-condition PVT grid and divider compatibility are still open.

## Replay

Use klt 0.8.0, KLayout 0.30.12 and ngspice-47. The run used the
`sg13cmos5l` deck and the following cold-start PDK revisions.

- PDK ihp-sg13cmos5l revision `f7bca32694fe3d58be0cc7d9df4b9f5db7161a14`
- PDK ihp-sg13g2 revision `5cccb161f7492697cfa52eb14dc03beb00bdca9e`

Compile the generic OSDI binaries with OpenVAF-Reloaded v24.0.1mob and
LLVM 21.1.8 as in the [cold-start replay](../../sg13cmos5l-vco-refloorplan/README.md#replay-the-nominal-point).
With the pinned klt on PATH and `PDK_ROOT` set to the parent of the two
trees, run the checksum check and measurement from the repository root.

```sh
checksums="$PWD/sim/sg13cmos5l-vco-refloorplan/reports/nominal-models-cold-start.sha256"
(cd "$PDK_ROOT" && sha256sum -c "$checksums") &&
  OMP_THREAD_LIMIT=1 OMP_NUM_THREADS=1 sim/sg13cmos5l-klt-pex-signoff/run-klt-pex.sh vco
```

All 20 checksums matched. The request, testbench and flattened schematic
leg are repository files whose hashes the grader can verify. The periods
and extracted netlist hash reproduce the [independent cold-start measurement](../../sg13cmos5l-vco-refloorplan/records/RECORD-001-nominal-pex-after-refloorplan.md).
