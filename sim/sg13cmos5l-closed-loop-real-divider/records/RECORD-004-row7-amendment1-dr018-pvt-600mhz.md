# RECORD-004: row 7 across PVT on the DR-010 Amendment 1 charge pump and the DR-018 divider — 7 of 17 units measured at 600 MHz, 6 dual-lock, `mos_tt`/27 C/3.6 V fails in the divider

- **Slug**: `sg13cmos5l-closed-loop-real-divider`
- **Issue**: #672 (DR-010 row 7 across PVT; the fourth campaign the issue
  tracked). Append-only: RECORD-001..003 and ADDENDUM-001..003 are not edited
  and none of their committed bytes is overwritten — every artifact of this
  record lives under the new tag `corners/row7/`, beside the request tree
  `testbench/row7/` and its instructions `testbench/row7.md` that PR #715
  landed. The snapshots and requests were not rebuilt: the generator
  reproduces every `row7/` file byte for byte (see "Reproduce").
- **Scope**: RECORD-003's operating point and 17 real-divider conditions
  (band `00`, `f_ref` = 9.375 MHz, N = 64, 600 MHz, 10 uA bias), re-run on a **frozen** circuit: `pfd` + DR-010 **Amendment 1** `cp`
  (`cp-dr010-amendment1.spice`, #671) + `loop_filter` + `vco` + **DR-018**
  `divider_chain` (`divider_chain-dr018.spice`). 5 MOS corners x {-40, 27,
  125} C at 3.3 V (15 units) plus `mos_tt` / 27 C at 3.0 and 3.6 V, one 10 us
  transient each, schematic-level, pre-layout, real arm only (no
  behavioural-divider control arm in this campaign). Resistor corner held at
  `res_typ` everywhere. No spec-row number is proposed, amended or relaxed
  anywhere in this record.
- **Vintage: this is not the design tree's current circuit.** The frozen
  DR-018 `divider_chain` uses `div23_cell` at XD1 and XD2; the committed
  `design/sg13cmos5l/netlist/divider_chain.spice` uses `div23_cell_fast` at
  both and has different logic inside XD0's `div23_cell_first`. The frozen
  VCO has the `inv2x_hv` `XBUF1` buffer; the committed `vco.spice` has
  `XMBP1`/`XMBN1`. Every result below is evidence about the frozen circuit
  only, not about the current divider or VCO.
- **Corner coverage**: 7 of the 17 units carry a measured verdict (6 locked, 1 not locked); the other 10 were submitted but never ran because the fleet refused their launches for capacity. That is the **combined** count, grid plus pre-grid probe. The
  **grid alone** reads 5 locked, 1 not locked, 11 without a verdict
  (`corners/row7/grid-score/`): the grid's independent repeat of `mos_ss`/125 C
  (shard 4) had no result at harvest, so that unit's verdict comes from the
  probe job only. The unmeasured units are
  accounted for under "Fleet attempt history"; every measured unit is graded
  and no measured failure is dropped.

## Tooling, provenance, fleet

- **Engine**: ngspice-47 on the batch-fleet runner image (`engine_version`
  "47", `/usr/local/bin/ngspice`, binary sha256 `b53a1e33...784c9e`),
  `num_threads=4`, `numdgt=12`, per-unit `.option scale=1 reltol=1e-3
  vntol=1e-4 abstol=1e-9 trtol=7` — the same augmented line RECORD-003's grid
  ran, and the same 100 ps maximum timestep, latch initial conditions, 1.23 V
  `vctrl` warm start and 10 us window. klt reports the init lines as
  `digest_reported` but flags `batch_ngspice_init_unverified` on every job
  (the worker does not confirm ngspice applied them); disclosed, not graded.
- **klt**: client `0.10.14.dev890+g7f510ae0cc2a`, fleet runner `0.10.0`
  (compatibility `match`), backend `batch`, staged model closure
  (`options.stage_model_inputs`): 17 staged entries per report (the wrapper
  library, 12 model cards, 4 OSDI objects). Every collected report's
  `environment.staged_model_inputs.source_sha256` is graded against
  RECORD-003's `testbench/pvt/pinned-closure.csv` by the scorer
  (`corners/row7/staged-pdk-check.json`): **all four reports the scorer read matched all 16 closure files, zero missing, zero sha mismatch**.
- **Pins** (`sim/README.md` "Cold start", as `row7.md` resolves them): PDK-PIN
  `ihp-sg13cmos5l` `f7bca32694fe3d58be0cc7d9df4b9f5db7161a14`; PDK `ihp-sg13g2`
  `5cccb161f7492697cfa52eb14dc03beb00bdca9e`. The simulation inputs are
  RECORD-003's byte closure, `testbench/pvt/pinned-closure.csv` (made when the
  CMOS5L tree pin was the former `607e18d4` pin `row7.md` names), not whatever
  either tree installs today; the generator compares bytes, not commits. The
  pinned bytes are RECORD-003's closure: `cornerMOShv.lib` sha256
  `5a1f862dc304fdfe2fb9758b15d54809a688d83c3ce981dad2e847b3e93481a`,
  `cornerRES.lib` `2c18502104146804444a567abfe7d00520752bf75426809f9d79f40198fe9c1e`,
  `psp103.osdi` `2e4299c4683997e26469410dc1ab36b02ced924b1ac0972d6c4eae360e1fc796`
  (all 16 rows in the committed CSV).
