# RECORD-004: full-PVT two-sign trip ladder of the SG13G2 `lock_detector` at 3.5, 24.4 and 50 MHz — DR-015's band met at few corners, the 3.5 MHz end regresses (issue #303)

- **Slug**: `sg13g2-lock-detector-window`
- **Issue**: #303 (Part of #296, operator ruling r7-q30 option 2; child 3 of
  3; graded against the provisional band of DR-015 Decision 3). Append-only;
  it edits neither RECORD-001/002/003 nor any committed `corners/` file of
  theirs. New outputs carry the `fullpvt_` names.
- **Question**: at each of the 135 PVT/supply combinations (the consumer's 45
  corners at 3.0, 3.3 and 3.6 V) at 3.5, 24.4 and 50 MHz, for both signs of
  phase error, where do the settled `LOCK` trips lie, and do they meet
  DR-015 Decision 3's assertion and release bands, the half-period reach, the
  hysteresis floor and the no-chatter criterion? Did the #302 re-size that
  RECORD-003 measured at 50 MHz move the 3.5 and 24.4 MHz range ends?
- **Result**. One delay deck per combination clears the 2.5 ns floor at all
  135 (loaded 2.636–7.067 ns). The settled-flag ladders meet DR-015's band at few of the 135 combinations at any frequency,
