# RECORD-004: sustained PFD trajectories at the cold upper-edge corner

## Qualification result

DR-021 remains proposed. The 810-row SG13G2 grid contains 0 passes,
0 measured misses, 5 unresolved rows and 805 missing rows. Only the
predicted upper-edge corner has new drive-verified trajectories. The
other 134 corners account for 804 rows without a cycle-verified, sustained observation.
A measured cold-corner row also grades missing when neither endpoint of a trip is confirmed.

| MHz | Pass | Miss | Unresolved | Missing |
|---:|---:|---:|---:|---:|
| 3.5 | 0 | 0 | 2 | 268 |
| 24.4 | 0 | 0 | 2 | 268 |
| 50 | 0 | 0 | 1 | 269 |

Measured bounds at `mos_ff_res_wcs_cap_wcs_m40_3p6V` follow. An absent
endpoint is written as `NA`. The separation is the measured lower release
edge minus the measured upper assertion edge.

| MHz | Phase-error sign | Assertion bounds (periods) | Release bounds (periods) | Lower separation (ns) | Required (ns) |
|---:|---|---|---|---:|---:|
| 3.5 | neg | 0.17990 – 0.18990 | 0.29385 – 0.30385 | 29.7 | 7.857 |
| 3.5 | pos | 0.17990 – 0.18990 | 0.29385 – 0.30990 | 29.7 | 7.857 |
| 24.4 | neg | 0.16440 – NA | NA – 0.35500 | NA | 1.127 |
| 24.4 | pos | 0.16440 – NA | NA – 0.35500 | NA | 1.127 |
| 50 | neg | 0.16830 – 0.19830 | NA – NA | NA | 0.7949 |
| 50 | pos | NA – 0.19830 | NA – 0.35780 | NA | 0.7949 |

The smallest established lower bound on separation is 29.7 ns at
3.5 MHz with both signs. The required separation there is 7.857 ns.

The 18 requests contain 59 decks. The engine completed
38, reported errors on 20 and timed out on 1. Across 84 copy observations,
27 meet the drive and settling checks. They contain 21,513 checked cycles.
The most negative signed level among those cycles was -0.02821 of supply.
Of the 49 completed, drive-verified copies, 40 had comparable per-cycle
travel projections. Each stayed within its projection during the observed
continuation. No completed copy contradicted an earlier settled rail call
or switched twice between confirmed rails.

## Operating point

Runs on 2026-12-30 UTC used `mos_ff_res_wcs_cap_wcs_m40_3p6V`, the SG13G2
corner with the highest assertion and release current-balance estimates.
Its estimated release at 50 MHz is 44 ps below
the provisional 0.37-period ceiling. The PFD drives independent positive
and negative phase-error copies at fixed REF-to-FB displacement. A
discharged start tests inward assertion and a charged start tests outward
release. The active-low output reads IN on the low rail and OUT on the high
rail. [DR-021](../../../spec/decision-records/DR-021-lock-detector-current-ratio.md)
tracks the mechanism under #762 and #296.

## Measurements

[Checkpoints](../corners/sustained/checkpoints.csv) cover the driven portion
of each returned trace. [Observations](../corners/sustained/observations.csv)
give the resulting endpoint decision for each individual attempt and sign.
The [trip grid](../corners/sustained/trips.csv) has one row for every
frequency, PVT and sign. Its four width columns in ns and in fractions of
the period are displacements between the programmed REF and FB edges.
The lower edge is the largest settled displacement still IN. The upper
edge is the smallest settled displacement already OUT. Each edge uses a
completed, drive-verified PFD observation. A positive sign means REF
leads FB and a negative sign means FB leads REF. The prior verdict and
note columns retain RECORD-003's history, including its unchecked PFD points and the
ideal-pulse screens. Assertion must fall in 0.11–0.25 periods
and release in 0.18–0.37. Each bracket may span at most 0.01 period. Both
rising delays must be at least 2.5 ns. The required separation is
`max(0.25 × t_bare, 0.25 × t_loaded, 0.0275 × T_ref)`. The overall
verdict also requires a steady, reachable flag. A `steady` value of 1 requires clean rails at all
four measured edges. Two changes between confirmed LOCK rails at one fixed
width give `steady=0` and a measured miss. A single ambiguous late crossing
leaves steady unresolved. The row note identifies the width and start.

