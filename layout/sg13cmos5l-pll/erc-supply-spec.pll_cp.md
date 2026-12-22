# `erc-supply-spec.pll_cp.json` — derivation notes (issues #195, #683)

The other four analog ERC specs carry these notes in a `_comment` key. This
spec keeps them in a companion file: it was first run on `klt
0.6.0+g1eb3e4bfd0f5`, which rejects unknown spec keys (klayout-tools#2243),
and the committed notes are the spec's own derivation history. Since #683 the
spec is run on the repo's pinned `klt 0.8.0` build (see "Build" below).

- **Input**: `layout/sg13cmos5l-pll/reports/20261222-020503-1db2f293/pll_cp.gds`
  (top cell `pll_cp`), the DR-010 cp with the Amendment 1 (#671) sizing of the
  10-device two-OTA `cp_dumpbuf`. The #195 input was
  `20261010-012952-a4ca1b8/pll_cp.gds`, the same circuit at the 2026-10-09
  sizing.
- **Run** (repo root): `klt erc <gds> <this spec> --top pll_cp --deck sg13cmos5l --format json`.
  The exact build and command are in each ERC record's `run-erc.sh`
  (`reports/20261010-014035-a4ca1b8/` for #195; the #683 record is the one
  the layout README's #683 note names).

## Stackup and vias

These are the same as every sibling spec (`../erc-supply-spec.json` provenance).
GatPoly (5/0, gate role, `active_layer` Activ 1/0) connects to Metal1 (8/0),
Metal2 (10/0), Metal3 (30/0) and Metal4 (50/0) through Cont (6/0), Via1 (19/0),
Via2 (29/0) and Via3 (49/0). Labels come from Metal1.pin (8/2) and Metal3.pin
(30/2). `--deck sg13cmos5l` carves out deck resistor bodies. cp draws none.

## Nets

- `VDD`, `VSS` (`kind: supply`, `islands: 1`): the DR-004 rails and the
  supply ports of `.subckt cp` in `design/sg13cmos5l/netlist/cp.spice` and
  in the record's `cp.reference.spice`. The same-GDS `lvs.cp.json` pairs
  them `VDD->VDD` and `VSS->VSS`. `islands` is the native form of the
  repository's earlier `expected_islands` annotation (klayout-tools#2400).
- `XBUF.PSRC` (`kind: signal`, `islands: 1`): the source node of the PMOS
  OTA input pair (`cp_dumpbuf` `MP1`/`MP2`, whose bulk is `PSRC`), as labelled
  by the layout flow. LVS pairs it to the reference's `BUF_PSRC`. Declaring
  it makes `erc.net_connectivity` prove that the well tap, the two sources
  and `MTP`'s drain form a single island.

## Ties

`pll_cp` draws seven merged NWell shapes, one per pfet group. Six are
labelled `VDD`. The seventh, `cp_pfet_w9_l0p5` (`MP1`, `MP2`), is labelled
`XBUF.PSRC`. It is a separate well because those two devices tie their bulk
to their own source (DR-010). In the #195 layout the pair was
`cp_pfet_w6_l0p5`, and the six-well block had no `cp_pfet_w96_l2` (the
Amendment 1 mirror loads, `MN3`/`MN4`, were then `pfet w=24u l=1u` and sat
in `cp_pfet_w24_l1`). `layout/sg13cmos5l-pll/diagnosis/issue-195/` has the
probe that lists the wells and their labels. One `well_layer` therefore
carries two bias classes. No PDK layer separates them, because both are
ordinary HV pfet wells. The two classes are selected with literal geometry:

- `nwell_tap` -> `VDD`: `well_layer` 31/0, `well_excludes_boxes`
  `[[325.76, 0.34, 347.52, 4.38]]`.
- `psrc_nwell_tap` -> `XBUF.PSRC`: `well_layer` 31/0, `well_requires_boxes`
  with the same box.

The box is the `cp_pfet_w9_l0p5` instance bounding box in the GDS, rounded
outward to 0.01 um (the well itself is `[326.32, 0.34, 347.52, 4.38]`; the
instance reaches 0.56 um further left, into its riser columns). The nearest
other NWell is 7.36 um away, so the box touches exactly one well. The two
entries are complementary, so every well is graded exactly once. The
selection is the caller's assertion. klt therefore lists both ties in
`erc_coverage.checked_by_well_assertion`. The wells themselves are still
drawn geometry, and each selected shape must hold its own tap. That tap is
Cont (6/0) ∩ nSD (7/0) ∩ Activ (1/0), the curated deck's `nSD & Activ &
NWell` well tie (klayout-tools#1414), and it must reach the tie's net.

The selection can be falsified. If the box is moved onto a `VDD` well, both
ties report `erc.missing_tie`. If the box selects no shape, or every shape,
the tie is recorded as skipped (`degenerate_well_selection`). Each ERC record
carries both negative runs on its own GDS.

`substrate_tap` -> `VSS` keeps the sibling form. These streams draw no
p-well, so the region is set by `well_layer: null` plus `well_boxes`
(klayout-tools#2255). There is one box per nfet group cell (`cp_nfet_w2_l0p5`,
`_w2_l1`, `_w2_l3`, `_w6_l0p3`, `_w8_l1`, `_w12_l1`, `_w64_l2`), each equal to
the instance bounding box rounded outward to 0.01 um. `_w64_l2` is the
Amendment 1 mirror load (`MP3`/`MP4`, `nfet w=64u l=2u`); it replaces #195's
`_w16_l1` box at the same x origin and runs 96 um further right. The tap is
Cont ∩ pSD (14/0) ∩ Activ. This is weaker evidence than a drawn well and is
listed under `checked_by_well_assertion`.

## Build

cp is run at the repo's pinned `klt 0.8.0` (`layout/requirements.txt`,
KLayout 0.30.12), the build that also produces the divider's ERC reads and
the item-7 `klt pex` envelopes. `manifests/check_erc_coverage.py` pins cp to
that version and its bundled deck hash in `BLOCK_BUILD`. The 0.8.0 release
carries `well_requires_boxes` / `well_excludes_boxes` (klayout-tools#2540,
merged 2026-09-28), honours them, and writes `file` as `{path, scope}` naming
the object-store target of the deduplicated GDS (#646), the form
`check_erc_coverage.py` accepts for the divider as well.

Two earlier builds are history, kept because they explain the spec's shape:

- **#195 ran cp at `klt 0.6.0+g1eb3e4bfd0f5`**, then the item-7 PEX build,
  because it was the first build with the box selectors.
- **The grading build `e6284fbe62e2`** (the `klt signoff` pin in
  `.github/workflows/signoff.yml` at the time) has neither. A `ties[]` entry
  there grades **every** merged shape of its `well_layer` against one net. It
  has `well_requires`/`well_excludes` (marker layers, klayout-tools#2339),
  but no layer marks this well, and it lacks the box selectors. Run there
  with the pre-#195 two-tie spec, the #195 GDS reported exactly one
  `erc.missing_tie`: the PSRC well "not connected to declared net 'VDD'".
  That build also **silently ignored** unknown spec keys (unknown-key
  rejection came later, klayout-tools#2243): given the box keys it reported 6
  findings instead of rejecting the spec. That is why cp was not graded at
  that build, and why these notes are not a `_comment` key in the spec.
