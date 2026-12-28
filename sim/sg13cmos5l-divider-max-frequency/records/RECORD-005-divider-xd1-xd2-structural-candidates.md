# RECORD-005: XD1 is the band-top limit of the XD0-only candidates; front ends converted through XD2 divide exactly for N=127 at 1562 MHz at 8 of 9 corners (dynamic transmission-gate flops) and 6 of 9 (TSPC), and the remaining corners fail in XD0

Issue #514. Part of #16 (row 3 context). Bench: `sim/sg13cmos5l-divider-max-frequency/`. Continues RECORD-004
(the XD0 structural screen). Decision record: DR-012, which carries an appended update.

## What this record claims

1. **The N=127 band-top miscounts of RECORD-004 are a missed swallow in XD1, not a loss inside XD0.** Read per FB
   period, `swallows(XD_i) = ck_i - 2 * ck_(i+1)`, every scored 125 of `dynamic_tg` and `tspc` is
   `XD0..XD4 = 1, 0, 1, 1, 1`: XD0, XD2, XD3 and XD4 swallow once and XD1 never does. XD1 swallows only at the
   three corners where the committed flop's clk->Q on `ck2` is 571 ps or less (`mos_tt`/-40 C, `mos_ff`,
   `mos_tt`/3.63 V) and never where it is 602 ps or more. `mod1`, XD2's modulus register, is the output of the
   same committed flop clocked by `ck2`: at the corners where XD1 fails it reaches XD1's modulus register at
   least 1204 ps (two such flop delays) after the `ck1` edge that opened its window, before a NAND2 and an
   inverter, against the 1280 ps `ck1` period. RECORD-004 read `ck1` as the first count to depart; `ck1 = 62`
   under a 125 is the shorter period, not an XD0 error.
2. **Converting XD1 and XD2 as well closes N=127 at 1562 MHz at 8 of 9 corners** for the dynamic
   transmission-gate flop (`dynamic_tg_xd2`, batch fleet, 5 scored periods each, cascade `127/63/31/15/7/3/1`).
   N=64 stays exact at 640 and 1562 MHz at all 9 corners. `mos_tt`/125 C fails at both ends.
3. **The TSPC front end through XD2 (`tspc_xd2`) keeps the whole floor**: both codes exact at 640 MHz at all 9
   corners. At 1562 MHz, N=64 is exact at all 9 corners and N=127 at 6; `mos_ss`/27 C, `mos_tt`/125 C and
   `mos_tt`/2.97 V count 128 with `XD0..XD4 = 2, 1, 1, 1, 1`: XD1 now swallows and XD0 swallows twice.
4. **The remaining failures are in XD0, by two mechanisms measured on modulus-path dumps.** With the dynamic
   transmission-gate flop at 125 C, the toggle loop does not settle within the CK period and XD0 settles into a
   three-period limit cycle (2.3 T and 3.7 T between its rising edges, 49 to 59 "swallows" per period). With the
   TSPC flop at the slow corners, XD0's modulus register `net1` misses zeros: its D falls after the CK-low phase
   has ended, too late for the precharge a zero needs, so `net1` stays high for up to 10 CK periods, through
   the CK edge at which `mod0` is still high, and XD0 suppresses a second toggle.
5. **The dynamic transmission-gate flop is numerically marginal at 125 C.** The same deck bytes give different
   verdicts on the fleet worker and on this host's replay: N=64 at 1562 MHz is exact on the fleet and 96/66/96
   locally, N=127 at 640 MHz is 96/66/96 on the fleet and exact locally. A design whose verdict depends on the
   machine is not a candidate for row 3.
6. **Retimed FB capture at 1562 MHz** is reported per corner and polarity for both converted designs (tables
   below) on the unchanged `XFRT`: both polarities capture at k+1 at `mos_tt`/27 C, `mos_sf`, `mos_fs` and
   -40 C, at k+2 at `mos_ss`/27 C and 125 C, and at `mos_ff` and 3.63 V the rising edges capture at k+1 while
   the falling edges capture at k+2, the boundary RECORD-004 placed at the retimer.
