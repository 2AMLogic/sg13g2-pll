# RECORD-010: the sized swallow path, its two extractions and the matched comparisons (issue #519)

- **Slug**: `sg13cmos5l-klt-pex-signoff`
- **Issue**: #519. RECORD-009 left the matched 640 MHz comparison at 7 of 8
  with the hot N=127 point counting 128, and measured a control that widens
  the whole swallow path of XD0 by 1.25 to 127 on that extraction. This
  record lands that sizing on both PDK trees (DR-018, §2), draws it, and
  finds that **a control is not a layout**: on the sized design's own
  extraction the launch into the MODOUT flop misses its capture and the hot
  point counts 126, because the flow's packed width-variant piece holds
  `XI2` with `XDFFM`'s sized inverters two groups away from `XN2`, and
  `XD0.nm` grows from 28 to 322 um of trunk (§3-§7). All four sizing controls
  tested on that extraction miscount (§7). The floorplan now cuts a cell's
  width variant on the cell's own sub-block boundaries, so every sized piece sits beside the
  unit-width piece of its sub-blocks, and ranks the launch and return nets
  with the toggle loop (§8); on that extraction the record's hot probes,
  settled counts and matched comparison follow in §9-§10.
- **Status of #519**: **the 640 MHz gate is met on the second candidate --
  8 of 8 on its own full extraction -- and the promotion is not done.** The
  first unchecked acceptance criterion's comparison, record, six-block
  successor, DRC, ERC and LVS are delivered (§9-§10); the manifest
  citations, the gated leg, the canonical envelopes and the digital rows
  (the second and third criteria) are untouched, per the issue's gate, and
  are listed in §11.

## 1. What this record delivers

| Item | Where |
| --- | --- |
| `nand2_hv_first`, `nand3_hv_first`, `nor2_hv_first` on both PDK trees; XD0's swallow path on the sized cells | `design/`, `design/sg13cmos5l/`, DR-018 |
| First candidate's layout record (56 groups), divider GDS `sha256:15718dc9…1892` | `layout/sg13cmos5l-pll/reports/20261221-030006-7a271499/` |
| ERC on that GDS | `layout/sg13cmos5l-pll/reports/20261221-031200-7a271499-erc/` |
| Nominal PEX envelope on that GDS, archived uncited | `reports/refresh519/candidate-20261221-030006-7a271499/`, `compare640-r10/pex/` |
| First candidate's hot probes, matched comparison (7 of 8, hot N=127 = 126), launch timing, settled controls | `compare640-r10/` |
| Matched width-variant chunks and the measured net weights | `layout/bin/cmos5l_floorplan.py`, `layout/bin/pll_cmos5l_layout.py` |
| Second candidate's layout record (60 groups), divider GDS `sha256:7a6e5b3e…0d28` | `layout/sg13cmos5l-pll/reports/20261221-034901-49a4c45a/` |
| ERC on that GDS | `layout/sg13cmos5l-pll/reports/20261221-035700-49a4c45a-erc/` |
| Second candidate's nominal PEX envelope, hot probes, settled counts, matched comparison | `reports/refresh519/candidate-20261221-034901-49a4c45a/`, `compare640-r11/` |
| SG13G2 placement record with the sized export | `layout/pll/reports/20261221-041201-c0c0b2f9/` |
| Tools: `scale_devices.py` groups for the launch and release controls; `modulus_path.py analyze` reports a one-shot that never opens | `compare640/diag/` |

## 2. The decision: DR-018's eighteen devices on the swallow path

On RECORD-009's extraction the control `xdffm,launch,term,xnor` at x1.25
counts 127 on all five settled periods. Each of the four smaller selections
tested there (MODOUT flop, launch, swallow term, and MODOUT flop plus launch)
counts 128. Mapped to the schematic the full control is eighteen MOS devices
of `div23_cell_first`:

- `XDFFM` is `dff_tg_hv_first` (DR-017's cell: `XICLK`, `XICKBB`, `XBQ` on
  `inv1p25x_hv`), six devices;
- `XI1` and `XI2` are `inv1p25x_hv`, four;
- `XN2` is `nand2_hv_first`: `nand2_hv` with its A2 branch, Q's, widened
  (`MP2`, `MN2`), and `XN3` is `nand3_hv_first`: `nand3_hv` with its A1 and
  A3 branches, MODIN's and MODOUT's, widened (`MP1`, `MP3`, `MN1`, `MN3`)
  and its P branch at the unit widths, six;
- `XNOR` is `nor2_hv_first`: `nor2_hv` with its A branch, Q's, widened
  (`MP1`, `MN1`), two.

The branch selections are the control's: `scale_devices.py` finds the same
devices by their nets on the extraction (§6), and every other device of the
chain, XD1..XD5 and `XFRT` included, keeps its width. Topology, instance
names and pin interfaces are the shared cells'; the registered modulus
(DR-016) is untouched. With DR-017's six, twenty-four devices of XD0 carry
the 1.25x widths. Only `divider_chain.spice` changed on either tree
(`design/sg13cmos5l/netlist/divider_chain.spice`
`sha256:8a5c4401a295bf7d8c9084dd6a9cf3ff0230147a613ae511aca4e7d4c088a03a`,
`design/netlist/divider_chain.spice`
`sha256:50648fdbdd6fbf7b65d7255aea0da7abe767a2a50f736b9bb67b310b7cd88ae1`,
at `7a271499`); the item-1 inventory re-attests 60 schematics (84 checks)
and no item status changes.

## 3. The first candidate's physical result

`run-pll-cmos5l-layout-flow.sh` at klt 0.8.0 / KLayout 0.30.14 from the
committed tree at `7a271499`, record `20261221-030006-7a271499`:

