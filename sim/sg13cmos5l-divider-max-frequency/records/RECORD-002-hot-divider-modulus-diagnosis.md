# RECORD-002: hot-corner N=127 off-by-one at 640 MHz — first departing stage (XD0) and the measured modulus-launch mechanism, with the frequency / MOS-corner / temperature / code bracket

Issue #515. Part of #16 (row 3 context). Bench: `sim/sg13cmos5l-divider-max-frequency/`.

## What this record claims

This is the **diagnosis** half of #515, measured on the chain RECORD-001 characterised — the same
frozen DUT (`netlist-snapshots/divider_chain.spice`, byte-identical to the one behind
`corners/max-freq-by-corner.csv`). No design file changes here; the issue's fix criteria are not met
by this record ("What this record does not deliver").

1. At `mos_tt`/125 C/3.3 V, N=127, 640 MHz the first stage to leave the ideal cascade is **XD0**, the
   first `div23_cell`. Every scored FB period counts `ck=126` while `ck1..ck5, fb, divout` count
   `63, 31, 15, 7, 3, 1, 1` — the N=127 ideal. At stage 0, measured input count − 2 × measured output
   count is `126 − 126 = 0` where the commanded bit is `P0 = 1`: XD0 passes one un-swallowed cycle
   per FB period; every stage after it is exact. Waveform:
   `corners/waves-n127_mos_tt_125c_3v3_f0640_dw.csv.gz` (19 vectors, two XD1 cycles).
2. The mechanism, measured, is a **setup violation on XD0's MODOUT flop**. The modulus pulse has to
   travel CK edge → XD0's toggle flop (clk-to-Q) → XD1's MODOUT flop (clk-to-Q) → NAND2 → INV →
   XD0's MODOUT flop, and be captured one CK period after it was launched. At 125 C that chain is
   1.65 ns against a 1.5625 ns period: `dmodout` reaches the flop 0.09 ns **after** the edge that
   must sample it, the latch closes on a half-switched master node (peak 1.16 V against 2.99 V in
   the 27 C control), and the flop captures the pulse two CK periods late. With the intended
   capture edge at 0 ns, the hot capture edge is at +3.125 ns and MODOUT rises at +3.744 ns, after
   MODIN has de-asserted. In the 27 C control MODOUT rises at +0.451 ns from the intended edge.
   MODOUT and MODIN of XD0 are then never high together in the hot trace, so the swallow term (`nand3` → INV, node `t1`)
   never asserts, and the divide-by-3 cycle is lost: 126.
3. The bracket around the point: the off-by-one is **frequency-gated** (`mos_tt`/125 C is
   exact at 100 and 200 MHz and divides by 126 at 640 MHz), **temperature-gated** at `mos_tt`/640 MHz
   (exact at −40, 27, 60 and 85 C; 126 at 105 and 125 C), **corner-gated** at 125 C/640 MHz
   (`mos_ff` exact, `mos_fs` 126) and **code-specific**. The two measured words with `P0 = 1` lose
   one (N=65 → 64, N=127 → 126); the six measured `P0 = 0` words (66, 68, 72, 80, 96, 126) are exact.
   The final fleet report contains 17 completed units. Five bracket points remain open and the 27 C
   control comes from a local run of the same deck.
4. Three probes (four one-point runs) tie the failure to that chain alone: slowing it reproduces 126 at 27 C,
   doubling its gate widths does not fix 125 C (the flop clk-to-Q does not move), and a candidate
   that clocks XD1 one inverter earlier is exact at `mos_tt`/125 C but still 126 at `mos_ss`/125 C.

## Method

### Units

The generator's `diag` phase (`testbench/gen_maxfreq_requests.py`) renders 23 decks from the same
template, DUT, drive (80 ps edges, ~50 % duty), `.ic`, timestep (20 ps), reltol (0.001), `TSTOP` and
scoring window as RECORD-001, every unit with per-stage edge counts. The programming word is six bits
of `N − 64` (P5…P0); these words exist only in this phase — the coarse/refine grid, its bounds and
`corners/maxfreq.csv` are untouched. All units are at 3.3 V.

