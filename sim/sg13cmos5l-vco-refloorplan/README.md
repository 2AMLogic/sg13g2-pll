# sg13cmos5l-vco-refloorplan

Post-layout check of the `pll_vco` re-floorplan of issue #759
(layout record `layout/sg13cmos5l-pll/reports/20261229-035409-668b02bd-vco`).
Results are in [records/](records/).

## Run

```sh
export PDK_ROOT=<parent of ihp-sg13cmos5l/>   # see ../README.md
# Nominal point, one corner, local: from the repository root
python3 sim/sg13cmos5l-vco-refloorplan/testbench/run_nominal.py
# The 135-condition grid, on the batch fleet (NOT yet completed)
sim/sg13cmos5l-vco-refloorplan/testbench/run.sh <workdir>
```

The nominal replay uses `layout/.venv/bin/klt` by default. It copies the
signoff request into a temporary directory and resolves the original testbench,
model libraries and five OSDI binaries for the selected installation. The
measurement and analysis settings come directly from `vco.request.json`.
Set `PEX_WORK` to a scratch directory to retain the extracted netlist and
simulator artifacts after the run.

The grid uses `klt` on PATH. Set `KLT` to an absolute client path to override
either default. With klt 0.8.0 the 600-second capacity wait belongs in each
request. The wrapper writes the batch report to `<workdir>/batch-set.json`
when the client emits one and returns the client's exit status.

`testbench/gen.py` writes the grid of the sibling reference bench
(`2AMLogic/sg13cmos5l-pll` `sim/sg13cmos5l-vco-range` at `d399bc44`) for the
netlists in `netlist-snapshots/`. No grid unit has produced a result yet, so
treat the generator and `run.sh` as unproven, and the collect/analyse step as
still to be written.