At 50 MHz, isolated PFDs driven at the 0.37000-period release ceiling
(7.400 ns) each received 1,003 consecutive correctly signed pulses.
Integrated signed duty ranged from 0.36987 to 0.37051 and the detector's
ERR duty from 0.37761 to 0.37833. Both outputs switched high. Across
their final checkpoints LOCK stayed between 3.59865 and 3.60266 V.
REF leading confirmed the OUT rail. With FB leading, the VWIN means
fell by 2.651 mV at boundary 601, then rose by 0.116 mV at boundary
1000 (20.000 µs). That reversal exceeds the 0.1 mV resolution and the
20.080 µs run is too short to confirm the 40 µs projection.

At 50 MHz and release width 0.35780, the shorter 20.080 µs attempt
ended with the REF-leading copy OUT and the FB-leading copy IN. The
32.080 µs repeat established an upper release bound of 7.156 ns for REF
leading. FB leading still held LOCK low with insufficient final VWIN
margin. The FB-leading release upper bound remains open. At assertion width
0.19830, both polarities received 3,603 correct pulses in 72.080 µs. Both
held LOCK high for 56.060 µs after the qualifying checkpoint, with
effective decay at most 6.59 µs on the observed rails.

At 50 MHz and assertion width 0.16830, the 32.080 µs runs supersede the
16.080 µs runs. FB leading confirms an IN lower bound. REF leading also
ended IN, but its VWIN mean fell about 0.14 mV between the 20.020 and
24.020 µs checkpoints, above the 0.1 mV drift resolution. The trace
ends before 40 µs of continuation. The shorter IN run cannot supply the
REF-leading lower bound after that longer observation. At release width
0.33780 both charged copies received 3,603 correct cycles and stayed IN
at the stop, with insufficient VWIN margin to establish a lower edge.

At 24.4 MHz both independent discharged copies at 0.16440 period
received 783 correct pulses and settled IN. The FB-leading checkpoint
ending at 12.090 µs includes a switch. Over its final four cycles LOCK
was between −0.788 and +0.189 mV, while the successive VWIN means rose
from 3.12496 to 3.14644 V. The uninterrupted IN rail continued another
20.041 µs. At 0.19440 discharged and 0.31780 charged, all four isolated
runs aborted, including the FB-leading charged run at 32.463 µs.

At 24.4 MHz the 24.139 µs runs at assertion width 0.21500 held both
outputs high. Their bounded final windows lacked confirming continuation.
In the 56.148 µs REF-leading repeat all 1,369 driven cycles had the
correct pulse. At exclusive cycle boundary 1275 (52.254 µs) the two
successive two-period VWIN means fell by 0.110 mV, away from the rising
threshold. They rose by 0.214 mV at boundary 1283 and by 0.229 mV at
1357. LOCK stayed high through both reversals. Each rise exceeds the
0.1 mV drift resolution, although the mean at the final checkpoint was
1.066 mV below the mean at 1275. FB leading also held OUT for 1,369
correct pulses, with a nondecaying segment. The upper assertion edge
remains open for both signs.

At 3.5 MHz and release width 0.30440, both copies reached the OUT rail
before a timestep failure in the detector's WIDE chain at 37.146 µs. The
129 returned driven cycles per sign had the intended pulse. This interrupted
attempt supplies no release edge.

At 3.5 MHz the 0.29385-period charged starts held LOCK low on both
signs, with 423 correct cycles and 72.857 µs after the bounded call.
At 0.30385 the FB-leading copy settled OUT on 283 correct cycles.
Its release bracket, like its assertion bracket, spans exactly 0.01000
period. The REF-leading copy aborted after 134 correct cycles, leaving
a wider release interval of 0.29385–0.30990 periods. Both overall rows
remain unresolved because additional near-trip widths lack a confirmed
settling margin or ended in a simulation error.