| Group | Units (suffix `_d` = per-stage counts, `_dw` = plus the 19-vector wave dump) |
| --- | --- |
| Step 1 | `n127_mos_tt_125c_3v3_f0640_dw` (the failing point) and its passing control `n127_mos_tt_27c_3v3_f0640_dw` |
| Frequency | N=127, `mos_tt`/125 C: 100, 200, 320, 480 MHz (640 MHz is the step-1 unit) |
| MOS corner | N=127, 125 C, 640 MHz: `mos_ss`, `mos_ff`, `mos_sf`, `mos_fs` |
| Temperature | N=127, `mos_tt`, 640 MHz: 60, 85, 105 C |
| Code | `mos_tt`/125 C, 640 MHz: N = 65, 66, 68, 72, 80, 96 (single-bit words), 95, 126 |
| 100 MHz controls | N=127 at 100 MHz and 125 C: `mos_tt` (`_d`), and RECORD-003's exact point `mos_ss` with this drive (`_d`) and with the functional deck's drive (`_dv`: 60 ps edges, pulse width 0.44·T, the `tb_div_func.sp.tmpl` source) |

Per-unit timeouts follow `TSTOP = 8·N/f + 20 ns` (900 s up to 1.7 µs, 1500–1800 s to 5.3 µs, 3000 s
for the 10.18 µs hundred-megahertz units), one unit per batch job and a stated whole-job bound of
3000 s (`batch.job_timeout_s`): a deck-list request's default bound is the serial sum of its decks'
timeouts, which this bracket's 900–3000 s span overflows.

### Wave probes and the event timing

The eight-vector stage dump of RECORD-001 omits the modulus path. The `_dw` units add eleven
probes of XD0 and XD1: `mod0` (MODIN of XD0 = MODOUT of XD1), `mod1`, `xd1_dmodout` (D of XD1's
MODOUT flop), `xd0_dmodout` (D of XD0's MODOUT flop = MODIN·Q), `xd0_nm` (its NAND), `modout0`
(MODOUT of XD0), `xd0_t1` (the swallow term), `xd0_dq` (D of the toggle flop) and the master and
slave nodes that launch MODOUT (`xd0_dffm_m`, `xd0_dffm_s`, `xd0_dffq_m`). The collector keeps
`[2N/f − T, 4N/f + T]` of the dump (two XD1 cycles, 400 ns = 20 000 rows at 20 ps) in
`corners/waves-<unit>.csv.gz`; `testbench/diag_events.py` reads the event timing back off that file:

| Column | Meaning (50 % crossings, ns) |
| --- | --- |
| `tcq_q0`, `tcq_mod1` | clk-to-Q of XD0's toggle flop (Q = `ck1`) and of XD1's MODOUT flop, from the CK edge that launches the pulse |
| `launch_chain` | CK edge → MODIN of XD0 rising = their sum |
| `to_edge` | MODIN rising → the next CK edge, the one that must sample `dmodout` (Q is still high there) |
| `dmod_in` | `dmodout` rising relative to that edge (positive = after the edge) |
| `m_cap` | XD0's MODOUT master node rising relative to the edge (positive = after it), or `none` |
| `modout0` | MODOUT of XD0 rising relative to MODIN falling (positive = launched after MODIN has ended) |
| `actual_ck`, `modout_ck` | CK edge immediately before MODOUT rises, and MODOUT rise, both relative to the intended capture edge |
| `swallow`, `q0_extra` | rising edges of the swallow term in the cycle; Q rising edges one period after the sampling edge (1 = the swallow edge was not suppressed) |

### Pinned PDK (staged, not resolved on the worker)

PDK ihp-sg13cmos5l revision 607e18d4bd9214a52575c194b4181ef449f9252f and PDK ihp-sg13g2 revision 5cccb161f7492697cfa52eb14dc03beb00bdca9e are the pins of `sim/README.md`. As in RECORD-001, the generator requires `--pinned-pdk DIR` and stages the pinned tree's `cornerMOShv.lib` closure (8 files) and three OSDI objects beside the decks; `testbench/maxfreq/staged_pdk.sha256.csv` is unchanged by this run — every staged byte is RECORD-001's. This worker's `~/share/pdk/ihp-sg13cmos5l` is the newer store install (`f7bca326…`, different MOS model cards), not the pin, so the pinned tree was materialised for this run from the legacy split repository `IHP-GmbH/ihp-sg13cmos5l` at commit `607e18d4` (exact-commit tarball, sha256 `a9f30df3b7c9e6eb12bd2fa5213651fa299841e9a39ed0c8f797ef99e0e8658e`) with its model-card and OSDI symlinks resolving into the sibling `ihp-sg13g2` release install (`~/share/pdk/ihp-sg13g2`, `.fetched-version` 0.3.0), whose 11 closure files are byte-identical to the committed manifest.

### Batch route

All 23 units were submitted through `klt sim maxfreq/diag.request.json --backend batch`. The
first submission (600 s capacity wait) completed 10 units and reported 13 `batch_no_capacity`
errors. The first resume (1500 s wait) brought the cumulative total to 16 completed units
and seven capacity errors. The second resume (900 s wait) added the 100 MHz functional-drive
control, bringing the total to 17 completed units and six capacity errors. The committed results
use those 17 fleet units and the local 27 C control. Five bracket points remain open. Job IDs are
in `corners/batch-jobs.csv` (rows `diag-attempt1`, `diag-resume1`, `diag-resume2`). The cumulative
reports are `testbench/maxfreq/diag-attempt1.report.json` through `diag-attempt3.report.json`. In
every collected fleet unit's `unit.json` the worker's own hash of each
staged include equals the pinned manifest's (`models/cornerMOShv.lib` `5a1f862d…`, `psp103.osdi`
`2e4299c4…`, …): the pinned bytes are what ran. Tools: ngspice-47 on the fleet (`engine_version` 47),
the submitting client was klt 0.10.8.dev181+g8f1595df284f.

