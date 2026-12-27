# RECORD-003: seeded PVT period-jitter campaign (12 units) and the row-12 supply-ripple units (6) on the batch fleet — a white-thermal floor per operating point, with the deterministic ripple modulation separated from the random jitter

- **Slug**: `sg13cmos5l-vco-period-jitter`
- **Issue**: #518 (steps 4-5; Part of #16; the row 8 / row 12 method gap, R-7 in
  `spec/target-spec.md`). Append-only: `RECORD-001-period-jitter-method.md`,
  `RECORD-002-calibration-devices-split.md` and every `../corners/*.csv` they cite are
  unedited. This record adds `../corners/pvt_jitter.csv`, `../corners/ripple.csv`,
  `../corners/pinned-closure-pvt.csv` and the redacted fleet reports
  `../corners/{pvt_probe,pvt,ripple}_report.json`. **No bound is proposed for row 8
  or row 12**, and no row status changes: the numbers below are the RECORD-001
  white-thermal floor measured at every campaign operating point, not spec figures.
- **Claim under test**: that the RECORD-001 method, run as a seeded fleet campaign,
  yields a citable per-unit period-jitter figure (rms, peak-to-peak, percent of
  period, with seed, sample count and confidence interval) at each of the 12
  campaign points (3 PVT bundles x 2 band codes x 2 `VCTRL`), and that the row-12
  supply-ripple unit separates the deterministic period modulation of a small
  sinusoidal supply ripple from the random jitter. R-7's second gate — a
  post-layout supply source impedance — is not addressed: the ripple units use the
  decap record's illustrative `R_src` = 3000 ohm at schematic level.
