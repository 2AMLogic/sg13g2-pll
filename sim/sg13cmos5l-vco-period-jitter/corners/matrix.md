# Corner matrix — `sg13cmos5l-vco-period-jitter`

Two tables. The first is the **campaign** (issue #518 steps 4-5), run on the
batch fleet with klt-pinned `trrandom` seeds and recorded in
`../records/RECORD-003-period-jitter-pvt-and-ripple.md`: the seeded 12-point
PVT grid and the 6 row-12 supply-ripple units. The second is the **method**
bench (issue #518 steps 1-3, `../records/RECORD-001-period-jitter-method.md`
and RECORD-002): one corner, the noise-injection model, its calibration
against `.noise`, and the four validation controls. No bound is proposed for
row 8 or row 12 by either; rows 8 and 12 stay `O` under gate R-7.

## Campaign matrix (steps 4-5; generator `../testbench/gen_campaign.py`; RECORD-003)

Ran 2026-12-27 (RECORD-003): the batch runner image carries `klt 0.10.0`,
which honours `options.transient_noise_seed` and echoes
`environment.transient_noise.seed`; `../testbench/extract.py` verified every
unit's echo against its declared seed before writing `pvt_jitter.csv` and
`ripple.csv`. The two earlier parks are history and stay committed as
evidence: `seedgap_probe.txt` (the 2026-11-21 client could not carry the seed
option) and `fleetgap_probe.txt` (the 2026-11-24 runner dropped it; closed by
the runner re-bake, 2AMLogic/2am#8459).

| Axis | Values | Why |
|---|---|---|
| Process (MOS/RES) | `mos_tt`/`res_typ` (27 C), `mos_ss`/`res_wcs` (125 C), `mos_ff`/`res_bcs` (-40 C) | the kvco table's own 3-bundle PVT convention (`sg13cmos5l-vco-kvco-table` RECORD-001); the nominal corner *is* the typ bundle |
| Band code | `00`, `11` | the extremes; `00` continues RECORD-001's reference point |
| VCTRL | 1.5 V, 2.1 V | 1.5 V = RECORD-001 / duty-cycle reference; 2.1 V = the kvco grid's upper-mid point (higher Kvco); 0.3 V is degenerate (band code inert) |
| Supply | 3.3 V | the ratified internal rail (DR-004); the ripple units present the source impedance at this DC |
| Injected amplitude | per-point calibrated sigma (`calibration_pvt.csv`) | the fleet calibration measured a +/-5 % sigma spread across the 12 points; a shared sigma would misstate jitter by the same factor |
| Noise seed | 42..53, one per unit | per-seed citations; the typ/b00/1.5 unit keeps seed 42 = RECORD-001's primary |
| `.tran` | step 10p, stop = 1250/f per unit (kvco-table frequency) | >= 50 startup-skip + 1000 measured crossings + margin at every corner |
| Ripple (row-12 units, at typ/b00/1.5/seed 42) | 10 mV sinusoid at 1 MHz and 100 MHz, Thevenin 7.47066 V behind `R_src` = 3000 ohm, `XCDECAP` retained | one decade either side of the decap record's 10.03 MHz pole; the Thevenin DC keeps the rail at 3.3 V (a bare series `R_src` drops ~4.2 V) while presenting exactly `R_src` to small signals |

Campaign units: 12 seeded PVT units (the `probe` is the typ/b00/1.5 V unit
run alone first as the 1-unit fleet probe, then the other 11 as one
`--batch-set`) + 6 supply-ripple units (baseline, 1 MHz, 100 MHz; each
noise-on at calibrated sigma and noise-off; one `--batch-set`), one
single-unit request each (sigma and seed live in the request's own bytes;
one seed per request is the klayout-tools#7709 contract — `decks[]` requests
ignore `options.transient_noise_seed` entirely). Calibration (fleet jobs
klt-sim-39e7c6d71222 + klt-sim-e86689a78f3b, ngspice-47, PR #566):
`calibration_bias_pvt.csv`, `calibration_pvt.csv`, `campaign_sigma.csv`,
`cal_report_pvt.json`; the reference point reproduces RECORD-001 at committed
CSV precision, and the staged model bytes reproduce RECORD-001's calibration
CSVs byte-identically (RECORD-003, validation item 2). Raw results:
`pvt_jitter.csv`, `ripple.csv`; staged closure `pinned-closure-pvt.csv`;
redacted fleet reports `pvt_probe_report.json`, `pvt_report.json`,
`ripple_report.json`; the local method bridge (structured crossings path vs
RECORD-001's deck `meas` path at the same seed, klt 0.9.3):
`bridge_local_report.json`. Driver: `../testbench/run_pvt.sh` (the local
method replay `run.sh` is unchanged).

## Method matrix (steps 1-3; generator `../testbench/gen_decks.py`; RECORD-001, RECORD-002)

| Axis | Values | Why |
|---|---|---|
| Process (MOS/RES) | `mos_tt` / `res_typ` only | One operating point is sufficient to validate a method |
| Temperature | 27 C only | same |
| Band code | `00` (`B0`=`B1`=0 V) | lowest band: slowest ring, longest startup — the conservative case for the 50-crossing skip |
| VCTRL | 1.5 V | mid-supply operating point, same one `sg13cmos5l-vco-duty-cycle` uses as its `mos_tt` reference point |
| Supply | 3.3 V fixed | the ratified internal rail (DR-004) |
| Noise seed | 42 (primary + rerun), 43, 44 | the seed-repeat and seed-scatter controls |
| Injected amplitude | `0`, `0.5x`, `1x` (calibrated), `2x` sigma | the noise-off and amplitude-scaling controls |
| `.tran` step | 10p, 5p (max-step axis) | the timestep-convergence control; the noise sample interval `ts`=10p is a source parameter held fixed across both |
| Noise sample interval | 10 ps fixed | source parameter, not tied to the solver step (sinc^2 rolloff at the 10 GHz calibration band edge: -0.14 dB) |

Method units (not corners): the calibration stage (`.op`+`.noise`, 1 A
`.ac`, DC transfer), two calibration transients (seeds 42/43) and one
single-unit **batch** probe attempt whose submit refusals (fleet IAM) and
the silently-ignored `options.transient_noise_seed` are captured in
`seedgap_probe.txt`. Raw results: the CSVs beside this file, generated by
`../testbench/run.sh`.