Per-unit deck sha256: `testbench/maxfreq/diag.decks.sha256.csv`.

## Step 1 — first departing stage at mos_tt/125 C / N=127 / 640 MHz

| Point | Unit | N | word | verdict | CK edges per scored FB period | per scored period: ck/ck1/ck2/ck3/ck4/ck5/fb/divout | DIVOUT period ÷ CK period | engine s |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `mos_tt`/125 C, 640 MHz — **the failing point**, wave unit | `n127_mos_tt_125c_f0640_dw` | 127 | `111111` | miscount: **divides by 126** | 126 126 126 126 126 | 126/63/31/15/7/3/1/1 | 125.9968–126.0013 | 319 |
| `mos_tt`/27 C, 640 MHz — passing control, wave unit (local run) | `n127_mos_tt_27c_f0640_dw` | 127 | `111111` | exact: exact | 127 127 127 127 127 | 127/63/31/15/7/3/1/1 | 126.9952–127.0022 | 327 |
| ideal cascade for N=127, `c_{k+1} = (c_k − P_k)/2` | — | 127 | `111111` | — | `127×5` | 127/63/31/15/7/3/1/1 | 127.000 | — |

The 27 C control's dump is a local single-unit run of the same committed deck (one `ngspice -b`, ngspice-47p1 on this worker, the staged pinned bytes): its fleet shard ended `batch_no_capacity` on every attempt. The failing point's dump is the fleet unit's.

From CK1 down the cascade is exactly the N=127 ideal (`c_{k+1} = (c_k − P_k)/2` with every `P_k = 1`:
`127, 63, 31, 15, 7, 3, 1`), so the departure sits between CKIN and CK1: inside XD0, whose input count is
one short of what its output count and its commanded bit require. The two XD1 cycles of each dump are
identical to the picosecond:

| `diag_events.py` on `waves-n127_mos_tt_125c_3v3_f0640_dw.csv.gz` | `mos_tt`/125 C (failing) | `mos_tt`/27 C control (`waves-n127_mos_tt_27c_3v3_f0640_dw.csv.gz`) |
| --- | --- | --- |
| `tcq_q0` / `tcq_mod1` | +0.689 / +0.696 | +0.554 / +0.559 |
| `launch_chain` (CK edge → MODIN of XD0) | +1.385 | +1.113 |
| `to_edge` (MODIN → sampling edge) | +0.177 | +0.449 |
| `dmod_in` (`dmodout` at the flop, + = after the edge) | **+0.091** | **−0.233** |
| master node `xd0_dffm_m`: peak before the latch closes | **1.16 V at +0.22 ns** | **2.99 V at +0.06 ns** |
| `m_cap` | +2.695 (at the later capture) | −0.175 |
| MODIN of XD0 pulse width | 3.235 ns (2.07 periods) | 4.766 ns (3.05 periods) |
| `modout0` (MODOUT launched relative to MODIN ending) | +0.687 (after) | −3.866 (3.87 ns before MODIN ends) |
| `actual_ck` (capture CK edge relative to intended edge) | **+3.125** | **0.000** |
| `modout_ck` (MODOUT rise relative to intended edge) | **+3.744** | **+0.451** |
| `swallow` / `q0_extra` | **0 / 1** | **1 / 0** |

## Mechanism, as measured

A `div23_cell` divides by 3 for one cycle when its swallow term `t1 = MODIN · P · MODOUT` is high
at the CK edge where Q would rise from 0; MODOUT is the stage's own MODIN re-timed by
`dmodout = MODIN · Q`, captured by the MODOUT flop at a CK edge where Q is still high. For XD0 the
pulse arrives from XD1 on a Q rise of XD0, so the only capture edge that leaves the swallow term
ready in time is the **next** CK edge, one period later. What that edge has to see, at 125 C:

- CK edge → Q of XD0: 0.689 ns (`dff_tg_hv` clk-to-Q: two internal clock-buffer inverters, the
  slave transmission gate, two inverters).
- Q of XD0 → MODOUT of XD1 (= MODIN of XD0): 0.696 ns more — the same flop delay again, because
  XD1's MODOUT flop is clocked by Q of XD0. The pulse is launched 1.385 ns after the CK edge,
  0.177 ns before the edge that must capture it.
- MODIN of XD0 → `dmodout`: NAND2 + INV, 0.269 ns. `dmodout` crosses VDD/2 at **+0.091 ns**, after
  the CK edge; its pulse is 0.858 ns wide and ends before the next edge.
- The MODOUT flop's master node is driven from `dmodout` through the input transmission gate and
  reaches 1.16 V when the input gate closes at +0.22 ns; the latch resolves to 0. (At 27 C the same
  node is at 2.99 V by +0.06 ns.)
- The flop captures the pulse at the next Q-high edge, +3.125 ns from the intended edge
  (two 1.5625 ns CK periods). MODOUT rises 0.619 ns after that edge, at +3.744 ns from the
  intended edge and 0.687 ns after MODIN has gone low. `t1` has no rising edge in the cycle. Q of XD0
  rises at the edge that should have been swallowed (`q0_extra = 1`) and MODIN of XD0 ends 2.07
  periods after it began instead of 3.05: XD0 divided that cycle by 2, not 3.

One lost swallow per FB period is one clock edge per FB period: `127 → 126`. Because XD0 is the
only stage whose modulus launch has to fit a single CKIN period (stage k ≥ 1 gets a full period of
`Q_{k−1}` — two CKIN periods at k = 1 and ≥ 4 beyond), nothing downstream is disturbed, which is
what the cascade shows.

## Step 2 — the bracket

Verdicts are RECORD-001's (`exact` = ≥ 4 scored FB periods, all == N). "Divides by x" is the
flat count of every scored FB period. The ratio column in each table gives the range over the
five DIVOUT periods fully inside the same scoring window.

### Frequency (`mos_tt`/125 C, N=127)

