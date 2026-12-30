# sg13cmos5l-vco-refloorplan

Post-layout check of the `pll_vco` re-floorplan of issue #759
(current layout record `layout/sg13cmos5l-pll/reports/20261230-024900-abed8d59-vco`;
RECORD-001 measured the earlier `20261229-092856-fae7711e-vco`).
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

## Reproduce RECORD-001

The broker comparison and the `nominal-models-f7bca326.sha256` list belong to
RECORD-001's GDS. To replay them, use the files at commit `e69861cf`; its
[comparison envelope](reports/pex.vco.broker-comparison.json) holds the
1.41962 ns schematic and 2.08881 ns extracted periods.

## Submit the 135-condition grid

```sh
PDK_ROOT=/path/to/parent/of/pdk/trees sim/sg13cmos5l-vco-refloorplan/testbench/run.sh WORKDIR
```

The grid uses `klt` on PATH; set `KLT` to an absolute client path to override
it. The fleet needs a klt that offers the `ihp-sg13cmos5l` family (0.8.0 does
not); the committed run used 0.10.16.dev562. Requests name no `pdk_root`: the
client stages the models and OSDI objects under `$PDK_ROOT` to the runner.
`run.sh` waits 600 s for capacity per request. On a busy fleet, add
`--wait-for-capacity <seconds>` to its `klt sim` call.

If units are still missing after `reduce.py`, resubmit only those:

```sh
export PDK_ROOT=/path/to/parent/of/pdk/trees
python3 sim/sg13cmos5l-vco-refloorplan/testbench/topup.py WORKDIR
(cd WORKDIR && klt sim --batch-set topup*.request.json -o out \
    --max-in-flight 8 --capacity-retries 6 --format json > batch-set.json)
python3 sim/sg13cmos5l-vco-refloorplan/testbench/reduce.py --collect WORKDIR
```

Use a fresh `WORKDIR` for each round. `reduce.py` stops on a report whose DUT,
model or OSDI hashes are not those of its arm and of the committed campaign
(`testbench/model-inputs.json`).

`testbench/gen.py` writes the grid of the sibling reference bench
(`2AMLogic/sg13cmos5l-pll` `sim/sg13cmos5l-vco-range` at `d399bc44`) for the
netlists in `netlist-snapshots/34262859/`. `testbench/reduce.py --collect
WORKDIR` copies the reports into `reports/grid-34262859/`, and `reduce.py`
alone rebuilds `corners/grid-34262859-complete/` from them. The committed grid
is complete ([RECORD-004](records/RECORD-004-ring-first-row-pvt-grid-complete.md));
`corners/grid-34262859/` is the earlier partial reduction of
[RECORD-003](records/RECORD-003-ring-first-row-pvt-grid-partial.md).
