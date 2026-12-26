# `design/` — schematic capture

xschem schematics and symbols for the PLL's blocks, plus the export step that
turns them into the SPICE the (future) `sim/` testbenches will simulate.
Layout is `layout/`, measured silicon is `measurements/`, and every claim
about any of these will live in `sim/` under the append-only record format a
future issue establishes (`spec/porting-plan.md` §1.3).

This is **T1 item 1 (design sources)** for the block tracked by #6 — see
issue #7. Per that issue's own Non-goals, this pass commits schematics +
symbols + the derived netlist export only; layout, DRC/LVS, PVT corners, and
testbenches are explicitly out of scope and land in later T1 increments.

```
design/
  xschemrc               project-local xschem config (resolves the SG13G2
                          PDK, adds this repo's own design/ to the symbol path)
  netlist.sh              batch netlist exporter -- every block, one script
                          (thin wrapper over lib/netlist-export.sh, shared
                          with sg13cmos5l/netlist.sh -- issue #45)
  netlist/*.spice          committed exports (checked by `netlist.sh --check`)
  lib/netlist-export.sh   shared xschem-export pipeline sourced by both
                          netlist.sh and sg13cmos5l/netlist.sh

  # The six blocks spec/porting-plan.md Sec1.4 names (issue #7 Test Plan:
  # every one of these must be represented, not a partial subset)
  pfd.sch / .sym            tri-state phase-frequency detector
  cp.sch / .sym              charge pump
  loop_filter.sch / .sym    passive fixed 2nd-order filter
  vco.sch / .sym             current-starved ring VCO
  divider_chain.sch / .sym  feedback divider
  lock_detector.sch / .sym  phase-error window comparator

  # PFD-owned leaf cells
  srlatch.sch/.sym          NAND cross-coupled SR latch (active-high S/R)
  edgedet.sch/.sym          rising-edge pulse generator (5-stage delay chain)

  # Charge-pump-owned leaf cells
  cp_leg_n.sch/.sym         NMOS sink leg: mirror + cascode + steering switches
  cp_leg_p.sch/.sym         PMOS source leg: mirror + cascode + steering switches
  cp_dumpbuf.sch/.sym       VDUMP tracking buffer (simplified on SG13G2; a
                            unity-gain 5T-OTA pair on SG13CMOS5L, see below)

  # VCO-owned leaf cells
  vco_bias.sch/.sym         beta-multiplier core + V-I converter + band select
  vco_stage.sch/.sym        current-starved delay cell (PMOS head + inv + NMOS tail)

  # Feedback-divider-owned leaf cells
  div23_cell.sch/.sym       one /2//3 divider cell (Vaucher-style)
  div23_cell_first.sch/.sym the chain's first /2//3 cell (XD0), the landed #514 front
                            end: the P.Q one-shot of #515 built from swallow_aoi31,
                            dff_tspc, inv_hv, and_tg and dff_dynamic_tg (DR-019)
  swallow_aoi31.sch/.sym     the /2//3 cell's next-state gate as one static AOI31 (#514)
  dff_tspc.sch/.sym          positive-edge TSPC flop (#514)
  dff_dynamic_tg.sch/.sym    rising-edge transmission-gate master/slave flop, no keepers (#514)
  and_tg.sch/.sym            two-input AND through one transmission gate (#514)
  div23_cell_fast.sch/.sym   div23_cell with swallow_aoi31 and dff_tspc (#514): XD1 and XD2
  dff_tg_hv_first.sch/.sym   DR-017/DR-018's sized first-stage cells (#519), no longer
  inv1p25x_hv.sch/.sym       instantiated by any block since #514 landed: dff_tg_hv with
  nand2_hv_first.sch/.sym    1.25x clock inverters and Q driver, the 1.25x inverter, and
  nand3_hv_first.sch/.sym    nand2/nand3/nor2 with one branch widened. Kept as sources
  nor2_hv_first.sch/.sym     until #735's layout refresh decides their removal

  # Shared static-CMOS logic library (used by 2+ blocks)
  inv_hv, inv2x_hv, nand2_hv, nand3_hv, nor2_hv, xor2_hv,
  tgate_hv, schmitt_hv, delaywin_hv, dff_tg_hv
```

## Device flavour and architecture

Every device in every schematic here is SG13G2 3.3 V thick-oxide CMOS
(`sg13_hv_nmos` / `sg13_hv_pmos`), per
[`spec/decision-records/DR-002-supply-device-flavor.md`](../spec/decision-records/DR-002-supply-device-flavor.md)
Decision 0 — no thin-oxide (1.2 V) devices and no bipolar (SiGe HBT) devices
anywhere in this pass, matching DR-002's Decisions 1–3 (bias reference,
charge-pump cascode, and divider first stage are all explicitly deferred
CMOS-only in v1). The block decomposition, loop type, VCO topology and
divider architecture follow
[`spec/decision-records/DR-001-pll-architecture.md`](../spec/decision-records/DR-001-pll-architecture.md).

**Sizing is provisional throughout.** Every device width/length here is a
first-pass placeholder, not simulation-grounded against real SG13G2 device
data — consistent with `spec/porting-plan.md`'s own per-row disposition table
(almost every numeric row is "re-derive," not "port"). A future
device-characterization and tuning-range campaign (T1 items 8–9, tracked
under #6) re-derives every number here; this issue's own Non-goals exclude
that work.

**File organization**: one `.sch` + `.sym` pair per cell, in a single flat
`design/` namespace — matching gf180-pll's own convention (`design/README.md`
"File organization"), which this repo verified directly against that repo's
tree rather than assuming the directory-per-block layout the curator's
initial (explicitly unverified) issue text speculated. A leaf cell used by
only one block is still named without a block prefix in this first pass
(e.g. `srlatch`, `vco_bias`) since there is no cross-block naming collision
yet; if a future block needs a same-named cell sized differently, that is
the trigger for gf180-pll's own `<block-prefix>_<cellname>` leaf-cell
ownership convention (DR-004 in that repo) — not adopted pre-emptively here.