| Point | Unit | N | word | verdict | CK edges per scored FB period | per scored period: ck/ck1/ck2/ck3/ck4/ck5/fb/divout | DIVOUT period ÷ CK period | engine s |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `mos_tt`/125 C, 100 MHz | `n127_mos_tt_125c_f0100_d` | 127 | `111111` | exact: exact | 127 127 127 127 127 | 127/63/31/15/7/3/1/1 | 127.0005 | 1304 |
| `mos_tt`/125 C, 200 MHz | `n127_mos_tt_125c_f0200_d` | 127 | `111111` | exact: exact | 127 127 127 127 127 | 127/63/31/15/7/3/1/1 | 127.0000 | 756 |
| *(320 and 480 MHz: not run — fleet capacity)* | — | | | | | | | |
| `mos_tt`/125 C, 640 MHz | `n127_mos_tt_125c_f0640_dw` | 127 | `111111` | miscount: **divides by 126** | 126 126 126 126 126 | 126/63/31/15/7/3/1/1 | 125.9968–126.0013 | 319 |

### MOS corner (125 C, N=127, 640 MHz)

| Point | Unit | N | word | verdict | CK edges per scored FB period | per scored period: ck/ck1/ck2/ck3/ck4/ck5/fb/divout | DIVOUT period ÷ CK period | engine s |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `mos_ff`/125 C, 640 MHz | `n127_mos_ff_125c_f0640_d` | 127 | `111111` | exact: exact | 127 127 127 127 127 | 127/63/31/15/7/3/1/1 | 126.9952–127.0016 | 306 |
| `mos_fs`/125 C, 640 MHz | `n127_mos_fs_125c_f0640_d` | 127 | `111111` | miscount: **divides by 126** | 126 126 126 126 126 | 126/63/31/15/7/3/1/1 | 125.9968–126.0000 | 308 |
| *(`mos_ss`, `mos_sf`: not run — fleet capacity)* | — | | | | | | | | |
| `mos_tt`/125 C, 640 MHz | `n127_mos_tt_125c_f0640_dw` | 127 | `111111` | miscount: **divides by 126** | 126 126 126 126 126 | 126/63/31/15/7/3/1/1 | 125.9968–126.0013 | 319 |

### Temperature (`mos_tt`, N=127, 640 MHz)

| Point | Unit | N | word | verdict | CK edges per scored FB period | per scored period: ck/ck1/ck2/ck3/ck4/ck5/fb/divout | DIVOUT period ÷ CK period | engine s |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| -40 C (RECORD-001 coarse unit) | `n127_mos_tt_m40c_f0640` | 127 | `111111` | exact: exact | 127 127 127 127 127 | — | — | 301 |
| 27 C (RECORD-001 coarse unit) | `n127_mos_tt_27c_f0640` | 127 | `111111` | exact: exact | 127 127 127 127 127 | — | — | 266 |
| 60 C | `n127_mos_tt_60c_f0640_d` | 127 | `111111` | exact: exact | 127 127 127 127 127 | 127/63/31/15/7/3/1/1 | 126.9971–127.0016 | 392 |
| 85 C | `n127_mos_tt_85c_f0640_d` | 127 | `111111` | exact: exact | 127 127 127 127 127 | 127/63/31/15/7/3/1/1 | 126.9952–127.0016 | 309 |
| 105 C | `n127_mos_tt_105c_f0640_d` | 127 | `111111` | miscount: **divides by 126** | 126 126 126 126 126 | 126/63/31/15/7/3/1/1 | 125.9994–126.0032 | 314 |
| 125 C | `n127_mos_tt_125c_f0640_dw` | 127 | `111111` | miscount: **divides by 126** | 126 126 126 126 126 | 126/63/31/15/7/3/1/1 | 125.9968–126.0013 | 319 |

### Code (`mos_tt`/125 C, 640 MHz)