- **Host note (`loom-crew-2`, 2026-12-27)**: on this host the installed
  `ihp-sg13cmos5l` tree (artifact `f7bca326`) carries regular model files
  that are **not** the pinned bytes (`cornerRES.lib` `c6d749e7...`,
  `psp103.osdi` `dba873bc...`), so `gen_row7_requests.py` refused it with
  "RECORD-003 pinned closure mismatch" — the RECORD-015 trap working as
  designed. Passing the SG13G2 model provider that `row7.md` also allows
  (`--pinned-pdk /home/ubuntu/share/pdk/ihp-sg13g2`, release `0.3.0`)
  matched all 16 files and regenerated `row7/` byte for byte. The earlier
  2026-12-25 reading on `loom-crew-4` found the CMOS5L tree sufficient there;
  the trees are not identical across hosts.
- **Batch job ids**: every job the reports cite is in
  `corners/row7/batch-jobs.csv`; the full attempt trail, including refused
  launches, is under "Fleet attempt history" and in the committed client log
  excerpt `corners/row7/grid-client-log.txt`.

## Frozen DUTs and differences from RECORD-003

| Frozen DUT | SHA-256 of the source export at `89c4efa2` | SHA-256 including the snapshot header |
| --- | --- | --- |
| `cp-dr010-amendment1.spice` | `f2f1e8887861508d3aea27f2830a7bc86dc708ee0d63b8d0e5161fd8d5e45a75` | `fc167723df79b2736582983d82c7945d5653675046f08e4d0b6706b00db2630f` |
| `divider_chain-dr018.spice` | `8a5c4401a295bf7d8c9084dd6a9cf3ff0230147a613ae511aca4e7d4c088a03a` | `fefbe8bb7672d7d07ac50c59014895c58522aa435e352f30e550e5b969d8f782` |

Request netlist sha256 (`environment.netlist_sha256` of every report):
`pll_3v3.cir` `375b0e869dd19ad7d13e3fabfc346fe5a5464e69a726c7859dbb61a34bb81afe`,
`pll_3v0.cir` `95f1610533495887a51929fc1b3a75da71ddd52c9a483c7457968100e820372a`,
`pll_3v6.cir` `18f7863e07133e8c9f022a832a1ffd6e68ace3b59a09da4bfa2c23d5cdba98c7`.

Against RECORD-003's `testbench/pvt/real_3v3/pll_real.cir`, with comment
and blank lines removed, the deck differs in exactly two blocks and nothing
else: the `cp` dump buffer's input pair and current sources (Amendment 1
sizing: `XMN3`/`XMN4` 24u/1u -> 96u/2u, `XMP1`/`XMP2` 6u/0.5u ->
9u/0.5u, `XMP3`/`XMP4` 16u/1u -> 64u/2u) and the divider's first stage
(`XD0` `div23_cell` -> `div23_cell_first` and its five cells).
`pfd`, `vco`, `loop_filter`, the rails, the bias sources, the solver line,
the `.ic` cards and the `.tran` card match. Stated differences:

- **Solver and startup**: none. Same tolerances, same `uic` on the one
  `mos_ss` / -40 C unit only, same plain `tran` start elsewhere, same latch
  `.ic` symmetry break, same 1.23 V warm start and 10 us window. Every lock
  time below is **warm-started** (1.23 V sits 38-171 mV from each measured unit's settled `vctrl`);
  nothing here is a cold-start acquisition claim.
- **Passive models**: none. The filter keeps the ideal MOM-cap substitution
  at the campaign values (1.691196 pF and 0.1001529 pF), the VCO decoupling
  capacitor stays omitted, and the resistor model stays `res_typ`.
- **VCO vintage**: `vco.spice` is frozen from `3da79b6`, the same export
  RECORD-003 used, which predates the #356 `XBUF1` redraw now on `main`
  (`inv2x_hv` buffer at `3da79b6` vs the `XMBP1`/`XMBN1` buffer today). The
  campaign ran as frozen, per scope.
- **Control arm**: absent. RECORD-003's three behavioural-divider units
  are not repeated; this record's verdicts are real-arm only.
- **DC operating point**: every job reports the info diagnostic
  `dc_homotopy_recovery` (recovered via dynamic gmin stepping). The
  transient ran to completion on every launched job; no `timestep_too_small`
  abort occurred on this deck at any launched unit.

## Probe (`mos_ss` / 125 C / 3.3 V, 3.3 V): locked

The corner that failed in RECORD-003's divider was run first, alone, as the
host rules require: job `klt-sim-a2c47fb8fc95`, launched 16:01:37Z, done in
1062 s (unit runtime 1049 s) on one `m6i.4xlarge` spot instance, `status:
pass`, netlist and closure as above, 94 / 94 / 1320 finite `t_ref` / `t_fb`
/ `t_clk` crossings over their requested windows, none truncated.

**Verdict: locked** — longest dual-lock run 90 cycles from 426.7 ns (warm)
to the end of the window; final-20-cycle static phase mean **1.103 % of
`T_ref`** (min 1.013, max 1.183); `f_vco` 600.017 MHz;
**19 of 19 full FB periods at exactly 64 clk edges** (the one 57-edge bucket
is the `t_clk` window's alignment boundary, as on every RECORD-003 unit).
`vctrl` settled at 1.3875 V. The 63/65 miscount RECORD-003 measured here does
not recur on this frozen deck. The probe is a fleet-validation unit. `row7.md` has
the grid repeat this corner independently, but that repeat (shard 4) had not
launched at harvest, so the combined table below carries the probe's result
for it and the grid-only score does not.

## The 17-unit table (combined: grid plus probe)

Lock criterion: RECORD-003's scorer, unchanged (`pvt_metrics.py`): per
reference cycle `|df/f_ref| < 1 %` AND `|phase| < 5 % T_ref`, held for >= 20
consecutive cycles and on every one of the final 20; trace built from the
`t_ref`/`t_fb` crossing series by `mismatch_gain_metrics.lock_trace_from_edges`.
Static phase is the mean over the final 20 reference cycles; currents are
8–10 us averages per supply domain; `clk per FB period` counts VCO rising
edges between consecutive FB rising edges from 7.8 us (the first bucket is
the window boundary). Full rows are `corners/row7/pvt_units.csv`; the probe's
own scoring is kept beside them as `corners/row7/probe/`.

| Unit (`mos`/T/Vdd) | klt | Verdict | Lock (ns, warm) | Longest run (cycles) | Static phase mean (min-max, % `T_ref`) | `f_vco` 8-10 us (MHz) | `vc_avg` (V) | `i_pfd`/`i_cp`/`i_vco`/`i_div` (uA) | clk per FB period | Failing block |
|---|---|---|---|---|---|---|---|---|---|---|---|
| tt / 27 / 3.0 | pass | **locked** | 320 | 91 | 1.533 (1.472-1.646) | 600.002 | 1.191 | -22.6/-61.4/-1227.7/-1246.4 | {57: 1, 64: 19} | - |
| tt / -40 / 3.3 | error | **no verdict** (`lost_shard`: submitted, never launched) | - | - | - | - | - | - | - | - |
| tt / 27 / 3.3 | error | **no verdict** (`lost_shard`: submitted, never launched) | - | - | - | - | - | - | - | - |
| tt / 125 / 3.3 | pass | **locked** | 320 | 91 | 1.362 (1.322-1.416) | 600.005 | 1.292 | -25.8/-62.0/-1294.3/-1440.6 | {57: 1, 64: 19} | - |
| ss / -40 / 3.3 (uic) | not_reported | **no verdict** (member `not_launched` after 4 submissions) | - | - | - | - | - | - | - | - |
| ss / 27 / 3.3 | error | **no verdict** (`lost_shard`: submitted, never launched) | - | - | - | - | - | - | - | - |
| ss / 125 / 3.3 | pass | **locked** (pre-grid probe job; the grid's own repeat did not launch) | 427 | 90 | 1.103 (1.013-1.183) | 600.017 | 1.387 | -24.8/-61.9/-1206.9/-1382.2 | {57: 1, 64: 19} | - |
| ff / -40 / 3.3 | error | **no verdict** (`lost_shard`: submitted, never launched) | - | - | - | - | - | - | - | - |
| ff / 27 / 3.3 | pass | **locked** | 533 | 89 | 2.193 (2.121-2.287) | 599.998 | 1.192 | -26.4/-62.1/-1582.6/-1476.9 | {58: 1, 64: 19} | - |
| ff / 125 / 3.3 | error | **no verdict** (`lost_shard`: submitted, never launched) | - | - | - | - | - | - | - | - |
| sf / -40 / 3.3 | error | **no verdict** (`lost_shard`: submitted, never launched) | - | - | - | - | - | - | - | - |
| sf / 27 / 3.3 | error | **no verdict** (`lost_shard`: submitted, never launched) | - | - | - | - | - | - | - | - |
| sf / 125 / 3.3 | pass | **locked** | 427 | 90 | 1.135 (1.116-1.155) | 600.005 | 1.401 | -25.9/-62.1/-1305.7/-1444.8 | {57: 1, 64: 19} | - |
| fs / -40 / 3.3 | error | **no verdict** (`lost_shard`: submitted, never launched) | - | - | - | - | - | - | - | - |
| fs / 27 / 3.3 | error | **no verdict** (`lost_shard`: submitted, never launched) | - | - | - | - | - | - | - | - |
| fs / 125 / 3.3 | pass | **locked** | 1813 | 77 | 1.565 (1.415-1.635) | 600.006 | 1.187 | -25.7/-61.8/-1283.2/-1438.5 | {57: 1, 64: 19} | - |
| tt / 27 / 3.6 | pass | **not_locked** | - | 12 | 2.057 (0.365-3.695) | 599.939 | 1.348 | -28.1/-62.5/-1705.8/-1578.6 | {58: 1, 63: 2, 64: 15, 65: 2} | divider_chain (miscount in-loop) |

Two scores are committed, both carrying all 17 rows:

| Score | Inputs | Locked | Not locked | No verdict |
| --- | --- | --- | --- | --- |
| Grid only (`corners/row7/grid-score/`) | the three grid reports | 5 | 1 | 11 (10 `lost_shard`, 1 `not_reported`) |
| Combined (`corners/row7/`, the table above) | grid reports + pre-grid probe | 6 | 1 | 10 (9 `lost_shard`, 1 `not_reported`) |

Shard 5 (`mos_ff`/-40 C) has launch state `unknown` in the collected report;
it is recorded as unmeasured at harvest. The `lock_time_s` column of the
committed CSVs also holds 427 ns for the 3.6 V unit; that is the start of
its longest (12-cycle) partial run, not an acquisition time, and the table
shows none. The scorer read four report files, committed byte for byte under
`corners/row7/reports/` and `corners/row7/probe/`:
`3v3-partial.report.json` (sha256 `cd69dd47...c801`), `3v0.report.json`
(`05a1b6cf...af63`), `3v6.report.json` (`26690a2f...6ae6`) and the probe
(`c8f1abbc...440`). Every report matched all 16 closure files
(`corners/row7/staged-pdk-check.json`).

Readings:

- **Six of the seven measured units meet the dual-lock criterion.** Every
  locked unit holds it from its lock time to the end of the 10 us window
  (77-91 cycles), with static phase 1.103-2.193 % of `T_ref` per-unit mean
  (single-cycle envelope 1.013-2.287 %) — under the 5 % bound with about
  2.3x margin at the worst locked corner (`ff`/27 C, 2.193 %) — and `f_vco`
  599.998-600.017 MHz. Every locked unit reads exactly 64 clk edges in all 19
  full FB periods of its 8-10 us window.
- **`mos_ss` / 125 C / 3.3 V locks on this frozen circuit.** RECORD-003's one failure — the
  divider miscounting 63/65 at this corner on the pre-DR-016 chain — is
  gone: 19 of 19 FB periods at exactly 64, static phase 1.103 % (RECORD-003's
  non-locked trajectory read 1.244 % with a -0.147 to 2.846 % swing), lock 427 ns warm, `vctrl` settled at 1.3875 V against RECORD-003's 1.388 V. The
  slow-corner miscount does not recur at 600 MHz with the DR-018 divider and
  the Amendment 1 `cp` together. This is
  the pre-grid probe job; the grid's independent repeat of the corner
  (shard 4) never launched, so the unit has one run, like every other unit
  here, and no independent repeat.
- **`mos_tt` / 27 C / 3.6 V does not lock, and the scorer names the
  divider.** RECORD-003 locked this unit (960 ns, 1.945 %); on the DR-018
  divider the loop parks where RECORD-003's did (`vctrl` 1.348 V both
  records, `f_vco` 599.939 MHz) but the in-loop divider miscounts: of the 19
  full FB periods from 7.8 us, 15 carry exactly 64 clk edges, two carry 63
  and two carry 65, so the per-cycle criterion is broken mid-window and the
  longest dual-lock run is 12 cycles, under the 20 the criterion needs. The
  in-loop VCO period is clean (1320 periods spanning 1604-1709 ps, no
  double crossing), so the 63/65 are swallowed or extra edges in the
  divider, not a crossing artifact; `vctrl` sits mid-range (1.291-1.543 V
  over 8-10 us), ruling out VCO reach or cp drive. Which stage, and why
  3.6 V and not 3.0 V, is NOT isolated here: DR-016's star proved
  `div23_cell_first` exact at 640 MHz at `mos_tt`/27 C/3.63 V on an ideal
  clock (sg13cmos5l-divider-max-frequency RECORD-003), and DR-018's own
  evidence is the extracted 640 MHz comparison; the clock this failure sees
  is the VCO's, with the ripple of a loop that is itself being broken by the
  miscount. It belongs with the divider trackers (#514, #735). The failure
  is retained with its traces (`corners/row7/reports/3v6.report.json` carries
  the raw `t_ref`/`t_fb`/`t_clk` crossings); no repeat at this corner was
  run.
- **Against RECORD-003 on the seven measured conditions** (both the `cp`
  and the divider changed, so no difference below is attributed to either
  one): five lock in both records; `mos_ss`/125 C locks only here and
  `mos_tt`/27 C/3.6 V locked only in RECORD-003. Settled `vctrl` differs by
  at most 4.76 mV (`fs`/125 C; 1.293 -> 1.292, 1.388 -> 1.387,
  1.191 -> 1.192, 1.400 -> 1.401, 1.191 -> 1.187, 1.190 -> 1.191,
  1.348 -> 1.348 V). Of the five locked in both, the warm lock time is
  unchanged on four (320/320, 533/533, 427/427, 320/320 ns) and `fs`/125 C
  moved 1707 -> 1813 ns; static phase moved -0.20 to +0.30 pp (`tt`/125 C
  1.506 -> 1.362 %, `ff`/27 C 1.895 -> 2.193 %, `sf`/125 C
  1.339 -> 1.135 %, `fs`/125 C 1.630 -> 1.565 %, 3.0 V 1.554 -> 1.533 %).
  `i_div` is 29-38 uA (about 2 %) higher on all seven (`tt`/125 C
  -1411.2 -> -1440.6, `ss`/125 C -1346.2 -> -1382.2, `ff`/27 C
  -1441.0 -> -1476.9, `sf`/125 C -1415.4 -> -1444.8, `fs`/125 C
  -1403.9 -> -1438.5, 3.0 V -1215.5 -> -1246.4, 3.6 V
  -1540.6 -> -1578.6 uA). `i_vco` is 1-1.3 % higher on the six of these
  listed (-1277.9 -> -1294.3, -1565.0 -> -1582.6, -1289.0 -> -1305.7,
  -1267.4 -> -1283.2, -1212.1 -> -1227.7, -1686.7 -> -1705.8 uA) with the
  VCO frozen at the same export; `i_cp` is -61.4 to -62.5 uA everywhere
  (RECORD-003 -60.6 to -62.6) and `i_pfd` -22.6 to -28.1 uA (-22.5 to
  -28.2). Whole-loop 8-10 us totals run 2.56 to 3.38 mA over the seven
  units.
- **Against RECORD-010's open-loop prediction** (sg13cmos5l-cp-icp-trim,
  same `cp`): at the 10 uA code and 9.375 MHz its largest predicted static
  phase error is 1.41 % of `T_ref` (its 3.67 % belongs to 24.4058 MHz). Three
  locked means are above 1.41 % (`ff`/27 C 2.193 %, `fs`/125 C 1.565 %,
  3.0 V 1.533 %) and three below (1.103-1.362 %), so the closed-loop results
  are not bounded by that prediction. All six are inside the 5 % lock
  criterion.
- **Edge-count histogram note**: the first scored FB period reads 57 (58 on
  the two 3.6 V-side and `ff`/27 C units) on every unit, locked or not — the
  `t_clk` window's 7.8 us bucket-alignment boundary, exactly as in
  RECORD-003; it is not a miscount and the divider criterion skips it.

## Verdict and what row 7 can and cannot say

- **Lock**: 6 of the 7 measured units lock; `mos_tt`/27 C/3.6 V does not,
  failing in the divider. Coverage is 7 of 17 conditions (41 %): both supply
  endpoints (`tt`/27 C at 3.0 and 3.6 V) and, at 3.3 V, `tt`/125 C,
  `ss`/125 C, `ff`/27 C, `sf`/125 C and `fs`/125 C. Unmeasured: all five
  `mos_*`/-40 C units (including the `uic` `ss`/-40 C unit) and, at 3.3 V,
  `tt`/27 C, `ss`/27 C, `ff`/125 C, `sf`/27 C and `fs`/27 C.
- **Static phase**: on the six locked units the final-20-cycle mean is
  1.103-2.193 % of `T_ref` with every single cycle inside 2.287 %, under
  the 5 % criterion at every measured condition, with and without the
  Amendment 1 buffer's changed offset. The six locked conditions are R-2 evidence on the frozen circuit only, neither across PVT nor on the current divider and VCO.
- **Row 7 stays open.** Ten of the 17 conditions have no measurement, so
  the campaign cannot say the loop locks across PVT on the amended cp and
  the DR-018 divider, and one of the seven it can speak for fails. No
  row-7 number, lock time or phase, is ratified or proposed here; the
  warm-started lock times (320-1813 ns) are inputs to a decision record,
  not a spec value, and they are not cold-start acquisitions.

## Fleet attempt history (the canary ledger)

The grid was submitted at 16:26:02Z as one `--batch-set` of the four
frozen requests with `--wait-for-capacity 600 --capacity-retries 3` and
`--max-concurrent-jobs 8`, a client-side override of the requests' own
`max_concurrent_jobs: 2` (the same units, decks and closure; only the
scheduling bound changed, and `environment.remote.max_concurrent_jobs` is
not what the override wrote — the harvest echoes the request's 2). The
client ran detached from the Builder session so a session timeout could not
kill it (RECORD-003 lost two envelopes that way). The fleet was
over-subscribed when the grid arrived — 464 vCPU in use plus 576 reserved
against a 640 budget at 16:25, and by 16:50 384 in use plus 1728 reserved,
with 54 reservations and 50 waiting launches — and every refused launch
named `batch_no_capacity` / `shared_vcpu_budget` or
`batch_concurrency_cap` / `instance_cap`. The full client log is committed
as `corners/row7/grid-client-log.txt`; the set manifest, the per-member
receipts and the 3.3 V shard map as it stood at 17:53Z are under
`corners/row7/grid-jobs/`.

| Unit | Job | Outcome |
| --- | --- | --- |
| `tt` / 27 / 3.6 | `klt-sim-6aced2f75012` | launched 16:35:44Z, done in 1479 s, pass |
| `ff` / 27 / 3.3 (shard 6) | `klt-sim-7fc064326e01` | launched 16:41:01Z, done in 1459 s, pass |
| `tt` / 27 / 3.0 | `klt-sim-be5387bc421c` -> `klt-sim-5de28e3f15d0` | first submit refused for 600 s; member re-submitted (retry 1 of 3), launched, done in 1306 s, pass |
| `tt` / 125 / 3.3 (shard 2) | `klt-sim-09024e42b103` | first 600 s budget exhausted; capacity retry pass 1: launched 17:22:09Z, done in 1257 s, pass |
| `sf` / 125 / 3.3 (shard 10) | `klt-sim-cac9b293d86c` | same; launched 17:26:40Z, done in 1265 s, pass |
| `fs` / 125 / 3.3 (shard 13) | `klt-sim-03a041c55e59` | same; launched 17:31:27Z, done in 1183 s, pass |
| `ss` / -40 / 3.3 (uic) | `cc18b886a06e`, `bd32b34dc5a2`, `d09b6d0acf0b`, `b089ca83bc63` | four submissions, every launch refused `batch_no_capacity`; member `error` after 3 re-submits, unit `not_reported` |
| shards 0, 1, 3, 4, 7, 8, 9, 11, 12 | `d0fba3bd4112`, `1d6107143087`, `9b1d64d80c80`, `ecf9cd261f52`, `64a2bfd57bbf`, `6c2d355c681a`, `6f0996d15999`, `5c22d52ef9d2`, `aec21ed1aeba` | submitted 16:26Z, first budget exhausted 16:36-16:41Z, refused again in pass 1; `lost_shard` at the harvest, never launched |
| shard 5 (`ff` / -40 / 3.3) | `klt-sim-a1c09e110c05` | launching when the harvest copied the shard map (17:52Z); state unknown to this record |

- **Harvest.** At 17:52:23Z the set was still in its second capacity retry
  pass. The four finished 3.3 V shards were collected with
  `klt sim 3v3.request.json --backend batch --attach <copy of the shard map>
  --collect-partial` (nothing re-launched; the ten others came back
  `lost_shard`), which is the `corners/row7/reports/3v3-partial.report.json`
  the scorer read. The client kept running past this record; any shard it
  launched afterwards is not in this record. A later harvest of the same
  shard map (`corners/row7/grid-jobs/3v3/batch-shards.json`, or the copy
  under `reports/`) with `--collect-partial` returns whatever finished, and
  the nine never-launched units can be re-run from the frozen requests
  without rebuilding anything; supply such reports as further arguments to
  the scorer and it takes the first passing attempt per unit.
- **klt behaviour noted** (not filed as a new gap; it matches the open
  launch-admission follow-ups 2AMLogic/2am#10327 and #10334 the 2026-12-25
  Builder comment cites): reservations held by waiting launches pushed the
  shared budget to 1728 of 640 vCPU while 384 were running, and a shard
  whose 600 s budget expired was only retried after the launched shards
  finished, so a 14-shard member acquired instances at roughly one per five
  minutes. `--collect-partial` on a copied shard map worked as documented
  and lost nothing.

## Reproduce

    cd sim/sg13cmos5l-closed-loop-real-divider/testbench
    run=$(mktemp -d)
    # PINNED_PDK = the pinned CMOS5L tree or its SG13G2 model provider
    python3 -I gen_row7_requests.py --pinned-pdk "$PINNED_PDK" "$run"
    for file in row7/*; do cmp "$file" "$run/${file##*/}" || exit 1; done
    cmp "$run/pinned-closure.csv" pvt/pinned-closure.csv
    # probe, then the grid (batch fleet; never local loops)
    klt sim "$run/probe.request.json" --backend batch --wait-for-capacity 600 \
        -o "$run/probe-job" --format json --report-out "$run/probe.report.json"
    (cd "$run" && klt sim --batch-set 3v3.request.json cold-uic.request.json \
        3v0.request.json 3v6.request.json --wait-for-capacity 600 \
        --capacity-retries 3 -o grid-jobs --format json --report-out grid.report.json)
Offline replay of the committed scores from the archived reports (no
simulation; same `testbench/` directory). The probe report is archived as
`probe/report.json` but was scored under the name `probe.report.json`, which
the score files record:

    run=$(mktemp -d); C=../corners/row7
    cp "$C/probe/report.json" "$run/probe.report.json"
    python3 -I pvt_metrics.py --real-netlist row7/pll_3v3.cir \
        --pinned-closure pvt/pinned-closure.csv --out-dir "$run/probe-score" \
        "$run/probe.report.json"
    score() {  # $1 = out dir, rest = reports
        out=$1; shift
        python3 -I pvt_metrics.py --pinned-closure pvt/pinned-closure.csv \
            --real-netlist row7/pll_3v0.cir --real-netlist row7/pll_3v3.cir \
            --real-netlist row7/pll_3v6.cir --expected-units row7/units.csv \
            --out-dir "$out" "$@"
    }
    score "$run/grid-score" "$C/reports/3v3-partial.report.json" \
        "$C/reports/3v0.report.json" "$C/reports/3v6.report.json"
    score "$run/combined-score" "$C/reports/3v3-partial.report.json" \
        "$C/reports/3v0.report.json" "$C/reports/3v6.report.json" \
        "$run/probe.report.json"
    for f in pvt_units.csv pvt_summary.json batch-jobs.csv staged-pdk-check.json; do
        cmp "$run/probe-score/$f" "$C/probe/$f"
        cmp "$run/grid-score/$f" "$C/grid-score/$f"
        cmp "$run/combined-score/$f" "$C/$f"
    done

`run.sh` is untouched. `testbench/row7/units.csv` lists the 17 grid units;
the probe is excluded from it and scored separately.

## What this does and does not establish

- **Establishes** (schematic, pre-layout, one 10 us run per measured unit,
  simulator-deterministic, staged pinned closure verified per report): on the frozen DR-010 Amendment 1 charge pump, DR-018 divider and pre-#356 VCO (not the current divider or VCO), at the RECORD-002 operating point, the real-block closed loop meets the dual-lock criterion — including the 5 % static-phase bound — at 6 of the 7 PVT conditions the fleet ran (five 3.3 V units and the 3.0 V endpoint), with warm-started acquisitions of 0.32-1.81 us; the `mos_ss`/125 C corner that failed in RECORD-003 locks on this frozen circuit; and `mos_tt`/27 C/3.6 V, which locked in RECORD-003, now fails in the divider.
- **Row 7 stays open.** Ten conditions have no measurement (fleet capacity) and the 3.6 V endpoint fails; the 3.3 V grid has one unit at each of four MOS corners and nothing at -40 C. No row-7 number is ratified here; the
  warm-started lock times are inputs to a decision record, not a spec value.
- **Not re-verified here**: cold-start acquisition; other bands, bias or
  divider settings; any post-layout behaviour (the extracted-leg work stays
  with `sg13cmos5l-klt-pex-signoff`); row 10 (reference spur); the
  behavioural-divider control arm.
- **Monte Carlo on the extracted charge pump** remains a separate,
  untracked characterization gap (#672 keeps listing it); nothing here
  touches it.
