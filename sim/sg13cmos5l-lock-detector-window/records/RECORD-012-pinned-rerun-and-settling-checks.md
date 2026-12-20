# RECORD-012: pinned-model rerun of the committed SG13CMOS5L `lock_detector` bench and the two 3.5 MHz settling checks (issue #303)

- **Slug**: `sg13cmos5l-lock-detector-window`
- **Issue**: #303 (Part of #296, operator ruling r7-q30 option 2; child 3 of
  3). Append-only; it edits neither RECORD-001..011 nor any committed
  `corners/` file of theirs. New outputs carry the `pinned303` suffix.
- **Question**: what does the committed SG13CMOS5L bench (RECORD-011's full
  grid: R/C extraction, window, Schmitt, timestep convergence, the 21-corner
  trip ladder at 3.5 and 24.4 MHz) measure when every model card and OSDI
  object is the `sim/README.md` pin rather than the fleet image's newer
  resistor card, and do the two 3.5 MHz discharged-start samples row 16 cites
  settle or chatter?
- **Result**. The pinned rerun confirms RECORD-011 on every R-independent row and shows
the resistor card it ran on: the pinned `rhigh` is 4.7–9.5 % larger, which
moves the ladder's timing and trips but not its verdicts in substance (7 / 5 / 7 on
the real-DUT ladders against RECORD-011's 7 / 6 / 6, pass / miss / unresolved).
Row 16's delay floor holds (4.565 ns minimum at the `real` variant), the flag is
`steady` at all 21 corners, and the low in-window rail reproduces at 21 of 21. Of the
two settling samples, both settle; the 27 °C 7× point is a settled
between-trips state whose high flag sags 0.1 V every cycle without
acquiring — a chatter finding on the committed cell that the 16 µs window
had only shown as `TOG` — and the 125 °C 10× point is a settled `OUT`/`IN`
pair with a 0.06 V sag.
- **DUT**: `../netlist-snapshots/lock_detector_bodyfix.spice`, sha256
  `3fa570b22d3bbdb7f91092048dc6961cee4412646352d6474952da06b34abbe1`
  (the `XRPU`-bulk-on-`VSS` cell RECORD-011 measured; `XRPU l=700u`,
  `XMPD l=16u`, MOM capacitors). No design change is made or implied.
- **Command** (no local `ngspice`; every unit through `klt sim --backend
  batch --wait-for-capacity 600` inside `testbench/run_pinned303.sh`, which
  drives `testbench/batch_grid_pinned303.py`, a profile over RECORD-011's
  `batch_grid.py`):
  ```
  PINNED_PDK=<ihp-sg13cmos5l at the pin, sibling ihp-sg13g2 at its pin> \
    sim/sg13cmos5l-lock-detector-window/testbench/run_pinned303.sh
  PINNED_PDK=... python3 -I sim/sg13cmos5l-lock-detector-window/testbench/settle303.py build WORK
  klt sim WORK/settle/request.json --backend batch --wait-for-capacity 600 -o WORK/settle/out --format json
  python3 -I sim/sg13cmos5l-lock-detector-window/testbench/settle303.py reduce WORK OUT.csv
  ```