7. **Local single-unit diagnostics only (not scored):** an XD0 with the TSPC toggle flop, the keeper-less
   transmission-gate modulus flop and a one-transmission-gate modulus launch (`tspc_mstg_xd2`) is exact at five
   local hot-corner units: N=127 at 1562 MHz at `mos_ss`/27 C, `mos_tt`/2.97 V and `mos_tt`/125 C, the three
   corners where `tspc_xd2` counts 128, and both codes at 640 MHz and 125 C. Two further XD0 variants are
   measured out locally: a transmission-gate flop with clocked feedback keepers is too slow (353), and the
   transmission-gate launch alone does not repair the TSPC modulus register (still 128).

Spec row 3 is unchanged: no design divides exactly for every N at 1562 MHz at all 9 corners, and no per-corner
brackets are measured in this record.

## Method

### Reading the committed evidence again

`testbench/frontends/swallow_evidence.py EDGES_JSON [WAVES]` prints, for every scored FB period of a collected
unit, the per-stage swallow vector `ck_i - 2 * ck_(i+1)` from the `stage_counts` RECORD-004 already committed,
and with a wave dump the clk->Q of each stage output after its own clock. Run on RECORD-004's 18 N=127 1562 MHz
units of `dynamic_tg` and `tspc` it needs no new simulation.

### The DUTs

`testbench/gen_frontend_dut.py` renders every candidate from
`netlist-snapshots/divider_chain_swallow_sized.spice`, the byte-identical snapshot of the committed
`design/sg13cmos5l/netlist/divider_chain.spice`. A `_xd2` topology replaces XD0's NAND3/inverter/NOR2 swallow
path with one static AOI31 and both its flops with the candidate flop, as in RECORD-004, and converts XD1 and
XD2 the same way as a new `div23_cell_fast` (same AOI31 next-state equation, both flops replaced, launch path
`XN2`/`XI2` at the committed unit widths). XD3 to XD5 and `XFRT` are the committed cells. The registered
modulus and all six programming bits are untouched. The three RECORD-004 topologies re-render byte-identical.

| Design | XD0 flops | XD0 swallow gate | XD0 launch | XD1, XD2 | Snapshot | sha256 |
| --- | --- | --- | --- | --- | --- | --- |
| `dynamic_tg_xd2` | dynamic transmission-gate master/slave, no keepers | `swallow_aoi31`, unit | DR-018 NAND2/inverter | `div23_cell_fast`, same flop | `divider_chain_dynamic_tg_xd2.spice` | `61ad9c6c9f1157f6…` |
| `tspc_xd2` | positive-edge TSPC | `swallow_aoi31`, unit | DR-018 NAND2/inverter | `div23_cell_fast`, same flop | `divider_chain_tspc_xd2.spice` | `3d9b3b0e5d74cfbb…` |
| `tspc_mstg_xd2` (local only) | toggle TSPC, modulus dynamic transmission-gate | `swallow_aoi31`, unit | `and_tg`: one transmission gate | `div23_cell_fast`, TSPC | `divider_chain_tspc_mstg_xd2.spice` | `20cdd1b3a0dcabe2…` |
| `tspc_tgl_xd2` (local only) | as `tspc_xd2` | `swallow_aoi31`, unit | `and_tg` | `div23_cell_fast`, TSPC | `divider_chain_tspc_tgl_xd2.spice` | `b7b45636d0050c49…` |
| `tg_static_xd2` (local only) | transmission-gate flop with clocked feedback keepers | `swallow_aoi31_2x` | `and_tg` | `div23_cell_fast`, same flop | `divider_chain_tg_static_xd2.spice` | `c58d1692d0623882…` |

### The screens

The generator's `detail` phase as in RECORD-004: 36 units per design, N=64 and N=127 at 640 and 1562 MHz across
the 9-point star, one shard per design running the units eight at a time on a 16-vCPU spot worker inside a
3000 s bound. The decks do not depend on the DUT (`136084ed…` for `n64_mos_tt_27c_3v3_f1562_detail`).

