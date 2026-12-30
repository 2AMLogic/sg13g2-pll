# RECORD-015: broker comparison for the 11 µA band 00 low-interval gap (#320)

These measurements use the broker resistor cards. The [pinned replacement
campaign](RECORD-014-issue83-close-gap-rerun.md#pinned-replacement-campaign)
for RECORD-004 remains open under #320.

Only the typical bundle meets both criteria at the historical 11 µA code.
The fast bundle misses the 45° phase-margin floor by **0.655°**. The slow
bundle exceeds the 450 kHz crossover ceiling by **1.931 kHz**. The
original grid reported all three passing. [Original RECORD-004](RECORD-004-issue79-close-band00-low-fref4p5-pm-gap.md) · [Rerun CSV](../corners/results_resized_issue79_finetrim_rerun320.csv)

| Bundle | Resistor section | Temperature (°C) | N | Original crossover (kHz) | Rerun crossover (kHz) | Original PM (°) | Rerun PM (°) | Rerun verdict |
|---|---|---:|---:|---:|---:|---:|---:|---|
| fast | res_bcs | −40 | 127 | 368.6111 | 362.846 | 45.592 | 44.345 | PM fails |
| typ | res_typ | 27 | 114 | 385.1478 | 387.058 | 49.043 | 49.346 | Both pass |
| slow | res_wcs | 125 | 103 | 435.2370 | 451.931 | 53.454 | 54.953 | Crossover fails |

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

**The original environment was not reproduced.** RECORD-004 used
ngspice-47 on arm64 macOS with locally rebuilt `cap_cmomi.osdi` and
`cap_cmomf.osdi`. Its host identity and PDK revisions are unknown.
The new measurements used ngspice-46 on x86-64 Linux with staged broker
objects. The later A/B experiment reproduced the fast/slow differences
by changing model sets on one host. It cannot identify the original Mac's
model bytes. DR-008 and the spec retain their historical citations.
[A/B experiment](RECORD-010-issue330-fast-slow-anchor-offset-cause.md)

## Batch evidence and reproduction

The slow-corner probe `klt-sim-6ccf414a19e7` preceded the three-corner grid
`klt-sim-8682d469bfe8`. Both ran with client klt 0.9.2.dev661+g1de5c0432aad,
runner klt 0.9.0 and ngspice-46. The submission used the broker install
labelled PDK ihp-sg13cmos5l revision `f7bca32694fe3d58be0cc7d9df4b9f5db7161a14`.
Its installed sibling was reported as ihp-sg13g2 revision
`5cccb161f7492697cfa52eb14dc03beb00bdca9e`. The resistor cards that actually
ran match the SG13G2 files in the unified `f7bca326` release. They differ
from the cold-start sibling. The probe and grid contain matching staged
and worker hashes for all seven staged inputs. [Probe report](../reports/sim.rerun320_probe.json) · [Grid report](../reports/sim.rerun320_bundles.batch.json)

From `sim/sg13cmos5l-loop-bandwidth-pm/testbench/`, the grid command was
`klt sim rerun320_bundles.request.json --backend batch --wait-for-capacity 600`.
Run `python3 summarize_rerun320.py --check` to reproduce the four rows from
the archived grid. RECORD-014 gives the shared deck, full probe-first commands
and input hashes. [Broker replay](RECORD-014-issue83-close-gap-rerun.md#broker-comparison-replay)