| Point | Unit | N | word | verdict | CK edges per scored FB period | per scored period: ck/ck1/ck2/ck3/ck4/ck5/fb/divout | DIVOUT period ÷ CK period | engine s |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| N=64 (RECORD-001 coarse unit) | `n64_mos_tt_125c_f0640` | 64 | `000000` | exact: exact | 64 64 64 64 64 | — | — | 150 |
| N=65 | `n65_mos_tt_125c_f0640_d` | 65 | `000001` | miscount: **divides by 64** | 64 64 64 64 64 | 64/32/16/8/4/2/1/1 | 64.0000 | 162 |
| N=66 | `n66_mos_tt_125c_f0640_d` | 66 | `000010` | exact: exact | 66 66 66 66 66 | 66/33/16/8/4/2/1/1 | 66.0000 | 166 |
| N=68 | `n68_mos_tt_125c_f0640_d` | 68 | `000100` | exact: exact | 68 68 68 68 68 | 68/34/17/8/4/2/1/1 | 68.0000 | 172 |
| N=72 | `n72_mos_tt_125c_f0640_d` | 72 | `001000` | exact: exact | 72 72 72 72 72 | 72/36/18/9/4/2/1/1 | 72.0000 | 183 |
| N=80 | `n80_mos_tt_125c_f0640_d` | 80 | `010000` | exact: exact | 80 80 80 80 80 | 80/40/20/10/5/2/1/1 | 80.0000 | 206 |
| N=95 | *(not run — fleet capacity)* | 95 | `011111` | | | | | |
| N=96 | `n96_mos_tt_125c_f0640_d` | 96 | `100000` | exact: exact | 96 96 96 96 96 | 96/48/24/12/6/3/1/1 | 96.0000–96.0013 | 239 |
| N=126 | `n126_mos_tt_125c_f0640_d` | 126 | `111110` | exact: exact | 126 126 126 126 126 | 126/63/31/15/7/3/1/1 | 125.9968–126.0013 | 306 |
| N=127 | `n127_mos_tt_125c_f0640_dw` | 127 | `111111` | miscount: **divides by 126** | 126 126 126 126 126 | 126/63/31/15/7/3/1/1 | 125.9968–126.0013 | 319 |

### 100 MHz controls and the reconciliation with RECORD-003 / RECORD-004

`sg13cmos5l-divider-nrange-retiming` RECORD-003 reports N=127 exact (127.000) at `mos_ss`/125 C and
`mos_ff`/−40 C in its 100 MHz functional bench. This bench reproduces the `mos_ss`/125 C point:
`n127_mos_ss_125c_3v3_f0100_d` is `exact` (`127×5`) and RECORD-003's own score — a DIVOUT period over
a clock period — is 127.0005 in all five settled DIVOUT periods (`divout_ratio` in
`corners/edges_n127_mos_ss_125c_3v3_f0100_d.json`). The `mos_tt`/125 C trace at 100 MHz gives
the same ratio and five FB counts of 127. The two benches agree on exact division at their
shared `mos_ss`/125 C operating point. Within this bench, the `mos_tt`/125 C sweep establishes
frequency dependence with the drive shape held fixed. This record reproduces the
`mos_ss`/125 C point. RECORD-003's `mos_ff`/−40 C point is outside this comparison.

| Drive at `mos_ss`/125 C/100 MHz | Unit suffix | CK edges per scored FB period | Settled DIVOUT period ÷ CK period |
| --- | --- | --- | --- |
| 80 ps edges, ~50% duty | `_f0100_d` | 127 127 127 127 127 | 127.0005 |
| 60 ps edges, 0.44·T pulse width | `_f0100_dv` | 127 127 127 127 127 | 127.0004 |

Both drive shapes give exact division at this operating point.

## Causal and candidate probes (local, one operating point each)

Host policy keeps corner grids on the fleet and allows a single-corner debug probe locally. Each
probe below is one operating point, one `ngspice -b` on this worker (ngspice-47p1) on the staged
pinned models, using the committed `_dw` wave deck of that point with only the DUT `.include`
replaced by a variant netlist derived from the frozen snapshot. The table transcribes local
probe results. The two committed wave dumps cover the frozen DUT. The P1–P3 variant netlists
and raw dumps are unavailable in this checkout, so the table's probe timings are provisional.

