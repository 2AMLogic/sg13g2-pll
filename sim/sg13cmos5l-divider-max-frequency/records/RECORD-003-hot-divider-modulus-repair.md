# RECORD-003: hot-corner N=127 off-by-one repaired — XD0 as `div23_cell_first`; the completed frozen-DUT bracket, the nine-corner N=64/127 re-run and the per-corner bounds

Issue #515. Part of #16 (row 3 context). Bench: `sim/sg13cmos5l-divider-max-frequency/`. Companion of
RECORD-002 (the diagnosis), which this record does not edit. Decision record: DR-016 (proposed).

## What this record claims

1. **The frozen-DUT bracket is complete.** The five units RECORD-002 could not get fleet capacity for
   were run on RECORD-001's chain (DUT sha256 `1c72f238…`, the same committed decks). At `mos_tt`/125 C
   N=127 is exact at 320 and 480 MHz and divides by 126 at 640 MHz; at 125 C/640 MHz `mos_ss` and
   `mos_sf` divide by 126, so four of the five MOS corners fail there and only `mos_ff` passes; N=95
   divides by 94 (cascade `94/47/23/11/5/2/1/1`, the ideal for 94). The onset at `mos_tt`/125 C lies
   between 480 and 640 MHz, around the 606 MHz whose period equals RECORD-002's measured 1.65 ns
   launch chain. This reconciles with `sg13cmos5l-divider-nrange-retiming` RECORD-003: that bench
   measures 100 MHz, where the same `mos_ss`/125 C point is exact in both benches.
2. **The repair.** On both PDK trees the first stage of `divider_chain` is now `div23_cell_first`:
   `div23_cell` with the AND gate before the MODOUT flop on `P` instead of `MODIN`, so the swallow
   one-shot holds the sampled `P.Q` and XD0 no longer has to capture the next cell's modulus inside one CKIN period.
   Stages XD1..XD5 are unchanged. On the repaired chain (DUT sha256 `dbf50e9f…`) the wave dumps show
   `dmodout` arriving 0.45 to 0.84 ns **before** its capture edge where RECORD-002 measured 0.09 ns
   after it, and the swallow firing in every dumped cycle.
3. **N=64 and N=127 divide exactly at 640 MHz at all 9 corners** of the baseline star, 5 scored FB
   periods each, on the batch fleet.
4. **No bound is lower than RECORD-001's.** N=64's nine bounds are identical at 16 MHz resolution.
   N=127's last-exact frequency rises at every corner: by 320 to 416 MHz, and from no exact point to
   864 MHz at `mos_tt`/125 C. No cell is one-sided. No swept N=127 unit counts N−1 any more
   (RECORD-001 held 52 units at a flat 126).
5. **What now bounds N=127**, measured per stage at every corner's first failing point: the
   cascade is `128/63/31/15/7/3/1/1`, so XD0 divides one cycle too many (two ÷3 cycles per FB
   period) and every later stage is exact. The record does not probe which edge inside XD0 loses
   that race; #514 owns it and the 1562 MHz closure.

Spec row 3: only its "Measured by" citation changed (it now also cites this record); the bound, R-3
and the rest of the row are untouched.

## Method

### The repaired DUT

`design/sg13cmos5l/div23_cell_first.sch` differs from `div23_cell.sch` in one label: the AND gate
before the MODOUT flop takes `P` where `div23_cell` takes `MODIN`. In the exported netlist the
`div23_cell_first` subcircuit differs from `div23_cell` in one line (`XN2 P Q nm … nand2_hv`),
and `divider_chain` instantiates it as XD0 only. `design/div23_cell_first.sch` (the SG13G2 sibling)
carries the same change. Both committed netlists were re-checked against `klt netlist` (xschem
3.4.7) on this worker: every line of `divider_chain.spice` other than the PDK device lines (which
carry this worker's newer PDK pin's `mm_ok=1`) is identical to the exporter's output on both trees.
The simulated DUT is `netlist-snapshots/divider_chain_repaired.spice`, frozen
verbatim from `design/sg13cmos5l/netlist/divider_chain.spice` at commit `1815922` (sha256
`dbf50e9f9e012ac96cc5686af6e2ffe02eb07d2ada4f8949f5ab2c2dfc3c8a8a`, stated in
`testbench/maxfreq-repair/staged_dut.sha256`). RECORD-001's snapshot, decks and `corners/` are
untouched; the repaired chain's evidence lives in `testbench/maxfreq-repair/` and `corners/repair/`.

### Units

