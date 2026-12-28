# RECORD-008: the group-order search, forward-path weights and the hot extracted bracket (issue #519)

- **Slug**: `sg13cmos5l-klt-pex-signoff`
- **Issue**: #519. RECORD-007 left the matched 640 MHz comparison at 6 of 8 with
  two hot (125 °C) extracted points miscounting, and called the size of the
  timing deficit an unverified estimate. This record does the two things the
  issue asked for next. It strengthens the placement search (§2) and weights
  it by the first stage's forward paths (§3), re-runs the whole physical
  chain on the result (§4) and the matched comparison (§5), and measures the
  hot extracted frequency bracket the next remedy must be sized against (§6).
  The comparison is **still 6 of 8**, with the same two hot miscounts; the
  highest tested pass for the hot extracted first stage is **608 MHz** and
  the first tested failure is **640 MHz**. The target is 5.3 % above that
  passing point. On the same extraction (§7), x1.25 is the smallest tested
  width scale on six devices of `XD0.XDFFQ` that restores the exact chain
  for both programming words.
  RECORD-001..007 and the earlier layout records are unchanged.
- **Status of #519**: **not delivered.** Nothing in the manifest, the gated
  leg, the nominal envelopes, `STALE_PENDING` or the digital citations moved.
  What remains is quantified in §8.

## 1. What this record delivers

| Item | Where |
| --- | --- |
| Group-order annealing inside the cell-locality pass (`_anneal_order`, `_SpanModel.reorder`) | `layout/bin/cmos5l_floorplan.py` |
| Eight-device chunks, forward-path and keeper net weights, weight-aware track order | `layout/bin/pll_cmos5l_layout.py` |
| Layout record (52 groups), divider GDS `sha256:5b6af326…117e` | `layout/sg13cmos5l-pll/reports/20261220-214103-bdb16ce5-dirty/` |
| The same flow re-run from the committed tree, same GDS | `layout/sg13cmos5l-pll/reports/20261220-221427-8d323954/` |
| ERC on that GDS (supply, well tie) | `layout/sg13cmos5l-pll/reports/20261220-215800-bdb16ce5-dirty/` |
| Nominal PEX envelope on that GDS, archived uncited | `sim/sg13cmos5l-klt-pex-signoff/reports/refresh519/candidate-20261220-214103-bdb16ce5-dirty/` |
| Matched comparison, both legs, strict scorer (6 of 8) | `sim/sg13cmos5l-klt-pex-signoff/compare640-r8/` |
| Hot extracted and schematic frequency bracket, 125 °C, 480-640 MHz, both legs | `compare640-r8/diag/` (`summary.txt`, `edge_stats.txt`, decks and dumps) |
| Sizing control on the extracted DUT, x1.25 / x1.5 / x2, both words | `compare640/diag/scale_devices.py`, `compare640-r8/diag/size/` |
| Per-net PEX capacitance beside the geometry-priced model | `compare640-r8/diag/cap_model.{txt,json}` |

## 2. The search was the bottleneck, not only the weights

RECORD-007 §4 seeded the member->slot order by annealing and left the *group*
order to a first-improvement descent from the brick seed. Re-running that
pass on the same 38 groups with other weights (XD1 at 1 instead of 2, the
stage clock at x16 instead of x4) moved `ck1` by under 4 fF and kept every
cell's chunks together: the descent converged to the same cell-grouped
order, and `ck1` stayed near 510 um. The group order was never searched
past one descent.

So the pass now alternates slot rounds with group-order rounds
(`_anneal_order`, fixed iteration count and RNG seed as before): swaps of two
groups within `ORDER_SWAP_WINDOW` (8) positions, reversals of such a segment
(which keeps its width, so no group outside it moves) and reinsertions, each
evaluated incrementally by `_SpanModel.reorder`/`unreorder` -- only the moved
groups' terminals shift and only their nets' spans are recomputed. The
existing descent then polishes both axes. `model.check()` still proves the
bookkeeping against the router's own terminals at the end, and
`test_span_model_reorder_bookkeeping_is_exact` proves a scored-and-undone
move of each family leaves the model byte-identical.