The new `mech` phase is the swallow-timing evidence: N=127 at 1562 MHz at the 9 corners plus both codes at
`mos_tt`/125 C/640 MHz, 11 units, with per-stage counts and a two-FB-period dump of 22 vectors: the stage
nodes, `mod0`, `mod1`, `mod2`, XD0's one-shot `net1`, the `dq` and `dmodout` of XD0 to XD2 and the two XD0
flops' state nodes `m` and `s`. Every node exists in the committed chain and in each candidate.

### Local replays

Host policy keeps grids on the fleet; single units may run locally. Each local unit here is one `klt sim
--backend local` run of one rendered deck, used as a debug probe or to replay one fleet unit. They are listed
in [`../../corners/frontends/xd2-local.csv`](../../corners/frontends/xd2-local.csv) with the staged DUT and
deck hashes and are never part of a scored result. Two replays of RECORD-004 units at 27 C and 125 C reproduce
the fleet's counts and its `vdd_div_draw_a` to the last digit, so a local and a fleet verdict that differ on one
deck are a property of that operating point, not of the replay.

## Results

### Swallows per FB period at 1562 MHz, N=127, from RECORD-004's units

`XD0..XD4` is the per-stage swallow vector of every scored period. `Q1 clk->Q` is the rise of `ck2` after the
`ck1` edge that launched it (min/median/max).

| Corner | `dynamic_tg`: count, XD0..XD4, Q1 clk->Q | `tspc`: count, XD0..XD4, Q1 clk->Q |
| --- | --- | --- |
| `mos_tt`/27 C/3.3 V | 125, `1,0,1,1,1`, 603/616/617 ps | 125, `1,0,1,1,1`, 604/620/621 ps |
| `mos_ss`/27 C/3.3 V | 126, `2,0,1,1,1`, 677/707/708 ps | 126, `2,0,1,1,1`, 677/716/717 ps |
| `mos_ff`/27 C/3.3 V | 128, `2,1,1,1,1`, 548/554/556 ps | 128, `2,1,1,1,1`, 548/556/557 ps |
| `mos_sf`/27 C/3.3 V | 125, `1,0,1,1,1`, 602/612/613 ps | 125, `1,0,1,1,1`, 602/617/617 ps |
| `mos_fs`/27 C/3.3 V | 125, `1,0,1,1,1`, 608/624/626 ps | 125, `1,0,1,1,1`, 609/628/629 ps |
| `mos_tt`/-40 C/3.3 V | **127**, `1,1,1,1,1`, 524/525/526 ps | **127**, `1,1,1,1,1`, 521/526/527 ps |
| `mos_tt`/125 C/3.3 V | 128, `4,0,1,1,1`, 747/791/878 ps | 126, `2,0,1,1,1`, 742/804/804 ps |
| `mos_tt`/27 C/2.97 V | 125, `1,0,1,1,1`, 661/686/699 ps | 125, `1,0,1,1,1`, 663/695/695 ps |
| `mos_tt`/27 C/3.63 V | 128, `2,1,1,1,1`, 559/567/569 ps | 128, `2,1,1,1,1`, 559/569/571 ps |

Both flops give the same vector at every corner, so the XD0 flop does not decide it. XD1's swallow needs
`mod1` at a `ck1` sampling edge that also sees Q1 high, one `ck1` period after the `ck2` rise that set `mod1`.
A local replay of `dynamic_tg` at `mos_tt`/27 C with the `mech` probes shows the timing: `ck2` rises 240 ps
after a CK rise, `mod1` rises 560 ps later (160 ps after the next CK rise) and the `ck1` sampling edge on that
CK rise is at 264 ps, so `dmodout1` has 104 ps to cover a NAND2 and an inverter and is not valid there. The
next `ck1` edge sees Q1 low. The one-shot `mod0` is set only at the third `ck1` edge after the `ck2` rise, by
a capture for which `mod1` fell 26 ps earlier, so it is high only while `mod1` is low. `ck2` never shows a
swallow and the unit counts 125 with the fleet's current.