**Connectivity is label-driven**: every device terminal carries a `lab_pin`
(or `ipin`/`opin`/`iopin` at a block's own boundary) placed exactly on the
terminal's coordinate, rather than a drawn wire — the same convention
gf180-pll's and sky130-pll's own schematics use. One consequence worth
recording for anyone editing these by hand: xschem treats a wire that
directly joins two *differently-labeled* pins as a short (two names
claiming one net), not as a rename — so a single net has exactly one
canonical label everywhere it is touched, including at a block's own
external port (e.g. `divider_chain`'s `DIVOUT` pin is the literal label on
the last divider cell's own `Q` output, not a second name bridged to it).

## What's simplified in this first pass, and why

This is a structural, first-pass port whose job is to get every named block's
*topology* committed and netlisting cleanly against real SG13G2 devices —
not a simulation-verified design (no testbenches exist yet; see issue #7
Non-goals). Several blocks simplify gf180-pll's own, more evolved reference
design in ways that are documented here and in each schematic's own header
comment, not silently:

- **VCO band select** (`vco_bias.sch`) uses two switched parallel
  degeneration resistors on the V-I converter's control branch (2-bit,
  `B0`/`B1`) rather than gf180-pll's 3-stage *geometric mirror cascade*
  (`design/README.md` "Band map" in that repo). This is structurally
  simpler and topologically unambiguous to hand-verify; DR-001 Decision 2's
  own Consequences already state stage count and band-overlap plan are not
  decided by that record, so the exact band-select mechanism is re-derive
  work, not an architecture commitment this issue must get exactly right.
- **Charge pump** (`cp.sch`) has a single fixed-current leg per polarity, no
  2-bit unit-element Icp trim (gf180-pll's `cp.sch` has one) — DR-001's own
  trim mechanism is preserved as a documented future addition, not dropped
  from the architecture. It *does* carry gf180-pll's other in-block bias
  content: since issue #72 / `spec/decision-records/DR-006-*.md`, `cp.sch`
  instantiates a **high-swing cascode bias replica per polarity**
  (`MBP`/`MBPC`/`MCP`, `MBN`/`MBNC`/`MCN` — gf180-pll's `MBP`/`MCP`/`MBN`/`MCN`
  plus a replica cascode device each), so `IBP`/`ICP`/`IBN`/`ICN` are
  **current**-input pins carrying the trim-code reference current, not the
  voltage-input pins the first port pass left them as. The off-block current
  reference itself (a bandgap-referenced `Iref`) is still not part of this
  design.
- **`cp_dumpbuf.sch`** (SG13G2 original, `design/cp_dumpbuf.sch`) is a single
  NMOS source-follower tracking buffer, not gf180-pll's closed-loop
  complementary 5T-OTA pair. It still satisfies DR-005's (gf180-pll)
  no-loop-signal-charge compatibility test in spirit (it only senses `VOUT`,
  never drives loop charge back into it) but is an offset follower, not a
  unity-gain buffer. **On the SG13CMOS5L port this is no longer the case**:
  since issue #165 /
  [DR-010](../spec/decision-records/DR-010-cp-dumpbuf-tracking-ota-pair.md),
  `design/sg13cmos5l/cp_dumpbuf.sch` is gf180-pll's complementary pair of
  unity-gain 5T OTAs (outputs tied on `VDUMP`, tails mirrored 1.5x off
  `IBN`/`IBP`, so the symbol gains an `IBP` pin), re-sized with deliberately
  small input pairs (2u/1u NMOS, 6u/0.5u PMOS as of #165; DR-010 Amendment 1, #671, widens the
  PMOS pair to 9u/0.5u) so that as of #165 the loop-filter node sees
  at most ~10.5 fF more (nominal, <= 1% of this loop's 1.69 pF C1). `VDUMP`
  now tracks `VOUT` to ~15 mV (nominal) instead of sitting ~0.94 V below it,
  which removes the dump-node charge-sharing term
  `sim/sg13cmos5l-closed-loop-lock/records/RECORD-006` isolated as the cause
  of row 7's 8.2% static phase error. Cost: ~26 uA more `cp` supply current at
  the 10 uA code. The SG13G2 original is unchanged.
- **`divider_chain.sch`** hardwires all 6 `div23_cell` instances always
  active (a fixed-length chain) rather than gf180-pll's chain-length
  termination + one-hot output mux, which is the mechanism that covers the
  full N = 4–64 range with *no holes* using a variably-active shorter chain.
  This v1 gives continuous N coverage over the fixed chain's own natural
  range instead. DR-001 Decision 3's own Consequences already state chain
  length and per-cell sizing are open until real divider-ratio design/sim
  work runs (out of this issue's scope).
- **`divider_chain.sch`'s first stage is `div23_cell_first`** (issue #515,
  both PDK trees), not a sixth copy of `div23_cell`. It is `div23_cell` with
  one input changed: the AND before the MODOUT flop takes `P` where
  `div23_cell` takes `MODIN`, so the first stage's one-shot is `P.Q` instead
  of `MODIN.Q`. In `div23_cell` that one-shot has to capture a signal which
  is launched by the cell's own `Q` through the next cell's MODOUT flop —
  two flop delays inside one CKIN period — and at `mos_tt`/125 C from
  640 MHz it misses, which cost the weight-1 swallow (N=127 divided by 126;
  `sim/sg13cmos5l-divider-max-frequency` RECORD-002, repair RECORD-003).
  Stages XD1..XD5 keep `div23_cell`: their MODOUT feeds the previous stage
  and has two or more CKIN periods for that capture.
- **History until #514 landed (DR-019): `div23_cell_first`'s toggle flop was
  `dff_tg_hv_first`** (issue #519, both PDK trees,
  [DR-017](../spec/decision-records/DR-017-divider-first-stage-flop-sizing.md)),
  not a thirteenth copy of `dff_tg_hv`. It is `dff_tg_hv` with three
  inverters widened: the clock inverters `XICLK` and `XICKBB` and the Q
  driver `XBQ` are `inv1p25x_hv` (PMOS 6.25u, NMOS 2.5u — `inv_hv`'s 5u/2u
  scaled by 1.25); the four latch inverters, the four transmission gates,
  every instance name and the pin interface are `dff_tg_hv`'s. The size is
  measured, not provisional: on the extracted first stage at
  `mos_tt`/125 C and 640 MHz the unit inverters miss clock edges
  (`sim/sg13cmos5l-klt-pex-signoff` RECORD-006 to RECORD-008), and x1.25 is
  the smallest tested width scale that restores its divide-by-two. It is
  necessary, not sufficient: the matched comparison's hot N=127 point still
  counts 128 because the swallow's return path is too slow (RECORD-009),
  which is [DR-018](../spec/decision-records/DR-018-divider-first-stage-swallow-path-sizing.md)'s
  subject below. XD1..XD5 and the retime flop keep `inv_hv` throughout.
- **`div23_cell_first`'s swallow path is sized at the same 1.25x** (issue
  #519, both PDK trees,
  [DR-018](../spec/decision-records/DR-018-divider-first-stage-swallow-path-sizing.md)).
  The swallow's return path -- MODOUT's clk-to-Q through `XN3`, `XI1` and
  `XNOR` to the toggle flop's D, and Q's launch through `XN2` and `XI2` into
  the MODOUT flop -- has no device of `XDFFQ` in it, so DR-017 could not
  reach it: on the DR-017 layout's own extraction `dq` crossed mid-supply
  at the sampling edge and N=127 counted 128 at `mos_tt`/125 C and 640 MHz,
  while a control widening the whole path by 1.25 counted 127 (RECORD-009
  section 7). So `XDFFM` is `dff_tg_hv_first` too, `XI1` and `XI2` are
  `inv1p25x_hv`, `XN2` is `nand2_hv_first` (its Q branch, A2), `XN3` is
  `nand3_hv_first` (its MODIN and MODOUT branches, A1 and A3; the P branch
  keeps the unit widths) and `XNOR` is `nor2_hv_first` (its Q branch, A).
  Eighteen devices of XD0 carry the 1.25x widths on top of DR-017's six
  (twenty-four in all). Each `_first` gate
  is the shared gate with only those branch devices widened; topology,
  instance names and pin interfaces are the shared gate's, and the shared
  gates and every later stage are unchanged.
- **The #514 front end is landed** (issue #514, both PDK trees,
  [DR-019](../spec/decision-records/DR-019-divider-front-end-tspc-mixed.md)):
  `swallow_aoi31`, `dff_tspc`, `dff_dynamic_tg`, `and_tg` and
  `div23_cell_fast` are the design RECORD-004 to RECORD-007 of
  `sim/sg13cmos5l-divider-max-frequency` scored on the batch fleet as
  `tspc_mstg_xd2`, at the unit widths of `inv_hv` and `dff_tg_hv`: the first
  in that bench to divide exactly for every N from 64 to 127 at 1562.0 MHz
  at all nine corners. `div23_cell_first` (XD0) instantiates
  `XSW` (`swallow_aoi31`), `XDFFQ` (`dff_tspc`), `XPB` (`inv_hv`),
  `XLAND` (`and_tg`) and `XDFFM` (`dff_dynamic_tg`); `XD1` and `XD2` of
  `divider_chain.sch` are `div23_cell_fast`. Both `divider_chain.spice`
  exports are byte-equal, block for block, to
  `netlist-snapshots/divider_chain_tspc_mstg_xd2.spice`, the netlist the
  fleet simulated (`testbench/frontends/compare_schematic_export.py` in
  that bench, 0 differences). The DR-017 and DR-018 bullets above are
  history: the `_first` cells they size are no longer instantiated. The
  layout, LVS, ERC and PEX refresh is #735, under which `divider_chain` is
  `STALE_PENDING` in `manifests/_common.py`.
- **`lock_detector.sch`**'s integrating window (`VWIN`) uses a fixed
  `rhigh` pull-up + `WIDE`-gated NMOS pull-down + `cap_cmim` load, rather
  than a sized, corner-swept RC — same "topology now, numbers later"
  disposition as everywhere else in this pass. **This is no longer true of
  the four devices that set that window, on EITHER PDK.** `XRPU`, `XCW`,
  `XDW.XC1` and `XMPD` were re-derived from measurement on the SG13CMOS5L
  port by issues #52/#66 (see the SG13CMOS5L section below), and **on SG13G2
  by issue #82** (`sim/sg13g2-lock-detector-window/`, Phase 2 of the campaign
  #81 stood up) — see "SG13G2 `lock_detector`: re-derived, no longer
  provisional" immediately below. `XXOR`/`XDW`'s inverter chain/`XNW`/`XIW`/
  `XSCH` are still provisional on both.

### SG13G2 `lock_detector`: re-derived, no longer provisional (issue #82, Part of #16 via #78)

Issue #78 recorded that this repo's *native* SG13G2 `lock_detector` still
carried the pre-#52/#66 numbers with no measurement behind them on this PDK,
and that dropping SG13CMOS5L's measured values across would be "four numbers
with no derivation on that PDK". Issue #81 stood up
`sim/sg13g2-lock-detector-window/` and extracted `R`/`C` over the PVT grid;
issue #82 re-derived all four values from that data. **The two PDKs'
`lock_detector` sizings are now both measured, and they are deliberately
NOT identical** — the divergence is the campaign's result, not an oversight:

| Instance | SG13G2 (issue #82) | SG13CMOS5L (issues #52/#66) | Why they differ |
|---|---|---|---|
| `XRPU` (`rhigh`) | `w=0.5u l=500u` → 0.97–2.36 MΩ | `w=0.5u l=700u` → 1.35–3.30 MΩ | `rhigh` *is* the same device on both PDKs (same `cornerRES.lib`, same 1360/1020/1700 Ω/sq), so this difference is a **choice**, not a device difference: SG13G2's denser MIM lets the same `R·C` be reached at a lower node impedance, which is the leakage/coupling-sensitive direction |
| `XCW` | `cap_cmim w=45u l=45u m=1` → 3.04 pF | `cap_cmomi w=40u l=40u m=1` → 1.69 pF | different device entirely: `cap_cmim` (MIM, ≈1.5 fF/µm² + a small perimeter term) vs. `cap_cmomi` (interdigitated MoM, ≈1.06 fF/µm²) |
| `XDW.XC1` | `cap_cmim w=45u l=45u m=1` → 3.04 pF | `cap_cmomi w=40u l=40u m=2` → 3.38 pF | same; SG13G2 reaches an equivalent window delay from **2025 µm² of MIM** instead of 2 × 1600 µm² of MoM |
| `XMPD` (`sg13_hv_nmos`) | `w=0.25u l=12u` | `w=0.25u l=16u` | the two-sided bound is a function of `R(XRPU)`, `twin_r` and `T_ref`, all of which differ above |

Each number is read off a committed CSV under
`sim/sg13g2-lock-detector-window/corners/` (`rc_sizing.csv`,
`rc_pairing.csv`, `window_sizing.csv`, `xmpd_sizing.csv`), and the block as
committed is re-measured against `spec/porting-plan.md` row 16 in
`sim/sg13g2-lock-detector-window/records/RECORD-001-resized-window-hysteresis-chatter.md`.
That record is also where the campaign's two uncomfortable findings live —
a settled-`VWIN` "narrow-pulse knee" that makes the hysteresis criterion
non-monotonic in `XMPD`'s length, and the resulting narrowness of the
admissible `XMPD` band — so they are read alongside the numbers rather than
only in a commit message.

### SG13G2 `lock_detector` at 50 MHz: positive-phase trips after resizing (issue #302, Part of #296)

`2AMLogic/sg13g2-lc-pll` runs this block at a 50 MHz reference. The #82 sizing
put release beyond half a period in many corners (DR-015 Decision 1).
Issue #302 re-sized the block and graded the proposed DR-015 Decision 3
band (assertion 11–25 %, release 18–37 % of the reference period).
The positive-phase stimulus pulses UP before DN. [RECORD-003](../sim/sg13g2-lock-detector-window/records/RECORD-003-50mhz-trip-band.md)

| Instance | #82 | #302 | Why |
|---|---|---|---|
| `XDW.XC1` (`cap_cmim`) | `w=45u l=45u` | `w=37u l=37u` | the loaded comparator delay is 3.79–10.24 ns over the full PVT grid as #82 sized it; its slow-corner value alone exceeds the 50 MHz assertion ceiling (5.0 ns). at 37 µm both delays clear row 16's 2.5 ns floor at all 404 characterized corners (fastest loaded delay 2.64 ns). The loaded delay exceeds 5.0 ns at 102 corners |
| `XMPD` (`sg13_hv_nmos`) | `w=0.25u l=12u` | `w=0.25u l=8u` | stronger pull-down shrinks the integrator term `g = I_RPU / I_MPD` so the trips stay near the window at 50 MHz |
| `XRPU` (`rhigh`) | `w=0.5u l=500u` | `w=0.5u l=700u` | the measured `R·C` is 6.90 µs nominal and 3.705–11.037 µs across resistor/MIM corners and temperature (12.97–38.63 periods at 3.5 MHz) |
| `XSCH` (`schmitt_hv.sch`) feedback devices | `MP3 w=5u`, `MN3 w=2u` (1:1) | `MP3 w=10u`, `MN3 w=4u` (2:1) | wider trip-point separation (nominal `V_TH+` 2.08 → 2.29 V, `V_TH-` 1.14 → 0.96 V) increases the modeled separation between assertion and release |

`XCW` is unchanged (`w=45u l=45u m=1`, 3.04 pF).

On the consumer's 45 corners (five MOS × three paired R/MIM × three
temperatures at 3.3 V), the model puts both positive-phase trips within
10 ns at **39/45**, up from 17/45 for #82. Of the 39, **35** also meet
the hysteresis and delay floors and **18** meet the provisional band.
The published current-balance sweep covered 23 of the 45 corners and bracketed both
trips at 22. On the separate independent R/MIM grid at 27 °C, all 45
modeled corners and all 40 measured corners reach both trips. Across
all 77 paired rows, balance minus corrected model spans −0.249…+0.210 ns
on assertion and −0.554…+0.046 ns on release. At 50 MHz the finite-time ladder intervals
contain 7/7 modeled assertions and 5/7 releases. Four of the seven corners
ran for less than four measured RC time constants. Settled trip bounds
remain unresolved.
Reverse-order edges remain unmeasured.

The measured comparator delays exclude all eight swept capacitor sizes
from full-grid band compliance. At 40 µm the delay floors pass everywhere
and the loaded delay alone exceeds the 5.0 ns assertion ceiling at
**201/404** corners. At 32 µm, 39 corners miss a delay floor and three exceed
the ceiling. A positive integrator term can only increase the trip delay.
RECORD-003 proposes a different delay element or a superseding decision.
DR-006 and DR-015 continue to govern the design.

At 3.5 MHz the model meets the delay floor, reach and hysteresis criteria at
404/404 characterized corners. At 24.4 MHz all 404 meet the delay floors and
hysteresis, but three hot, slow releases are 20.73–21.93 ns against a 20.49 ns
half-period. These three cases lack settled confirmation. Each copy of
`LOCK` stayed on one rail over the final two periods at all 82 completed
ladder points across the three frequencies. Two failed points are ungraded.

**Pin contract (DR-015 Decision 4).** With both inputs driven, settled
`LOCK` is active-low below the assertion trip and high above release.
Between the trips its state depends on history. Both PFD outputs idle low
permit `XRPU` to precharge `VWIN` and drive `LOCK` low. With just one input
idle, pulses on the other can still activate the pull-down. The cell has no
clock-presence or reset input. A wrapper must qualify both clocks, discard
prior acquisition at startup or clock loss, and export `LOCK_N` / `LOCKB`
or invert the signal for a high-true pin.

**Layout/extraction impact (not redone here).** `layout/pll` draws this block
against the #82 values; `XDW.XC1` is now a 37 × 37 µm MIM (was 45 × 45 µm,
`lock_detector_XDW.XC1`), `XMPD` is shorter (8 µm), `XRPU` longer (700 µm)
and the two Schmitt feedback devices are twice as wide. The block's layout,
its `klt extract` recognition and any post-layout trip measurement are owed
against the new values; the committed sim evidence is schematic-level only.