The cold-corner delay pair is 3.13903 ns bare and 3.17959 ns loaded.
It sets the 50 MHz separation minimum at 0.79490 ns. The period term
sets the 3.5 and 24.4 MHz minima at 7.85714 and 1.12705 ns respectively.

## Drive and settling checks

Both clocks start low. The first leading edge is at one period. From that
edge to the stop, the reducer splits the native ngspice mesh at each exact
period boundary and linearly interpolates an edge between solver samples.
It integrates ERR/VDD and the signed difference of the PFD outputs by the
trapezoidal rule. The signed signal is (UP − DN)/VDD for REF leading and
(DN − UP)/VDD for FB leading. Every complete driven cycle must contain one
rising half-supply crossing of that signed signal. Its minimum must stay
above −0.5, excluding an additional opposite-polarity pulse. Both
integrated duties must be within RECORD-003's 0.05-period drive tolerance of the requested
fraction. A failed cycle excludes the copy from both brackets. The
checkpoint extrema and pulse counts expose a cycle slip even if the PFD
subsequently recovers.

The reducer groups whole cycles into roughly 4 µs checkpoints. Cycle
indices include `first_cycle` and exclude `end_cycle`. A timeout without a
waveform has zero observed cycles and an unknown bad-drive count. At each
checkpoint it saves the last two consecutive two-period VWIN averages,
VWIN and LOCK extrema across the block, and LOCK extrema across its
final two and final four periods. The transition bands and delay-dependent separation come from
[DR-015](../../../spec/decision-records/DR-015-lock-detector-fref-50mhz-and-lock-polarity.md).
The 30% and 70% rail tests and the two settling tests come from
[RECORD-003](RECORD-003-settling-rule-50mhz-near.md).

The extended checkpoints contain hash-matched native waveforms reduced to
cycle histories for 32 decks, including all 37 completed copies that
pass the final-window test. In the 9 completed copies with only the
original block summaries, LOCK stayed on one rail in every block and the
final VWIN margin was insufficient. Their extrema establish the rail for
every cycle. A missing per-cycle VWIN series is marked `NA` and cannot
confirm drift or a travel projection. Interrupted runs supply no endpoint.

This record checks a settling prediction against the later part of the
same trace. The final block must satisfy the bounded rule and hold a rail.
For a native waveform the collector retains the mean VWIN and the rail of LOCK for each driven
cycle. Replay joins these sequences across checkpoint boundaries. A dwell
requires two consecutive whole cycles on one rail. Any later opposite
dwell contradicts an earlier settled checkpoint call, including a dwell
entirely inside a block. `rail_switches` counts changes between confirmed
dwells over the trajectory. A mixed cycle alone establishes neither rail.
A mixed final block stays unresolved unless repeated switching is established.
An uninterrupted final rail supports an endpoint under either check below.

- VWIN moves away from the threshold by more than the 0.1 mV drift
  resolution at an earlier checkpoint. Replay compares adjacent
  two-period averages at every subsequent cycle boundary, including
  windows spanning two blocks. Both these comparisons and the slower
  checkpoint-to-checkpoint changes must show no resolved drift back. If a
  transition occurs early in a block, both two-period VWIN averages must be on the final rail, as
  verified by the LOCK extrema over those four cycles. Every full block
  after that call must stay on the same rail.
- The bounded rule accepts an earlier checkpoint and the same rail holds
  for at least another 40 µs. The subsequent approach of the two-period
  means toward the flipping threshold must stay within the projected
  remaining travel from that call at every cycle boundary. A projection overshoot anywhere on that final
  rail disqualifies this test. Three equally spaced final means on the same rail
  give a local effective decay time `−Δt / log(ΔV₂ / ΔV₁)` when the
  successive changes have the same sign and shrink above the 0.1 mV
  resolution. This check requires a measured decay on the final rail and
  every such decay there to be at most 40 µs. A resolved same-direction
  change that stays constant or grows gives no finite decay bound.