The XD0 column of the same table is RECORD-004's other open point, at the fast and hot corners: XD0 swallows
twice (`2`) wherever `Q1` is slow enough for XD1 to swallow or at 125 C, four times at 125 C with the dynamic
flop. It is XD0's release path, and it is what limits the converted designs next.

### Verdicts at the four endpoints (batch fleet)

Each cell is `exact` (every scored FB period counts N) or the miscount with `ck/ck1` of every scored period.
Per-unit lists are in the `edges_*.json`.

`dynamic_tg_xd2`, job `klt-sim-a48422d343b7`:

| Corner | N=64 @ 640 MHz | N=127 @ 640 MHz | N=64 @ 1562 MHz | N=127 @ 1562 MHz |
| --- | --- | --- | --- | --- |
| `mos_tt`/27 C/3.3 V | exact | exact | exact | exact |
| `mos_ss`/27 C/3.3 V | exact | exact | exact | exact |
| `mos_ff`/27 C/3.3 V | exact | exact | exact | exact |
| `mos_sf`/27 C/3.3 V | exact | exact | exact | exact |
| `mos_fs`/27 C/3.3 V | exact | exact | exact | exact |
| `mos_tt`/-40 C/3.3 V | exact | exact | exact | exact |
| `mos_tt`/125 C/3.3 V | exact | miscount (96/33) | exact | miscount (185/63, 179/63, 175/63) |
| `mos_tt`/27 C/2.97 V | exact | exact | exact | exact |
| `mos_tt`/27 C/3.63 V | exact | exact | exact | exact |

`tspc_xd2`, job `klt-sim-9833a609bc7a`:

| Corner | N=64 @ 640 MHz | N=127 @ 640 MHz | N=64 @ 1562 MHz | N=127 @ 1562 MHz |
| --- | --- | --- | --- | --- |
| `mos_tt`/27 C/3.3 V | exact | exact | exact | exact |
| `mos_ss`/27 C/3.3 V | exact | exact | exact | miscount (128/63) |
| `mos_ff`/27 C/3.3 V | exact | exact | exact | exact |
| `mos_sf`/27 C/3.3 V | exact | exact | exact | exact |
| `mos_fs`/27 C/3.3 V | exact | exact | exact | exact |
| `mos_tt`/-40 C/3.3 V | exact | exact | exact | exact |
| `mos_tt`/125 C/3.3 V | exact | exact | exact | miscount (128/63) |
| `mos_tt`/27 C/2.97 V | exact | exact | exact | miscount (128/63) |
| `mos_tt`/27 C/3.63 V | exact | exact | exact | exact |

At every exact corner of both designs the swallow vector is `1,1,1,1,1`; `tspc_xd2`'s three miscounts
are `2,1,1,1,1`. In `dynamic_tg_xd2` at 125 C the converted cells are correct (`XD1..XD4 = 1,1,1,1`) and XD0
counts 49 to 59.

### Mean VDD_DIV current (mA), batch fleet

`dynamic_tg_xd2`:

| Corner | N=64 @ 640 MHz | N=127 @ 640 MHz | N=64 @ 1562 MHz | N=127 @ 1562 MHz |
| --- | --- | --- | --- | --- |
| `mos_tt`/27 C/3.3 V | 0.844 | 2.028 | 0.933 | 2.242 |
| `mos_ss`/27 C/3.3 V | 0.811 | 1.928 | 0.897 | 2.102 |
| `mos_ff`/27 C/3.3 V | 0.883 | 2.140 | 0.976 | 2.363 |
| `mos_sf`/27 C/3.3 V | 0.847 | 2.038 | 0.935 | 2.251 |
| `mos_fs`/27 C/3.3 V | 0.842 | 2.019 | 0.932 | 2.234 |
| `mos_tt`/-40 C/3.3 V | 0.836 | 2.025 | 0.924 | 2.237 |
| `mos_tt`/125 C/3.3 V | 0.865 | 1.784 | 0.956 | 1.830 |
| `mos_tt`/27 C/2.97 V | 0.738 | 1.760 | 0.814 | 1.919 |
| `mos_tt`/27 C/3.63 V | 0.955 | 2.309 | 1.057 | 2.553 |