and bracket resolution limits the remaining grades. Verdicts
over the 270 corner × sign rows per frequency (pass / miss / unresolved): **50 MHz 21 / 143 /
106, 24.4 MHz 51 / 70 / 149, 3.5 MHz 8 / 246 / 16**. At 50 MHz both trips lie inside their
bands at 124 rows (62 of 135 corner/supply combinations): 21 also clear
hysteresis and reach, 8 fail hysteresis
outright (`d_hi − a_lo` under the floor), and 95 have a hysteresis the brackets cannot resolve.
131 rows assert above the 25 % ceiling and 100 release above 37 %.
At 3.5 MHz the #302 sizing asserts below 10 % of `T_ref` at 121 corners and releases below 17 %
at 86, where RECORD-002's #82 sizing asserted at 7.4–20.2 % and released at 14.8–35.3 % at the
shared corners: the 50 MHz re-size moved the slow range end further below the band's floors. The
flag never left its rail inside an observation window at any of 9,149 settled copies, the signs give different overall verdicts at three corner/frequency combinations, and the 2.5 ns delay floor holds at all 135 combinations.
- **DUT — one netlist**: the #302 sizing as committed,
  `design/netlist/lock_detector.spice` sha256
  `7f531a74d7bcaa6cc9b636f70208f15fefe5083dd5fc6fa963291a92531f1403` (last
  changed by `dc642daa`, the #637 merge; HEAD at the run `4221ad54`):
  `XRPU w=0.5u l=700u`, `XMPD 0.25u/8u`, `XCW cap_cmim 45u/45u`,
  `XDW.XC1 cap_cmim 37u/37u`, `schmitt_hv` feedback 2:1. Every deck inlines
  that file byte for byte; no parameterized cell is used.
- **Testbench**: `testbench/run_tb303.py` on the deck generators
  `testbench/tb50_decks.py` adds (`signladder_deck`, `delay_deck`). The
  ladder decks keep RECORD-003's `tb_hyst_diag.sp.tmpl` stimulus, solver
  options (`reltol=1e-3 abstol=1e-10 vntol=1e-5 chgtol=1e-13 itl4=5000
  gmin=1e-11`), `tstep = T_ref/25`, `.ic` starts and the four-RC settling
  budget; only the copies per deck and the reported windows differ.
- **Model provenance (recovered 2026-12-28)**. The original jobs resolved the
  model cards and OSDI objects on each runner through `$PDK_ROOT/ihp-sg13g2`.
  All 20 contributing jobs have a launch record naming AMI
  `ami-001472b34c8e75632` (image pin digest `e100670f...`), and a
  `worker_environment.json` naming PDK 0.3.0 install sha256 `8427eaeb...`
  (`corners/fullpvt_runner_models.tsv`). That hash is the image's pinned PDK
  artifact (`ngspice47p1-ihp-sg13g2-0.3.0-pycell1-osdi-noble-x86_64.tar.gz`).
  The artifact was downloaded and hashed. Its model cards and OSDI objects
  (`corners/fullpvt_runner_model_files.sha256.csv`) are byte-identical to the
  16 SG13G2 files staged from PDK ihp-sg13g2 revision
  `5cccb161f7492697cfa52eb14dc03beb00bdca9e` (IHP-Open-PDK v0.3.0) in the SG13CMOS5L lane's
  `staged_pdk_pinned303.sha256.csv`; `cornerCAP.lib`, not in that manifest,
  matches the card in the v0.3.0 build input. The per-file link to the
  20 jobs rests on the runners' install markers.

  The active `cap_typ`, `cap_bcs` and `cap_wcs` sections of `cornerCAP.lib`
  all include `capacitors_mod.lib`, which defines `cap_cmim`. The
  [artifact publication receipt](https://github.com/2AMLogic/2am/issues/8122#issuecomment-7480832853)
  binds the installed archive to builder commit `ae9cacaa7`. Its
  [build recipe](https://github.com/2AMLogic/2am/blob/ae9cacaa7888925322c2147cdac28e439f6e3c7d/infra/aws/build-ihp-pdk-artifact.py#L213-L236)
  verifies the v0.3.0 source archive (`f6afb7a8d2adf3e40acd3fd2c7892fc93510e6f760565409a8df2b5b242254fc`)
  and packages its ngspice model directory unchanged. The file extracted from
  that verified **build input** is byte-identical to the
  [file at `5cccb161`](https://github.com/IHP-GmbH/IHP-Open-PDK/blob/5cccb161f7492697cfa52eb14dc03beb00bdca9e/ihp-sg13g2/libs.tech/ngspice/models/capacitors_mod.lib).
  Its SHA-256 is `94b569e695fd8a223a5a49a5b5a6b0d8a62408820bf0c2ed9dbcb0a8ab7d957e`.
  The ledger labels this row `runner_build_input`. Direct extraction of this
  last file from the **published runner archive** remains unverified. To check
  it with a local copy, set `RUNNER_ARCHIVE` to the tarball and run:

  ```bash
  set -o pipefail
  echo "8427eaebcedbd3eddcd085dd07494bc86557e73e7e3efb8aac12d1ae02e34708  $RUNNER_ARCHIVE" | sha256sum -c - || exit 1
  cap_file=$(mktemp)
  tar -xOzf "$RUNNER_ARCHIVE" ihp-sg13g2/libs.tech/ngspice/models/capacitors_mod.lib > "$cap_file" || exit 1
  echo "94b569e695fd8a223a5a49a5b5a6b0d8a62408820bf0c2ed9dbcb0a8ab7d957e  $cap_file" | sha256sum -c -
  ```

  A replacement delay request (`klt-sim-d4b62a0b1727`) failed on upload and
  produced no measurements; it is not needed for this link.
- **Tools**: ngspice-47 on the fleet (`engine_version` 47), runner klt
  0.10.0, client `klt` 0.10.8.dev231+g8dc62a87db67. Two single-unit debug
  probes on the dispatch host (ngspice-47p1) reproduced the deck's measures
  (delay 4.155/4.206 ns bare/loaded at nominal; the 4-copy 50 MHz probe ran
  211 s) before the fleet submissions; they are not evidence.
- **Method**:
  1. *Delay floors* (135 decks, one per combination, `corners/fullpvt_delay.csv`).
     `t_bare`: ideal 100 ps step into the isolated `delaywin_hv`, rising
     half-supply crossings at `IN` and `OUT`. `t_loaded`: the same crossings
     at `ERR` and `ERRD` inside the complete cell with `XNW` connected,
     driven by one PFD-style pair (UP leads DN by 14 ns, 1 ns reset pulse), so
     `ERR` stays high 14.1–14.3 ns, past both crossings. Nothing in the deck
     depends on `f_ref`: one unit serves every frequency row.
  2. *Two-sign ladder* (1080 decks per frequency, 2 copies each). Per corner
     and frequency, four assertion anchors (`0.10, 0.12, 0.24, 0.26` of
     `T_ref`: the 11 % and 25 % band edges ± 1 %) from a **discharged start**
     (`VWIN = 0`: the inward sweep; `LOCK` settles low once τ < `a`) and four
     release anchors (`0.17, 0.19, 0.36, 0.38`: the 18 % and 37 % edges ± 1 %)
     from a **charged start** (`VWIN = VDD`: the outward sweep; `LOCK`
     settles high once τ > `d`). Each deck holds the positive (UP leads DN)
     and the negative (DN leads UP) stimulus on the same τ; the leading pulse
     is `τ + 0.5 ns`, the lagging one 0.5 ns, both end together (the common
     PFD reset), so `ERR` is high for exactly τ under either sign.
  3. *Settling*: `tstop = ceil(n·RC·f_ref)/f_ref + 2 T_ref` with the measured
     `XRPU`·`XCW` of `corners/rc_sizing.csv` at 700 µm/45 µm and `n` = 4
     (50 MHz), 5 (24.4 MHz), 6 (3.5 MHz), then two windows of two periods:
     the VWIN average over `[tstop − 4T, tstop − 2T]` and over
     `[tstop − 2T, tstop]`, and the `LOCK` extrema over the second. A copy
     is *settled* when its rail is clean (`LOCK` min > 0.7 VDD or max <
     0.3 VDD) and VWIN extrapolated to rest (`v₂ + (v₂ − v₁)·q/(1 − q)`,
     `q = exp(−2T_ref/RC)`) cannot carry it across the trip that would flip
     it (`> V_TH−` for IN, `< V_TH+` for OUT; the trips are RECORD-003's
     measured `vth_rising_v`/`vth_falling_v` of the same Schmitt). TOG and
     unsettled copies grade nothing and are named in the trip row's note.
  4. *Grades* (DR-015 Decision 3): assertion bracket `(a_lo, a_hi]` from the
     last settled-IN to the first settled-OUT discharged copy, release `(d_lo,
     d_hi]` from the charged copies likewise; *pass* when wholly inside the
     band, *miss* when wholly outside (including a last IN beyond the
     ceiling, or no IN at all below the floor), else *unresolved*. Reach 1
     when both upper edges ≤ `T_ref/2`, 0 when a lower edge exceeds it.
     Hysteresis uses the lower release edge minus the upper assertion edge
     against `max(0.25 t_bare, 0.25 t_loaded, 0.0275 T_ref)` and is
     *unresolved* when the brackets straddle that limit. The verdict is a
     *miss* on any definite miss (a floor, a band edge, hysteresis, reach, a
     TOG rail anywhere on the ladder), *unresolved* while any criterion is
     unresolved, *pass* only when every criterion passes. The starts are graded
     independently. Conflicting IN/OUT order invalidates that start's edges.
     A separation pass needs only `d_lo − a_hi` and a fail needs only
     `d_hi − a_lo`. An invalid edge supplies neither bound.
- **Reproduce the published grades** from the saved window averages, measured
  RC, Schmitt thresholds, rail states and delay measurements. From
  `sim/sg13g2-lock-detector-window`, these commands reproduce both the raw
  table (including the calculated asymptote and settled flag) and trip table
  at the published precision. No simulator or fleet access is needed.

  ```bash
  B=testbench/run_tb303.py
  mkdir -p W/replay
  for l in 3p5 24p4 50; do
    raw=fullpvt_ladder_raw_${l}mhz.csv
    trips=fullpvt_trips_${l}mhz.csv
    python3 "$B" signl-regrade "corners/$raw" "W/replay/$raw" "W/replay/$trips" \
      --rc 700,45 --delay corners/fullpvt_delay.csv
    cmp "corners/$raw" "W/replay/$raw" && cmp "corners/$trips" "W/replay/$trips" || exit 1
  done
  python3 testbench/summarize303.py
  ```

- **Rebuild the job inputs** from the same directory. Work names below match
  `corners/fullpvt_jobs.tsv`. Each directory holds `meta.json` and
  `request/request.json`. The original refinement used RECORD-003's per-corner
  model, offset by ±1 % of the period, with the same RC budget as the anchors.
  The measured netlist connects the XRPU body to `sub!`. Commit `494ed186`
  subsequently connected it to `VSS`. The historical netlist reproduces all
  268 deck hashes in `corners/rf24_1_report_unreduced.json.gz`.

  ```bash
  B=testbench/run_tb303.py
  mkdir -p W
  N=W/lock_detector.spice
  git show 4221ad5417f55656220d8f40e8f87f3244c67efe:design/netlist/lock_detector.spice > "$N" || exit 1
  echo "7f531a74d7bcaa6cc9b636f70208f15fefe5083dd5fc6fa963291a92531f1403  $N" | sha256sum -c - || exit 1
  M=corners/trip_model_50mhz.csv
  python3 "$B" delay-build W/delay "$N" consumer135
  for args in 3p5:3.5e6:6:2:1 24:24.4e6:5:4:2 50:50e6:4:6:4; do
    IFS=: read -r l f n anchors refinements <<< "$args"
    opts=(--grid consumer135 --rc 700,45 --settle-rc "$n")
    for ((i=0; i<anchors; i++)); do
      python3 "$B" signl-build "W/sl${l}_$i" "$f" "$N" "${opts[@]}" --shard "$i/$anchors"
    done
    for ((i=0; i<refinements; i++)); do
      rf="W/rf${l}_$i"; if [[ $l == 3p5 ]]; then rf=W/rf3p5; fi
      python3 "$B" signl-build "$rf" "$f" "$N" "${opts[@]}" --shard "$i/$refinements" --refine "$M"
    done
  done
  ```

  For a new fleet run use fresh output directories. For each work `w`
  (including a retry built by `signl-retry-build`), stage the pinned
  SG13G2 tree and retain the manifest and job report:

  ```bash
  python3 "$B" stage-models "$w" "$PINNED_SG13G2"
  mkdir -p "$w/out"
  klt sim "$w/pinned-request/request.json" --backend batch --wait-for-capacity 600 \
    -o "$w/out" --report-out "$w/out/report.json" --format json
  ```

  For the **historical reduction**, use the original job's outputs under
  each named work's `out/<unit>/`. `sl24_1` and `sl50_4` are the two
  primary shards whose failed units were omitted from the 22-unit retry.
  With the primary reports in place, rebuild its unit mapping and place
  the collected outputs of `klt-sim-86969e4deebf` in `W/retry/out`. Keep
  the report as `out/report.json`. No refinement retry contributed rows.
  The following commands name every reduction input explicitly.

  ```bash
  python3 "$B" signl-retry-build W/retry W/sl3p5_{0,1} W/sl24_{0,2,3} W/sl50_{0,1,2,3,5}
  python3 "$B" signl-retry-collect W/retry
  python3 "$B" delay-reduce W/delay W/delay.csv --compare "$M"
  reduce() {
    local l=$1; shift
    python3 "$B" signl-reduce "W/fullpvt_ladder_raw_${l}mhz.csv" "W/fullpvt_trips_${l}mhz.csv" \
      "$@" --delay W/delay.csv --model "$M"
  }
  reduce 3p5 W/sl3p5_{0,1} W/rf3p5
  reduce 24p4 W/sl24_{0,1,2,3} W/rf24_0
  reduce 50 W/sl50_{0,1,2,3,4,5} W/rf50_{0,1,2,3}
  ```

  `rf24_1` (67 corners, `klt-sim-0e903a9f75be`) was absent at reduction and is
  not part of these results. Reducing it, or a fresh run, may change
  convergence or extend coverage. Keep outputs identifiable by job ID.
- **Host / job ids** (`corners/fullpvt_jobs.tsv`; submitted from the dispatch
  worker, instances varied, Spot): | work | content | job id | passed | errored | units | instance | elapsed s | result |
|---|---|---|---:|---:|---:|---|---:|---|
| `delay` | row-16 delay floors | klt-sim-ef7f97874504 | 135 | 0 | 135 | m6i.4xlarge | 38 | pass; 1 earlier launches refused or failed (batch_no_capacity) |
| `sl3p5_0` | 3.5 MHz anchors | klt-sim-410fc4a5579e | 535 | 9 | 544 | m6i.4xlarge | 790 | units errored; 1 earlier launches refused or failed (fleet launch error) |
| `sl3p5_1` | 3.5 MHz anchors | klt-sim-bd568f27e9eb | 532 | 4 | 536 | m6i.4xlarge | 784 | units errored |
| `sl24_0` | 24.4 MHz anchors | klt-sim-36660b50e154 | 269 | 3 | 272 | m6i.4xlarge | 1903 | units errored; 2 earlier launches refused or failed (batch_no_capacity, fleet launch error) |
| `sl24_1` | 24.4 MHz anchors | klt-sim-2b8ce004662b | 270 | 2 | 272 | m6i.4xlarge | 1887 | units errored; 3 earlier launches refused or failed (batch_no_capacity, batch_no_capacity, fleet launch error) |
| `sl24_2` | 24.4 MHz anchors | klt-sim-b6ab4b9a9ebf | 272 | 0 | 272 | m6i.4xlarge | 1941 | pass |
| `sl24_3` | 24.4 MHz anchors | klt-sim-b8960b03d6e3 | 259 | 5 | 264 | c7i.4xlarge | 1305 | units errored |
| `sl50_0` | 50 MHz anchors | klt-sim-47f8a57ad64b | 184 | 0 | 184 | m6i.4xlarge | 1931 | pass; 1 earlier launches refused or failed (fleet launch error) |
| `sl50_1` | 50 MHz anchors | klt-sim-3bf9a552c05a | 184 | 0 | 184 | c7i.4xlarge | 1352 | pass; 4 earlier launches refused or failed (fleet launch error, batch_launch_credentials, batch_no_capacity, batch_no_capacity) |
| `sl50_2` | 50 MHz anchors | klt-sim-dbdcfc71b022 | 184 | 0 | 184 | m6i.4xlarge | 1905 | pass; 3 earlier launches refused or failed (fleet launch error, fleet launch error, fleet launch error) |
| `sl50_3` | 50 MHz anchors | klt-sim-6bc0ea973900 | 176 | 0 | 176 | m6i.4xlarge | 1847 | pass; 1 earlier launches refused or failed (batch_no_capacity) |
| `sl50_4` | 50 MHz anchors | klt-sim-384e78c49e1c | 174 | 2 | 176 | m6i.4xlarge | 1807 | units errored; 4 earlier launches refused or failed (fleet launch error, batch_launch_credentials, batch_no_capacity, batch_no_capacity) |
| `sl50_5` | 50 MHz anchors | klt-sim-777d0c07e899 | 175 | 1 | 176 | c7i.4xlarge | 1368 | units errored |
| `rf3p5` | 3.5 MHz refinement | klt-sim-9e288ea68423 | 534 | 6 | 540 | m6i.4xlarge | 808 | units errored |
| `rf24_0` | 24.4 MHz refinement | klt-sim-26f6bb82d41b | 269 | 3 | 272 | m6i.4xlarge | 1872 | units errored; 1 earlier launches refused or failed (batch_no_capacity) |
| `rf24_1` | 24.4 MHz refinement (67 corners) | klt-sim-0e903a9f75be | 264 | 4 | 268 | m6i.4xlarge | 1893 (instance wall clock) | units errored; launched 04:04 UTC after four refused or failed launches; finished after this record's reduction. Not reduced. |
| `rf50_0` | 50 MHz refinement | klt-sim-bed4eb7c46f9 | 135 | 1 | 136 | m6i.4xlarge | 1427 | units errored; 1 earlier launches refused or failed (batch_no_capacity) |
| `rf50_1` | 50 MHz refinement | klt-sim-7d79518bc037 | 135 | 1 | 136 | m6i.4xlarge | 1451 | units errored |
| `rf50_2` | 50 MHz refinement | klt-sim-9f4c6ff374ad | 135 | 1 | 136 | m6i.4xlarge | 1452 | units errored; 1 earlier launches refused or failed (batch_no_capacity) |
| `rf50_3` | 50 MHz refinement | klt-sim-5ba7479a9d7a | 132 | 0 | 132 | m6i.4xlarge | 1397 | pass |
| `retry` | `trtol=1` retry of 22 errored anchor units | klt-sim-86969e4deebf | 21 | 1 | 22 | m6i.4xlarge | 248 | units errored |
- **Failed submissions — not evidence**: batch_no_capacity: 16 launch attempts; fleet launch error: 9 launch attempts; batch_launch_credentials: 2 launch attempts. These launch attempts produced no unit output. `batch_no_capacity` is the fleet's shared vCPU budget (`BATCH_MAX_VCPU=224`) while 6-10 of this record's own jobs held 16 vCPU each; the launch errors and the credential error are transient S3/AWS read failures of `batch-fleet-provision.sh` (cannot read `job.json`/`status.json`, `describe-instances` throttling, one subnet resolution failure), all on the burst of 13 submissions sent within 20 s and on later re-entries. Each refused launch has its own job id in the client log; none ran a unit.
- **Convergence and unit accounting.** The primary anchor jobs failed 26 units
  (13 at 3.5, 10 at 24.4 and three at 50 MHz). The `trtol=1` retry
  `klt-sim-86969e4deebf` recovered 21 of 22. The charged
  `mos_ff_res_bcs_cap_bcs_m40_3p3V_24p4M_c_t0007787` failed both attempts.
  Four primary failures in two shards were absent from that retry:

  | Primary shard | Unit ID |
  |---|---|
  | `sl24_1` | `mos_fs_res_bcs_cap_bcs_27_3p3V_24p4M_c_t0014754` |
  | `sl24_1` | `mos_fs_res_bcs_cap_bcs_27_3p3V_24p4M_d_t0010656` |
  | `sl50_4` | `mos_sf_res_bcs_cap_bcs_m40_3V_50M_c_t0007200` |
  | `sl50_4` | `mos_ss_res_wcs_cap_wcs_27_3V_50M_c_t0007200` |

  Twelve primary refinement units also aborted (6 / 3 / 3 by increasing
  frequency). Thus the raw tables contain 17 failed units × 2 signs = 34
  aborted copies. Filtering `unit_status=aborted` lists every unit. An earlier
  run note mentions a later `retry2` submission. The fleet's launch records
  for this builder sweep (2026-12-20, 02:00-06:00 UTC) hold no `retry2` job:
  their only SG13G2 job outside the earlier ledger is `rf24_1`, and the other
  five unlisted jobs are in the SG13CMOS5L ledger. So no `retry2` instance was
  launched in that window. Among 9,150 completed copies, one 50 MHz
  discharged copy at `mos_ff/res_typ/cap_typ/−40 °C/3.3 V` was drifting.
  Regrading all windows with the corrected exponential limit gives maximum
  absolute corrections of 50.3, 186.8 and 88.2 mV at 3.5, 24.4 and 50 MHz.
  All 9,149 settled flags and the one drifting flag reproduce.

## Result

### 1. Row-16 delay floors at 135 PVT/supply combinations (`corners/fullpvt_delay.csv`)

| Supply | combinations | `t_bare` (ns) | `t_loaded` (ns) | below 2.5 ns |
|---|---:|---|---|---:|
| 3.0 V | 45 | 3.125–6.981 | 3.167–7.067 | 0 |
| 3.3 V | 45 | 2.830–6.418 | 2.867–6.496 | 0 |
| 3.6 V | 45 | 2.603–5.988 | 2.636–6.059 | 0 |
| all | 135 | 2.603–6.981 | 2.636–7.067 | 0 |

All 135 units completed. The ERR pulse the loaded chain sees is 14.1–14.3 ns wide at every
combination, so `t_loaded` is a settled reading; it exceeds `t_bare` by 33–86 ps (the `XNW`
load). The floor's binding quantity is the bare chain at the fast corner: its margin over 2.5 ns
is 1.041× (`mos_ff/res_bcs/cap_bcs/−40 °C/3.6 V`, `t_bare` 2.603 ns, `t_loaded` 2.636 ns, the
lowest loaded delay of the grid). The highest loaded delay is 7.067 ns at
`mos_ss/res_wcs/cap_wcs/125 °C/3.0 V` (2.68× the minimum). Both readings agree with
RECORD-003's characterization (`corners/trip_model_50mhz.csv`, interpolated at 37 µm) to
within 1 ps on all 135 shared corners, which also confirms that the delay does not depend on
`f_ref`: the same unit serves the three frequency rows.

### 2. 50 MHz (`corners/fullpvt_trips_50mhz.csv`, 135 corners × 2 signs)

Anchors: 1080 decks; refinement: 540 decks (two anchors 1 % of `T_ref` either side of
RECORD-003's predicted trip), all four shards complete; `tstop` 14.9–44.2 µs. Units: 3230 copies
completed, 10 aborted, 1 drifting; no TOG.

| Rows (corner × sign) | verdict pass / miss / unresolved | assertion | release | hysteresis ok / fail / unresolved | reach inside `T_ref/2` | steady |
|---|---|---|---|---|---|---|
| all 270 | 21 / 143 / 106 | 124 / 131 / 15 | 156 / 100 / 14 | 72 / 12 / 185 (1 NA) | 223 (47 NA) | 270 |
| 3.0 V (90) | 2 / 59 / 29 | 28 / 55 / 7 | 46 / 42 / 2 | | | |
| 3.3 V (90) | 6 / 44 / 40 | 42 / 42 / 6 | 54 / 32 / 4 | | | |
| 3.6 V (90) | 13 / 40 / 37 | 54 / 34 / 2 | 56 / 26 / 8 | | | |

At 50 MHz 124 rows across 62 distinct corners have both trips in band. Among
the positive-sign ladders, 85 valid assertion and 30 valid release brackets
are at most 2 % of the period wide (using the published fractional edges).
At `mos_sf/res_typ/cap_typ/27 °C/3.0 V` the positive discharged ladder
contains an OUT at 5.0 ns followed by an IN at 5.4 ns. Its assertion edges
are unassigned. The charged release at (3.8, 7.018] ns independently passes.

The 21 passing rows are `mos_ff/res_typ/cap_typ/27 °C` at 3.0, 3.3 and 3.6 V;
`mos_ff/res_bcs/cap_bcs/−40 °C/3.6 V`; `mos_sf/res_typ/cap_typ/27 °C` at 3.3 and 3.6 V;
`mos_sf/res_bcs/cap_bcs/27 °C/3.6 V`; `mos_tt/res_typ/cap_typ/−40 °C` at 3.3 and 3.6 V;
`mos_tt/res_bcs/cap_bcs/27 °C/3.6 V`; `mos_tt/res_wcs/cap_wcs/27 °C/3.6 V` — eleven corner/supply
combinations, seven of them at 3.6 V, none at 125 °C or `mos_ss`. The smallest separation lower bound among
them is 0.788 ns (`mos_ff/res_bcs/cap_bcs/−40 °C/3.6 V`, floor 0.659 ns from 0.25 × 2.63582 ns loaded delay, above the 0.55 ns period term). The 12 hysteresis misses occur on
both signs at six −40 °C `res_wcs/cap_wcs` corners: `mos_ff` at 3.3 and 3.6 V,
`mos_sf` at 3.0 V and `mos_ss` at all three supplies. At each, even the
upper bound `d_hi − a_lo` is below the separation floor. Of the 47 unknown
reach rows, 30 have finite brackets crossing 10 ns, 16 have an open upper
edge and one has the inconsistent assertion ladder described above.

### 3. 24.4 MHz (`corners/fullpvt_trips_24p4mhz.csv`)

Anchors: 1080 decks, all four shards complete; refinement: 540 decks scheduled, one of two
shards complete (68 of 135 corners) when this record was reduced — the other shard's job
(`rf24_1`) launched at 04:04 UTC and finished later; `tstop` 18.6–55.3 µs. Units: 2692 copies completed, 12
aborted; no TOG, none drifting.

| Rows (corner × sign) | verdict pass / miss / unresolved | assertion | release | hysteresis ok / fail / unresolved | reach inside `T_ref/2` | steady |
|---|---|---|---|---|---|---|
| all 270 | 51 / 70 / 149 | 206 / 18 / 46 | 159 / 70 / 41 | 121 / 0 / 149 | 258 (12 NA) | 270 |
| 3.0 V (90) | 21 / 22 / 47 | 78 / 2 / 10 | 55 / 22 / 13 | | | |
| 3.3 V (90) | 18 / 22 / 50 | 68 / 4 / 18 | 52 / 22 / 16 | | | |
| 3.6 V (90) | 12 / 26 / 52 | 60 / 12 / 18 | 52 / 26 / 12 | | | |

The 18 assertion misses lie below 11 %. Of the 70 release misses, 48 lie below
18 % and 22 above 37 %. At `mos_fs/res_bcs/cap_bcs/125 °C/3.0 V`, the last
charged IN and first discharged OUT establish a 5.738 ns minimum separation
against a 1.346 ns floor. This proves hysteresis while release is open above
the tested grid. Twelve rows give that one-sided hysteresis pass. The smallest
passing lower bound is 1.205 ns (`mos_sf/res_wcs/cap_wcs/27 °C/3.0 V`).

At the shared nominal 24.4 MHz corner, RECORD-002's reference-leading
assertion/release samples were 22.1 % and 33.1 % of the period. The present
positive brackets are (12, 24] % and (19, 36] %. Both pass their respective
bands. Their overlap leaves hysteresis unresolved. The new detector's
observed rail stays steady here.

### 4. 3.5 MHz and the range-end regression (`corners/fullpvt_trips_3p5mhz.csv`)

Anchors: 1080 decks, both shards complete; refinement: 540 decks, complete; `tstop`
22.9–66.9 µs (6 RC). Units: 3228 copies completed, 12 aborted (six refinement decks at the
corners named under Convergence); no TOG, none drifting.

| Rows (corner × sign) | verdict pass / miss / unresolved | assertion | release | hysteresis ok / fail / unresolved | reach inside `T_ref/2` | steady |
|---|---|---|---|---|---|---|
| all 270 | 8 / 246 / 16 | 12 / 246 / 12 | 72 / 178 / 20 | 178 / 0 / 92 | 270 | 270 |
| 3.0 V (90) | 4 / 78 / 8 | 8 / 78 / 4 | 30 / 52 / 8 | | | |
| 3.3 V (90) | 4 / 82 / 4 | 4 / 82 / 4 | 22 / 60 / 8 | | | |
| 3.6 V (90) | 0 / 86 / 4 | 0 / 86 / 4 | 20 / 66 / 4 | | | |

Positive-sign brackets from the anchors alone: assertion (0, 0.10] 121, (0.10, 0.12] 9,
(0.12, 0.24] 5; release (0, 0.17] 86, (0.17, 0.19] 13, (0.19, 0.36] 36. With the refinement
132 assertion and 65 release brackets are ≤ 2 % of `T_ref` wide (5.7 ns); assertion lower
edges run from 5.26 ns (1.8 % of `T_ref`) and release upper edges to 102.9 ns (36 %).
The eight passing rows represent both signs at four 125 °C `res_bcs/cap_bcs`
corners: `mos_tt` at 3.0 and 3.3 V, `mos_sf` at 3.0 V and `mos_ss` at 3.3 V.

**Range-end regression.** Against RECORD-002's #82 sizing at the five corners both records
share (`corners/ladder_resized_rerun236.csv`, reference-leading, one start each, 3.3 V):

| corner (`mos_tt`, 3.3 V, 3.5 MHz) | #82 sizing: `a`, `d` (% of `T_ref`), hysteresis, flag | #302 sizing (this record): `a`, `d` brackets, verdict |
|---|---|---|
| `res_typ/cap_typ/27 °C` | 10.5, 21.1; 500 % of window; steady | `a` ≤ 10.0 (miss), `d` ≤ 17.0 (miss) |
| `res_typ/cap_typ/−40 °C` | 7.4, 14.8; 400 %; steady | `a` ≤ 10.0, `d` ≤ 17.0 (miss) |
| `res_typ/cap_typ/125 °C` | 20.2, 35.3; 600 %; steady | `a` ≤ 10.0 (miss), `d` (19, 36] (pass) |
| `res_typ/cap_typ/27 °C`, `mos_ss` | 12.6, 25.2; 500 %; steady | `a` ≤ 10.0, `d` ≤ 17.0 (miss) |
| `res_typ/cap_typ/27 °C`, `mos_ff` | 10.9, 18.1; 400 %; steady | `a` ≤ 10.0, `d` ≤ 17.0 (miss) |

The present assertion lies below the band at all five shared corners. At
nominal it lies in (12.51, 18.23] ns and release in (0, 38.37] ns. RECORD-002
reported a steady flag at the shared corners. The present grid had zero TOG
among its 3,228 completed copies at 3.5 MHz.

### 5. Sign symmetry, chatter and what the brackets resolve

**Signs.** Both signs were driven at every anchor. The settled VWIN averages of the
positive and negative copies of one deck differ by a median of 0.67 mV (50 MHz), 0.54 mV
(24.4 MHz) and 0.06 mV (3.5 MHz), with 90th percentiles of 17, 9 and 0.7 mV and maxima of 89,
144 and 25 mV. The asymmetry is the XOR's: its `n1 = NAND(A,B)` node is loaded differently from
the `n2`/`n3` paths, so swapping which input leads moves `ERR`'s edges by tens of ps; it is
largest at 24.4 MHz on charged copies near release (`mos_ss/res_wcs/cap_wcs/27 °C/3.0 V`,
7.79 ns: 144 mV). The overall verdict differs between signs at three points.
At 50 MHz, `mos_sf/res_typ/cap_typ/27 °C/3.0 V` misses on negative assertion
and is unresolved on positive assertion. At `mos_tt/res_wcs/cap_wcs/27 °C/3.6 V`,
negative passes while positive hysteresis is unresolved. The same latter
distinction occurs at `mos_ss/res_wcs/cap_wcs/27 °C/3.0 V` at 24.4 MHz.
Two additional corners differ on individual criteria: 24.4 MHz
`mos_fs/res_typ/cap_typ/−40 °C/3.0 V` (release), and 50 MHz
`mos_sf/res_wcs/cap_wcs/125 °C/3.6 V` (hysteresis and reach).
**Chatter.** No completed copy left its rail inside the final two periods.
Of the 9,150 completed copies, 9,149 also met the VWIN settling criterion.
**Hysteresis.** The separation lower bound clears the floor in 72 rows at
50 MHz (minimum 0.788 ns), 121 at 24.4 MHz (1.205 ns) and 178 at 3.5 MHz
(8.03 ns). Twelve 50 MHz rows have an upper bound below the floor.

### 6. Coverage and gaps

- **PVT/supply**: all 135 scheduled combinations have result rows at each frequency; the gaps
  are the aborted units named under Convergence (34 copies) and the anchors' resolution. The
  consumer's grid pairs resistor and MIM corners by name; the independent combinations
  (`res_wcs` with `cap_typ`, `res_typ` with `cap_wcs`, and the other four) are **not** in the
  requested 135 and were not run. RECORD-003's own ladder corner
  `mos_tt/res_wcs/cap_typ/−40 °C/3.3 V` is one of them and has no row here.
- **Frequency**: three points (3.5, 24.4, 50 MHz). Nothing between them is characterized;
  DR-015 Decision 3's "interior reference frequencies" remain open.
- **Bracket resolution**: band-edge anchors ±1 % of `T_ref` plus two model-guided anchors ±1 %.
  A trip outside the model's ±1 % window stays bracketed at the anchor spacing (12–14 % of
  `T_ref`); a trip beyond the outer anchor is a definite band miss with no upper edge and an
  ungraded reach. At 24.4 MHz one of the two refinement shards (67 corners) had not run when
  this record was reduced.
- **Stimulus**: ideal 100 ps PFD-style pulses with a 0.5 ns reset; the real `pfd.spice` output
  stages, the feedback path's delay and the consumer's PFD-to-detector path are not in the
  loop. Negative phase error was driven by swapping the leading input; the PFD's own UP/DN
  path asymmetry is not modelled beyond the detector's XOR.
- **Not run on this flavor**: Monte Carlo and the paired static-offset margin (R-2),
  post-layout, and the SG13CMOS5L cell at 50 MHz (RECORD-012).

## What this record does not bound

- The exact trip in ns at the corners whose brackets stay anchor-spaced.
- Hysteresis remains undecided on 149 rows at 24.4 MHz, 186 at 50 MHz
  (including the inconsistent ladder), and 92 at 3.5 MHz.
- Reach remains undecided on 47 rows at 50 MHz and 12 at 24.4 MHz.
- The 34 aborted copies, and the second 24.4 MHz refinement shard
  (`klt-sim-0e903a9f75be`, finished but not reduced; its report is
  `corners/rf24_1_report_unreduced.json.gz`).
- Anything in "Coverage and gaps".

## Consumers

`spec/target-spec.md` row 16's evidence column links this record; the row's
numeric limits and ratification status are unchanged. DR-015 Decisions 2 and
3 stay deferred: the measured verdicts here are the #303 evidence they wait
on, and the misses are not relaxed. The #302 sizing keeps its 50 MHz result
(RECORD-003) and now has a measured range-end cost.