The SG13CMOS5L port (`design/sg13cmos5l/`) is not touched: #296 names the
SG13G2 block, and that flavor keeps the #52/#66 sizing measured by its own
RECORD-003/011. Its `lock_detector` has the same topology and will need the
same rework if it is ever run at 50 MHz.

None of these simplifications changes a DR-001/DR-002 architecture decision;
each is a sizing/implementation-detail reduction explicitly flagged here and
in the affected schematic's own header, consistent with `spec/porting-plan.md`'s
own "re-derive, not port" stance for anything numeric.

## Device choices and the LVS deck (informational only — no DRC/LVS in this issue)

Per this repo's CLAUDE.md friction protocol, this section names the
concrete device classes chosen so a future layout/LVS pass (out of this
issue's scope) knows what it will need, and cites the upstream
`klayout-tools` gaps those choices already trigger — **no new gap is filed
here**; both are already tracked, per the audit-before-filing discipline:

- **`loop_filter.sch`** uses `rppd` (LVS-recognized per `klayout-tools`
  PR #1236) for the series resistor, and `cap_cmim` (MIM) for both shunt
  caps. MIM capacitor LVS recognition is **not yet covered** by the starter
  deck — already tracked at `2AMLogic/klayout-tools` **#1233** ("no MIM
  capacitor recognition (cap_cmim/rfcmim)"), filed before this issue and
  naming the exact device class chosen here. This is exactly the trigger
  `spec/decision-records/DR-002-supply-device-flavor.md`'s "Deck-gap check"
  section anticipates ("file once the loop-filter block's own device choice
  is made") — the filing already exists and is concrete, so no duplicate is
  opened.
- **`sg13_hv_nmos`/`sg13_hv_pmos`** (used throughout) are LVS-recognized as
  of `klayout-tools` PR #1236 (closed issue #1231) — DR-002's own
  "Deck-gap check" section confirms this directly.
- No bipolar (HBT) device appears anywhere in this pass (DR-002 Decisions
  1–3 all defer bipolar insertion), so the open bipolar-recognition gap
  (`klayout-tools` #1232) is not triggered by this issue's schematics.

## Netlist export

`netlist.sh` is the one exporter for every block here:

```bash
export PDK_ROOT=/path/to/pdk/root   # parent dir containing ihp-sg13g2/
export PDK=ihp-sg13g2

./design/netlist.sh                        # rewrite design/netlist/*.spice
./design/netlist.sh --check                # fail if any committed export is stale
./design/netlist.sh --top vco              # regenerate one block only
```

Each of the six named blocks is netlisted with its full hierarchy into one
self-contained, `.include`-able file under `design/netlist/` — this is the
"presence AND reproducibility" pass condition issue #7's own Ask cites from
`docs/design-evidence-tiers.md`: committed design sources **plus** a derived
netlist that regenerates from them, not a one-off hand export. `--check`
regenerates into a temp directory and diffs against the committed copy
without writing, so a schematic edited without re-running the exporter is
caught rather than silently drifting.

Every export is self-checked for the expected `.subckt` set, for
auto-generated `netN` names in a `.subckt` port list (the signature of an
unresolved label — almost always a missing `XSCHEM_LIBRARY_PATH` entry), and
for `IS MISSING` pin reports, and fails loudly on any of them before writing
anything — the same discipline gf180-pll's own `netlist.sh` uses, adapted to
this repo's simpler flat namespace (no cross-block leaf-cell collision check
yet, since no block currently redefines another's leaf cell under the same
name).

`design/xschemrc` resolves the SG13G2 PDK the same way `klt pdk find` does
(`PDK_ROOT`/`PDK` env vars, falling back to the usual open_pdks install
prefixes), sources the PDK's own xschemrc so the `sg13g2_pr` device symbols
are on the library path, and adds `design/` itself (for this repo's own
symbols) and every `sim/<experiment-slug>/testbench/` (once any exist, out
of this issue's scope) to the library path.

`design/check_pfd_reset_parity.py` (tested by `design/test_check_pfd_reset_parity.py`, run in `signoff.yml`) statically fails CI if either committed `pfd.spice` loses the odd-inverter reset chain after `NAND2(UP,DN)` that makes `reset = AND(UP,DN)` (#56, #283).

## Regenerating and editing

The cells were emitted programmatically to keep placement and the label
convention uniform (the same practice gf180-pll's own `design/README.md`
notes for its own schematics), but the committed `.sch`/`.sym` files are
ordinary xschem files: open, edit, and save them in xschem as normal —

```bash
cd design && xschem --rcfile ./xschemrc vco.sch   # interactive
```

— then re-run `./design/netlist.sh --top <block>` (with `--klt` on a host
that forbids a raw `xschem`, see below) to refresh the committed netlist. A
future testbench under `sim/` will `.include` the exported netlist, so a
schematic change is picked up automatically once that convention lands.

### Netlisting through `klt` (`--klt`)

The fleet workers' host rules forbid netlisting with a raw `xschem`: `klt
netlist` forces the headless flags and kills a hung run, where a raw `xschem`
can hang for hours. The default path above is that raw call, so following the
host rule and running the repo's own documented command used to conflict, and
the way around it was an unrecorded `xschem` shim on `PATH`. `--klt` makes the
host-rule-compliant path the script's own:

```bash
./design/netlist.sh --klt                 # rewrite design/netlist/*.spice
./design/netlist.sh --klt --check         # fail if any committed export is stale
./design/netlist.sh --klt --top <block>   # one block
./design/sg13cmos5l/netlist.sh --klt ...  # the SG13CMOS5L port, same flags
```

`--klt` changes only where the one xschem run per block comes from. The
exporter hands it to `klt netlist --backend local --xschem-binary <the xschem
on PATH> --no-provenance-header` and never starts `xschem` itself, not even
for the banner's version, which it reads from klt's report. The banner, the
`**.subckt` promotion, the `** sch_path:` normalization, the connectivity
guard and `--check` are the shared pipeline, so the written file is
byte-identical to the default path's, banner and comments included. Two klt
flags are load-bearing for that: `--no-provenance-header` keeps klt's own
`** klt-netlist-inputs:` record line out of the export, and klt's `--block`
is deliberately not used, because it also restores subcircuit parameters onto
the header. Put `xschem` and a `klt` build whose `klt netlist --help` lists
`--no-provenance-header` on PATH. The PyPI release `klayout-tools==0.10.9`
was verified with both wrappers.

`--klt --check` against the committed exports is the live proof of that
identity (the `netlist.yml` gate keeps them equal to the default path's
output); `design/test_netlist_export_klt.py` pins the exporter's side offline,
with stub tools.

## SG13CMOS5L port

Issue #22 (Part of #16, Chipalooza Challenge #6) ports every schematic here
to IHP SG13CMOS5L, SG13G2's CMOS-only sibling process, per the readiness
audit in
[`spec/decision-records/DR-003-sg13cmos5l-port-readiness.md`](../spec/decision-records/DR-003-sg13cmos5l-port-readiness.md).
**This is a parallel target, not a replacement**: every file directly under
`design/` (this directory) is the SG13G2 original, unmodified and still the
default; the SG13CMOS5L port lives entirely under `design/sg13cmos5l/` as a
second, self-contained flat namespace mirroring this directory's own file
organization (24 `.sch`/`.sym` pairs — six named blocks plus the same
leaf-cell set) — the directory-convention choice named in issue #22's own
scope, since DR-003 does not pin down `sg13g2-bandgap`'s own schematic-port
directory convention beyond its `layout/sg13cmos5l-bandgap_core/` naming
pattern for its *layout* phase.

**Device substitution (DR-003 Findings 1–2)**:

- `sg13_hv_nmos`, `sg13_hv_pmos`, `rppd`, `rhigh` — no device-name or
  subcircuit-signature change (DR-003 Finding 1 confirmed this directly
  against the installed PDK's model library). The only edit every instance
  of these needed was the xschem symbol-library *path* prefix
  (`sg13g2_pr/foo.sym` → `sg13cmos5l_pr/foo.sym`), since SG13CMOS5L ships its
  device symbols under a differently-named library directory even though the
  underlying `.subckt` definitions are identical.
- `cap_cmim` (MIM, does not exist on SG13CMOS5L) → `cap_cmomi`
  (interdigitated MOM) in all four instances. The parameter interface does
  not map 1:1 (`w`/`l`/`m` → `w`/`l`/`mmin`/`mmax`/`feed`/`subblock`/`m`/
  `mm_ok`); `mmin=1`/`mmax=4` (full M1–M4 metal stack)/`feed=double`/
  `subblock=0`/`mm_ok=1` are the PDK's own documented symbol-template
  defaults, used unchanged for every instance. Per-instance `w`/`l` (and, for
  `delaywin_hv`, an `m` multiplier) were chosen so the PDK's own
  `cap_cmomi.tcl` display-capacitance formula lands close to the original
  `cap_cmim` instance's nominal capacitance — **originally a provisional
  placeholder size, not a re-derived one** (issue #22's own scope explicitly
  excluded numeric sizing; a real characterization/tuning pass was owed to
  the sim-campaign follow-up issues, same as every other numeric value in
  this repo per "Sizing is provisional throughout" above). **Two of the five
  are no longer provisional**: `lock_detector.XCW` and
  `lock_detector.XDW.XC1` were re-derived from measurement by issue #52 (see
  the "Re-derived, no longer provisional" note below the table); the other
  three are still placeholders.

  | Instance                      | `cap_cmim` (was)      | `cap_cmomi` (now)                                   | ~C (cmim → cmomi)   | Basis |
  |--------------------------------|-----------------------|------------------------------------------------------|----------------------|-------|
  | `loop_filter.XC1`              | `w=40u l=40u m=1`     | `w=40u l=40u mmin=1 mmax=4 feed=double m=1`           | 2.41 pF → 1.69 pF    | provisional placeholder (#22) |
  | `loop_filter.XC2`               | `w=8u l=8u m=1`       | `w=10u l=10u mmin=1 mmax=4 feed=double m=1`           | 97 fF → 100 fF       | provisional placeholder (#22) |
  | `vco.XCDECAP`                  | `w=60u l=60u m=1`     | `w=70u l=70u mmin=1 mmax=4 feed=double m=1`           | 5.41 pF → 5.29 pF    | provisional placeholder (#22) |
  | `lock_detector.XCW`             | `w=6u l=6u m=1`       | `w=40u l=40u mmin=1 mmax=4 feed=double m=1`           | 55 fF → **1.69 pF**  | **re-derived (#52)**, was `w=8u l=8u` → 60 fF |
  | `lock_detector.XDW.XC1` (in `delaywin_hv`) | `w=4u l=4u m=1` | `w=40u l=40u mmin=1 mmax=4 feed=double m=2`  | 25 fF → **3.38 pF**  | **re-derived (#52)**, was `w=4u l=4u m=2` → 27 fF |

  **Re-derived, no longer provisional (issue #52, Part of #16)**: the two
  `lock_detector` instances above, together with `lock_detector.XRPU`
  (`rhigh`, `w=0.5u` `l=6u` → **`l=700u`**, which is not a `cap_cmomi`
  instance and so is not in the table), were re-sized against
  `spec/porting-plan.md` row 16 from the PVT-cornered measurements in
  `sim/sg13cmos5l-lock-detector-window/records/RECORD-001-window-hysteresis-chatter.md`
  and re-verified in
  `sim/sg13cmos5l-lock-detector-window/records/RECORD-002-resized-window-hysteresis-chatter.md`.
  The two sizings answer two independent criteria:

  - `XRPU`·`XCW` sets the integrating node's `R·C`. RECORD-001 measured it at
    0.71–1.71 ns, i.e. 23–1412× *below* the reference period, which is why
    the block chattered at all 92 corner points it swept. `l=700u` +
    `w=40u l=40u` puts `R·C` at **2.29–5.58 µs**, i.e. **8.0–19.5×** the
    *slowest* reference period in row 2's DR-005-amended 3.5–24.4 MHz range
    (`T_ref` ≤ 286 ns) at every resistor-corner × temperature point.
  - `XDW.XC1` sets the comparator window `twin_r` (`delaywin_hv`'s own
    low→high propagation delay), which RECORD-001 measured at 0.219–0.409 ns
    against row 16's ported ≥2.5 ns floor. `w=40u l=40u m=2` puts `twin_r` at
    **3.68–13.66 ns**, clearing the floor at every corner including the
    −20% MOM-uncertainty band.

  These are the *first* two `cap_cmomi` instances in this design whose size
  comes from a measured spec criterion rather than from matching the
  displaced `cap_cmim` instance's nominal value. The area cost is real and
  is stated rather than hidden: `XCW` grows from 64 µm² to 1 600 µm² of
  drawn MOM array and `XDW.XC1` from 2 × 16 µm² to 2 × 1 600 µm², and
  `XRPU`'s `rhigh` strip grows from 6 µm to 700 µm of drawn length (it will
  need snaking in layout). The `lock_detector` layout that landed in PR #39
  predates all three and does not reflect them.

  Per DR-003 Finding 2 and this repo's own CLAUDE.md ("no claim without a
  testbench"), `cap_cmomi`'s vendor model is explicitly **not validated on
  CMOS5L silicon** and carries no corner/mismatch spread — every spec row
  sensitive to these four instances' precision (loop-bandwidth/phase-margin,
  VCO supply-noise/jitter margin) stays `insufficient-evidence` until the
  sim-campaign follow-up issue runs the MoM-model-uncertainty sensitivity
  sweep DR-003 obligates. No bipolar device appears anywhere in this design
  (DR-002 Decisions 1–3), so the SG13CMOS5L HBT gap that drove
  `sg13g2-bandgap#63`'s own rework never applies here (DR-003's own
  Context).

  **Update (issue #23, Part of #16)**: the sim-campaign follow-up issue has
  now run that sweep for the three instances DR-003 Finding 2 names by name
  (`loop_filter.XC1`/`XC2`, `vco.XCDECAP`) — see
  `sim/sg13cmos5l-loop-filter-momcap/records/RECORD-001-rc-corner-momcap-sensitivity.md`
  and
  `sim/sg13cmos5l-vco-decap-momcap/records/RECORD-001-decap-momcap-sensitivity.md`.
  Each instance's own capacitance-value sensitivity to a +/-20% MOM-model-
  uncertainty band is now bounded by a real PVT-cornered testbench; the
  downstream spec rows' *final numeric values* (an actual loop-bandwidth-in-
  kHz / phase-margin-in-degrees figure, an actual jitter/ripple-attenuation
  figure) still need the not-yet-re-derived Kvco and Icp-trim tables plus
  post-layout parasitics, and stay `insufficient-evidence` until those land
  — see each record's own "Spec-row disposition" section.
  **Update (issue #27, Part of #16)**: the Kvco table
  (`sim/sg13cmos5l-vco-kvco-table/`) and the Icp-trim table
  (`sim/sg13cmos5l-cp-icp-trim/`) have both now landed, and
  `sim/sg13cmos5l-loop-bandwidth-pm/records/RECORD-001-loop-bandwidth-phase-margin.md`
  combines them with the loop-filter R/C data above to produce the actual
  loop-bandwidth/phase-margin numbers — **clearing** the
  `insufficient-evidence` marking on that row. The result is that the
  as-drawn filter meets neither stability criterion at any trim code
  (phase margin 1.55–20.33° against a ≥45° requirement, 0 of 90 corner
  combinations passing), and that record's own proposal section quantifies
  the `R1` resizing that would close it. The MOM band turns out to
  contribute ≈0.9° of that ~40° shortfall, so MOM-model uncertainty is not
  the binding term here. The jitter / ripple-attenuation figures are
  unaffected by that work and remain `insufficient-evidence` pending
  post-layout parasitics.
  `lock_detector.XCW`/`XDW.XC1` are not named by DR-003 Finding 2's own
  three-instance list and were not covered by this update.
  **Update (issue #38, Part of #16)**: their hysteresis-window sensitivity
  is now closed —
  `sim/sg13cmos5l-lock-detector-window/records/RECORD-001-window-hysteresis-chatter.md`
  runs the same ±20% MOM-model-uncertainty sweep on both instances at every
  PVT/resistor-corner point. The band moves the measured comparator window
  by 7–8% (not the dominant term). That record also finds, independent of
  the MOM band, that the block's assert window (0.219–0.409 ns) misses the
  ported ≥2.5 ns floor by 6–11×, that no hysteresis resolves against the
  ≥25%-of-window target at any of 92 corner points, and that the block
  chatters at all 92 — traced to the integrating node's own `XRPU`·`XCW`
  time constant (0.71–1.71 ns) sitting 1–3 orders of magnitude below the
  ported 1–25 MHz reference period at every corner, not to `cap_cmomi`'s
  MOM-model uncertainty specifically. The re-sizing this implies for
  `XRPU`/`XCW` (and possibly `XDW.XC1`, which also sets the comparator
  window) is filed as issue #52 (Part of #16), same discipline as the
  loop-filter `R1` resize proposal above.
  **Update (issue #52, Part of #16)**: that re-sizing has now landed and been
  re-verified —
  `sim/sg13cmos5l-lock-detector-window/records/RECORD-002-resized-window-hysteresis-chatter.md`.
  `XRPU` `l=6u`→`l=700u`, `XCW` `w=8u l=8u`→`w=40u l=40u`, `XDW.XC1`
  `w=4u l=4u`→`w=40u l=40u` (all three tabulated above). Two of row 16's
  three measurable criteria that RECORD-001 found failing are now **met at
  every corner re-measured**: the comparator window is 3.68–13.66 ns against
  the ≥2.5 ns floor (was 0.219–0.409 ns), and the block is **steady at the
  deep out-of-lock phase error at every ladder corner** (RECORD-001:
  chatter at 92/92). The **hysteresis criterion still fails**, and
  RECORD-002 root-causes it to two mechanisms that are both *outside* the
  three instances issue #52 resized — `schmitt_hv`'s two feedback devices
  are tied to the wrong rails (measured 1.1 mV of input-referred hysteresis
  as drawn vs. 932 mV for the classic connection), and the settled-`VWIN`
  vs. phase-error characteristic is far too steep for any Schmitt hysteresis
  to map onto a ≥25%-of-window phase-error width, which is set by the
  `XRPU`/`XMPD` strength ratio rather than by `R·C`. Both are filed as issue #66,
  not silently fixed here.
  **Update (issue #66, Part of #16)**: both terms are now fixed and
  re-measured —
  `sim/sg13cmos5l-lock-detector-window/records/RECORD-003-hysteresis-fix.md`.
  **All three of row 16's measurable criteria now pass**, and neither fix
  spends anything issue #52 bought (`XRPU`, `XCW` and `XDW.XC1` are untouched
  by #66; `R·C` and the assert window were re-measured rather than assumed):

  - **`schmitt_hv`'s two feedback devices are on the classic connection.** A
    six-transistor CMOS Schmitt gets its hysteresis from feedback devices
    pulling the internal stack nodes toward the *opposite* rail from their own
    stack; both were tied to the same rail, leaving the cell with no state
    memory at all. `XMP3` `np OUT VDD VDD` → `VSS OUT np VDD` and `XMN3`
    `nn OUT VSS VSS` → `VDD OUT nn VSS`. Measured input-referred hysteresis
    **0.88–1.58 mV → 804 mV–1.058 V** (26.3–30.3% of `VDD`) over 3 MOS corners
    × 3 temperatures × 3 supplies. **The identical defect was in the SG13G2
    sibling `design/schmitt_hv.sch` and is fixed in the same change**, and
    measured there too rather than argued across — see "SG13G2 sibling" below.
  - **`XMPD` re-sized `w=2u l=0.5u` → `w=0.25u l=16u`** (`L/W` 0.25 → 64).
    The settled integrating-node voltage is the balance between `XRPU`'s
    charge over one *reference period* and `XMPD`'s discharge over one `WIDE`
    pulse, `VWIN ≈ VDD − I_sat(XMPD)·R(XRPU)·(τ − t_win)/T_ref`, so the
    `XRPU`/`XMPD` strength ratio — not `R·C` — sets how wide *in phase error*
    the `VWIN` transition is, and therefore how much phase-error hysteresis a
    given Schmitt voltage hysteresis buys. `XMPD` is the only device in that
    expression that is not already spoken for by #52's `R·C` requirement,
    which is why it is the knob.

  `XMPD`'s value is a **two-sided measured bound**, not a pick
  (`sim/sg13cmos5l-lock-detector-window/corners/xmpd_sizing.csv`). `T_ref` is
  in the numerator above, so the hysteresis in units of the window is
  *proportional to* `T_ref` and the **fast** end of row 2's range is the
  binding one for row 16's hysteresis criterion — the opposite end from the
  one that bound #52's `R·C` criterion. Weakening `XMPD` raises hysteresis but
  simultaneously pushes the assert/de-assert thresholds out; `w=0.25u l=16u`
  is the sizing that clears both bounds at once:

  | Bound, both measured | Corner | `w=0.5u l=16u` | **`w=0.25u l=16u`** | `w=0.25u l=32u` |
  |---|---|---|---|---|
  | Hysteresis ≥ 0.25× window (row 16) | `mos_ff`/`res_wcs`/−40 °C, 24.4 MHz | 0.239× — **fails** | **0.495× — 1.98×** | passes |
  | De-assert threshold inside one reference period | `mos_tt`/`res_bcs`/125 °C, 3.5 MHz | 11.4× window = 32% of `T_ref` | **18.2× window = 51% of `T_ref`** | **> 24× window = > 67% — off the end of the sweep** |

  Measured against the changed block, all three of row 16's criteria pass:
  assert window **3.688–11.24 ns** at 102/102 points (worst-case margin
  1.475×, unchanged — `XMPD` is not inside `delaywin_hv`); hysteresis
  **50–800% of the window, 0 of 21 corners below the ≥25% criterion**, worst
  case 50% at the 24.4 MHz corners; **`steady` at 21/21** on the synthetic **20×**-window
  reference-leading probe (RECORD-002 probed 10×). `R·C` re-extracts **byte-identical**
  to RECORD-002 at 8.0–19.5× `T_ref`, so #52's margin is confirmed spent by
  nothing.

  **One real cost, measured and attributed rather than hidden.** The
  out-of-lock supply current in row 11's `lock_detector` domain re-bounds from
  2.48–95.1 µA to **2.47–234 µA**. The top of that range is *not* a switching
  cost: it is `schmitt_hv` crowbar current while `VWIN` rests **between** the
  now-widely-separated trip points, which the fixed 10×-window probe lands
  inside at slow-end corners. Controlled directly — the same deck at a 20×
  probe (beyond de-assert everywhere) gives 57.9 µA for this block against
  46.7 µA for RECORD-002's, i.e. the genuinely out-of-lock current rose ~24%,
  not 2.5×. The readout has no output stage and its input is now *designed* to
  dwell between the rails; that residual is filed as a follow-up.

  **Update (issue #76, Part of #16)**: that follow-up is resolved —
  `sim/sg13cmos5l-lock-detector-window/records/RECORD-004-crowbar-current-mitigation.md`.
  **Decided by measurement, not argument, that the crowbar current is an
  accepted residual in realistic operation, and mitigated anyway.** A
  closed-loop deck (`sim/sg13cmos5l-closed-loop-lock/testbench/run_closed_loop_vwin_dwell.sh`)
  instruments the pre-mitigation block inside a real acquisition — the same
  Part B proposal loop RECORD-003/004 of `sg13cmos5l-closed-loop-lock` measure
  genuine frequency lock on — at three initial control voltages, now a
  representative operating point since issue #72's `cp` mismatch (which had
  made the closed loop settle at an unrepresentative ~9.18%-of-`T_ref` static
  phase error) closed via #85. **`VWIN` never enters the hysteresis band in
  any of the three 20 µs acquisitions measured** (`dwell_frac` = 0.000000 at
  all three; the pre-#52 control block hits 0.0001 — 2 ns out of 20 µs — at
  one of the three). `RECORD-003`'s crowbar figure requires a *held, static*
  phase error the loop does not produce once it has acquired to within a few
  percent of `T_ref`.

  That result does not rule out every path to the band (a larger initial
  frequency error, a different PVT corner, or a mid-lock disturbance are
  untested), so `schmitt_hv`'s six channel lengths are lengthened `l=0.5u` →
  `l=2u` anyway — every `W` unchanged, so the trip-point *ratio* that sets
  hysteresis is nearly preserved (**0.978–1.036×** the hysteresis-in-volts,
  trip points moving at most −9/+27 mV rising and −34/+45 mV falling) while
  the crowbar current the feedback devices conduct against the input devices
  in the same stack — the mechanism a 6T Schmitt's hysteresis and its crowbar
  path share — drops **3.2–4.3×** at every measured corner (per-device I(V)
  sweep, `sim/sg13cmos5l-lock-detector-window/corners/schmitt_crowbar_variants.csv`,
  180 rows). Longer candidates (`l=4u`, `l=8u`) buy more reduction but were
  rejected: they measurably widen the static in-band phase-error zone enough
  to spend `XMPD`'s two-sided bound and push the slow-end de-assert threshold
  off the ladder that measures it — `l=2u` was verified *not* to have that
  cost (`band_zone_static_hystfix.csv` vs. `band_zone_static_crowbarfix.csv`,
  every corner within ~1.4 percentage points of `T_ref`, no systematic
  widening). **The identical change is landed on the SG13G2 sibling
  `design/schmitt_hv.sch` in this same change** — the crowbar mechanism is a
  property of the 6T Schmitt topology, not of either PDK's device models —
  matching the "both PDKs" precedent issue #66 set for the feedback rewiring.

  Re-verified against row 16 rather than assumed carried over: all three
  measurable criteria still pass, byte-identical to RECORD-003 on the two
  criteria `schmitt_hv` cannot touch (assert window, `R·C`) and unchanged in
  substance on hysteresis (50–800% of window, 0/21 below the 25% floor) and
  chatter (`steady` 21/21 on the synthetic 20×-window probe). Row 11's
  `lock_detector` domain re-bounds to **2.48–113 µA** (10×-window probe,
  down from 234 µA) / 40.75–103.29 µA (20×-window probe, now measured across
  the full 21-corner matrix rather than the single corner RECORD-003 spot-
  checked) — the ceiling on the residual is lowered without claiming the
  residual is common.

  **Phase-error threshold disclosure — `f_ref`-dependent by construction,
  accepted (issue #77, Part of #16):** `VWIN` settles to the balance between
  `XRPU`'s continuous charge over one *reference period* and `XMPD`'s
  discharge over one `WIDE` pulse, so `T_ref` sits in the denominator of the
  settling slope and the assert/de-assert phase-error thresholds scale with
  `1/f_ref`. At 3.5 and 24.4 MHz, RECORD-003's largest sampled in-lock
  widths were **11.7–24.4% of `T_ref`** on the discharged start and
  **18.7–36.6%** on the charged start at `mos_tt`/`res_typ`/27 °C
  (see RECORD-003 "What the re-size costs"). **[DR-006](../spec/decision-records/DR-006-lock-detector-fref-dependent-threshold.md)
  ratifies accepting this as intended topology behaviour rather than
  redesigning it**: `2AMLogic/gf180-pll`'s own `lock_detector` uses the
  identical continuous-pull-up / event-gated-pull-down integrator and has
  already disclosed the same `T_ref`-proportional limitation across three of
  its own records without a topology change. A consumer gating logic on
  `LOCK` should treat the phase-error threshold as a `T_ref`-relative
  quantity in this range, not a fixed number; DR-006 leaves open what happens
  below the ported 3.5 MHz floor, where gf180-pll's own (unmeasured) hand
  argument predicts chatter — this repo has not measured that regime either.

  **`LOCK` polarity is active-low** (`LOCK` = 0 means locked, `LOCK` = VDD
  means not locked), as netlisted and as measured
  on the body-fixed netlist (in-window rail `lo` in all 21 samples of
  [RECORD-011's ladder](../sim/sg13cmos5l-lock-detector-window/corners/ladder_bodyfix_batch.csv)).
  The consumer wrapper must export `LOCK_N` or invert the cell output for
  a high-true pin. It must qualify reference and feedback clock presence
  independently because idle UP and DN inputs can also drive `LOCK` low.
  Row 16 requires wrapper traces at startup, on sustained clock mismatch,
  on phase loss with both clocks running, on loss of either or both clocks,
  and through recovery. On phase release, ready must drop within the documented
  response time from settled raw `LOCK` high and stay low until fresh acquisition.
  On clock loss, ready must drop within the documented clock-loss timeout.
  At startup and after each outage the wrapper must qualify acquisition
  afresh. With both clocks running between the two trips, a low `LOCK`
  retained from idle precharge must leave ready inactive. Fresh acquisition
  requires consecutive one-to-one pairing of all REF and feedback rising
  edges. An unmatched edge invalidates the interval. After idle precharge,
  verify ready stays low at aligned 2:1 and 1:2 clock ratios, each held
  longer than the qualification interval. Also test each ratio from qualified
  1:1 clocks with ready high and raw `LOCK` held low during the mismatch.
  In each trace, measure the time from the first unmatched rising edge to
  ready low. Compare both latencies with the consumer’s published worst-case
  deadline in ns and verify ready stays low during the mismatch.
  After each test, restore 1:1 clocks inside the assertion trip and verify
  ready rises only after a full fresh qualification interval.
  [DR-015](../spec/decision-records/DR-015-lock-detector-fref-50mhz-and-lock-polarity.md)
  proposes 50 MHz as a detector rework target. The flag-trip targets
  are 11–25% of `T_ref` for assertion and 18–37% for de-assertion.
  At 3.5–24.4 MHz, grading the two trip brackets on RECORD-011's
  unpinned resistor model gives 7 passes, 6 misses and 6 unresolved
  among 19 real SG13CMOS5L points. The historical RECORD-003 ladder
  gives 7 passes, 5 misses and 7 unresolved. Both ideal-capacitor
  controls pass in each ladder. The pinned body-fixed ladder covers
  one nominal point. At 50 MHz the consumer's SG13G2 quasi-static nominal
  estimates exceed both ceilings; those are interpolated current-balance
  estimates, not graded `LOCK` transitions (DR-015 Decision 3, #302/#303).
  DR-015 Decision 2 (retirement of DR-006's ratified 12–37% span) is deferred
  alongside Decision 3 (the proposed trip band). The consumer must supply
  its maximum tolerable phase error while qualified ready is high and its
  acquisition and jitter budgets before both decisions can be explicitly
  ratified on #296 with supporting #302/#303 evidence. DR-006's ratified
  disclosure remains in force until then. With valid clocks the flag asserts
  low on the inward trip. It can remain low between the two trips on the
  outward sweep while `XMPD` pulses and charge balance keeps `VWIN` above
  the Schmitt release threshold (DR-015 Decision 4).

**Rail boundary**: DR-003 Finding 3's recommendation (Challenge #6's "1.2V
digital / 3.3V analog" is the wrapper's I/O-boundary convention only,
internal design stays all-3.3V per DR-002) is ratified by
[`spec/decision-records/DR-004-sg13cmos5l-rail-boundary-ratification.md`](../spec/decision-records/DR-004-sg13cmos5l-rail-boundary-ratification.md),
using the now-drawn SG13CMOS5L block boundary pins (`vco`'s `B0`/`B1`
band-select, `divider_chain`'s `P0`–`P5` N-select, `lock_detector`'s `LOCK`)
as evidence — see that record for the full reasoning and its own scope
boundary (no chip-level `pll_top`/pad-ring wrapper is drawn by this port).

**Netlist export**: `design/sg13cmos5l/netlist.sh` and `design/netlist.sh`
are both thin wrappers over the same shared pipeline,
`design/lib/netlist-export.sh` (issue #45) -- same `--top`/`--check`/`--klt`
interface, same six blocks, same expected-`.subckt` connectivity guard --
each wrapper just parameterizes the shared script with its own design
directory (`design/sg13cmos5l/` vs `design/`) and PDK label
(`ihp-sg13cmos5l` vs `ihp-sg13g2`):

```bash
export PDK_ROOT=/path/to/pdk/root
export PDK=ihp-sg13cmos5l

./design/sg13cmos5l/netlist.sh                 # rewrite design/sg13cmos5l/netlist/*.spice
./design/sg13cmos5l/netlist.sh --check         # fail if any committed export is stale
```

All six blocks net-list cleanly against the installed SG13CMOS5L PDK, with
zero `Symbol not found` errors, zero `IS MISSING` pin reports, zero
auto-generated `netN` names, and zero remaining `cap_cmim` instances in any
export (`grep -rL cap_cmim design/sg13cmos5l/netlist/*.spice` — all six
files). `design/netlist.sh --check` (the original SG13G2 target) was
re-verified to still pass unchanged after this port — SG13G2's own six
committed netlists are byte-identical to before this issue.

A full `ngspice` DC operating-point run on the cap-swap-bearing blocks
(`loop_filter`, `vco`, `lock_detector`) was attempted beyond the netlisting
acceptance bar above, and blocked on undefined process-corner parameters
(e.g. `rz`) that this repo's own `sim/` scaffolding — which does not exist
yet even for SG13G2 (DR-003's own Context) — would normally resolve via a
committed testbench's corner-library `.include`. Building that scaffolding
is the sim-campaign follow-up issue's job, not this schematic-port issue's;
recorded here per this repo's own "no claim without a testbench" discipline
so this is a documented attempt, not a silent gap.

## Tooling/PDK friction encountered in this issue

None rising to the friction protocol's bar beyond what "Device choices and
the LVS deck" above already cites (both gaps pre-existing and already
tracked). `xschem -n -x -q -r` netlisted every one of the 24 schematics
committed here (18 leaf cells + the 6 named top-level blocks) cleanly
against a real, fetched SG13G2 PDK install, with zero `Symbol not found`
errors, zero `IS MISSING` pin reports, and zero auto-generated `netN` names
in any `.subckt` port list.

**SG13CMOS5L port (issue #22)**: same clean result — `xschem` netlisted all
24 SG13CMOS5L schematics against the installed `ihp-sg13cmos5l` PDK with the
same three zero counts above, so no new `klayout-tools`/tool gap is filed by
this issue (this is a schematic/netlist-only pass; no layout or LVS deck was
exercised here to surface one).
