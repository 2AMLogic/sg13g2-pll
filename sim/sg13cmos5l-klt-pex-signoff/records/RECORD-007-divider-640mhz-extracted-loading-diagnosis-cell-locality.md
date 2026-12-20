# RECORD-007: the extracted divider's 640 MHz loading diagnosed — it is the route, not the extraction — and the first physical remedy (issue #519)

- **Slug**: `sg13cmos5l-klt-pex-signoff`
- **Issue**: #519. RECORD-006 left one question open: whether the 16.3 pF the
  `klt pex` netlist carries is what the silicon will see or the
  `sg13cmos5l` deck overstating it. This record answers it with arithmetic
  the reader can reproduce (§2), brackets the capacitance the gate tolerates
  with diagnostic controls (§3), and applies the remedy the answer dictates:
  a physical one. `divider_chain` is now placed by schematic cell and
  sub-block instead of by device type (§4), and the matched comparison was
  re-run on that layout's own full extraction (§5). RECORD-001..006 and the
  earlier layout records are unchanged.
- **Status of #519**: **not delivered.** The matched comparison is **6 of 8**:
  both extracted 27 °C points are `exact` on the full, unmodified extraction
  (N=127 counts `127 127 127 127 127`, the hot 126-count failure mode
  RECORD-003 repaired on the schematic and RECORD-006 could not reach on any
  extracted point), and both extracted 125 °C points are `miscount` (N=64
  counts 96, N=127 counts 191 -- the first stage drops clock edges). The
  issue's own gate ("retain pending status until fresh evidence supports
  restoration") therefore holds: nothing in the manifest, the gated leg, the
  nominal envelopes, `STALE_PENDING` or the digital citations moved. What
  remains is quantified in §6: the 640 MHz stage's nodes still carry 9-16 fF
  of wire against a schematic that passes 125 °C with about a third of a
  period of slack.

## 1. What this record delivers

| Item | Where |
| --- | --- |
| Geometry-priced reproduction of every PEX ground capacitor | `compare640/diag/cap_model.py` |
| Cap-scaling controls (×0.5, ×0.25), the two successor layouts' probes and a 125 °C probe, with their decks and dumps | `compare640/diag/run-r7/`, `make_probes.py --cap-scale/--dut`, `edge_stats.py` |
| The cell-locality floorplan: per-cell split, weighted search, cell-ranked tracks | `layout/bin/cmos5l_floorplan.py` (`split_group_by_cell`, `cell_locality_floorplan`), `layout/bin/pll_cmos5l_layout.py` |
| Layout record, cell-locality per cell (14 groups) | `layout/sg13cmos5l-pll/reports/20261220-193443-b2864e36/` |
| Layout record, cell + sub-block chunks (38 groups) -- the candidate | `layout/sg13cmos5l-pll/reports/20261220-195731-5ed5d91f/` |
| ERC on both GDS | `layout/sg13cmos5l-pll/reports/20261220-194300-b2864e36/`, `…/20261220-201000-5ed5d91f/` |
| Comparison on the per-cell layout (5 of 8) | `compare640-cell/` |
| Comparison on the chunked layout (6 of 8) | `compare640-cell-chunk/` |

## 2. The extraction is the route: geometry x deck coefficients = PEX

RECORD-006's 16.3 pF is not a model artefact. `cap_model.py` prices the wire
the router itself recorded in `compose.divider_chain.json` (one Metal3 trunk
of the recorded span, one Metal2 riser per terminal of the recorded length,
both 0.3 um wide) with the deck's own `PARASITICS` coefficients and prints
the result beside the PEX netlist's `C<net> <net> vsubs` card:

- **Coefficients and units.** Deck `sg13cmos5l` `sha256:5a43b8eb…1738f`
  transcribes the PDK's own Magic file `ihp-sg13cmos5l-extract.tech`:
  `defaultareacap allm2 metal2 18.180` (line 220), `defaultperimeter allm2
  metal2 35.540` (221), `defaultareacap allm3 metal3 11.994` (251),
  `defaultperimeter allm3 metal3 30.657` (252). That file states its units
  ("aF/um^2 for area caps and aF/um for perimeter and sidewall caps"); the
  deck carries them as `0.018180` fF/um^2 and `0.035540` fF/um, and its
  resistances as `0.088` ohm/sq from the file's milliohms (`resist (allm3)/
  metal3 88`, "Resistances are in milliohms per square"). No factor-of-ten
  slips. For a 0.3 um strip that is **65 aF/um on Metal3 and 77 aF/um on
  Metal2**, of which the two sidewalls are 93 % -- the order every 130 nm
  interconnect model gives for an intermediate metal, not an outlier.
- **Per net.** On the type-sorted layout the model reproduces the PEX to
  within the Metal1 pads and vias it does not draw (about 0.25 fF per
  terminal): `ck1` 153.8 vs 154.2 fF, `ck2` 160.3 vs 160.8, `mod0` 128.5 vs
  129.0, `XD0.XDFFQ.M` 64.7 vs 66.6, `XD0.XDFFQ.CLKB` 64.7 vs 65.5,
  `XD0.XN3.mid1` 3.5 vs 4.0; over all 181 nets 15.894 vs 16.335 pF. The two
  rails differ more (`VDD_DIV` 211 vs 412 fF) because the well and its tap
  are not wire; no signal net is off by more than 2 fF.

So `ck1`'s 154 fF was 1126 um of Metal3 trunk (73 fF: the net runs from
XD0's output at the left end of the NMOS row to XD1's clock inputs 0.8 mm
away in the PMOS row) plus 1055 um of Metal2 risers (81 fF: ten risers of
about 105 um each, because the by-name track order put `ck1` on track 170 of
181). The wire is there, the price is the PDK's, and the route is long
because the floorplan puts every NMOS 0.8 mm from every PMOS. A deck or
tool defect would have to be sought elsewhere, and nothing here points to
one: no upstream issue is filed.

## 3. What the gate tolerates: the cap-scaling controls

Same probe as RECORD-006 §5 (the N=64, `mos_tt`/27 °C deck, transient cut to
64 ns, fifteen nodes at 20 ps), with every capacitor card of the PEX
netlist multiplied by a constant (`make_probes.py --cap-scale`; the
resistances stay). **These are diagnostic controls, not extractions; they
qualify nothing.** Up-crossings of VDD/2 per node in 64 ns, and `xdiv.ck1`'s
median 10 %–90 % rise:

| Probe | `ck` | `ck1` | `ck2` | `ck3` | `ck4` | `ck5` | `fb` | `ck1` first 10 % rise ns | `ck1` 10–90 ns |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| schematic (as submitted) | 41 | 20 | 10 | 5 | 3 | 2 | 1 | 2.029 | 0.316 |
| extracted, type-sorted (RECORD-006, as submitted) | 41 | 5 | 3 | 2 | 1 | 1 | **0** | 7.478 | 1.064 |
| extracted, every capacitor x 0.5 | 41 | 10 | 5 | 3 | 2 | 1 | 1 | 2.559 | 0.657 |
| extracted, every capacitor x 0.25 | 41 | 20 | 10 | 5 | 3 | 2 | 1 | 2.274 | 0.491 |
| extracted, per-cell layout, as extracted (§4) | 41 | 20 | 10 | 5 | 3 | 2 | 1 | 2.256 | 0.465 |
| extracted, chunked layout, as extracted (§4) | 41 | 20 | 10 | 5 | 3 | 2 | 1 | 2.210 | 0.479 |

Half the capacitance still drops every other clock at the first stage;
a quarter restores the schematic's edge counts. The budget for the 640 MHz
stage is therefore roughly a quarter of the type-sorted route's loading,
i.e. some 15-20 fF per node against the 60-180 fF the route carried.
The dumps are `compare640/diag/run-r7/waves-*.txt.gz`; `summarize.py` and
`edge_stats.py` reproduce both tables (`summary.txt`, `edge_stats.txt`).
The two original rows reproduce RECORD-006 §5 (1.064 and 0.316 ns).

## 4. The remedy: place the divider by schematic cell

The route is long because `cmos5l_floorplan`'s one placement group is one
device *type*: both of the divider's group cells hold 197 devices, and
every net that joins an NMOS and a PMOS -- every gate output, every latch
node, every clock -- spans the two. The structural remedy preserves every
schematic device, net and device-terminal connection, as in a standard-cell
floorplan. Splitting the groups adds physical supply ties. The compose
records count 1,184, 1,196 and 1,220 routed terminals respectively (6 then
18 extra terminals on each of VDD_DIV and VSS relative to the type-sorted
layout).

1. **Split each type group per schematic cell**
   (`split_group_by_cell`, keyed by the first component of each device's
   path: `XD0`..`XD5`, `XFRT`), and then, since the per-cell result in §5
   still counted 128 for N=127, into **chunks of consecutive sub-blocks**
   up to `CELL_GROUP_MAX_DEVICES = 16`, never cutting a sub-block, so a
   flip-flop's own nodes stay inside one group pair (`XD0_0` = `XN3`, `XI1`,
   `XNOR`; `XD0_1` = `XDFFQ`, `XN2`, `XI2`; `XD0_2` = `XDFFM`). The n- and
   the p-group of a chunk always hold the same sub-blocks. Each placement
   group is drawn, DRC'd and extracted as the cell it is; the other five
   blocks are untouched and their GDS is byte-identical to
   `20261220-151915-125f9674`.
2. **Search the orders under a weighted span** (`cell_locality_floorplan`).
   The first-improvement descent `locality_floorplan` uses converges, from
   the plan order, to an optimum in which every repeated cell gets the same
   member order and the stage clocks stay 600 um long (measured: `ck1`
   637 um). The member->slot and group orders are therefore seeded by a
   deterministic annealing (1 500 000 slot swaps, fixed RNG seed, geometric
   schedule 150 -> 1 um) and polished by a weighted descent. The weight is
   a placement priority, stated in `pll_cmos5l_layout.py`: XD0 (clocked at
   the input frequency, its clock-to-Q plus its own feedback path due within
   one input period) weighs 4, XD1 2, the stage clocks `ck1`..`ck5` a
   further 4 each. It is not a timing model; §5 is the evidence.
3. **Rank the tracks by cell**: a net rides below every net whose earliest
   cell is later, then by descending pin count. XD0's nets and `ck1` sit on
   tracks 2-29 of 181 instead of 21-170.

The span model the search runs on is checked against `collect_terminals` at
the end of every run (and caught, during this work, a descent that returned
a stale group order -- the first comparison's run had passed that check
only because no group move had improved), and the reported wire length is
`route()`'s own arithmetic (`test_cell_locality_floorplan_prediction_matches
_the_router`).

**Results, both at klt 0.8.0 / KLayout 0.30.12, all other blocks unchanged:**

| Layout | Record | Groups | Wire um | `ck1` fF | `XD0.XDFFQ.CLKB` fF | `XD0.XDFFQ.M` fF | `XD0.nt` / `t1` / `dq` fF | Total to `vsubs` |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| type-sorted (RECORD-006) | `20261220-151915-125f9674` | 2 | 234 415 | 154.2 | 65.5 | 66.6 | 64.9 / 60.6 / 63.7 | 16.34 pF |
| per cell | `20261220-193443-b2864e36` | 14 | 88 264 | 35.3 | 14.5 | 13.4 | 20.6 / 21.6 / 21.2 | 6.87 pF |
| cell + sub-block chunks | `20261220-195731-5ed5d91f` | 38 | 77 318 | 38.1 | 13.9 | 15.7 | 10.1 / 9.0 / 27.4 | 6.16 pF |

Both new records: every group DRC-clean and re-extracted matching the
schematic, block DRC clean with 0 violations, extraction 394 devices
/ 181 nets, **LVS `match` 394/394 devices, 181/181 nets**. The candidate's
`pll_divider_chain.gds` is
`sha256:28c3b3de412fa592f3a072b6a9d2b5eb4232915d95da79555e8a21cf9623b4b1`.
ERC on both new GDS (`run-erc.sh` in each derived record, committed specs
unchanged): `erc_status: clean`, 0 findings, 117 gates, `VDD_DIV` and `VSS`
one island each, `erc.missing_tie:["pfet_row_nwell_tap"]` checked with zero
findings, `provenance.input.content_hash` equal to the record's own GDS --
the same verdicts as `20261220-144505-dab6b138`. Antenna half `not_checked`
as before.

The nominal envelope on the candidate (`run-klt-pex.sh divider_chain` with
`PEX_WORK`, klt 0.8.0 / KLayout 0.30.12 / ngspice-47, one corner):
`status: pass`, 2/0/0, `body_bias: biased`, every mismatch field null,
`div_period_s` delta -0.003 %, `ck_period_s` 0.0 %. It is archived uncited
under `reports/refresh519/candidate-20261220-195731-5ed5d91f/` beside the
retained netlist; the manifest still names the authoritative record.

## 5. The matched comparison on each new layout

Same generator, collector and scorer as RECORD-006 (`gen_maxfreq_requests.py
coarse --units`, `collect_maxfreq.py --phase coarse`, `compare640/score.py
--root <dir> --extracted-dut <dir>/dut/divider_chain.pex.spice --ic-map
<dir>/dut/ic-map.json`), same four points, same pinned model bytes
(`staged_pdk.sha256.csv` equal to RECORD-006's in every leg), same `.ic`
map (`sha256:fab411a3…fe036`). Schematic leg decks are byte-identical to
RECORD-003's. Submitted by klt `0.10.9.dev38+ga42fa0d5f7f6`, run by
ngspice-47 on the fleet through `klt sim --backend batch
--wait-for-capacity 600`; every unit `pass` (exit 0), all 26 latch nodes at
0 V in every initial transient table.

| Point | N | Schematic | Per-cell layout, extracted | Chunked layout, extracted |
| --- | --- | --- | --- | --- |
| `mos_tt` / 27 °C, 640 MHz | 64 | `exact` 5 x 64 | `exact` 5 x 64 | `exact` 5 x 64 |
| `mos_tt` / 27 °C, 640 MHz | 127 | `exact` 5 x 127 | `miscount` 5 x **128** | `exact` 5 x 127 |
| `mos_tt` / 125 °C, 640 MHz | 64 | `exact` 5 x 64 | `miscount` 2 x **96** | `miscount` 2 x **96** |
| `mos_tt` / 125 °C, 640 MHz | 127 | `exact` 5 x 127 | `miscount` 2 x **189** | `miscount` 2 x **191** |

`compare640-cell/`: **COMPARISON FAIL**, 5 of 8 (jobs `klt-sim-83c0839d92ab`,
`klt-sim-f6725227591d`, `klt-sim-109e6aca1824`, `klt-sim-2210749528fa`,
`klt-sim-dececec08953`, `klt-sim-333c00f73f35`). The per-cell layout fixes
the first extracted point and leaves the swallow path one count late at
27 °C: `128` is the modulus path (`Q` -> NAND2 -> inverter -> `dmodout` ->
DFFM -> `MODOUT` -> NAND3 -> inverter -> NOR2 -> `dq`) arriving after the
clock edge, which is why the chunk split groups each flip-flop with its
own logic.

`compare640-cell-chunk/`: **COMPARISON FAIL**, 6 of 8 (jobs
`klt-sim-cfffa274223f`, `klt-sim-9645ac18b999`, `klt-sim-613b3e0689be`,
`klt-sim-bf61e5bcea6a`, `klt-sim-a06baa1b65c6`, `klt-sim-85b722ae7ff9`;
extracted engine time 201 / 395 / 202 / 379 s against 1388 / 2596 / 1595 /
2642 s on the type-sorted route). `python3 -I compare640/score.py --root
compare640-cell-chunk --extracted-dut … --ic-map …` reproduces the verdict
(exit 1); the baseline in `compare640/` still exits 1 at 4 of 8.

## 6. What remains, measured

The 125 °C failures are the first stage's clock-to-Q: on the 64 ns probe
at 125 °C (`compare640/diag/run-r7/waves-125c-chunk.txt.gz`) the chunked
extraction counts 41 CKIN edges but 14 `ck1` edges where the schematic's
27 °C probe counts 20, with `ck1`'s 10 %–90 % rise at 0.580 ns. XD0's nodes
now carry 9-16 fF of wire (27 fF on `dq`) on gate loads of 20-45 fF; the
schematic is exact to 864 MHz at `mos_tt`/125 °C (RECORD-003). The
extracted first stage misses edges at 640 MHz. A 10-15 % extracted timing
deficit is an unverified estimate. An extracted delay measurement or
frequency bracket is needed to quantify it. Of the 9.8 fF on a median XD0 node
(`cap_model.py` on the candidate's own `compose.divider_chain.json`), 5.3 fF
is trunk (a median 82 um span) and 4.5 fF is riser (a median 59 um over the
node's terminals, the nets riding tracks 2-29 of a 181-track channel): the
two terms are now comparable, and neither is near zero.

Next remedies, in the order the evidence supports: shorter trunks and
risers for the first stage's nets (a finer interleave, or a channel on both
sides of the row), and failing that the localized sizing the issue allows,
guided by further timing measurements on XD0's clock inverters and Q
driver. Both change the candidate, so the §5 sequence is repeated from `compare640/`. The
promotion sequence (RECORD-005 §8) waits for 8 of 8.

## 7. Friction, disclosed

- `klt pex --extract-only` remains unreachable at klt 0.8.0
  (2AMLogic/klayout-tools#10050); the retained netlists are again the
  nominal runner's `PEX_WORK` output.
- The fleet's worker PDK is the `f7bca326…` install and reports
  `pdk_stamp_comparison: not_comparable`; the comparison's model bytes are
  the staged `607e18d4` pin, as in RECORD-006 §7.
- The host klt is `0.10.9.dev38`; the layout, extraction and envelopes
  were run from the worktree venv at the pinned 0.8.0 with KLayout 0.30.12.

## Conditions

- **Tools**: klt 0.8.0 (`layout/requirements.txt` pin) with KLayout 0.30.12
  in the worktree's `layout/.venv` for drawing, DRC, extraction, LVS, ERC
  and PEX; klt `0.10.9.dev38+ga42fa0d5f7f6` as the submitting client. Deck
  `sg13cmos5l` `sha256:5a43b8eb0e1a4c228169cd33d820bf75ca5640812587f68c07f24f4aa2a1738f`.
- **Simulator**: ngspice-47; the comparison on the batch fleet, the probes
  and the nominal envelopes on the local host.
- **PDK**: extraction, DRC, LVS and ERC from `/home/ubuntu/share/pdk`
  (`ihp-sg13cmos5l`, the `f7bca32694fe…` install). Comparison model bytes:
  the `sim/README.md` pins (`ihp-sg13cmos5l 607e18d4bd9214a52575c194b4181ef449f9252f`,
  `ihp-sg13g2 5cccb161f7492697cfa52eb14dc03beb00bdca9e`), staged beside
  every deck.
- **Design export**: `design/sg13cmos5l/netlist/divider_chain.spice`
  `sha256:eb91753a…28b0`, unchanged since #643.

## Reproduction

Run from the root of a scratch checkout of this commit. The nominal runner
reads the manifest and overwrites the local envelope; the ERC scripts also
write their report files. Set and export `PDK_ROOT` to the nominal install's
parent and `PINNED_PDK` to the comparison pin. Set `KLT` to the worktree
venv's klt 0.8.0 (KLayout 0.30.12). The batch commands use the dev client on
`PATH`. The layout flow can be regenerated independently with
`layout/bin/run-pll-cmos5l-layout-flow.sh`; for this reproduction use the
archived candidate GDS identified by its hash below.

```bash
set -euo pipefail
signoff=sim/sg13cmos5l-klt-pex-signoff
cmp=$signoff/compare640
record=layout/sg13cmos5l-pll/reports/20261220-195731-5ed5d91f
gds=$record/pll_divider_chain.gds
manifest=manifests/sg13g2-pll.json
bench=sim/sg13cmos5l-divider-max-frequency
work=$(mktemp -d "$PWD/compare640-r7.XXXXXX")

