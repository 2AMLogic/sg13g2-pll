# sg13cmos5l-vco-refloorplan

Post-layout check of the `pll_vco` re-floorplan of issue #759
(layout record `layout/sg13cmos5l-pll/reports/20261229-092856-fae7711e-vco`).
Results are in [records/](records/).

## Replay the nominal point

Install the [cold-start PDK pair](../README.md#cold-start) for the current
nominal result. The two trees must be siblings so the CMOS5L model symlinks
resolve into SG13G2.

Install the repo's klt pin with `layout/bin/setup-venv.sh`. Compile the CMOS5L
models with OpenVAF-Reloaded v24.0.1mob (Linux x86-64, LLVM 21.1.8).
The archive `openvaf-r-v24.0.1mob-linux-x86_64.tar.gz` has SHA-256
`3297e32f68becf5e0d4709d7f731d7d26f87f88dc136041334677d3ab36279e3`.
From the repository root, with ngspice 47 on PATH, run

```sh
export PDK_ROOT=/absolute/path/to/parent/of/both/pdk/trees
bench="$PWD/sim/sg13cmos5l-vco-refloorplan"
(cd "$PDK_ROOT/ihp-sg13cmos5l/libs.tech/verilog-a" && ./openvaf-compile-va.sh --compile-model-generic)
(cd "$PDK_ROOT" && sha256sum -c "$bench/reports/nominal-models-cold-start.sha256") &&
  OMP_THREAD_LIMIT=1 OMP_NUM_THREADS=1 python3 "$bench/testbench/run_nominal.py"
```

The nominal replay uses `layout/.venv/bin/klt` by default. It copies the
signoff request into a temporary directory and resolves the original testbench,
model libraries and five OSDI binaries for the selected installation. The
measurement and analysis settings come directly from `vco.request.json`.
Set `PEX_WORK` to a scratch directory to retain the extracted netlist and
simulator artifacts after the run.

## Reproduce the original broker periods

For this comparison, take both `ihp-sg13cmos5l` and `ihp-sg13g2` from the same
[IHP-Open-PDK archive at `f7bca326`](https://codeload.github.com/IHP-GmbH/IHP-Open-PDK/tar.gz/f7bca32694fe3d58be0cc7d9df4b9f5db7161a14).
Use the archive checksum in the cold-start instructions and extract the two
subtrees as siblings in a separate `PDK_ROOT`. Repeat the compile and replay
above, checking [`nominal-models-f7bca326.sha256`](reports/nominal-models-f7bca326.sha256).
The [comparison envelope](reports/pex.vco.broker-comparison.json) contains
the resulting 1.41962 ns schematic and 2.08881 ns extracted periods.

## Submit the 135-condition grid

```sh
PDK_ROOT=/path/to/parent/of/pdk/trees sim/sg13cmos5l-vco-refloorplan/testbench/run.sh WORKDIR
```

The grid uses `klt` on PATH. Set `KLT` to an absolute client path to override
either default. With klt 0.8.0 the 600-second capacity wait belongs in each
request. The wrapper writes the batch report to `<workdir>/batch-set.json`
when the client emits one and returns the client's exit status.

`testbench/gen.py` writes the grid of the sibling reference bench
(`2AMLogic/sg13cmos5l-pll` `sim/sg13cmos5l-vco-range` at `d399bc44`) for the
netlists in `netlist-snapshots/`. All five requests pass the klt 0.8.0
batch dry run. Fleet simulation and reduction are pending.
