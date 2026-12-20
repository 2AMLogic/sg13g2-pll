# ERC power-delivery (structural) record — `20261220-144505-dab6b138`

Refresh of the T1 item 11 evidence for the composed + routed divider
chain on the **repaired** schematic (issue #519, the #515 repair: XD0 is
`div23_cell_first`, whose MODOUT flop samples `P · Q`). Same shape and
same verdicts as the superseded record
[`20260923-025442-3d7ffb4`](../20260923-025442-3d7ffb4/): this is **not a
layout-flow record** (those are produced by
`layout/bin/run-pll-cmos5l-layout-flow.sh`); it is a derived evidence
record frozen against the committed artifacts of flow record
[`20261220-143917-dab6b138`](../20261220-143917-dab6b138/) — its
`pll_divider_chain.gds` is the unchanged input here (content-hash below)
and nothing in that record is rewritten.

- **klt**: `0.8.0` (klayout-tools release `v0.8.0` = `c572046be644`, the
  `layout/requirements.txt` pin and the build
  `.github/workflows/signoff.yml` grades with) with `klayout 0.30.12`.
  Both committed reports self-attest this build in
  `provenance.klt_version` / `klayout_version`. Installed into the
  flow's own `layout/.venv` for this run; never the host `klt`.
- **Input layout**:
  `../20261220-143917-dab6b138/pll_divider_chain.gds`,
  `provenance.input.content_hash` =
  `sha256:49c33ed0bf3a526eb86f7ba66ba903846112ea28388aaa0d65d9dee626323a9a`
  — identical to the committed GDS (verified by `sha256sum` at commit
  time; the record's `lvs.divider_chain.json` and
  `drc.pll_divider_chain.json` carry the same input hash, so the ERC/LVS
  pair is same-input). klt records the path as the record's
  `objects/49c33ed0…` target because `record_store.py` (#261) dedupes the
  GDS into the content-addressed store and klt resolves the symlink.
- **Specs** (committed at `layout/sg13cmos5l-pll/`, unchanged from the
  prior record — the well-tie spec hashes to the same
  `sha256:3f3eefb2…994fb`): `erc-supply-spec.json` (the #103 item-11
  artifact — `ties[]` deliberately omitted) and
  `erc-welltie-check-spec.json` (the supplementary checked-tie probe).
- **Command**: [`run-erc.sh`](run-erc.sh), run from the repository root
  with `KLT=layout/.venv/bin/klt` and the `layout/requirements.txt` pin
  installed. Exit 4 from `klt erc` is expected: the antenna half is
  `not_checked` because klt has no sg13cmos5l antenna table
  (klayout-tools#1994/#2179); the connectivity verdict is `erc_status`.

## Verdict: `erc_status: "clean"` on both reads — one island per declared supply, zero supply findings

| Read | `erc_findings` | `erc_status` | `status` (antenna half) | `erc.missing_tie` |
| --- | --- | --- | --- | --- |
| `erc.supply-spec.pll_divider_chain.json` | **0** | **`clean`** | `not_checked` | **not computed** — `erc_coverage.inapplicable: no_ties_declared` |
| `erc.welltie-check.pll_divider_chain.json` | **0** | **`clean`** | `not_checked` | **checked** (`erc.missing_tie:["pfet_row_nwell_tap"]` in `erc_coverage.checked`), zero findings |

- **Zero `erc.unconnected_net`** and **zero `erc.supply_short`** naming
  either declared supply (`VDD_DIV`, `VSS`): each resolves to exactly
  **one** electrical island. `erc_coverage.checked` carries
  `erc.net_connectivity:["VDD_DIV"]` and `erc.net_connectivity:["VSS"]`
  on both reads; nothing is skipped or unknown.
- **Antenna half honestly `not_checked`**: `klt erc`'s antenna-ratio
  limit table is sky130-only today — the same untranscribed upstream gap
  the prior record disclosed. Item 11 grades the `erc_findings` rules,
  never the report's overall `status` (klayout-tools#1994).
- Gate count 117, unchanged from the prior record: the repair moves one
  NAND2 input from `MODIN` to `P` and adds no device.

## Supply connectivity and the well tie, from the same GDS

- **`VDD_DIV`** — the pfet row's merged NWell tap
  (`divider_chain_pfet_w5_l0p5.nwell_tap`) is routed on `VDD_DIV`
  (`compose.divider_chain.json`: track 10, 144 pins, 2996.02 µm of
  wire). The checked well-tie read grades
  `erc.missing_tie:["pfet_row_nwell_tap"]` — the drawn Cont ∩ nSD ∩ NWell
  contact strip inside the row's NWell (31/0) — against `VDD_DIV`: zero
  findings.
- **`VSS`** — the nfet row's substrate tap
  (`divider_chain_nfet_w2_l0p5.substrate_tap`, pSD-covered Activ outside
  every NWell) is routed on `VSS` (`compose.divider_chain.json`: track
  11, 128 pins, 2152.48 µm of wire). As the prior record disclosed, this
  stream draws no p-well/substrate shape, so the substrate half is not
  expressible as a `ties[]` entry and is not graded by `erc.missing_tie`;
  its evidence is the route record above and the LVS correspondence
  below.
- **LVS correspondence** (same GDS, same record):
  `lvs.divider_chain.json` is `status: match`, 394/394 devices and
  181/181 nets against `divider_chain.reference.spice`
  (`sha256:f58ddf8d…e916c`, derived from the repaired export
  `design/sg13cmos5l/netlist/divider_chain.spice`), and its
  `net_correspondence` pairs both supplies to reference-side nets with
  `pin: true`: `VDD_DIV → VDD_DIV`, `VSS → VSS`.
- `power_connectivity.status` is `unchecked` by design: the reference is
  `plain-element`, whose power pins take part in the ordinary compare.

## Provenance

- Deck `sg13cmos5l` `sha256:5a43b8eb0e1a4c228169cd33d820bf75ca5640812587f68c07f24f4aa2a1738f`
  for the record's DRC/LVS/extract (the ERC reads carry `deck: null` — the
  specs declare their own stackup and no resistor body is drawn).
- PDK revisions: the `sim/README.md` pins — PDK ihp-sg13cmos5l revision
  607e18d4bd9214a52575c194b4181ef449f9252f and PDK ihp-sg13g2 revision
  5cccb161f7492697cfa52eb14dc03beb00bdca9e — read from
  `/home/ubuntu/share/pdk`, a release-tarball install rather than a git
  checkout, so the revision is the pin, not a run attestation.
