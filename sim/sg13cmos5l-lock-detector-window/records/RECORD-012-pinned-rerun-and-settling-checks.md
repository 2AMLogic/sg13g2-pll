# RECORD-012: pinned-model rerun of the committed SG13CMOS5L `lock_detector` bench and the two 3.5 MHz settling checks (issue #303)

- **Slug**: `sg13cmos5l-lock-detector-window`
- **Issue**: #303 (Part of #296, operator ruling r7-q30 option 2; child 3 of
  3). Append-only; it edits neither RECORD-001..011 nor any committed
  `corners/` file of theirs. New outputs carry the `pinned303` suffix.
- **Question**: what does the committed SG13CMOS5L bench (RECORD-011's full
  grid: R/C extraction, window, Schmitt, timestep convergence, the 21-corner
  trip ladder at 3.5 and 24.4 MHz) measure when every model card and OSDI
  object comes from the pins in effect at the run rather than the fleet image's newer
  resistor card, and do the two 3.5 MHz discharged-start samples row 16 cites
  settle or chatter?
- **Result**. The rising window delays reproduce on all 102 rows. One falling delay and one
falling Schmitt trip differ in the last printed digit (§2). The pinned `rhigh` is 4.7–9.5 % larger, which
moves the ladder's timing and trips but not its verdicts in substance (7 / 5 / 7 on
the real-DUT ladders against RECORD-011's 7 / 6 / 6, pass / miss / unresolved).
Row 16's delay floor holds (4.565 ns minimum at the `real` variant), the flag is
`steady` at all 21 corners, and the low in-window rail reproduces at 21 of 21. At 27 °C the body-fixed 7× discharged flag stays above 3.161 V in all
30 sampled windows. At 125 °C the historical 10× discharged flag dips to 2.249 V at
40.928 µs, below the 2.31 V high threshold. The charged start holds the low rail.
- **DUT**: `../netlist-snapshots/lock_detector_bodyfix.spice`, sha256
  `3fa570b22d3bbdb7f91092048dc6961cee4412646352d6474952da06b34abbe1`
  (the `XRPU`-bulk-on-`VSS` cell RECORD-011 measured; `XRPU l=700u`,
  `XMPD l=16u`, MOM capacitors). The historical 125 °C extension uses RECORD-003's
  `lock_detector_hystfix.spice` from `a5957724`, SHA-256
  `b350ed40c0ecf3f9e14f6a1b5f32fa55e9b3f40eaf99d25227a645f255275431`.
- **Grid command** (all multi-corner phases through `klt sim --backend
  batch --wait-for-capacity 600` inside `testbench/run_pinned303.sh`, which
  drives `testbench/batch_grid_pinned303.py`, a profile over RECORD-011's
  `batch_grid.py`):
  ```
  PINNED_PDK=/path/to/607e18d4/ihp-sg13cmos5l \
    sim/sg13cmos5l-lock-detector-window/testbench/run_pinned303.sh
  PINNED_PDK=... python3 -I sim/sg13cmos5l-lock-detector-window/testbench/settle303.py build WORK
  klt sim WORK/settle/request.json --backend batch --wait-for-capacity 600 -o WORK/settle/out --format json
  python3 -I sim/sg13cmos5l-lock-detector-window/testbench/settle303.py reduce WORK OUT.csv
  ```
- **PDK revisions — staged with every job, not resolved on the runner**:
  PDK ihp-sg13cmos5l revision `607e18d4bd9214a52575c194b4181ef449f9252f`
  and PDK ihp-sg13g2 revision `5cccb161f7492697cfa52eb14dc03beb00bdca9e`, the
  two `sim/README.md` pins at the time of the run (see ADDENDUM-012). The `ihp-sg13cmos5l` tree is the legacy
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
| bodyfix 27 °C and bodyfix 125 °C control to 60 µs, 2 decks | `klt-sim-d10937ba8059` | pass | c7i.4xlarge | 2 pass, 0 errored of 2 | 32 s |

