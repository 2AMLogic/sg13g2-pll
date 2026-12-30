# layout/sg13cmos5l-pll/ — the PLL layout on SG13CMOS5L

Issues #24 (device-level layout), #29 (routing + LVS closure) and #35
(generator-vs-local footprints), all part of
#16, the SG13CMOS5L Chipalooza port: a **routed, DRC-clean, LVS-compared
layout of every block the committed SG13CMOS5L netlists declare**
(`design/sg13cmos5l/netlist/*.spice`, from #22), drawn headlessly by
`layout/bin/run-pll-cmos5l-layout-flow.sh` and checked in as an append-only
evidence record under `reports/<record-id>/`.

**Read the current record's `record.md` first** — it is the actual pass/fail
evidence, not this file. `reports/LATEST` names it.

```bash
layout/bin/setup-venv.sh                    # once, or after bumping requirements.txt
layout/bin/run-pll-cmos5l-layout-flow.sh    # writes a fresh record
```

**Directory naming.** `layout/sg13cmos5l-pll/`, a sibling of the SG13G2
port's `layout/pll/` rather than a subdirectory of it — mirroring
`2AMLogic/sg13g2-bandgap`'s own `layout/sg13cmos5l-<cell>/` convention and
this repo's `sim/` per-PDK prefixes. The two ports' records are separate
evidence trails with separate `LATEST` pointers on purpose: they are
different PDKs, different decks, and different device sets.

## Status: routed, DRC-clean, **every device drawn**, and LVS `match` on **all six blocks** (#136, cp redrawn by #195 and #683)

Per the current record (`reports/LATEST`):

| Block | Devices (schematic) | Drawn | Group DRC clean | Group re-extract matches | Composed + routed | Terminals routed | Nets | Block DRC | Block re-extract matches | **`klt lvs`** |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `pfd` | 66 | 66 | 66 | 66 | yes | 202 | 37 | clean | yes | **`match`** — devices 66/66, nets 37/37 |
| `cp` | 28 | 28 | 28 | 28 | yes | 98 | 22 | clean | yes | **`match`** — devices 28/28, nets 22/22 (#683: DR-010 Amendment 1 `cp_dumpbuf` sizing on the #195 two-OTA buffer; `MP1`/`MP2` bulk on `XBUF_PSRC` in its own NWell) |
| `loop_filter` | 3 | 3 | 3 | 3 | yes | 6 | 3 | clean | yes | **`match`** — devices 3/3, nets 4/4 (#114) |
| `vco` | 45 | 45 | 45 | 45 | yes | 139 | 33 | clean | yes | **`match`** — devices 45/45, nets 33/33 (#113: schematic `XBIAS` resistor bodies re-declared on `VSS`; `pll_vco.gds` unchanged) |
| `divider_chain` | 394 | 394 | 394 | 394 | yes | 1220 | 181 | clean | yes | **`match`** — devices 394/394, nets 181/181 (absorbs #121's `dff_tg_hv` fix via the #113 record rebuild; 38 placement groups since the #519 cell-locality pass) |
| `lock_detector` | 41 | 41 | 41 | 41 | yes | 124 | 23 | clean | yes | **`match`** — devices 41/41, nets 23/23 (#136: `RPU` body re-declared on `VSS`, and the `w=0.25u` `XMPD` footprint now contacted; all three `cap_cmomi` units match, #114) |
| **Total** | **577** | **577** | **577** | **577** | **6/6** | **1789** | **299** | **6/6 clean** | **6/6** | **6/6 `match`** |

**Re-run for issue #683** (record `20261222-020503-1db2f293`, built
unmodified from a clean tree at `1db2f293`, `klt 0.8.0` / klayout 0.30.12).
DR-010 Amendment 1 (#671) re-sized six devices of `cp_dumpbuf` so the
80 uA idle tracking offset meets its 100 mV bound across PVT:
`MN3`/`MN4` 24u/1u -> 96u/2u, `MP3`/`MP4` 16u/1u -> 64u/2u and
`MP1`/`MP2` 6u/0.5u -> 9u/0.5u. The #195 record above drew the previous
sizing, so the layout and the flattened `cp` leg described different
devices and `manifests/_common.py` carried `cp` in `STALE_PENDING`.
The unmodified flow draws the re-sized circuit with **no generator
change**: `cp` **28/28 devices, 22/22 nets, LVS `match`**, block DRC
clean, every group DRC-clean and re-extract-matching. The six devices
extract at the schematic's own sizes (`X$13`/`X$14` `L=2U W=64U` nfet,
`X$20`/`X$21` `L=0.5U W=9U` pfet with the bulk on `XBUF_PSRC`,
`X$27`/`X$28` `L=2U W=96U` pfet). Groups are keyed by `(class, W, L)`,
so the redraw moves cp from 13 to 14 groups: `cp_nfet_w16_l1` becomes
`cp_nfet_w64_l2`, `cp_pfet_w6_l0p5` becomes `cp_pfet_w9_l0p5`, the
mirror loads leave `cp_pfet_w24_l1` (6 -> 4 devices) for a new
`cp_pfet_w96_l2`, and the block routes 98 terminals over 5293.66 um of
wire (97 over 4112.49 um before). `pll_cp` now draws seven merged NWells,
six on `VDD` and the `cp_pfet_w9_l0p5` well on `XBUF.PSRC`; its nearest
different-net NWell is still **7.36 um** away, against the PDK's `NW.b1`
(1.80 um), measured by the same caller-side probe as #195
([`diagnosis/issue-195/probe-nwell.py`](diagnosis/issue-195/probe-nwell.py)).
The ERC spec's two literal well boxes moved with the redraw
([`erc-supply-spec.pll_cp.md`](erc-supply-spec.pll_cp.md)); cp's supply
ERC was re-run on this GDS at the pinned `klt 0.8.0` and is clean with
zero findings
(record [`20261222-021928-82b2290c-erc/`](reports/20261222-021928-82b2290c-erc/record.md),
which also carries the #195 ERC reads of the four unchanged analog blocks
verbatim, and three negative runs on the redrawn GDS).
**Every non-cp GDS is byte-identical** to `20261221-034901-49a4c45a`
(`cmp` on all five), so every other block's verdict is unchanged. The
device and net totals do not move (577 / 299). The manifest's record-bound
citations and the six `klt pex` envelopes in
`sim/sg13cmos5l-klt-pex-signoff/` (RECORD-012) were re-pinned to this
record.

**Re-run for issue #646** (record `20261220-151915-125f9674`, built
unmodified from a clean tree at `125f9674`, `klt 0.8.0` / `klayout
0.30.12`). The 0.8.0 pin bump (record `20261114-213457-ab6e9f1-dirty`) had
left `loop_filter`, `vco` and `lock_detector` at **`mismatch`** — 3 / 6 —
with `loop_filter` at 0 / 3 devices and 0 / 4 nets, `vco` 38 / 45 and 25 /
33, `lock_detector` 37 / 41 and 19 / 23, on GDS byte-identical to the
authoritative record. The pinned reader treated the bare card lengths
(`cap_cmomi W`/`L` and resistor `P`) as metres and the bare resistor area
(`A`) as square metres. The deck's resistance model also gained an end
term and a line-width delta that the reference calculation omitted.
The caller now emits explicit units and uses the deck's model (see
"Reference encoding at the 0.8.0 pin" below).

This run's result: **6 / 6 `match` with full pairing** — `loop_filter`
3 / 3 devices, 4 / 4 nets; `vco` 45 / 45, 33 / 33; `lock_detector` 41 / 41,
23 / 23 — and the `pfd`, `cp` and `divider_chain` matches preserved
(66 / 66 + 37 / 37, 28 / 28 + 22 / 22, 394 / 394 + 181 / 181), every block
DRC-clean, 577 / 577 devices drawn, 6 / 6 group and block re-extract
matching. The five non-divider block GDS files are byte-identical
(sha256) to `20261010-012952-a4ca1b8`; `pll_divider_chain.gds` differs
because main's `divider_chain.spice` moved under it (`XD0` now
instantiates `div23_cell_first`, the first-stage one-shot repair), and
the block re-drew, re-extracted and matched against that netlist. Each
resistor block's request now carries `options.compare_parameters` for
its resistor classes, so `device.geometry_not_compared` no longer appears
in any `lvs.<block>.json`; the remaining `mismatch_count` entries are
the standing `topology.flattened` warning (and, on `loop_filter`, the two
"no counterpart but none extracted" `nfet`/`pfet` notes). The manifest's
citations still named `20261010-012952-a4ca1b8` at that point; #519 promoted
them (RECORD-011) to the sized divider's successor `20261221-034901-49a4c45a`,
whose five analog GDS are byte-identical to this record's.

**Re-run for issue #195** (record `20261010-012952-a4ca1b8`, built
unmodified from a clean tree at `a4ca1b8`, same `klt` pin). #165 / DR-010
replaced `cp_dumpbuf` (a 2-device NMOS source follower) with a complementary
pair of unity-gain 5T OTAs: 10 devices, a new `IBP` pin on `cp_dumpbuf`, and
internal nets `NSRC`/`PSRC`/`NDA`/`PDA`. The previous record drew `pll_cp`
from the pre-#165 netlist. The unmodified flow draws the new circuit with
no generator change: `cp` **28/28 devices, 22/22 nets, LVS `match`**, block
DRC clean, and every group DRC-clean and re-extract-matching.

The one new structure is the PMOS input pair (`MP1`/`MP2`, `w=6u l=0.5u`),
whose bulk is its own source `PSRC`. Groups are keyed by `(class, W, L)`.
This pair is the only `pfet w=6u l=0.5u` in cp, so it forms its own group
(`cp_pfet_w6_l0p5`). `draw_mos_group` gives that group its own NWell and n+
tap and labels the well with the schematic body net. Checked rather than
assumed:

- The extraction puts both devices' bulk on `XBUF_PSRC`, not `VDD`, and LVS
  pairs it to the reference `BUF_PSRC`.
- `pll_cp` draws six merged NWells (five `VDD`, one `XBUF.PSRC`). The PSRC well's
  nearest different-net NWell is **7.36 um** away, against the PDK's `NW.b1`
  (1.80 um, different-net PWell width). When this record ran, the curated deck
  had **no NWell rule** (`31/0` was in `layers_in_stream_without_rules`), so this
  number comes from a caller-side probe,
  [`diagnosis/issue-195/probe-nwell.py`](diagnosis/issue-195/probe-nwell.py)
  (output `probe-nwell.pll_cp.txt`), not from `klt drc`. That gap is
  [klayout-tools#3012](https://github.com/2AMLogic/klayout-tools/issues/3012),
  closed upstream 2026-10-16 (PR #3570) and present at this repo's
  `klayout-tools==0.8.0` pin — see the #3012 row in the friction table below;
  the probe stays as the record's independent measurement.
- ERC: the two NWell bias classes are graded by complementary literal-box
  tie selections. This needs `klt erc`'s `well_requires_boxes` /
  `well_excludes_boxes` (klayout-tools#2540), which the grading build
  predates, so cp's ERC runs at `klt 0.6.0+g1eb3e4bfd0f5`. See
  [`erc-supply-spec.pll_cp.md`](erc-supply-spec.pll_cp.md) and the ERC
  record [`reports/20261010-014035-a4ca1b8/`](reports/20261010-014035-a4ca1b8/record.md).
  It reports all five analog blocks clean, plus three cp negative runs.
- Two regression tests in `layout/tests/test_pll_cmos5l_layout.py` cover the
  body-net grouping. Every planned MOS group must agree on one body net, and
  the cp pair must be drawn as its own well labelled `XBUF.PSRC`.

**Every non-cp GDS is byte-identical** to `20261003-183059-dc5644a`
(`cmp`: 50 of the 53 GDS files both records share are identical. The three that
differ are all cp: `pll_cp`, `cp_pfet_w24_l1`, which grows from 4 to 6 devices
with `MN3`/`MN4`, and the `gencompose_cp_probe` probe cell. The cp groups
`cp_nfet_w4_l1`/`cp_nfet_w6_l0p5` are gone, and five new cp groups are
added). Every other block's
verdict is unchanged. The device count moves 569 -> 577 (cp +8) and the nets 295 -> 299
(cp +4). The manifest's item 1/2/4/11 citations, and the five `klt pex`
envelopes in `sim/sg13cmos5l-klt-pex-signoff/` (now RECORD-002), were
re-pinned to this record. The cited GDS hashes are unchanged.

**Re-run for issue #136** (record `20261003-183059-dc5644a`, built from a
clean tree at `dc5644a`), which closes the last LVS residual. The baseline
(`20260923-020931-a95a887-dirty`) reported `lock_detector` **mismatch** —
39/41 devices, 19/24 nets: `PD` (nfet) and `PU` (rhigh) unmatched, layout
nets `$13`/`$28` and reference net `SUB!` with no counterpart. That was
long described here as one substrate split "stranding `PU`/`PD`". Crossing
the old/new GDS with the old/new reference
([`diagnosis/issue-136/`](diagnosis/issue-136/), raw `klt lvs` responses)
shows it was **two independent defects**, and only one was the substrate:

1. **`PU` + `SUB!` — schematic substrate split.** `lock_detector.sch`
   declared `RPU`'s bulk on the private floating `sub!` global; the drawn
   `rhigh`'s bulk is the substrate, which the NMOS substrate taps tie to
   `VSS`. Fixed in the source schematic (`body=VSS`, the #113 precedent),
   `lock_detector.spice` regenerated by `design/sg13cmos5l/netlist.sh`
   (one line). With the baseline GDS, this alone clears exactly `PU` and
   `SUB!`.
2. **`PD` + `$13` + `$28` — an open device in this flow's own footprint.**
   The baseline extraction is `X$1 $28 WIDE $13 VSS sg13_hv_nmos L=16U
   W=0.25U`: both of `XMPD`'s diffusion terminals were open. Since #66 made
   `XMPD` `w=0.25u`, `cmos5l_devices.draw_hv_mos` drew it with **no
   source/drain contact** (one contact row needs 0.30 µm of `Activ`;
   `cont_row` silently returned 0) and the fixed 0.45/1.05 µm riser columns
   put **both `Via1`s on no `Metal1`**. Neither was visible to DRC when this
   record ran: the curated deck reads no `Cont` rule, and
   `metal1.enclosing.via1.1` did not flag a via with zero Metal1 under it
   (filed:
   [klayout-tools#2726](https://github.com/2AMLogic/klayout-tools/issues/2726);
   the enclosure half closed upstream 2026-10-13 via PR #2801 and is present
   at this repo's `klayout-tools==0.8.0` pin — see the #2726 row in the
   friction table below).
   Fixed in `layout/bin/cmos5l_devices.py`: a device narrower than one
   contact row gets dog-bone source/drain heads (drawn gate width — and the
   extracted `W=0.25U` — unchanged; `AS`/`AD` move 0.1 → 0.115 pm² with the
   heads), its pads grow a Metal1 tab out to the riser columns, a narrow
   tap strip widens to the contact floor, and drawing an uncontacted
   terminal now raises. With the old reference, the new GDS clears exactly
   `PD`, `$13` and `$28`.

Result: `lock_detector` **match**, 41/41 devices, 23/23 nets, block DRC
clean, all three `cap_cmomi` units still drawn and matched. Exactly two GDS
files differ from the baseline record — `lock_detector_nfet_w0p25_l16.gds`
and `pll_lock_detector.gds`; every other block and group GDS is
byte-identical, and every other block's verdict is unchanged. The schematic
change's functional re-check (nominal corner byte-identical; full PVT grid
not re-run on this host class) is
`sim/sg13cmos5l-lock-detector-window/records/RECORD-005-rpu-body-on-vss.md`.

**Re-run for issue #72** (record `20260830-204105-457cf5b`), after `cp.sch`
gained its own high-swing cascode bias replica (six new devices — see
`spec/decision-records/DR-006-…` for the decision and
`sim/sg13cmos5l-cp-icp-trim/records/RECORD-002-…` for what it fixed). `cp`'s
own device/net counts move by exactly the six devices and two nets (`nxp`,
`nxn`) the replica adds — 20/20 devices, 18/18 nets, still `match`, block DRC
clean, and both new geometries (`pfet w=6u l=3u`, `nfet w=2u l=3u`) draw,
DRC-clean and re-extract matching their schematic `(class, W, L)` at the first
attempt. Every other block is unchanged from the prior record
(`20260830-105633-4cbf817`). The table above reflects this re-run.

**Re-run for issue #56** (record `20260830-105633-4cbf817`), after `pfd.sch`'s
self-reset chain gained a third inverter stage to fix its inverter-parity
defect (see `design/README.md` / `sim/sg13cmos5l-closed-loop-lock/records/RECORD-002-…`
for the defect and `RECORD-003-…` for the closed-loop re-run this layout
change was verified alongside). `pfd`'s own device/net counts move by exactly
the two devices (+1 `inv_hv`) and one net (`reset_d2`) the new stage adds —
66/66 devices, 37/37 nets, still `match`. Every other block is byte-for-byte
unchanged from the prior record (`20260830-070704-4520159`): 479/484 drawn,
6/6 DRC-clean, 3/6 LVS `match`. This table's per-block rows and totals above
already reflect both re-runs.

Three claims in that table are worth stating in words, because they are the
ones a reviewer would otherwise have to take on trust:

- **Every block reports a real LVS verdict** — no `not converted` row is
  left. `pfd`/`cp`/`divider_chain` match as before, and `loop_filter` now
  matches too (3/3 devices, 4/4 nets, #114): its two `cap_cmomi`
  capacitors are drawn, DRC-clean, extract as `cap_cmomi` with the
  schematic's own declared `w`/`l`, and LVS against a reference that now
  converts them. The one `mismatch_count` entry on each matching block is
  the `topology.flattened` **warning** `options.flatten_reference` always
  emits; it is a note about the compare, not an unmatched object.
- **No mismatch remains (#136).** Before #136, the one remaining
  mismatch contained no capacitor. #113 closed
  `vco`'s half: its six `XBIAS` resistors were never missing from the
  layout — the schematic declared their bulk terminals on a private
  floating `sub!` global while the drawn layout puts every resistor bulk
  on the one substrate node the NMOS body ties also land on, so the
  reference carried two substrate nodes where the layout has one.
  Re-declaring the six bodies on `VSS` (schematic + netlist, with
  `pll_vco.gds` byte-for-byte unchanged) takes `vco` to **match**, 45/45
  devices, 33/33 nets, no `net.merged`. What remained was
  `lock_detector`, recorded at the time as the same substrate-split family
  (`SUB!` vs the layout's one `vsubs` node, stranding `PU`/`PD`). #136
  found that description half right: `PU`/`SUB!` was the substrate split,
  but `PD` was an open device in this flow's own narrow-MOS footprint —
  see "Re-run for issue #136" above. Every drawn `cap_cmomi` — including
  `lock_detector`'s `m=2` unit, drawn as two markers and both matched —
  pairs on both sides.
- **DRC survived the capacitors.** The interdigitated Metal1–Metal4 finger
  lattice (`cmos5l_devices.draw_mom_cap`) clears every deck rule at every
  instantiated size (40×40, 10×10, 70×70 µm) with zero violations, both as
  standalone cells and inside the routed blocks — on a young deck, at the
  foundry-reference finger lattice's own minimum spacings.

The device count moved 490 → 491 because the planner now expands a
capacitor card's `m=` multiplier into unit devices (#114):
`lock_detector`'s `XC1 w=40u l=40u m=2` is drawn, extracted and compared as
two 40×40 µm markers — the honest rendering of "two unit capacitors in
parallel", and the reason its LVS reference carries two unit-suffixed
`X ... cap_cmomi W=40U L=40U` cards.

The count moves again on this record, 491 → 569, because it is the first
rebuilt after #121's `dff_tg_hv` hold-path fix: `divider_chain`'s
reference and layout both carry the repair's 78 added devices, re-drawn,
DRC-clean, re-extracted matching, and still LVS `match` (394/394 devices,
181/181 nets). Every other block's device set — and every block GDS other
than `pll_divider_chain.gds` — is unchanged from the prior record.

The former 5-device shortfall — this port's five `cap_cmomi`
metal-oxide-metal capacitors (`loop_filter` ×2, `vco` ×1, `lock_detector`
×2, one of them `m=2`) — is closed: every one is drawn by the local MoM
footprint, and every net they touch now routes complete (zero incomplete
nets on every block).

Two verification results carried over from #24 and re-confirmed by this
record:

- **The HV (thick-oxide) flavour round-trips.** `klt extract --deck
  sg13cmos5l --pdk ihp-sg13cmos5l` binds every drawn MOS to
  `sg13_hv_nmos`/`sg13_hv_pmos` — the exact models the schematic
  instantiates (DR-002 Decision 0) — because the curated deck models the
  `ThickGateOx` (44/0) split for real (klayout-tools#1416).
- **No unbiased PMOS bodies.** `unbiased_pmos_body_nets[]` is empty in every
  extraction. Since #29 the shared `NWell` is labelled with the *schematic's*
  own body net (`VDD`, `VDD_DIV`, `VDD_VCO`) rather than an invented
  `<group>_B`, and both taps are wired into the routing — which is also what
  makes the layout's substrate global and the schematic's ground net the one
  node LVS compares.

**Non-regression at issue #31's own pin bump.** `layout/requirements.txt` was
re-bumped to `fdf04f71ab39159838acb86e63a92d6fa0c714fa` for the *SG13G2*
side's `cap_array`/`cap_cmim` fix (klayout-tools#1461 — see
`layout/pll/README.md`). `layout/bin/run-pll-cmos5l-layout-flow.sh` was
re-run in full as this port's own non-regression check, per this repo's own
bump discipline, and reproduces the identical result: 477 / 482 drawn, 6 / 6
DRC-clean, 3 / 6 LVS `match` — this table is unchanged. One thing *did*
change: the `gen-compose` routing probe (see "Routing" below) now reports
both placement-only and `routing` accepted, because this pin also happens to
carry klayout-tools#1462's fix (merge commit `b10fa3c6e`, closed
2026-08-30T04:31Z) — see the friction log's #1462 row for what that does and
does not mean for this module.

**Re-run again for issue #35** (record `20260830-070704-4520159`), carrying
the two per-run probes that decision needed, with the same result: 477 / 482
drawn, 6 / 6 DRC-clean, 3 / 3 convertible blocks `match`. See
"Generator-vs-local footprints" below.

## What it is

- A **complete, schematic-derived device plan** for all six blocks, produced
  by the *same* code the SG13G2 flow uses: `pll_cmos5l_layout.py` imports
  `pll_layout.build_plan`/`_match_group_extraction`/`_match_block_extraction`
  rather than re-deriving them, so the two ports cannot drift on what "the
  schematic's device set" means.
- A **real, reproduced build**: every `mos_array`/`res_array` group is drawn,
  DRC'd, re-extracted, and compared against its own schematic-derived
  `(class, W, L, count)` expectation.
- A **composed and routed cell per block**: groups placed in one row, then
  every device terminal wired to its schematic net (see "Routing"), then
  DRC'd, re-extracted and LVS'd as a whole. For `vco` the row order, the
  member->slot order inside each group cell and the track order are first
  permuted by the net-affinity floorplan pass
  (`layout/bin/cmos5l_floorplan.py`, issue #101 — 7 178 -> 3 913 um of
  routed wire on that block; every net, device and footprint unchanged).
- A **per-block `klt lvs` run** against that block's own committed schematic
  netlist — see "LVS" below.

## Routing: how, and why not `klt gen-compose`

**How.** `layout/bin/cmos5l_route.py` is a per-net-track channel router:

- every device terminal is brought up on its own vertical **Metal2 riser**,
  at its own x column;
- every net gets one horizontal **Metal3 trunk** on its own y track, in a
  channel above the whole block, dropping a `Via2` onto each of its risers;
- the net's name is written on the trunk, on **`Metal3.pin` (30/2)** — the
  layer this deck's `EXTRACTION_DECK.metal_labels` actually reads, *not* the
  `.text` datatype 25 the `sg13g2` deck reads. That distinction is not
  cosmetic: labelling the wrong layer extracts every net as an anonymous
  `$N`, and LVS then compares a correctly-drawn layout against the schematic
  with every net name missing — a silently useless run.

Nothing in it decides *what* connects to what. Every net, and every
terminal's membership in one, is read out of `plan.json`'s own
`groups[].members[].ports` map, which `pll_layout.build_plan` derives from the
committed schematic netlist. Two structural properties follow: riser columns
are unique by construction and the invariant is *checked* (a shared column is
a fatal `RouteError`, never a quietly-dropped net), and trunks never share a
track — so the router cannot draw a short. That is the property that makes an
LVS result off it mean something.

To keep those properties, groups are drawn **one device tall** and placed in a
**single left-to-right row**: a second row, or a shelf wrap, would put two
devices' terminals in one riser column. The cost is width — `divider_chain` is
~1.7 mm across — and wire length: 167 mm of total drawn wire across the six
blocks in the issue-#29-style composition (historical; the current record
`20261003-183059-dc5644a` totals ≈269.7 mm, see "What it is not"). That is
a floorplan cost, and for five of the six blocks it is still a bad
floorplan; see "What it is not".
`vco` is the exception since issue #101: the locality pass
(`layout/bin/cmos5l_floorplan.py`) permutes the row order, the member->slot
order inside each matched group cell, and the track order — under the *same*
structural invariants, since a permutation adds no net, no footprint and no
spacing — and cuts that block's routed wire from 7 178 to 3 913 um
(at issue #101, `ring1`: 413 -> 126 um; 12.995 mm in the current record
with the drawn caps) with its DRC, extraction and LVS verdicts unchanged.
The measured PVT consequence lives in
[`sim/sg13cmos5l-postlayout-pex-pvt/records/`](../../sim/sg13cmos5l-postlayout-pex-pvt/records/)
— RECORD-002.
`divider_chain` has its own pass since issue #519: a per-type group cell
put every NMOS 0.8 mm from every PMOS, so each net that joins the two
carried 60–180 fF and the extracted chain stopped toggling at 640 MHz
(RECORD-006). The **cell-locality** pass
(`cmos5l_floorplan.split_group_by_cell` + `cell_locality_floorplan`) splits
each type group into one placement group per schematic cell and sub-block
chunk (2 -> 38 groups), searches the member->slot and group orders under a
weighted span (XD0 and XD1, and the stage clocks, weigh most), and ranks the
Metal3 tracks by the earliest cell a net joins. The split preserves every
schematic device, net and device-terminal connection. The extra group cells
add physical supply ties (1,184 -> 1,220 routed terminals, 18 extra on each
of VDD_DIV and VSS). DRC remains clean and LVS remains a `match`;
routed wire 234.4 -> 77.3 mm, the 640 MHz stage's nodes 60–180 -> 9–16 fF,
and the matched 640 MHz comparison 4/8 -> 6/8 (both 27 °C points exact on
the full extraction; 125 °C still miscounts) —
`sim/sg13cmos5l-klt-pex-signoff/records/RECORD-007`.
RECORD-008 (same issue) found the *group* order had never been searched
past one descent and added an interleaved group-order annealing
(`cmos5l_floorplan._anneal_order`), cut the chunks to 8 devices (52 groups),
weighted the first stage's forward paths above its latch keepers, and ranked
tracks by net weight within a cell: the 640 MHz stage's forward-path wire
286 -> 244 fF (`ck1` 38 -> 30 fF), DRC/LVS/ERC verdicts unchanged, the other
five blocks' GDS byte-identical. The matched comparison stays 6/8; the new
measurement is the hot bracket. At 125 °C the extracted first stage passes
at 608 MHz and fails at 640 MHz, with no tested point in between. The
target is 5.3 % above the highest tested pass. For localized sizing, x1.25
is the smallest tested passing width scale on the extracted DUT.
RECORD-009's sized first stage added a width variant only XD0
instantiates, which the split kept whole and tagged with its cell so the
search seeded it inside that cell. RECORD-010 (same issue) sized the rest of
XD0's swallow path (DR-018) and found a sized design is only as good as its
wire: with the variant's twelve devices per flavour packed to the cap, the
piece holding `XI2` with `XDFFM`'s sized inverters landed two groups from
`XN2`, `XD0.nm` grew from 28 to 322 um of trunk, the launch into the MODOUT
flop missed its capture by 21 ps and the hot N=127 point counted 126 where a
control on RECORD-009's wire had counted 127. The split now cuts every group
of a cell on that cell's own sub-block boundaries
(`cmos5l_floorplan.cell_subblock_chunks`), so a width variant's pieces match
the unit-width pieces of the same sub-blocks and are seeded right behind
them (60 groups), and the first stage's launch and return nets rank with its
toggle loop. On that placement `XD0.nm` is 46 um / 6.3 fF, `net1` 80 um /
10.5 fF, DRC/LVS/ERC verdicts unchanged, the other five blocks' GDS
byte-identical, and the matched comparison is **8 of 8** — the hot N=127
point exact at `mos_tt`/125 C and 640 MHz on the full extraction —
`sim/sg13cmos5l-klt-pex-signoff/records/RECORD-010`. `ck1` paid for the
chunk order (27 -> 39 fF), which the sized Q driver carries.

**Why not `klt gen-compose --routing`.** `klt gen-compose` has a router, and
this repo's SG13G2 flow already drives that verb for placement. Two separate,
independently-measured reasons; issue #31's own re-bump changed the status of
the first, and issue #35 re-measured the second:

1. **At an earlier pin it could not route on this PDK at all** (routing
   resolves `routing.layer_role` through the same per-PDK-family role→layer
   table every `klt gen` generator uses, and that table had no `sg13cmos5l`
   entry — klayout-tools#1462). **That closed upstream 2026-08-30T04:31Z and
   is present at the current pin**: this repo's own throwaway two-pad probe
   (re-taken on every run, committed as `gen-compose.probe.*.json`) now
   accepts both placement-only and a `routing` block. So this reason no
   longer holds today — see the friction log's #1462 row.
2. **Past that fix it still leaves most of a block this design's size
   unrouted.** Filed as klayout-tools#1467 and now tracked upstream as
   klayout-tools#1962 — #1467's own fix shipped and is at this pin, and the
   shortfall below was measured with it in (see the end of this item). First
   measured at `b10fa3c`, on a
   smaller `cp` than today's (8 groups, 14 devices, 13 multi-pin nets, of
   which 1 routed — a *past* measurement of an earlier block, kept here only
   as the origin of #1467). Since issue #35 it is no longer a remembered
   fact: `cmos5l_probes.probe_gen_compose_block_routing` rebuilds `cp` — this
   design's smallest composed block — as a real `gen-compose` request from
   the run's own drawn group cells and schematic-derived port→net map, and
   commits the raw responses as `gen-compose.probe.block-*.json` on **every**
   run.

   The figures below are read from the record `reports/LATEST` currently
   names, `reports/20261027-175228-74cf8d0-dirty` (`klt` 0.8.0, KLayout
   0.30.12), `build.json` → `gen_compose_block_probe`. That probe measures
   `cp` at **13 groups, 28 devices, 97 declared ports, 22 multi-pin nets**
   (no single-pin nets excluded). Re-read them from the current record rather
   than from this page:

   | Attempt | Result |
   | --- | --- |
   | declare-only (no `routing`) | exit 3, all 22 nets accepted, 0 routed — every leg `routing not requested`, so the request itself is well-formed |
   | with `routing` (`layer_role: "metal"`) | exit 3, **2 of 22 nets routed**; 48 legs `crosses already-routed net 'DN'`, 7 `…'IBP'`, 1 `…'VDUMP'`, the rest geometry overlaps against the blocks' own drawn metal |
   | with `routing.cross_block_layer_role: "metal2"` | exit 3, `error: null`, **6 of 22 nets routed** — the second plane is accepted at this pin *and drawn on*: the composed top cell itself carries 75 `Metal2` (10/0) and 50 `Via1` (19/0) shapes against 76 on `Metal1` (`attempts.block-routing-two-layer.top_cell_shapes`), and the response's `drc_hints.notes` show it attempting "bounded same-block cross-layer detour"s; 66 legs still fail `crosses already-routed net 'DN'`, 37 `…'DNB'`, 19 `…'UP'` |

   The third row changed under us and is the reason this passage is now
   cited to the record: when #35 measured it, naming a second metal role was
   rejected outright (`'metal2' is not a known layer role for PDK family
   'sg13cmos5l'`, exit 1), which is what **klayout-tools#1474** was filed
   for. At this pin the role is accepted, and the second plane is **really
   drawn**. Read off the same record's committed
   `gencompose_cp_probe.gds` — the two-layer attempt's own output — with
   `klt layers --top gencompose_cp_probe --flattened --format json`, the
   composed top cell draws **75 shapes on `Metal2` (10/0), 50 on `Via1`
   (19/0) and 76 on `Metal1` (8/0)**, and it is the *only* contributor on
   10/0 and 19/0: no instantiated device cell draws there, so every shape on
   the second plane and every via down to the pads is the router's. That
   settles #1474's remaining question — this is a substantive fix, not a role
   name that merely resolves — and **#1474 closed upstream as completed on
   2026-08-30**. Since issue #383 the same tally is taken on **every**
   attempt, in-flow, as `attempts.<name>.top_cell_shapes` in `build.json`, so
   the next run re-measures it instead of citing this paragraph.

   **What is still short at this pin, and why `cmos5l_route.py` stays.** The
   second plane lifts the routed-net count from **2 of 22 to 6 of 22** — and
   that is the whole of it: 16 of 22 nets remain unrouted. Both figures were
   measured with `klt` 0.8.0, which contains the fixes for *both* upstream
   issues — #1474's role table (PR #1478) and **klayout-tools#1467**'s
   per-net channel-track assignment (PR #1840); #1467 **closed upstream as
   completed on 2026-09-15**, and `gh api
   repos/2AMLogic/klayout-tools/compare/<each merge commit>...v0.8.0` returns
   `behind_by: 0` for both. So the shortfall is not an unpicked-up fix
   waiting on a pin bump: it is what the current tool does on a block of this
   shape with both fixes present. That — not #1474, and no longer #1467 as
   filed — is the live reason this flow keeps drawing its own interconnect.
   The residual gap is reported upstream as a data point on the open
   **[klayout-tools#1962](https://github.com/2AMLogic/klayout-tools/issues/1962)**
   (no layer/track assignment across many mutually-crossing nets in one
   composition), and the 0.8.0 figures are recorded on #1467 itself.

## Generator-vs-local footprints: measured, and kept local (#35)

`cmos5l_devices.py` exists because at issue #24's pin **no `klt gen`
generator would accept this PDK family at all** (klayout-tools#1462). That
gap closed upstream on 2026-08-30 and the current pin carries it, so the
premise the local footprints were built on has genuinely changed — and
klayout-tools#1462's own text names per-repo re-transcription of process
constants like `Cnt_c`/`NW_c1` as a correctness risk, which is exactly what
`cmos5l_devices.py` does. Issue #35 is the call that follows, made against
measurement rather than either habit or the fixed-gap headline.

**Decision: keep the local footprints.** Not because the generator does not
draw — it does, and cleanly — but because on all three axes this flow's
verified result actually depends on, generator output would *regress* a
result that is passing today. Measured on this design's own group parameters
(never a synthetic device), re-taken on **every** run by
`cmos5l_probes.probe_generator_footprints`, raw responses committed as
`gen.probe.*.json` / `drc.genprobe_*.json` / `extract.genprobe_*.json`:

| What a swapped-in footprint must clear | `klt gen mos_array` at this pin | Local footprint |
| --- | --- | --- |
| Draws at all, DRC-clean | **yes** — `klt drc --deck sg13cmos5l` clean, 0 violations, on both flavours | yes |
| Ratified **thick-oxide** device (DR-002 Decision 0) | **no** — extracts as `sg13_lv_nmos`/`sg13_lv_pmos`. `drc_hints.notes[]`: *"params.voltage_flavor 'thick_oxide' has no marker layer resolved for the resolved PDK family ('sg13cmos5l') -- no marker was drawn"*; no `ThickGateOx` (44/0) in the output | `sg13_hv_nmos`/`sg13_hv_pmos`, the models the committed netlists instantiate |
| Biased, schematic-named PMOS body | **no** — draws the `NWell` but no well tap and no `NWell.pin`; `unbiased_pmos_body_nets[]` reports 2 of 2 devices, body on an anonymous `\$7`. No body port in `ports[]` to route one to, either | `unbiased_pmos_body_nets[]` empty; well named with the *schematic's* own body net, which is the node LVS matches on |
| Riser columns ≥ `ROUTE_PITCH_UM` (0.60 µm) apart | **no** — `ports[]` does give one x per terminal and (with `gate_contact`) a contacted gate pad, but they are **0.46 µm** apart on this design's narrowest device: under 0.60 µm, and under the 0.51 µm `metal2.width.1` + `metal2.space.1` alone require. `cmos5l_route.check_riser_columns` raises on it | built to 0.60 µm by construction |

Rows 2 and 3 are the disqualifying ones, and they are not stylistic. Row 2
would flip all **469** drawn MOS devices to the thin-oxide model, against
reference netlists that instantiate the thick-oxide one — a device-class
mismatch on `pfd`, `cp` and `divider_chain`, the three blocks that are LVS
`match` today. Row 3 would put every PMOS body on a net the schematic has
never heard of. Either one alone fails the bar this decision was held to:
*all six blocks DRC-clean and the three convertible blocks still `match`*.
Both are filed upstream — **klayout-tools#1472** (no thick-oxide marker layer
for the IHP families) and **klayout-tools#1473** (`mos_array --flavor pfet`
draws an untied, unnamed well) — so this is a deferral pending upstream work,
not a rejection of generator output on principle.

**`res_array` is the exception, and is deliberately still not swapped.** It
clears every row above: it draws, it is DRC-clean, it extracts as `rppd` with
the right value, and its terminals are hundreds of microns apart. The reason
to leave it alone is that it would move nothing: this design's **8** poly
resistors live entirely in `loop_filter`, `vco` and `lock_detector` — the
blocks whose LVS residuals were the `sub!`/`vsubs` substrate split (#113
re-declared `vco`'s six resistor bodies on `VSS`, #136 `lock_detector`'s
`RPU`; `loop_filter`'s `R1` still declares `sub!` but matches, because no
substrate tap shares its isolated substrate node), none of
them footprint-attributable — so the
swap buys no verified result while splitting one flow across two footprint
sources with two different sets of process constants. It is recorded here as
the place a future swap should *start*, on the day
klayout-tools#1472/#1473 make the MOS side swappable too, so both halves move
together.

None of this is a claim that will quietly go stale: the three measurements
above and the `gen-compose` block-routing re-probe are taken on every run and
reported in `record.md`, so the day any of them flips, the record says so
without anyone remembering to re-check.

## LVS

`klt lvs` is run per composed block against that block's own committed
schematic netlist, derived into a plain-element reference this flow itself
produces and commits as `<block>.reference.spice` (so the evidence is
self-contained). All six blocks report `status: "match"` as of #646's
record at the `klayout-tools==0.8.0` pin (they had been `match` at #136
and regressed to 3 / 6 at the 0.8.0 bump — see "Reference encoding at the
0.8.0 pin" below); see the status table above.

The reference derivation (`mom_cap_reference` in `pll_cmos5l_layout.py`,
#114) is two caller-side rewrites, both recorded in each record's
`lvs.<block>.request.json`:

- **MOS/resistor `X` cards → plain-element `M`/`R` cards** via
  `klayout_tools.netlist_normalize` — the identical conversion
  `reference.form: "subckt-call"` performs, run by the caller so the cap
  cards (below) can ride along. At this repo's pin the deck's own curated
  conversion table resolves `sg13_hv_nmos`/`sg13_hv_pmos` **and**
  `rppd`/`rhigh`, so the per-deck `device_map` this flow used to carry
  (`REFERENCE_DEVICE_MAP`, filed against klayout-tools#1464) is deleted —
  retired by this very run, which passes no `device_map` and converts
  cleanly.
- **Converted resistor cards get the extractor's own values, not
  placeholders.** The converter writes a literal `0` for a resistor's value
  because it carries no PDK sheet-resistance table; `klt lvs`'s own
  subckt-call path then has to *exclude* that parameter from the compare
  (issue #1907's `device.placeholder_value` disclosure). This flow instead
  fills in the resistance through
  `klayout_tools.extract.resistor_r_ohm_for_geometry` — the one function
  `klt extract` itself reports a drawn resistor's `r_ohm` through
  (klayout-tools#2905), so the two sides evaluate the same PDK closed-form
  model with the same coefficients — and carries `A`/`P` alongside (the
  plain `L*W` / `2(L+W)` rectangle the extractor reports for a straight
  bar), so the compare verifies the resistance and the geometry rather than
  disclosing that it skipped them.
- **`cap_cmomi` cards → `X <name> <a> <b> cap_cmomi W=<um>U L=<um>U`** —
  the exact card shape `klt lvs`'s custom-device-class reader
  (klayout-tools#1942, merged as #1944, carried at this repo's pin)
  recognises when `reference.deck` is given, and the same unit-suffixed card
  `klt extract` writes for a drawn MoM device (klayout-tools#2355). `W`/`L`
  carry an explicit `U` suffix, and an `m=` multiplier expands one card per
  unit to match the one-marker-per-unit footprint. This rewrite retires
  what used to be the `m=2` "documented, deliberate limitation" on
  `lock_detector`.

### Reference encoding at the 0.8.0 pin (#646)

The pinned reader (`kdb.NetlistSpiceReader` plus klt's recovery delegate)
SI-scales every parameter it reads and converts lengths to microns, and its
resistor-card handler does the same for area. Verified against the reader
itself (`layout/tests/test_pll_cmos5l_layout.py` decodes each committed
block's derived reference and compares the committed `loop_filter` GDS in
process), the convention the cards above must meet is:

| Card | Token | Reader's unit | Written as | Reads back as |
| --- | --- | --- | --- | --- |
| `cap_cmomi` | `W=`, `L=` | metres → µm | `W=70U L=70U` | `70.0` µm |
| resistor | `L=`, `W=` | metres → µm | `L=30U W=1U` | `30.0`, `1.0` µm |
| resistor | `A=` | m² → µm² | `A=30P` (30 × 10⁻¹² m²) | `30.0` µm² |
| resistor | `P=` | metres → µm | `P=62U` | `62.0` µm |
| resistor | value | ohms | `7823.47912524851` | `R` in Ω |

For `A=`, the SPICE suffix `P` scales the value in m² by 10⁻¹², so
`A=30P` means 30 µm². The reader interprets a bare number in SI units,
so `W=70` reads back as 70,000,000 µm, `A=30` as 3e13 µm², and `P=62`
as 62,000,000 µm. The flow wrote those bare values until #646. The
October record `20261010-012952-a4ca1b8` compared them successfully at
`klt 0.6.0+gdaf06a51afaf`.

At the 0.8.0 pin, restoring just the two November capacitor cards in the
corrected `loop_filter` reference paired **0 of 3 devices and 1 of 4 nets**.
The full November reference, which also used the old resistor card,
paired **0 of 3 devices and 0 of 4 nets** on the same GDS.

The resistance had a second, independent cause. `_fill_resistor_values`
used to evaluate a bare `sheet * L / W`; the deck's model gained an end
term and a line-width delta in klayout-tools#2660 (between the two pins),
and `klt extract` followed it, so the reference sat off the extracted
device on every resistor:

| Block | Device | `L`×`W` (µm) | old reference `sheet*L/W` (Ω) | PDK model = extracted (Ω) | old reference vs extracted |
| --- | --- | --- | --- | --- | --- |
| `vco` | `rppd` `RS`, `RDEGB2` | 30 × 1 | 7800 | 7823.479 | −0.30 % |
| `vco` | `rppd` `RDEGA/B0/B1` | 60 × 1 | 15600 | 15576.958 | +0.15 % |
| `vco` | `rhigh` `RSTART` | 8 × 0.5 | 21760 | 23972.174 | −9.2 % |
| `loop_filter` | `rppd` `R1` | 810 × 0.6 | 351000 | 347641.419 | +0.97 % |
| `lock_detector` | `rhigh` `PU` | 700 × 0.5 | 1904000 | 2069885.217 | −8.0 % |

No tolerance was introduced: the schematic declares only `w`/`l` on these
cards, the extracted value is the PDK's own model of that geometry, and
the reference now evaluates the same model through the same function, so
the compare is exact. A wrong dimension still fails — a resistor at the
wrong `W` is reported on `w_um`, and one 1 % off in value on `r`.

**Resistor geometry is compared, not disclosed.** KLayout declares a
resistor class's `L`/`W`/`A`/`P` *secondary* and compares only `R` unless
asked; the 0.6.0 and 0.8.0 records alike carried the
`device.geometry_not_compared` warning ("this resistor's geometry could
differ between the two sides by any amount and this run would still report
'match'"). Each resistor block's request now names
`options.compare_parameters` for exactly the drawn-resistor classes its
reference carries (`{"rppd": ["R", "L", "W", "A", "P"]}`, `rhigh` likewise
— `resistor_compare_parameters` reads the set off the reference, since the
option rejects a class present on neither side). Blocks without resistors
(`pfd`, `cp`, `divider_chain`) carry no entry and their requests are
unchanged.

**Net identity.** The six `topology` "name/identity conflict" errors on
`vco` (`XBIAS_dega` vs `BIAS_DEGA`, …) and the one on `loop_filter`
(`vsubs` vs `SUB!`) were collateral of the resistor mismatch, not a
renaming problem: KLayout's comparer reports the nets around a device whose
parameters differ. With the values agreeing, the same labels pair with no
finding — the layout keeps the plan's `<instance>_<net>` names and the
flattened reference keeps KLayout's upper-cased ones, and no `same_nets`
hint or label rewrite is involved. `loop_filter`'s `R1` body stays on the
schematic's own `sub!` global, paired to the extractor's `vsubs` exactly as
it was at 0.6.0. A connectivity error is still an error: the tests move
either capacitor or the resistor onto a different net and the compare
reports the unmatched devices.

The whole derivation is caller-side by necessity, not by workaround:
`reference.form: "subckt-call"`'s converter no longer rejects the cap card
— **[klayout-tools#2327](https://github.com/2AMLogic/klayout-tools/issues/2327)
closed 2026-09-22 via [PR #2334](https://github.com/2AMLogic/klayout-tools/pull/2334)**,
present at this repo's `klayout-tools==0.8.0` pin — but no `klt lvs` request
shape *performs* the derivation itself (unit-suffixed `W`/`L`, `m=`
expansion, generator-param stripping, the resistor value and `A`/`P`), so
`mom_cap_reference` still rewrites the cards — now in place, handing the
whole text to the normalizer in one pass. The lift/splice scaffolding that
used to keep the rewritten cards away from the converter was deleted when
#2327 landed (see the friction row below).

One compare finding is **not** capacitor-attributable and the records call
it out rather than absorbing it: the resistor-carrying blocks' poly
resistors declare their bulk terminal on the schematic's own floating
`sub!` global, while the layout puts every drawn resistor's bulk on the
deck's real substrate net (`vsubs`) — which the NMOS body ties also land
on. So the layout has one substrate node where the reference has two. On
`vco` this was #113's territory (its six `XBIAS` resistors plus
`BIAS.SUB!`); on `lock_detector` it strands `PU`/`PD` the same way. It is a
schematic-netlist property, not a routing or deck defect, and it stayed
recorded rather than resolved through the capacitor increment: changing
which node a device's bulk is declared on is a schematic change, and that
increment did not make one. #113 then made exactly that change for `vco`:
the six `XBIAS` bodies are declared on `VSS` — the substrate node the
drawn layout actually ties them to — in `vco_bias.sch` and the generated
`vco.spice`, and the same-GDS re-compare returns `match`.
#136 made the same change for `lock_detector`'s `RPU`, which clears `PU`
and `SUB!`; the `PD` half of that block's residual turned out not to be
this finding at all (an open narrow-device footprint — see "Re-run for
issue #136").

## ERC: T1 item 11 power-delivery (structural) — done for `divider_chain`

`klt erc` reads now back the divider chain's supply structure [#103]:
`erc-supply-spec.json` (the item-11 artifact, `ties[]` deliberately
omitted per the recorded klayout-tools#2169 workaround) and
`erc-welltie-check-spec.json` (a supplementary checked-tie probe, run after
that issue closed upstream on 2026-09-20). Both live next to this README;
their committed reports and the standing-in well-tie evidence are frozen in
`reports/20260923-025442-3d7ffb4/` (the #113 refresh, re-pinned to the
current record's GDS — superseding `reports/20260921-155144-00b0094/`,
which stays frozen against the pre-#121 revision) — read that record's
`record.md` first.
Both reads report `erc_status: "clean"`: **one island per declared supply**
(`VDD_DIV`, `VSS`), zero `erc.unconnected_net`, zero `erc.supply_short`, and
the n-well tie graded **checked** with zero `erc.missing_tie` in the probe
run. The antenna half honestly reports `not_checked` — `klt erc`'s
antenna-limit table is sky130-only today, an untranscribed upstream gap —
which is exactly why item 11 grades the `erc_findings` rules, never the
report's overall `status` (klayout-tools#1994). `erc.missing_tie` remains
**not computed by the item-11 artifact itself** (`no_ties_declared`, an
absence of evidence, not evidence of absence); what stands in for the
well-tie verdict is named in the spec's comment block and the record: the
same-GDS LVS `match` carrying both supplies in its `net_correspondence`,
the compose route records pinning `nwell_tap`/`substrate_tap` into their
supply nets, and the checked-tie probe above.

## ERC: T1 item 11 power-delivery (structural), analog partition (#147, #195)

The five analog blocks each have their own supply spec next to this README:
`erc-supply-spec.pll_{pfd,cp,loop_filter,vco,lock_detector}.json`. The
current reports are frozen in `reports/20261010-014035-a4ca1b8/` (#195). That
is an ERC-only derived record over the GDS of `20261010-012952-a4ca1b8`, and
it does not repoint `LATEST`. It supersedes `reports/20261008-230856-cd95c87/`
(#147, over `20261003-183059-dc5644a`), which stays frozen. Read its
`record.md` first. Then reproduce from the repo root with its `run-erc.sh`,
using two `klt` builds, each in a throwaway venv: the grading pin
`e6284fbe62e2` for pfd, loop_filter, vco and lock_detector, and
`1eb3e4bfd0f5` for cp:

```bash
KLT=/path/to/grading-venv/bin/klt KLT_CP=/path/to/1eb3e4-venv/bin/klt \
  layout/sg13cmos5l-pll/reports/20261010-014035-a4ca1b8/run-erc.sh
```

- **cp (#195) has three ties, not two.** The DR-010 PMOS input pair ties
  its bulk to its own source, so `pll_cp` draws one NWell on `XBUF.PSRC`
  beside five on `VDD`. One NWell layer carrying two bias classes cannot be
  graded at the grading build: its two-tie spec reports the PSRC well as
  missing a `VDD` tie (committed as a negative run). cp's spec therefore
  selects the two classes with complementary literal boxes
  (`well_excludes_boxes` / `well_requires_boxes`, klayout-tools#2540, needs
  the newer build). Both NWell ties are reported under
  `checked_by_well_assertion`, and `XBUF.PSRC` is declared and checked as
  one island. Derivation: [`erc-supply-spec.pll_cp.md`](erc-supply-spec.pll_cp.md).
  The strict build rejects unknown keys, so this spec carries no `_comment`.

- **All five report `erc_status: "clean"` with zero findings.** Each
  declared supply forms one island: `VDD`/`VSS` for pfd, cp and
  lock_detector, `VDD_VCO`/`GND_VCO` for vco, and `VSS` for loop_filter.
  Each MOS block declares two ties, both **checked**. `nwell_tap` sits on
  the drawn NWell, with Cont∩nSD∩Activ as the tap. `substrate_tap` uses
  `well_layer: null` plus one `well_boxes` box per nfet group, with
  Cont∩pSD∩Activ as the tap; the run reports it as
  `checked_by_well_assertion`, which is the weaker, caller-asserted claim.
  The MOS blocks run with `--deck sg13cmos5l`, so the rppd/rhigh bodies are
  carved out of GatPoly.
- **loop_filter is passive.** It draws no Activ, no NWell and no MOS, so it
  declares no ties and discloses that (`ties_disclosure.kind:
  "unexpressible"`). klt cannot run it in the MOS blocks' form either: it
  exits 1 on a cell with no transistor gate (friction row below,
  klayout-tools#2896). Its report uses the no-`active_layer`, no-`--deck`
  form, and the record explains why VSS's verdict is unaffected.
- **Antenna stays `not_checked`**, as in the divider-chain reads above.
- `manifests/check_erc_coverage.py` (CI) checks all five reports against
  their GDS, spec, LVS pair and expected rails and ties, and checks the run
  form from each report's `provenance`: the pinned `sg13cmos5l` deck and the
  rppd/rhigh carve-outs on the MOS blocks, and for loop_filter no deck and no
  gate net that contains `VSS`. See
  `manifests/README.md` → Item 11.

## What it is not

- **Not a partial drawing — and no longer an LVS-gapped one.** As of record
  `20261010-012952-a4ca1b8` (`reports/LATEST`, #195) all 577/577 planned
  devices are drawn, including the five MoM capacitors, and all six blocks are
  LVS `match` (#136 reached this first at 569/569; #195 redrew cp for DR-010). Earlier records in this directory narrate the older states
  (undrawn capacitors, 3/6 then 5/6 `match`); those are historical and
  unchanged. What stays true is that a `match` here is a topology verdict on
  a floorplan that is not a considered one (next bullet).
- **Not a considered floorplan — and now visibly so.** Groups are packed one
  device tall in a single row with generous spacing, and every net gets a
  private Metal3 track whether it needs one or not. At record
  `20261003-183059-dc5644a` the six blocks draw ≈269.7 mm of routed wire
  between them: `divider_chain` 234.509 mm, `vco` 12.995 mm (with the drawn
  caps; the record measures 16.305 mm for the same groups in the pre-#101
  single-row order, so issue #101's locality pass still saves ~3.3 mm — see
  "Routing"; the RECORD-001-era cap-less figure was 7 178 µm), `pfd`
  8.651 mm, `lock_detector` 10.076 mm,
  `cp` 2.336 mm, `loop_filter` 1.090 mm. (Older records quote 167 mm total
  and 3 913 µm for `vco`; those are pre-#114/#121 figures, historical.) It is
  DRC-clean and it is electrically the schematic; it is not an area-,
  parasitic- or matching-aware layout, and no claim here should be read as
  one. In particular the matched-device intent the plan records
  (`topology: "common_centroid"`) is **not** realised — not even on `vco`,
  whose locality pass reorders cells and slots for wire length alone: a
  single row is a linear array, not a common-centroid one.
- **Not a top-level assembly.** Six separate block cells; nothing composes
  them into one PLL.
- **~~Not post-layout-simulated.~~ Superseded by #30** — all six blocks now
  have a parasitic-annotated netlist and two (`vco`, `cp`) have had their
  ratified PVT matrices re-run against it. What stays true is the *reason*
  this bullet used to be here: the routing is not a plausible floorplan, so
  those results are an upper bound on parasitic loading rather than a
  prediction. See "Post-layout PVT" below.

## Post-layout PVT: **done** (#30), with three caveats that must travel with it

Both of the blockers this section used to record are gone. #29 landed the
routing, and `klt extract --deck sg13cmos5l --parasitics` now works with
**real curated metal R/C coefficients**:
[klayout-tools#1440](https://github.com/2AMLogic/klayout-tools/issues/1440)
closed via #2012 (deck registered in the parasitics registry), and the
follow-on gap where the deck registered but reported zero R/C
([#2113](https://github.com/2AMLogic/klayout-tools/issues/2113)) closed via
#2126 (curated Metal1–TopMetal1 coefficients plus four overlap pairs).

The work lives in [`sim/sg13cmos5l-postlayout-pex-pvt/`](../../sim/sg13cmos5l-postlayout-pex-pvt/)
— all six routed blocks have a committed parasitic-annotated netlist, and two
of them (`vco`, `cp`) had their ratified PVT matrices re-run against those
netlists with a schematic-level control arm. **Real extracted parasitics were
modelled** — `metals_without_coefficient` is empty for every block; nothing
fell back to a zero coefficient.

Three caveats belong with every number that campaign produced, and are
repeated here because this file is where a layout reader arrives first:

1. **The floorplan is still not representative, so every post-layout number
   remains an upper bound on parasitic loading, not a prediction — but less
   of one on `vco` since issue #101.** As routed at the RECORD-001 layout,
   the wire was not a plausible parasitic model of a real PLL: 147 mm of
   Metal3 on `divider_chain`, and 7 178 µm on `vco` — 413 µm of it on
   `ring1` alone, a node a compact ring closes in single-digit microns — an
   artifact of the routing style (see "What it is not"), not of the circuit;
   the `vco` lost ~50% of its frequency, ~99% of it parasitic *capacitance*,
   and a C-scaling bracket put a floorplan with an order of magnitude less
   wire nearer −6 … −10%. Issue #101's locality pass then cut `vco`'s wire
   to 3 913 µm (126 µm on `ring1`) with DRC/extraction/LVS verdicts
   unchanged, and RECORD-002
   ([`sim/sg13cmos5l-postlayout-pex-pvt/records/`](../../sim/sg13cmos5l-postlayout-pex-pvt/records/))
   measures the consequence rather than leaving it bracketed: the mean
   per-point deviation narrows from −49.3% to −22.6% (band 223.7 – 789.5 →
   347.6 – 1182.8 MHz), of which < 1 pp is the shared device floor and
   ~1.4 pp parasitic R. `divider_chain`'s 147 mm (at that record's layout)
   is untouched by it, and all the matching/area caveats below still apply
   to every block including `vco`.
2. **The post-layout records predate the current 6/6 LVS match.** All six
   blocks are LVS `match` at the current layout record
   `20261010-012952-a4ca1b8` (#195; first reached at
   `20261003-183059-dc5644a`, #136; see the next section), but the PEX/PVT
   records were measured on earlier layouts whose LVS state was narrower
   (3/6, later 5/6 with `lock_detector` unmatched). The newer layout evidence
   does not retroactively change those records' inputs or conclusions; each
   record states the match status of its own layout, and `vco`'s early
   deviation was not presented as a clean parasitic effect when its topology
   was unconfirmed.
3. **The coefficients are uncalibrated.** klayout-tools' own `LayerRC`
   docstring calls them "representative, uncalibrated, order-of-magnitude
   starter values" from public process data, with silicon calibration an
   explicit non-goal. Real numbers with a cited source — not silicon-correlated.

**Still open, and not tracked anywhere upstream**: a *representative* analog
floorplan — matching, supply grid, folding. Issue #101 addressed the wire
axis on `vco` (see "Routing" and RECORD-002); it did not make any block's
composition a representative analog floorplan, the other five blocks' rows
are untouched, and no issue currently owns that step. It is the one
prerequisite a *meaningful* (rather than upper-bound, or less-upper-bound)
post-layout PVT result still needs.

## LVS: three blocks were never compared; they are now

The per-record `lvs.<block>.json` artifacts show `pfd`/`cp`/`divider_chain`
comparing cleanly and `loop_filter`/`vco`/`lock_detector` failing with *"could
not convert subckt-call reference netlist … `cap_cmomi` is not a known
device"*. That is **not** "LVS failed" — it is *LVS never ran*, on exactly the
three blocks whose schematics instantiate a MoM capacitor.

Issue #30 re-ran all six at the current `klt`, changing one thing: adding the
`reference.device_map` entry klt's own error message names (`cap_cmomi` →
`{"kind": "capacitor"}`). Same GDS, same reference netlist, same deck, same
options. Evidence and the script are in
[`sim/sg13cmos5l-postlayout-pex-pvt/lvs-recheck/`](../../sim/sg13cmos5l-postlayout-pex-pvt/lvs-recheck/).

| Block | Verdict | Devices | Note |
| --- | --- | --- | --- |
| `pfd` | **match** | 66/66 | 0 errors |
| `cp` | **match** | 20/20 | 0 errors |
| `divider_chain` | **match** | 316/316 | 0 errors |
| `loop_filter` | **mismatch** | **0/3** | newly comparable. The routed cell has only the `rppd`; both `cap_cmomi` capacitors are undrawn, so it is not a loop filter |
| `vco` | **mismatch** | 38/45 | newly comparable. Unmatched: the undrawn `DECAP` (`cap_cmomi`) and the six `XBIAS` resistors, plus one `net.merged` on `BIAS.SUB!`. Not root-caused |
| `lock_detector` | **not compared** | — | blocker has *changed*: no longer the missing device class but `m=2` on a `cap_cmomi` card, the documented plain-element limitation recorded below |

This does not update the committed layout records (they are append-only
evidence of what that run produced); it is a later, separately-recorded
re-check.

**Issue #114 closed the capacitor half end to end.** The devices are drawn
(`cmos5l_devices.draw_mom_cap`), extract as `cap_cmomi` at the schematic's
own `w`/`l`, and LVS through the caller-side reference rewrite
(`mom_cap_reference`, see "LVS" above) — which also retires the `m=2`
limitation by expanding the multiplier one card per drawn marker. Verdicts
in the current record's own table (top of this README): `loop_filter`
**match** (3/3), `vco` mismatch with the `DECAP` matched and exactly #113's
residual left, `lock_detector` mismatch with all three capacitor units
matched and the pre-existing `SUB!` split left.

**Issue #113 closed the resistor half and re-ran this recheck.** The
record rebuild at `a95a887` carries #121's `divider_chain` fix plus the
six-line schematic change declaring `vco`'s `XBIAS` resistor bodies on
`VSS` instead of the private floating `sub!` — `pll_vco.gds` is
byte-identical to the prior record's, so the compare is the same layout
against the corrected reference. `run-lvs-recheck.sh` was re-run against
that record, so the artifacts in
[`sim/sg13cmos5l-postlayout-pex-pvt/lvs-recheck/`](../../sim/sg13cmos5l-postlayout-pex-pvt/lvs-recheck/)
now hold this run (the #30-era table above is the history it supersedes):
`pfd` **match** 66/66, `cp` **match** 20/20, `divider_chain` **match**
394/394 (181/181 nets — #121's added devices absorbed clean),
`loop_filter` **match** 3/3, `vco` **match** 45/45 (33/33 nets, no
`net.merged`), and `lock_detector` newly comparable in this flow — the
reference rewrite retired its `m=2` blocker — at **mismatch** 39/41
devices, 19/24 nets, exactly its documented `SUB!` `PU`/`PD` split, still
open. (#136 closed it in the layout flow's own record,
`reports/20261003-183059-dc5644a`; `run-lvs-recheck.sh` was **not** re-run
for #136, so the artifacts under `lvs-recheck/` still show the a95a887-era
`lock_detector` mismatch.)

## Friction: `klt`/deck gaps found on this port

Per the root `CLAUDE.md` friction protocol, every gap below was checked
against [`2AMLogic/klayout-tools`](https://github.com/2AMLogic/klayout-tools)
first and filed there — generic tool-gap description only, no design content.

| Gap | Filed | Status | Effect here |
| --- | --- | --- | --- |
| `klt erc` exits 1 ("no net ... has any geometry on the declared gate role") on a cell with **no transistor gate**, so a passive cell's supply nets and ties cannot be checked in the normal `active_layer` + `--deck` form. The message also points the user at layer numbers instead of the real cause. | [klayout-tools#2896](https://github.com/2AMLogic/klayout-tools/issues/2896) (filed by #147) | open | `loop_filter`'s item-11 ERC report uses a spec with no `active_layer`, run without `--deck`, so the rppd body becomes a fake "gate" in that run. The refused form's error envelope is committed in `reports/20261008-230856-cd95c87/`. |
| `klt gen-compose`'s router has **no track assignment between nets**: nets routed early reject the rest with `crosses already-routed net`. First measured at `klt` `b10fa3c` on the `cp` of that day (8 groups, 14 devices, 13 multi-pin nets, ~180 µm × 16 µm): **1 of 13 nets routed**, independent of placement spacing. Re-taken on every run since (`gen-compose.probe.block-*.json`); in the record `reports/LATEST` names, `20261027-175228-74cf8d0-dirty`, `cp` has grown to 13 groups / 28 devices / 97 ports / 22 multi-pin nets and the single-layer attempt routes **2 of 22**, 48 legs rejected `crosses already-routed net 'DN'`. The gap reproduces; the numbers are the run's, not this row's. | [klayout-tools#1467](https://github.com/2AMLogic/klayout-tools/issues/1467) (filed by #29's pass; re-measurement recorded on it by #35, and the 0.8.0 figures by #383) | **closed upstream as completed 2026-09-15** — its channel-track-assignment fix (PR #1840) is present at this repo's pin, so the 2-of-22 / 6-of-22 figures above were measured *with* it | This flow draws its own interconnect (`cmos5l_route.py`) — but the reason is now the #1962 row below, not this one. #1467 as filed is fixed; what a block of this shape still runs into is the unsolved layer/track assignment across many mutually-crossing nets. |
| When filed (#35's pass), `gen.py`'s `_PDK_ROLE_LAYERS` gave both IHP families **exactly one routing metal role** (`metal` = `Metal1`, the device-pad layer), where sky130 and gf180mcu each get `metal`/`metal2`/`metal3` + `via1`/`via2`, so `gen-compose`'s `routing.cross_block_layer_role` could not be named at all: *"'metal2' is not a known layer role for PDK family 'sg13cmos5l'"*, exit 1. **That rejection no longer reproduces, and the fix is substantive.** In the record `reports/LATEST` names, `20261027-175228-74cf8d0-dirty` (`klt` 0.8.0), the same request is accepted — exit 3 with `error: null`, 6 of 22 nets routed against 2 of 22 on one plane — and the composed `gencompose_cp_probe.gds` carries real geometry on the second plane: by `klt layers --top gencompose_cp_probe --flattened --format json`, the top cell itself draws 75 shapes on `Metal2` (10/0), 50 on `Via1` (19/0) and 76 on `Metal1` (8/0), and is the only contributor on 10/0 and 19/0. | [klayout-tools#1474](https://github.com/2AMLogic/klayout-tools/issues/1474) (filed by #35's pass; the IHP sibling of the closed sky130/gf180mcu #433/#1058) | **closed upstream as completed 2026-08-30, and the fix (PR #1478) is present at this repo's pin** — re-measured by #383, which also made the per-attempt layer tally part of every run (`attempts.*.top_cell_shapes`) | **Retired as a gap.** The role is nameable, the router draws on the second metal and vias down to the pads. What it does *not* do is route the block: 16 of 22 nets still fail, which is the separate live gap in the #1962 row below — not this one, and not #1467 as filed. |
| With both of the above fixed, `gen-compose` still leaves most of a dense multi-block composition unrouted: there is no layer/track assignment **across** nets, so the caller must pin every net's plane and waypoints by hand and discovers each conflict one invocation at a time. Measured at `klt` 0.8.0 on a 13-group / 28-device / 97-port block of 22 multi-pin nets: **2 of 22** routed on one plane, **6 of 22** with a second plane requested and genuinely drawn on — with the #1474 *and* #1467 fixes both present in that pin. | the already-open [klayout-tools#1962](https://github.com/2AMLogic/klayout-tools/issues/1962) (*"no help assigning layers/tracks across many mutually-crossing nets in one composition"*) — #383's pass recorded the SG13CMOS5L data point on it rather than opening a duplicate of a gap another port had already filed | open | **This is the live reason `cmos5l_route.py` exists**, and the one the two rows above hand off to. Re-measured on every run by `cmos5l_probes.probe_gen_compose_block_routing`; the day 22 of 22 route, the local router can go. |
| Every `klt gen` generator (`mos_array`, `res_array`, `diff_pair`, `cap_array`) rejected the `ihp-sg13cmos5l` PDK family outright, so a technology `klt` could *verify* it could not *draw*. `gen.py`'s `_PDK_ROLE_LAYERS` had no `sg13cmos5l` entry. | [klayout-tools#1462](https://github.com/2AMLogic/klayout-tools/issues/1462) (filed by #24's pass) | **closed 2026-08-30T04:31Z, and now present at this repo's pin** (issue #31's own re-bump — `layout/requirements.txt` pins past its merge commit `b10fa3c6e`) | `klt gen mos_array`/`res_array` do now draw here, DRC-clean. **#35 re-evaluated the local footprints against that output and kept them** — see "Generator-vs-local footprints" above for the three measurements and the two upstream issues (#1472/#1473) that would have to land first. The `res_array` half already clears the bar and is the place a future swap starts. |
| `mos_array`'s `voltage_flavor` param resolves to **no marker layer on either IHP family** (`_PDK_VOLTAGE_FLAVOR_LAYERS` has entries for gf180mcu and sky130 only), so a generated unit device carries no `ThickGateOx` (44/0) and extracts as the *thin*-oxide `sg13_lv_*` class. Reported honestly in `drc_hints.notes[]`, but with no params-level override to recover from. | [klayout-tools#1472](https://github.com/2AMLogic/klayout-tools/issues/1472) (new, filed by #35's pass; the family-coverage tail of the closed #1054) | open | One of the two reasons `cmos5l_devices.py` still draws the MOS footprints: this design's devices are the ratified HV flavour (DR-002 Decision 0), and generator output would extract as the wrong device class against every reference netlist. |
| `klt gen mos_array --flavor pfet` draws the shared `NWell` but **no well tap and no `NWell.pin`**, and declares no body port, so every generated PMOS body extracts onto an anonymous net — `klt extract` reports it in `unbiased_pmos_body_nets[]`. Distinct from the closed deck-side #1414: the deck's tie derivation works fine, the generator just draws nothing for it to recognise. | [klayout-tools#1473](https://github.com/2AMLogic/klayout-tools/issues/1473) (new, filed by #35's pass) | open | The other reason the MOS footprints stay local: `draw_pfet_array_well` draws the tap and names the well with the *schematic's* own body net, which is what keeps `unbiased_pmos_body_nets[]` empty and gives LVS a body net to match. |
| The curated `sg13cmos5l` deck's `EXTRACTION_DECK.capacitors` is empty — and CMOS5L has **no MIM at all**, so MoM is the only capacitor the technology offers and there is no fallback class. | [klayout-tools#1463](https://github.com/2AMLogic/klayout-tools/issues/1463) (filed by #24's pass) | **closed 2026-08-30**, with [#1466](https://github.com/2AMLogic/klayout-tools/issues/1466) closed by [#1475](https://github.com/2AMLogic/klayout-tools/pull/1475): the deck now carries a `mom_capacitors` entry for `cap_cmomi`/`cap_cmomf`. The LVS half closed with [#1942](https://github.com/2AMLogic/klayout-tools/issues/1942) (merged as #1944): a round-tripped `X ... PARAMS:` card is read as a real device of that class | **Retired for this port by issue #114's pin bump + local footprint.** All five `cap_cmomi` devices draw (`cmos5l_devices.draw_mom_cap`, DRC-clean at every instantiated size), extract as `cap_cmomi` with the schematic's own `w`/`l`, and LVS-match through `mom_cap_reference`'s reference rewrite. What remains local *by decision*, not by gap: no `klt gen` MoM generator exists on any family — `cap_array` still rejects `ihp-sg13cmos5l` with *"PDK family 'sg13cmos5l' has no MiM capacitor plate layers configured -- supported families: sky130, gf180mcu, sg13g2"*, re-verified at `klt 0.6.0+gdaf06a51a` for #114's bump |
| `klt lvs`'s `reference.deck` subckt-call conversion table is MOS-only, so a deck's own recognised `rppd`/`rhigh` resistors still need an explicit `reference.device_map`. | [klayout-tools#1464](https://github.com/2AMLogic/klayout-tools/issues/1464) | **closed 2026-08-30 as completed** (status corrected by #30's pass — the row said `open`) | **Retired by #114's run.** The deck's own curated table resolves `rppd`/`rhigh` (and the MOS subcircuits) at this repo's pin, verified live by the #114 record's references, which pass **no** `device_map` — `REFERENCE_DEVICE_MAP`/`CAPACITOR_PROBE_DEVICE_MAP` are deleted from `pll_cmos5l_layout.py`. The successor gap that made the deletion non-trivial is the #2327 row below |
| `klt lvs` cannot carry a custom-device-class `X ... PARAMS:` card through `reference.form: "subckt-call"`: the converter tokenizes `PARAMS:` as the subcircuit name and rejects the card, while the custom-class reader (#1942/#1944) only runs on the plain-element form — so a netlist mixing curated subckt devices *and* a `mom_capacitors` device has no single-request LVS shape. Reproduced at `klt 0.6.0+gdaf06a51a` on `sg13cmos5l`. | [klayout-tools#2327](https://github.com/2AMLogic/klayout-tools/issues/2327) (new, filed by #114's pass) | **closed upstream as completed 2026-09-22** via [PR #2334](https://github.com/2AMLogic/klayout-tools/pull/2334), present at this repo's `klayout-tools==0.8.0` pin (status corrected by #421's pass — the row said `open`) | **Workaround deleted by #421's pass**, per this row's own deletion trigger. At the pin the converter passes a rewritten `PARAMS:` card through untouched, so `mom_cap_reference` now rewrites the cap cards in place and hands the whole text to `normalize_reference_netlist` once — reference output verified byte-identical to the lift/splice version on every committed netlist that instantiates a MoM cap, and #421's refreshed flow record reports unchanged LVS verdicts and mismatch profiles for all six blocks. What stays in `mom_cap_reference` is caller-side *by necessity*, not by gap: no request shape derives the card itself (unit-suffixed `W`/`L`, `m=` expansion, generator-param stripping), and converted resistor cards still get their real values from the extractor's own resistance model, so no compare rests on the #1907 placeholder-value disclosure. The bare-micron `PARAMS:` card this row's pass wrote compared equal only at `0.6.0`; #646 re-encoded it for the 0.8.0 reader (see "Reference encoding at the 0.8.0 pin") |
| `klt extract --parasitics` rejects the `sg13cmos5l` deck as "unknown" despite its own `PARASITICS` being defined. | [klayout-tools#1440](https://github.com/2AMLogic/klayout-tools/issues/1440) | **closed 2026-09-19 via #2012** (deck registered in the parasitics registry) | Was half the reason post-layout PVT was scoped out. Retired — see "Post-layout PVT" above. |
| Registering the deck was necessary but not sufficient: `--parasitics` then *succeeded* while reporting `r_count`/`c_count` of 0 and listing all five metal levels in `metals_without_coefficient` — a "post-layout" netlist with no wire parasitics in it, disclosed but easy to miss. | [klayout-tools#2113](https://github.com/2AMLogic/klayout-tools/issues/2113) (filed by #30's Curator pass) | **closed 2026-09-19 via #2126** (curated Metal1–TopMetal1 `LayerRC` + 4 overlap pairs, each citing its public source line) | The reason `sim/sg13cmos5l-postlayout-pex-pvt/` can say real parasitics were modelled. Its `extraction/run-pex.sh` still hard-fails on a `klt` without them, so a silently-zero extraction cannot be produced by accident. |
| `klt extract --parasitics` emits **three-terminal `R` cards** for deck-recognised `rppd`/`rhigh` resistors (`R$39 a b bulk 7800 rppd L=30U W=1U`). ngspice's `R` card takes two nodes, so the extracted netlist is unparseable as written. | the already-filed [klayout-tools#1157](https://github.com/2AMLogic/klayout-tools/issues/1157) (*"klt extract's bare (non-`--pdk`) output for a 3-terminal drawn-resistor class is not ngspice-simulatable"*) — #30's pass recorded a [confirmation comment](https://github.com/2AMLogic/klayout-tools/issues/1157#issuecomment-5740464634) on it (2026-09-19) rather than opening a duplicate, **narrowing that issue's own scope condition**: the 3-node `R` card is emitted *with* `--pdk` supplied too, so it is not limited to bare mode | **closed 2026-09-23 via [#2336](https://github.com/2AMLogic/klayout-tools/pull/2336)** (status corrected by #422's pass — the row said `open`; the fix is in this repo's 0.8.0 pin) | `sim/sg13cmos5l-postlayout-pex-pvt/testbench/pex-to-ngspice.py` (transform 2) rebinds them to the PDK's own resistor subcircuit call — the identical binding the schematic netlist uses — and self-checks that no parasitic R/C card count changes. Needed only to replay the committed **pre-fix** snapshots now: at the pin the extraction emits the subckt calls itself (all six blocks extract with 0 three-terminal `R` cards), so transform 2 no longer fires on fresh output. |
| `klt extract` writes hierarchical net names joined with a **`.`** (`XBIAS.n2s` for a net that came from a sub-instance). `.` is ngspice's own hierarchy separator, so such a node cannot be probed, `.meas`'d or `.ic`'d by its written name, and the same token parses as a path expression wherever a node reference is read. | [klayout-tools#2145](https://github.com/2AMLogic/klayout-tools/issues/2145) (new, filed by #30's pass; the net-name sibling of #1157's device-card gap) | **closed 2026-09-19 via [#2153](https://github.com/2AMLogic/klayout-tools/pull/2153)** (status corrected by #422's pass — the row said `open`; the fix is in this repo's 0.8.0 pin) | `pex-to-ngspice.py` (transform 1) rewrites `A.b` → `A_b`, matched only between two identifier characters so numeric literals (`L=0.28U`) and dot commands (`.SUBCKT`/`.ENDS`/`.GLOBAL`) are never touched. Cost: the simulated net names diverge from the names in the extraction JSON report and the SPEF, so cross-referencing a result back to the report is a manual mapping step. Needed only to replay the committed **pre-fix** snapshots now: at the pin the extraction emits ngspice-addressable names itself (all six blocks pass through `pex-to-ngspice.py` byte-identical), so transform 1 no longer fires on fresh output — the divergence cost applies to the pre-fix snapshots only. |
| `klt drc`'s enclosure rules only flag an enclosed-layer shape that *partially* overlaps the enclosing layer (the deliberate `interacting` scope of klayout-tools#318's fix), and decks have no other way to require coverage — so a `Via1` sitting on **no** `Metal1` at all passes `metal1.enclosing.via1.1` clean, the most severe form of that violation invisible. The `sg13cmos5l` deck also reads no `Cont` rule (`6/0` is listed under `layers_in_stream_without_rules`). Reproduced at both this repo's pin (`daf06a51`) and `c2d79ead`. | [klayout-tools#2726](https://github.com/2AMLogic/klayout-tools/issues/2726) (new, filed by #136's pass) | **closed upstream as completed 2026-10-13** via [PR #2801](https://github.com/2AMLogic/klayout-tools/pull/2801) (opt-in required containment for cuts + sg13cmos5l via-stack coverage), present at this repo's `klayout-tools==0.8.0` pin (status corrected by #432's pass — the row said `open`) | Hid #136's open `XMPD` for three records: two riser `Via1`s landed beside a 0.25 µm-wide device's pads and no source/drain contact was drawn, and every DRC report said `clean`; only LVS saw it. The footprint is fixed (`cmos5l_devices.draw_hv_mos` now raises on an uncontacted terminal, and `layout/tests/` asserts every Via1 landing sits on a contacted Metal1 pad), and [`diagnosis/issue-136/probe-terminal-geometry.py`](diagnosis/issue-136/probe-terminal-geometry.py) checks orphan `Via1`s directly. **At the pin the deck does this itself**: a re-probe for #432's pass on a synthetic GDS with a `Via1` on no metal returns `metal1.enclosing.via1.1` and `metal2.enclosing.via1.1`, so the caller-side probe is belt-and-braces now, not a stand-in. The `Cont` half of the gap cell is untouched by that fix and stands as written (not re-measured). |
| The curated `sg13cmos5l` DRC deck has **no NWell rule at all**: no width, no same-net spacing (`NW.b`, 0.62 um) and no different-net spacing (`NW.b1`, 1.80 um). `31/0` appears only in `layers_in_stream_without_rules`. A layout with NWells on different nets therefore gets a clean verdict on the well-to-well rules its correctness depends on. Reproduced on a two-well synthetic GDS at `daf06a51` and `1eb3e4bf`. This is the IHP sibling of the closed sky130 #1420. | [klayout-tools#3012](https://github.com/2AMLogic/klayout-tools/issues/3012) (new, filed by #195's pass) | **closed upstream as completed 2026-10-16** via [PR #3570](https://github.com/2AMLogic/klayout-tools/pull/3570), present at this repo's `klayout-tools==0.8.0` pin (status corrected by #432's pass — the row said `open`). The shipped 0.8.0 deck goes past that PR's report: klayout-tools#3572 adds the different-net rule itself as net-aware `nwell.space.2` (`NW.b1`, 1.80 um — net identity approximated from n+ tap → Cont → Metal1; unmodelled jumpers over-flag, never silently pass) and the `NW.c/d/e/f*` NWell enclosure/space rules likewise landed — tracked under [#3573](https://github.com/2AMLogic/klayout-tools/issues/3573), closed `not_planned` 2026-10-16 as superseded by [#3585](https://github.com/2AMLogic/klayout-tools/issues/3585) (closed completed), not declined work — by merged PRs [#3644](https://github.com/2AMLogic/klayout-tools/pull/3644) (`nwell.enclosing.{p,n}activ{,.hv}.1`), [#3686](https://github.com/2AMLogic/klayout-tools/pull/3686) (`nwell.enclosing.{p,n}activ.dig.1`), [#3684](https://github.com/2AMLogic/klayout-tools/pull/3684) (`nwell.space.{p,n}activ{,.hv}.1`) and [#3701](https://github.com/2AMLogic/klayout-tools/pull/3701) (`nwell.space.{p,n}activ.dig.1`) | First exercised by #195's DR-010 cp, whose source-tied PMOS pair sits in an NWell on `XBUF.PSRC` beside five `VDD` wells. **Retired as a gap at the pin**: `klt drc` now checks NWell width, same-net space, and the different-net `NW.b1` itself — re-probed for #432's pass on a two-well synthetic GDS, where `nwell.space.1`/`nwell.space.2` fire on a 0.3 um gap and `nwell.space.2` fires on untapped wells 1.0 um apart (own nets) while wells chained to one Metal1 net stay clean. #195's caller-side measurement (7.36 um minimum, [`diagnosis/issue-195/probe-nwell.py`](diagnosis/issue-195/probe-nwell.py)) stays as the record's independent evidence, not a deck-coverage substitute. |

**Also confirmed, not a gap** (checked rather than assumed):

- `klt gen cap_array --pdk ihp-sg13cmos5l` still fails with *"PDK family
  sg13cmos5l has no MiM capacitor plate layers configured -- supported
  families: sky130, gf180mcu, sg13g2"* at `klt 0.6.0+gdaf06a51a`
  (re-verified for #114's pin bump; the family list grew by `gf180mcu`
  since the last check). That is still #1463's territory (CMOS5L has
  no MIM), not a new generator gap, and it is not a MoM generator either —
  the capacitor's drawing side stays local, exactly as the #1463 row above
  records.
- ~~`klt lvs`'s refusal to convert a `cap_cmomi` card with `m=2`~~ —
  **retired by #114**: the caller-side reference rewrite expands `m=`
  one `X ... cap_cmomi W= U L= U` card per drawn marker, and `lock_detector`'s
  `m=2` unit now compares (both units matched). The refusal itself was a
  documented, deliberate limitation of the plain-element conversion, never
  filed; the rewritten-card path makes it moot.
- `klt deck info --deck sg13cmos5l` reports `nfet, pfet, resistor,
  cap_cmomi, cap_cmomf` — every class this port's drawn devices need is
  covered, capacitors included as of #1466/#1475.

## `pll_vco` re-floorplan with `XCDECAP` above the channel (#759)

[`reports/20261230-024900-abed8d59-vco/`](reports/20261230-024900-abed8d59-vco/record.md)
is a **VCO-only** record from source revision `abed8d59`. To reproduce it, run
`BLOCK=vco layout/bin/run-pll-cmos5l-layout-flow.sh` at that revision with
klt 0.8.0 and the [cold-start PDK pair](../../sim/README.md#cold-start).
The build drew all 45 devices, passed block DRC and matched LVS.
`pll_vco.gds` has SHA-256
`34262859ec52a5cbfe7fb3a7556e6b00cf8ccf0fb7bd72b1c3f27378585da8ef`.
Analog T1 item 7 cites the [PEX measurement on this GDS](../../sim/sg13cmos5l-klt-pex-signoff/records/RECORD-016-ring-first-row-vco-nominal-pex.md).
`reports/LATEST` names the six-block record used for the other blocks.
The DR-019 redraw is in [20261230-122639-870e62d1](reports/20261230-122639-870e62d1/record.md)
and the first DR-024 redraw in [20261230-155727-357e023a](reports/20261230-155727-357e023a/record.md).
`reports/LATEST` names [20261230-184536-558d9e4a](reports/20261230-184536-558d9e4a/record.md).
It uses 1 µm between the divider's 46 groups and `--vco-floorplan locality` for the six-block
record. The four slow-corner miscounts are recovered, and both full extracted nine-corner matrices pass.
[Timing evidence](../../sim/sg13cmos5l-divider-max-frequency/records/RECORD-017-dr024-compact-fleet-campaign.md)

| Compose metric | `20261225-163316-cc8284e2` | `20261229-092856-fae7711e-vco` | this record |
|---|---:|---:|---:|
| First signal track above the row (um) | 72.0 | 7.4 | 7.4 |
| Total routed wire (um) | 13020.60 | 4396.19 | 5553.87 |
| `ring1` routed wire (um) | 526.22 | 75.08 | 64.86 |
| `ring2` routed wire (um) | | 140.66 | 37.50 |
| Extracted / schematic frequency, one nominal corner | 0.393 | 0.680 | 0.850 |

`XCDECAP` sits above the top routing track, at the same size and on the same
two nets; the other groups are split per (type, schematic cell), placed 1 um
apart in the order `pll_cmos5l_layout.FIXED_ROW_ORDERS["vco"]` declares and
laid out by `cmos5l_floorplan.fixed_row_floorplan`. The five switching pairs
abut in ring order, the stage current sources flank them and the bias circuit
takes the row ends. Total wire is longer than in the previous record because
the supply, bias and stage-internal nets now cover more of the row; the ring
nets, which set the frequency, are shorter. Post-layout results and their
limits are in
[`sim/sg13cmos5l-vco-refloorplan`](../../sim/sg13cmos5l-vco-refloorplan/).

## Directory layout

```
layout/sg13cmos5l-pll/
  README.md                        # this file
  reports/
    LATEST                         # plain-text pointer to the newest record id
    <record-id>/                   # <YYYYMMDD-HHMMSS>-<short-git-sha>[-dirty]
      record.md                    # verdict + per-block table (read first)
      plan.json                    # the schematic-derived plan, every group
      build.json                   # per-group draw/DRC/extract/match + per-block
                                   #   compose/route/DRC/extract/LVS results
      <group>.gds                  # each matched group's own drawn cell
      drc.<group>.json             # ...its `klt drc --deck sg13cmos5l` result
      extract.<group>.json         # ...and its `klt extract` result
      <group>.extracted.spice      # ...and the netlist that extraction wrote
      compose.<block>.json         # each block's placement *and* its routing:
                                   #   per-net track, trunk extent, pin list,
                                   #   wire length, and every incomplete net
      pll_<block>.gds              # the composed, routed block cell
      drc.pll_<block>.json         # its DRC result
      extract.pll_<block>.json     # its extraction result
      <block>.reference.spice      # the schematic netlist LVS compared against
      lvs.<block>.request.json     # the `klt lvs` request as sent
      lvs.<block>.json             # ...and the response as received
      lvs.<block>.cap-probe.*.json # the secondary, capacitor-mapped probe,
                                   #   only for blocks that did not convert
      gencompose_probe.gds         # the throwaway cell the router re-probe uses
      gen-compose.probe.*.json     # ...and both probe requests + responses
      gen-compose.probe.block-*.json  # the same probe against a REAL block
                                   #   (`cp`) — declare-only, routed, and
                                   #   routed-with-a-second-plane: the
                                   #   klayout-tools#1962 re-measurement
      gencompose_cp_probe.gds      # ...the composed cell the LAST of those
                                   #   three attempts wrote (all three name
                                   #   the same output), the file the
                                   #   per-attempt `top_cell_shapes` layer
                                   #   tally in build.json is taken from
      gen.probe.<probe>.json       # `klt gen mos_array`/`res_array` run on
                                   #   this design's own group params
      genprobe_<probe>.gds         # ...the cell each of those drew
      drc.genprobe_<probe>.json    # ...its DRC result
      extract.genprobe_<probe>.json    # ...its extraction result
      genprobe_<probe>.extracted.spice # ...and the netlist it extracted to,
                                   #   which is where `sg13_hv_*` vs
                                   #   `sg13_lv_*` is actually visible
```

**Deduplicated storage (issue #261).** From the first record written after
that change, artifacts of 64 KiB or more are moved into the shared immutable
`reports/objects/<sha256>` store and replaced by a same-path relative
symlink; `record.md`, `plan.json` and `build.json` stay inline, and an
`artifacts.json` lists every other file's sha256, size and storage kind.
Earlier records are plain files and are never touched.
`layout/bin/record_store.py verify <record-dir>` fails on a missing,
dangling or corrupt reference. Storage only: per-run outcomes are unchanged,
and reuse never substitutes for a rerun. No saving is measured here.

The `gen-compose.probe.block-*` and `gen.probe.*`/`genprobe_*` artifacts are
**evidence about the tools, not part of the layout**: nothing they draw is
composed, routed, LVS'd, or counted in this record's verdict. See
"Generator-vs-local footprints" above for what they measure and why.

`<record-id>` mirrors `sim/`'s own `<YYYYMMDD>-<HHMMSS>-<short-git-sha>`
(UTC) convention, including the `-dirty` suffix's meaning: *the flow that
produced this evidence differed from the named commit*. Every `klt` response
inside a record is committed unedited but for one rewrite: the record
directory's own absolute path is replaced with `.`, so a record is a
reproducible artifact rather than a transcript of one machine.