# §2: the extraction is geometry x deck coefficients
layout/.venv/bin/python -I "$cmp/diag/cap_model.py" \
  layout/sg13cmos5l-pll/reports/20261220-151915-125f9674/compose.divider_chain.json \
  "$cmp/pex/pll_divider_chain.pex.spice" --deck-module klayout_tools.decks.sg13cmos5l
layout/.venv/bin/python -I "$cmp/diag/cap_model.py" "$record/compose.divider_chain.json" \
  "$signoff/compare640-cell-chunk/pex/pll_divider_chain.pex.spice" --deck-module klayout_tools.decks.sg13cmos5l

# §4: select the candidate layout and repaired schematic in the scratch checkout.
jq --arg file "$record/lvs.lock_detector.json" '.evidence["4.analog"].file = $file' \
  "$manifest" > "$work/manifest.json"
cp "$work/manifest.json" "$manifest"
cp "$signoff/reports/refresh519/pll_divider_chain.schematic.sp" "$signoff/dut/"
gds_sha=28c3b3de412fa592f3a072b6a9d2b5eb4232915d95da79555e8a21cf9623b4b1
schematic_sha=37f31345c191883631695d035e59cd71bac6985cf18f380100e49d826d7cbeb6
printf '%s  %s\n' "$gds_sha" "$gds" \
  "$schematic_sha" "$signoff/dut/pll_divider_chain.schematic.sp" | sha256sum -c -