The observation table also reports the bounded rule evaluated on the
last two cycles of a completed run. The maximum effective time is a
diagnostic over the observed clean rails. `confirmed_for_us` is the time
from the qualifying earlier checkpoint to the observed stop.
`excess_travel_v` gives the largest observed excess above the projected
remaining approach, clipped at zero, across the uninterrupted rails.
`NA` denotes a trajectory without comparable cycle evidence. An aborted
prefix can show relaxation or a pulse error, but supplies no trip edge.

## Cold-corner relaxation

At 3.5 MHz and assertion width 0.18990, both 1.0 V starts held LOCK high.
At 32.286 µs the VWIN means were 1.58390 and 1.58410 V. The margins to
the rising threshold of 2.021 V were 436.9–437.1 mV. The 40 µs projection
allowed 164.2–164.4 mV of further approach, plus 210.0 mV of conservative
ripple and the 50 mV guard. During the following 48.857 µs the measured
means advanced only 55.9–56.0 mV. Every resolved decay on those rails
was at most 14.46 µs. Both copies qualify as assertion upper bounds.

At release width 0.29200, both 2.2 V starts held LOCK low. At the same
32.286 µs checkpoint their margins to the 1.4269 V falling threshold were
500.2–500.6 mV. The projection was at most 117.9 mV, the ripple allowance
322.9 mV and the guard 50 mV. Both trajectories moved at most 34.1 mV
closer in the subsequent 48.857 µs, with local decay at most 12.53 µs.

At release width 0.28490 the 3.1 V start reproduces the starting voltage of
the saved complementary-pulse case. Both copies now received the correct
pulse for all 73 driven cycles of the 21.143 µs run. For REF leading,
the VWIN means at 4.286, 8.286 and 12.286 µs were 3.12193, 2.98385
and 2.85092 V. Their successive changes imply 105.4 µs of local effective
decay time. The FB-leading trace reached 104.8 µs. LOCK held low during
these observations. This slow segment rules out transferring the 40 µs
time constant to every charged trajectory at this corner. Its measured
remaining travel and any actual reversal are separate checks in the
observation table.

The 101.143 µs repeat at the same width and start delivered 353 correct
cycles per sign. LOCK stayed between −0.870 and +0.286 mV throughout
the driven interval. The final two-period VWIN means were 2.15852 and
2.15904 V. Every measured approach stayed inside the projected remaining
travel and neither flag reversed. RECORD-003 accepts both final windows.
The slow early decay leaves both copies unconfirmed under the sustained
rule. The original erroneous negative OUT observation also remains excluded.

At 24.4 MHz, the 0.7 V discharged-start retry at 0.19940 period gives a
second cold-corner check. REF leading held LOCK between 3.59860 and
3.60250 V for 1,564 correct driven cycles. At 24.139, 28.156 and
32.172 µs the VWIN means rose from 1.73282 to 1.73573 to 1.73846 V,
toward the rising threshold. Successive steps of 2.911 and 2.725 mV
imply 61.0 µs of local effective decay. Later motion away from the
threshold gave an even longer 194.8 µs local decay. The 64.139 µs run
stayed inside its observed travel projections, but the 40 µs assumption
cannot qualify its assertion upper edge.

## Effect on the grades

The original three trip tables replay byte-for-byte. RECORD-003 reported
222 unresolved and 48 missing rows at 3.5 MHz, 4 and 266 at 24.4 MHz,
and 39 and 231 at 50 MHz. Each had zero passes and zero misses. Its
unchecked observations and ideal-pulse screens remain in their original
tables. The `record003_verdict` and `record003_note` columns allow a
row-by-row comparison with the current measured grid.

Applying the original final-window settling rule to the *same new
drive-verified traces* isolates the effect of requiring confirmation.
The observations below passed that final-window rule and remain
unconfirmed under the sustained check. The observation table records
the reason and preserves each run separately.