The driver was entered nine times across two loops: every earlier entry was refused by the fleet's vCPU budget (`batch_no_capacity`, 600 s wait each) while this record's own SG13G2 jobs held it, or by the transient S3/AWS read failures of the launch path that RECORD-004 lists. Phases 0–2 completed once each; the only units that ran twice are the six phase2 units of the `trtol=1` retry. A third re-entry re-rendered phase2 (its report reads `error`, not `pass`, so the driver's resume check does not skip it) and was cancelled while still queued for capacity, before any unit ran under the original resume check. The current driver verifies the saved inputs before reusing a completed unit report, including a phase with unit errors.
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

- **Window** (`window_pinned303.csv`, 102 rows): the rising delay spans 3.688–11.241 ns.
  All 102 rising values match RECORD-011 at printed precision and clear the 2.5 ns floor.
  The falling delay at `mos_ff/res_bcs`, −40 °C, 3.3 V, ideal +20 %, moves from
  5.39165 to 5.39166 ns. The other 101 falling values match.
- **Schmitt** (`schmitt_pinned303.csv`, 45 rows): all rising trips and 44 falling trips
  match at printed precision. At `mos_fs`, 27 °C, 2.97 V the falling trip moves from
  0.995551 to 0.995550 V and the derived hysteresis from 0.875509 to 0.875510 V.
- **R/C**: see §1.
- **Timestep convergence** (`tstep_convergence_pinned303.csv`, 12 rows): unchanged.

### 3. Trip ladders at 3.5 and 24.4 MHz, graded against DR-015 Decision 3

`grade_pinned303.py` applies DR-015's own ladder rule to the raw states (last IN to the next OUT width of the discharged start for assertion, of the charged start for release; a TOG point is neither and widens the bracket it falls in). On RECORD-011's committed raw ladder it reproduces DR-015's published table exactly (7 / 6 / 6), so the two runs are graded alike (`corners/ladder_grades_pinned303.csv`):

| ladder (19 real-DUT points, 2 ideal-capacitor controls) | pass | miss | unresolved | TOG points | last in-lock assertion / release (% of T_ref) |
|---|---:|---:|---:|---:|---|
| RECORD-011, fleet card (`ladder_raw_bodyfix_batch.csv`) | 7 | 6 | 6 | 1 | 7.17..45.98 % / 12.30..58.26 % |
| this run, pinned card (`ladder_raw_pinned303.csv`) | 7 | 5 | 7 | 1 | 6.15..45.98 % / 12.30..58.26 % |

The historical RECORD-003 ladder (`ladder_raw_hystfix.csv`) independently
reproduces DR-015's 7 / 5 / 7 grade. Its `mos_ss/res_typ` sample at 27 °C,
3.3 V and 3.5 MHz returns to IN at 47.8826 ns. The assertion bracket ends
at the next OUT sample, giving (47.8826, 55.8631] ns.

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

Each row of `corners/settling_checks_pinned303.csv` identifies the DUT, start and
observation interval. At 3.3 V the bench counts `OUT` when the minimum LOCK
voltage exceeds 2.31 V and `IN` when its maximum is below 0.99 V. A window
that meets neither condition scores `TOG`.

| DUT and sample | Measurement | Discharged LOCK | Charged LOCK |
|---|---|---|---|
| RECORD-011 bodyfix, 27 °C, 7× = 46.6766 ns | Extrema across 30 two-period windows to 60 µs | 3.16121–3.30157 V, OUT in all 30 | −0.00318–0.00122 V, IN in all 30 |
| RECORD-003 hystfix, 125 °C, 10× = 79.5914 ns | Original window at cycles 30–32 (8.571–9.143 µs), extended run | 3.28712–3.29996 V, OUT | −0.00023–0.00049 V, IN |
| Same hystfix run | Continuous 20–60 µs (140 periods) | 2.24870–3.29994 V, TOG | −0.00042–0.00059 V, IN |
| Bodyfix comparison, 125 °C, 10× | Extrema across 30 two-period windows to 60 µs | 3.23604–3.30151 V, OUT in all 30 | −0.00295–0.00108 V, IN in all 30 |

At **27 °C**, the pinned body-fixed cell exhibits high-rail ripple. Every observed
window holds its assigned rail. RECORD-011 measured −0.046 to 3.109 V on the
earlier fleet card in the last two of 39 cycles. The pinned measurements sample
two periods every 2 µs, leaving five periods between windows.

At **125 °C**, RECORD-003 originally measured −0.093 to 3.300 V in its discharged
window. The pinned extension reads OUT in that window and in all 30 regularly
sampled discharged windows. The continuous late observation captures a minimum
at **40.928 µs**, between those windows. This excursion fails the steady-high
criterion while remaining above the low threshold. The final two-period window
reads OUT (3.27624–3.29985 V) with VWIN averaging 1.95031 V. The long-window
extrema establish a rail violation during the extended run. They give no count
of excursions or evidence of sustained periodic oscillation.

**Historical extension provenance.** The one-point batch submission
`klt-sim-d1d618815bcf` stopped at the input upload (missing `batch-runner-submit`
profile, zero units launched). This single operating point ran on the dispatch
worker with `klt sim --backend local`, ngspice-47 and klt
`0.9.2.dev111+g978f7464fae1`. Its unit passed in 13.562 s with
`host_resolved: []`. The final deck SHA-256 is
`3414277eaa01458a6655f04018f772ec11505ae2b0749cf1d30fa9c09c56ff50`.
The cards and `cap_cmomi.osdi` match `staged_pdk_pinned303.sha256.csv`.
The four SG13G2 OSDI objects were compiled from the `5cccb161` Verilog-A
sources using OpenVAF-R v24.0.1mob (`-D__NGSPICE__`). Their SHA-256 values are

| Object | SHA-256 on the historical extension |
|---|---|
| `psp103` | `a2c4b1c3bcb15fe65a1a66639da281d4bfe7bef5da4df3cbcd191ee892b5c2fa` |
| `psp103_nqs` | `bc2e222211b20b2799c668a1553332d8798f7069ca3935c7a8bb61d7c23e3395` |
| `mosvar` | `0268c04272f59f747e4195fc8ea382b5026feff05e7b84629ae7ffc9ecfd213e` |
| `r3_cmc` | `cafa1a035fbe21e65c0c99304f1d6ef0ebb03ac97cbec190e797013e75086e4d` |

Build just this comparison with `settle303.py build WORK --historical-only`,
run `klt sim WORK/settle/request.json --backend local -o WORK/settle/out --format json`
and then `settle303.py reduce WORK OUT.csv`. To reproduce the 64 historical CSV rows
without simulation, extract `corners/hystfix_settling_pinned303.tgz` into WORK and run the
same reduction. The archive contains the actual klt report, model manifest,
unit record and simulator output. The full build includes the two original
bodyfix samples and the hystfix sample, each with its own snapshot.

### 5. Coverage of the committed SG13CMOS5L bench against DR-015

The 21 ladders in `corners/ladder_grades_pinned303.csv` each contain 21 widths
from 0.5× to 20× the comparator delay, with both charged and discharged starts.
There are 19 real-DUT ladders and two ideal-capacitor controls (±20 % at the
nominal 3.5 MHz point). SG13CMOS5L has no capacitor process axis.

| Reference | Ladders | Supply and MOS coverage |
|---|---:|---|
| 3.5 MHz | 15 | At 3.3 V: the nine `mos_tt` R/temperature combinations, the two ideal controls, and `mos_ff` and `mos_ss` at `res_typ`/27 °C. Two more real `mos_tt/res_typ`/27 °C ladders use 2.97 and 3.63 V. |
| 24.4 MHz | 6 | At 3.3 V: `mos_tt/res_typ`/27 °C, `mos_tt/res_bcs`/125 °C, `mos_tt/res_wcs`/−40 °C, `mos_ff/res_wcs`/−40 °C and `mos_ss/res_bcs`/125 °C. The sixth is `mos_tt/res_typ`/27 °C at 3.63 V. |

Across both frequencies, 18 ladders use 3.3 V, two use 3.63 V and one uses
2.97 V. DR-015 coverage gaps include 50 MHz, interior frequencies, the
negative sign and phase wrap, the exact 3.0/3.6 V supplies, `mos_sf` and
`mos_fs`, and real PFD output stages. The sampled widths also leave brackets
wider than 1 % of the period. The measured ladder covers the reference-leading
sign on the #52/#66-sized cell.

## What this record does not bound

- 50 MHz, the negative sign, 3.0/3.6 V on the ladder, the `mos_sf` and `mos_fs` corners, interior frequencies: not in the committed bench, not added.
- Trip brackets finer than the ladder's spacing (0.25× to 2× the comparator
  delay between adjacent widths): the pass/miss/unresolved split is
  limited by it, in RECORD-011 as here.
- The paired static-offset margin (R-2), Monte Carlo, post-layout.
- Every job used staged model inputs. Section 4 identifies the OSDI build and
  host of the historical extension. RECORD-011 ran ngspice-46.

## Consumers

`spec/target-spec.md` row 16's evidence column links this record; the row's
numeric limits and ratification status are unchanged. The SG13CMOS5L flavor
keeps its #52/#66 sizing; grading it at 50 MHz or with both signs needs the
same rework #302 gave the SG13G2 flavor and is not done here.