KLT="$KLT" layout/sg13cmos5l-pll/reports/20261220-201000-5ed5d91f/run-erc.sh
mkdir -p "$work/pex"
PEX_WORK="$work/pex" KLT="$KLT" PDK_ROOT="$PDK_ROOT" "$signoff/run-klt-pex.sh" divider_chain
# Verify that the actual envelope binds the two selected inputs before
# recording the GDS provenance in the extracted DUT.
jq -e --arg gds "sha256:$gds_sha" --arg schematic "sha256:$schematic_sha" \
  '.status == "pass" and .provenance.input.content_hash == $gds and
   .reference_netlist_sha256 == $schematic' "$signoff/reports/pex.divider_chain.json"
pex_sha=$(jq -er '.extraction.netlist_sha256' "$signoff/reports/pex.divider_chain.json")
printf '%s  %s\n' "$pex_sha" "$work/pex/pll_divider_chain.pex.spice" | sha256sum -c -

# §5: generate both matched legs and retain all outputs in the fresh root.
python3 -I "$cmp/build-extracted-dut.py" --pex "$work/pex/pll_divider_chain.pex.spice" \
  --source-gds "$gds" --layout-gds "sha256:$gds_sha" \
  --out "$work/dut/divider_chain.pex.spice" --ic-map "$work/dut/ic-map.json"