| MHz | Start | Width (periods) | Stop (µs) | Signs |
|---:|---|---:|---:|---|
| 3.5 | charged | 0.28490 | 101.143 | both |
| 24.4 | charged | 0.30780 | 24.139 | neg |
| 24.4 | discharged | 0.19940 | 64.139 | pos |
| 24.4 | discharged | 0.21500 | 24.139 | both |
| 24.4 | discharged | 0.21500 | 56.148 | both |
| 50 | charged | 0.37000 | 20.080 | neg |
| 50 | discharged | 0.16830 | 32.080 | pos |

At 24.4 MHz both signs lose the 0.21500 assertion upper edge. With FB
leading, release also loses a measured edge. At 50 MHz with REF leading,
assertion loses its measured lower edge. With FB leading at 50 MHz, the
release upper edge is also unconfirmed. The grid reports the resulting
separation, steady-flag and reachability grades for each sign.

## Remaining measurements

The detailed gaps for each frequency, corner and sign appear in the trip
grid. For the cold corner, bisect the measured intervals wider than
0.01 period and extend the charged or discharged runs named in the row
notes. Re-run a convergence failure with each polarity isolated. In
particular the 50 MHz FB-leading charged start at 0.35780 needs a
longer drive-verified continuation. The lower-edge assertion candidate
`mos_ss_res_wcs_cap_wcs_125_3V` and the lower-edge release candidate
`mos_ss_res_bcs_cap_bcs_125_3V` still need both signs at all three
frequencies. The estimates place points at these candidates. Only the
complete grid can establish whether another measured corner is worse.

The grouped fleet inputs place all six widths for nine complete corners
on each of 15 shards per frequency. Use all three ERR estimate files,
including the three recovered estimates. With the README placement
order, shards 13/15 and 7/15 contain the two hot candidates and 5/15
contains the cold candidate. Bringing the missing rows onto this protocol
is the next SG13G2 qualification step under #762.

## Reproduction and provenance

The archived headerless points give corner, start, displacement as a
fraction of the period, frequency in Hz and requested duration in seconds.
The transient stop is `(floor(duration × f_ref) + 4) / f_ref`. PWL clocks
spell out each 100 ps edge of the PULSE source and its quarter-period high
plateau. Each isolated sign has its original REF/FB sources, PFD, detector
and initial condition. A paired deck shares only the ideal supplies between
copies. Charged starts use 2.2 V and discharged starts 1.0 V, except for
the saved-width reproductions named below.

- DUT revision `4ea80d447e8049861f3b1975152f33e8d29458b9`, [candidate snapshot](../netlist-snapshots/lock_detector_ratio.spice),
  SHA-256 `cfa49ac8e559f8489e7a8ce86d9f87c38d3b2c3484d40c82fd211e8ee244512d`.
- PFD revision `42b5c52b7f2e82656be0e13c41e40e447475a88b`, [PFD export](../../../design/netlist/pfd.spice),
  SHA-256 `8b5ae8e272b9607baceee735f7fbf8d83c5d02d48c061bf0d1b6ef5c137bd888`.
- PDK ihp-sg13g2 revision `5cccb161f7492697cfa52eb14dc03beb00bdca9e`.
  Each unit resolves `cornerMOShv.lib`, `cornerRES.lib`, `cornerCAP.lib`,
  their model closure and the psp103, psp103_nqs, mosvar and r3_cmc OSDI
  objects from the [20-file manifest](../corners/staged_pdk.sha256.csv).
  The matched [135 delay pairs](../corners/delay_candidate_135.csv) use
  the same DUT and staged models.
- Engine ngspice 47 (binary SHA-256
  `8b94cdad49b3cf0e3ff5ce20421ac44e9051e6aa4f1756d1d6144542ac3aaa3c`),
  local klt 0.9.2.dev111+g978f7464fae1. The batch
  submitter lacked the `batch-runner-submit` profile on this host. The
  [bench README](../README.md) gives simulator-free replay, exact request
  reproduction and fleet commands.