- **PDK revisions — staged with every job, not resolved on the runner**:
  PDK ihp-sg13cmos5l revision `607e18d4bd9214a52575c194b4181ef449f9252f`
  and PDK ihp-sg13g2 revision `5cccb161f7492697cfa52eb14dc03beb00bdca9e`, the
  two `sim/README.md` pins. The `ihp-sg13cmos5l` tree is the legacy
  split-repository commit, whose `cornerMOShv.lib`, `cornerRES.lib`,
  `resistors*.lib`, `sg13g2_moshv*` and OSDI symlinks resolve into a sibling
  `ihp-sg13g2` tree at its pin (a release-tarball install of v0.3.0 whose
  model files hash to RECORD-003's values). `stage_pinned_pdk.py` copies the
  closure of `cornerMOShv.lib`, `cornerRES.lib`, `cap_cmomi.lib` plus the
  five OSDI objects (`psp103`, `psp103_nqs`, `mosvar`, `r3_cmc`,
  `cap_cmomi`) into `<phase>/decks/{models,osdi}/`, the decks reference them
  relatively, and klt stages them from the submitting host:
  `corners/staged_pdk_pinned303.sha256.csv` is the manifest (18 files:
  `cornerMOShv.lib` `5a1f862d…`, `cornerRES.lib` `2c185021…` — the card with
  `rsh_rhigh` that RECORD-011 did not run — `cap_cmomi.lib` `ea8e1e2b…`,
  `cap_cmomi.osdi` `9e169679…`, and the g2 closure).
- **Tools**: ngspice-47 on the fleet, runner klt 0.10.0, client `klt`
  0.10.8.dev231+g8dc62a87db67.
- **Fleet jobs** (`corners/pinned303_jobs.tsv`): | phase | job id (`environment.remote.job_id`) | status | instance | result | elapsed |
|---|---|---|---|---|---|
| R/C extraction, 15 decks | `klt-sim-5f7545143b40` | pass | m6i.4xlarge | 15 pass, 0 errored of 15 | 15 s |
| window, Schmitt, tstep, 159 decks | `klt-sim-5f017ef8cb25` | pass | m6i.4xlarge | 159 pass, 0 errored of 159 | 46 s |
| ladder recovery + points, 462 decks | `klt-sim-83da0048be6f` | error | m6i.4xlarge | 456 pass, 6 errored of 462 | 619 s |
| trtol=1 retry of the 6 errored phase2 units | `klt-sim-6df7b6c760ea` | pass | m6i.4xlarge | 6 pass, 0 errored of 6 | 71 s |
| the two 3.5 MHz settling samples to 60 us, 2 decks | `klt-sim-d10937ba8059` | pass | c7i.4xlarge | 2 pass, 0 errored of 2 | 32 s |

The driver was entered nine times across two loops: every earlier entry was refused by the fleet's vCPU budget (`batch_no_capacity`, 600 s wait each) while this record's own SG13G2 jobs held it, or by the transient S3/AWS read failures of the launch path that RECORD-004 lists. Phases 0–2 completed once each; the only units that ran twice are the six phase2 units of the `trtol=1` retry. A third re-entry re-rendered phase2 (its report reads `error`, not `pass`, so the driver's resume check does not skip it) and was cancelled while still queued for capacity, before any unit ran — the resume check is a driver defect worth fixing before the next rerun.
- **Deviations from RECORD-011's run, disclosed**: (1) the pinned model bytes
  are staged (above) — that is the point of the rerun; (2) `options.max_workers`
  2 → 16 and a 1,800 s unit timeout (RECORD-011's phase2 was bound by the
  whole-job ceiling, not the solver); (3) a unit that fails the `trtol=1`
  retry becomes an NA row instead of aborting the grid
  (`run_rerun328.sh`'s rule); (4) ngspice-47 and runner klt 0.10.0 here
  against RECORD-011's ngspice-46 and klt 0.9.0, so resistor-card and
  tool-version effects are separated only by the R-independent rows, as in
  RECORD-011.

## Result

### 1. Provenance check: the pinned resistor card is the one that ran

| `XRPU` corner | temp (°C) | R RECORD-011 (Ω, fleet card) | R this run (Ω, pinned card) | ratio |
|---|---:|---:|---:|---:|
| res_typ | -40 | 2.408358e+06 | 2.637689e+06 | 1.095 |
| res_typ | 27 | 2.069878e+06 | 2.266979e+06 | 1.095 |
| res_typ | 125 | 1.645075e+06 | 1.801724e+06 | 1.095 |
| res_bcs | -40 | 1.889934e+06 | 1.978362e+06 | 1.047 |
| res_bcs | 27 | 1.624316e+06 | 1.700315e+06 | 1.047 |
| res_bcs | 125 | 1.290956e+06 | 1.351358e+06 | 1.047 |
| res_wcs | -40 | 3.025528e+06 | 3.297015e+06 | 1.090 |
| res_wcs | 27 | 2.600309e+06 | 2.833641e+06 | 1.090 |
| res_wcs | 125 | 2.066645e+06 | 2.252090e+06 | 1.090 |

Capacitance (MOM, `cap_cmomi` OSDI staged from the pin): XCW(cap_cmomi) 27 °C 1.691196e-12 F (RECORD-011 1.691196e-12); XDW.XC1(cap_cmomi) 27 °C 3.382393e-12 F (RECORD-011 3.382393e-12)

The pinned `rhigh` card is the one RECORD-011 did not run: its `res_typ`
section sets `rsh_rhigh`, where the fleet image's newer card sets
`drsh_*` deltas instead (BATCH.md). Every extracted resistance is 4.7–9.5 %
above RECORD-011's (`res_bcs` least, `res_typ` most), uniform across temperature, and the nominal 27 °C value
`2.266979e+06` Ω equals RECORD-005/006's pinned nominal run to all seven
digits. The extraction deck contains no DUT, so this is the model card
speaking. Capacitance is unchanged to the printed digit (the MOM model is the
same file on both trees).

### 2. Delay floors, Schmitt trips and R/C on the pinned models

- **Window** (`window_pinned303.csv`, 102 rows): `twin_r` 3.688–11.241 ns, 102 of 102 rows at or above 2.5 ns. Every row that RECORD-011 also has (102) reproduces its `twin_r` to the printed digit: the comparator chain does not read the
resistor card, and ngspice-47 against -46 does not move it.
- **Schmitt** (`schmitt_pinned303.csv`, 45 rows): trip points identical to RECORD-011's to the printed digit.
- **R/C**: see §1.
- **Timestep convergence** (`tstep_convergence_pinned303.csv`, 12 rows): unchanged.

### 3. Trip ladders at 3.5 and 24.4 MHz, graded against DR-015 Decision 3

`grade_pinned303.py` applies DR-015's own ladder rule to the raw states (last IN to the next OUT width of the discharged start for assertion, of the charged start for release; a TOG point is neither and widens the bracket it falls in). On RECORD-011's committed raw ladder it reproduces DR-015's published table exactly (7 / 6 / 6), so the two runs are graded alike (`corners/ladder_grades_pinned303.csv`):

| ladder (19 real-DUT points, 2 ideal-capacitor controls) | pass | miss | unresolved | TOG points | last in-lock assertion / release (% of T_ref) |
|---|---:|---:|---:|---:|---|
| RECORD-011, fleet card (`ladder_raw_bodyfix_batch.csv`) | 7 | 6 | 6 | 1 | 7.17..45.98 % / 12.30..58.26 % |
| this run, pinned card (`ladder_raw_pinned303.csv`) | 7 | 5 | 7 | 1 | 6.15..45.98 % / 12.30..58.26 % |

Raw flag states over the 19 × 21 real-DUT points, discharged/charged (RECORD-011 in
brackets): IN/IN 182 (185), OUT/IN 59 (62), OUT/OUT 157 (151), TOG/IN 1 (1). The reduced
ladder's own row-16 verdicts (`ladder_pinned303.csv`): `steady` 21 of 21, hysteresis 50.0–800.0 % of the
window at the 21 corners, `in_window_lock_rail` `lo` at 21 of 21; the window table's `real` rows
give `twin_r` 4.565–9.423 ns. The one TOG point is `mos_tt_res_wcs_125c_3.3v_3p5MHz_real` at 6.00× the comparator delay.

The resistor card moves the ladder, as RECORD-011 predicted: R·C is 4.7–9.5 % longer, every
corner's settling budget (`n_cycles`, `trec`) scales with it, and the trips move with it. The
pass/miss/unresolved split (7 / 5 / 7 against RECORD-011's 7 / 6 / 6) is unchanged in substance; the six units
that failed on the committed options (the same skewed-corner population RECORD-011 retried, plus
two `mos_tt/res_wcs` 3.5 MHz points) all completed with `trtol=1` (`solver_retries_pinned303.txt`).
The two ideal-capacitor controls pass in both runs.

### 4. The two 3.5 MHz settling checks (`corners/settling_checks_pinned303.csv`)

VWIN average and `LOCK` extrema per two-period window on the pinned models (job `klt-sim-d10937ba8059`):

| sample | start | 4 µs | 8 µs | 12 µs | 16 µs (RECORD-011's window) | 22 µs | 32 µs | 60 µs |
|---|---|---|---|---|---|---|---|---|
| 27 °C, 7× = 46.68 ns (16.3 % of `T_ref`) | discharged | 1.588 V, OUT 3.2960..3.3010 V | 1.902 V, OUT 3.2946..3.3003 V | 1.976 V, OUT 3.2476..3.2995 V | 1.995 V, OUT 3.2002..3.2978 V | 2.000 V, OUT 3.1688..3.2968 V | 1.999 V, OUT 3.1612..3.2974 V | 1.997 V, OUT 3.1778..3.2976 V |
| 27 °C, 7× = 46.68 ns (16.3 % of `T_ref`) | charged | 2.395 V, IN -0.003..0.0010 V | 2.102 V, IN -0.003..0.0011 V | 2.026 V, IN -0.003..0.0012 V | 2.008 V, IN -0.003..0.0012 V | 2.002 V, IN -0.003..0.0012 V | 1.999 V, IN -0.003..0.0012 V | 1.997 V, IN -0.003..0.0012 V |
| 125 °C, 10× = 79.59 ns (27.9 % of `T_ref`) | discharged | 1.682 V, OUT 3.2964..3.3009 V | 1.909 V, OUT 3.2768..3.3002 V | 1.944 V, OUT 3.2459..3.2989 V | 1.950 V, OUT 3.2379..3.2984 V | 1.951 V, OUT 3.2362..3.2983 V | 1.950 V, OUT 3.2360..3.2985 V | 1.950 V, OUT 3.2370..3.2986 V |
| 125 °C, 10× = 79.59 ns (27.9 % of `T_ref`) | charged | 2.229 V, IN -0.002..0.0010 V | 1.997 V, IN -0.002..0.0010 V | 1.959 V, IN -0.002..0.0010 V | 1.953 V, IN -0.002..0.0010 V | 1.952 V, IN -0.002..0.0010 V | 1.950 V, IN -0.002..0.0010 V | 1.950 V, IN -0.002..0.0010 V |

Both samples **settle**: from about 20 µs to 60 µs the VWIN average is
stationary (27 °C: 1.995–2.001 V; 125 °C: 1.948–1.952 V) under either start,
and the two starts converge on the same VWIN while their flags stay opposite.
That is the between-trips state — the equilibrium lies inside the Schmitt's
hysteresis band, so the flag keeps the state it arrived with.

- **27 °C, 7×** is the assertion trip's neighbourhood (RECORD-011's own
  ladder brackets assertion between 6× and 7× and release between 12× and
  14×). The discharged start does not acquire: its flag stays high but sags
  to 3.16–3.21 V every cycle, without ever reaching the low rail through
  60 µs. On RECORD-011's card the same point read `TOG` (LOCK to −0.046 V)
  inside its 16 µs window; on the pinned card, whose 9.5 % larger R·C moves
  the equilibrium a few millivolts, the Schmitt output only partially
  switches. Either way the flag is **not on a clean rail at this constant
  phase error**: the row-16 chatter criterion fails here, and it is a
  settled failure, not an artefact of the observation window.
- **125 °C, 10×** sits between the trips (RECORD-011: assertion 8–10×,
  release 16–18×). The discharged start stays high with a 0.06 V sag
  (3.24–3.30 V); the charged start stays low (−3 to +1 mV). RECORD-011's
  `OUT` reading is confirmed settled. The historical 10× `TOG` reading DR-015
  quotes is the pre-body-fix RECORD-003 block, which this bench does not
  re-run; for the body-fixed cell the 10× point is not a chatter point.

The per-cycle sag of the high flag at these two points (0.06–0.14 V) is the
Schmitt's output stage responding to VWIN's ripple touching its threshold
region without regenerating. A wrapper that thresholds `LOCK` at 0.7·VDD
sees a steady high; one that requires a rail-to-rail flag does not.

### 5. Coverage of the committed SG13CMOS5L bench against DR-015

The committed bench covers: two reference frequencies (3.5 and 24.4 MHz), 21 ladder
corners built from `mos_tt`×{`res_typ`,`res_bcs`,`res_wcs`}×{−40, 27, 125 °C}
at 3.3 V plus five 24.4 MHz spread corners (`mos_ff/res_wcs/−40 °C`,
`mos_ss/res_bcs/125 °C`, `mos_tt/res_typ/27 °C/3.63 V`, and two more), 3.3 V on 20 corners
and 3.63 V on one (2.97 V appears only in the window table), the reference-leading sign only, one
start per trip, 19 ladder points per corner spaced 0.5×–20× the comparator
delay, and the two ±20 % ideal-capacitor controls (no capacitor process
axis exists on this PDK).

Against DR-015 Decision 3 this leaves open: 50 MHz (the SG13CMOS5L cell was
never run there and has the #52/#66 sizing); the negative sign and sweep
direction through phase wrap; the 3.0/3.6 V supplies on the ladder; the
`mos_sf`/`mos_fs` corners and every non-`mos_tt` corner at 3.5 MHz; interior
reference frequencies; real PFD output stages; and the ≤ 1 % of `T_ref`
bracket resolution (the ladder's coarse spacing is what DR-015's "7 pass /
6 miss / 6 unresolved" and this run's grades are limited by). The
SG13CMOS5L flavor therefore has **no** 50 MHz evidence and no both-sign
evidence; its 3.5–24.4 MHz evidence is now on pinned models.

## What this record does not bound

- 50 MHz, the negative sign, 3.0/3.6 V on the ladder, the skewed MOS corners
  at 3.5 MHz, interior frequencies: not in the committed bench, not added.
- Trip brackets finer than the ladder's spacing (0.5× to 4× the comparator
  delay in 0.25×–1× steps above 4×): the pass/miss/unresolved split is
  limited by it, in RECORD-011 as here.
- The paired static-offset margin (R-2), Monte Carlo, post-layout.
- The runner's own PDK image was not consulted for any model byte; the
  ngspice-47 binary and the OSDI loader on the fleet are RECORD-004's
  disclosure and apply here unchanged (RECORD-011 ran ngspice-46).

## Consumers

`spec/target-spec.md` row 16's evidence column links this record; the row's
numeric limits and ratification status are unchanged. The SG13CMOS5L flavor
keeps its #52/#66 sizing; grading it at 50 MHz or with both signs needs the
same rework #302 gave the SG13G2 flavor and is not done here.