- **divider_chain**: 56 groups, every group DRC-clean and re-extracted
  matching the schematic, block DRC clean, **LVS `match` 394/394 devices,
  181/181 nets**. The flow's cell-locality split then packed each
  twelve-device width variant into two chunks of consecutive sub-blocks
  under the eight-device cap -- `{XN3, XI1, XNOR, XDFFQ, XN2}` and
  `{XI2, XDFFM}` -- and the search placed them where their nets pulled:
  `XDFFM` | variant 1 | `XDFFQ` | `XN3`/`XNOR` | variant 0 | `XN2`. Routed
  wire 79 028 um. `pll_divider_chain.gds` is
  `sha256:15718dc931fc6967b48e5a53f6fecd87efef5c0d3ac4109fa2290190f0451892`.
- The other five blocks are byte-identical to `20261220-234004-bbec8b04`,
  and `check_lvs_coverage.py --record` passes for all six blocks.
- **ERC** (`20261221-031200-7a271499-erc`, committed specs unchanged): both
  specs `erc_status: clean`, 117 gates, input bound to the GDS hash.
- **Nominal PEX envelope** (klt 0.8.0 / KLayout 0.30.14 / ngspice-47, one
  corner, the committed request unmodified): `status: pass`, 2/0/0,
  `body_bias: biased`, `div_period_s` delta -0.0 %, retained netlist
  `sha256:b3988134b8f77fff17ed80b78c5fd404f962e07adc4726c69e449cebdc3a8e4b`.
  Its reference leg is the canonical `dut/pll_divider_chain.schematic.sp`
  (`sha256:b3aa65b2…`), not yet regenerated for the sized export: the
  envelope compares divide-by-64 periods, which the sizing does not change,
  and the flattened sized leg (`sha256:6a0c19a2…4caf`) is archived beside it
  (`reports/refresh519/candidate-20261221-030006-7a271499/`).

## 4. The hot probes on that extraction

`make_hot_probes.py`, the 64 ns probe of RECORD-008 at 125 C, run locally
with ngspice-47 and the pinned model bytes (`diag/summary.txt`,
`diag/edge_stats.txt`). VDD/2 up-crossings in 64 ns, and `xdiv.ck1`'s
median 10 %-90 % rise:

| CKIN MHz | Leg | N | `ck` | `ck1` | `ck2` | `ck3` | `ck4` | `ck5` | `net1` | `xd0_dq` | `ck1` rise ns |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 640 | extracted | 64 | 41 | **20** | 10 | 5 | 3 | 2 | 0 | 21 | 0.467 |
| 640 | extracted | 127 | 41 | **20** | 10 | 5 | 3 | 2 | **1** | 21 | 0.472 |
| 672 | extracted | 64 | 43 | **15** | 7 | 4 | 2 | 1 | 0 | 15 | 0.511 |
| 672 | extracted | 127 | 43 | **15** | 7 | 4 | 2 | 1 | 14 | 15 | 0.495 |
| 704 | extracted | 64 | 46 | **15** | 8 | 4 | 2 | 1 | 0 | 16 | 0.465 |
| 704 | extracted | 127 | 46 | **15** | 8 | 4 | 2 | 1 | 0 | 16 | 0.470 |
| 640 | schematic | 64 | 41 | 20 | 10 | 5 | 3 | 2 | 0 | 21 | 0.360 |
| 640 | schematic | 127 | 41 | 20 | 10 | 5 | 3 | 2 | 20 | 21 | 0.368 |

The divide-by-two holds at 640 MHz on both words and the bracket is
RECORD-009's (640 pass, 672 fail). What moved is `net1`, XD0's MODOUT: at
N=127 it crosses once in 64 ns where RECORD-009's extraction gave 20. The
MODOUT one-shot is not opening.

## 5. The matched comparison on that layout

Same generator, collector and strict scorer as RECORD-006 to 009. Schematic
leg: the sized export frozen as
`netlist-snapshots/divider_chain_swallow_sized.spice` (`sha256:8a5c4401…03a`).
Extracted leg: the direct DUT `build-extracted-dut.py` built from the
retained netlist (26 `.ic` nodes, the same `.ic` map `sha256:fab411a3…e036`
as RECORD-008 and 009, DUT `sha256:8b8b3496…4a8`), whose twenty-four 1.25x
cards are the devices §2 names. Same pinned model bytes as RECORD-009 on all
eleven files in both legs. Submitted by klt `0.10.10.dev13+gaada6084542d`, run
by ngspice-47 on the fleet; every unit `pass` (exit 0).

| Point | N | Schematic | This layout, extracted |
| --- | --- | --- | --- |
| `mos_tt` / 27 C, 640 MHz | 64 | `exact` 5 x 64 | `exact` 5 x 64 |
| `mos_tt` / 27 C, 640 MHz | 127 | `exact` 5 x 127 | `exact` 5 x 127 |
| `mos_tt` / 125 C, 640 MHz | 64 | `exact` 5 x 64 | `exact` 5 x 64 |
| `mos_tt` / 125 C, 640 MHz | 127 | `exact` 5 x 127 | `miscount` 5 x **126** |

**COMPARISON FAIL**, 7 of 8 (`score.py` exit 1). Extracted jobs
`klt-sim-8bba46272ce8`, `klt-sim-d73167705b0f`, `klt-sim-8beda1e85747`,
`klt-sim-6cf9af65a239` (151-305 s each); schematic jobs
`klt-sim-129eae7e210e`, `klt-sim-e5bdeeae4264` (130-284 s).
The local settled screen (`settled_counts.py` on the hot N=127 unit, the
leg's own deck against the leg's own DUT) gives the same five periods of 126
before the fleet runs (`diag/settled/`).

So the sizing that counts 127 as a control on RECORD-009's wire counts 126
on its own: the record-009 failure (no release, 128) is replaced by #515's
original symptom (no swallow, 126).

## 6. Why it counts 126: the launch into the MODOUT flop

`modulus_path.py` renders the hot N=127 unit's deck with twenty XD0
modulus-path nodes from 396 to 620 ns. On this extraction **no CKIN edge in
the four periods after MODIN rises finds Q low with MODOUT high: the
one-shot never opens**, and `net1` does not rise in the window
(`diag/modulus/`). The analyzer therefore times the launch that sets
MODOUT after each edge that raises Q. In all four periods, `dmodout`
crosses mid-supply 21–22 ps before the sampling edge and capture fails:

| After the edge that raises Q | Q rise | `dmodout` rise | sampling edge | `dmodout` lead | MODOUT flop's master after that edge |
| --- | --- | --- | --- | --- | --- |
| 4 periods | 1064-1065 ps | 1541-1542 ps | 1562-1563 ps | **21-22 ps** | rises +85 to +100 ps, falls back +310 to +325 ps |

On RECORD-009's extraction the `dmodout` falling transition at 1462 ps
preceded the sampling edge by 100 ps. Here the master starts to follow
`dmodout` after the sampling edge and falls back before the input gate has
closed. The flop never captures a 1, MODOUT stays low, the swallow term
never asserts and the chain counts 126. The waveform measures transition
timing. The flop's setup requirement remains unmeasured.

Per net, PEX capacitance beside `cap_model.py` on each record's own
`compose.divider_chain.json`, with RECORD-009's extraction:

| Net | RECORD-009: trunk um, PEX fF | This record: trunk um, PEX fF |
| --- | --- | --- |
| `XD0.nm` | 28.5, 7.8 | **322.0, 26.9** |
| `XD0.XDFFQ.CLKB` | 105.1, 12.3 | 162.5, 16.1 |
| `XD0.XDFFQ.CKBB` | 122.4, 13.6 | 179.8, 17.3 |
| `XD0.XDFFQ.SB` | 119.8, 13.8 | 185.4, 18.1 |
| `XD0.XDFFM.CKBB` | 56.2, 8.3 | 126.9, 13.1 |
| `XD0.dmodout` | 357.9, 28.6 | 113.8, 13.0 |
| `net1` (XD0's MODOUT) | 292.5, 24.2 | 264.5, 22.6 |
| `XD0.dq` | 154.6, 13.2 | 130.3, 11.7 |
| `XD0.nt` | 53.3, 10.5 | 111.5, 14.5 |
| `XD0.t1` | 21.5, 6.5 | 95.3, 11.4 |
| `ck1` | 349.3, 27.0 | 300.1, 23.9 |

Over all 181 nets the model gives 5.784 pF against the PEX's 6.326 pF (ratio
1.094). The launch path is Q -> `XN2` -> `nm` -> `XI2` -> `dmodout`: the
sized `XI2` sat in the variant piece with `XDFFM`'s sized inverters, two
groups from `XN2`'s unit-width P branch, and `nm` carries 19 fF more wire
than RECORD-009; the toggle flop's own clock nodes grew 4 fF each because
its sized inverters were two groups from its latch. The sizing did what it
was measured to do; the wire it was measured on did not come with it.

## 7. Sizing controls on the first extraction

**Diagnostic controls, not extractions and not a design.** The hot N=127
unit's own deck against control DUTs on this record's DUT
(`scale_devices.py`, `diag/settled-controls*/`):

| Control | Devices | Settled counts |
| --- | --- | --- |
| as extracted (§5) | -- | 126 126 126 126 126 |
| `xn2_q,xnor` x0.8: the two branches Q drives back to the unit widths | 4 | 137 138 137 138 |
| `xdffq_qb` x1.2 (x1.5 overall): the toggle flop's Q driver | 2 | 128 128 128 128 128 |
| `qb` x1.2 then `xnor_t` x1.25: both Q drivers at x1.5, `XNOR`'s t1 branch | 6 | 128 128 128 128 128 |
| `qb` x1.2 then `xnor_t,xn2_p,xn3_p` x1.25: both Q drivers at x1.5 and every XD0 logic gate whole | 10 | 128 128 128 128 128 |

A faster Q driver opens the one-shot again and the count returns to
RECORD-009's 128; widening every logic gate of the stage on top of it still
counts 128. Returning both Q-driven branches to unit width together gives
137/138. Each branch's individual necessity remains unknown, as does
whether a different sizing would give an exact count on this wire.

## 8. The floorplan remedy: matched width-variant chunks

The wire is the variable, so the flow changes, not the design:

- `cell_subblock_chunks` cuts every placement group of a schematic cell on
  that cell's own sub-block boundaries (the order a topological merge of the
  groups' sequences agrees on, each sub-block counted at its largest size in
  any one group), so a width variant only one cell instantiates is split
  into the same pieces as the cell's unit-width group. `split_block_groups_by_cell`
  emits them chunk by chunk, the sized pair after the unit pair, so the seed
  keeps them together. On `divider_chain` XD0's 1.25x devices become four
  matched pieces per flavour -- `{XN3, XI1, XNOR}`, `{XDFFQ}`, `{XN2, XI2}`,
  `{XDFFM}` -- beside the unit pieces `{XN3, XNOR}`, `{XDFFQ}`, `{XN2}`,
  `{XDFFM}`.
- `NET_WEIGHT_OVERRIDES` ranks the first stage's forward nets at four times
  its cell (two before) and `XD0.nm` and `XD0.dmodout`, the launch path, at
  eight with `ck1` and `XD0.dq`; `net1` at four. The weights are a
  placement priority read off §6, not a timing model.
- `modulus_path.py analyze` reports the case RECORD-009's analyzer stopped
  on: when no CKIN edge after MODIN rises finds Q low with MODOUT high, it
  says the one-shot never opens and times the launch instead (§6).

`layout/tests` covers the shared boundaries (`cell_subblock_chunks`, the
matched pieces and their seed order) and the scorer's unchanged contract.

## 9. The second candidate's physical result

`run-pll-cmos5l-layout-flow.sh` at klt 0.8.0 / KLayout 0.30.14 from the
committed tree at `49a4c45a`, record `20261221-034901-49a4c45a`:

- **divider_chain**: 60 groups, every group DRC-clean and re-extracted
  matching the schematic, block DRC clean, **LVS `match` 394/394 devices,
  181/181 nets**. XD0 is one run of sixteen groups, each sized pair right
  behind the unit pair of its own sub-blocks: `XDFFQ` | its sized piece |
  `XN3`/`XNOR` | theirs | `XDFFM`'s sized piece | `XDFFM` | `XN2`/`XI2`'s
  sized piece | `XN2`. Routed wire 78 756 um. `pll_divider_chain.gds` is
  `sha256:7a6e5b3e85ba11c7324115fcbb60fec17e3c8803742ce12a896374874b0d0d28`.
- The other five blocks are byte-identical to `20261220-234004-bbec8b04`,
  and `check_lvs_coverage.py --record` passes for all six blocks.
- **ERC** (`20261221-035700-49a4c45a-erc`, committed specs unchanged): both
  specs `erc_status: clean`, 117 gates, input bound to the GDS hash.
- **Nominal PEX envelope** (same tools, one corner, the committed request
  unmodified): `status: pass`, 2/0/0, `body_bias: biased`, every mismatch
  field null, `div_period_s` delta -0.001 %, `ck_period_s` 0.0 %, input
  bound to the GDS hash and reference leg as in §3. Retained netlist
  `sha256:19b5aed01c9fa8f53509efa71b8eb80e95045b2b5b6c7a74e67a8bf5ae3a08b5`,
  archived uncited under `reports/refresh519/candidate-20261221-034901-49a4c45a/`
  and `compare640-r11/pex/`.
- **SG13G2**: `run-pll-layout-flow.sh`, record `20261221-041201-c0c0b2f9`
  (`layout/pll/reports/`): `divider_chain` 4/4 groups drawn, 394 devices,
  the block re-extracted matching the sized export. The placement-only flow
  has no deck-based DRC/LVS; the other blocks' verdicts are the previous
  record's.

Per net, PEX capacitance beside `cap_model.py` on the second record's own
`compose.divider_chain.json`, against the first:

| Net | First candidate: trunk um, PEX fF | Second: trunk um, PEX fF |
| --- | --- | --- |
| `XD0.nm` | 322.0, 26.9 | **46.2, 6.3** |
| `net1` (XD0's MODOUT) | 264.5, 22.6 | **80.3, 10.5** |
| `XD0.dmodout` | 113.8, 13.0 | 88.5, 8.9 |
| `XD0.XDFFQ.CLKB` | 162.5, 16.1 | 114.8, 13.3 |
| `XD0.XDFFQ.CKBB` | 179.8, 17.3 | 122.4, 13.9 |
| `XD0.XDFFQ.SB` | 185.4, 18.1 | 103.3, 13.0 |
| `XD0.XDFFM.CLKB` | 127.5, 13.1 | 111.5, 12.4 |
| `XD0.XDFFM.CKBB` | 126.9, 13.1 | 114.0, 12.5 |
| `XD0.nt` | 111.5, 14.5 | 54.5, 11.1 |
| `XD0.t1` | 95.3, 11.4 | 61.1, 9.1 |
| `XD0.dq` | 130.3, 11.7 | 159.3, 13.6 |
| `ck1` | 300.1, 23.9 | **538.3, 39.2** |
| `P0` | 153.4, 14.2 | 296.3, 24.1 |
| `mod0` | 445.1, 37.3 | 567.0, 45.2 |

Over all 181 nets the model gives 5.767 pF against the PEX's 6.310 pF (ratio
1.094). Every net of the two one-period loops is shorter than on RECORD-009's
extraction: `nm` 7.8 -> 6.3 fF, `net1` 24.2 -> 10.5 fF, `dmodout` 28.6 -> 8.9
fF, the toggle flop's clock nodes 12.3-13.8 -> 13.0-13.9 fF. What paid is
`ck1`, the first stage's output into the next cell: 27.0 -> 39.2 fF, because
the chunk order puts `XN2` at the far end of XD0's run. `P0` and `mod0` are
on no critical edge of this comparison. The sized Q driver carries `ck1`'s
extra 12 fF at this temperature; a future flow change should watch it.

## 10. The matched comparison on that layout

**The settled screen passes first**: `settled_counts.py` on the hot N=127
unit's own deck against the leg's own DUT scores seven periods of 127, the
five settled ones included (`diag/settled/`).

Then the four matched points, same generator, collector and strict scorer.
Schematic leg: `netlist-snapshots/divider_chain_swallow_sized.spice`
(`sha256:8a5c4401…03a`, equal to `design/sg13cmos5l/netlist/divider_chain.spice`
at `7a271499` and `49a4c45a`). Extracted leg: the direct DUT from the
retained netlist (26 `.ic` nodes, `.ic` map `sha256:fab411a3…e036`, DUT
`sha256:208689272945a4f357c75dbe8f7d69749eeb8c8d361accc5e37e39e3d44dc40e`,
twelve NMOS cards at `W=2.5U` and twelve PMOS cards at `W=6.25U`). Staged
model bytes: `staged_pdk.sha256.csv` equal to RECORD-009's on all eleven
files in both legs. Submitted by klt `0.10.10.dev13+gaada6084542d`, run by
ngspice-47 on the fleet through `klt sim --backend batch --wait-for-capacity
600`; every unit `pass` (exit 0).

| Point | N | Schematic | This layout, extracted |
| --- | --- | --- | --- |
| `mos_tt` / 27 C, 640 MHz | 64 | `exact` 5 x 64 | `exact` 5 x 64 |
| `mos_tt` / 27 C, 640 MHz | 127 | `exact` 5 x 127 | `exact` 5 x 127 |
| `mos_tt` / 125 C, 640 MHz | 64 | `exact` 5 x 64 | `exact` 5 x 64 |
| `mos_tt` / 125 C, 640 MHz | 127 | `exact` 5 x 127 | **`exact` 5 x 127** |

