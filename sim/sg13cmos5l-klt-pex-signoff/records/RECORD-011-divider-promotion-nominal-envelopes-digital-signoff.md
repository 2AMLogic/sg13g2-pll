# RECORD-011: the #519 promotion -- sized divider leg, six nominal PEX envelopes and the restored digital sign-off rows

- **Slug**: `sg13cmos5l-klt-pex-signoff`
- **Issue**: #519. RECORD-010 left the 640 MHz gate met on the second
  candidate's record (`20261221-034901-49a4c45a`, 8 of 8 on its own full
  extraction) and the promotion undone. This record performs RECORD-005
  section 8's promotion on that record: the sized, flattened divider leg
  moves to `dut/`, the six canonical nominal `klt pex` envelopes are bound
  to the record, the manifest's citations move to it, the divider entry
  leaves `STALE_PENDING`, and `4.digital`, `7.digital` and `11.digital`
  grade `met` again.
- **Status of #519**: **all three remaining acceptance criteria delivered.**
  The matched comparison is 8 of 8 (RECORD-010 section 10), the manifest's
  `4.analog` citation, the gated leg and the six canonical envelopes describe
  the sized design, and the three digital rows are restored on fresh,
  same-input evidence. `check_pex_coverage.py` passes with no
  stale-pending entry; `scripts/run_gates.py` passes in full.

## 1. What this record delivers