| Probe (DUT delta) | Point | Verdict | `launch_chain` | `dmod_in` | master peak | Reading |
| --- | --- | --- | --- | --- | --- | --- |
| P1 — path drivers 0.5× (in every `dff_tg_hv` the slave inverters `XIS`, `XBQ`; in every `div23_cell` `XN2`, `XI2`: pmos 2.5 µm, nmos 1 µm, l = 0.5 µm) | `mos_tt`/27 C, N=127, 640 MHz — **exact on the committed chain** | **126** | +1.310 | +0.053 | 1.56 V | Slowing only this chain produces the same off-by-one at a corner that otherwise passes: the chain's delay is sufficient to cause it. |
| P2 — the same four gates 2× (pmos 10 µm, nmos 4 µm) | `mos_tt`/125 C, N=127, 640 MHz | **126** | +1.404 | +0.064 | 1.79 V | The flop clk-to-Q does not move (0.689 → 0.700, 0.696 → 0.704): it is set by the flop's internal clock buffer and pass gates, not by these drivers. Gate-width sizing of the launch path is not the lever. |
| P3 — XD1's two flops clocked from XD0's slave inverted node (`QN`, one inverter before Q); `dff_tg_hv` loses `XICLK` in XD1 | `mos_tt`/125 C, N=127, 640 MHz | **exact** `127×5` | +1.231 | −0.057 | 2.44 V | One inverter of saving closes the hot point, by 0.057 ns. |
| P3, same DUT | `mos_ss`/125 C, N=127, 640 MHz | **126** | +1.403 | +0.127 | 0.57 V | …but not the slow hot corner: the candidate is 0.127 ns late there. A fix needs more than this tap. |

## Reading the bracket

- **Frequency.** At `mos_tt`/125 C, N=127 is exact at 100 and 200 MHz and loses one edge per FB
  period at 640 MHz, with the downstream cascade at the N=127 ideal in both states. The onset
  is bracketed by 200 MHz and 640 MHz, with 320 and 480 MHz outstanding. In RECORD-001's
  `corners/maxfreq.csv`, the sampled 640, 704, 768 and 832 MHz points all count 126 in every
  scored FB period. At 896 MHz the counts are 137, 136, 137, 136.
- **Temperature and corner move the same chain.** At `mos_tt`/640 MHz the swallow survives to 85 C
  and is lost by 105 C; at 125 C/640 MHz it survives at `mos_ff` and is lost at `mos_fs` and
  `mos_tt`. The two wave dumps give the size of the temperature term: 27 → 125 C lengthens each
  clk-to-Q from 0.55 to 0.69 ns (+24 %) and moves `dmodout`'s arrival from 0.233 ns before the
  capture edge to 0.091 ns after it.
- **The counts implicate the weight-1 bit.** A `P0 = 1` word needs one XD0 swallow per FB period
  (`N − 2·c1 = 1`), and a `P0 = 0` word needs none. At the hot point, N=65 → 64 and N=127 → 126,
  while N = 66, 68, 72, 80, 96, 126 and RECORD-001's N=64 are exact. This pattern predicts a
  loss of one for other odd words and exact division for even words at this point. N=65 and N=127
  are the measured odd words.
- **The margin at 27 C is small.** `dmodout` arrives 0.233 ns before its capture edge; a 15 % slower
  launch chain would consume that (P1 does it by halving the drivers). RECORD-001's nominal-corner
  N=127 bound (752 MHz) and this diagnosis are the same limit seen from two sides.
- **For the fix.** The two flop delays are 89 % of the budget at 125 C and do not respond to gate
  width (P2); the lever is the flop's clk-to-Q itself or the number of flop delays on the path. P3
  removes one inverter and closes `mos_tt`/125 C by 0.057 ns but is still 0.127 ns late at
  `mos_ss`/125 C: #514's front-end redesign should carry the fix, and its acceptance should include
  the P3-style event timing at `mos_ss`/125 C, not only the hot `mos_tt` point.

## What this record does not deliver

- **The fix.** No schematic, netlist or layout changes; `spec/target-spec.md` row 3 and its
  citation are untouched. #515's fix criteria (N=64/127 exact at 640 MHz on all 9 corners of a fixed
  chain, no bound lower than RECORD-001's, regenerated `max-freq-by-corner.csv`) stay open, and
  #514 owns the structural front-end redesign that should carry it. The requirement this record
  hands that work: MODIN of XD0 must be valid at XD0's MODOUT flop **before** the capture edge by
  more than the latch's own closure margin at `mos_ss`/125 C. The reported +0.127 ns arrival
  and divide-by-126 result at 640 MHz apply to the P3 variant. The frozen DUT's slow/hot unit
  returned `batch_no_capacity`.