Measured on the plan-order seed, weighted span: 121 274 um at the seed,
70 244 after the alternated annealing, 70 226 after the descent (the
candidate's own trace was 96 866 -> 94 155 -> 66 620 on a different weight
set, not comparable). With the RECORD-007 weights alone the order search
brings `ck1` from 36.7 to 26.7 fF and `XD0.dq` from 25.7 to 15.2 fF.

The routing style still bounds what any order can do. Each chunk's p-group
(7.0 um per device) and n-group (4.0 um per device) sit side by side, so a
net joining n- and p-devices of two chunks spans at least one group width;
`ck1` must reach both of XD1's clock inverters, which sit in two different
flip-flops. A channel between a p-row and an n-row would stack the groups,
but 181 tracks at 0.6 um put 109 um of channel between the rows and the far
row's risers would cross all of it. Routing the trunks on Metal4 saves 6 %
per um (0.061 against 0.065 fF/um; the deck's parasitic coefficients are
sidewall-dominated). Neither was pursued.

## 3. Chunks, weights and tracks

- **Chunks of 8 devices** (`CELL_GROUP_MAX_DEVICES`). The first stage's
  chunks become its combinational logic (`XN3`, `XI1`, `XNOR`; 6 devices),
  `XDFFQ` alone (11), `XN2` with `XI2` (3) and `XDFFM` alone (11); the six
  divider cells cut into four chunks each and `XFRT` (eleven one-device
  sub-blocks) into two, 26 placement groups per flavour. A sub-block is
  still never cut and the n- and p-group of a chunk hold the same sub-blocks.
- **Only XD0 carries a cell weight** (4.0). At 8 devices per chunk the
  search had enough freedom that XD1's weight of 2 pulled XD1's chunks
  against XD0's and left `ck1` and `XD0.dq` long.
- **Forward paths up, keeper nodes down.** In divide-by-two the stage's loop
  is `CKIN` -> `CLKB` -> `CKBB` -> `S` -> `SB` -> `Q` -> `XNOR` -> `dq` -> the
  master node; in divide-by-three `Q` -> `XN2` -> `XI2` -> `dmodout` and
  `XDFFM`'s `Q` -> `XN3` -> `XI1` -> `XNOR` -> `dq` are on it as well. Those
  nodes (`DIVIDER_FORWARD_NETS`) rank at twice the cell; the latch keepers
  (`MB`, `MFB`, `SFB`, `DIVIDER_KEEPER_NETS`), on no forward path, at a
  quarter -- a slow keeper loop only weakens the feedback the input must
  overpower while the latch is transparent. `ck1` (x8) and `XD0.dq` (x4) sit
  on every loop the stage closes in both modes and rank above the rest;
  `CKIN` (x4), `P0` and `net1` (x2) complete the first stage's inputs.
- **Tracks by weight.** Within a cell rank the track order now sorts by
  descending net weight before pin count, so the first stage's forward nodes
  ride below its keeper nodes whatever their pin count. The supply rails
  (weight 4, most pins) move from tracks 0-1 to 19-20: their own wire
  capacitance rises (`VDD_DIV` 408 -> 563 fF, `VSS` 302 -> 451 fF), which
  the ideal-source testbench does not see and which is disclosed rather than
  claimed harmless for the powered block.

What each lever is worth, from the placement-only harness (the same code
path as the flow, verified equal to the flow's own compose record,
78 218.42 um), as modelled capacitance on the first stage's forward-path
nodes (`FWD`, nineteen nets) and on `ck1` / `XD0.dq`:

| Placement | Groups | `FWD` fF | `ck1` fF | `XD0.dq` fF |
| --- | --- | --- | --- | --- |
| RECORD-007 candidate (16-device chunks, descent on order, XD0 x4 / XD1 x2) | 38 | 260 | 36.7 | 25.7 |
| Order search, same chunks and weights | 38 | -- | 26.7 | 15.2 |
| Order search, 8-device chunks, same weights | 52 | -- | 27.7 | 16.1 |
| Order search, 8-device chunks, forward x2 / keeper x0.25, `CKIN` x4, `P0` x2 | 52 | 231 | 29.6 or 38.3 (two seeds) | 16.9 or 25.8 |
| The above with `ck1` x8 and `XD0.dq` x4 (this record) | 52 | 218 | 28.7 | 9.8 |

The last line trades the divide-by-three path's `dmodout` and `net1` (now
25 and 22 fF) for the divide-by-two loop both programming words share.

## 4. The physical result

`run-pll-cmos5l-layout-flow.sh` at klt 0.8.0 / KLayout 0.30.14 (the venv
resolved 0.30.14; RECORD-007's run was 0.30.12 -- the ERC and PEX
provenance below record the version actually used). Record
`20261220-214103-bdb16ce5-dirty`: the record id says `-dirty` because the
floorplan changes were uncommitted in the worktree when the flow ran, and
this is the record the extraction, the envelope and the comparison below
bind to. Re-run from the committed tree, the flow wrote
`20261220-221427-8d323954` with the **same** divider GDS
(`sha256:5b6af326…117e`) and byte-identical `plan.json`, `build.json` and
every `compose.*.json`; both records pass
`check_lvs_coverage.py --record` for all six blocks.

