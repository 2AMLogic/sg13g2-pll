# `manifests/` — the block's graded `klt signoff` state

| File | What it is |
| --- | --- |
| [`sg13g2-pll.json`](sg13g2-pll.json) | **The block manifest** — the stable path the fleet's tier roll-up consumes (2AMLogic/2am#956 reads exactly this file per canary). Declares the block's `block`/`kind` and, per T1 item, the evidence envelope that backs it. A citation pins its claimed input revision with `content_hash`; `klt signoff` refuses to grade a citation whose own provenance names a different revision (`stale_evidence` — a manifest citing an artifact that has since changed **fails**, it does not rot). |
| [`sg13g2-pll.tier-report.json`](sg13g2-pll.tier-report.json) | **The verdict of record** — `klt signoff --manifest manifests/sg13g2-pll.json --format json`, committed verbatim. Issue #6 (the gap-to-T1 tracker) points here instead of carrying its own hand-maintained checklist. |
| [`.github/workflows/signoff.yml`](../.github/workflows/signoff.yml) | Re-runs the grade on every push/PR and byte-compares the fresh report against the committed one — drift is a CI failure by design. |

## Verdict, read off the committed report

`tier: null` — **16 of 22 T1 items `met`** (22 = 11 items × 2 partitions,
`kind: "mixed-signal"`). Item 9 is `met` on both partitions from a
`klt signoff --attest 9` envelope (#218, see "Item 9"). Item 10 moved to `met` on both partitions (#266);
item 1 went `unmet` on both at that pin bump and is `met` again from a
`klt signoff --attest 1` envelope (#267, see "Items 1 and 2").
The refreshed DR-019 divider supplies the digital LVS (4), nominal PEX (7)
and structural power-delivery (11) evidence. The grading command is

```
klt signoff --manifest manifests/sg13g2-pll.json --format json
```

Exit code 3 is the *expected* contract for a block that is not yet T1 — the
command ran and graded (exit 0 = every item met; exit 1/2 = the run itself
errored and nothing was graded). The per-item `met`/`unmet` rows and the
`reason` for every unmet item are in the committed report; this README is the
**claim** — the scope and caveats a `met` row carries, which the grader
cannot check on its own.

## Claim

### Block and kind

- `block`: `sg13g2-pll` — this repo's row id in the fleet roll-up
  (2AMLogic/2am#956).
- `kind`: **`mixed-signal`**, confirmed against the block rather than taken
  from issue #104: this design is the fleet's first *closed-loop,
  mixed-signal* SG13CMOS5L entry — six blocks with real charge-domain and
  tuning-loop dynamics (`docs/chipalooza/challenge-6-proposal.md` §1) — a
  charge-pump PLL ported per `spec/decision-records/DR-001-pll-architecture.md`.
- **Partition boundary** (required by the mixed-signal kind, so a reviewer
  can tell which evidence covers which silicon):
  - **Analog partition** = the loop's continuous-time / charge-domain path:
    `pfd` (charge-domain reset timing), `cp`, `loop_filter`, `vco`
    (current-starved ring), `lock_detector` (passive window comparator).
  - **Digital partition** = `divider_chain`: cascaded ÷2/3 Vaucher cells
    with the DR-019 front end and the N-independent retiming flop, hand-captured from
    the committed schematic (no RTL, no synthesis, no P&R) — the tier doc's
    **full-custom digital sub-case**, graded by the Digital column but
    evidenced (SPICE-reference LVS, PVT-matrix SPICE) exactly like the
    Analog column's artifacts.
  - No chip-level `pll_top`/pad-ring wrapper exists yet (DR-004) — all
  evidence below is per composed sub-block, and the manifest's citations
  name the digital partition's largest composed block, `pll_divider_chain`
  (314 devices, 160 routed nets).

### The one artifact story every citation traces to

Items 2, 3, 4, 7 and 11 on the digital partition use the DR-019 divider as re-sized by DR-024.
Six-block record [20261230-184536-558d9e4a](../layout/sg13cmos5l-pll/reports/20261230-184536-558d9e4a/record.md)
contains its 1 µm group-spacing layout, GDS SHA-256
`bd41811103f555df14c0733dff683a96e1be0b3dea28ae7ea664c3e982b9ebfe`. LVS and
nominal PEX both use references derived from the committed schematic. The four
`mos_ss` codes that missed on the 6 µm layout in RECORD-015 now divide exactly.
Both full extracted nine-corner matrices for this GDS pass, 612 of 612 units.
[Frequency campaign](../sim/sg13cmos5l-divider-max-frequency/records/RECORD-017-dr024-compact-fleet-campaign.md)

### Item 3 — DRC clean: `met` (both partition rows), with the coverage disclosure the grader cannot check

The manifest's `"3.analog"` and `"3.digital"` entries are command-backed:
`klt drc` runs live with the curated `sg13cmos5l` deck on
`pll_lock_detector.gds` (analog) and `pll_divider_chain.gds` (digital), so CI
re-grades against the artifacts as committed, not against a file's say-so.
The analog sample is the stream `2.analog`, `4.analog` and `11.analog` cite;
klt 0.10.15 grades item 2 `layout_stream_mismatch` otherwise (#756).

- **Scope disclosure.** Each partition row samples one block. The block has **no chip-level top GDS**
  (DR-004), so the claim the row carries is: *every composed sub-block is
  drawn and DRC-checkable at the pinned deck*. All six are DRC-clean today
  — one shared record directory holds the six committed per-block runs
  (`layout/sg13cmos5l-pll/reports/20261230-155727-357e023a/drc.pll_{pfd,cp,
  vco,divider_chain,lock_detector,loop_filter}.json`, `status: clean`,
  `violation_count` 0; all 46 divider groups and the composed block were drawn clean) —
  the mechanically graded citations are two of them, re-run live.
- **Sibling-record check (`manifests/check_drc_coverage.py`).** The live
  commands re-run the lock detector and divider only, so the other four blocks
  are not re-graded. The item-10 inventory's DRC check (negative tests in
  `manifests/test_check_drc_coverage.py`, run on temporary copies) resolves the
  authoritative six-block record from the manifest's LVS/layout citations
  (`20261230-155727-357e023a`)
  and requires for every block: wrapper
  `ok: true`, `returncode: 0`, `status: clean` with `violation_count` 0 and no
  listed violations, provenance input hash equal to the sha256 of the adjacent
  `pll_<block>.gds`, and a `coverage` object that still carries the
  `rules_skipped` and `layers_in_stream_without_rules` disclosures (they may
  be non-empty; the starter deck is not required to be complete, and this is
  not a foundry-signoff claim). It also verifies each live item-3 command's
  GDS hash equals both the citation's `content_hash` and the record's GDS for
  that block, and that `3.analog` runs on the stream `2.analog` attests. A new layout revision therefore needs fresh matching
  DRC evidence; historical records are never edited.
- **Coverage gaps, quoted from the two live citations** in
  [`sg13g2-pll.tier-report.json`](sg13g2-pll.tier-report.json) (klt 0.10.15;
  item 3 requires these disclosed, never hidden behind "clean"). "Clean"
  means clean against the rules the curated `sg13cmos5l` starter deck has,
  and nothing more.
  - `deck_scope`, the same for both rows: `5.1 NWell`, `5.5 Activ`,
    `5.8 GatPoly`, `5.16 Metal1`, `5.17 Metaln`, `5.19 Via1`, `5.20 Vian`,
    `5.21 TopVia1`, `5.22 TopMetal1`, and the curated `Via1`, `Via2` and
    `Via3` upper-landing containment checks.
  - `layers_in_stream_without_rules` (drawn layers the deck has no rule for):
    - `3.analog` (`pll_lock_detector.gds`): `8/2` Metal1.pin, `28/0`, `30/2`
      Metal3.pin, `31/2` NWell.pin, `63/0`, `99/39`, `111/0`, `128/0`,
      `160/0`.
    - `3.digital` (`pll_divider_chain.gds`): `8/2` Metal1.pin, `30/2`
      Metal3.pin, `31/2` NWell.pin.
  - `rules_skipped` (deck rules the run did not apply):
    - `3.analog`: `metal4.enclosing.topvia1.1`,
      `topmetal1.{enclosing.topvia1.1,space.1,width.1}`,
      `topvia1.{space.1,width.1}`.
    - `3.digital`: `metal3.enclosing.via3.1`,
      `metal4.{enclosing.topvia1.1,enclosing.via3.1,space.1,width.1}`,
      `topmetal1.{enclosing.topvia1.1,space.1,width.1}`,
      `topvia1.{space.1,width.1}`, `via3.{space.1,width.1}`.

### Items 1 and 2 — design sources and layout: both `met`; item 1 from a `klt signoff --attest 1` envelope (#267)

**Item 1 is `met` on both partitions from an artifact-anchored attestation
(#267).** The pin that brought the item-10 producer (klayout-tools#2844, #266)
accepts only a `generic` attestation for items 1, 9 and 10, so the native
`klt lvs` citations item 1 used to carry were refused (`unmet`/`wrong_kind`).
`1.analog` and `1.digital` now both cite
[`inventories/item-1.envelope.json`](inventories/item-1.envelope.json), bound to
inventory [`inventories/item-1.json`](inventories/item-1.json). Its `sources`
list contains 70 schematics, 35 per PDK tree including the five cells added
for DR-019. Its `derived` list contains 12 netlists, 6 per tree. The
envelope hashes every source and netlist, so a drifted schematic or netlist fails
`klt signoff --attest 1 --check` in `signoff.yml`. Since klt 0.9.0 the envelope
also lists them in `provenance.input.paths`, which the grader requires; the
manifest pins that list's rollup hash (not the inventory file's hash). Item 2
still accepts native citations and is unchanged.

**Disclosed gap: no xschem in `signoff.yml`.** Each derived netlist's freshness
`check` is the offline [`check_netlist_stamp.py`](check_netlist_stamp.py): it
compares every `*.sch`/`*.sym` in a tree and each netlist against
[`../design/netlist.stamp.json`](../design/netlist.stamp.json), so editing a
source or a netlist without re-stamping fails. It does **not** regenerate: it
cannot show the stamped netlist equals what xschem emits for the stamped
sources. That regeneration gate stays `netlist.yml` (`design/netlist.sh --check`,
fleet-pinned xschem 3.4.7 built from the upstream tag by
`.github/scripts/install-xschem`). After a design change: run both `netlist.sh`, get
`netlist.yml` green, `python3 manifests/check_netlist_stamp.py --update`, then
re-attest and regrade (commands under "Reproducing the grade").

The rest of this section describes the
sources and the gap behind the old citations and still holds.

Items 1 and 2 bound to no `klt` verb at the previous pin: `klt signoff` graded them on whether
*some* passing native envelope was cited and fresh against its pinned
`content_hash`, **not** on topical relevance (`docs/cli/signoff.md` → "Items
1, 2, 9, and 10"). A `met` row here therefore means "a fresh passing
envelope over these artifacts is cited", and the claim itself rests on the
committed material named below. Compound (list) citations are accepted for
item 11 only, so each partition row cites one envelope, mirroring item 4:

The table below is the historical form, kept because the rest of the
section describes it; the item-2 rows have since moved with the record
(#519: `20261221-034901-49a4c45a`; #683: `20261222-020503-1db2f293`, which
redrew only `pll_cp`), and the item-1 rows now cite the attestation
envelope.

| Row | Cites (record `20261010-012952-a4ca1b8`, #195, historical) | Pinned to |
| --- | --- | --- |
| `1.analog` | `lvs.lock_detector.json` (`/response`) | `pll_lock_detector.gds` `54bea524…afc` |
| `1.digital` | `lvs.divider_chain.json` (`/response`) | `pll_divider_chain.gds` `27149fd0…5196` |
| `2.analog` | `extract.pll_lock_detector.json` (`/response`) | `pll_lock_detector.gds` `54bea524…afc` |
| `2.digital` | `extract.pll_divider_chain.json` (`/response`) | `pll_divider_chain.gds` `27149fd0…5196` |

- **Item 1 (design sources).** The artifacts are the committed schematics
  (`design/*.sch`, `design/sg13cmos5l/*.sch`) and the netlists derived from
  them (`design/netlist/*.spice`, `design/sg13cmos5l/netlist/*.spice`:
  `cp`, `divider_chain`, `lock_detector`, `loop_filter`, `pfd`, `vco`),
  generated by `design/netlist.sh` and `design/sg13cmos5l/netlist.sh`. The
  cited LVS envelopes are the closest envelope that *consumed* that netlist
  lineage (layout vs. the SPICE reference); they do not prove the netlists
  are current. **"Regenerated on design change" is enforced separately** by
  [`.github/workflows/netlist.yml`](../.github/workflows/netlist.yml), which
  regenerates every netlist with the committed generators and fails on
  `git diff`. The gate builds the fleet-pinned xschem 3.4.7 from the
  upstream tag via `.github/scripts/install-xschem` (issue #490) — the
  same version the committed netlists were generated with. Disclosed gap
  of that gate: the `* xschem XSCHEM Vx.y.z` banner line (committed:
  3.4.7; local verification used 3.4.4) is still the one line excluded
  from the diff (`git diff -I`) — redundant rather than load-bearing now
  that the pinned build matches the committed banners, and tracked
  separately in #494; it is excluded, not compared. The SG13G2 PDK is pinned
  to the last IHP-Open-PDK commit before the `mm_ok=1` symbol change (the
  host copy has no recorded
  revision, so this is a best-fit pin). The job was observed green on a
  GitHub runner on PR #155; the local run also reproduced all 12 netlists
  apart from that banner line.
- **Item 2 (layout).** The artifacts are the six composed `pll_<block>.gds`
  in the record, with provenance in `record.md` and the reproducible flow
  `layout/bin/run-pll-cmos5l-layout-flow.sh`. The cited `klt extract`
  envelopes are bound by hash to the exact GDS.
  The item-10 check `manifests/check_lvs_coverage.py` also requires, for all six
  blocks, an `ok` extract envelope with `status: extracted` whose input hash
  equals the adjacent GDS, so the two cited samples cannot hide a missing or
  stale sibling.
- **`divider_chain` is the full-custom, hand-captured sub-case for item 2
  (and item 1)**: no RTL, no synthesis and **no P&R**. Its digital-column
  rows are satisfied by the Analog column's artifacts per the tier doc: the
  GDS is hand-drawn (by this repo's `cmos5l_devices.py`/`cmos5l_route.py`,
  not place-and-route output) from the committed schematic. No P&R script
  exists or is claimed.
- Tool gap: `klt signoff` cannot bind items 1/2 to a generator, directory
  or command-backed netlist-freshness check; see the friction issue filed
  at 2AMLogic/klayout-tools#2887.

### Item 4 — LVS (both partitions `met`)

The analog row cites the `lock_detector` LVS wrapper in
`layout/sg13cmos5l-pll/reports/20261230-155727-357e023a/`.
Its `"pointer": "/response"` selects the original
`klt lvs` envelope. The digital row cites the divider in that record, which matches 314/314 devices and 160/160 nets.

**Re-pinned by #195, then by #519, then by #683.** #195's record was a full flow re-run
that redrew `pll_cp` for DR-010 (#165); every 1/2/4 citation moved to it
together, because `check_lvs_coverage.py`, `check_drc_coverage.py`,
`check_erc_coverage.py` and `check_pex_coverage.py` all derive the one
authoritative six-block record from `4.analog`. #519 moved them again, to
`20261221-034901-49a4c45a`: that record redraws only `pll_divider_chain`
(the sized XD0 of DR-017/DR-018 on the registered-modulus repair), and the
five analog GDS are byte-identical to #195's (same sha256-named objects in
`reports/objects/`), so the analog `content_hash` pins are unchanged and
only the directory they resolve from moved. #683 moved them once more, to
`20261222-020503-1db2f293`: that record redraws only `pll_cp` (the DR-010
Amendment 1 sizing of #671), the five other GDS are byte-identical to #519's
record, and only the `cp` pin changed. Both records were produced at
klt 0.8.0 (#683's on KLayout 0.30.12, #519's on 0.30.14), so their envelopes
carry no `klayout_version_mismatch` flag.

- #519's `4.digital` citation was `lvs.divider_chain.json` (`/response`), pinned to
  `sha256:7a6e5b3e…0d28` = sha256 of the sized `pll_divider_chain.gds`:
  **`match` 394/394 devices, 181/181 nets** against
  `divider_chain.reference.spice`, the sized export derived from the same
  design as the promoted `dut/` leg. It was uncited from #515 (the repair
  moved the schematic ahead of the layout: 392/394, 177/181 on the old GDS)
  until #519 redrew the cell and re-ran LVS (#647, #650, #653, #655, #656,
  #661; RECORD-005 to RECORD-010). The current export includes the
  `tspc_mstg_xd2` front end. The redrawn divider has a fresh `4.digital` citation.
- `4.analog` = `lvs.lock_detector.json`, pinned to
  `sha256:54bea524…afc` = sha256 of `pll_lock_detector.gds`. **Why
  `lock_detector`:** it is the block whose `SUB!` `PU`/`PD` split was the
  last documented LVS mismatch (closed by #136), so citing it is the
  strongest single sample. One citation stands for five blocks, so the
  item-10 check `manifests/check_lvs_coverage.py`
  (negative tests in `manifests/test_check_lvs_coverage.py`,
  run on temporary copies) inspects the exact record the manifest cites and
  requires for every block, the divider included, wrapper `ok: true`,
  `returncode: 0`, `response.status == "match"`, and
  `response.provenance.input.content_hash` equal to the sha256 of the
  adjacent `pll_<block>.gds`. A missing, failed, mismatching or stale
  sibling fails CI even though the grader never sees it.

Archived matches to the reference used for each block (record
`20261230-155727-357e023a`, 497 of 497 devices, 279 matched nets across the six,
klt 0.8.0):

| Block | Partition | `pll_<block>.gds` sha256 (= envelope input hash) |
| --- | --- | --- |
| `pfd` | analog | `30588e30497221d5211eec168e71a1e326a821c65e4cb43b18aab622729f16a7` |
| `cp` | analog | `80a59b149f4342b455ffb4bdd4b72d93732fef4fa52c4b4a6d1626e88dfc577f` (DR-010 Amendment 1 redraw, #683; was `840267fd…e050`, the #195 redraw) |
| `loop_filter` | analog | `8a3c9e3ee57f2b414133b9a4b0ff7a0cf3a8be889940cfaa3780587565debce3` |
| `vco` | analog | `72577aed7432919c03b374bedae6c1b6e1a1a5ca90ced00cbec7244d2395dd30` (#356 redraw) |
| `lock_detector` | analog (**cited**) | `54bea524f81541c7c3be3fdad14423acf47eb7a0972c07932701c3e691ac2afc` |
| `divider_chain` | digital (**cited**) | `ecdad0416394ded2e1817037e970ca95034bb73bcea4dfe8152ceaa2a1ee034e` (DR-019) |

Disclosures that travel with these envelopes (not softened):

- **`power_connectivity.status` is `"unchecked"`** in the archived LVS envelopes
  (expected for a SPICE reference). That satisfies item 4; it is **not** a
  verified power grid and must not be read as one.
- **`klayout_version_mismatch: true`** on the #195 source envelopes: they
  were recorded with `klt 0.6.0+gdaf06a51afaf` on KLayout `0.30.12`, not the
  engine version the tool expected. The grader accepted that provenance
  (`input_verified: true`, status `met`), and the record was not claimed to
  have been produced on the expected KLayout. #519's record
  (`20261221-034901-49a4c45a`) was produced at klt 0.8.0 on KLayout 0.30.14
  and carries no such flag on any of its twelve envelopes; #683's
  (`20261222-020503-1db2f293`, KLayout 0.30.12) likewise.

### Item 7 — post-layout verification (both partitions `met`)

**What is cited.** Item 7 accepts only a `klt pex` envelope. The VCO envelope is bound
to the GDS in the VCO-only record `20261230-024900-abed8d59-vco` (#759,
[RECORD-016](../sim/sg13cmos5l-klt-pex-signoff/records/RECORD-016-ring-first-row-vco-nominal-pex.md)).
The other five GDS hashes are verified against the six-block record `20261230-155727-357e023a`. RECORD-018 refreshes the divider envelope.
The envelopes use klt 0.8.0 / KLayout 0.30.12 / ngspice-47, one nominal
corner each, `--backend local`,
`sim/sg13cmos5l-klt-pex-signoff/run-klt-pex.sh` with the committed requests.
All six were re-run for #683: the five blocks whose GDS the redraw left
byte-identical came back with RECORD-011's own file hashes (four are the
#652 successor archive's bytes, RECORD-006; the divider's is RECORD-011's
re-run against the promoted sized leg), and `cp`'s was re-run against the
re-sized leg. `lock_detector`'s
history: it landed with #157 (RECORD-004, `klt 0.9.3.dev3`), #152's audit
had withheld it because the committed PEX snapshot predated the #136
substrate-split re-route, and its `body_bias.status: biased` (zero unbiased
devices) closes that audit row. The PEX gate verifies each
`provenance.input.content_hash` against that block's published GDS.
For a single-block record, the same gate also requires clean DRC and
matching LVS with zero violations and errors, both bound to that GDS.

| Item | Citation | GDS sha256 (= `content_hash`) | Spec row measured (schematic -> extracted) |
| --- | --- | --- | --- |
| `7.analog` | `sim/sg13cmos5l-klt-pex-signoff/reports/pex.vco.json` | `pll_vco.gds` `34262859...5da8ef` | ring `clk_period_s` at `VCTRL`=1.65 V from 1.41402 ns to 1.66397 ns (**+17.677 %**) |
| `7.digital` (DR-019) | `.../pex.divider_chain.json` | `pll_divider_chain.gds` `b3b06e8f…95ca` | word 000000 divide period 640.011 ns schematic, 640.000 ns extracted (100 MHz input) |

The analog partition has five blocks but a manifest key takes **one**
envelope (a list of envelopes with different hashes grades
`invalid_evidence`). The citation follows the nominal VCO period across redraws. The same directory contains the sibling envelopes for `pfd` (UP/DN average duty, +77.9 % / +9.3 %), `cp`
(output current at the 10 uA reference, -0.07 % up / +0.001 % down on the
DR-010 Amendment 1 redraw, and since #683 the dump buffer's tracking beside
it: at this nominal point `VDUMP - VOUT` is -76.0 / +71.9 mV on the schematic
leg and -76.3 / +72.2 mV extracted),
`loop_filter` (NZ step-response t63, +29.7 %), and `lock_detector`
(#157's RECORD-004: error-burst transition +33.6 %, RC recovery +16.9 %,
settled supply current −91 % on a nanoamp scale).

**#519 restored `7.digital` for the sized divider.** From #515 the repair
had moved `design/sg13cmos5l/netlist/divider_chain.spice` ahead of
`pll_divider_chain.gds`, so `check_pex_coverage.py` listed the block in
`STALE_PENDING` under #519 and the manifest withheld `7.digital`. #519's
promotion retired the entry after `dut/pll_divider_chain.schematic.sp`
was flattened from the sized hierarchical export. The nominal envelope
`pex.divider_chain.json` compares that flat leg (`sha256:6a0c19a2…4caf`,
pinned in `leg-provenance.json`) against the record's extraction. The 8-of-8
matched 640 MHz comparison staged the hierarchical schematic snapshot,
whose bytes matched that export (`sha256:8a5c4401…03a`). The nominal run's
retained netlist is byte-identical to R11's raw extraction
(`sha256:19b5aed0…08b5`). R11 staged the direct DUT
(`sha256:20868927…c40e`) generated from that extraction by
`build-extracted-dut.py`, which adapts the subcircuit name and port order
and ties `vsubs` to 0 V.

As of #519, `STALE_PENDING` was empty; #671's re-sizing listed `cp` again
until #683's refresh retired the entry. #514 moved the divider export ahead of its layout.
RECORD-017 brings the leg, extraction and GDS back into agreement and retires
that entry. RECORD-018 rebinds them after DR-024, and RECORD-019 measures the compact DR-024 layout. The gate re-flattens the schematic and verifies the committed
raw DUT against the nominal envelope's extraction digest. The archived nominal
envelope measures divide-by-64 periods at one corner. The matched
comparison (RECORD-010 section 10) establishes the sizing result at
640 MHz.

**Body-bias audit (the step that decides what may be cited).** Each block's
PEX netlist was checked for how device bodies are bound, and the netlist's
GDS compared with the current record's:

| Block | Snapshot netlist checked (`sim/sg13cmos5l-postlayout-pex-pvt/netlist-snapshots/`) | Snapshot GDS == current GDS? | Device bodies in snapshot | `klt pex` `body_bias.status` on current GDS | Verdict |
| --- | --- | --- | --- | --- | --- |
| `pfd` | `pll_pfd.pex.spice` | yes | nmos `VSS` (33), pmos `VDD` (33) | `biased` | pass |
| `cp` | `pll_cp.pex.spice` | yes | nmos `VSS` (11), pmos `VDD` (9) | `biased` | pass |
| `loop_filter` | `pll_loop_filter.pex.spice` | yes | `rppd` bulk `vsubs` (substrate global, 0 V in the testbench) | `biased` | pass |
| `vco` | `pll_vco.pex.spice` | yes | nmos `GND_VCO` (21), pmos `VDD_VCO` (17), `rppd`/`rhigh` `GND_VCO` | `biased` | pass |
| `divider_chain` | `pll_divider_chain.pex.spice` | yes | nmos `VSS` (173), pmos `VDD_DIV` (120) | `biased` | pass |
| `lock_detector` | `pll_lock_detector.pex.spice` | **no** (`61a18fc1...` vs `54bea524...afc`) | nmos `VSS`, pmos `VDD`, `rhigh` `VSS` (but on the pre-#136 layout) | not run | **withheld** — resolved by #157: the `rerun-157/` re-extraction and `pex.lock_detector.json` (RECORD-004, `body_bias.status: biased`, zero unbiased devices) |

That table records the #152 audit. **#195 changed cp's row, and #683 moved
it again.** The current `pll_cp.gds` (`80a59b14…577f`) is the DR-010
Amendment 1 redraw, so the cp snapshot above
no longer matches it. That snapshot belongs to the postlayout-pex-pvt campaign
and describes the pre-#165 cp. The redraw's own bindings are taken from the
layout record's `pll_cp.extracted.spice`: nmos `VSS` (14), pmos `VDD` (12),
and pmos `XBUF_PSRC` (2). Those two are `MP1`/`MP2`, whose bulk is their source
by design (DR-010). The new `pex.cp.json` reports `body_bias.status:
biased` with zero unbiased devices. `XBUF_PSRC` is a driven internal node,
not an anonymous body net.

No snapshot had a body on an anonymous net, and every `unbiased_pmos_body_nets`
list is empty. **`lock_detector` is not cited**: its committed PEX netlist
and its postlayout-pex-pvt evidence describe the pre-#136 layout, and no
`klt pex` envelope exists for the current GDS. The full-PVT grid for the
#136 bodyfix DUT itself is no longer owed: it was re-run on the batch fleet
([RECORD-011](../sim/sg13cmos5l-lock-detector-window/records/RECORD-011-bodyfix-full-grid-batch.md),
which closed #139), with two disclosed gaps of its own — the 20x-window
`idd_outlock` probe was not run (row 11's 20x bound is still RECORD-004's
figure) and the ladder rows are PDK-confounded (the ran-on PDK revision is
inferred, not the pin). Re-extraction and the `klt pex` run are filed as
**#157**; the multi-corner part goes through `klt sim` corners / `monte_carlo`
(batch), not a local ngspice grid.

**Scope of the nominal PEX results.**

- `manifests/check_pex_coverage.py` verifies the integrity of the nominal
  evidence for all six blocks, including the charge pump's `VDUMP` tracking
  rows. Its negative tests exercise temporary copies in
  `manifests/test_check_pex_coverage.py`. **A PVT/spec pass requires
  separate evidence.** Here, `met` means
  that `klt pex` ran clean on a biased netlist. The requests declare no
  `limits`, so every `delta[].status` is `pass` regardless of the measured
  shift. The re-floorplanned VCO reaches 0.850 of its schematic frequency at
  this operating point (#759 target: greater than 0.78). Its 135-condition
  grid is a separate `klt sim` record, not part of this item
  (`sim/sg13cmos5l-vco-refloorplan/records/RECORD-004-ring-first-row-pvt-grid-complete.md`);
  the divider comparison is pending #735.
- **One nominal corner, one operating point per block** (`mos_tt`/`typ`,
  27 C, 3.3 V). The PVT grids of the postlayout-pex-pvt campaign remain
  ngspice run records; this item cites the envelopes only. Multi-corner
  re-runs belong on the batch fleet via `klt sim`; no grid was run here.
- **The schematic leg is flattened by a repo script**
  (`sim/sg13cmos5l-klt-pex-signoff/flatten-schematic.py`): `klt pex` needs
  a flat schematic DUT with the extracted cell's pin list, and has no flatten
  option (filed upstream as klayout-tools#2889). Device cards are verbatim; the
  schematic `sub!` global is mapped to `vsubs`.
- `klt pex` was invoked with `--pins` to demote the extractor's promoted
  internal nets (the `loop_filter` run deliberately keeps `NZ` as a pin so the
  step response can be measured).
- Extracted resistors/capacitors now parse in ngspice without
  `pex-to-ngspice.py` (the installed `klt` emits unit-suffixed `X` cards), so
  these envelopes need none of that script's transforms.

### Item 11 — structural power delivery (both partitions `met`)

- **DR-019** grades `met` on the well-tie report from
  `20261230-155727-357e023a-erc` and the divider LVS wrapper in
  the six-block record. The supply-spec and well-tie checks both report zero
  findings. The checker binds both reports and LVS to the divider GDS hash.
- **#519 restored `11.digital` for the sized divider.** From #515 the
  pair was withheld because its companion LVS
  used the schematic before the XD0 repair. The restored pair is on GDS
  revision `7a6e5b3e…0d28`, the record's own divider:
  - the `erc` part is the **well-tie probe report**
    `layout/sg13cmos5l-pll/reports/20261221-035700-49a4c45a-erc/erc.welltie-check.pll_divider_chain.json`
    (input hash `7a6e5b3e…`, `erc_status: "clean"`, `erc_finding_count: 0`,
    117 gates; klt 0.8.0 / KLayout 0.30.14, RECORD-010 section 9). Its spec
    (`layout/sg13cmos5l-pll/erc-welltie-check-spec.json`, unchanged since
    #103) declares both supplies (`VDD_DIV`, `VSS`) as `kind: "supply"`
    **and** the pfet-row n-well tie as a checked `ties[]` entry — the run
    reports `erc.missing_tie:["pfet_row_nwell_tap"]`, and both rails'
    `erc.net_connectivity`, **checked, zero findings**, one island each,
    nothing in `erc_coverage.skipped` (no degenerate tap) and the tie in
    neither assertion list (the well is drawn, 31/0). The #519 grade's
    `power_delivery` block carried `supply_nets` `VDD_DIV`, `VSS` and an
    empty `ties_checked_by_well_assertion`. The promotion cited this half because
    the grader renders `supply_spec_incomplete` for a spec with no
    `ties[]`. The *item-11 artifact* report
    (`erc.supply-spec.pll_divider_chain.json` in the same record, also
    clean, one island per rail) is the #103/#105 companion; its spec
    deliberately omits `ties[]` (recorded
    `erc_coverage.inapplicable: no_ties_declared` — the
    klayout-tools#2169 workaround that closed upstream 2026-09-20), and
    `check_erc_coverage.py` now gates it beside the probe (below).
  - the `lvs` part is the record's `lvs.divider_chain.json` (`/response`;
    `status: match`, 394/394 devices, 181/181 nets, the same envelope
    #519 cited for `4.digital`) **with both supplies carried by the reference**:
    `net_correspondence` pairs `VDD_DIV`→`VDD_DIV` and `VSS`→`VSS` (pin:
    true) — the full-custom (no-P&R) branch of item 11 on the sized
    schematic.
  - the ERC, LVS, DRC and PEX reports all identify GDS revision
    `7a6e5b3e…`; the ERC and LVS halves are a same-input pair by hash.
  - **One partition, one block, still gated.** `check_erc_coverage.py`'s
    `check_digital` holds the divider to the analog blocks' discipline:
    both ERC reads direct envelopes naming the divider GDS or its
    object-store target, hash-bound to it and to the record's LVS input,
    run without `--deck` at the pinned klt 0.8.0 with no carved devices,
    produced from the two committed specs at their committed hashes
    (supplies exactly `VDD_DIV`/`VSS`; the probe's tie on 31/0, on
    `VDD_DIV`, narrowed by `tap_requires`, no well selector), both rails
    and the drawn tie in `checked`, nothing skipped or unknown, the
    artifact's one accepted disclosure the `no_ties_declared` record, zero
    findings. When cited, `11.digital` must be that `[erc, lvs]` pair with
    both parts pinned to the divider GDS hash. Its grade follows the
    same met/unmet/`KNOWN_DEFECTS` contract as the analog row
    (`test_check_erc_coverage.py`, nine digital cases).
  - The substrate half is the standing disclosure it always was: this
    stream draws no p-well, so the nfet row's substrate tie is evidenced
    by the compose record (`compose.divider_chain.json` of
    `20261222-020503-1db2f293`: the pfet row's `nwell_tap` terminals ride
    `VDD_DIV` and the nfet row's `substrate_tap` terminals ride `VSS`, 30
    tap terminals and one island per rail in the record's own routing) and
    by the LVS `net_correspondence`, not by a computed `erc.missing_tie`.
  - Standing disclosures that travel with the evidence: the ERC reports'
    `status: "not_checked"` is the **antenna** half — `klt erc`'s
  antenna-ratio limit table is sky130-only today (upstream gap, not
  graded by item 11 per klayout-tools#1994). `erc.missing_tie` on the
  *artifact* report is disclosed not-computed (pre-#2234 form); the
  *probe* is the checked-tie evidence, exactly because #2169's fix was
  the canary's own filing.
- **`11.analog` is graded `met` from the `lock_detector` pair; CI checks
  that all five analog blocks are clean** (#147). The compound citation is
  `[erc, lvs]`:
  - the `erc` part is
    `layout/sg13cmos5l-pll/reports/20261225-163316-cc8284e2-erc/erc.supply-spec.pll_lock_detector.json`,
    a direct `klt erc` envelope run at the grading build
    (`0.6.0+ge6284fbe62e2`, KLayout 0.30.10) with `--deck sg13cmos5l`.
    The #683 and #356 records both carry #195's lock-detector report verbatim.
  - the `lvs` part is the item-4 envelope
    `reports/20261230-155727-357e023a/lvs.lock_detector.json` (`/response`,
    `status: match`). Its `net_correspondence` pairs `VDD`→`VDD` and
    `VSS`→`VSS` (pin: true).
  - Both parts are pinned to `pll_lock_detector.gds`
    `sha256:54bea524…afc`, which is the input hash in both envelopes.
    `lock_detector` is cited for the same reason as item 4: it is the
    block whose substrate split was the last LVS residual.
  - **One citation stands for five blocks**, so
    the item-10 check `manifests/check_erc_coverage.py` (with
    negative tests in `manifests/test_check_erc_coverage.py`) verifies
    **every** analog block on each push and PR. Each block must have its own
    ERC report (distinct input hash, `file` = `pll_<block>.gds`, or since
    #683 the `{path, scope}` object-store target klt 0.8.0 records for a
    deduplicated GDS, accepted only as that store object). That hash
    must equal both the adjacent GDS and the block's LVS input. The spec hash
    must equal the committed spec. The supplies must be exactly the DR-004
    rails, each a port of the block's `.subckt` in
    `design/sg13cmos5l/netlist/` and in the reference, and paired in LVS
    `net_correspondence`. Every supply and tie must be in
    `erc_coverage.checked`, with nothing `skipped` or `unknown`. A drawn-NWell
    tie must never be reported as an assertion, and the substrate tie must
    be. The run form is checked from `provenance`: the four MOS blocks must
    report `deck.name: sg13cmos5l` at the pinned deck `content_hash` (cp at
    its own `BLOCK_BUILD` pin: klt 0.8.0 and that release's bundled deck,
    since #683), and `vco` (rppd, rhigh) and `lock_detector` (rhigh) must list those
    resistor bodies as carved out in `provenance.devices`, so no resistor
    body can bridge a split supply island. `loop_filter` must report
    `deck: null`, and no `gates[].net` may contain a declared supply (its
    one uncarved rppd "gate" is `NZ,VCTRL`, which must not touch `VSS`).
    Its no-ties disclosure is re-checked against the GDS layer set, and a
    malformed or truncated stream fails the gate rather than reading as
    "layer absent". Findings must be zero. Because the committed tier report says `met`,
    all five must be clean. An `unmet` state would have to list each
    defective block's follow-up issue in the script's `KNOWN_DEFECTS`.

  These are the five analog results from the #683 record
  [`20261222-021928-82b2290c-erc`](../layout/sg13cmos5l-pll/reports/20261222-021928-82b2290c-erc/record.md),
  which superseded #195's `20261010-014035-a4ca1b8` and
  `20261008-230856-cd95c87`. #356 re-ran ERC on the redrawn VCO and
  carried the other four reports forward.

  | Block | `erc_status` | Findings | Input hash (`pll_<block>.gds` = LVS input) | Supplies checked (1 island each) | Ties checked | Asserted (well_boxes) | Inapplicable |
  | --- | --- | --- | --- | --- | --- | --- | --- |
  | `pfd` | clean | 0 | `30588e30…16a7` | `VDD`, `VSS` | `nwell_tap`, `substrate_tap` | `substrate_tap` | — |
  | `cp` | clean | 0 | `80a59b14…577f` | `VDD`, `VSS` (+ `XBUF.PSRC`, 1 island) | `nwell_tap` (6 VDD wells), `psrc_nwell_tap` (the PSRC well), `substrate_tap` (7 boxes) | all three | — |
  | `loop_filter` | clean | 0 | `8a3c9e3e…bce3` | `VSS` | none | — | `erc.missing_tie` (`ties_disclosed_unexpressible`: no Activ/NWell/MOS drawn) |
  | `vco` | clean | 0 | `21d0d72a…18f7` | `VDD_VCO`, `GND_VCO` | `nwell_tap`, `substrate_tap` | `substrate_tap` | — |
  | `lock_detector` (**cited**) | clean | 0 | `54bea524…2afc` | `VDD`, `VSS` | `nwell_tap`, `substrate_tap` | `substrate_tap` | — |

  Standing limits that travel with this row (not softened):
  - **Antenna not checked.** Every report has `status: "not_checked"`,
    because klt's antenna table covers sky130 only (klayout-tools#1994).
    Item 11 grades the connectivity findings only.
  - **The substrate tie is a `well_boxes` assertion**, one box per nfet
    group. These streams draw no p-well or substrate polygon. That is weaker
    evidence than a drawn well, and the verdict of record says so in
    `power_delivery.ties_checked_by_well_assertion`. The drawn-NWell
    `nwell_tap` is the physically checked half.
  - **cp's NWell selection is an assertion too (#195).** The DR-010 PMOS
    pair's source-tied well (`XBUF.PSRC`) shares the NWell layer with six
    `VDD` wells since the #683 redraw (five before it), and no layer marks
    the difference. cp's spec therefore
    picks the two classes with complementary literal boxes, so both NWell
    ties appear under `checked_by_well_assertion` (the wells and taps are
    still drawn). This needs the box selectors of klayout-tools#2540, which
    postdate the grading build. #195 produced cp's ERC report with
    `klt 0.6.0+g1eb3e4bfd0f5` for that reason; **since #683 it is produced by
    the then-pinned `klt 0.8.0`**, which carries the selectors (pinned per
    block with its bundled deck hash in `check_erc_coverage.py`'s
    `BLOCK_BUILD`), never by `e6284fbe62e2`. The boxes moved with the redraw
    (the PSRC pair is now `cp_pfet_w9_l0p5`), and the #683 record keeps three
    negative runs, one of them the #195 spec on the redrawn GDS (its boxes
    select no well). The grader reads only the cited
    `lock_detector` pair, so the tier report is unaffected. The grading
    build's own run on the old two-tie spec is committed as a negative run:
    one `erc.missing_tie` on the PSRC well. Well-to-well spacing was not
    checked by the curated deck at the grading build (klayout-tools#3012 —
    closed 2026-10-16 via PR #3570, present at this repo's
    `klayout-tools==0.8.0` pin of that date, where the deck now also checks the
    different-net `NW.b1` itself as net-aware `nwell.space.2`,
    klayout-tools#3572). A caller-side
    probe measures it at 7.36 um against `NW.b1` = 1.80 um.
  - **`loop_filter` has no tie to check, and says so.** It is passive (one
    rppd, two MoM caps), with no Activ, no NWell and no MOS. CI accepts its
    disclosure only after re-reading the GDS. It is not presented as checked
    coverage, and it is not the cited block. klt also cannot run
    `loop_filter` in the MOS blocks' form, because it exits 1 on a cell with
    no transistor gate (filed as klayout-tools#2896). Its report uses the
    no-`active_layer`, no-`--deck` form, in which the rppd body becomes a
    fake "gate" (see the record).
  - **The #683 LVS halves were the `20261222-020503-1db2f293` envelopes** (klt
    0.8.0, KLayout 0.30.12; before #683, #519's `20261221-034901-49a4c45a`
    at KLayout 0.30.14 and #195's `20261010-012952-a4ca1b8` at klt
    0.6.0+gdaf06a51afaf), bound to the ERC runs by input hash: the four
    unchanged analog GDS are byte-identical across those records, so the
    #195 ERC reads stay the same-input evidence for them, and cp's is the
    #683 re-run on the redrawn GDS.

### Every `unmet` row, in one line each (full `reason`s in the report)

| Item | `reason` | The claim-compatible state behind it |
| --- | --- | --- |
| 5 (both rows) | `no_evidence` | No **ratified** spec table yet (prerequisite: draft + ratify through `spec/` per the two-key mechanism), so no corner campaign is gradeable "vs a ratified spec"; partial pre-layout PVT evidence exists as ngspice records, not `klt sim` envelopes. |
| 6 (analog) | `undersized_sample` | A real Monte Carlo campaign is cited (1500 samples, #178) and `klt yield`'s own sample-size verdict is `insufficient`, which the grader treats as disqualifying. See "Item 6" below. |
| 6 (digital) | `no_evidence` | Deliberate. `divider_chain` has **no statistical spec row**, and nothing here fabricates one; see "Item 6" below for why the `not_applicable` outcome is not claimed either. |
| 8 (both rows) | `no_evidence` | `characterization/SUMMARY.md` now exists (generated and CI-checked, #171), but it is **deliberately not cited**. See "Item 8 decision (#171)" below. |

## Item 6 — statistical claims: `6.analog` cited and `unmet`, `6.digital` uncited (#178)

| Row | Cites | Grade |
| --- | --- | --- |
| `6.analog` | [`sim/sg13cmos5l-cp-icp-trim-mc/reports/yield.mc.json`](../sim/sg13cmos5l-cp-icp-trim-mc/reports/yield.mc.json), pinned to the campaign report `sim.mc.json` it was computed from (`dc958111…11e8c`) | `unmet`, `undersized_sample` |
| `6.digital` | nothing | `unmet`, `no_evidence` |

**The analog row is cited even though it does not grade `met`, on purpose.**
`klt signoff` reads the campaign's own self-report as a grading input: a
cited `klt yield` envelope whose `sample_size.verdict` is `insufficient`
renders `unmet` with `reason: "undersized_sample"` (klayout-tools#2467). The
campaign behind it is real — 1500 samples (5 mismatch-enabled MOS sections ×
{-40, 27, 125} C × N = 100), seed 178, a deterministic negative control
whose every sigma is exactly 0, combined with (not instead of) the process
corners, run on the batch fleet on the PDK pin's model bytes. What it does
not have is resolution: N = 1500 pins the yield to ±2.47 pp at 95 %
confidence and `klt yield`'s default target is ±1 pp, which needs 8907
samples.

So the honest state of this row is "somebody ran a campaign and it is too
small", not "nobody ever checked" — and those are exactly the two states the
`reason` enum exists to keep apart. Citing it is the opposite of the
turn-a-row-green move this file is written to prevent: the citation *lowers*
nothing and claims nothing, it just stops item 6 reading `no_evidence` when
evidence exists. The numbers, the per-corner breakdown and the limitations
are in
[`RECORD-002`](../sim/sg13cmos5l-cp-icp-trim-mc/records/RECORD-002-cp-mismatch-mc-yield.md).

**The evidence behind that campaign has moved; the committed citation has
not.** [`RECORD-014`](../sim/sg13cmos5l-closed-loop-lock/records/RECORD-014-cp-mismatch-phase-error-gain.md)
re-measured, on the committed DR-010 `cp`, the gain the `±3.5 %` value was
derived from: -0.0394 to -0.0484 pp/pp — about 30x smaller and of the
opposite sign — with a linear-through-origin fit rejected.
[`DR-013`](../spec/decision-records/DR-013-cp-mismatch-limit.md) (proposed)
therefore **retires** the `±3.5 %` screening limit outright: it proposes no
replacement bound and no `target_yield`. [`RECORD-003`](../sim/sg13cmos5l-cp-icp-trim-mc/records/RECORD-003-regrade-proposed-limit.md)
re-grades the *same 1500 draws* against DR-013's `±11.92 %`
**evidence-coverage** bound — explicitly not a spec limit and not a
pass/fail threshold — and finds 99.60 % inside it (95 % CI [99.13 %,
99.85 %]), Cpk 0.9973, with `klt yield`'s sample-size verdict turning
`sufficient` (`required_n` drops from 8907 to 154). None of that re-grades
this row: the manifest still cites `yield.mc.json`, which still self-reports
`insufficient` at its own default `±1 pp` target, so the row still reads
`unmet` / `undersized_sample`.

**What a `met` here would still need**: a ruling, not more samples. The
screening limit this row was graded against is retired (`DR-013`, proposed)
and nothing has replaced it, and `spec/target-spec.md` still proposes no
`cp` mismatch number at all. What decides the row is **R-12**: whether a
`cp` mismatch limit must exist for T1 in the first place, which row would
own it, and what evidence it would require. Since `RECORD-003`, campaign
size is no longer the blocker — at DR-013's evidence-coverage bound the
existing 1500 draws are already `sufficient` (`required_n` 154) — so
ratifying, or explicitly declining, a limit is what stands between this row
and a `met`. The campaign itself still lacks a negative control, and the
proposal deck the gain was measured on does not acquire at 125 C; both are
tracked in #389.

**The digital row is uncited, and is not claimed `not_applicable` either.**
`divider_chain` has no statistical spec row. `spec/target-spec.md` carries
exactly one `Partition: Digital` row — row 3, multiplication ratio — and its
`Kind` is `Det`: an integer-N divide ratio is functional and corner-bounded,
not distributional. Rows 8 (period jitter), 9 (integrated RMS jitter /
phase noise) and 10 (reference spur) are statistical and Analog. Row 16
is also Analog. Its delay floors are deterministic, and its statistical
offset margin needs paired detector and loop measurements on each mismatch
draw (DR-015, target-spec R-2). The grader does offer a recorded
`not_applicable` outcome for exactly that situation — but only for a
**ratified** spec, and `spec/target-spec.md` is `Status: DRAFT`, awaiting the
two-key ratification under `ratification/`. Claiming the outcome against a
draft would be the waiver this file refuses to write, so the row stays
`no_evidence` and this paragraph is the statement that the digital partition
has no statistical row.

## Item 9 — testbenches shipped

Both rows are `met`. They cite one envelope,
[`item-9.envelope.json`](inventories/item-9.envelope.json), produced by
`klt signoff --attest 9` from [`item-9.json`](inventories/item-9.json) and
pinned to the inventory's SHA-256. CI re-attests it.

The inventory lists the 38 entry points over the 26 benches with `records/`,
including the replay generators for #231 and #320 with their rerun records,
and the #237 offline replay of the SG13G2 VCO fleet run.
Each `documented_argv` runs the command from the
[bench index](../sim/README.md#cold-start) under Bash. The pins are
CMOS5L `f7bca32694fe3d58be0cc7d9df4b9f5db7161a14`, SG13G2
`5cccb161f7492697cfa52eb14dc03beb00bdca9e` and `klt 0.10.15`.

The #237 entry binds [RECORD-002](../sim/sg13g2-vco-kvco-table/records/RECORD-002-kvco-band-code-table-rerun.md),
its [input recovery addendum](../sim/sg13g2-vco-kvco-table/records/ADDENDUM-002-worker-inputs.md),
the input hash ledger and both historical result CSVs. It also binds the
same-image hash probe's report and output, the archived probe and grid
requests and reports, and each unit's metadata, worker-expanded deck and
raw stdout (one probe unit and 60 grid units). The frozen netlist, deck
generator and template, PDK staging helper and its imported module are
hashed alongside the [replay instructions](../sim/sg13g2-vco-kvco-table/testbench/REPLAY-002.md)
for preparing the external PDK checkout and rebuilt OSDIs.

**Coverage gate.** [`check_testbench_coverage.py`](check_testbench_coverage.py)
requires a valid association for each of the 37 grandfathered originals and
rejects unknown pins, duplicate entry-point paths, missing replay sources
and inventory drift. It
rejects a citation or met grade for item 9 while any original is unresolved
or any replacement is listed as withheld (none is today). The
per-row evidence audit is in
[`sim/provenance-migration.md`](../sim/provenance-migration.md#integration-audit-218-2026-12-30).

Attestation and CI parse the documented Bash commands and entry points
offline. They do not execute the replay or a simulation. The envelope hashes
the listed entry points and linked replay sources. The audit records
historical input evidence and result scope independently of the cold-start
pins, including the runs that did not reproduce or covered part of a grid.

After changing the bench index, a pin, an entry point or a linked source:

```bash
python3 -B manifests/check_testbench_coverage.py --write-inventory
klt signoff --attest 9 --inventory manifests/inventories/item-9.json \
  -o manifests/inventories/item-9.envelope.json
```

Then update both item-9 `content_hash` pins in the manifest to the
inventory's SHA-256 and regenerate the tier report.

## Item 10 — repo hygiene: both rows `met`, from a `klt signoff --attest 10` envelope (#266)

| Row | Cites | Pinned to |
| --- | --- | --- |
| `10.analog` | [`inventories/item-10.envelope.json`](inventories/item-10.envelope.json) | inventory [`inventories/item-10.json`](inventories/item-10.json) `a3a3f1db…f71f` |
| `10.digital` | the same envelope | the same inventory hash |

Both partitions cite the one envelope, as the manifest requires for a
mixed-signal block. The envelope is tool-produced (`klt signoff --attest 10
--inventory manifests/inventories/item-10.json -o …`); nothing in it is
hand-written, and nothing is borrowed from another item's evidence.

**What the attestation checks.** Each of the hygiene files exists and is
hashed: `README.md`, `LICENSE`, `spec/target-spec.md`, the three workflows
`.github/workflows/{signoff,layout-tests,netlist}.yml`,
the xschem pin
`.github/scripts/install-xschem` (#495) — the fleet-pinned build (#490) that
`netlist.yml`'s regeneration gate installs from; attesting its bytes is what
keeps that gate's "same version as the committed netlists" claim checkable —
and the gate runner `scripts/run_gates.py` itself (#507): since #503 the
`records` job runs one line, this runner, and the runner's `TAIL` is the one
gate list no inventory's `checks` cover, so hashing its bytes restores the
byte-binding the `osdi-arch` self-test had when it was a `signoff.yml` line —
deleting or editing a `TAIL` entry now changes the hash and fails the
re-attest.
Twenty-seven audit commands then each run, without a shell, from the repo root
and must exit 0: the records checker and its unit tests, the summary
generator's unit tests and `--check`, the six `manifests/check_*` gates with
their unit tests, the `manifests/check_netlist_stamp.py` and
`design/check_pfd_reset_parity.py` unit tests plus the parity check itself,
the three `sim/sg13cmos5l-closed-loop-lock/testbench/` metric-extraction
self-tests (`test_cpdiag_metrics.py`, `test_mismatch_gain_metrics.py`,
`test_collect_125c_acquisition.py`), the
`sim/sg13cmos5l-pfd-input-threshold/testbench/test_threshold_grid.py`
threshold-grid self-test, the
`sim/sg13cmos5l-postlayout-pex-pvt/extraction/` PEX-run guard self-test,
the `sim/tools/test_stage_pinned_pdk.py` pinned-PDK staging self-test
(#544 — the shared `sim/tools/stage_pinned_pdk.py` module the four
SG13CMOS5L deck-list generators stage their model/OSDI closures through),
and the `sim/sg13cmos5l-vco-period-jitter/testbench/test_extract.py`
self-test (#588 — the offline suite for the #518 campaign's `extract.py`
reducer and `gen_campaign.py` generator, landed with #553), and the
`design/test_netlist_export_klt.py` self-test (#685 — the `--klt` export mode
of `design/lib/netlist-export.sh`, on stub tools: it never runs `xschem`, it
writes the default path's bytes, and `--check` holds across modes).
These are the repo's offline gate set, written once in the
inventory (#503, the one-source ruling): `signoff.yml`'s `records` job runs
exactly this list through `scripts/run_gates.py` — the same list the local
`pnpm test` / `check:ci` run — and this attest re-executes every entry. In
CI, `klt signoff --attest 10 --inventory … --check …` re-attests and diffs
against the committed envelope, so an edited or missing hygiene file, or a
failing gate, fails the `grade` job.

**The list is written once (#503).** It used to exist twice: this inventory
and hand-written `python3 …` steps in `signoff.yml`, with
`scripts/check_signoff_inventory_parity.py` comparing the two — added after
three gates ran in CI that no inventory attested (#395), because the
workflow could drift from the list silently. The one-source ruling
(2am#7561, "when a repository wants the same checks to run locally and in
CI, the commands are written once, in a script in the repository, and the
workflow calls that script") replaced the pair: `signoff.yml` now calls
`scripts/run_gates.py`, which derives its gate list from this `checks`
list, and the parity checker and its test were deleted — there is one list
and nothing left to compare. A gate added to the inventory runs in CI (the
`records` job), locally (`pnpm test` / `check:ci`) and in this re-attest
automatically.

**What it does not check.**

- It does not run the CI workflows, simulations, DRC/LVS or the netlist
  regeneration (`netlist.yml`, `layout-tests.yml`); those need xschem, a
  simulator or network, and CI runs them itself. The workflows are attested
  as present and unchanged, not as green.
- It does not run `check_records.py --base` (append-only enforcement), which
  needs a PR base ref; `signoff.yml` still runs it on pull requests as a
  plain CI-only step — the one gate the workflow runs that the inventory
  omits, by declared scope (its `description` says so).
- It does not inventory the three gates `scripts/run_gates.py` mirrors in its
  `TAIL` (the netlist-stamp check, this runner's own unit test, and the
  bash OSDI self-test): they stay out of the `checks` list because CI reaches
  them only indirectly or they are not python3. Each is mirrored, with its
  reason, in the runner's `TAIL` (#393) — and the runner's own bytes are
  hashed in `hygiene` (#507), so that mirroring cannot drift silently: a
  `TAIL` edit changes the hash and fails the re-attest.
- It does not judge the content of the README or the spec. The README's spec
  table cites `spec/target-spec.md`, whose status is still **DRAFT**. Item 10
  asks for "its spec table", not a ratified one; ratification is item 5's
  precondition (#148), and `spec/` is unchanged here.
- The manifest pin binds the inventory file only. A change to an inventoried
  file leaves the pin fresh and is caught by the `--check` step, not by the
  manifest grade.

## Item 8 decision (#171): characterization summary exists, item stays `unmet`

[`characterization/SUMMARY.md`](../characterization/SUMMARY.md) aggregates the
committed `sim/` evidence (source map and sha256 pins in
[`characterization/sources.json`](../characterization/sources.json); CI
regenerates it, byte-compares it, and re-checks every source hash and every
min/max, with no simulation). It is not cited from the manifest.

**Grader-contract check.** Re-read against the pin in
`.github/workflows/signoff.yml` (at the time, `e6284fbe62e2`, `klt
0.6.0+ge6284fbe62e2`; `docs/cli/signoff.md`, "Generic evidence"; not
re-read at the #266 bump to `44cc42323184`, and item 8 is still uncited), item 8 accepts a `generic` evidence
envelope and nothing else (kind-restricted since klayout-tools#2044):
`schema_version: 1`, `kind: "generic"`, `status: "pass"|"fail"` (caller-asserted,
never re-derived), optional `summary`, `source`, `provenance`. Only
`provenance.input.content_hash` can pin freshness; a manifest `content_hash` pin
on a generic envelope without it renders `unmet`/`unverifiable_provenance`.
The envelope has no `partial` status.

**Decision.** Emitting `status: "pass"` would assert that the block is
characterized, which the summary itself says it is not; emitting `fail` would
only swap one `unmet` reason for another. So no envelope is committed and the
tier report and manifest are unchanged (item 8 stays `unmet`/`no_evidence`).

**Remaining requirement to grade item 8 `met`.** All of the following, then a
hand-written `generic` envelope generated from the summary (with
`provenance.input.content_hash` over `SUMMARY.md`), cited with a pinned
`content_hash`, and the tier report regenerated with the pinned klt (never by
hand):

- a ratified spec table: the spec is drafted in `spec/target-spec.md`
  (Status: DRAFT) and awaits the two-key ratification under `ratification/`
  (no tracking issue filed), so the summary can be read against a spec;
- full PVT coverage on the current DUT, including the `lock_detector` PEX
  re-extraction (#157);
- divider speed evidence on the current design (no tracking issue filed; the
  #168 follow-on retained edge counts but they are not selected into the
  summary);
- the charge-pump PVT evidence for the DR-010 dump buffer — the systematic
  grids now exist
  ([`RECORD-008`](../sim/sg13cmos5l-cp-icp-trim/records/RECORD-008-issue517-tracking-dumpbuf-pvt-pinned.md),
  issue #517: 15 PVT corners, both supply endpoints, buffer loading and
  buffer loop gain, on the pinned model closure; the 80 uA idle offset fails
  its 100 mV bound at `mos_ss`/125 C and `mos_sf`/125 C, re-sizing tracked in
  #671) — but the buffer's Monte Carlo offset, low `Icp*Tref`, post-layout
  tracking and row 7 across PVT are still owed (#672; the up/dn mismatch
  Monte Carlo exists, see "Item 6"), the real-cp loop PM re-check
  across the fast/slow grid (#203), and a closed loop that acquires across
  all of PVT (the real-divider loop now locks at 16 of 17 PVT corners —
  [`RECORD-002`](../sim/sg13cmos5l-closed-loop-real-divider/records/RECORD-002-divider-compatible-operating-point-nominal.md)
  and
  [`RECORD-003`](../sim/sg13cmos5l-closed-loop-real-divider/records/RECORD-003-closed-loop-pvt-divider-compatible-point.md),
  band `00` / `f_ref` = 9.375 MHz / 600 MHz, issues #401 and #516 — but
  `mos_ss`/125 C does not lock, failing in the divider; no spec row is
  ratified from either record).

## The tool that grades

The grade is meaningful only tied to the build that produced it — the
committed `build` block of [`sg13g2-pll.tier-report.json`](sg13g2-pll.tier-report.json):

```
klt 0.10.15  (klayout-tools==0.10.15 from PyPI, tag v0.10.15 = 1b91a1d15f44,
dirty: false, grading_ruleset_id: sha256:cbefc130…), KLayout 0.30.14
```

The first published release with both `klt signoff --attest ... --records` and
`--resolve` (#756). Item 10 stays in the classic envelope format; see
[`../docs/envelope-merge-exposure.md`](../docs/envelope-merge-exposure.md) (#550).

**Rows at the 0.8.0 to 0.10.15 bump**, by item and partition. "Pin only" is
0.10.15 grading the 0.8.0-era evidence; "now" is the committed report.

| Item | Partition | 0.8.0 base | Pin only | Now |
| --- | --- | --- | --- | --- |
| 1 | analog, digital | met | unmet `provenance_narrower_than_attested` | met |
| 2 | analog | met | unmet `layout_stream_mismatch` | met |
| 2 | digital | met | met | met |
| 3 | analog, digital | met | met | met |
| 4 | analog | met | met | met |
| 4 | digital | unmet `no_evidence` | same | same |
| 5 | analog, digital | unmet `no_evidence` | same | same |
| 6 | analog | unmet `undersized_sample` | same | same |
| 6 | digital | unmet `no_evidence` | same | same |
| 7 | analog | met | met | met |
| 7 | digital | unmet `no_evidence` | same | same |
| 8 | analog, digital | unmet `no_evidence` | same | same |
| 9 | analog, digital | unmet `no_evidence` | same | same |
| 10 | analog, digital | met | met | met |
| 11 | analog | met | met | met |
| 11 | digital | unmet `no_evidence` | same | same |

- **Item 1:** the envelope bound only the inventory file
  (`provenance.input.path`); klt 0.9.0 requires every attested member in
  `provenance.input.paths` (klayout-tools#4764). Regenerated: 94/94 checks, all
  70 sources and 12 netlists bound.
- **Item 2 analog:** `2.analog` attests the lock detector stream, but the
  single `3` citation ran DRC on the divider. That was a citation defect, not
  the divider staleness #735 tracks. `3.analog` now runs on the lock detector
  (clean).

The total stays 11 of 22, `tier: null`; T2-T4 stay `tier_not_supported`. The
report gains `unmet_reason_counts`, and the checklist text and
`source_doc_content_hash` changed upstream.

The previous pins' history: `b15edf5e3a2e` (klt 0.5.0) had no `pointer`
support, so it could not grade the item-4 citations; the PyPI `0.5.0`
release (10-item doc, no item-11 ruleset) still cannot re-grade this file.

**Checklist diff between the earlier pins** (`b15edf5e3a2e` to `e6284fbe62e2`; superseded by the #266 bump above, kept for history): the
tier doc `docs/design-evidence-tiers.md` changed (ruleset id
`1a01464d…` to `9f99f04d…`, doc hash changed) but the denominator stays
22 (11 items x 2 partitions), and comparing the committed 0.5.0 report with
the fresh 0.6.0 grade row by row (id, partition, status, reason, title) the
only changes are `4.analog` and `4.digital` going `unmet/no_evidence` to
`met`. Items 3 and 11.digital remain `met`; `klayout` stays pinned at
`0.30.10`. The tier-doc additions are partition-boundary reporting and
extra ERC tie reasons, which do not affect these rows.

Install the grader from the pinned PyPI release (a release build reports a
bare `klt 0.10.15`; a `git+https://…@<commit>` build reports a dev version that
does not satisfy `==0.10.15`, klayout-tools#2823):

```bash
python3 -m venv /tmp/klt-venv
# klayout pinned to the version klayout-tools 0.10.15 was tested against
/tmp/klt-venv/bin/pip install -q "klayout==0.30.14" "klayout-tools==0.10.15"
/tmp/klt-venv/bin/klt --version   # klt 0.10.15
```

and the committed report is reproduced with the grade re-run from the
repo root (the manifest's evidence paths resolve against the invoking
process's working directory — no manifest-relative anchoring):

```bash
/tmp/klt-venv/bin/klt signoff --manifest manifests/sg13g2-pll.json --format json \
  | diff - manifests/sg13g2-pll.tier-report.json
/tmp/klt-venv/bin/klt signoff --attest 10 --inventory manifests/inventories/item-10.json \
  --check manifests/inventories/item-10.envelope.json   # exit 0 = still attests
/tmp/klt-venv/bin/klt signoff --attest 1 --inventory manifests/inventories/item-1.json \
  --check manifests/inventories/item-1.envelope.json    # exit 0 = still attests
/tmp/klt-venv/bin/klt signoff --attest 9 --inventory manifests/inventories/item-9.json \
  --check manifests/inventories/item-9.envelope.json    # exit 0 = still attests
```

Regenerate the item-1 envelope likewise (`--attest 1`, `-o …/item-1.envelope.json`) after a design change. Regenerate the item-10 envelope with the same command plus
`-o manifests/inventories/item-10.envelope.json` whenever an inventoried
file (the hygiene files, including `signoff.yml` and, since #507,
`scripts/run_gates.py` itself) or the inventory changes,
then regenerate the tier report. The hygiene files are hashed into the
envelope, so editing one without re-attesting fails CI.

## CI — the gate that keeps this honest

In the [signoff workflow](../.github/workflows/signoff.yml), the `records`
job runs the `checks` list from the [item-10 inventory](inventories/item-10.json)
through [`scripts/run_gates.py`](../scripts/run_gates.py). The runner prints
each gate's inventory name as it starts. The item sections above explain what
the coverage gates verify. On pull requests, a separate step compares records
with the PR base to enforce the append-only rule.

The `grade` job installs the pinned grader, reruns the command-backed DRC
citation and checks each file-backed envelope against its pinned `content_hash`.
It re-attests items 10, 1 and 9, running every inventoried gate again for item 10,
and byte-compares the fresh tier report with the committed one.

- **Exit 0 or 3 from `klt signoff`** = graded (3: this block has unmet
  items — expected); **1 or 2** = the grade itself errored → CI fails.
- **Any byte drift** between the fresh and committed
  report → CI fails, naming the drifted rows. Drift means one of: an
  evidence artifact changed without re-grading (`stale_evidence`), a
  report flipped met/unmet, an evidence file moved or was deleted, or the
  grader's ruleset changed — all of them are exactly the "rot" this
  machinery exists to catch. The report is refreshed by regenerating and
  recommitting it, never by hand-editing.

- **Spec citation gate (`manifests/check_spec_citations.py`).** The gate
  (negative tests in `manifests/test_check_spec_citations.py`)
  checks that every bench, record, `R-n` ruling and `DR-NNN` decision record
  cited in `spec/target-spec.md`'s Row table exists, and that Status is M/P/N/O
  with M rows citing a record and O rows carrying a gate or ruling. Structure
  and resolution only: it never reads bounds or compares Status to measured
  compliance. When `docs/ROADMAP.md` quotes the spec's accounting figures ("The
  spec has N rows: ..."), the gate also cross-checks that sentence's total and
  per-status counts against the Row table; a missing ROADMAP file or a missing
  sentence is a pass.

## Evidence storage decision (#416)

Operator ruling, 2026-11-23 (`rjwalters`, attended `/fleet:decide`, round
`20261121-r19`, `r19-q260`): this repo's raw simulation and layout evidence
stays **committed in git and deduplicated locally by
`layout/bin/record_store.py`**, rather than shipped to the fleet artifact
broker. The inert artifact-store writer and manifest checker added by #278
(`scripts/store_evidence.py`, `scripts/check_artifact_manifests.py`, their
test, the `artifact-manifests.yml` workflow, and the `.stage/` ignore) are
removed. Scope: this repo only; it is not a fleet-wide ruling against the
artifact broker. Reversible: the #278 code remains in git history. If repo
growth becomes the concern, pair this with a CI large-file/size report.