**COMPARISON PASS, 8 of 8** (`score.py` exit 0). Extracted jobs
`klt-sim-64f9b0c16e59`, `klt-sim-660f5ea856f9`, `klt-sim-379a04034705`,
`klt-sim-e4d2ecd27919` (156-300 s each); schematic jobs
`klt-sim-f8e25283a159`, `klt-sim-2a1703249064` (132-257 s). The fleet's
worker PDK is the `f7bca326…` install with `models_staged: false`, as in
RECORD-007 to 009.

Against RECORD-009's 7 of 8, the hot N=127 point moves from 128 to 127 on
all five settled periods, and the three points that were exact stay exact.

**The hot probes** on this extraction (same probe as §4):

| CKIN MHz | Leg | N | `ck` | `ck1` | `ck2` | `ck3` | `ck4` | `ck5` | `net1` | `xd0_dq` | `ck1` rise ns |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 640 | extracted | 64 | 41 | **20** | 10 | 5 | 3 | 2 | 0 | 21 | 0.529 |
| 640 | extracted | 127 | 41 | **20** | 10 | 5 | 3 | 2 | **20** | 21 | 0.539 |
| 672 | extracted | 64 | 43 | **14** | 7 | 4 | 2 | 1 | 0 | 15 | 0.526 |
| 672 | extracted | 127 | 43 | **14** | 7 | 4 | 2 | 1 | 14 | 15 | 0.535 |
| 704 | extracted | 64 | 46 | **15** | 8 | 4 | 2 | 1 | 0 | 16 | 0.526 |
| 704 | extracted | 127 | 46 | **15** | 8 | 4 | 2 | 1 | 15 | 16 | 0.536 |
| 640 | schematic | 64 | 41 | 20 | 10 | 5 | 3 | 2 | 0 | 21 | 0.360 |
| 640 | schematic | 127 | 41 | 20 | 10 | 5 | 3 | 2 | 20 | 21 | 0.368 |

At 640 MHz MODOUT toggles again (`net1` 20 against 1 on the first
extraction), and the bracket is RECORD-009's: 640 MHz passes, 672 MHz fails,
with no point tested between. `ck1`'s rise is 0.53-0.54 ns against 0.45 ns
on RECORD-009's extraction: the first stage's output carries `ck1`'s extra
12 fF (§9) and still divides at 640 MHz. The 64 ns probe screens the
divide-by-two only, so it is the settled count and the comparison that
qualify the swallow.

**The swallow's return path** on this extraction (`modulus_path.py`,
`diag/modulus/`). MODIN rises 817 ps before the swallowing CKIN edge; the
next edge follows at +1563 ps:

| After the swallowing edge | 10 % | 50 % | 90 % | RECORD-009: 50 % |
| --- | --- | --- | --- | --- |
| `XD0_XDFFM_S` (MODOUT flop's slave node) falls | 172 ps | 441 ps | 933 ps | 491 ps |
| `net1` (MODOUT) falls | 757 ps | 856 ps | 946 ps | 939 ps |
| `XD0_nt` (NAND3) rises | 917 ps | 1032 ps | 1194 ps | 1133 ps |
| `XD0_t1` (swallow term) falls | 1071 ps | 1144 ps | 1213 ps | 1251 ps |
| `XD0_dq` (the toggle flop's D) rises | 1234 ps | **1438 ps** | 1835 ps | 1567 ps |

`dq` crosses mid-supply 125 ps before the edge that samples it, and Q first
rises at +2707 ps, within the next CKIN cycle (RECORD-009: +4024 ps, a cycle
late). The launch holds with more room than RECORD-009's 100 ps: on an
ordinary toggle Q falls at 1016 ps, `dmodout` at 1335 ps and the MODOUT
flop's master at 1429 ps, 133 ps before the edge that samples it.

## 11. What remains

1. **Promotion** (RECORD-005 section 8), on the second candidate's record
   `20261221-034901-49a4c45a`: move the manifest's `4.analog` citation to it,
   promote the sized, flattened divider leg to `dut/` and update
   `leg-provenance.json`, and produce the six canonical nominal PEX envelopes
   for that record with `run-klt-pex.sh` and the committed requests. On this
   host class the committed request runs unmodified (Friction), so the
   canonical divider envelope is not blocked here. Reuse the archived #652
   envelopes only where GDS, source, leg, deck/tool and request identities
   still match; the other five GDS are byte-identical, their exports too, but
   the item-1 envelope that attests the sources has changed.
2. **Restore `4.digital`, `7.digital` and `11.digital`** after that, with the
   coherent refresh of `2.analog`/`2.digital`, item 3's DRC citation and the
   analog PEX and ERC/LVS citations; retire the divider entry in
   `STALE_PENDING`, adapt the stale-pending tests, and regenerate the tier
   report so the three rows grade `met`.
3. **Margin.** The pass is at `mos_tt` only, 27 C and 125 C, 3.3 V, 640 MHz;
   the hot bracket of the second extraction is in §10's probes. `ck1` carries
   12 fF more than on RECORD-009's wire (§9) and `mod0` 9 fF more; both are
   placement costs the sizing absorbed, not margins anyone measured. The
   minimum sufficient sizing is still undetermined (DR-018): no subset of the
   eighteen devices has been screened on the second extraction.

The manifest, the gated leg, `STALE_PENDING`, the digital citations and the
tier report are unchanged by this record; `check_pex_coverage.py` still passes
with the divider exception. RECORD-001..009 and the earlier layout records are
unchanged. #514 owns the new topology and the 1562 MHz campaign.

## Friction, disclosed

- **This host runs the install's OSDI objects.** RECORD-009's host could not
  (AVX-512 code, no AVX-512 CPU); this one has the instructions, and the
  pinned `ihp-sg13g2` objects it stages carry none. The committed nominal
  request therefore ran unmodified on both candidates and no `LOCAL` rebuild
  was needed; the issue's host constraint is a property of the host class,
  not of the request. Nothing to change in the worker spec from this record.
- **The nominal envelopes' reference leg is the canonical, unsized one.**
  `klt pex` with the committed request compares against
  `dut/pll_divider_chain.schematic.sp` (`sha256:b3aa65b2…`), which
  RECORD-005 section 8's promotion regenerates for the sized export. The
  envelope measures divide-by-64 periods, which the sizing does not change;
  the sized export's flattened leg (`sha256:6a0c19a2…4caf`) is archived
  beside each envelope. The 640 MHz comparison, not the envelope, is what
  the sizing has to pass, and it compares the sized export on both legs.
- **The first candidate's layout record is archived with its failure.** The
  design is DR-018's in both candidates; only the flow's chunking differs, so
  the record is evidence of a floorplan defect and its repair, not of a
  second design. `layout/tests`' golden list carries both.
- `klt pex --extract-only` remains unreachable at klt 0.8.0
  (2AMLogic/klayout-tools#10050); the retained netlists are the runner's
  `--outdir` output.
- No deck or tool defect was found; nothing filed upstream. The packed
  chunking that failed the first candidate is this repo's own floorplan.

## Conditions

- **Tools**: klt 0.8.0 (`layout/requirements.txt` pin) with KLayout 0.30.14
  in the worktree's `layout/.venv` for drawing, DRC, extraction, LVS, ERC and
  PEX; klt `0.10.10.dev13+gaada6084542d` as the submitting client. Deck
  `sg13cmos5l` `sha256:5a43b8eb0e1a4c228169cd33d820bf75ca5640812587f68c07f24f4aa2a1738f`.
- **Simulator**: ngspice-47; both comparisons on the batch fleet, the probes,
  the controls and both nominal envelopes on the local host with the pinned
  objects of the first Friction item.
- **PDK**: extraction, DRC, LVS and ERC from `/home/ubuntu/share/pdk`
  (`ihp-sg13cmos5l`, the `f7bca326…` install). Comparison model bytes: the
  `sim/README.md` pins (`ihp-sg13cmos5l 607e18d4bd9214a52575c194b4181ef449f9252f`,
  `ihp-sg13g2 5cccb161f7492697cfa52eb14dc03beb00bdca9e`), staged beside every
  deck as RECORD-008 describes; on this host they are the `ihp-sg13g2`
  install under `$PDK_ROOT`.
- **Design export**: `design/sg13cmos5l/netlist/divider_chain.spice`
  `sha256:8a5c4401a295bf7d8c9084dd6a9cf3ff0230147a613ae511aca4e7d4c088a03a`
  and `design/netlist/divider_chain.spice`
  `sha256:50648fdbdd6fbf7b65d7255aea0da7abe767a2a50f736b9bb67b310b7cd88ae1`
  at `7a271499` (first candidate) and `49a4c45a` (second).
- **Exports**: regenerated with xschem 3.4.7 against a scratch tree laid out
  as `netlist.yml` builds it, where `netlist.sh --check` passes on all six
  blocks of both trees, as RECORD-009 describes.

## Reproduction

Run from the root of a disposable checkout of this record, with `PDK_ROOT`
set to the nominal install's parent, `KLT` to the worktree venv's klt 0.8.0
and `KLT_PY` to that venv's python, `PINNED_PDK` to the pinned `ihp-sg13g2` tree
(the install under `$PDK_ROOT` on this host, whose objects run there:
Friction), and `CI_LAYOUT_PDK_ROOT` to a PDK root laid out as `netlist.yml`
builds it (section 2). Use absolute paths. The batch commands use the dev
client on `PATH`. For nominal PEX, the block uses the built OSDI objects
under `$PDK_ROOT/ihp-sg13g2/libs.tech/ngspice/osdi` by default. Set
`NOMINAL_OSDI_DIR` to their absolute directory if they are installed
elsewhere. The archived decks embed the paths of the checkout where they
were rendered, so the probe deck comparison normalizes those paths.

The default replay regenerates R11. To regenerate R10, set
`REPLAY_CANDIDATE=r10` and `R10_CHECKOUT` to the absolute path of a separate,
clean checkout of `7a271499`, the packed-floorplan revision from §3. Run
`layout/bin/setup-venv.sh` there first. Run the block below from the checkout
containing this record and both comparison archives. The layout drivers write
new report directories and update their respective `LATEST` pointers.

```bash
set -euo pipefail
signoff=sim/sg13cmos5l-klt-pex-signoff
cmp=$signoff/compare640
diag=$cmp/diag
pinned="$PINNED_PDK"
candidate=${REPLAY_CANDIDATE:-r11}
case "$candidate" in
  r10)
    layout_checkout=${R10_CHECKOUT:?Set R10_CHECKOUT to the packed-floorplan checkout}
    test "$(git -C "$layout_checkout" rev-parse HEAD)" = "$(git rev-parse 7a271499)"
    gds=sha256:15718dc931fc6967b48e5a53f6fecd87efef5c0d3ac4109fa2290190f0451892
    expected_score_exit=1
    ;;
  r11)
    layout_checkout=$PWD
    gds=sha256:7a6e5b3e85ba11c7324115fcbb60fec17e3c8803742ce12a896374874b0d0d28
    expected_score_exit=0
    ;;
  *)
    echo "REPLAY_CANDIDATE must be r10 or r11" >&2
    exit 2
    ;;
esac
root=$signoff/compare640-$candidate
units=n64_mos_tt_27c_3v3_f0640,n127_mos_tt_27c_3v3_f0640,n64_mos_tt_125c_3v3_f0640,n127_mos_tt_125c_3v3_f0640
gen=sim/sg13cmos5l-divider-max-frequency/testbench/gen_maxfreq_requests.py
snapshot=sim/sg13cmos5l-divider-max-frequency/netlist-snapshots/divider_chain_swallow_sized.spice
work=$(mktemp -d "${TMPDIR:-/tmp}/compare640-$candidate.XXXXXX")

# 2: the exports regenerate from the schematics; the stamp and the envelope follow.
PDK_ROOT="$CI_LAYOUT_PDK_ROOT" design/netlist.sh --check
PDK_ROOT="$CI_LAYOUT_PDK_ROOT" design/sg13cmos5l/netlist.sh --check
python3 -B manifests/check_netlist_stamp.py
"$KLT" signoff --attest 1 --inventory manifests/inventories/item-1.json --check manifests/inventories/item-1.envelope.json

# 3 or 9: validate the fresh six-block record and divider GDS before replaying
# ERC and nominal PEX. Save their outputs outside the archived reports.
reports=$layout_checkout/layout/sg13cmos5l-pll/reports
read -r previous_record_id < "$reports/LATEST"
PDK_ROOT="$PDK_ROOT" "$layout_checkout/layout/bin/run-pll-cmos5l-layout-flow.sh"
read -r record_id < "$reports/LATEST"
if [[ -z "$record_id" || "$record_id" == "$previous_record_id" ]]; then
  echo "Layout replay did not advance $reports/LATEST" >&2
  exit 1
fi
record=$reports/$record_id
divider_gds=$record/pll_divider_chain.gds
python3 -B manifests/check_lvs_coverage.py --record "$record"
printf '%s  %s\n' "${gds#sha256:}" "$divider_gds" | sha256sum -c -
for spec in erc-supply-spec erc-welltie-check-spec; do
  erc_exit=0
  PDK_ROOT="$PDK_ROOT" "$KLT" erc "$divider_gds" "layout/sg13cmos5l-pll/$spec.json" \
    --format json > "$work/$spec.json" || erc_exit=$?
  # ERC can return 4 for unchecked antenna coverage.
  [[ "$erc_exit" == 0 || "$erc_exit" == 4 ]]
  jq -e --arg gds "$gds" \
    '.erc_status == "clean" and .provenance.input.content_hash == $gds' "$work/$spec.json"
done
PEX_WORK="$work/pex"
# Resolve the testbench and OSDI file paths in a scratch copy of the request.
jq --arg netlist "$PWD/$signoff/dut/tb_divider_chain.sp" \
  --arg osdi "${NOMINAL_OSDI_DIR:-$PDK_ROOT/ihp-sg13g2/libs.tech/ngspice/osdi}" \
  '.netlist = $netlist | .options.osdi_preload |= map($osdi + "/" + (split("/") | last))' \
  "$signoff/requests/divider_chain.request.json" > "$work/divider_chain.request.json"
"$KLT" pex "$divider_gds" "$work/divider_chain.request.json" \
  --deck sg13cmos5l --top pll_divider_chain --pdk ihp-sg13cmos5l --pdk-root "$PDK_ROOT" \
  --pins CKIN,CKIN_VCO,DIVOUT,FB,P0,P1,P2,P3,P4,P5,VDD_DIV,VSS --backend local \
  --outdir "$PEX_WORK" -o "$PEX_WORK/pll_divider_chain.pex.spice" --format json > "$work/pex.divider_chain.json"
jq -e --arg gds "$gds" \
  '.status == "pass" and .provenance.input.content_hash == $gds' "$work/pex.divider_chain.json"
cmp "$PEX_WORK/pll_divider_chain.pex.spice" "$root/pex/pll_divider_chain.pex.spice"
python3 -I "$cmp/build-extracted-dut.py" --pex "$PEX_WORK/pll_divider_chain.pex.spice" \
  --source-gds "$divider_gds" --layout-gds "$gds" \
  --out "$work/dut/divider_chain.pex.spice" --ic-map "$work/dut/ic-map.json"
# The generated DUT records the fresh GDS path. Compare its digest and netlist.
normalize_dut() { sed '4s#^\* .* (sha256:#* (sha256:#' "$1"; }
diff <(normalize_dut "$work/dut/divider_chain.pex.spice") \
     <(normalize_dut "$root/dut/divider_chain.pex.spice")
cmp "$work/dut/ic-map.json" "$root/dut/ic-map.json"
"$KLT_PY" -I "$diag/cap_model.py" "$record/compose.divider_chain.json" \
  "$PEX_WORK/pll_divider_chain.pex.spice" | diff - "$root/diag/cap_model.txt"
if [[ "$candidate" == r11 ]]; then
  PDK_ROOT="$PDK_ROOT" layout/bin/run-pll-layout-flow.sh
fi

# 5 or 10: the settled screen, then both matched legs on the pinned model bytes.
python3 -I "$diag/settled_counts.py" --compare640 "$root" --leg extracted \
  --unit n127_mos_tt_125c_3v3_f0640 --pinned-pdk "$pinned" --out "$work/settled" \
  --dut asis="$work/dut/divider_chain.pex.spice" | diff - "$root/diag/settled/summary.txt"
python3 -I "$gen" --pinned-pdk "$pinned" --dut-snapshot "$snapshot" --outdir "$work/schematic" coarse --units "$units"
python3 -I "$gen" --pinned-pdk "$pinned" --dut-snapshot "$work/dut/divider_chain.pex.spice" \
  --ic-map "$work/dut/ic-map.json" --outdir "$work/extracted" coarse --units "$units" --timeout-s 1800
# Compare staged names and hashes on both legs. Source paths depend on the host.
python3 - "$root" "$work" <<'PY'
import csv
import sys
from pathlib import Path

def hashes(root, leg):
    with (root / leg / "staged_pdk.sha256.csv").open(newline="") as stream:
        return {row["staged_name"]: row["sha256"] for row in csv.DictReader(stream)}

archive, generated = map(Path, sys.argv[1:])
for leg in ("schematic", "extracted"):
    if hashes(generated, leg) != hashes(archive, leg):
        raise SystemExit(f"{leg}: staged PDK bytes differ from the archive")
PY
cmp "$work/schematic/decks/divider_chain.spice" "$root/schematic/decks/divider_chain.spice"
for leg in schematic extracted; do
  stage=$work/$leg; run=$stage/run-coarse; results=$work/results/$leg; mkdir -p "$results"
  klt sim "$stage/coarse.request.json" --backend batch --submit-only --wait-for-capacity 600 -o "$run" --format json
  klt sim "$stage/coarse.request.json" --backend batch --attach "$run/batch-shards.json" \
    -o "$run" --format json --report-out "$stage/coarse.report.json"
  python3 -I sim/sg13cmos5l-divider-max-frequency/testbench/collect_maxfreq.py "$run" "$stage/coarse.report.json" \
    --phase coarse --manifestdir "$stage" --outdircorners "$results"
  jq -r '.units[] | [.id, .stdout] | @tsv' "$stage/coarse.report.json" |
    while IFS=$'\t' read -r unit logfile; do cp "$run/$logfile" "$results/stdout-$unit.txt"; done
done
score_exit=0
python3 -I "$cmp/score.py" --root "$work" --schematic-dut "$snapshot" \
  --extracted-dut "$work/dut/divider_chain.pex.spice" --ic-map "$work/dut/ic-map.json" || score_exit=$?
test "$score_exit" -eq "$expected_score_exit"
# R10 expects one count failure; compare each unit's checks as well as counts.
diff <(jq '[.results[] | {leg, unit, verdict, counts, pass, problems}]' "$root/results/summary.json") \
     <(jq '[.results[] | {leg, unit, verdict, counts, pass, problems}]' "$work/results/summary.json")

# 4, 6, 7 and 10: the archived probe decks re-render from each root, then
# replay with the pinned cards and this host's objects. A deck names its
# checkout's absolute path and its own wave file, so the re-render is
# compared with both blanked.
blank() { sed -E -e "s#/[^ ]*/sim/sg13cmos5l-klt-pex-signoff/#<repo>/sim/sg13cmos5l-klt-pex-signoff/#g" -e "s#^(wrdata ')\S+#\1<out>#" "$1"; }
probes=$(mktemp -d "$PWD/compare640-r1x-probes.XXXXXX")
for pair in "compare640-r10 r10" "compare640-r11 r11"; do
  read -r name tag <<<"$pair"
  r=$signoff/$name
  python3 -I "$diag/make_hot_probes.py" --compare640 "$r" --out "$probes/$tag" --tag "$tag" --legs extracted --words 64,127 --freqs-mhz 640,672,704
  python3 -I "$diag/make_hot_probes.py" --compare640 "$r" --out "$probes/$tag" --tag "$tag" --legs schematic --words 64,127 --freqs-mhz 640
  python3 -I "$diag/modulus_path.py" render --compare640 "$r" --out "$probes/$tag/modulus" --tag "$tag"
  for f in "$probes/$tag"/waves-*.sp; do diff <(blank "$f") <(blank "$r/diag/$(basename "$f")"); done
  diff <(blank "$probes/$tag/modulus/waves-extracted-125c-n127-modulus-$tag.sp") \
       <(blank "$r/diag/modulus/waves-extracted-125c-n127-modulus-$tag.sp")
  python3 -I "$diag/replay_probes.py" --root "$r" --pinned-pdk "$pinned" --out "$probes/out-$tag" \
    "$r/diag/"waves-*.sp "$r/diag/modulus/"waves-*.sp
  python3 -I "$diag/summarize.py" "$probes/out-$tag/bracket/"waves-*.txt > "$probes/out-$tag/summary.txt"
  python3 -I "$diag/edge_stats.py" "$probes/out-$tag/bracket/"waves-*.txt > "$probes/out-$tag/edge_stats.txt"
  diff "$probes/out-$tag/summary.txt" "$r/diag/summary.txt"
  diff "$probes/out-$tag/edge_stats.txt" "$r/diag/edge_stats.txt"
  python3 -I "$diag/modulus_path.py" analyze "$probes/out-$tag/modulus/waves-extracted-125c-n127-modulus-$tag.txt" | diff - "$r/diag/modulus/summary.txt"
done

# 5 and 7: the first candidate's own settled screen and its controls, the
# control DUTs rebuilt from scale_devices.py's own groups.
first=$signoff/compare640-r10
python3 -I "$diag/settled_counts.py" --compare640 "$first" --leg extracted \
  --unit n127_mos_tt_125c_3v3_f0640 --pinned-pdk "$pinned" --out "$probes/first" \
  --dut asis="$first/dut/divider_chain.pex.spice" | diff - "$first/diag/settled/summary.txt"
python3 -I "$diag/scale_devices.py" "$first/dut/divider_chain.pex.spice" --alpha 0.8 --targets xn2_q,xnor --out "$probes/qload-unit.spice"
python3 -I "$diag/scale_devices.py" "$first/dut/divider_chain.pex.spice" --alpha 1.2 --targets xdffq_qb --out "$probes/xbq-x1p5.spice"
python3 -I "$diag/scale_devices.py" "$first/dut/divider_chain.pex.spice" --alpha 1.2 --targets qb --out "$probes/q15.spice"
python3 -I "$diag/scale_devices.py" "$probes/q15.spice" --alpha 1.25 --targets xnor_t --out "$probes/q15-xnor.spice"
python3 -I "$diag/scale_devices.py" "$probes/q15.spice" --alpha 1.25 --targets xnor_t,xn2_p,xn3_p --out "$probes/q15-logic.spice"
python3 -I "$diag/settled_counts.py" --compare640 "$first" --leg extracted --unit n127_mos_tt_125c_3v3_f0640 \
  --pinned-pdk "$pinned" --out "$probes/controls" \
  --dut qload-unit="$probes/qload-unit.spice" --dut xbq-x1p5="$probes/xbq-x1p5.spice" \
  --dut q15-xnor="$probes/q15-xnor.spice" --dut q15-logic="$probes/q15-logic.spice" > "$probes/controls.txt"
cat "$first/diag/settled-controls/summary.txt" "$first/diag/settled-controls2/summary.txt" | sort | diff - <(sort "$probes/controls.txt")

python3 -I -m unittest discover -s "$diag" -p "test_*.py"
(cd layout && .venv/bin/python -m pytest tests -q)
```

The record's own unit tests cover the shared boundaries, the matched pieces
and their seed order (`layout/tests`), the scorer's unchanged contract and
the new control groups (`compare640/diag/test_*.py`).