- **DUT**: the frozen `../netlist-snapshots/vco.spice` (commit `c62d98c9`, file sha256
  `1b99c6dee825b3d8b7c19b39a8a204f6a253e726999e7d3aab7c30b8aa81d519`), the same
  snapshot RECORD-001 and RECORD-002 bind to. `XCDECAP`-stripped into the 12 PVT
  units (ideal rail) and retained in the 6 ripple units, exactly as
  `../testbench/gen_campaign.py` derives them. **The live design has moved on**: at
  `origin/main` `ba2c0877`, `design/sg13cmos5l/netlist/vco.spice` (commit
  `3998bb9e`, PR #354) replaces `XBUF1 ring1 bufmid VDD_VCO GND_VCO inv2x_hv` with
  the feedback pair `XMBP1 bufmid ring1 VDD_VCO VDD_VCO sg13_hv_pmos w=8.5u l=0.5u`
  and `XMBN1 bufmid ring1 GND_VCO GND_VCO sg13_hv_nmos w=4u l=0.5u`; every other
  non-comment line is identical to the snapshot (diffed 2026-12-27). The numbers
  below therefore describe the pre-#354 first buffer; a later run on the new
  buffer is a new record, not an edit of this one.
- **Tools**: client `klt 0.10.14.dev890+g7f510ae0cc2a` (dispatch worker;
  `provenance.klt_reinstall_spec` in every report), batch runner `klt 0.10.0`
  (`runner_compatibility: match`, `runner_request_features.status: supported` for
  `options.ngspice_init`, `corners.units`, `options.osdi_preload`,
  `options.stage_model_inputs`), `ngspice-47` on both sides (runner
  `/usr/local/bin/ngspice`, binary sha256
  `b53a1e335ff21d2f323fcc433dc74e6d3f28f8e1004ed3525c8511c3cf784c9e`; the client's
  local `/home/ubuntu/.local/bin/ngspice` is the `ngspice-47p1` KLU build, which
  the reports flag as `engine_build_comparison: mismatch` — a banner difference
  the probe below shows to be immaterial at 1e-9). Local checks: `klt
  0.10.14.dev890+g7f510ae0cc2a` on the local backend with the same `ngspice-47p1`.
  18/18 fleet units `pass` (12 PVT + 6 ripple; 113 to 507 s corner runtime on `m6i.4xlarge` Spot), every unit's seed echo verified by `../testbench/extract.py` against the declared seed.
- **PDK revisions**: PDK ihp-sg13cmos5l revision
  f7bca32694fe3d58be0cc7d9df4b9f5db7161a14 — `sim/README.md`'s `PDK-PIN
  ihp-sg13cmos5l`. Every job's model bytes were staged from the dispatch worker's
  `~/share/pdk/ihp-sg13cmos5l`, the artifact-broker install labelled with that
  revision (`.pdk-store.json` `version`, artifact sha256
  `3195ba7f3a74e91fc4eced64102c9d61b00d8eadcf5e795d36d926d40ab4ad31`, synced
  2026-11-23T06:49Z): the campaign closure is 13 model libraries and 5 OSDI
  objects, each sha256 in `../corners/pinned-closure-pvt.csv` (every PVT unit
  stages the 12 CMOS libraries and 4 OSDI objects; the ripple units add
  `cap_cmomi.lib`/`cap_cmomi.osdi` for the retained `XCDECAP`), shipped with
  each job through `options.stage_model_inputs` so the runner's own `/opt/pdk`
  was never read (`pdk_stamp_comparison: {"basis": "staged_model_inputs",
  "status": "match"}`, `models_staged: true`, `host_resolved` empty per unit).
  Two disclosures about that tree, both measured 2026-12-27: (a) the broker
  install carries regular copies of the shared model cards and OSDI objects
  where the pin's own tree tracks symlinks into the sibling SG13G2 tree, and
  those copies differ from the sibling's `0.3.0` install in 8 of the 12 shared
  libraries and all 4 shared OSDI objects (`cap_cmomi` is CMOS5L-only) — this
  run's closure resolved nothing into the sibling tree, so this record claims
  no `ihp-sg13g2` revision for those bytes; (b) each report's
  `runner_model_inputs` are byte-identical to the sources for every leaf file
  (all OSDI objects and the include-free libraries), and the 4 libraries that
  carry `.include` lines (`cornerMOShv.lib`, `cornerRES.lib`,
  `sg13g2_moshv_mod.lib`, `sg13g2_moshv_mod_mismatch.lib`) differ only by klt's
  include-target rewrite.
  What licenses the tree for this record is the measured equivalence below, not
  its label.
- **Reproduce**:

  ```
  PINNED_PDK=$PINNED_PDK PDK_ROOT=$PDK_ROOT PDK=ihp-sg13cmos5l WORK=<dir outside the repo> \
      sim/sg13cmos5l-vco-period-jitter/testbench/run_pvt.sh --skip-cal
  ```

  with `PINNED_PDK` an `ihp-sg13cmos5l` tree at the pin above. `--skip-cal`
  reuses the committed `../corners/campaign_sigma.csv` (the PR #566 fleet
  calibration, jobs klt-sim-39e7c6d71222 + klt-sim-e86689a78f3b); drop it to
  rerun the per-point calibration first. Pre-set `WORK`: otherwise the testbench
  preamble deletes the scratch tree on exit and the reports that carry the job
  ids and tool versions are lost. Every `klt sim` call passes
  `--wait-for-capacity 600` (host rule); the `--batch-set` calls run from the
  requests' own directory because klt 0.10.x resolves member paths against the
  CWD after stripping their common parent (the 0.9.3 client the ladder was
  written against took absolute paths from any CWD; the committed
  `run_pvt.sh` now `cd`s).

- **Corner coverage**: 12 PVT points — bundles `typ` (`mos_tt`/`res_typ`, 27 C),
  `slow` (`mos_ss`/`res_wcs`, 125 C), `fast` (`mos_ff`/`res_bcs`, -40 C) x band
  codes `00`/`11` x `VCTRL` 1.5 V/2.1 V at 3.3 V — plus 6 ripple units at the
  RECORD-001 reference point (`typ`, band `00`, `VCTRL` 1.5 V). The supply axis
  is fixed at the ratified 3.3 V rail (DR-004) and the band-code and `VCTRL`
  axes take their extremes only; `../corners/matrix.md` states why (0.3 V is
  degenerate; the kvco table's own 3-bundle convention). No Monte Carlo: the
  `Stat` kind of row 8 is met here by one seeded noise realization per point
  (1000 periods), not by a device-mismatch population.

## Noise injection model, as run

Unchanged from RECORD-001: per ring stage, one aggregate equivalent white
thermal channel-noise current source from the stage output node to GND,
`inj<K> ring<K> 0 dc 0 trrandom(2, 1e-11, 0, sigma)` — Gaussian, zero mean,
sample interval `ts` = 10 ps (a source parameter, not the solver step), replayable
through `.control setseed`. Two things differ from RECORD-001's single-corner
run:

1. **`sigma` is per operating point.** Each unit carries the calibrated sigma of
   its own (bundle, band code, `VCTRL`) point from `../corners/campaign_sigma.csv`
   (fleet `.noise`/`.ac` calibration on the single linear-biased `vco_stage`,
   RECORD-001's circuit; sigma spans 7.49153e-07 A at slow/00/1.5 V to
   8.22837e-07 at fast/11/2.1 V, a +/-5 % spread — a shared nominal sigma would
   misstate the jitter by the same factor). The reference point reproduces
   RECORD-001's 7.68923e-07 at committed CSV precision.
2. **The seed is klt's, not the deck's.** Each unit is a single-unit structured
   request carrying `options.transient_noise_seed`; klt composes `setseed <N>`
   first in each corner's `.control` block and echoes
   `environment.transient_noise.seed` in the report (its
   `reproducibility_note` names the mechanism). Seeds are 42..53 in (bundle,
   band, `VCTRL`) order, so the `typ`/`00`/1.5 V unit keeps RECORD-001's seed 42;
   the six ripple units all use seed 42 because the deterministic/random
   separation below differences seed-matched runs. `../testbench/extract.py`
   verifies every member's echoed seed against `../pvt/units.csv` and refuses an
   unseeded or mismatched unit; no `trnoise` source exists in the bench (a 1/f
   term would need one and would not be replayable).

**What the model leaves out** is RECORD-001's list, unchanged: flicker noise
(11 % of the calibration rms even from 100 kHz, excluded by construction), the
`vco_bias` network's own noise, the output buffer pair, resistor noise, substrate
and supply noise, and device mismatch; the aggregation at the stage output is
calibrated at a linear-region DC bias and applied to the switching ring, and the
white ZOH source injects a small out-of-band (> 10 GHz) excess. Every figure
below is therefore a **floor**.

## Validation before the grid

1. **Fleet probe = seed bridge = model-bytes bridge.** The 1-unit probe (the
   `typ`/`00`/1.5 V, seed 42 campaign unit alone) ran first as job
   `klt-sim-ae6c5505ab31` (`m6i.4xlarge`, Spot, elapsed 277 s, corner runtime
   222.3 s). The collected report echoes `environment.transient_noise.seed = 42`
   and names the five `trrandom` sources; the client's seed-echo check passed.
   Its 1246 rising 50 %-crossings of `v(clk)`, reduced through the structured
   crossings path (50 skipped, 1000 measured), give mean period
   **1.533008707e-09 s** and rms **4.643142001e-13 s** (peak-to-peak
   2.694092323e-12 s) against RECORD-001's committed `ring_s42_t10p` row
   1.533008707e-09 / 4.643141996e-13 / 2.694e-12: relative differences -2.9e-10
   (mean) and +1.1e-9 (rms), i.e. the ~1e-9 rawfile-rounding agreement the
   previous local bridge (`../corners/bridge_local_report.json`, klt 0.9.3, the
   legacy tree) had already shown. This is the crossings-vs-`meas` precision
   check and, because RECORD-001 ran on the legacy `607e18d4` tree, also the
   demonstration that today's staged bytes are equivalent for this circuit at
   this operating point.
2. **Staged bytes reproduce the committed calibration.** On the dispatch worker
   (local backend, single corner — the host rule's sanctioned probe), the
   `bias_op` and `cal_*` decks of `../testbench/run.sh` run against the same
   broker tree extracted `VBP = 1.771691809e+00`, `VBN = 1.341320542e+00` and
   `sigma = 7.68923e-07`, and `extract.py` wrote `calibration_bias.csv`,
   `calibration_noise.csv`, `calibration_fit.csv` and `calibration_devices.csv`
   **byte-identical** (`cmp`, exit 0) to the committed files — RECORD-002's
   stop-and-report criterion met, so the campaign sigmas and the campaign units
   read the same model bytes.
3. **Local bridge probe, attempted and stopped.** `run_pvt.sh`'s step 3a (the
   same probe on the local backend) was started and abandoned after 18.5 min
   under a host load average of ~50 on 16 vCPU (the 2026-11-24 run took 364 s);
   on a shared dispatch worker the single-corner check is item 1's job, and no
   number from the stopped run is used.
4. **Four method controls** (noise-off, timestep halving, amplitude scaling,
   seed repeat and scatter) are RECORD-001's and are not rerun here; the ripple
   units' noise-off twins re-exercise the noise-off control at the reference
   point on the fleet (below).

## Results: the seeded PVT campaign

`../corners/pvt_jitter.csv`, reduced by `../testbench/extract.py campaign` from the probe report and the pvt batch-set report. Per unit: 50 startup crossings skipped, the next **1000** rising 50 %-of-rail crossings of the buffered `clk` output differenced, `.tran` step 10 ps, `ts` = 10 ps, `set numdgt=12`. The 95 % interval on the rms is the chi-square interval of the 1000-period sample (RECORD-001's `chi2_bounds`); the last two columns check the startup exclusion (first-vs-second 500-period means).

| Unit (seed) | mos / res / T | band | VCTRL | sigma (A) | f (MHz) | mean period (ps) | rms jitter (fs) | 95 % CI (fs) | p-p (fs) | % of period | first/last 500 (ppm) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `probe` (42) | mos_tt / res_typ / 27 C | 00 | 1.5 V | 7.68923e-07 | 652.31 | 1533.008707 | 464.3 | [444.8, 485.6] | 2694 | 0.030288 | -7.1 |
| `pvt_fast_b00_v1p5` (50) | mos_ff / res_bcs / -40 C | 00 | 1.5 V | 7.60455e-07 | 745.31 | 1341.719704 | 341.6 | [327.3, 357.3] | 2213 | 0.025461 | +18.2 |
| `pvt_fast_b00_v2p1` (51) | mos_ff / res_bcs / -40 C | 00 | 2.1 V | 7.62987e-07 | 900.10 | 1110.987179 | 273.9 | [262.4, 286.5] | 1724 | 0.024657 | -10.6 |
| `pvt_fast_b11_v1p5` (52) | mos_ff / res_bcs / -40 C | 11 | 1.5 V | 7.70677e-07 | 1001.22 | 998.779460 | 226.5 | [217.0, 236.9] | 1431 | 0.022676 | +10.6 |
| `pvt_fast_b11_v2p1` (53) | mos_ff / res_bcs / -40 C | 11 | 2.1 V | 8.22837e-07 | 1355.10 | 737.953313 | 159.4 | [152.7, 166.7] | 1056 | 0.021602 | -2.3 |
| `pvt_slow_b00_v1p5` (46) | mos_ss / res_wcs / 125 C | 00 | 1.5 V | 7.49153e-07 | 569.60 | 1755.612111 | 607.8 | [582.3, 635.7] | 3351 | 0.034620 | +20.6 |
| `pvt_slow_b00_v2p1` (47) | mos_ss / res_wcs / 125 C | 00 | 2.1 V | 7.58249e-07 | 677.93 | 1475.071488 | 502.5 | [481.4, 525.5] | 3256 | 0.034063 | +17.9 |
| `pvt_slow_b11_v1p5` (48) | mos_ss / res_wcs / 125 C | 11 | 1.5 V | 7.65053e-07 | 728.05 | 1373.527365 | 452.7 | [433.7, 473.5] | 3498 | 0.032958 | +2.2 |
| `pvt_slow_b11_v2p1` (49) | mos_ss / res_wcs / 125 C | 11 | 2.1 V | 8.05964e-07 | 958.36 | 1043.452092 | 300.8 | [288.2, 314.6] | 2141 | 0.028826 | -6.3 |
| `pvt_typ_b00_v2p1` (43) | mos_tt / res_typ / 27 C | 00 | 2.1 V | 7.66783e-07 | 785.93 | 1272.377754 | 359.2 | [344.2, 375.7] | 2024 | 0.028234 | +7.4 |
| `pvt_typ_b11_v1p5` (44) | mos_tt / res_typ / 27 C | 11 | 1.5 V | 7.71505e-07 | 860.73 | 1161.803726 | 318.3 | [305.0, 332.9] | 2023 | 0.027400 | +12.1 |
| `pvt_typ_b11_v2p1` (45) | mos_tt / res_typ / 27 C | 11 | 2.1 V | 8.15663e-07 | 1164.04 | 859.079655 | 218.6 | [209.4, 228.6] | 1633 | 0.025442 | -14.9 |

Across the 11 campaign units (the `probe` row is the `typ`/`00`/1.5 V unit's own fleet run, listed first and not double-counted): rms period jitter **159.4 to 607.8 fs**, i.e. **0.0216 to 0.0346 % of period**, peak-to-peak 1056 to 3498 fs, at ring frequencies of 570 to 1355 MHz. Every first-vs-second 500-period mean difference is within 20.6 ppm, so the 50-crossing skip removes the startup transient at every point. Each unit's 95 % CI is about +/-4.5 % of its rms (1000 samples); the spread across points is larger than that where it appears, and is reported, not explained: sigma itself varies +/-5 % across the calibration, the ring's period and stage bandwidth vary with the point, and one seed per point carries the sampling interval of that seed only.

Lowest percent-of-period floor: `pvt_fast_b11_v2p1` (0.021602 %); highest: `pvt_slow_b00_v1p5` (0.034620 %). The probe row reproduces RECORD-001's `ring_s42_t10p` (464.3 fs, 0.03029 %) at the 1e-9 level (validation item 1).


## Results: the row-12 supply-ripple units

`../corners/ripple.csv`, reduced by `../testbench/extract.py ripple`. All six units are the reference point (`typ`/`27` C, band `00`, `VCTRL` 1.5 V, seed 42) with `XCDECAP` retained, the rail fed through `R_src` = 3000 ohm from a Thevenin source whose DC is set to 3.3 V + I_ring_dc R_src = 7.47066 V so the rail sits at 3.3 V (a bare series `R_src` would drop ~4.2 V and collapse it), and a 10 mV sinusoid at 1 MHz or 100 MHz — one decade either side of the decap record's 10.03 MHz pole (5.286 pF behind 3000 ohm). `.tran 10p 3500n`, every crossing after the 50-crossing skip differenced (about 2280 periods, > 3 full 1 MHz cycles), the six series truncated to the shortest. **Deterministic modulation** is the seed-matched difference of the ripple unit against the zero-ripple baseline at the same seed and sigma, which cancels the injected noise realization exactly (same seed, same sources) and leaves the supply response; the noise-off twin differences against the noise-off baseline with no noise at all. **Residual rms** is the ripple unit's random jitter after subtracting the noise-off twin's deterministic part.

| Unit | ripple | sigma (A) | n | mean period (ps) | rms jitter (fs) | p-p (fs) | % of period | det. modulation p-p (fs) | det. modulation rms (fs) | residual rms (fs) | det. p-p, noise-on minus noise-off twin (fs) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `ripbase_s42` | 0 Hz | 7.68923e-07 | 2234 | 1531.588045 | 465.2 | 3262 | 0.030375 |  |  |  |  |
| `ripbase_off_s42` | 0 Hz | 0.00000e-07 | 2234 | 1531.596612 | 4.6 | 19 | 0.000299 |  |  |  |  |
| `rip_f1M_s42` | 1e+06 Hz | 7.68923e-07 | 2234 | 1531.641693 | 604.3 | 4021 | 0.039457 | 3478.7 | 469.9 | 463.1 | +2348.3 |
| `rip_f1M_off_s42` | 1e+06 Hz | 0.00000e-07 | 2234 | 1531.645294 | 390.6 | 1120 | 0.025504 | 1130.5 |  |  | +2348.3 |
| `rip_f100M_s42` | 1e+08 Hz | 7.68923e-07 | 2234 | 1531.587996 | 497.3 | 3606 | 0.032473 | 515.8 | 172.3 | 465.2 | +12.5 |
| `rip_f100M_off_s42` | 1e+08 Hz | 0.00000e-07 | 2234 | 1531.596511 | 172.5 | 507 | 0.011265 | 503.3 |  |  | +12.5 |


Reading the ripple table (the rail's own `vdd_avg`/`vdd_min`/`vdd_max` are in
each unit's report; the decap is 5.286 pF behind 3000 ohm, so the Thevenin
divider passes 0.995 of the sinusoid at 1 MHz and 0.71 at 100 MHz):

- **The choked supply alone changes nothing random.** The noise-on baseline
  behind `R_src` with `XCDECAP` has rms 465.2 fs against the ideal-rail
  reference's 464.3 fs (+0.2 %), and its noise-off twin's 4.6 fs is the
  noise-off control on the fleet (RECORD-001's floor was 3.3 fs). The rail
  sits at 3.29916 V DC, 0.8 mV under 3.3 V: the Thevenin sizing used
  I_ring_dc = 1.39022 mA and the ring draws 1.3905 mA.
- **Deterministic modulation, clean at 100 MHz, dirty at 1 MHz.** At 100 MHz
  the seed-matched noise-on difference (515.8 fs p-p) and the noise-off
  twin's (503.3 fs) agree to 12.5 fs: the deterministic period modulation
  from a 7.1 mV-peak (14.2 mV p-p) rail ripple is **0.50 ps p-p** (rms 0.17
  ps), and the residual random rms with that modulation removed, 465.2 fs,
  equals the baseline's. At 1 MHz the two differences disagree by 2.35 ps
  (3478.7 vs 1130.5 fs), so the seed-matched subtraction does **not** isolate
  the modulation there: the 1 MHz ripple shifts the mean period by +35 ppm,
  the two runs drift ~120 ps apart in phase over the 2234 periods, and the
  time-indexed `trrandom` samples land at different ring phases in the two
  runs, so the noise stops cancelling in the difference. The citable 1 MHz
  figure is the noise-off twin's **1.13 ps p-p** from a 9.95 mV-peak (19.9
  mV p-p) rail ripple; the `+2348.3 fs` delta column is the leak, shown
  rather than averaged away.
- **Illustrative sensitivity, schematic level only** (modulation p-p over
  rail-ripple p-p): 1 MHz 57 fs/mV, i.e. 0.12 % period per 1 % supply; 100 MHz
  35 fs/mV, 0.08 % per 1 %. The rail-ripple amplitudes are the divider's
  computed values, not separate measurements — the units' `vdd_min`/`vdd_max`
  (e.g. 3.2894 to 3.3109 V at 100 MHz) include the ring's own ~20 mV p-p
  switching ripple through the same impedance, which the zero-ripple baseline
  shows as well (3.2903 to 3.3100 V). The two frequencies disagree by 1.6x,
  so the response is not a single supply-rejection number; this is a floor
  for what row 12's AC-ripple budget would see through an illustrative
  source impedance, not that budget.
- The 1 MHz units' mean period is 35 ppm longer than the baseline's and the
  100 MHz units' is unchanged — the slow ripple biases the ring's operating
  point through the bias network where the fast one averages out.
- Every ripple unit's and six of the twelve ideal-rail PVT units' DC
  operating point needed `dc_homotopy_recovery` (dynamic gmin stepping; a
  klt `info` diagnostic, recovered; the band-11 and the typ/fast 2.1 V points
  — the higher-current operating points). The transient results are
  unaffected; it is listed so nobody reads the diagnostic as a ripple effect.


## What this does not bound

- **Not a row 8 figure.** Twelve operating points, one seed and 1000 periods
  each, of a white-thermal-only, flicker-free, bias/buffer/resistor/substrate/
  supply-noise-free, mismatch-free model calibrated at a linear-region bias and
  applied to a switching ring, on the pre-#354 `vco` snapshot. The 95 % interval
  is the sampling interval of one 1000-period record; it says nothing about
  device-mismatch population spread, which a `Stat` row ultimately needs.
- **Not a row 12 figure.** The ripple units are schematic-level with the decap
  record's illustrative `R_src` = 3000 ohm; R-7's second gate, a post-layout
  supply source impedance, stays open and nobody has measured it. The
  deterministic modulation is reported at two frequencies only, as the issue
  asked (one decade either side of the 10.03 MHz decap pole), and the DC
  `VCTRL`-window budget the row's two-budget structure names is not exercised.
- No bound is proposed for either row; rows 8 and 12 keep status `O` under
  gate R-7, and whether they may stay open for T1 is the ratifiers' call.
- No integrated phase noise (row 9 is deliberately not specified), no
  closed-loop jitter, no ISF decomposition, no Monte Carlo.

## Provenance

Fleet jobs, one per unit (`max_units_per_job: 1`, `max_concurrent_jobs: 2` in each request; the batch-set admits four in flight), all `aws-batch-fleet`, Spot, exit 0, `status: pass` at both the member and the corner, every one echoing its declared seed:

| Unit | Report | Job id | Instance | Elapsed (s) | Corner runtime (s) | Runner klt | Seed echo |
|---|---|---|---|---|---|---|---|
| `probe` | `../corners/fleet_r3/probe/report.json` | `klt-sim-ae6c5505ab31` | m6i.4xlarge | 277 | 222.3 | 0.10.0 | 42 |
| `pvt_fast_b00_v1p5` | `../corners/fleet_r3/pvt_fast_b00_v1p5/report.json` | `klt-sim-8b83df4009a1` | m6i.4xlarge | 225 | 201.3 | 0.10.0 | 50 |
| `pvt_fast_b00_v2p1` | `../corners/fleet_r3/pvt_fast_b00_v2p1/report.json` | `klt-sim-03aebc4ba639` | m6i.4xlarge | 201 | 170.4 | 0.10.0 | 51 |
| `pvt_fast_b11_v1p5` | `../corners/fleet_r3/pvt_fast_b11_v1p5/report.json` | `klt-sim-8fb6fd748d9e` | m6i.4xlarge | 162 | 149.7 | 0.10.0 | 52 |
| `pvt_fast_b11_v2p1` | `../corners/fleet_r3/pvt_fast_b11_v2p1/report.json` | `klt-sim-aa65f56f2d38` | m6i.4xlarge | 124 | 113.3 | 0.10.0 | 53 |
| `pvt_slow_b00_v1p5` | `../corners/fleet_r3/pvt_slow_b00_v1p5/report.json` | `klt-sim-5e9c021755f3` | m6i.4xlarge | 275 | 243.5 | 0.10.0 | 46 |
| `pvt_slow_b00_v2p1` | `../corners/fleet_r3/pvt_slow_b00_v2p1/report.json` | `klt-sim-c0f9ecadcebc` | m6i.4xlarge | 276 | 203.7 | 0.10.0 | 47 |
| `pvt_slow_b11_v1p5` | `../corners/fleet_r3/pvt_slow_b11_v1p5/report.json` | `klt-sim-6ffa6619be0c` | m6i.4xlarge | 222 | 194.8 | 0.10.0 | 48 |
| `pvt_slow_b11_v2p1` | `../corners/fleet_r3/pvt_slow_b11_v2p1/report.json` | `klt-sim-e748912cf160` | m6i.4xlarge | 176 | 146.5 | 0.10.0 | 49 |
| `pvt_typ_b00_v2p1` | `../corners/fleet_r3/pvt_typ_b00_v2p1/report.json` | `klt-sim-fe90ea03dbc7` | m6i.4xlarge | 194 | 181.8 | 0.10.0 | 43 |
| `pvt_typ_b11_v1p5` | `../corners/fleet_r3/pvt_typ_b11_v1p5/report.json` | `klt-sim-e150b78304c2` | m6i.4xlarge | 182 | 171.7 | 0.10.0 | 44 |
| `pvt_typ_b11_v2p1` | `../corners/fleet_r3/pvt_typ_b11_v2p1/report.json` | `klt-sim-2f878da88080` | m6i.4xlarge | 134 | 122.5 | 0.10.0 | 45 |
| `rip_f100M_off_s42` | `../corners/fleet_r3/rip_f100M_off_s42/report.json` | `klt-sim-3713b4c16a60` | m6i.4xlarge | 542 | 507.4 | 0.10.0 | 42 |
| `rip_f100M_s42` | `../corners/fleet_r3/rip_f100M_s42/report.json` | `klt-sim-1ce7a23433d7` | m6i.4xlarge | 441 | 428.8 | 0.10.0 | 42 |
| `rip_f1M_off_s42` | `../corners/fleet_r3/rip_f1M_off_s42/report.json` | `klt-sim-3f1502b77a0e` | m6i.4xlarge | 454 | 435.4 | 0.10.0 | 42 |
| `rip_f1M_s42` | `../corners/fleet_r3/rip_f1M_s42/report.json` | `klt-sim-d31e021d7f31` | m6i.4xlarge | 446 | 434.0 | 0.10.0 | 42 |
| `ripbase_off_s42` | `../corners/fleet_r3/ripbase_off_s42/report.json` | `klt-sim-9748c45820cf` | m6i.4xlarge | 440 | 426.1 | 0.10.0 | 42 |
| `ripbase_s42` | `../corners/fleet_r3/ripbase_s42/report.json` | `klt-sim-edaac938c35b` | m6i.4xlarge | 453 | 439.8 | 0.10.0 | 42 |

- Committed reports, under `../corners/fleet_r3/`: `pvt.report.json` and `ripple.report.json` are klt's `--batch-set` envelopes as collected (members name their own report by a path rewritten to the committed location); `<unit>/report.json` is every unit's own report — for 15 units the envelope member's `.klt/sim/request/report.json`, for `pvt_typ_b11_v2p1` the report of the job the set had already given up waiting for, and for `probe`, `rip_f1M_s42`, `pvt_typ_b11_v1p5` and `rip_f1M_off_s42` the single-request `--report-out` files (collected with `--attach` or a fresh submit). The scratch prefix is replaced by `WORK` and `/tmp/` paths by `OUTDIR` (the `cal_report_pvt.json` convention), and each per-unit copy carries one added key, `_unit`, naming the unit klt's report does not name. Re-reducing the committed copies reproduces `pvt_jitter.csv` byte-identically. The reduction was run as `extract.py campaign units.csv fleet_r3/probe/report.json fleet_r3/pvt.report.json fleet_r3/pvt_typ_b11_v2p1/report.json fleet_r3/pvt_typ_b11_v1p5/report.json` and `extract.py ripple units.csv fleet_r3/ripple.report.json fleet_r3/rip_f1M_s42/report.json fleet_r3/rip_f1M_off_s42/report.json` (`units.csv` is `gen_campaign.py`'s, regenerated). Each member carries `environment.transient_noise` with `intrinsic_device_noise: false` and the five `trrandom` sources, `runner_model_inputs` (17 entries per PVT unit, 18 per ripple unit, which adds only `cap_cmomi.osdi` — `cap_cmomi.lib` rides as a body include; hashes as in the PDK bullet above), `worker_environment.pdk.models_staged: true`, and `runner_request_features.status: supported`.
- Capacity: the grid was submitted at 2026-12-27T16:28Z into a fleet at its shared vCPU budget (`batch_no_capacity` / `batch_concurrency_cap` refusals in every member's submit log) and collected under `--wait-for-capacity 600 --capacity-retries 3`; members launched as other sweeps drained. Each refusal is a wait, not a refusal of the unit, and no unit ran unseeded or locally.
- Report warnings kept as-is: `batch_ngspice_init_unverified` (klt 0.10.x cannot confirm from the worker that ngspice applied `options.ngspice_init`, here `set numdgt=12` / `set num_threads=4`; `request_identity: digest_reported`; the probe's agreement with RECORD-001 at 1e-9 shows the precision the crossings path needs was there) and `engine_build_comparison: mismatch` (the runner's ngspice-47 build banner differs from the client's `ngspice-47p1`; same immateriality evidence).
- The committed driver `../testbench/run_pvt.sh` gained one change in this change: its `--batch-set` calls now run from the requests' directory (klt 0.10.x CWD-relative member paths; see Reproduce). Generator, extractor, geometry and request bytes are unchanged from PR #566; the 18 requests re-rendered on this host were validated with `klt sim --dry-run` (`stage_model_inputs` lists the same closure (17 inputs per PVT unit, 18 per ripple unit), `cap_cmomi.lib` riding as a body include for the ripple units).
- Staged closure manifest: `../corners/pinned-closure-pvt.csv` (`gen_campaign.py --phase pvt`'s `pinned-closure.csv`, 18 rows: 13 model libraries in BFS include order + 5 OSDI objects, with source path and sha256).
