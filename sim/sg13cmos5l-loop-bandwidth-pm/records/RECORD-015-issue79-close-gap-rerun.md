# RECORD-015: pinned-model rerun of the 11 µA band 00 low-interval gap (#320)

RECORD-004 reproduces on the cold-start resistor cards. All three bundles
meet the 450 kHz crossover ceiling and the 45° phase-margin floor at the
historical 11 µA code. Crossover agrees with the original within 6 Hz and
phase margin within 0.001°. [Original RECORD-004](RECORD-004-issue79-close-band00-low-fref4p5-pm-gap.md) · [Pinned CSV](../corners/results_resized_issue79_finetrim_rerun320_pinned.csv)

| Bundle | Resistor section | Temperature (°C) | N | Original crossover (kHz) | Pinned crossover (kHz) | Original PM (°) | Pinned PM (°) | Pinned verdict |
|---|---|---:|---:|---:|---:|---:|---:|---|
| fast | res_bcs | −40 | 127 | 368.6111 | 368.616 | 45.592 | 45.592 | Both pass |
| typ | res_typ | 27 | 114 | 385.1478 | 385.151 | 49.043 | 49.043 | Both pass |
| slow | res_wcs | 125 | 103 | 435.2370 | 435.243 | 53.454 | 53.455 | Both pass |

The fast bundle's phase margin is 0.592° above the floor.

## Broker comparison

An earlier run of the same deck on the broker resistor cards
(`klt-sim-6ccf414a19e7`, then `klt-sim-8682d469bfe8`) failed two points:

| Bundle | Broker crossover (kHz) | Broker PM (°) | Broker verdict |
|---|---:|---:|---|
| fast | 362.846 | 44.345 | PM fails |
| typ | 387.058 | 49.346 | Both pass |
| slow | 451.931 | 54.953 | Crossover fails |

Those rows are not the replacement evidence. They show how far the loop moves
when the resistor model set changes: the filter meets both criteria on the
pinned cards with margins that the broker cards can use up.
[Broker CSV](../corners/results_resized_issue79_finetrim_rerun320.csv) ·
[A/B experiment](RECORD-010-issue330-fast-slow-anchor-offset-cause.md)

## DUT and scope

The DUT is `netlist-snapshots/loop_filter_resized.spice` at the original
commit `a724ddd`, SHA-256
`5c8293087b5867fbeec32552a57ce54aa4e5a1b3572e7da86cacc874f921843a`.
The grid uses the original low-interval Kvco and N for each bundle at
a 4.5 MHz reference. Its ideal transconductor takes the original
`mos_ff` / `mos_tt` / `mos_ss` UP currents at 3.3 V and 1.65 V output.
The rerun covers the final code at the three specified corners. The
intermediate-code scan and the pump-current measurements are separate
evidence. #231 covers the latter. [Original rows](../corners/results_resized_issue79_finetrim.csv) · [Pump inputs](../../sg13cmos5l-cp-icp-trim/corners/results_issue79_finetrim.csv)

**The original host was not reproduced, though its figures were.** RECORD-004
used ngspice-47 on arm64 macOS with locally rebuilt `cap_cmomi.osdi` and
`cap_cmomf.osdi`. Its host identity and PDK revisions remain unknown.
The new measurements used ngspice-47 on x86-64 Linux.

## Batch evidence and reproduction

The pinned slow-corner probe `klt-sim-9c9936562bf6` preceded the pinned grid
`klt-sim-115ade96ec77`. Tool versions: client klt
0.10.17.dev176+gc5ec5c2239c1, runner klt 0.10.9, ngspice-47. PDK pins:
ihp-sg13cmos5l `f7bca32694fe3d58be0cc7d9df4b9f5db7161a14` and ihp-sg13g2
`5cccb161f7492697cfa52eb14dc03beb00bdca9e`, identified by library hashes.
[Probe report](../reports/sim.rerun320_pinned_probe.json) · [Grid report](../reports/sim.rerun320_pinned_bundles.batch.json) ·
[Method, model identity and replay commands](RECORD-014-issue83-close-gap-rerun.md#pinned-model-identity)
