# RECORD-005: row 7 across PVT completed on the DR-010 Amendment 1 charge pump and DR-018 divider — all 17 units measured at 600 MHz, 16 dual-lock, `mos_tt`/27 C/3.6 V fails in the divider on both of its runs

- **Slug**: `sg13cmos5l-closed-loop-real-divider`
- **Issue**: #672 (DR-010 row 7 across PVT; the fourth campaign the issue
  tracked). Append-only: RECORD-001..004 and ADDENDUM-001..003 are not edited
  and none of their committed bytes is overwritten. Every new artifact of this
  record lives under the new tag `corners/row7-completion/`; the seven units
  RECORD-004 already measured are read from RECORD-004's own committed reports
  under `corners/row7/`, which the offline replay below re-scores unchanged.
  The snapshots and requests were not rebuilt: on this host the generator
  reproduces every `row7/` file byte for byte (see "Reproduce").
- **Scope**: RECORD-003's operating point and 17 real-divider conditions
  (band `00`, `f_ref` = 9.375 MHz, N = 64, 600 MHz, 10 uA bias) on the same
  **frozen** circuit RECORD-004 ran: `pfd` + DR-010 **Amendment 1** `cp`
  (`cp-dr010-amendment1.spice`, #671) + `loop_filter` + `vco` + **DR-018**
  `divider_chain` (`divider_chain-dr018.spice`). 5 MOS corners x {-40, 27,
  125} C at 3.3 V (15 units) plus `mos_tt` / 27 C at 3.0 and 3.6 V, one 10 us
  transient each, schematic-level, pre-layout, real arm only. Resistor corner
  held at `res_typ` everywhere. The issue also asked for one repeat of the
  3.6 V unit; that repeat is this record's one extra fleet run. No spec-row
  number is proposed, amended or relaxed anywhere in this record.
- **Vintage: this is not the design tree's current circuit.** The frozen
  DR-018 `divider_chain` uses `div23_cell` at XD1 and XD2; the committed
  `design/sg13cmos5l/netlist/divider_chain.spice` uses `div23_cell_fast` at
  both and has different logic inside XD0's `div23_cell_first`. The frozen
  VCO has the `inv2x_hv` `XBUF1` buffer; the committed `vco.spice` has
  `XMBP1`/`XMBN1`. Every result below is evidence about the frozen circuit
  only, not about the current divider or VCO.
- **Corner coverage**: **17 of 17 units carry a measured verdict** — 16 locked,
  1 not locked (`mos_tt`/27 C/3.6 V), none missing. Every one of the 17 has
  exactly one grid run, except `mos_ss`/125 C/3.3 V, which has the pre-grid
  probe and the grid's independent repeat (bit-identical, below), and
  `mos_tt`/27 C/3.6 V, which has its grid run and the asked-for repeat
  (bit-identical, below). Nineteen fleet jobs ran in total across RECORD-004
  and this record; every one is graded below and no measured failure is
  dropped.

## Tooling, provenance, fleet

- **Engine**: ngspice-47 on the batch-fleet runner image (binary sha256
  `b53a1e33...784c9e`, `engine_version` "47" on every report), `num_threads=4`,
  `numdgt=12`, per-unit `.option scale=1 reltol=1e-3 vntol=1e-4 abstol=1e-9
  trtol=7`, the same 100 ps maximum timestep, latch initial conditions, 1.23 V
  `vctrl` warm start and 10 us window as RECORD-003 and RECORD-004. klt
  reports the init lines as `digest_reported` but flags
  `batch_ngspice_init_unverified` on every job (the worker does not confirm
  ngspice applied them); disclosed, not graded.
- **klt**: client `0.10.14.dev1239+ga53d10ccab03` on `loom-crew-10` for the
  harvest and the new jobs (RECORD-004's seven jobs ran under `dev890`; the
  fleet runner is the same `0.10.0` for all nineteen, `runner_compatibility`
  `match` on every report), backend `batch`, staged model closure
  (`options.stage_model_inputs`): 17 staged entries per report (the wrapper
  library, 12 model cards, 4 OSDI objects). Every report's
  `environment.staged_model_inputs.source_sha256` is graded against
  RECORD-003's `testbench/pvt/pinned-closure.csv` by the unchanged scorer
  (`corners/row7-completion/staged-pdk-check.json`): **all 16 reports the
  final score read matched all 16 closure files, zero missing, zero sha
  mismatch.**
- **Pins** (as `row7.md` and RECORD-004 resolve them): PDK-PIN
  `ihp-sg13cmos5l` `f7bca32694fe3d58be0cc7d9df4b9f5db7161a14`; PDK
  `ihp-sg13g2` `5cccb161f7492697cfa52eb14dc03beb00bdca9e`. The simulation
  inputs are RECORD-003's byte closure, not whatever either tree installs
  today. On this host `gen_row7_requests.py --pinned-pdk
  /home/ubuntu/share/pdk/ihp-sg13g2` (the SG13G2 model provider `row7.md`
  allows) matched all 16 staged names and SHA-256 digests in
  `pvt/pinned-closure.csv` and regenerated every `row7/` file byte for byte.
  The generated manifest also records the resolved paths on the replay host.
- **Frozen DUTs** (sha256 including the snapshot header, re-hashed for this
  record and equal to RECORD-004's table): `cp-dr010-amendment1.spice`
  `fc167723df79b2736582983d82c7945d5653675046f08e4d0b6706b00db2630f`,
  `divider_chain-dr018.spice`
  `fefbe8bb7672d7d07ac50c59014895c58522aa435e352f30e550e5b969d8f782`.
  Request netlist sha256 (`environment.netlist_sha256` of every report):
  `pll_3v3.cir` `375b0e869dd19ad7d13e3fabfc346fe5a5464e69a726c7859dbb61a34bb81afe`,
  `pll_3v0.cir` `95f1610533495887a51929fc1b3a75da71ddd52c9a483c7457968100e820372a`,
  `pll_3v6.cir` `18f7863e07133e8c9f022a832a1ffd6e68ace3b59a09da4bfa2c23d5cdba98c7`.
- **DC operating point**: every job started from a DC operating point reports
  the info diagnostic `dc_homotopy_recovery`. On the four -40 C units with a
  plain `tran` start (`tt`, `ff`, `sf`, `fs`) dynamic gmin stepping failed
  first and the operating point was recovered by source stepping, which klt
  also surfaces as a `warning` / `nonconvergence` line ("Dynamic gmin stepping
  failed"); that is the DC homotopy path, not a transient failure. The
  `mos_ss`/-40 C `uic` unit skips the operating point and carries no
  diagnostic. The transient ran to completion on every job; no
  `timestep_too_small` abort occurred at any unit. Crossings: 94 `t_ref` and
  1320 `t_clk` on every unit; `t_fb` 94 on every unit except the five with
  the longest acquisitions (1.8-2.2 us: the four plain-start -40 C units and
  `fs`/125 C), which read 93 because the acquisition leaves one fewer FB edge
  inside the window; none truncated on any unit.

## What this record adds to RECORD-004

RECORD-004 measured 7 of 17 units and left 10 without a verdict because the
fleet refused their launches. This record closes that with two steps and no
rebuilt input:

1. **Harvest (`corners/row7-completion/harvest/`).** RECORD-004's set client
   kept running after its 17:52Z cut and finished five more of the fourteen
   3.3 V shards. `--job-status` on every shard at 19:18Z (`harvest/job-status.txt`)
   read shards 0, 3, 4, 11 and 12 `done` (finished 18:18-18:48Z) and shards
   1, 5, 7, 8, 9 still `pending`, never launched. The five finished shards
   were collected at 19:13-19:14Z, each by its own job id with the member's
   own `-o` directory (`klt sim 3v3.request.json --backend batch --attach
   <job id> -o grid-jobs/3v3`), and are committed as `harvest/shard-NN.report.json`.
   The shard map as it stood is `harvest/batch-shards.json`.
2. **New submissions (`corners/row7-completion/requests/`, `grid-jobs2/`).**
   The five still-pending shards, the `uic` unit and the 3.6 V repeat were
   submitted fresh at 19:16:07Z as one seven-member `--batch-set` with
   `--wait-for-capacity 600 --capacity-retries 3 --max-in-flight 7`, from a
   run directory the generator had just reproduced byte for byte. Five
   members are single-unit slices of the frozen `3v3.request.json` — the
   same netlist, models, analysis, measurements, `options` and `batch` keys,
   with the one unit's `corners.units` entry — which is exactly the job the
   fleet receives per shard under the request's own `max_units_per_job: 1`.
   The sixth is the frozen `cold-uic.request.json` unmodified. The seventh,
   `3v6-repeat.request.json`, is a byte-identical copy of the frozen
   `3v6.request.json` under a new stem so the set gives it its own member
   directory and the repeat keeps its own receipt. The five slices and the
   repeat's copy are committed under `requests/` with their sha256 in this
   record's replay.

A `--collect-partial` on a copy of the shard map was tried first and is
refused by the installed client (`harvest/collect-partial-refused.log`): the
basename must be `batch-shards.json` (`batch_shard_manifest_filename`), and
then `resume_fingerprint_mismatch`, because the map "was written before
`options.ngspice_init` was fingerprinted, with nothing to show which lines
produced it". The refusal itself names the per-shard `--attach <job id>`
used above; nothing was re-launched by it.

## The 17-unit table

Lock criterion: RECORD-003's scorer, unchanged (`pvt_metrics.py`): per
reference cycle `|df/f_ref| < 1 %` AND `|phase| < 5 % T_ref`, held for >= 20
consecutive cycles and on every one of the final 20; trace built from the
`t_ref`/`t_fb` crossing series by `mismatch_gain_metrics.lock_trace_from_edges`.
Static phase is the mean over the final 20 reference cycles; currents are
8-10 us averages per supply domain; `clk per FB period` counts VCO rising
edges between consecutive FB rising edges from 7.8 us (the first bucket is
the window boundary). Full rows are `corners/row7-completion/pvt_units.csv`.

| Unit (`mos`/T/Vdd) | klt | Verdict | Lock (ns, warm) | Longest run (cycles) | Static phase mean (min-max, % `T_ref`) | `f_vco` 8-10 us (MHz) | `vc_avg` (V) | `i_pfd`/`i_cp`/`i_vco`/`i_div` (uA) | clk per FB period | Failing block |
|---|---|---|---|---|---|---|---|---|---|---|
| tt / -40 / 3.3 | pass | **locked** | 2133 | 74 | 2.076 (2.027-2.148) | 600.012 | 1.127 | -25.1/-61.5/-1569.6/-1398.5 | {58: 1, 64: 19} | - |
| tt / 27 / 3.3 | pass | **locked** | 213 | 92 | 1.845 (1.805-1.899) | 599.995 | 1.260 | -25.3/-62.0/-1460.1/-1408.7 | {57: 1, 64: 19} | - |
| tt / 125 / 3.3 | pass | **locked** | 320 | 91 | 1.362 (1.322-1.416) | 600.005 | 1.292 | -25.8/-62.0/-1294.3/-1440.6 | {57: 1, 64: 19} | - |
| ss / -40 / 3.3 (uic) | pass | **locked** | 960 | 85 | 1.878 (1.837-1.914) | 600.002 | 1.089 | -24.1/-60.6/-1412.3/-1341.4 | {57: 1, 64: 19} | - |
| ss / 27 / 3.3 | pass | **locked** | 320 | 91 | 1.580 (1.496-1.669) | 600.048 | 1.229 | -24.3/-61.5/-1319.9/-1350.7 | {57: 1, 64: 19} | - |
| ss / 125 / 3.3 | pass | **locked** | 427 | 90 | 1.103 (1.013-1.183) | 600.017 | 1.387 | -24.8/-61.9/-1206.9/-1382.2 | {57: 1, 64: 19} | - |
| ff / -40 / 3.3 | pass | **locked** | 1813 | 77 | 2.159 (2.106-2.254) | 599.986 | 1.208 | -26.2/-62.2/-1766.7/-1467.8 | {58: 1, 64: 19} | - |
| ff / 27 / 3.3 | pass | **locked** | 533 | 89 | 2.193 (2.121-2.287) | 599.998 | 1.192 | -26.4/-62.1/-1582.6/-1476.9 | {58: 1, 64: 19} | - |
| ff / 125 / 3.3 | pass | **locked** | 320 | 91 | 1.541 (1.479-1.600) | 600.017 | 1.235 | -27.0/-62.2/-1395.6/-1509.4 | {57: 1, 64: 19} | - |
| sf / -40 / 3.3 | pass | **locked** | 1920 | 76 | 1.870 (1.817-1.965) | 599.979 | 1.209 | -25.2/-61.7/-1568.1/-1402.9 | {57: 1, 64: 19} | - |
| sf / 27 / 3.3 | pass | **locked** | 320 | 91 | 1.581 (1.542-1.628) | 599.994 | 1.342 | -25.4/-62.1/-1460.1/-1412.9 | {57: 1, 64: 19} | - |
| sf / 125 / 3.3 | pass | **locked** | 427 | 90 | 1.135 (1.116-1.155) | 600.005 | 1.401 | -25.9/-62.1/-1305.7/-1444.8 | {57: 1, 64: 19} | - |
| fs / -40 / 3.3 | pass | **locked** | 2240 | 73 | 2.264 (2.182-2.334) | 600.028 | 1.046 | -25.0/-61.2/-1574.3/-1396.8 | {58: 1, 64: 19} | - |
| fs / 27 / 3.3 | pass | **locked** | 533 | 89 | 2.234 (2.193-2.274) | 600.004 | 1.123 | -25.2/-61.6/-1444.6/-1406.9 | {58: 1, 64: 19} | - |
| fs / 125 / 3.3 | pass | **locked** | 1813 | 77 | 1.565 (1.415-1.635) | 600.006 | 1.187 | -25.7/-61.8/-1283.2/-1438.5 | {57: 1, 64: 19} | - |
| tt / 27 / 3.0 | pass | **locked** | 320 | 91 | 1.533 (1.472-1.646) | 600.002 | 1.191 | -22.6/-61.4/-1227.7/-1246.4 | {57: 1, 64: 19} | - |
| tt / 27 / 3.6 | pass | **not_locked** (grid run; the repeat below is identical) | - | 12 | 2.057 (0.365-3.695) | 599.939 | 1.348 | -28.1/-62.5/-1705.8/-1578.6 | {58: 1, 63: 2, 64: 15, 65: 2} | divider_chain (miscount in-loop) |

One score is committed, `corners/row7-completion/` (17 rows, 16 locked, 1 not
locked, 0 without a verdict). The scorer read sixteen report files: the five
harvest shards, the seven new members, RECORD-004's `3v3-partial`, `3v0` and
`3v6` reports and its probe, and the 3.6 V repeat last. It keeps the first
passing attempt per unit, so the grid's own repeat supplies the `ss`/125 C
row (the probe is retained in the job history), the original 3.6 V run
supplies that row, and the 3.6 V repeat is also scored on its own under
`corners/row7-completion/3v6-repeat/` so its verdict and numbers are on
record beside the original's.

Readings:

- **Sixteen of the seventeen units meet the dual-lock criterion, at every
  3.3 V condition and at the 3.0 V endpoint.** Every locked unit holds it
  from its lock time to the end of the 10 us window (73-92 cycles), with
  static phase 1.103-2.264 % of `T_ref` per-unit mean (single-cycle envelope
  over the final 20 cycles 1.013-2.334 %; earlier cycles of a lock run reach
  higher, e.g. 4.93 % at the first one of `mos_sf`/-40 C) — under the 5 % bound with about 2.2x margin at the worst
  corner (`fs`/-40 C, 2.264 %) — and `f_vco` 599.979-600.048 MHz. Every
  locked unit reads exactly 64 clk edges in all 19 full FB periods of its
  8-10 us window; the one 57- or 58-edge bucket is the `t_clk` window's
  alignment boundary, as on every RECORD-003 unit, not a miscount.
- **All five -40 C units lock**, which RECORD-004 could not say: `tt`/-40 C
  2.076 % (2133 ns warm), `ss`/-40 C `uic` 1.878 % (960 ns), `ff`/-40 C
  2.159 % (1813 ns), `sf`/-40 C 1.870 % (1920 ns), `fs`/-40 C 2.264 %
  (2240 ns). Settled `vctrl` spans 1.046-1.401 V over the sixteen locked units,
  inside the `cp` compliance range at every corner.
- **`mos_tt` / 27 C / 3.6 V does not lock, and does not lock twice.** The
  grid run (`klt-sim-6aced2f75012`, RECORD-004) and the repeat
  (`klt-sim-c7f25e190dff`, this record, a different spot instance 2 h 42 min
  later) return **bit-identical** edge series and measurements: all 94 `t_ref`,
  94 `t_fb` and 1320 `t_clk` crossings and all seven `.meas` scalars are
  equal, crossing for crossing. So the verdict is not a numerical fluke of
  one instance: on this frozen deck, at 3.6 V and `mos_tt`/27 C, the
  in-loop divider miscounts — of the 19 full FB periods from 7.8 us, 15 carry
  exactly 64 clk edges, two carry 63 and two carry 65 — and the longest
  dual-lock run is 12 cycles, under the 20 the criterion needs. Static phase
  over the final 20 cycles spans 0.365-3.695 % of `T_ref` around a 2.057 %
  mean. All 20 cycles meet the 5 % phase limit. Seven exceed the 1 %
  frequency limit, with a peak absolute frequency error of 1.712 %.
  `vctrl` sits mid-range (1.291-1.543 V over 8-10 us,
  mean 1.348 V, where RECORD-003 locked on the earlier chain), ruling out
  VCO reach or `cp` drive. The failure is retained with its traces
  (`corners/row7/reports/3v6.report.json` and
  `corners/row7-completion/reports/3v6-repeat.report.json`). Which stage
  fails, and why 3.6 V and not 3.0 V, is not isolated here and belongs with
  the divider trackers (#514, #735).
- **The grid's independent repeat of `mos_ss` / 125 C is also bit-identical
  to the pre-grid probe** (shard 4 `klt-sim-ecf9cd261f52` vs probe
  `klt-sim-a2c47fb8fc95`: every crossing and scalar equal). RECORD-004 could
  only carry the probe's result; the grid now confirms it on its own run.
  The corner RECORD-003's divider failed locks at 1.103 % of `T_ref`, the
  smallest static phase of the seventeen.
- **Reproducibility, measured**: two units were each run twice on separate
  `m6i.4xlarge` spot instances, and both pairs agree to the last printed
  digit (12-digit `numdgt`), one locked and one not. The fleet's
  simulator-determinism premise that RECORD-003 and RECORD-004 relied on is
  here observed rather than assumed.
- **Against RECORD-003 on all seventeen conditions** (both the `cp` and the
  divider changed, so no difference below is attributed to either one):
  sixteen lock in RECORD-003 and sixteen here, but not the same sixteen —
  `mos_ss`/125 C locks only here and `mos_tt`/27 C/3.6 V locked only in
  RECORD-003 (960 ns, 1.945 %). Of the fifteen locked in both, the warm lock
  time is unchanged on ten (within 1 ns) and moved on five (`tt`/27 C
  320 -> 213 ns, `tt`/-40 C 2027 -> 2133, `ss`/-40 C 853 -> 960, `fs`/-40 C
  640 -> 2240, `fs`/125 C 1707 -> 1813 ns); static phase moved -0.20 to
  +0.37 pp; settled `vctrl` differs by at most 4.76 mV (`fs`/125 C). Over all
  seventeen measured units `i_div` is 2.1-2.7 % higher than RECORD-003's and
  `i_vco` 0.9-1.4 % higher with the VCO frozen at the same export; `i_cp` is
  -60.6 to -62.5 uA (RECORD-003 -60.6 to -62.6) and `i_pfd` -22.6 to -28.1 uA
  (-22.5 to -28.2). Whole-loop 8-10 us totals run 2.56 to 3.37 mA over the
  seventeen units.
- **Against RECORD-010's open-loop prediction** (sg13cmos5l-cp-icp-trim,
  same `cp`): at the 10 uA code and 9.375 MHz its largest predicted static
  phase error is 1.41 % of `T_ref` (its 3.67 % belongs to 24.4058 MHz).
  Thirteen of the sixteen locked means are above 1.41 % (up to 2.264 % at
  `fs`/-40 C) and three below (`ss`/125 C 1.103 %, `sf`/125 C 1.135 %,
  `tt`/125 C 1.362 %), so the closed-loop results are not bounded by that
  prediction. All sixteen are inside the 5 % phase limit. At 3.3 V the
  means span 1.103-1.565 % at 125 C and 1.580-2.234 % at 27 C. At -40 C the four
  plain-start units span 1.870-2.264 % (`sf` to `fs`). Including the
  `ss`/`uic` unit at 1.878 % gives the same range across all five.

## Verdict and what row 7 can and cannot say

- **Lock: 16 of 17 conditions; coverage 17 of 17.** The one failure is the
  3.6 V endpoint at `mos_tt`/27 C, reproduced bit-identically on a second
  run. Every 3.3 V condition across all five MOS corners and all three
  temperatures locks, as does the 3.0 V endpoint.
- **Static phase**: on the sixteen locked units the final-20-cycle mean is
  1.103-2.264 % of `T_ref` with each of those 20 cycles inside 2.334 %. Earlier
  cycles of a lock run reach higher (4.93 % at the first one of `mos_sf`/-40 C)
  and still meet the 5 % criterion. This holds at every locked condition, with the Amendment 1 buffer's
  offset. The sixteen locked conditions are R-2 evidence on the frozen
  circuit only, neither on the current divider and VCO nor post-layout.
- **Row 7 stays open.** One of the seventeen conditions fails, on a circuit
  that is not the current design; the campaign can say the frozen loop locks
  across the 3.3 V PVT plane at 600 MHz on the amended `cp` and the DR-018
  divider and cannot say it locks at the 3.6 V endpoint. No row-7 number,
  lock time or phase is ratified or proposed here; the warm-started lock
  times (213-2240 ns) are inputs to a decision record, not a spec value, and
  they are not cold-start acquisitions.

## Fleet attempt history (the canary ledger)

The seven-member set was submitted at 19:16:07Z from `loom-crew-10` with
`--wait-for-capacity 600 --capacity-retries 3 --max-in-flight 7`; the client
ran detached so a session timeout could not kill it, and every member
finished with `status: pass` (`grid-jobs2/set-manifest.json`, the full
client log `grid-jobs2/client-log.txt`, per-member `batch-receipt.json` and
`batch-run-history.json`). The fleet was over-subscribed throughout: at
submit 400 vCPU were running with 128 admitted-but-unlisted and 288 held by
nine launches of unconfirmed admission against the 640 budget, and by
19:26Z 464 running plus 192 in flight and 832 held by 26 waiting launches.
Every refusal named `batch_no_capacity` / `shared_vcpu_budget`.

| Unit | Job | Outcome |
| --- | --- | --- |
| `tt` / 27 / 3.3 | `klt-sim-f773659c5ae4` | launched 19:16:42Z, done in 1433 s, pass, locked |
| `ff` / 125 / 3.3 | `klt-sim-a67327bae053` | launched 19:16:42Z, done in 1296 s, pass, locked |
| `sf` / 27 / 3.3 | `klt-sim-97eeb24767ec` | one refusal; launched 19:17:48Z, done in 1443 s, pass, locked |
| `tt` / 27 / 3.6 repeat | `klt-sim-c7f25e190dff` | one refusal; launched 19:17:55Z, done in 1465 s, pass, not locked (identical to the original) |
| `ff` / -40 / 3.3 | `klt-sim-16cc3f6304af` | refused until 19:22Z (464 running + 832 held by 26 waiting launches); launched 19:22:11Z, done in 2746 s, pass, locked |
| `ss` / -40 / 3.3 (uic) | `klt-sim-c99b289cdb63` | refused until 19:27Z; launched 19:27:24Z, done in 1823 s, pass, locked — the unit RECORD-004's `cold-uic` member never launched in four submissions |
| `sf` / -40 / 3.3 | `klt-sim-f2526da155c1` -> `klt-sim-422904205c73` | first submit refused for its whole 600 s budget; the client re-submitted the member (retry 1 of 3) as a new job without withdrawing the first, because the provisioner does not support cancel-queued (klayout-tools#10053); launched 19:28:13Z, done in 2691 s, pass, locked |
| shards 0, 3, 4, 11, 12 (harvest) | `d0fba3bd4112`, `9b1d64d80c80`, `ecf9cd261f52`, `5c22d52ef9d2`, `aec21ed1aeba` | submitted by RECORD-004's client at 16:26Z, launched by it after the 17:52Z cut, done 18:18-18:48Z (1341-2441 s), collected here by job id, pass |

- **Left on the fleet.** The never-launched first `sf`/-40 C submission
  (`klt-sim-f2526da155c1`) was cancelled after the set finished, with the
  command the client's own notice names; its S3 prefix is left in place.
  RECORD-004's five still-pending shards (1, 5, 7, 8, 9: `1d6107143087`,
  `a1c09e110c05`, `64a2bfd57bbf`, `6c2d355c681a`, `6f0996d15999`) are not
  this record's submissions and were not touched; at 19:18Z each still read
  `pending` and may still hold a launch reservation.
- **klt behaviour noted** (not filed as a new gap; the capacity pattern
  matches the open launch-admission follow-ups 2AMLogic/2am#10327 and #10334
  that RECORD-004 cites): a `--collect-partial` on a shard map written by an
  older client is refused for a missing `options.ngspice_init` fingerprint
  (#10900's per-shard remedy works), and a member whose 600 s budget expires
  is re-submitted under a new job id while the refused one stays queued and
  keeps its reservation (klayout-tools#10053).

## Reproduce

Each block starts with `set -e`, so the first failed copy, scorer or comparison
stops it (before any batch submission). Run each in its own shell (`bash`).

    set -e
    cd sim/sg13cmos5l-closed-loop-real-divider/testbench
    run=$(mktemp -d)
    # PINNED_PDK = the pinned CMOS5L tree or its SG13G2 model provider
    # The generator checks the staged names and digests against pvt/pinned-closure.csv.
    python3 -I gen_row7_requests.py --pinned-pdk "$PINNED_PDK" "$run"
    for file in row7/*; do cmp "$file" "$run/${file##*/}"; done
    # the frozen single-unit requests this record submitted (corners/row7-completion/requests/)
    for f in 3v3-tt-27c 3v3-ff-40c 3v3-ff-125c 3v3-sf-40c 3v3-sf-27c 3v6-repeat; do
        cp ../corners/row7-completion/requests/$f.request.json "$run/"; done
    cmp "$run/3v6-repeat.request.json" row7/3v6.request.json   # byte-identical copy
    (cd "$run" && klt sim --batch-set 3v3-tt-27c.request.json 3v3-ff-40c.request.json \
        3v3-ff-125c.request.json 3v3-sf-40c.request.json 3v3-sf-27c.request.json \
        cold-uic.request.json 3v6-repeat.request.json \
        --wait-for-capacity 600 --capacity-retries 3 --max-in-flight 7 \
        -o grid-jobs2 --format json --report-out grid-jobs2/grid.report.json)

Offline replay of the committed score from the archived reports (no
simulation; same `testbench/` directory). `$C5` is `../corners/row7-completion`
and `$C` is `../corners/row7`; the probe report is archived as
`probe/report.json` and was scored under the name `probe.report.json`:

    set -e
    C5=../corners/row7-completion; C=../corners/row7; run=$(mktemp -d)
    cp "$C/probe/report.json" "$run/probe.report.json"
    score() {  # $1 = out dir, rest = reports
        out=$1; shift
        python3 -I pvt_metrics.py --pinned-closure pvt/pinned-closure.csv \
            --real-netlist row7/pll_3v0.cir --real-netlist row7/pll_3v3.cir \
            --real-netlist row7/pll_3v6.cir --expected-units row7/units.csv \
            --out-dir "$out" "$@"
    }
    score "$run/score" "$C/reports/3v3-partial.report.json" \
        "$C5/harvest/shard-00.report.json" "$C5/harvest/shard-03.report.json" \
        "$C5/harvest/shard-04.report.json" "$C5/harvest/shard-11.report.json" \
        "$C5/harvest/shard-12.report.json" "$C5/reports/3v3-tt-27c.report.json" \
        "$C5/reports/3v3-ff-40c.report.json" "$C5/reports/3v3-ff-125c.report.json" \
        "$C5/reports/3v3-sf-40c.report.json" "$C5/reports/3v3-sf-27c.report.json" \
        "$C/reports/3v0.report.json" "$C/reports/3v6.report.json" \
        "$C5/reports/cold-uic.report.json" "$run/probe.report.json" \
        "$C5/reports/3v6-repeat.report.json"
    for f in pvt_units.csv pvt_summary.json batch-jobs.csv staged-pdk-check.json; do
        cmp "$run/score/$f" "$C5/$f"; done
    python3 -I pvt_metrics.py --pinned-closure pvt/pinned-closure.csv \
        --real-netlist row7/pll_3v0.cir --real-netlist row7/pll_3v3.cir \
        --real-netlist row7/pll_3v6.cir --out-dir "$run/3v6-repeat" \
        "$C5/reports/3v6-repeat.report.json"
    for f in pvt_units.csv pvt_summary.json batch-jobs.csv staged-pdk-check.json; do
        cmp "$run/3v6-repeat/$f" "$C5/3v6-repeat/$f"; done

From `testbench/`, `python3 -I test_pvt_metrics.py` checks both 3.6 V
traces against the two lock limits, the cold ranges against the scored units
and the locked phase means against RECORD-010's 10 uA, 9.375 MHz predictions.

RECORD-004's own replay (its "Reproduce" block, unchanged) still reproduces
`corners/row7/`, `corners/row7/grid-score/` and `corners/row7/probe/` byte
for byte from its committed reports; nothing of RECORD-004's is re-scored
into its own directories. The `lock_time_s` of the 3.6 V row is 427 ns, the
start of its longest (12-cycle) partial run, not an acquisition time; the
table shows none.

The sha256 of the reports the final score read (first 16 and last 4 hex):
`harvest/shard-00` `c1e80b8b4bfd146a...1916`, `shard-03` `21c16dec7c7821bc...02c2`,
`shard-04` `2251b5800e4a8d98...cdeb`, `shard-11` `e6f1b46d02aa9a10...12d4`,
`shard-12` `637c9c96ff79451f...cdde`; `reports/3v3-tt-27c` `bf10c5d1d7080bb7...3bf1`,
`3v3-ff-40c` `dc3f397cb6ecf3b2...944f`, `3v3-ff-125c` `c99bf1751776b2a1...af3d`,
`3v3-sf-40c` `bbf9b16fe4ea612a...926c`, `3v3-sf-27c` `e3c0a5cd30d335f5...c79a`,
`cold-uic` `5792e7a28606aa69...79b7`, `3v6-repeat` `ad41f8fda6dc0a43...cbb9`;
RECORD-004's four as it lists them. The five single-unit request slices:
`3v3-tt-27c` `9e8637e250d5285c...e499`, `3v3-ff-40c` `7ac659e3e56c55eb...9fb4`,
`3v3-ff-125c` `b8de216901ed1ab8...7872`, `3v3-sf-40c` `74c9d87d135bd2fe...e751`,
`3v3-sf-27c` `9377146c1c102ce2...556f`; `3v6-repeat` equals `row7/3v6.request.json`.

## What this does and does not establish

- **Establishes** (schematic, pre-layout, one 10 us run per unit plus two
  bit-identical repeats, simulator-determinism observed, staged pinned
  closure verified per report): on the frozen DR-010 Amendment 1 charge
  pump, DR-018 divider and pre-#356 VCO (not the current divider or VCO), at
  the RECORD-002 operating point, the real-block closed loop meets the
  dual-lock criterion — including the 5 % static-phase bound — at 16 of the
  17 PVT conditions: all fifteen 3.3 V conditions across five MOS corners
  and three temperatures, and the 3.0 V endpoint, with warm-started
  acquisitions of 0.21-2.24 us and static phase 1.103-2.264 % of `T_ref`;
  and it does not meet it at `mos_tt`/27 C/3.6 V, where the in-loop divider
  miscounts on two bit-identical runs.
- **Row 7 stays open.** The 3.6 V endpoint fails on the frozen circuit, and
  nothing here is evidence on the current divider or VCO or post-layout. No
  row-7 number is ratified; the warm-started lock times are inputs to a
  decision record, not a spec value.
- **Not re-verified here**: cold-start acquisition (the `uic` unit is a
  solver-start variant of the same warm start, not a cold start); other
  bands, bias or divider settings; any post-layout behaviour (the
  extracted-leg work stays with `sg13cmos5l-klt-pex-signoff`); row 10
  (reference spur); the behavioural-divider control arm; the stage inside
  `divider_chain` that miscounts at 3.6 V (#514, #735).