- **divider_chain**: 52 groups, every group DRC-clean and re-extracted
  matching the schematic, block DRC clean with 0 violations, extraction 394
  devices / 181 nets, **LVS `match` 394/394 devices, 181/181 nets**. Routed
  wire 78 218 um (the candidate: 77 318; the extra is the 14 additional group
  cells and the supplies' risers). `pll_divider_chain.gds` is
  `sha256:5b6af326aef9b26d61e13c425620f3910b803e934205577f4b0c8de78296117e`.
- **The other five blocks are byte-identical** to `20261220-195731-5ed5d91f`
  and `20261220-151915-125f9674` (`cmp` on each GDS).
- **ERC** (`run-erc.sh` in `20261220-215800-bdb16ce5-dirty`, committed specs
  unchanged): both specs `erc_status: clean`, 0 findings, 117 gates,
  `VDD_DIV` and `VSS` one island each, `provenance.input.content_hash` equal
  to the record's own GDS -- the verdicts of `20261220-201000-5ed5d91f`.
  Antenna half `not_checked` as before.
- **Nominal PEX envelope** (`run-klt-pex.sh divider_chain` with `PEX_WORK`,
  klt 0.8.0 / KLayout 0.30.14 / ngspice-47, one corner): `status: pass`,
  2/0/0, `body_bias: biased`, every mismatch field null, `div_period_s`
  delta -0.002 %, `ck_period_s` 0.0 %, input bound to the GDS hash above and
  reference to the repaired leg (`sha256:37f31345…eb6`). Archived uncited
  under `reports/refresh519/candidate-20261220-214103-bdb16ce5-dirty/`; the
  manifest still names the authoritative record. The retained netlist is
  `sha256:9ae636995601683036edaaae96bc7a2c0622451816e7ea907817b47a428f1930`
  (`compare640-r8/pex/`).

Per net, PEX netlist (`C<net> <net> vsubs`) beside `cap_model.py` on this
record's own `compose.divider_chain.json`, with the RECORD-007 candidate's
PEX value:

| Net | Track | Trunk um | Riser um | Model fF | PEX fF | Candidate PEX fF |
| --- | --- | --- | --- | --- | --- | --- |
| `ck1` | 0 | 400.8 | 35.1 | 28.7 | 30.2 | 38.1 |
| `XD0.XDFFQ.CLKB` | 5 | 65.6 | 51.8 | 8.2 | 9.6 | 13.9 |
| `XD0.XDFFQ.CKBB` | 10 | 82.6 | 56.6 | 9.7 | 10.9 | 13.2 |
| `XD0.XDFFQ.S` | 11 | 78.2 | 61.3 | 9.8 | 11.5 | 11.4 |
| `XD0.XDFFQ.SB` | 12 | 83.6 | 63.8 | 10.3 | 11.5 | 10.3 |
| `XD0.XDFFQ.M` | 6 | 72.2 | 57.7 | 9.1 | 11.5 | 15.7 |
| `XD0.XDFFM.CLKB` | 3 | 82.1 | 42.2 | 8.6 | 10.0 | 11.4 |
| `XD0.XDFFM.CKBB` | 7 | 84.0 | 45.8 | 9.0 | 10.1 | 9.8 |
| `XD0.XDFFM.M` | 4 | 108.9 | 48.1 | 10.8 | 13.2 | 12.3 |
| `XD0.dq` | 1 | 128.2 | 19.5 | 9.8 | 11.5 | 27.4 |
| `XD0.dmodout` | 16 | 328.5 | 51.8 | 25.3 | 26.7 | 16.1 |
| `net1` | 18 | 278.0 | 56.6 | 22.4 | 23.3 | 15.7 |
| `CKIN` | 2 | 144.0 | 19.2 | 10.8 | 11.2 | 16.9 |
| `P0` | 15 | 96.4 | 50.4 | 10.1 | 10.6 | 22.2 |
| `mod0` | 21 | 428.2 | 96.2 | 35.2 | 36.2 | 32.3 |

Over all 181 nets the model gives 5.730 pF against the PEX's 6.268 pF
(ratio 1.094, the Metal1 pads and vias it does not draw). Over the nineteen
forward-path nets the PEX capacitance falls from 286 to 244 fF; the median
`XD0.*` node is 10.9 fF (candidate 11.3).

## 5. The matched comparison on this layout

Same generator, collector and scorer as RECORD-006/007
(`gen_maxfreq_requests.py coarse --units`, `collect_maxfreq.py --phase
coarse`, `compare640/score.py --root compare640-r8 --extracted-dut
compare640-r8/dut/divider_chain.pex.spice --ic-map compare640-r8/dut/ic-map.json`),
same four points, same pinned model bytes (`staged_pdk.sha256.csv` equal to
the candidate's on all eleven files in both legs), same `.ic` map
(`sha256:fab411a3…fe036`). Schematic leg: the repaired snapshot
(`divider_chain_repaired.spice`). Extracted leg: the direct DUT
`build-extracted-dut.py` built from the retained netlist (26 `.ic` nodes,
DUT `sha256:e798f5de…21ad`). Submitted by klt `0.10.10.dev6+gac2c15e84175`,
run by ngspice-47 on the fleet through `klt sim --backend batch
--wait-for-capacity 600`; every unit `pass` (exit 0).

| Point | N | Schematic | This layout, extracted |
| --- | --- | --- | --- |
| `mos_tt` / 27 °C, 640 MHz | 64 | `exact` 5 x 64 | `exact` 5 x 64 |
| `mos_tt` / 27 °C, 640 MHz | 127 | `exact` 5 x 127 | `exact` 5 x 127 |
| `mos_tt` / 125 °C, 640 MHz | 64 | `exact` 5 x 64 | `miscount` 2 x **96** |
| `mos_tt` / 125 °C, 640 MHz | 127 | `exact` 5 x 127 | `miscount` 2 x **191** |

**COMPARISON FAIL**, 6 of 8 (`score.py` exit 1). Extracted jobs
`klt-sim-15b481a8f0ee`, `klt-sim-9541b292593d`, `klt-sim-a1b6ac05e5ed`,
`klt-sim-89c03a256bdc` (engine time 211 / 432 / 197 / 385 s); schematic jobs
`klt-sim-7ef71177b9a1`, `klt-sim-4b7c777483f1`. The fleet's worker PDK is the
`f7bca326…` install with `models_staged: false` and no stamp comparison, as in
RECORD-007; the decks name the staged pin bytes beside themselves.

## 6. The hot bracket, measured

Same 64 ns probe as RECORD-007 §6 (`make_probes.py`'s deck transform on this
root's own `n64_mos_tt_125c_3v3_f0640.sp` deck, fifteen nodes at 20 ps),
run locally with ngspice-47 on both legs, with the drive line's period set
to 480, 512, 544, 576 and 608 MHz (high time half a period less 80 ps, as
the generator writes it). VDD/2 up-crossings in 64 ns, and `xdiv.ck1`'s
median 10 %-90 % rise:

| CKIN MHz | `ck` | `ck1` schematic | `ck1` extracted | `ck1` rise, schematic ns | `ck1` rise, extracted ns |
| --- | --- | --- | --- | --- | --- |
| 640 | 41 | 20 | **14** | 0.388 | 0.547 |
| 608 | 39 | 19 | 19 | 0.388 | 0.546 |
| 576 | 37 | 18 | 18 | 0.389 | 0.545 |
| 544 | 35 | 17 | 17 | 0.389 | 0.545 |
| 512 | 33 | 16 | 16 | 0.389 | 0.546 |
| 480 | 31 | 15 | 15 | 0.389 | 0.547 |

The extracted first stage divides by two at each tested frequency through 608 MHz
and drops every third edge at 640 MHz, exactly the RECORD-007 candidate's
symptom (14 edges, 0.580 ns) with a 0.03 ns faster `ck1`. The same chain at
27 °C and 640 MHz counts 41 / 20 / 10 / 5 / 3 / 2 with a 0.447 ns rise
(`waves-extracted-27c-r8`, the candidate's 0.479). So:

- The measured bracket at 125 °C is **608 MHz pass, 640 MHz fail**. No
  frequencies were tested between those samples. The 640 MHz target is
  5.3 % above the highest tested pass, so the increase needed by this probe
  could be smaller. The schematic is exact at 864 MHz (RECORD-003).
- `ck1`'s rise is 0.16 ns slower than the schematic's at every frequency and
  does not depend on frequency; it is a property of the node (30 fF of wire
  on a net whose only loads are six gates and two drains), not of the
  period. The tested input periods are 1.5625 ns (fail) and 1.645 ns (pass)
  for the extracted stage. The schematic stage passed at a 1.157 ns input
  period in RECORD-003.

## 7. Sizing control on the extracted DUT

**These are diagnostic controls, not extractions and not a design; they
qualify nothing.** The same 125 °C / 640 MHz probes, on both programming
words, with every `sg13_hv_nmos`/`sg13_hv_pmos` card of `XD0.XDFFQ`'s clock
inverters (`XICLK`, `XICKBB`) and Q driver (`XBQ`) -- six devices, found by
the nets they join -- scaled by a constant in W, AS, AD, PS and PD on the
*extracted* DUT of this record. Other logical SPICE cards retain their
content. The script drops blank lines and rewraps continuations, which
can change the file hash even at x1 (`diag/scale_devices.py` and
`diag/test_scale_devices.py`). The sized devices carry this layout's wire.

| Scale | N | `ck` | `ck1` | `ck2` | `ck3` | `ck4` | `ck5` | `net1` | `ck1` 10-90 ns |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| x1 (this record's DUT) | 64 | 41 | **14** | 7 | 4 | 2 | 1 | 0 | 0.547 |
| x1 (this record's DUT) | 127 | 41 | **14** | 7 | 4 | 2 | 1 | 1 | 0.557 |
| x1.25 | 64 | 41 | 20 | 10 | 5 | 3 | 2 | 0 | 0.458 |
| x1.25 | 127 | 41 | 20 | 10 | 5 | 3 | 2 | 20 | 0.465 |
| x1.5 | 64 | 41 | 20 | 10 | 5 | 3 | 2 | 0 | 0.403 |
| x1.5 | 127 | 41 | 20 | 10 | 5 | 3 | 2 | 20 | 0.408 |
| x2 | 64 | 41 | 20 | 10 | 5 | 3 | 2 | 0 | 0.341 |
| x2 | 127 | 41 | 20 | 10 | 5 | 3 | 2 | 20 | 0.343 |

x1.25 is the smallest tested passing width scale at 125 °C and 640 MHz
for both programming words. The x1 control fails, and widths between x1
and x1.25 are untested. At x1.25, `net1` (`XDFFM`'s Q, the swallow path)
toggles again for N=127. The 64 ns probe screens the first stage. A new
extraction and the strict scorer are required to verify the full feedback
period counts. The scaled DUTs the decks ran are archived beside them
(`diag/size/dut-size{1.25,1.5,2}.spice`, `sha256 d8a97b8e…`, `89ed771e…`,
`2e535670…`).

## 8. What remains

The two 125 °C extracted points still fail the matched comparison. Of the
stage's forward-path wire (244 fF), `ck1`
(30 fF), `mod0` (36 fF), `dmodout` (27 fF) and `net1` (23 fF) are the four
largest, and §2 says why no order of these groups shortens them much: each
joins two chunks' n- and p-groups across at least one group width. Halving
the divide-by-two loop's wire would reduce the loop's capacitance by about
7 %, and the placement search is within a few fF of
what this routing style allows.

The next remedy is therefore the one the issue names second: **localized
sizing of the first stage, tied to this bracket** -- `XD0.XDFFQ`'s clock
inverters and Q driver. The x1.25 passing control and x1.5 rise time give
starting points for a sized layout with its own extraction. The screen is
the 125 °C probe at 640 MHz on both
words (16 s per point locally) before any batch submission. That changes
the design export, so it regenerates the matched schematic snapshot and the
physical and extracted evidence together, and it widens the two placement
groups those six devices sit in (new W variants), which the cell-locality
split must keep beside their chunk's other flavour. A device-size decision
on both PDK siblings is a decision record (CLAUDE.md). RECORD-005 §8 for
promotion once eight results pass. No deck or tool defect was found;
nothing filed upstream.

## Friction, disclosed

- `klt pex --extract-only` remains unreachable at klt 0.8.0
  (2AMLogic/klayout-tools#10050); the retained netlist is again the nominal
  runner's `PEX_WORK` output.
- **This host's `ihp-sg13cmos5l/libs.tech/ngspice/` is a real directory**
  (the `f7bca326` install's own model files), not the pin's relative
  symlinks into `ihp-sg13g2`. Staging from it produced six model files and
  three OSDI binaries whose sha256 differ from RECORD-006/007's
  `staged_pdk.sha256.csv`. The comparison here staged from a scratch tree
  whose `libs.tech/ngspice/{models,osdi}` are symlinks into the installed
  `ihp-sg13g2` (`.fetched-version` 0.3.0, the `5cccb161` pin), which is
  what the pin's layout resolves to; the staged bytes then equal the
  candidate's on all eleven files. `gen_maxfreq_requests.py` did not refuse
  the unpinned tree (it calls `resolve_pinned_pdk` without
  `verify_pin_readme`), so the equality of `staged_pdk.sha256.csv` against a
  prior leg is the check that caught it.
- The venv's KLayout is 0.30.14, not RECORD-007's 0.30.12.

## Conditions

- **Tools**: klt 0.8.0 (`layout/requirements.txt` pin) with KLayout 0.30.14
  in the worktree's `layout/.venv` for drawing, DRC, extraction, LVS, ERC
  and PEX; klt `0.10.10.dev6+gac2c15e84175` as the submitting client. Deck
  `sg13cmos5l` `sha256:5a43b8eb0e1a4c228169cd33d820bf75ca5640812587f68c07f24f4aa2a1738f`.
- **Simulator**: ngspice-47; the comparison on the batch fleet, the probes
  and the nominal envelope on the local host.
- **PDK**: extraction, DRC, LVS and ERC from `/home/ubuntu/share/pdk`
  (`ihp-sg13cmos5l`, the `f7bca32694fe…` install). Comparison model bytes:
  the `sim/README.md` pins (`ihp-sg13cmos5l 607e18d4bd9214a52575c194b4181ef449f9252f`,
  `ihp-sg13g2 5cccb161f7492697cfa52eb14dc03beb00bdca9e`), staged beside
  every deck from the `ihp-sg13g2` install as §Friction describes.
- **Design export**: `design/sg13cmos5l/netlist/divider_chain.spice`
  `sha256:eb91753a…28b0`, unchanged since #643.

## Reproduction

Run from the root of a scratch checkout of this commit, with `PDK_ROOT` set
to the nominal install's parent and `KLT` to the worktree venv's klt 0.8.0.
The batch commands use the dev client on `PATH`.

```bash
set -euo pipefail
signoff=sim/sg13cmos5l-klt-pex-signoff
cmp=$signoff/compare640
record=layout/sg13cmos5l-pll/reports/20261220-214103-bdb16ce5-dirty
gds=$record/pll_divider_chain.gds
manifest=manifests/sg13g2-pll.json
work=$(mktemp -d "$PWD/compare640-r8.XXXXXX")

# §4: the flow regenerates the record (the compose record is deterministic).
PDK_ROOT="$PDK_ROOT" layout/bin/run-pll-cmos5l-layout-flow.sh
KLT="$KLT" layout/sg13cmos5l-pll/reports/20261220-215800-bdb16ce5-dirty/run-erc.sh
gds_sha=5b6af326aef9b26d61e13c425620f3910b803e934205577f4b0c8de78296117e
schematic_sha=37f31345c191883631695d035e59cd71bac6985cf18f380100e49d826d7cbeb6
printf '%s  %s\n' "$gds_sha" "$gds" "$schematic_sha" \
  "$signoff/reports/refresh519/pll_divider_chain.schematic.sp" | sha256sum -c -

jq --arg file "$record/lvs.lock_detector.json" '.evidence["4.analog"].file = $file' \
  "$manifest" > "$work/manifest.json"
cp "$work/manifest.json" "$manifest"
cp "$signoff/reports/refresh519/pll_divider_chain.schematic.sp" "$signoff/dut/"
mkdir -p "$work/pex"
PEX_WORK="$work/pex" KLT="$KLT" PDK_ROOT="$PDK_ROOT" "$signoff/run-klt-pex.sh" divider_chain
jq -e --arg gds "sha256:$gds_sha" --arg schematic "sha256:$schematic_sha" \
  '.status == "pass" and .provenance.input.content_hash == $gds and
   .reference_netlist_sha256 == $schematic' "$signoff/reports/pex.divider_chain.json"
pex_sha=$(jq -er '.extraction.netlist_sha256' "$signoff/reports/pex.divider_chain.json")
printf '%s  %s\n' "$pex_sha" "$work/pex/pll_divider_chain.pex.spice" | sha256sum -c -
git checkout -- "$manifest" "$signoff/dut/pll_divider_chain.schematic.sp" \
  "$signoff/reports/pex.divider_chain.json"

# §5: both matched legs on the pinned model bytes (see Friction for PINNED_PDK).
python3 -I "$cmp/build-extracted-dut.py" --pex "$work/pex/pll_divider_chain.pex.spice" \
  --source-gds "$gds" --layout-gds "sha256:$gds_sha" \
  --out "$work/dut/divider_chain.pex.spice" --ic-map "$work/dut/ic-map.json"
units=n64_mos_tt_27c_3v3_f0640,n127_mos_tt_27c_3v3_f0640,n64_mos_tt_125c_3v3_f0640,n127_mos_tt_125c_3v3_f0640
python3 -I sim/sg13cmos5l-divider-max-frequency/testbench/gen_maxfreq_requests.py \
  --pinned-pdk "$PINNED_PDK" \
  --dut-snapshot sim/sg13cmos5l-divider-max-frequency/netlist-snapshots/divider_chain_repaired.spice \
  --outdir "$work/schematic" coarse --units "$units"
python3 -I sim/sg13cmos5l-divider-max-frequency/testbench/gen_maxfreq_requests.py \
  --pinned-pdk "$PINNED_PDK" --dut-snapshot "$work/dut/divider_chain.pex.spice" \
  --ic-map "$work/dut/ic-map.json" --outdir "$work/extracted" coarse --units "$units" --timeout-s 1800
cmp "$work/schematic/staged_pdk.sha256.csv" "$work/extracted/staged_pdk.sha256.csv"
diff <(cut -d, -f1,3 "$work/extracted/staged_pdk.sha256.csv") \
     <(cut -d, -f1,3 "$cmp/../compare640-cell-chunk/extracted/staged_pdk.sha256.csv")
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
score_status=0
python3 -I "$cmp/score.py" --root "$work" \
  --extracted-dut "$work/dut/divider_chain.pex.spice" --ic-map "$work/dut/ic-map.json" || score_status=$?
test "$score_status" -eq 1  # expected comparison failure at 6/8
outcomes='[.results[] | {leg, unit, verdict, counts, problems}]'
diff <(jq "$outcomes" "$signoff/compare640-r8/results/summary.json") \
     <(jq "$outcomes" "$work/results/summary.json")
```

The missing-stdout check can be run on the scratch results. Move one
`stdout-*.txt` file out of `$work/results/extracted/`, rerun the scorer, and
verify the missing-stdout error names the unit. Restore the file afterward.

### Replay the archived bracket and sizing probes

Run from a fresh checkout using ngspice-47 and the pinned SG13G2 model tree
with host-built `mosvar`, `psp103` and `psp103_nqs` OSDI files (see
[`sim/README.md`'s cold-start instructions](../../README.md#cold-start)).
The replay stages the model cards against the archived SHA-256 manifest and
records the local OSDI hashes. It uses the archived DUTs and writes decks
and waveforms under a scratch directory.

```bash
set -euo pipefail
signoff=sim/sg13cmos5l-klt-pex-signoff
diag=$signoff/compare640/diag
archive=$signoff/compare640-r8
probes=$(mktemp -d "$PWD/compare640-r8-probes.XXXXXX")

# Verify the three sized DUTs from the archived unscaled extraction.
for a in 1.25 1.5 2; do
  python3 -I "$diag/scale_devices.py" "$archive/dut/divider_chain.pex.spice" \
    --alpha "$a" --out "$probes/dut-size$a.spice"
  cmp "$probes/dut-size$a.spice" "$archive/diag/size/dut-size$a.spice"
done
python3 -I "$diag/replay_probes.py" --pinned-pdk "$PDK_ROOT/ihp-sg13g2" --out "$probes" \
  "$archive/diag/"waves-*.sp "$archive/diag/size/"waves-*.sp
for series in bracket size; do
  python3 -I "$diag/summarize.py" "$probes/$series/"waves-*.txt > "$probes/$series/summary.txt"
  python3 -I "$diag/edge_stats.py" "$probes/$series/"waves-*.txt > "$probes/$series/edge_stats.txt"
done
diff "$archive/diag/summary.txt" "$probes/bracket/summary.txt"
diff "$archive/diag/size/summary.txt" "$probes/size/summary.txt"
python3 -I -m unittest discover -s "$diag" -p "test_*.py"
```
