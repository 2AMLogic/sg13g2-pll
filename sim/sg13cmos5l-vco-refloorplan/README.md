# sg13cmos5l-vco-refloorplan

Post-layout check of the `pll_vco` re-floorplan of issue #759
(layout record `layout/sg13cmos5l-pll/reports/20261229-035409-668b02bd-vco`).
Results are in [records/](records/).

## Run

```sh
export PDK_ROOT=<parent of ihp-sg13cmos5l/>   # see ../README.md
# Nominal point, one corner, local: from the repository root
layout/.venv/bin/klt pex \
  layout/sg13cmos5l-pll/reports/20261229-035409-668b02bd-vco/pll_vco.gds \
  sim/sg13cmos5l-klt-pex-signoff/requests/vco.request.json \
  --deck sg13cmos5l --top pll_vco --pdk ihp-sg13cmos5l --pdk-root "$PDK_ROOT" \
  --pins B0,B1,CLK,GND_VCO,VCTRL,VDD_VCO --backend local --format json
# The 135-condition grid, on the batch fleet (NOT yet completed)
sim/sg13cmos5l-vco-refloorplan/testbench/run.sh <workdir>
```

`testbench/gen.py` writes the grid of the sibling reference bench
(`2AMLogic/sg13cmos5l-pll` `sim/sg13cmos5l-vco-range` at `d399bc44`) for the
netlists in `netlist-snapshots/`. No grid unit has produced a result yet, so
treat the generator and `run.sh` as unproven, and the collect/analyse step as
still to be written.
