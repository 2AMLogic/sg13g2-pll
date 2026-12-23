# ERC power-delivery (structural) record, analog partition: `20261222-021928-82b2290c-erc`

This is T1 item 11 evidence for the five **analog** blocks, re-run for issue
#683 against the GDS of flow record
[`20261222-020503-1db2f293`](../20261222-020503-1db2f293/). That record
redraws `pll_cp` for DR-010 Amendment 1 (#671): six `cp_dumpbuf` devices were
re-sized (`MN3`/`MN4` 24u/1u -> 96u/2u, `MP3`/`MP4` 16u/1u -> 64u/2u,
`MP1`/`MP2` 6u/0.5u -> 9u/0.5u). Like
[`20261010-014035-a4ca1b8`](../20261010-014035-a4ca1b8/) (#195), which it
supersedes as the analog ERC record, this is a **derived evidence record, not a
layout-flow record**. It does not repoint `LATEST`. No earlier record is
rewritten.

- **What changed**: only `pll_cp` (GDS `sha256:80a59b14…577f`, was
  `840267fd…e050`). The four other analog GDS files are byte-identical in
  `20261222-020503-1db2f293` to `20261010-012952-a4ca1b8` (same sha256), so
  their four reports are the #195 record's bytes, **copied verbatim** and
  `cmp`-verified by `run-erc.sh`. They stay the same-input evidence for their
  blocks, the reuse #519's promotion (RECORD-011) already made for them.
- **Build**: one build for the re-run read. `cp`: `klt 0.8.0`
  (`klayout-tools==0.8.0` from PyPI, the `layout/requirements.txt` pin),
  `klayout==0.30.12`, the repo's own `layout/.venv`, run as
  `run-erc.sh` below. Deck `sg13cmos5l` `sha256:5a43b8eb…1738f`,
  `released: true`. This is the build behind the item-7 `klt pex` envelopes
  and the divider's ERC reads (RECORD-011). It carries the box selectors
  `well_requires_boxes` / `well_excludes_boxes` (klayout-tools#2540) that
  cp's two NWell bias classes need, so #195's second build
  (`klt 0.6.0+g1eb3e4bfd0f5`) is no longer needed for it.
  `manifests/check_erc_coverage.py` pins cp to this version and deck hash in
  `BLOCK_BUILD`; the four copied reads keep their #195 builds (the grading
  build `0.6.0+ge6284fbe62e2` for `pfd`, `vco`, `lock_detector`, and the
  no-deck form for `loop_filter`).
- **Command**: [`run-erc.sh`](run-erc.sh), run from the repo root at
  `82b2290c` with `KLT=layout/.venv/bin/klt`.
- **Exit code 4** is expected on the clean run. The antenna half is
  `not_checked` because there is no sg13cmos5l antenna table
  (klayout-tools#1994/#2179). The connectivity verdict is in `erc_status`.

## Verdict: all five `erc_status: "clean"`, zero findings

| Block | GDS sha256 (= ERC input = LVS input) | Spec sha256 | Build | Nets (1 island each) | Ties checked | of which `checked_by_well_assertion` | Skipped / unknown | Findings | `erc_status` |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `pfd` (copied, #195) | `30588e30…16a7` | `f61226d1…14f6` | grading | `VDD`, `VSS` | `nwell_tap`, `substrate_tap` | `substrate_tap` | none | 0 | **clean** |
| `cp` (**re-run**) | `80a59b149f4342b455ffb4bdd4b72d93732fef4fa52c4b4a6d1626e88dfc577f` | `64b82c38074b510f26605327089cd01065d293573733bac6182951cf1b2d4a9b` | 0.8.0 | `VDD`, `VSS`, `XBUF.PSRC` | `nwell_tap` (6 VDD wells), `psrc_nwell_tap` (1 well), `substrate_tap` (7 boxes) | all three | none | 0 | **clean** |
| `loop_filter` (copied, #195) | `8a3c9e3e…bce3` | `55cb027f…41a3` | grading | `VSS` | none (disclosed, `ties_disclosed_unexpressible`) | none | none | 0 | **clean** |
| `vco` (copied, #195) | `21d0d72a…18f7` | `83719d90…2764` | grading | `VDD_VCO`, `GND_VCO` | `nwell_tap`, `substrate_tap` | `substrate_tap` | none | 0 | **clean** |
| `lock_detector` (copied, #195) | `54bea524…2afc` | `3f30879b…e5ee` | grading | `VDD`, `VSS` | `nwell_tap`, `substrate_tap` | `substrate_tap` | none | 0 | **clean** |

`cp` has 12 `erc.floating_gate` entries, all checked with zero findings (the
same count as #195: the gate nets did not change, only device sizes did). The
same-GDS `lvs.cp.json` in `20261222-020503-1db2f293` is `match`, with 28/28
devices and 22/22 nets. It pairs `VDD->VDD`, `VSS->VSS` and
`XBUF_PSRC->BUF_PSRC`.

The re-run report is `schema_version: 2` with `file` as a `{path, scope}`
object naming the object-store target of the deduplicated GDS (#646), the
form `klt 0.8.0` writes and `check_erc_coverage.py` already accepts for the
divider's reads. The four copied reports are the 0.6.0 era's schema 1 with a
plain path. Both are accepted; the input `content_hash` is what binds a read
to its GDS.

## cp: the source-tied PMOS pair's well, after the redraw

DR-010's PMOS OTA input pair (`cp_dumpbuf` `MP1`/`MP2`) ties its bulk to its
own source `PSRC`. Amendment 1 widened that pair from 6u/0.5u to 9u/0.5u, so
the pair is now the group `cp_pfet_w9_l0p5` (was `cp_pfet_w6_l0p5`). The
extracted netlist puts both devices' bulk on `XBUF_PSRC`
(`X$20 XBUF_PDA VOUT XBUF_PSRC XBUF_PSRC sg13_hv_pmos L=0.5U W=9U`), and LVS
matches it.

`pll_cp` now draws **seven** merged NWell shapes, one per pfet group: six
labelled `VDD` (the new seventh is `cp_pfet_w96_l2`, the Amendment 1 mirror
loads `MN3`/`MN4`, which left `cp_pfet_w24_l1` for their own group) and
`cp_pfet_w9_l0p5`, labelled `XBUF.PSRC`. That well's nearest different-net
NWell is 7.36 um away, against the PDK's `NW.b1` = 1.80 um, measured by the
caller-side probe
[`../../diagnosis/issue-195/probe-nwell.py`](../../diagnosis/issue-195/probe-nwell.py)
(not `klt drc`: the curated deck has no NWell rule, klayout-tools#3012).

The spec ([`erc-supply-spec.pll_cp.json`](../../erc-supply-spec.pll_cp.json),
derivation in [`erc-supply-spec.pll_cp.md`](../../erc-supply-spec.pll_cp.md))
moved with the redraw. Its two NWell bias classes are still selected with
complementary literal boxes, now the `cp_pfet_w9_l0p5` instance bbox:
`nwell_tap` -> `VDD` excludes `[325.76, 0.34, 347.52, 4.38]`, and
`psrc_nwell_tap` -> `XBUF.PSRC` requires it (was `[215.16, 0.34, 230.92,
4.38]`). `substrate_tap`'s `well_boxes` gained the `cp_nfet_w64_l2` cell
(`[129.48, 0.78, 260.89, 5.6]`, the re-sized `MP3`/`MP4` mirror load) in place
of `cp_nfet_w16_l1`, so it still carries one box per nfet group cell. The
selection is the caller's assertion, and klt lists all three ties under
`checked_by_well_assertion`. Each selected well is still drawn geometry and
holds its own Cont ∩ nSD ∩ Activ tap that reaches the tie's net.

### Negative runs (committed alongside, not cited)

| File | Spec | Result |
| --- | --- | --- |
| `erc.negative-issue-195-spec.pll_cp.json` | the #195 spec (`git show 82b2290c~1:…`), whose boxes name the previous layout's `cp_pfet_w6_l0p5` instance | exit 3, **1 finding**: `erc.missing_tie` `nwell_tap`, bbox `[326.32, 0.34, 347.52, 4.38]` um (the PSRC well) "not connected to declared net 'VDD'". Both box-selected ties are `skipped` (`degenerate_well_selection`): the old boxes land on no well in the redrawn GDS, so `nwell_tap` excludes nothing and the PSRC well is graded against `VDD`. The spec edit was necessary, not cosmetic. |
| `erc.negative-box-on-vdd-well.pll_cp.json` | current spec, box moved onto `cp_pfet_w6_l0p3` (a VDD well) | exit 3, **2 findings**: the PSRC well against `VDD` and the VDD well (`[289.16, 0.34, 304.36, 4.18]`) against `XBUF.PSRC`. A misplaced box is caught. |
| `erc.negative-box-on-no-well.pll_cp.json` | current spec, box moved off every well (the gap between the nfet and pfet rows, `[262, 0.34, 266, 4.38]`) | exit 3: both box-selected ties are `skipped` (`degenerate_well_selection`), and `nwell_tap`, now excluding nothing, reports the PSRC well against `VDD` (1 finding). |

## Standing limits (unchanged from #195's record)

- **Antenna not checked** (klayout-tools#1994).
- **The substrate tie is a `well_boxes` assertion** (no drawn p-well). For
  cp, the NWell *selection* is an assertion as well. The wells themselves are
  drawn.
- **`loop_filter`** keeps the no-`--deck`, no-`active_layer` form and its
  `ties_disclosed_unexpressible` disclosure (klayout-tools#2896).