`tspc_xd2`:

| Corner | N=64 @ 640 MHz | N=127 @ 640 MHz | N=64 @ 1562 MHz | N=127 @ 1562 MHz |
| --- | --- | --- | --- | --- |
| `mos_tt`/27 C/3.3 V | 0.898 | 2.195 | 0.916 | 2.248 |
| `mos_ss`/27 C/3.3 V | 0.863 | 2.092 | 0.880 | 1.952 |
| `mos_ff`/27 C/3.3 V | 0.942 | 2.316 | 0.960 | 2.386 |
| `mos_sf`/27 C/3.3 V | 0.901 | 2.202 | 0.918 | 2.195 |
| `mos_fs`/27 C/3.3 V | 0.897 | 2.190 | 0.916 | 2.251 |
| `mos_tt`/-40 C/3.3 V | 0.893 | 2.198 | 0.911 | 2.268 |
| `mos_tt`/125 C/3.3 V | 0.920 | 2.199 | 0.938 | 2.054 |
| `mos_tt`/27 C/2.97 V | 0.783 | 1.903 | 0.800 | 1.777 |
| `mos_tt`/27 C/3.63 V | 1.019 | 2.502 | 1.038 | 2.577 |

Against RECORD-004's XD0-only candidates at the same points (`dynamic_tg`: 1.086 to 1.318 mA at 640 MHz,
2.280 to 3.125 mA at 1562 MHz), converting XD1 and XD2 lowers the current at every operating point, by 15 to
30 % at N=127. Two things in these tables are not understood and are left as questions: the N=127 current of
both converted designs barely changes between 640 and 1562 MHz, where every RECORD-004 design roughly doubles;
and with the converted cells the two codes differ by a factor of about 2.3, where RECORD-004's designs draw
alike for both codes. The local `tspc_mstg_xd2` units do scale with frequency (0.905 mA at 640 MHz, 2.135 mA
at 1562 MHz, both at 125 C). Until that is explained the row 11 figure should not be read from these designs.

### Retimed FB capture edge at 1562 MHz

Settled edges only, `analyze_waves.py` on each unit's `waves.txt`; a cell with two entries has a polarity
that alternates or sits at the capture boundary.

`dynamic_tg_xd2`:

| Corner | N=64 rise | N=64 fall | N=127 rise | N=127 fall |
| --- | --- | --- | --- | --- |
| `mos_tt`/27 C/3.3 V | k+1 | k+1 | k+1 | k+1 |
| `mos_ss`/27 C/3.3 V | k+2 | k+2 | k+2 | k+1 |
| `mos_ff`/27 C/3.3 V | k+1 | k+2 | k+1 | k+2 |
| `mos_sf`/27 C/3.3 V | k+1 | k+1 | k+1 | k+1 |
| `mos_fs`/27 C/3.3 V | k+1 | k+1 | k+1 | k+1 |
| `mos_tt`/-40 C/3.3 V | k+1 | k+1 | k+1 | k+1 |
| `mos_tt`/125 C/3.3 V | k+2 | k+2/k+3 | k+2 | k+2 |
| `mos_tt`/27 C/2.97 V | k+1 | k+2 | k+1 | k+2 |
| `mos_tt`/27 C/3.63 V | k+1 | k+2 | k+1 | k+2 |

`tspc_xd2`:

| Corner | N=64 rise | N=64 fall | N=127 rise | N=127 fall |
| --- | --- | --- | --- | --- |
| `mos_tt`/27 C/3.3 V | k+1 | k+1 | k+1 | k+1 |
| `mos_ss`/27 C/3.3 V | k+2 | k+2 | k+2 | k+2 |
| `mos_ff`/27 C/3.3 V | k+1 | k+2 | k+1 | k+2 |
| `mos_sf`/27 C/3.3 V | k+1 | k+1 | k+1 | k+1 |
| `mos_fs`/27 C/3.3 V | k+1 | k+1 | k+1 | k+1 |
| `mos_tt`/-40 C/3.3 V | k+1 | k+1 | k+1 | k+1 |
| `mos_tt`/125 C/3.3 V | k+2 | k+2 | k+2 | k+2 |
| `mos_tt`/27 C/2.97 V | k+1 | k+2 | k+1 | k+2 |
| `mos_tt`/27 C/3.63 V | k+1 | k+1 | k+1 | k+2 |

At `mos_tt`/27 C/3.3 V the FB edge follows its DIVOUT edge by 930 to 940 ps (`dynamic_tg_xd2`) and its capture
CK edge by 427 to 500 ps, the committed `XFRT`'s delays of RECORD-004. `XFRT` is unchanged, so the falling
edges that capture at k+2 at `mos_ff` and 3.63 V are the same boundary RECORD-004 placed at the retimer, now
reached from the fast side; a uniform one-period shift moves no CK count and all these units score exact.

### What bounds the remaining corners: XD0

`dynamic_tg_xd2` at `mos_tt`/125 C/1562 MHz (local `mech` replay, which reproduces the fleet unit's
185/179/175 and current): XD0's rising edges follow at 2.3 T and 3.7 T alternately for the whole trace, a
three-CK-period limit cycle. Q falls 353 ps after CK rises (median) and the AOI31's two-device PMOS pull-up
brings D up at 533 ps, so the master's storage node is still at 1.9 V when CK closes it (S latched at 1.5 V,
an intermediate level) and that toggle is lost. At 27 C the same flop's Q falls at 258 ps and D is up at 420 ps.
The flop has no keepers, so at 640 MHz, where each half-cycle holds 780 ps instead of 320 ps, the same design
changes verdict between two correct simulators (claim 5).

`tspc_xd2` at `mos_tt`/125 C/1562 MHz (local `mech` replay, reproducing 128): XD0's one-shot `net1` is high
for the 10 CK periods CK58 to CK67 and again from CK70, where it should pulse every other period. Its D
(`dmodout = P0 & Q0`) falls 670 ps after the CK rise that launched Q's fall (Q falls at 434 ps, the
NAND2/inverter launch adds 235 ps), 30 ps after the next CK rise. The TSPC first stage precharges its
evaluation node only while D is low and CK is low, so a zero that arrives after the CK-low phase has ended
leaves the node uncharged and the register captures a one. `net1` is still high at the next CK edge, where
`mod0` is high too, so XD0 suppresses a second toggle: `ck1` shows one 4.05 T low pulse per period and the
period is 128. `mos_ss`/27 C and 2.97 V fail the same way with the same `2,1,1,1,1`.

### Local diagnostics at the hot corner (not scored)

| Design | Unit | Verdict | Stage counts | Current (mA) |
| --- | --- | --- | --- | --- |
| `dynamic_tg_sized` | N=127, `mos_tt`/27 C, 1562 MHz | miscount 125 ×5 | 125/62/31/15/7/3/1/1 | 2.857 |
| `tspc_tgl_xd2` | N=127, `mos_tt`/125 C, 1562 MHz | miscount 128 ×5 | 128/63/31/15/7/3/1/1 | 2.079 |
| `tg_static_xd2` | N=127, `mos_tt`/125 C, 1562 MHz | miscount 353 | 353/63/31/15/7/3/1/1 | 1.805 |
| `tspc_mstg_xd2` | N=127, `mos_ss`/27 C, 1562 MHz | exact 127 ×5 | 127/63/31/15/7/3/1/1 | 2.028 |
| `tspc_mstg_xd2` | N=127, `mos_tt`/2.97 V, 1562 MHz | exact 127 ×5 | 127/63/31/15/7/3/1/1 | 1.844 |
| `tspc_mstg_xd2` | N=127, `mos_tt`/125 C, 1562 MHz | exact 127 ×5 | 127/63/31/15/7/3/1/1 | 2.135 |
| `tspc_mstg_xd2` | N=127, `mos_tt`/125 C, 640 MHz | exact 127 ×5 | 127/63/31/15/7/3/1/1 | 0.905 |
| `tspc_mstg_xd2` | N=64, `mos_tt`/125 C, 640 MHz | exact 64 ×5 | 64/32/16/8/4/2/1/1 | 0.841 |