| Group | Phase (outdir) | Units |
| --- | --- | --- |
| Frozen-DUT completion | `diag` (`testbench/maxfreq/`) | the five RECORD-002 units that returned `batch_no_capacity`: 320 and 480 MHz at `mos_tt`/125 C, `mos_ss` and `mos_sf` at 125 C/640 MHz, N=95 at `mos_tt`/125 C/640 MHz; same committed decks (sha256 equal to RECORD-002's `diag.decks.sha256.csv`) |
| Repaired coarse | `coarse` (`testbench/maxfreq-repair/`, `--dut-snapshot`) | RECORD-001's grid unchanged: N in {64, 127} × 9 corners × 16 frequencies, 288 units |
| Repaired refine | `refine` (same) | 16 MHz points inside each cell's coarse exact/fail gap: 54 units (27 new N=127 points, 27 shared with RECORD-001) |
| Repaired wave dump | `repair` (same) | the 19-vector XD0/XD1 modulus dump at N=127, 640 MHz: `mos_tt`/125 C (the failure), `mos_ss`/125 C (the slow/hot point RECORD-002's probes still missed) and the `mos_tt`/27 C control |
| Repaired code bracket | `diag` (same) | the eight RECORD-002 words at `mos_tt`/125 C/640 MHz |
| First-fail stage counts | `diag` (same, `firstfail.request.json`) | N=127 at each corner's first failing frequency on the repaired chain, with per-stage counts: 9 units |

Drive (80 ps edges, about 50 % duty), `.ic`, 20 ps timestep, reltol 0.001, `TSTOP`, the scoring window
and the verdict rules are RECORD-001's. The repaired chain's coarse and refine decks are the same
files as RECORD-001's: all 315 decks the two chains share have identical executable lines (the
`tb_div_maxfreq.sp.tmpl` header comment changed with PR #636, so the sha256 of a deck differs
between the two outdirs while the deck text that ngspice runs does not). The collector is pointed at
the repaired chain with `--manifestdir`/`--outdircorners`, so a unit id keeps naming an operating
point and the two chains' evidence never share a directory.

### Pinned PDK (staged, not resolved on the worker)

PDK ihp-sg13cmos5l revision 607e18d4bd9214a52575c194b4181ef449f9252f and PDK ihp-sg13g2 revision
5cccb161f7492697cfa52eb14dc03beb00bdca9e are the pins of `sim/README.md`. As in RECORD-001 and
RECORD-002, the generator stages the pinned tree's `cornerMOShv.lib` closure (8 files) and three OSDI
objects beside the decks. `testbench/maxfreq-repair/staged_pdk.sha256.csv` is row for row RECORD-001's
manifest (11 files, same sha256 values); the pinned tree was materialised for this run from the
exact-commit tarball of `IHP-GmbH/ihp-sg13cmos5l` at `607e18d4` (sha256
`a9f30df3b7c9e6eb12bd2fa5213651fa299841e9a39ed0c8f797ef99e0e8658e`), as in RECORD-002. The fleet
image identifies its own install as `f7bca326…`. The decks reference the staged files by relative path.

The phase reports cover **367 distinct units**. Five complete the frozen-DUT bracket. The repaired
chain accounts for 362 (288 coarse, 54 refine, three wave dumps, eight code checks and nine
first-fail stage counts). The two extra coarse executions in `coarse-pool-width8.report.json`
repeat existing unit IDs.

The worker-side byte check recorded for this campaign covered **360 run directories**: the five
frozen completions (DUT `1c72f238…`), the repaired coarse, refine, wave and code runs
(353 directories with DUT `dbf50e9f…`), and the two pool-width repeats. Their staged PDK bytes
matched the 11-file manifest. The nine first-fail units have passing reports, per-deck hashes and
edge counts. The record contains no worker-side staged-file hash check for those nine directories.

Tools:
ngspice-47 on the fleet (`engine_version` 47, image install sha256 `2be84a2b…`, runner klt 0.10.0);
the submitting client was klt 0.10.8 (`0.10.8.dev196+g9f3d9b03a87f` for the first 63 coarse units,
`0.10.8.dev305+g5fda102ebe6b` for everything else).

### Batch route and pool width

Every unit ran on the batch fleet through `klt sim --backend batch` with `--wait-for-capacity 600`.
Each batch job was one single-job request: a slice of the phase request's `decks[]` with the same
`engine`, `models`, the per-deck `timeout_s` of the phase request and `capacity_wait_s`,
submitted `--submit-only` and attached with `--attach`. The per-job slices, job ids and pool widths
are in `testbench/maxfreq-repair/*.batch-shards.json`.

| Group | Jobs | Units per job | Pool width (`options.max_workers`) | Stated job bound |
| --- | --- | --- | --- | --- |
| Frozen-DUT completion | 5 | 1 | 1 | 1500 s (the diag phase bound: its largest per-unit timeout) |
| Repaired wave dump | 3 | 1 | 1 | 900 s |
| Repaired coarse, first part | 21 | 3 | 1 | serial bound (3 × 900 s + 120 s) |
| Repaired coarse, rest | 15 | 14 to 16 | 8 | 3000 s (`batch.job_timeout_s`) |
| Repaired code bracket | 1 | 8 | 8 | 1800 s |
| Repaired refine | 4 | 6 to 16 | 8 | 3000 s |
| First-fail stage counts | 1 | 9 | 8 | 1800 s |

The first 63 coarse units ran at RECORD-001's request shape (3 units per job, pool width 1), which
left a 16-vCPU spot instance running one core at a time. The fleet is vCPU-budgeted, so the
remaining jobs ran each unit as its own single-threaded `ngspice -b` on the instance's eight
physical cores (`options.max_workers: 8`, the fleet image's default for a 16-vCPU instance), with
the whole-job bound stated because the serial bound would otherwise cap a job at three units.
Pool width is a scheduling property, not a deck property. **Check:** two of the re-sliced jobs'
units (`n127_mos_tt_125c_3v3_f0640`, the issue's failing point, and `n64_mos_tt_27c_3v3_f0640`)
were run twice, once at each width, into separate run directories; their ngspice `.meas` output
is byte-identical (1038 and 534 lines), and the collected artifacts in
`corners/repair/pool-width-check/` equal `corners/repair/`'s in every field except `duration_s`.

## Part A — the frozen-DUT bracket completed (step 2)

Verdicts are RECORD-001's. "Divides by x" is the flat count of every scored FB period.

| Point | Unit | N | word | verdict | CK edges per scored FB period | ck/ck1/ck2/ck3/ck4/ck5/fb/divout per scored period | DIVOUT period ÷ CK period | engine s | batch job |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `mos_tt`/125 C, 320 MHz | `n127_mos_tt_125c_3v3_f0320_d` | 127 | `111111` | exact | 127 127 127 127 127 | 127 127 127 127 127/63 63 63 63 63/31 31 31 31 31/15 15 15 15 15/7 7 7 7 7/3 3 3 3 3/1 1 1 1 1/1 1 1 1 1 | 126.9984–127.0016 | 443 | `klt-sim-6dee2ed18368` |
| `mos_tt`/125 C, 480 MHz | `n127_mos_tt_125c_3v3_f0480_d` | 127 | `111111` | exact | 127 127 127 127 127 | 127 127 127 127 127/63 63 63 63 63/31 31 31 31 31/15 15 15 15 15/7 7 7 7 7/3 3 3 3 3/1 1 1 1 1/1 1 1 1 1 | 126.9982–127.0030 | 323 | `klt-sim-059362955bf5` |
| `mos_ss`/125 C, 640 MHz | `n127_mos_ss_125c_3v3_f0640_d` | 127 | `111111` | miscount | 126 126 126 126 126 | 126 126 126 126 126/63 63 63 63 63/31 31 31 31 31/15 15 15 15 15/7 7 7 7 7/3 3 3 3 3/1 1 1 1 1/1 1 1 1 1 | 125.9968–126.0013 | 308 | `klt-sim-a7bd1c5b2f4c` |
| `mos_sf`/125 C, 640 MHz | `n127_mos_sf_125c_3v3_f0640_d` | 127 | `111111` | miscount | 126 126 126 126 126 | 126 126 126 126 126/63 63 63 63 63/31 31 31 31 31/15 15 15 15 15/7 7 7 7 7/3 3 3 3 3/1 1 1 1 1/1 1 1 1 1 | 125.9968–126.0013 | 311 | `klt-sim-84c62cdaef5f` |
| `mos_tt`/125 C, 640 MHz | `n95_mos_tt_125c_3v3_f0640_d` | 95 | `011111` | miscount | 94 94 94 94 94 | 94 94 94 94 94/47 47 47 47 47/23 23 23 23 23/11 11 11 11 11/5 5 5 5 5/2 2 2 2 2/1 1 1 1 1/1 1 1 1 1 | 94.0000–94.0026 | 193 | `klt-sim-ae8106f259b2` |

The whole frozen-DUT bracket in one table (23 units at 3.3 V: 22 fleet units and RECORD-002's
local 27 C control). "This record" marks the five units RECORD-002 left open.

| Group | Point | Unit | N | word | verdict | CK edges per scored FB period | measured in |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Step 1 | `mos_tt`/125 C, 640 MHz | `n127_mos_tt_125c_3v3_f0640_dw` | 127 | `111111` | miscount (divides by 126) | 126 126 126 126 126 | RECORD-002 |
| Step 1 (local control) | `mos_tt`/27 C, 640 MHz | `n127_mos_tt_27c_3v3_f0640_dw` | 127 | `111111` | exact | 127 127 127 127 127 | RECORD-002 |
| Frequency | `mos_tt`/125 C, 200 MHz | `n127_mos_tt_125c_3v3_f0200_d` | 127 | `111111` | exact | 127 127 127 127 127 | RECORD-002 |
| Frequency | `mos_tt`/125 C, 320 MHz | `n127_mos_tt_125c_3v3_f0320_d` | 127 | `111111` | exact | 127 127 127 127 127 | this record |
| Frequency | `mos_tt`/125 C, 480 MHz | `n127_mos_tt_125c_3v3_f0480_d` | 127 | `111111` | exact | 127 127 127 127 127 | this record |
| MOS corner | `mos_ff`/125 C, 640 MHz | `n127_mos_ff_125c_3v3_f0640_d` | 127 | `111111` | exact | 127 127 127 127 127 | RECORD-002 |
| MOS corner | `mos_fs`/125 C, 640 MHz | `n127_mos_fs_125c_3v3_f0640_d` | 127 | `111111` | miscount (divides by 126) | 126 126 126 126 126 | RECORD-002 |
| MOS corner | `mos_sf`/125 C, 640 MHz | `n127_mos_sf_125c_3v3_f0640_d` | 127 | `111111` | miscount (divides by 126) | 126 126 126 126 126 | this record |
| MOS corner | `mos_ss`/125 C, 640 MHz | `n127_mos_ss_125c_3v3_f0640_d` | 127 | `111111` | miscount (divides by 126) | 126 126 126 126 126 | this record |
| Temperature | `mos_tt`/105 C, 640 MHz | `n127_mos_tt_105c_3v3_f0640_d` | 127 | `111111` | miscount (divides by 126) | 126 126 126 126 126 | RECORD-002 |
| Temperature | `mos_tt`/60 C, 640 MHz | `n127_mos_tt_60c_3v3_f0640_d` | 127 | `111111` | exact | 127 127 127 127 127 | RECORD-002 |
| Temperature | `mos_tt`/85 C, 640 MHz | `n127_mos_tt_85c_3v3_f0640_d` | 127 | `111111` | exact | 127 127 127 127 127 | RECORD-002 |
| Code | `mos_tt`/125 C, 640 MHz | `n126_mos_tt_125c_3v3_f0640_d` | 126 | `111110` | exact | 126 126 126 126 126 | RECORD-002 |
| Code | `mos_tt`/125 C, 640 MHz | `n65_mos_tt_125c_3v3_f0640_d` | 65 | `000001` | miscount (divides by 64) | 64 64 64 64 64 | RECORD-002 |
| Code | `mos_tt`/125 C, 640 MHz | `n66_mos_tt_125c_3v3_f0640_d` | 66 | `000010` | exact | 66 66 66 66 66 | RECORD-002 |
| Code | `mos_tt`/125 C, 640 MHz | `n68_mos_tt_125c_3v3_f0640_d` | 68 | `000100` | exact | 68 68 68 68 68 | RECORD-002 |
| Code | `mos_tt`/125 C, 640 MHz | `n72_mos_tt_125c_3v3_f0640_d` | 72 | `001000` | exact | 72 72 72 72 72 | RECORD-002 |
| Code | `mos_tt`/125 C, 640 MHz | `n80_mos_tt_125c_3v3_f0640_d` | 80 | `010000` | exact | 80 80 80 80 80 | RECORD-002 |
| Code | `mos_tt`/125 C, 640 MHz | `n95_mos_tt_125c_3v3_f0640_d` | 95 | `011111` | miscount (divides by 94) | 94 94 94 94 94 | this record |
| Code | `mos_tt`/125 C, 640 MHz | `n96_mos_tt_125c_3v3_f0640_d` | 96 | `100000` | exact | 96 96 96 96 96 | RECORD-002 |
| 100 MHz control | `mos_ss`/125 C, 100 MHz | `n127_mos_ss_125c_3v3_f0100_d` | 127 | `111111` | exact | 127 127 127 127 127 | RECORD-002 |
| 100 MHz control | `mos_ss`/125 C, 100 MHz, functional drive | `n127_mos_ss_125c_3v3_f0100_dv` | 127 | `111111` | exact | 127 127 127 127 127 | RECORD-002 |
| 100 MHz control | `mos_tt`/125 C, 100 MHz | `n127_mos_tt_125c_3v3_f0100_d` | 127 | `111111` | exact | 127 127 127 127 127 | RECORD-002 |

RECORD-001's coarse units add `mos_tt`/-40 C and 27 C at 640 MHz (both exact, 127 in every scored
period) to the temperature group.

**Frequency.** With RECORD-002's 100, 200 and 640 MHz units, `mos_tt`/125 C is exact at 100, 200,
320 and 480 MHz and divides by 126 at 640 MHz. The onset is bracketed by 480 and 640 MHz.

**MOS corner.** At 125 C/640 MHz `mos_ff` is exact (RECORD-002); `mos_ss`, `mos_sf`, `mos_fs` and
`mos_tt` divide by 126. Each failing unit has the downstream cascade at the N=127 ideal
(`63, 31, 15, 7, 3, 1, 1`) with `ck` one short: the same XD0 departure as the step-1 unit.

**Code.** N=95 (`011111`) divides by 94 with the cascade `94/47/23/11/5/2/1/1`, the ideal for 94.
Every measured word with `P0 = 1` now loses exactly one at this point (N=65 → 64, N=95 → 94,
N=127 → 126) and every measured word with `P0 = 0` is exact (64, 66, 68, 72, 80, 96, 126).

**Reconciliation with `sg13cmos5l-divider-nrange-retiming` RECORD-003.** That bench scores a
DIVOUT period ratio at 100 MHz and reports N=127 exact at `mos_ss`/125 C. RECORD-002 reproduces the
point (exact with both drive shapes); this bench now shows the same corner dividing by 126 at
640 MHz. The two benches agree at their shared operating point and differ in frequency: the
`mos_ss`/125 C failure is frequency-gated exactly like `mos_tt`'s, with a longer launch chain
(RECORD-002's P3 probe, which closes `mos_tt`/125 C, was still 0.127 ns late there).

## Part B — the repaired chain

### The modulus path, re-measured

`testbench/diag_events.py` reads the same 19 vectors off the repaired chain's dumps. Columns are
RECORD-002's; ns, 50 % crossings; both XD1 cycles of each dump agree within 1 ps.

| Chain, point | Unit | verdict | `tcq_q0` | `launch_chain` | `to_edge` | `dmod_in` | `dmod_w` | `m_cap` | `modout0` | `modout_ck` | `actual_ck` | `swallow` | `q0_extra` | engine s | batch job |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| RECORD-001 chain, `mos_tt`/125 C (RECORD-002) | `…_f0640_dw` | divides by 126 | +0.689 | +1.385 | +0.177 | **+0.091** | 0.858 | +2.695 | +0.687 | +3.744 | +3.125 | **0** | **1** | 319 | `klt-sim-…` (RECORD-002) |
| repaired, `mos_tt`/125 C | `n127_mos_tt_125c_3v3_f0640_rw` | exact | +0.690 | +1.348 | +0.214 | **-0.644** | 1.625 | -0.431 | -4.044 | +0.545 | +0.000 | **1** | **0** | 319 | `klt-sim-c3fd2a9afc9d` |
| repaired, `mos_ss`/125 C | `n127_mos_ss_125c_3v3_f0640_rw` | exact | +0.783 | +1.516 | +0.046 | **-0.452** | 1.546 | -0.349 | -4.156 | +0.607 | +0.000 | **1** | **0** | 321 | `klt-sim-af17b630d048` |
| repaired, `mos_tt`/27 C | `n127_mos_tt_27c_3v3_f0640_rw` | exact | +0.555 | +1.084 | +0.478 | **-0.840** | 1.625 | -0.496 | -3.848 | +0.442 | +0.000 | **1** | **0** | 339 | `klt-sim-8a9ef9da3059` |

In `div23_cell_first` `dmodout` is `P.Q`, launched by XD0's own `Q`, so it no longer waits for the
next cell's MODOUT flop. At the failing point it now crosses VDD/2 0.644 ns before the capture edge
(RECORD-002: 0.091 ns after it), the master node is charged 0.431 ns before the edge, MODOUT rises
at the intended edge (`actual_ck` 0.000) and 4.0 ns before MODIN ends, and the swallow term fires
once per cycle. The repair does not shorten the launch chain (1.08 to 1.52 ns from the CK edge to
MODIN of XD0 across the three points, within 0.04 ns of RECORD-002's value at the two they share):
it removes the one-period requirement on it. MODIN now has to be valid only by the edge that samples
the swallow term, a full period later; at `mos_ss`/125 C, where the chain is longest, it still arrives
0.046 ns before the one-period edge and 1.61 ns before the edge that samples the swallow term.

### Exact division at 640 MHz, nine corners

| Corner | N=64, repaired | N=64, RECORD-001 | N=127, repaired | N=127, RECORD-001 | batch job (N=64 / N=127) |
| --- | --- | --- | --- | --- |
| `mos_tt`/27 C/3.3 V | exact: 64 64 64 64 64 | exact: 64 64 64 64 64 | **exact: 127 127 127 127 127** | exact: 127 127 127 127 127 | `klt-sim-d9de1da1bb0d` / `klt-sim-2e4c11f5c303` |
| `mos_ss`/27 C/3.3 V | exact: 64 64 64 64 64 | exact: 64 64 64 64 64 | **exact: 127 127 127 127 127** | exact: 127 127 127 127 127 | `klt-sim-28152dd7e8c7` / `klt-sim-a25d6ea04ca9` |
| `mos_ff`/27 C/3.3 V | exact: 64 64 64 64 64 | exact: 64 64 64 64 64 | **exact: 127 127 127 127 127** | exact: 127 127 127 127 127 | `klt-sim-7d26a340c48d` / `klt-sim-0d5bccae7f51` |
| `mos_sf`/27 C/3.3 V | exact: 64 64 64 64 64 | exact: 64 64 64 64 64 | **exact: 127 127 127 127 127** | exact: 127 127 127 127 127 | `klt-sim-1199d2601da5` / `klt-sim-b965201a9bd7` |
| `mos_fs`/27 C/3.3 V | exact: 64 64 64 64 64 | exact: 64 64 64 64 64 | **exact: 127 127 127 127 127** | exact: 127 127 127 127 127 | `klt-sim-3ca6851c70d1` / `klt-sim-e97ffe6994ec` |
| `mos_tt`/-40 C/3.3 V | exact: 64 64 64 64 64 | exact: 64 64 64 64 64 | **exact: 127 127 127 127 127** | exact: 127 127 127 127 127 | `klt-sim-ffef3d4f3274` / `klt-sim-016dc7626eba` |
| `mos_tt`/125 C/3.3 V | exact: 64 64 64 64 64 | exact: 64 64 64 64 64 | **exact: 127 127 127 127 127** | miscount: 126 126 126 126 126 | `klt-sim-4791f7402fec` / `klt-sim-81e0fc7ba741` |
| `mos_tt`/27 C/2.97 V | exact: 64 64 64 64 64 | exact: 64 64 64 64 64 | **exact: 127 127 127 127 127** | exact: 127 127 127 127 127 | `klt-sim-0b02e7645c8b` / `klt-sim-b9c5f12a2749` |
| `mos_tt`/27 C/3.63 V | exact: 64 64 64 64 64 | exact: 64 64 64 64 64 | **exact: 127 127 127 127 127** | exact: 127 127 127 127 127 | `klt-sim-9a568998ff14` / `klt-sim-2e0fcabe2524` |

All 18 units are the collector's full `exact` verdict (5 scored periods, at least 4 required).
Stage counts at 640 MHz come from the three wave units above: `127/63/31/15/7/3/1/1`, the N=127
ideal, with DIVOUT period ÷ CK period 126.995 to 127.003.

### Per-corner bounds against RECORD-001

`corners/repair/max-freq-by-corner.csv`, regenerated by `collect_maxfreq.py --merge` over the 288
coarse and 54 refine units. 16 MHz resolution, as RECORD-001's.

| Corner | N | RECORD-001: last exact / first fail | repaired: last exact / first fail | change of last-exact bound |
| --- | --- | --- | --- | --- |
| `mos_tt`/27 C/3.3 V | 64 | 1120 / 1136 | 1120 / 1136 | unchanged |
| `mos_tt`/27 C/3.3 V | 127 | 752 / 768 | 1088 / 1104 | +336 MHz → 1088 MHz |
| `mos_ss`/27 C/3.3 V | 64 | 992 / 1008 | 992 / 1008 | unchanged |
| `mos_ss`/27 C/3.3 V | 127 | 656 / 672 | 976 / 992 | +320 MHz → 976 MHz |
| `mos_ff`/27 C/3.3 V | 64 | 1232 / 1248 | 1232 / 1248 | unchanged |
| `mos_ff`/27 C/3.3 V | 127 | 832 / 848 | 1200 / 1216 | +368 MHz → 1200 MHz |
| `mos_sf`/27 C/3.3 V | 64 | 1120 / 1136 | 1120 / 1136 | unchanged |
| `mos_sf`/27 C/3.3 V | 127 | 752 / 768 | 1104 / 1120 | +352 MHz → 1104 MHz |
| `mos_fs`/27 C/3.3 V | 64 | 1104 / 1120 | 1104 / 1120 | unchanged |
| `mos_fs`/27 C/3.3 V | 127 | 736 / 752 | 1072 / 1088 | +336 MHz → 1072 MHz |
| `mos_tt`/-40 C/3.3 V | 64 | 1312 / 1328 | 1312 / 1328 | unchanged |
| `mos_tt`/-40 C/3.3 V | 127 | 880 / 896 | 1296 / 1312 | +416 MHz → 1296 MHz |
| `mos_tt`/125 C/3.3 V | 64 | 880 / 896 | 880 / 896 | unchanged |
| `mos_tt`/125 C/3.3 V | 127 | NA / 640 | 864 / 880 | no exact point → 864 MHz |
| `mos_tt`/27 C/2.97 V | 64 | 1008 / 1024 | 1008 / 1024 | unchanged |
| `mos_tt`/27 C/2.97 V | 127 | 672 / 688 | 992 / 1008 | +320 MHz → 992 MHz |
| `mos_tt`/27 C/3.63 V | 64 | 1216 / 1232 | 1216 / 1232 | unchanged |
| `mos_tt`/27 C/3.63 V | 127 | 816 / 832 | 1184 / 1200 | +368 MHz → 1184 MHz |

- **N=64: unchanged.** All nine bounds are RECORD-001's: 144 of the 144 coarse
  N=64 units and all 27 shared refine units hold RECORD-001's verdict. No N=127 or
  N=64 bound is lower at any corner: the issue's criterion.
- **N=127: higher everywhere.** 49 of the 288 coarse units change
  verdict and every change is miscount → exact. N=127's last-exact bound sits one or two refine
  steps (16 to 32 MHz) below N=64's at every corner; before the repair it was 336 to 432 MHz below
  at the other eight corners, and absent at `mos_tt`/125 C.
- **No one-sided cell.** All 18 rows carry both an exact and a failing frequency.
- **The N−1 failure is gone from the whole grid.** 52 coarse N=127 units counted a flat 126
  on RECORD-001's chain; on the repaired chain 0 do, and none of the 171 swept N=127 points (coarse and refine) holds a single
  126 period. All 88 repaired N=127 units that still miscount count at or above N in every scored period (88 of 88).

### N=127 at the first failing point, per stage

One per-stage-count unit at each corner's first failing frequency for N=127 (`128 − 2·c1` is the
stage-0 count check: the commanded bit is `P0 = 1`).

| Corner | Unit | f | verdict | CK edges per scored FB period | ck/ck1/ck2/ck3/ck4/ck5/fb/divout | `ck − 2·ck1` | batch job |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `mos_tt`/27 C/3.3 V | `n127_mos_tt_27c_3v3_f1104_d` | 1104 | miscount | 128 128 128 128 128 | 128 128 128 128 128/63 63 63 63 63/31 31 31 31 31/15 15 15 15 15/7 7 7 7 7/3 3 3 3 3/1 1 1 1 1/1 1 1 1 1 | **2** | `klt-sim-95654b24bbf5` |
| `mos_ss`/27 C/3.3 V | `n127_mos_ss_27c_3v3_f0992_d` | 992 | miscount | 128 128 128 128 128 | 128 128 128 128 128/63 63 63 63 63/31 31 31 31 31/15 15 15 15 15/7 7 7 7 7/3 3 3 3 3/1 1 1 1 1/1 1 1 1 1 | **2** | `klt-sim-95654b24bbf5` |
| `mos_ff`/27 C/3.3 V | `n127_mos_ff_27c_3v3_f1216_d` | 1216 | miscount | 128 128 128 128 128 | 128 128 128 128 128/63 63 63 63 63/31 31 31 31 31/15 15 15 15 15/7 7 7 7 7/3 3 3 3 3/1 1 1 1 1/1 1 1 1 1 | **2** | `klt-sim-95654b24bbf5` |
| `mos_sf`/27 C/3.3 V | `n127_mos_sf_27c_3v3_f1120_d` | 1120 | miscount | 128 128 128 128 128 | 128 128 128 128 128/63 63 63 63 63/31 31 31 31 31/15 15 15 15 15/7 7 7 7 7/3 3 3 3 3/1 1 1 1 1/1 1 1 1 1 | **2** | `klt-sim-95654b24bbf5` |
| `mos_fs`/27 C/3.3 V | `n127_mos_fs_27c_3v3_f1088_d` | 1088 | miscount | 128 128 128 128 128 | 128 128 128 128 128/63 63 63 63 63/31 31 31 31 31/15 15 15 15 15/7 7 7 7 7/3 3 3 3 3/1 1 1 1 1/1 1 1 1 1 | **2** | `klt-sim-95654b24bbf5` |
| `mos_tt`/-40 C/3.3 V | `n127_mos_tt_m40c_3v3_f1312_d` | 1312 | miscount | 128 128 128 128 128 | 128 128 128 128 128/63 63 63 63 63/31 31 31 31 31/15 15 15 15 15/7 7 7 7 7/3 3 3 3 3/1 1 1 1 1/1 1 1 1 1 | **2** | `klt-sim-95654b24bbf5` |
| `mos_tt`/125 C/3.3 V | `n127_mos_tt_125c_3v3_f0880_d` | 880 | miscount | 128 128 128 128 128 | 128 128 128 128 128/63 63 63 63 63/31 31 31 31 31/15 15 15 15 15/7 7 7 7 7/3 3 3 3 3/1 1 1 1 1/1 1 1 1 1 | **2** | `klt-sim-95654b24bbf5` |
| `mos_tt`/27 C/2.97 V | `n127_mos_tt_27c_2v97_f1008_d` | 1008 | miscount | 128 128 128 128 128 | 128 128 128 128 128/63 63 63 63 63/31 31 31 31 31/15 15 15 15 15/7 7 7 7 7/3 3 3 3 3/1 1 1 1 1/1 1 1 1 1 | **2** | `klt-sim-95654b24bbf5` |
| `mos_tt`/27 C/3.63 V | `n127_mos_tt_27c_3v63_f1200_d` | 1200 | miscount | 128 128 128 128 128 | 128 128 128 128 128/63 63 63 63 63/31 31 31 31 31/15 15 15 15 15/7 7 7 7 7/3 3 3 3 3/1 1 1 1 1/1 1 1 1 1 | **2** | `klt-sim-95654b24bbf5` |

At every corner the departure is between CKIN and CK1: `ck = 128` while `ck1..divout` are
`63, 31, 15, 7, 3, 1, 1`, the ideal cascade for 128 with `P1..P5 = 1`. `128 − 2·63 = 2` where
`P0 = 1`: XD0 runs two ÷3 cycles per FB period instead of one, one swallowed clock too many, and
the chain divides by 128. This is the mirror of RECORD-002's failure (one swallow too few) and it
is the first thing to fail for N=127 on the repaired chain at all nine corners, 16 to 32 MHz below
N=64's first failure (which counts 67 to 80: the capture-rate failure RECORD-001 isolated to XD0's toggle flop).

`div23_cell_first` keeps one loop that has to close inside one CK period: MODOUT (clk-to-Q) →
NAND3 → INV → NOR → the D input of the toggle flop. It is the loop every `div23_cell` has after a
successful capture, and the repair is what exposes it in XD0. **This record measures the stage,
not the edge:** it has no wave dump at a first-failing frequency, so which of that loop's arrivals
misses is not established here. That probe, the other 62 words on the grid, and 1562 MHz belong
to #514.

### The code bracket at `mos_tt`/125 C/640 MHz

| N | word | RECORD-002 (frozen DUT) | repaired chain | ck/ck1/ck2/ck3/ck4/ck5/fb/divout (repaired) |
| --- | --- | --- | --- | --- |
| 65 | `000001` | miscount: 64 64 64 64 64 | exact: 65 65 65 65 65 | 65 65 65 65 65/32 32 32 32 32/16 16 16 16 16/8 8 8 8 8/4 4 4 4 4/2 2 2 2 2/1 1 1 1 1/1 1 1 1 1 |
| 66 | `000010` | exact: 66 66 66 66 66 | exact: 66 66 66 66 66 | 66 66 66 66 66/33 33 33 33 33/16 16 16 16 16/8 8 8 8 8/4 4 4 4 4/2 2 2 2 2/1 1 1 1 1/1 1 1 1 1 |
| 68 | `000100` | exact: 68 68 68 68 68 | exact: 68 68 68 68 68 | 68 68 68 68 68/34 34 34 34 34/17 17 17 17 17/8 8 8 8 8/4 4 4 4 4/2 2 2 2 2/1 1 1 1 1/1 1 1 1 1 |
| 72 | `001000` | exact: 72 72 72 72 72 | exact: 72 72 72 72 72 | 72 72 72 72 72/36 36 36 36 36/18 18 18 18 18/9 9 9 9 9/4 4 4 4 4/2 2 2 2 2/1 1 1 1 1/1 1 1 1 1 |
| 80 | `010000` | exact: 80 80 80 80 80 | exact: 80 80 80 80 80 | 80 80 80 80 80/40 40 40 40 40/20 20 20 20 20/10 10 10 10 10/5 5 5 5 5/2 2 2 2 2/1 1 1 1 1/1 1 1 1 1 |
| 95 | `011111` | miscount: 94 94 94 94 94 | exact: 95 95 95 95 95 | 95 95 95 95 95/47 47 47 47 47/23 23 23 23 23/11 11 11 11 11/5 5 5 5 5/2 2 2 2 2/1 1 1 1 1/1 1 1 1 1 |
| 96 | `100000` | exact: 96 96 96 96 96 | exact: 96 96 96 96 96 | 96 96 96 96 96/48 48 48 48 48/24 24 24 24 24/12 12 12 12 12/6 6 6 6 6/3 3 3 3 3/1 1 1 1 1/1 1 1 1 1 |
| 126 | `111110` | exact: 126 126 126 126 126 | exact: 126 126 126 126 126 | 126 126 126 126 126/63 63 63 63 63/31 31 31 31 31/15 15 15 15 15/7 7 7 7 7/3 3 3 3 3/1 1 1 1 1/1 1 1 1 1 |

N=65 (`000001`) and N=95 (`011111`), the two odd words that lost one on the frozen DUT, divide
exactly on the repaired chain; the six even words are unchanged.

### Even words: N=64 against RECORD-001

With `P0 = 0` the swallow term of XD0 is 0 in both cells, so even words should not move. Measured
over the 144 coarse and 27 shared refine units (171 in all):

- verdicts are identical in all 171;
- the per-period count lists are identical at every exact point and differ at 5 miscount
  points where both chains already fail (`n64_mos_tt_27c_3v3_f1152` 88 87 88 → 88 88 88; `n64_mos_sf_27v0c_3v3_f1136_r` 74 75 74 75 → 74 75 75 74; `n64_mos_tt_27v0c_3v63_f1232_r` 75 75 75 75 → 75 74 75 75; `n64_mos_ff_27v0c_3v3_f1248_r` 74 75 74 75 → 74 75 75 74; `n64_mos_tt_27v0c_3v63_f1248_r` 81 81 81 → 80 80 80);
- the CK and FB edge-time arrays are bit-identical in 67 coarse and 10 refine units, and at exact
  points the largest shift of a scored FB edge is 18 ps (coarse) and 16 ps (refine), one 20 ps
  timestep; at 640 MHz the edge arrays are bit-identical at eight corners and 2 ps apart at
  `mos_tt`/-40 C.

### Spec row 3

`spec/target-spec.md` row 3 loses no text. Its "Measured by" cell now also cites
`sg13cmos5l-divider-max-frequency`: `records/RECORD-003-hot-divider-modulus-repair.md`. The bound,
"Retiming closure at 1562.0 MHz is **unmet**; see R-3" and the closing-bound cell are unchanged:
this record repairs the in-band hole at 640 MHz and does not touch R-3.

## What this record does not deliver

- **1562 MHz.** N=64 and N=127 miscount at 1562 MHz at every corner on the repaired chain as on
  RECORD-001's (`corners/repair/maxfreq.csv`). R-3 stays open in #514.
- **The edge that fails inside XD0** at the new N=127 bound (the stage is measured, above), and
  XD1..XD5's modulus captures at top of band. #514.
- **Intermediate words.** At `mos_tt`/125 C and 640 MHz the campaign measured eight:
  N=65, 66, 68, 72, 80, 95, 96 and 126. The other 54 intermediate words were unmeasured.
  Only N=64 and N=127 were swept across frequency and corners.
- **Supply current** of the repaired chain, and the switching cost of XD0's MODOUT flop, which now
  follows `Q`. Not measured; #514 reports `VDD_DIV` current for the candidate it carries.
- **Layout, LVS and PEX** of `div23_cell_first`: #519.
- DR-016 is proposed, not ratified.
- Schematic-level only (not extracted); 3.3 V-band star plus the ±10 % supply points of RECORD-001.

## Batch job ids

`corners/batch-jobs.csv` carries every job (phase → job id, state). Per phase:

```
diag-resume3 (5 jobs, all collected):
  klt-sim-84c62cdaef5f klt-sim-a7bd1c5b2f4c klt-sim-6dee2ed18368 klt-sim-059362955bf5
  klt-sim-ae8106f259b2
repair (3 jobs, all collected):
  klt-sim-c3fd2a9afc9d klt-sim-af17b630d048 klt-sim-8a9ef9da3059
repair-coarse-w1 (21 jobs, all collected):
  klt-sim-d9de1da1bb0d klt-sim-ed626714769e klt-sim-fcf84795c299 klt-sim-7553c03177ac
  klt-sim-2e4c11f5c303 klt-sim-28152dd7e8c7 klt-sim-a25d6ea04ca9 klt-sim-7d26a340c48d
  klt-sim-0d5bccae7f51 klt-sim-1199d2601da5 klt-sim-b965201a9bd7 klt-sim-3ca6851c70d1
  klt-sim-e97ffe6994ec klt-sim-ffef3d4f3274 klt-sim-016dc7626eba klt-sim-4791f7402fec
  klt-sim-81e0fc7ba741 klt-sim-0b02e7645c8b klt-sim-b9c5f12a2749 klt-sim-9a568998ff14
  klt-sim-2e0fcabe2524
repair-coarse-w8 (15 jobs, all collected):
  klt-sim-9380149dfc76 klt-sim-ec36e6c16dd6 klt-sim-8fa778f7d581 klt-sim-a0cea3b56f67
  klt-sim-20f38ee84baa klt-sim-c76c37f45b18 klt-sim-f7d197e3b128 klt-sim-a1442eba2fe9
  klt-sim-c3ca0cc23b60 klt-sim-3d66e845501b klt-sim-ee7b6bdbb91b klt-sim-55a7086f8d8e
  klt-sim-d072879a363d klt-sim-1f8d71814d70 klt-sim-6b96c8a28117
repair-diag (1 jobs, all collected):
  klt-sim-90cc656a5ebe
repair-refine (4 jobs, all collected):
  klt-sim-099568a8fa6a klt-sim-c048326b046a klt-sim-26c97cbb2cb4 klt-sim-835e30368254
repair-firstfail-stages (1 jobs, all collected):
  klt-sim-95654b24bbf5
```

## Commands

From the repository root in Bash, set `PINNED` to the pinned `ihp-sg13cmos5l` tree with the
model and compiled OSDI files described above. The commands render requests in a fresh directory
and use the committed coarse measurements to reproduce the 54 refine decks.

```bash
bench=sim/sg13cmos5l-divider-max-frequency
dut=$bench/netlist-snapshots/divider_chain_repaired.spice
replay=$(mktemp -d)
out=$replay/repair
corners=$replay/corners
mkdir "$corners"

frozen=n127_mos_tt_125c_3v3_f0320_d,n127_mos_tt_125c_3v3_f0480_d
frozen+=,n127_mos_ss_125c_3v3_f0640_d,n127_mos_sf_125c_3v3_f0640_d,n95_mos_tt_125c_3v3_f0640_d
python3 -I "$bench/testbench/gen_maxfreq_requests.py" --pinned-pdk "$PINNED" \
    --outdir "$replay/frozen" diag --units "$frozen"

gen=(python3 -I "$bench/testbench/gen_maxfreq_requests.py" --pinned-pdk "$PINNED"
     --dut-snapshot "$dut" --outdir "$out")
"${gen[@]}" coarse
"${gen[@]}" repair
printf -v codes 'n%s_mos_tt_125c_3v3_f0640_d,' 65 66 68 72 80 95 96 126
"${gen[@]}" diag --units "${codes%,}"

cp "$bench/corners/repair/maxfreq-coarse.csv" "$corners/"
merge=(python3 -I "$bench/testbench/collect_maxfreq.py" --merge "$out"
       --manifestdir "$out" --outdircorners "$corners")
"${merge[@]}"
"${gen[@]}" refine --brackets "$out/brackets.json"
cmp "$out/refine.decks.sha256.csv" "$bench/testbench/maxfreq-repair/refine.decks.sha256.csv"

# Add the measured refine points only after generating the refine request.
cp "$bench/corners/repair/maxfreq-refine.csv" "$corners/"
"${merge[@]}"
cmp "$corners/max-freq-by-corner.csv" "$bench/corners/repair/max-freq-by-corner.csv"
python3 -I "$bench/testbench/diag_events.py" "$bench/corners/repair/waves-n127_mos_tt_125c_3v3_f0640_rw.csv.gz" \
    "$bench/corners/repair/waves-n127_mos_ss_125c_3v3_f0640_rw.csv.gz"
```

For a new batch run, replace each phase's `cp` above with the following two commands, setting
`phase=coarse` before generating the refine request and `phase=refine` afterwards. The original
campaign's job slices are listed under “Batch route and pool width”.

```bash
klt sim "$out/$phase.request.json" --backend batch --wait-for-capacity 600 \
    -o "$out/run-$phase" --format json --report-out "$out/$phase.report.json"
python3 -I "$bench/testbench/collect_maxfreq.py" "$out/run-$phase" "$out/$phase.report.json" \
    --phase "$phase" --manifestdir "$out" --outdircorners "$corners"
```

The first-fail stage units are the generator's `diag_meta` renderer (per-stage counts) called at
each corner's first failing frequency; their decks, request and deck sha256 list are committed as
`testbench/maxfreq-repair/firstfail.*`. The two pool-width repeats are committed as
`testbench/maxfreq-repair/coarse-pool-width8.report.json`. `python3 -B scripts/run_gates.py`
passes with this record.