- **Five bracket points remain open** following `batch_no_capacity` in all three reports:
  `n127_mos_sf_125c_f0640_d`, `n127_mos_ss_125c_f0640_d`, `n127_mos_tt_125c_f0320_d`, `n127_mos_tt_125c_f0480_d`, `n95_mos_tt_125c_f0640_d`.
  These are the 320 and 480 MHz frequency points, the `mos_ss` and `mos_sf` points at
  125 C/640 MHz, and N=95.
- Waveform evidence exists only at the two 640 MHz `mos_tt` points; the other bracket points are
  per-stage edge counts (`.meas`), which locate the stage but not the internal event timing.
- The bracket is 3.3 V only and at the listed points: it bounds where the 126 appears (between the highest exact and the
  lowest failing point probed on each axis: 200 and 640 MHz at `mos_tt`/125 C, 85 and 105 C at
  `mos_tt`/640 MHz) but does not resolve those boundaries further. The supply corners of
  RECORD-001's star (2.97 V/3.63 V) were not probed.
- The probes P1–P3 are one-point local runs, not a swept candidate: P3 passing at one corner is not
  a fix result and says nothing about its other 8 corners, its N=64 limit, or its layout.

## Commands

```
PINNED=<ihp-sg13cmos5l checkout at the PDK-PIN, model symlinks resolving into a sibling ihp-sg13g2 tree at its pin>
python3 -I sim/sg13cmos5l-divider-max-frequency/testbench/gen_maxfreq_requests.py --pinned-pdk $PINNED diag
klt sim sim/sg13cmos5l-divider-max-frequency/testbench/maxfreq/diag.request.json --backend batch \
    --wait-for-capacity 600 -o <run-diag> --format json --report-out <diag.report.json>
# if shards end batch_no_capacity: the same command with --resume on the same -o
```

To reconstruct the 18 measured rows, set `FLEET_RUN` to the original run directory containing the
unit artifacts corresponding to the cumulative `diag-attempt3.report.json`. Collect its 17 passing
units and the 27 C unit from a separate local run of the committed deck, with the pinned closure
staged by the generator above. Run these commands from the repository root. A fresh run's duration
and engine version reflect the engine used for that run.

```bash
bench="$PWD/sim/sg13cmos5l-divider-max-frequency"
repro=$(mktemp -d)
control=n127_mos_tt_27c_3v3_f0640_dw
mkdir "$repro/corners"
ln -s "$bench/testbench/maxfreq/decks" "$repro/decks"
jq --arg uid "$control" \
    '.backend = "local" | del(.batch) | .decks |= map(select(.id == $uid))' \
    "$bench/testbench/maxfreq/diag.request.json" > "$repro/local.request.json"
klt sim "$repro/local.request.json" --backend local -o "$repro/local" \
    --format json --report-out "$repro/local.report.json"
jq '.units |= map(select(.status == "pass"))' \
    "$bench/testbench/maxfreq/diag-attempt3.report.json" > "$repro/fleet-passed.report.json"
python3 -I "$bench/testbench/collect_maxfreq.py" "$FLEET_RUN" "$repro/fleet-passed.report.json" \
    --phase diag --outdircorners "$repro/corners"
python3 -I "$bench/testbench/collect_maxfreq.py" "$repro/local" "$repro/local.report.json" \
    --phase diag --outdircorners "$repro/corners"
```

The resulting `maxfreq-diag.csv` has 18 rows in fleet-then-local order. Compare the rows by unit ID. If a later fleet report still lists the 27 C unit as `batch_no_capacity`,
the collector preserves the completed local evidence already in the destination.

The timing tables can be checked directly from the committed dumps.

```bash
python3 -I sim/sg13cmos5l-divider-max-frequency/testbench/diag_events.py \
    sim/sg13cmos5l-divider-max-frequency/corners/waves-n127_mos_tt_125c_3v3_f0640_dw.csv.gz \
    sim/sg13cmos5l-divider-max-frequency/corners/waves-n127_mos_tt_27c_3v3_f0640_dw.csv.gz
```