`dynamic_tg_sized` confirms claim 1 from the other side: DR-018's 1.25x widths on the new AOI31 leave the
nominal count at 125. `tspc_tgl_xd2` shows the one-gate launch alone does not rescue the TSPC modulus register.
`tspc_mstg_xd2` pairs the TSPC toggle flop, which toggles cleanly at 125 C, with the transmission-gate modulus
flop, whose D is valid one gate before CK instead of most of a half-cycle, and the one-gate launch that brings
that D in. It passes every local point at which the two fleet designs fail. It is a diagnostic until its own
fleet screen runs.

## What this record does not contain

- Per-corner exact-N brackets (`coarse`/`refine`) of any design. The `coarse` request of `dynamic_tg_xd2` is
  rendered as four 72-unit shards; none is scored here.
- A fleet screen of `tspc_mstg_xd2` or of any `mech` unit: `tspc_mstg_xd2:detail` was refused three times and
  `dynamic_tg_xd2:mech` once, each after its 600 s capacity wait, with the fleet at 224 to 480 vCPU in flight or
  reserved against `BATCH_MAX_VCPU` 224. The modulus-path mechanism statements of claim 4 rest on local replays
  that reproduce the fleet units' counts and currents; their `mech` requests are rendered for the next pass.
- The all-code sweep at 1562 MHz (`alln`, 576 units). No design is exact for N=127 at all 9 corners on the
  fleet, so none is carried forward to landing in this record.
- Any layout, extraction or LVS evidence.

## Provenance

- **PDK**: PDK ihp-sg13cmos5l revision 607e18d4bd9214a52575c194b4181ef449f9252f — the `sim/README.md` pin,
  staged byte-exact beside the decks (per-file sha256 in each design's
  `testbench/frontends/<design>/staged_pdk.sha256.csv`, names and hashes identical to RECORD-001's
  `testbench/maxfreq/staged_pdk.sha256.csv`; closure into PDK ihp-sg13g2 revision
  5cccb161f7492697cfa52eb14dc03beb00bdca9e). The eleven files were read from this host's `ihp-sg13g2` install
  and checked against the committed manifest before every render; the fleet image's own `/opt/pdk` tree was
  never read.
- **DUTs**: the snapshots of the table above, staged as `decks/divider_chain.spice` with their sha256 in each
  design's `staged_dut.sha256`.
- **Tools**: ngspice-47 on the worker and on this host (banner in each report's `worker_environment`); runner
  klt 0.10.0; client klt `0.10.11.dev996+gb83f9a0a2bd5`. Workers: spot, us-east-1, `c7i.4xlarge`.
- **Batch route**: `dynamic_tg_xd2` screen, job `klt-sim-a48422d343b7` (launched 2026-12-24T02:37Z, 796 s);
  `tspc_xd2` screen, job `klt-sim-9833a609bc7a` (launched 03:20Z, 875 s); each 36 units in one shard, receipt in
  the design's `run-detail/batch-receipt.json`. Before launching, `tspc_xd2` was refused three times with
  `batch_no_capacity` (fleet at 224 to 384 vCPU in flight against `BATCH_MAX_VCPU` 224). `dynamic_tg_sized`,
  `tspc_mstg_xd2:detail` (three attempts), `dynamic_tg_xd2:mech` and the `coarse` shards were refused the same
  way and have no job; a refused `--submit-only` writes no receipt. No grid was run locally.
- **Scoring**: `testbench/collect_maxfreq.py --phase detail` into each design's `corners/`; the collector's
  `vdd_div_draw_a` is covered by `testbench/test_collect_maxfreq.py`.