| Item | Where |
| --- | --- |
| Sized, flattened divider leg (26 XD0 cards differ from the unsized leg: 24 at the 1.25x widths, 2 at the DR-016 repair's `P0` nets) | `dut/pll_divider_chain.schematic.sp`, `leg-provenance.json` |
| Six canonical nominal PEX envelopes on record `20261221-034901-49a4c45a` | `reports/pex.{pfd,cp,loop_filter,vco,divider_chain,lock_detector}.json` |
| Retained parasitic netlist of the canonical divider run | `reports/refresh519/promotion-20261221-034901-49a4c45a/` |
| Manifest citations on the record; digital rows restored | `manifests/sg13g2-pll.json`, `manifests/sg13g2-pll.tier-report.json` |
| `STALE_PENDING` retired; DRC gate's `4.digital` citation check restored; ERC gate checks the divider's same-input pair | `manifests/_common.py`, `manifests/check_drc_coverage.py`, `manifests/check_erc_coverage.py` and their tests |

## 2. The leg

`flatten-schematic.py` (unchanged, `sha256:1dbb3810…7155`) re-flattens
`design/sg13cmos5l/netlist/divider_chain.spice`
(`sha256:8a5c4401a295bf7d8c9084dd6a9cf3ff0230147a613ae511aca4e7d4c088a03a`)
into `dut/pll_divider_chain.schematic.sp`
(`sha256:6a0c19a27f4ae3b2941f662667978d4ec6a19cd3afe27599dc06ff33b0734caf`).
The nominal leg is byte-identical to the flattened leg RECORD-010 archived
beside its second candidate's envelope
(`reports/refresh519/candidate-20261221-034901-49a4c45a/`). The 640 MHz
comparison staged the hierarchical export from
`../sg13cmos5l-divider-max-frequency/netlist-snapshots/divider_chain_swallow_sized.spice`,
whose bytes match both the design export and
`compare640-r11/schematic/decks/divider_chain.spice` (`sha256:8a5c4401…03a`).
Both schematic inputs therefore come from the same sized export.

Against the previous gated leg
(`sha256:b3aa65b2…c267`, the unsized chain) 26 device cards differ, all in
XD0: `XDFFQ` and `XDFFM` six each, `XN2` four, `XN3` four, `XI1`/`XI2`/`XNOR`
two each. Twenty-four carry the 1.25x widths (DR-017's six, DR-018's
eighteen); the other two are `XN2`'s `MP1`/`MN1`, whose gate nets are the
DR-016 repair's `P0` rather than `mod0`. 394 device cards, as before.
`leg-provenance.json` carries the new `source_sha256` and `leg_sha256`; its
`flattener_sha256` is unchanged.

## 3. The six canonical envelopes

All six are bound to the blocks of record `20261221-034901-49a4c45a`
(`layout.path` is the `record_store.py` object each GDS symlink resolves to,
the spelling `check_pex_coverage.gds_citations` accepts since #646) and were
produced by `run-klt-pex.sh`'s exact command with the committed requests
unmodified: klt 0.8.0, KLayout 0.30.12, ngspice-47, deck `sg13cmos5l`
(`sha256:5a43b8eb…1738f`), `--backend local`, one corner (`mos_tt`, 27 C,
3.3 V). Every envelope: `status: pass`, nothing failed or errored,
`body_bias: biased` with zero unbiased devices, `pin_order_mismatch` /
`pin_count_mismatch` / `flat_dut_mismatch` / `model_mismatch` null
(`lock_detector`'s benign `count_only` excepted, as RECORD-004),
`corner_count: 1`, `reference_netlist` and every `schematic_netlist` the
committed `dut/` leg.

**Five reused from #652.** The issue allows reusing the archived #652
envelopes where GDS, source, schematic leg, deck/tool and request identities
still match. For `pfd`, `cp`, `loop_filter`, `vco` and `lock_detector` they
do, and this record verified each rather than assuming it: the five GDS in
`20261221-034901-49a4c45a` are byte-identical to `20261220-151915-125f9674`
and to the authoritative `20261010-012952-a4ca1b8` (same sha256-named
objects); `leg-provenance.json`'s `source_sha256` and `leg_sha256` for the
five still match a fresh hash and a fresh re-flatten; the five requests, the
five legs, `run-klt-pex.sh` and `flatten-schematic.py` are unchanged since
#652 (`git diff aadd306e..HEAD` on those paths names only
`divider_chain.spice`). The five files are copied verbatim from
`reports/refresh519/successor-20261220-151915-125f9674/` and their sha256
equal that archive's `provenance.json`: `pfd` `c9087b9c…`, `cp`
`43354eda…`, `loop_filter` `6bfde340…`, `vco` `e5296a96…`, `lock_detector`
`b73b5b50…`. `lock_detector`'s is byte-identical to the envelope #519's
RECORD-005 had already landed (same `klt 0.8.0` / KLayout 0.30.12 run).

**One regenerated: `divider_chain`.** The #652 divider envelope and
RECORD-010's candidate envelope both compared the extraction against the
*unsized* gated leg; the canonical envelope must compare against the
promoted, sized leg. Re-run on this host with the committed request
unmodified (the host runs the install's OSDI objects; RECORD-010, Friction),
`PEX_WORK` retaining the netlist:

| Row | Sized schematic leg | Extracted | delta |
| --- | --- | --- | --- |
| `div_period_s` (s) | 6.40005e-7 | 6.4e-7 | -0.001 % |
| `ck_period_s` (s) | 1.0e-8 | 1.0e-8 | 0.0 % |

Envelope `sha256:f7e1c44c15c29aa08415e08c8714066ff38bc9368fcd3536e5430e87ebf1e039`,
extraction 394 devices / 181 nets, 14 m 43 s wall. The retained netlist in
`reports/refresh519/promotion-20261221-034901-49a4c45a/` is byte-identical
to RECORD-010's raw extraction `compare640-r11/pex/pll_divider_chain.pex.spice`
(`sha256:19b5aed01c9fa8f53509efa71b8eb80e95045b2b5b6c7a74e67a8bf5ae3a08b5`,
produced there at KLayout 0.30.14, here at 0.30.12). For the 640 MHz
comparison, `compare640/build-extracted-dut.py` turned that raw extraction into
`compare640-r11/dut/divider_chain.pex.spice`
(`sha256:208689272945a4f357c75dbe8f7d69749eeb8c8d361accc5e37e39e3d44dc40e`)
by renaming the top subcircuit, ordering ports for the testbench and tying
`vsubs` to 0 V while preserving the extracted device and parasitic cards.
R11 staged that direct DUT as `compare640-r11/extracted/decks/divider_chain.spice`
for all four extracted points of the 8-of-8 comparison.

The five analog rows, as the reused envelopes state them:

| Block | Row | Schematic | Extracted | delta % |
| --- | --- | --- | --- | --- |
| `pfd` | `up_avg` / `dn_avg` | 0.0444679 / 0.374396 | 0.0790905 / 0.409042 | +77.86 / +9.254 |
| `cp` | `icp_up_a` / `icp_dn_a` | 1.000047e-5 / -1.00175e-5 | 1.001459e-5 / -1.00214e-5 | +0.141 / -0.039 |
| `loop_filter` | `t63_nz_s` (s) | 6.88192e-7 | 8.92463e-7 | +29.682 |
| `vco` | `clk_period_s` (s) | 1.46022e-9 | 3.66469e-9 | +150.968 |
| `lock_detector` | `lock_cross1_t` / `lock_cross2_t` / `idd_lock_avg` | | | +33.569 / +16.918 / -91.225 |

These are the #652 figures, which differ from the #195 envelopes they
replace in the third digit where the simulator moved (ngspice-46 to -47):
`vco` +151.008 % becomes +150.968 %, `loop_filter` +29.646 % becomes
+29.682 %. The nominal envelope remains evidence integrity, not a spec
pass (the requests declare no limits).

## 4. The manifest

Every record-bound citation moved to `20261221-034901-49a4c45a` together,
because four gates derive the one authoritative record from `4.analog`:

| Key | Before | After |
| --- | --- | --- |
| `2.analog` | `20261010-012952-a4ca1b8/extract.pll_lock_detector.json` | `20261221-034901-49a4c45a/extract.pll_lock_detector.json` |
| `2.digital` | `...a4ca1b8/extract.pll_divider_chain.json` (GDS `27149fd0…`) | `...49a4c45a/extract.pll_divider_chain.json` (GDS `7a6e5b3e…`) |
| `3` | `klt drc .../20260923-020931-a95a887-dirty/pll_divider_chain.gds` | `klt drc .../20261221-034901-49a4c45a/pll_divider_chain.gds` |
| `4.analog` | `...a4ca1b8/lvs.lock_detector.json` | `...49a4c45a/lvs.lock_detector.json` |
| `4.digital` | uncited since #515 | `...49a4c45a/lvs.divider_chain.json` (`/response`) |
| `7.analog` | `pex.vco.json` (#195) | `pex.vco.json` (#652) |
| `7.digital` | uncited since #515 | `pex.divider_chain.json` |
| `11.analog` | erc `20261010-014035-a4ca1b8` + lvs `...a4ca1b8` | erc `20261010-014035-a4ca1b8` + lvs `...49a4c45a` |
| `11.digital` | uncited since #515 | erc `20261221-035700-49a4c45a-erc/erc.welltie-check.pll_divider_chain.json` + lvs `...49a4c45a/lvs.divider_chain.json` (`/response`) |

- The analog GDS are byte-identical across the three records, so the analog
  `content_hash` pins (`54bea524…` lock_detector, `21d0d72a…` vco) are
  unchanged; only the directory they resolve from moved.
- `11.analog`'s erc part stays on `20261010-014035-a4ca1b8`: the five analog
  ERC reads bind to their blocks' GDS hashes, which the new record carries
  unchanged, and `check_erc_coverage.py` re-verifies the same-input pair
  against the new record's LVS wrappers (it passes). Reusing them is the
  "reuse analog ERC only for matching inputs" case.
- `11.digital`'s erc part is the **well-tie probe**, as it was before #515:
  the grader renders `supply_spec_incomplete` for a spec with no `ties[]`,
  which is the #103 supply artifact's recorded state (`no_ties_declared`), so
  the read that carries the checked `pfet_row_nwell_tap` is the one that can
  grade `met`. The probe was produced on the record's GDS
  (`sha256:7a6e5b3e…0d28`), klt 0.8.0 / KLayout 0.30.14, `erc_status:
  clean`, 0 findings, 117 gates, both rails one island each, the tie
  `checked` and in neither assertion list. Its substrate half remains the
  standing disclosure: this stream draws no p-well, so the nfet row's
  substrate tie is evidenced by the compose record and the LVS
  `net_correspondence` (`VDD_DIV`→`VDD_DIV`, `VSS`→`VSS`, pins), not by a
  computed `erc.missing_tie`.

## 5. The gates

- `manifests/_common.py`: `STALE_PENDING` is empty (#195 retired `cp` the
  same way). `check_pex_coverage.py` now holds all six blocks to the full
  freshness checks and allows `7.digital`.
- `manifests/check_drc_coverage.py`: `4.digital` rejoins the record-location
  tuple, so the digital LVS sample must resolve into the record its siblings
  cite (the check `d8aab40e` removed).
- `manifests/check_erc_coverage.py`: new `check_digital` holds the divider's
  pair to the analog blocks' discipline -- both ERC reads (`erc.supply-spec`
  and `erc.welltie-check`) direct envelopes naming the divider GDS or its
  object-store target, hash-bound to it and to the record's LVS input, run
  without `--deck` at the pinned klt 0.8.0 with no carved devices, produced
  from the two committed specs at their committed hashes (supplies exactly
  `VDD_DIV`/`VSS`, one island each in the report; the probe's tie drawn on
  31/0, on `VDD_DIV`, narrowed by `tap_requires`, never presented as an
  assertion), both rails' connectivity and the drawn tie in `checked`,
  nothing `skipped` or `unknown`, the supply artifact's one accepted
  disclosure the `no_ties_declared` record, zero findings. `11.digital` must
  be that `[erc, lvs]` pair, both parts pinned to the divider GDS hash, and
  the `11.digital` tier row is held to the same met/unmet/`KNOWN_DEFECTS`
  contract as the analog row. `--digital-erc-record` mirrors `--erc-record`.
- Tests: `test_check_lvs_coverage.py` and `test_check_pex_coverage.py`
  inject the divider into `STALE_PENDING` for the mechanism's negative
  cases (the committed state is empty); `test_check_pex_coverage.py` asserts
  the empty state and gates `7.digital` like `7.analog`;
  `test_check_drc_coverage.py` covers the restored `4.digital` location
  check; `test_check_erc_coverage.py` gains nine digital cases (missing or
  foreign read, input binding, same-input, rails in LVS, run form and build,
  spec drift and rules, coverage, findings and tier row, citation).

Verified on this host: `check_pex_coverage.py` (`stale-pending: none`),
`check_lvs_coverage.py` (`5 analog + divider_chain ... match their adjacent
GDS`), `check_drc_coverage.py`, `check_erc_coverage.py` (`11.analog met ...
11.digital met, defects none`) and `python3 -B scripts/run_gates.py` (every
gate). The item-10 and item-1 envelopes are untouched: no hygiene file and no
design source changed.

## 6. The grade

`klt signoff --manifest manifests/sg13g2-pll.json --format json` at the
pinned grader (klt 0.8.0 from PyPI, KLayout 0.30.12, the `signoff.yml`
engine), exit 3. Regenerated and committed, never hand-edited
(`sha256:8bb6824d0ee129060bcaa06c07b1e9df6bf13b16703335f128af3e4a08d263f9`):

| Row | Before | After |
| --- | --- | --- |
| `4.digital` | `unmet` / `no_evidence` | **`met`** |
| `7.digital` | `unmet` / `no_evidence` | **`met`** |
| `11.digital` | `unmet` / `no_evidence` | **`met`** (`power_delivery.supply_nets` `VDD_DIV`, `VSS`; `ties_checked_by_well_assertion` empty: the tie is drawn) |
| `t1_met_count` | 11 of 22 | **14 of 22** |

Every other row is identical, status and reason: `1`, `2`, `3`, `4.analog`,
`7.analog`, `10`, `11.analog` `met`; `5`, `6.digital`, `8`, `9`
`unmet`/`no_evidence`; `6.analog` `unmet`/`undersized_sample`; T2-T4
`tier_not_supported`. `build`, `source_doc` and `source_doc_content_hash` are
unchanged. `tier` stays null: items 5, 6, 8 and 9 remain open.

## Conditions

- **Tools**: klt 0.8.0 (`layout/requirements.txt` pin) with KLayout 0.30.12
  for the canonical divider envelope and the grade; RECORD-010's layout,
  DRC, LVS and ERC evidence were produced at KLayout 0.30.14 (section 3
  shows the extraction is byte-identical at both). Deck `sg13cmos5l`
  `sha256:5a43b8eb0e1a4c228169cd33d820bf75ca5640812587f68c07f24f4aa2a1738f`.
- **Simulator**: ngspice-47, one corner, `--backend local`, one host core
  for the envelope; the layout, LVS, ERC and the 640 MHz comparison were not
  re-run (RECORD-010 section 9-10 stands, and `check_lvs_coverage.py --record`
  re-validates the committed record).
- **PDK**: `/home/ubuntu/share/pdk` (`ihp-sg13cmos5l`, the `f7bca326…`
  install; a release-tarball install, so the revision below is the pin, not
  a run attestation). PDK revisions per `sim/README.md`'s pins: PDK
  `ihp-sg13cmos5l` revision `607e18d4bd9214a52575c194b4181ef449f9252f`, PDK
  `ihp-sg13g2` revision `5cccb161f7492697cfa52eb14dc03beb00bdca9e`. The
  request's absolute `osdi_preload` paths into the install ran unmodified on
  this host class.
- **Host**: AWS dispatch worker, x86-64 with AVX-512. Nothing host-wide was
  installed or changed; the two venvs (`layout/.venv`, a throwaway grading
  venv) are gitignored or outside the tree.

## Reproduction

From the root of a checkout of this record, `PDK_ROOT` set to the install's
parent and `KLT` to a klt 0.8.0 with KLayout 0.30.12 (`signoff.yml`'s engine):

```bash
set -euo pipefail
S=sim/sg13cmos5l-klt-pex-signoff
R=layout/sg13cmos5l-pll/reports/20261221-034901-49a4c45a
# 2: the leg re-flattens to the committed bytes.
(cd "$S" && python3 -I flatten-schematic.py ../../design/sg13cmos5l/netlist/divider_chain.spice \
  divider_chain pll_divider_chain CKIN,CKIN_VCO,DIVOUT,FB,P0,P1,P2,P3,P4,P5,VDD_DIV,VSS) | cmp - "$S/dut/pll_divider_chain.schematic.sp"
# 3: the canonical divider envelope and its retained netlist.
work=$(mktemp -d)
PEX_WORK="$work" PDK_ROOT="$PDK_ROOT" KLT="$KLT" "$S/run-klt-pex.sh" divider_chain
cmp "$work/pll_divider_chain.pex.spice" "$S/reports/refresh519/promotion-20261221-034901-49a4c45a/pll_divider_chain.pex.spice"
jq -e '.status == "pass" and .provenance.input.content_hash == "sha256:7a6e5b3e85ba11c7324115fcbb60fec17e3c8803742ce12a896374874b0d0d28"' "$S/reports/pex.divider_chain.json"
# 3: the five reused envelopes are the #652 archive's bytes.
for b in pfd cp loop_filter vco lock_detector; do
  cmp "$S/reports/pex.$b.json" "$S/reports/refresh519/successor-20261220-151915-125f9674/pex.$b.json"; done
# 5-6: the gates, then the grade byte-compares (exit 3: unmet items remain).
python3 -B scripts/run_gates.py
PATH="$(dirname "$KLT"):$PATH" PDK_ROOT="$PDK_ROOT" "$KLT" signoff --manifest manifests/sg13g2-pll.json \
  --format json > "$work/tier.json" || test "$?" -eq 3
cmp "$work/tier.json" manifests/sg13g2-pll.tier-report.json
```

A re-run of the envelope re-simulates and may differ in the printed digits
only if the simulator or models differ; the committed netlist compare
(section 3) is the identity that must hold. The grade re-runs the item-3
`klt drc` command live on the record's divider GDS.