`cold35_saved`, `cold35_saved_long` and `cold50_split` use the earlier
3.1 V charged start. `cold24_assert` uses the earlier 0.7 V discharged start. Durations in the table are the requested dwell times
before the four-cycle stop adjustment. The last column counts engine
decks. A completed deck still has to pass the pulse and settling checks
to contribute a trip edge.

| Request and engine report | MHz | Requested µs | REF/FB clocks | Solver | Copies | Complete / error / timeout |
|---|---:|---:|---|---|---|---:|
| [cold35](../corners/sustained/reports/cold35.json) | 3.5 | 120 | PULSE | TRAP, trtol 1 | paired | 0 / 4 / 0 |
| [cold35_gear](../corners/sustained/reports/cold35_gear.json) | 3.5 | 120 | PULSE | Gear 2, trtol 1 | paired | 0 / 4 / 0 |
| [cold35_pwl](../corners/sustained/reports/cold35_pwl.json) | 3.5 | 80 | PWL | Gear 2, trtol 1 | paired | 4 / 0 / 0 |
| [cold35_saved](../corners/sustained/reports/cold35_saved.json) | 3.5 | 20 | PWL | Gear 2, trtol 1 | paired | 1 / 0 / 0 |
| [cold35_saved_long](../corners/sustained/reports/cold35_saved_long.json) | 3.5 | 100 | PWL | Gear 2, trtol 1 | paired | 1 / 0 / 0 |
| [cold35_refine](../corners/sustained/reports/cold35_refine.json) | 3.5 | 80 | PWL | Gear 2, trtol 1 | paired | 4 / 1 / 0 |
| [cold35_fine](../corners/sustained/reports/cold35_fine.json) | 3.5 | 80, 120 | PWL | Gear 2, trtol 1 | one per sign | 3 / 1 / 0 |
| [cold24_edges](../corners/sustained/reports/cold24_edges.json) | 24.4 | 24 | PWL | Gear 2, trtol 1 | paired | 0 / 2 / 0 |
| [cold24_split](../corners/sustained/reports/cold24_split.json) | 24.4 | 20 | PULSE | TRAP, default trtol | one per sign | 4 / 0 / 0 |
| [cold24_inner](../corners/sustained/reports/cold24_inner.json) | 24.4 | 32, 72 | PULSE | TRAP, default trtol | one per sign | 2 / 4 / 0 |
| [cold24_outer](../corners/sustained/reports/cold24_outer.json) | 24.4 | 24 | PULSE | TRAP, default trtol | one per sign | 3 / 1 / 0 |
| [cold24_assert](../corners/sustained/reports/cold24_assert.json) | 24.4 | 64 | PULSE | TRAP, default trtol | one per sign | 1 / 1 / 0 |
| [cold24_confirm](../corners/sustained/reports/cold24_confirm.json) | 24.4 | 56 | PULSE | TRAP, default trtol | one per sign | 2 / 0 / 0 |
| [cold50_release](../corners/sustained/reports/cold50_release.json) | 50 | 24 | PULSE | TRAP, trtol 1 | paired | 0 / 1 / 1 |
| [cold50_edges](../corners/sustained/reports/cold50_edges.json) | 50 | 16 | PWL | Gear 2, trtol 1 | paired | 1 / 1 / 0 |
| [cold50_split](../corners/sustained/reports/cold50_split.json) | 50 | 20 | PULSE | TRAP, default trtol | one per sign | 2 / 0 / 0 |
| [cold50_inner](../corners/sustained/reports/cold50_inner.json) | 50 | 20, 72 | PULSE | TRAP, default trtol | one per sign | 6 / 0 / 0 |
| [cold50_late](../corners/sustained/reports/cold50_late.json) | 50 | 32 | PULSE | TRAP, default trtol | one per sign | 4 / 0 / 0 |

The [request and receipt archive](../corners/sustained/requests-and-receipts.tar.gz)
has SHA-256 `a1683fcb94afeefbbcd276fc4915491c2fe810d75728c3ca769c93904377702a`.