units=n64_mos_tt_27c_3v3_f0640,n127_mos_tt_27c_3v3_f0640,n64_mos_tt_125c_3v3_f0640,n127_mos_tt_125c_3v3_f0640
python3 -I "$bench/testbench/gen_maxfreq_requests.py" --pinned-pdk "$PINNED_PDK" \
  --dut-snapshot "$bench/netlist-snapshots/divider_chain_repaired.spice" \
  --outdir "$work/schematic" coarse --units "$units"
python3 -I "$bench/testbench/gen_maxfreq_requests.py" --pinned-pdk "$PINNED_PDK" \
  --dut-snapshot "$work/dut/divider_chain.pex.spice" --ic-map "$work/dut/ic-map.json" \
  --outdir "$work/extracted" coarse --units "$units" --timeout-s 1800

# §3: stage the same pinned models beside scratch copies of the baseline decks.
for leg in schematic extracted; do
  mkdir -p "$work/probe-source/$leg"
  cp -a "$cmp/$leg/decks" "$work/probe-source/$leg/"
  cp -a "$work/$leg/decks/models" "$work/$leg/decks/osdi" "$work/probe-source/$leg/decks/"
done
python3 -I "$cmp/diag/make_probes.py" --compare640 "$work/probe-source" --out "$work/probes" \
  --cap-scale 0.5:e6-scale0p5 --cap-scale 0.25:e7-scale0p25 \
  --dut "e8-cell=$signoff/compare640-cell/dut/divider_chain.pex.spice" \
  --dut "e9-cell-chunk=$work/dut/divider_chain.pex.spice"
