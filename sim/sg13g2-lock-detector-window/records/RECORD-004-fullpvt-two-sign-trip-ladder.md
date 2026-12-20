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
and the unresolved remainder is limited by bracket resolution, not by near-passes. Verdicts
over the 270 corner × sign rows per frequency (pass / miss / unresolved): **50 MHz 21 / 143 /
106, 24.4 MHz 51 / 70 / 149, 3.5 MHz 8 / 246 / 16**. At 50 MHz both trips lie inside their
bands at 124 rows (11 of 135 corner/supply combinations, seven at 3.6 V): 21 also clear
hysteresis and reach, 8 fail hysteresis
outright (`d_hi − a_lo` under the floor), and 95 have a hysteresis the brackets cannot resolve.
131 rows assert above the 25 % ceiling or below the 11 % floor and 100 release outside 18–37 %.
At 3.5 MHz the #302 sizing asserts below 10 % of `T_ref` at 121 corners and releases below 17 %
at 86, where RECORD-002's #82 sizing asserted at 7.4–20.2 % and released at 14.8–35.3 % at the
shared corners: the 50 MHz re-size moved the slow range end further below the band's floors. The
flag never left its rail inside an observation window at any of 9,149 settled copies, both signs
grade alike at every corner but four, and the 2.5 ns delay floor holds at all 135 combinations.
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
- **PDK revision**: PDK ihp-sg13g2 revision
  `5cccb161f7492697cfa52eb14dc03beb00bdca9e` (upstream v0.3.0, the
  `sim/README.md` pin), resolved on the fleet image through `$PDK_ROOT` as in
  RECORD-003, with the same limit: the dispatch host's seven model/OSDI files
  hash to RECORD-003's values (`cornerMOShv.lib` `5a1f862d…`,
  `cornerRES.lib` `2c185021…`, `cornerCAP.lib` `4fc4a0f1…`, `psp103.osdi`
  `2e4299c4…`, `psp103_nqs.osdi` `839b1644…`, `mosvar.osdi` `25e64a37…`,
  `r3_cmc.osdi` `4fead17b…`); the fleet-side bytes were not re-read for these
  jobs. Model cards: `cornerMOShv.lib`, `cornerRES.lib`, `cornerCAP.lib`,
  OSDI `psp103`/`psp103_nqs`/`mosvar`/`r3_cmc` through the declared
  `.spiceinit` input.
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
     0.3 VDD) and VWIN extrapolated to rest (`v₂ + (v₂ − v₁)·q²/(1 − q)`,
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
     unresolved, *pass* only when every criterion passes.
- **Reproduction**. Run from `sim/sg13g2-lock-detector-window` with
  `PDK_ROOT` set; the work directories hold `meta.json` beside `request/`
  and `out/` (collect primary unit outputs in `out/<unit>/` and retries in
  `retry/out/<unit>/`).
  ```sh
  B=testbench/run_tb303.py; N=../../design/netlist/lock_detector.spice
  python3 $B delay-build W/delay $N consumer135
  klt sim W/delay/request/request.json --backend batch --wait-for-capacity 600 -o W/delay/out --format json
  python3 $B delay-reduce W/delay corners/fullpvt_delay.csv --compare corners/trip_model_50mhz.csv
  for pair in 3p5:3.5e6:6:2 24p4:24.4e6:5:4 50:50e6:4:6; do IFS=: read l f n s <<< "$pair"
    for i in $(seq 0 $((s-1))); do python3 $B signl-build W/sl_${l}_$i $f $N --grid consumer135 --rc 700,45 --settle-rc $n --shard $i/$s
      klt sim W/sl_${l}_$i/request/request.json --backend batch --wait-for-capacity 600 -o W/sl_${l}_$i/out --format json; done
    python3 $B signl-retry-build W/retry_$l W/sl_${l}_*; klt sim W/retry_$l/request/request.json --backend batch --wait-for-capacity 600 -o W/retry_$l/out --format json
    python3 $B signl-retry-collect W/retry_$l
    python3 $B signl-reduce corners/fullpvt_ladder_raw_${l}mhz.csv corners/fullpvt_trips_${l}mhz.csv W/sl_${l}_* --delay corners/fullpvt_delay.csv
  done
  python3 testbench/summarize303.py
  ```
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
| `rf24_1` | pending | | | | | | 4 refused or failed launches before it |
| `rf50_0` | 50 MHz refinement | klt-sim-bed4eb7c46f9 | 135 | 1 | 136 | m6i.4xlarge | 1427 | units errored; 1 earlier launches refused or failed (batch_no_capacity) |
| `rf50_1` | 50 MHz refinement | klt-sim-7d79518bc037 | 135 | 1 | 136 | m6i.4xlarge | 1451 | units errored |
| `rf50_2` | 50 MHz refinement | klt-sim-9f4c6ff374ad | 135 | 1 | 136 | m6i.4xlarge | 1452 | units errored; 1 earlier launches refused or failed (batch_no_capacity) |
| `rf50_3` | 50 MHz refinement | klt-sim-5ba7479a9d7a | 132 | 0 | 132 | m6i.4xlarge | 1397 | pass |
| `retry` | `trtol=1` retry of every errored anchor/refinement unit | klt-sim-86969e4deebf | 21 | 1 | 22 | m6i.4xlarge | 248 | units errored |
- **Failed submissions — not evidence**: batch_no_capacity: 16 launch attempts; fleet launch error: 9 launch attempts; batch_launch_credentials: 2 launch attempts. Every refusal was resubmitted and produced no unit output. `batch_no_capacity` is the fleet's shared vCPU budget (`BATCH_MAX_VCPU=224`) while 6-10 of this record's own jobs held 16 vCPU each; the launch errors and the credential error are transient S3/AWS read failures of `batch-fleet-provision.sh` (cannot read `job.json`/`status.json`, `describe-instances` throttling, one subnet resolution failure), all on the burst of 13 submissions sent within 20 s and on later re-entries. Each refused launch has its own job id in the client log; none ran a unit.
- **Convergence**: 34 copies aborted at the solver ("timestep too small", on the XOR/NAND internal nodes of the
skewed `mos_sf`/`mos_fs` and −40 °C corners): 3.5 MHz 12 at `mos_ff_res_bcs_cap_bcs_m40_3V`,
`mos_ff_res_wcs_cap_wcs_m40_3V`, `mos_fs_res_bcs_cap_bcs_m40_3p6V`, `mos_sf_res_bcs_cap_bcs_125_3p6V`,
`mos_sf_res_typ_cap_typ_27_3p6V`, `mos_sf_res_wcs_cap_wcs_m40_3p6V` (all refinement units); 24.4 MHz
12 at `mos_ff_res_bcs_cap_bcs_m40_3p3V`, `mos_ff_res_typ_cap_typ_m40_3p6V`,
`mos_fs_res_bcs_cap_bcs_27_3p3V`, `mos_fs_res_bcs_cap_bcs_m40_3p6V`, `mos_fs_res_typ_cap_typ_m40_3p3V`;
50 MHz 10 at `mos_ff_res_bcs_cap_bcs_125_3p3V`, `mos_sf_res_bcs_cap_bcs_m40_3V`,
`mos_sf_res_wcs_cap_wcs_125_3p3V`, `mos_ss_res_wcs_cap_wcs_27_3V`, `mos_tt_res_typ_cap_typ_m40_3V`.
A `trtol=1` retry of every errored anchor-grid unit (`retry`) recovered 21 of 22; the one that
still fails is the 7.79 ns release anchor of `mos_ff/res_bcs/cap_bcs/−40 °C/3.3 V` at 24.4 MHz
("timestep too small" at 9.9 µs on `xpb.xxor.n2`, with and without `trtol=1`). The refinement
pass's errored units were submitted as `retry2` after this record was reduced; their rows stand as
aborted. One copy (`mos_ff/res_typ/cap_typ/−40 °C/3.3 V`, 50 MHz, 3.43 ns discharged) was still
drifting toward `V_TH+` at the end of its run and grades nothing. Every other completed copy
settled by the rule of Method 3: the largest extrapolated correction to the final-window VWIN
average is 45 mV at 3.5 MHz, 185 mV at 24.4 MHz and 87 mV at 50 MHz, and in every case the
extrapolated value stays on the rail's side of the trip. A slow creep of VWIN toward VDD at
125 °C (about 0.4 mV per two periods with the pull-down idle) is what that correction expresses
at the slow corners; the flag there is IN with `LOCK` under 10 µV.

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
`mos_ss/res_wcs/cap_wcs/125 °C/3.0 V` (2.83× the minimum). Both readings agree with
RECORD-003's characterization (`corners/trip_model_50mhz.csv`, interpolated at 37 µm) to
within 1 ps on all 135 shared corners, which also confirms that the delay does not depend on
`f_ref`: the same unit serves the three frequency rows.

### 2. 50 MHz (`corners/fullpvt_trips_50mhz.csv`, 135 corners × 2 signs)

Anchors: 1080 decks; refinement: 540 decks (two anchors 1 % of `T_ref` either side of
RECORD-003's predicted trip), all four shards complete; `tstop` 14.9–44.2 µs. Units: 3230 copies
completed, 10 aborted, 1 drifting; no TOG.

| Rows (corner × sign) | verdict pass / miss / unresolved | assertion | release | hysteresis ok / fail / unresolved | reach inside `T_ref/2` | steady |
|---|---|---|---|---|---|---|
| all 270 | 21 / 143 / 106 | 124 / 131 / 15 | 155 / 100 / 15 | 72 / 12 / 170 (16 NA) | 224 (46 NA) | 270 |
| 3.0 V (90) | 2 / 59 / 29 | 28 / 55 / 7 | 45 / 42 / 3 | | | |
| 3.3 V (90) | 6 / 44 / 40 | 42 / 42 / 6 | 54 / 32 / 4 | | | |
| 3.6 V (90) | 13 / 40 / 37 | 54 / 34 / 2 | 56 / 26 / 8 | | | |

Positive-sign brackets as fractions of `T_ref` from the anchors alone: assertion (0.12, 0.24]
61, (0.24, 0.26] 10, (0.26, ∞) 64; release (0.19, 0.36] 77, (0.36, 0.38] 7, (0.38, ∞) 50. With
the refinement, 86 assertion and 30 release brackets are ≤ 2 % of `T_ref` wide (median 0.40 and
1.66 ns); the rest stay anchor-spaced because the measured trip fell outside the model-predicted
±1 % window (model inside the measured bracket: assertion 72, release 20 of 135 — the
first-order model over-predicts release by about 1 % of `T_ref`, the refinement's
half-width, at most corners and by up to 5 % at the hot slow ones).

The 21 passing rows are `mos_ff/res_typ/cap_typ/27 °C` at 3.0, 3.3 and 3.6 V;
`mos_ff/res_bcs/cap_bcs/−40 °C/3.6 V`; `mos_sf/res_typ/cap_typ/27 °C` at 3.3 and 3.6 V;
`mos_sf/res_bcs/cap_bcs/27 °C/3.6 V`; `mos_tt/res_typ/cap_typ/−40 °C` at 3.3 and 3.6 V;
`mos_tt/res_bcs/cap_bcs/27 °C/3.6 V`; `mos_tt/res_wcs/cap_wcs/27 °C/3.6 V` — eleven corner/supply
combinations, seven of them at 3.6 V, none at 125 °C or `mos_ss`. The smallest separation lower bound among
them is 0.788 ns (`mos_ff/res_bcs/cap_bcs/−40 °C/3.6 V`, floor 0.55 ns). The 12 hysteresis fails
are `mos_ss/res_wcs/cap_wcs` at −40 °C and 27 °C, 3.0 and 3.3 V (`d_hi − a_lo` −2.19 to −1.40 ns):
the two trips coincide there within the brackets. Half a period is 10 ns: every bracketed trip
lies inside it; the 46 reach rows marked NA are band misses whose release was still IN at the
outermost anchor, so reach is unresolved there and not claimed.

### 3. 24.4 MHz (`corners/fullpvt_trips_24p4mhz.csv`)

Anchors: 1080 decks, all four shards complete; refinement: 540 decks scheduled, one of two
shards complete (68 of 135 corners) when this record was reduced — the other shard's job was
still queued on the fleet's vCPU budget; `tstop` 18.6–55.3 µs. Units: 2692 copies completed, 12
aborted; no TOG, none drifting.

| Rows (corner × sign) | verdict pass / miss / unresolved | assertion | release | hysteresis ok / fail / unresolved | reach inside `T_ref/2` | steady |
|---|---|---|---|---|---|---|
| all 270 | 51 / 70 / 149 | 206 / 18 / 46 | 159 / 70 / 41 | 109 / 0 / 149 (12 NA) | 258 (12 NA) | 270 |
| 3.0 V (90) | 21 / 22 / 47 | 78 / 2 / 10 | 55 / 22 / 13 | | | |
| 3.3 V (90) | 18 / 22 / 50 | 68 / 4 / 18 | 52 / 22 / 16 | | | |
| 3.6 V (90) | 12 / 26 / 52 | 60 / 12 / 18 | 52 / 26 / 12 | | | |

Positive-sign brackets from the anchors alone: assertion (0, 0.10] 8, (0.10, 0.12] 25,
(0.12, 0.24] 100, (0.24, 0.26] 2; release (0, 0.17] 24, (0.17, 0.19] 16, (0.19, 0.36] 78,
(0.19, 0.38] 1, (0.36, 0.38] 5, (0.38, ∞) 11. Half a period is 20.5 ns. The assertion band is
met at 206 rows; the misses split between fast corners asserting under 11 % (`mos_ff`/`mos_fs`,
125 °C, 3.0 V: e.g. `mos_ff/res_bcs/cap_bcs/125 °C/3.0 V` ≤ 4.10 ns) and a few `mos_ss` corners
above 25 %. Release misses are 70: eleven corners release above 0.38 `T_ref` (RECORD-003
predicted 20.7–21.9 ns at `mos_ss/res_bcs/125 °C/3.0 V`; here that corner's release bracket is
(0.38 `T_ref`, ∞), a definite miss) and the rest below 0.17 `T_ref`. The smallest resolved
separation lower bound is 1.205 ns (`mos_sf/res_wcs/cap_wcs/27 °C/3.0 V`). The aborted units
(12 copies at the five corners named under Convergence) were retried with `trtol=1`; the
`mos_ff/res_bcs/cap_bcs/−40 °C/3.3 V` release anchor fails in both tiers.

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
The eight passing rows are `mos_tt/res_bcs/cap_bcs/125 °C` and `mos_sf/res_bcs/cap_bcs/125 °C`
at 3.0 and 3.3 V and `mos_ss/res_bcs/cap_bcs/125 °C/3.3 V` with their other sign — four corners,
all at 125 °C with `res_bcs`, the only corners whose trips reach into the band at this
frequency. RECORD-003's first-order model over-predicts release here: it lies inside the
measured bracket for 126 assertions but only 52 releases, by 1–2 % of `T_ref` (3–6 ns).

**Range-end regression.** Against RECORD-002's #82 sizing at the five corners both records
share (`corners/ladder_resized_rerun236.csv`, reference-leading, one start each, 3.3 V):

| corner (`mos_tt`, 3.3 V, 3.5 MHz) | #82 sizing: `a`, `d` (% of `T_ref`), hysteresis, flag | #302 sizing (this record): `a`, `d` brackets, verdict |
|---|---|---|
| `res_typ/cap_typ/27 °C` | 10.5, 21.1; 500 % of window; steady | `a` ≤ 10.0 (miss), `d` ≤ 17.0 (miss) |
| `res_typ/cap_typ/−40 °C` | 7.4, 14.8; 400 %; steady | `a` ≤ 10.0, `d` ≤ 17.0 (miss) |
| `res_typ/cap_typ/125 °C` | 20.2, 35.3; 600 %; steady | `a` ≤ 10.0 (miss), `d` (19, 36] (pass) |
| `res_typ/cap_typ/27 °C`, `mos_ss` | 12.6, 25.2; 500 %; steady | `a` ≤ 10.0, `d` ≤ 17.0 (miss) |
| `res_typ/cap_typ/27 °C`, `mos_ff` | 10.9, 18.1; 400 %; steady | `a` ≤ 10.0, `d` ≤ 17.0 (miss) |

Neither sizing meets the 11 % / 18 % floors at these corners; the #302 cell sits further below
them (its `XMPD` is weaker and its `XRPU` longer, so the integrator term per period is smaller),
and its hysteresis, still ≥ 25 % of the delay everywhere it could be bounded (smallest lower
bound 8.03 ns), no longer reaches the band. RECORD-003's own four-point 3.5 MHz ladders agree
with these brackets at all six shared corners (nominal: RECORD-003 read IN at 3.52 ns and OUT
from 25.6 ns on the discharged start, IN through 48.4 ns on the charged start; here `a` ≤ 28.57 ns
and `d` ∈ (48.4, 48.57] ns). RECORD-002's `steady` at 21/21 and `lo` in-window rail are
reproduced: 0 TOG in 3228 copies.

### 5. Sign symmetry, chatter and what the brackets resolve

**Signs.** Both signs were driven at every anchor. The settled VWIN averages of the
positive and negative copies of one deck differ by a median of 0.67 mV (50 MHz), 0.54 mV
(24.4 MHz) and 0.06 mV (3.5 MHz), with 90th percentiles of 17, 9 and 0.7 mV and maxima of 89,
144 and 25 mV. The asymmetry is the XOR's: its `n1 = NAND(A,B)` node is loaded differently from
the `n2`/`n3` paths, so swapping which input leads moves `ERR`'s edges by tens of ps; it is
largest at 24.4 MHz on charged copies near release (`mos_ss/res_wcs/cap_wcs/27 °C/3.0 V`,
7.79 ns: 144 mV). It changes a grade at four corners: `mos_sf/res_typ/cap_typ/27 °C/3.0 V` at
50 MHz (negative: release pass, overall miss on assertion; positive: both unresolved);
`mos_tt/res_wcs/cap_wcs/27 °C/3.6 V` at 50 MHz (negative passes, positive's hysteresis is
unresolved); `mos_ss/res_wcs/cap_wcs/27 °C/3.0 V` at 24.4 MHz (negative passes, positive's
hysteresis unresolved); `mos_fs/res_typ/cap_typ/−40 °C/3.0 V` at 24.4 MHz (positive's release
unresolved, negative's passes). No corner passes on one sign and misses on the other.
**Chatter.** No settled copy left its rail inside the final two periods: 0 TOG in 9,150 settled
copies. The refinement anchors sit 1 % of `T_ref` from the predicted trips, so this covers
near-trip points at the corners where the model was right (86 assertion and 30 release
brackets within 2 % of `T_ref` at 50 MHz).
**Hysteresis.** Resolved wherever both brackets are tight: lower bound `d_lo − a_hi` clears the
floor in 72 rows at 50 MHz (smallest 0.788 ns), 109 at 24.4 MHz (1.205 ns) and 178 at 3.5 MHz
(8.03 ns); it fails outright in 12 rows at 50 MHz, all `mos_ss/res_wcs/cap_wcs` at −40 °C and
27 °C, where the trips coincide within the brackets. Elsewhere it is unresolved by the
brackets, not failed.

### 6. Coverage and gaps

- **PVT/supply**: all 135 scheduled combinations have result rows at each frequency; the gaps
  are the aborted units named under Convergence (34 copies) and the anchors' resolution. The
  consumer's grid pairs resistor and MIM corners by name; the independent combinations
  (`res_wcs` with `cap_typ`, `res_typ` with `cap_wcs`, and the other six) are **not** in the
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
- Hysteresis where `d_lo − a_hi` is negative (149 rows at 24.4 MHz, 170 at 50 MHz, 92 at
  3.5 MHz).
- Reach for the releases still IN at the outermost anchor (46 rows at 50 MHz, 12 at 24.4 MHz).
- The 34 aborted copies, one 24.4 MHz unit in every solver tier, and the 24.4 MHz refinement
  shard that had not run.
- Anything in "Coverage and gaps".

## Consumers

`spec/target-spec.md` row 16's evidence column links this record; the row's
numeric limits and ratification status are unchanged. DR-015 Decisions 2 and
3 stay deferred: the measured verdicts here are the #303 evidence they wait
on, and the misses are not relaxed. The #302 sizing keeps its 50 MHz result
(RECORD-003) and now has a measured range-end cost.
