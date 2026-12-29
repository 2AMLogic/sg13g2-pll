# `sg13g2-lock-detector-ratio` -- WORK IN PROGRESS (issue #762)

No record and no decision record yet. Nothing here supports an outcome claim.

## Candidate

`netlist-snapshots/lock_detector_ratio.spice` (sha256 `cfa49ac8...`, hand-written, not a
schematic export). `ERR` steers a mirrored discharge current; a mirrored pull-up charges `XCW`;
`LOCK` low adds a second pull-up leg (hysteresis). The trip is a current ratio, a fraction of
`T_ref`, and the delay chain is out of the trip path. `XDW`/`XNW` are kept only so row 16's
delay floors stay measurable; whether that is acceptable needs saying in the decision record.
The cost is static bias current (order 75 uA, a hand estimate) and a narrower Schmitt.

## What exists (PDK `5cccb161`, models shipped with each job, `corners/staged_pdk.sha256.csv`)

- **Settled, 3.5 MHz, 135 corners x 2 signs** (`corners/ladder_raw_3p5mhz.csv`,
  `trips_3p5mhz.csv`, job `klt-sim-c51e1f8eaab7`): 174 pass / 0 miss / 96 unresolved /
  0 missing. Unresolved rows have a point still drifting at 20 us (named in `note`); they need
  longer runs. The floor and hysteresis columns use the delay values of
  `../sg13g2-lock-detector-window/corners/fullpvt_delay.csv` (committed cell, **not** re-measured
  on the candidate).
- **Current-balance ESTIMATE only** (`corners/balance_estimate_err_partial.csv`, job
  `klt-sim-340c5bf82169`, hit the 1 h job limit): 95 of 135 corners at all three frequencies;
  assertion 0.135..0.181, release 0.256..0.368 of `T_ref`.
- **Screened alternative, ESTIMATE only** (`balance_estimate_wide_partial.csv`, job
  `klt-sim-6331f928fd6b`, 95 of 135): same currents but steered by `WIDE` (delay left in the trip
  path). At 24.4 MHz assertion is 0.236..0.338. Its 50 MHz numbers are meaningless (both test
  widths are inside the delay, so the line fit is degenerate).

## Still owed

1. Settled 24.4 and 50 MHz ladders over 135 corners (none ran: fleet capacity).
2. The 40 missing estimate corners; delay floors measured on the candidate.
3. Longer reruns of the unresolved 3.5 MHz points.
4. `RECORD-001`, DR-020 (`proposed`), the SG13CMOS5L carry-over statement.

## Resuming

From this directory (`T=../sg13g2-lock-detector-window/testbench/run_tb303.py`):

```bash
python3 testbench/run_tbr.py ladder-build W/sl50_0 50e6 netlist-snapshots/lock_detector_ratio.spice \
  --est corners/balance_estimate_err_partial.csv --shard 0/4     # 24.4e6: 3 shards
python3 $T stage-models W/sl50_0 <ihp-sg13g2 at the pin>
klt sim W/sl50_0/pinned-request/request.json --backend batch --wait-for-capacity 600 \
  -o W/sl50_0/out --report-out W/sl50_0/out/report.json
python3 testbench/run_tbr.py ladder-reduce <raw.csv> <trips.csv> W/sl50_* --delay <delay.csv>
```

Keep `options.max_workers` set (the builder now sets 16): without it units run one at a time.