for deck in "$work"/probes/waves-e[6-9]*.sp; do ngspice -b "$deck"; done
python3 -I "$cmp/diag/summarize.py" "$work"/probes/waves-e[6-9]*.txt
python3 -I "$cmp/diag/edge_stats.py" "$work"/probes/waves-e[6-9]*.txt

# §5 continued: submit and collect both fresh legs.
for leg in schematic extracted; do
  stage=$work/$leg
  run=$stage/run-coarse
  results=$work/results/$leg
  mkdir -p "$results"
  klt sim "$stage/coarse.request.json" --backend batch --submit-only --wait-for-capacity 600 -o "$run" --format json
  klt sim "$stage/coarse.request.json" --backend batch --attach "$run/batch-shards.json" \
    -o "$run" --format json --report-out "$stage/coarse.report.json"
  python3 -I "$bench/testbench/collect_maxfreq.py" "$run" "$stage/coarse.report.json" \
    --phase coarse --manifestdir "$stage" --outdircorners "$results"
  jq -r '.units[] | [.id, .stdout] | @tsv' "$stage/coarse.report.json" |
    while IFS=$'\t' read -r unit logfile; do cp "$run/$logfile" "$results/stdout-$unit.txt"; done
done
python3 -I "$cmp/score.py" --root "$work" \
  --extracted-dut "$work/dut/divider_chain.pex.spice" --ic-map "$work/dut/ic-map.json"
```

The recorded comparison exits 1 at 6/8. To verify that the final command
requires the fresh evidence, temporarily move one stdout file out of
`$work/results/extracted/` and rerun that command. It must exit with a
missing-stdout error naming that unit. Restore the file after the check.
