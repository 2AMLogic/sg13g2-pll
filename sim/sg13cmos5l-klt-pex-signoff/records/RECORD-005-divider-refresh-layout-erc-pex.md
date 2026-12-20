# RECORD-005: divider-chain layout, ERC and PEX regenerated for the `div23_cell_first` repair (issue #519) — evidence archived, record move blocked by #646

- **Slug**: `sg13cmos5l-klt-pex-signoff`
- **Issue**: #519. The refresh preserves RECORD-001..004, the gated divider
  leg and its `divider_chain` entry in `leg-provenance.json`. Only
  `lock_detector` has an updated gated PEX envelope and provenance entry
  (§5). The new divider evidence lives under `reports/refresh519/` and in
  the three layout records named below.
- **Status of #519**: **partially delivered.** The divider's physical
  evidence is regenerated and clean on both PDKs, and the ERC reads are
  refreshed on the new GDS. The authoritative layout record has **not**
  moved, `STALE_PENDING` still names `divider_chain`, and the `4.digital` /
  `7.digital` / `11.digital` citations stay withheld, because moving the
  record fails the LVS and ERC gates on three unrelated analog blocks at the
  pinned klt (#646). The 640 MHz schematic-vs-extracted comparison is not
  run (below). Both stay on #519's checklist.

## 1. What changed in the design

PR #643 (#515) made XD0 `div23_cell_first`: the NAND2 before the MODOUT
flop takes `P` instead of `MODIN`. In `design/sg13cmos5l/netlist/divider_chain.spice`
(export `sha256:eb91753a3fcf893958e8dec9456f88bad6cae3c11a4790a728bf8aea7d0628b0`)
`div23_cell_first` differs from `div23_cell` in one line (`XN2 P Q nm VDD VSS nand2_hv`);
the device set is unchanged (394 devices), so only connectivity moved.

## 2. Layout, both PDK targets

Both flows were run unchanged — the generators flatten the schematic
hierarchy, so `div23_cell_first` is expanded like any other subcircuit and
no generator code changed.

| Target | Flow | Record | klt / KLayout | Divider result |
| --- | --- | --- | --- | --- |
| SG13G2 | `layout/bin/run-pll-layout-flow.sh` | `layout/pll/reports/20261220-140436-dab6b138/` | 0.8.0 / 0.30.12 | 2/2 groups drawn, 394 devices, block re-extract matches the schematic (device count) |
| SG13CMOS5L | `layout/bin/run-pll-cmos5l-layout-flow.sh` | `layout/sg13cmos5l-pll/reports/20261220-143917-dab6b138/` | 0.8.0 / 0.30.12 | drawn, routed (181 nets, 1184 terminals, 234 415.22 µm), **DRC clean** (33 rules checked, 0 violations), **extract** 394 devices / 181 nets, **LVS `match` 394/394 devices, 181/181 nets** |

- **SG13G2 limits.** That flow is device-level: `klt gen`/`extract`/compose
  per block with placement only, no routing, no deck, so it carries no DRC
  or LVS. Its composed `pll_divider_chain.gds` is byte-identical to the
  previous record's (`sha256:857d6a46…d317`) because the device groups did
  not change; the repaired connectivity lives in its `plan.json` port→net
  map, which the flow derives from the export.
- **SG13CMOS5L divider GDS** `sha256:49c33ed0bf3a526eb86f7ba66ba903846112ea28388aaa0d65d9dee626323a9a`
  (was `sha256:27149fd0…5196`). The extracted netlist shows the repair in
  silicon: `X$18 XD0_nm P0 XD0_XN2_mid1 VSS sg13_hv_nmos` (XD0's NAND2 now
  takes `P0`) while `X$49 XD1_nm mod1 …` keeps `MODIN`. The reference is
  `divider_chain.reference.spice` (`sha256:f58ddf8d…e916c`), derived from
  the repaired export; PR #643's 392/394, 177/181 stale compare is now
  394/394, 181/181.
- The other five SG13CMOS5L block GDS are byte-identical to the
  authoritative record `20261010-012952-a4ca1b8` (sha256 compared per block),
  so nothing analog moved.
- Record ids carry no `-dirty`: each flow ran on a clean tree
  (`worktree.sh stash-push` / `stash-pop` around the run).

## 3. ERC on the new GDS

Derived record `layout/sg13cmos5l-pll/reports/20261220-144505-dab6b138/`
(`record.md`, `run-erc.sh`), produced at klt 0.8.0 / KLayout 0.30.12 with
the committed specs unchanged (well-tie spec `sha256:3f3eefb2…994fb`, the
prior record's). Both reads `erc_status: clean`, 0 findings, 117 gates,
`provenance.input.content_hash` = `sha256:49c33ed0…3a9a` (same input as
the record's `lvs.divider_chain.json`):

| Read | `VDD_DIV` / `VSS` connectivity | `erc.missing_tie` |
| --- | --- | --- |
| `erc.supply-spec.pll_divider_chain.json` | both checked, one island each, no `erc.unconnected_net` / `erc.supply_short` | not computed (`no_ties_declared`, by the #103 ruling) |
| `erc.welltie-check.pll_divider_chain.json` | both checked, one island each | `pfet_row_nwell_tap` **checked** against `VDD_DIV`, zero findings |

Well tie and substrate, from the same GDS's `compose.divider_chain.json`:
`divider_chain_pfet_w5_l0p5.nwell_tap` is routed on `VDD_DIV` (144 pins);
`divider_chain_nfet_w2_l0p5.substrate_tap` on `VSS` (128 pins). The LVS
correspondence pairs `VDD_DIV → VDD_DIV` and `VSS → VSS` (`pin: true`).
Antenna half `not_checked` as before (no sg13cmos5l antenna table).

## 4. `divider_chain` PEX leg and nominal envelope — archived, not promoted

- **Leg**: re-flattened by the unchanged `flatten-schematic.py`. The diff
  against the committed leg is exactly the two XD0 NAND2 devices
  (`XXD0_XN2_MP1 XD0_nm mod0 …` → `… P0 …`, same for `MN1`). Leg
  `sha256:37f31345c191883631695d035e59cd71bac6985cf18f380100e49d826d7cbeb6`,
  archived as `reports/refresh519/pll_divider_chain.schematic.sp`.
- **Envelope**: `reports/refresh519/pex.divider_chain.json`
  (`sha256:729d1c17…d1f3b`), produced by `run-klt-pex.sh`'s exact command
  (request, pins, deck, `--backend local`, one corner) against the new
  GDS, with the manifest temporarily pointing `4.analog` at the new record
  for the run only. `status: pass`, 2/0/0, `body_bias: biased` (0
  unbiased), `pin_order_mismatch` / `pin_count_mismatch` /
  `flat_dut_mismatch` / `model_mismatch` all null, extraction 394 devices /
  181 nets, klt 0.8.0 / KLayout 0.30.12 / ngspice-47.

  | Row | Schematic | Extracted | delta | RECORD-003 (old layout) |
  | --- | --- | --- | --- | --- |
  | `div_period_s` (s) | 6.40004e-7 | 6.39991e-7 | -0.002 % | -0.002 % |
  | `ck_period_s` (s) | 1.0e-8 | 1.0e-8 | 0.0 % | 0.0 % |

- **Why not promoted.** `check_pex_coverage.check_report` requires every
  gated envelope's `layout.path` to be inside the record the manifest's
  `4.analog` cites, and `check_leg` requires a `STALE_PENDING` block to be
  genuinely stale. Promoting this leg and envelope means removing the
  entry, which means moving the record — blocked by #646 (§6). The gated
  `reports/pex.divider_chain.json` and `dut/pll_divider_chain.schematic.sp`
  therefore still describe the pre-repair layout, exactly as the gate's
  stale-pending state expects. `reports/refresh519/provenance.json` carries
  the hashes.

## 5. `lock_detector` PEX: pins declared in the extracted order (landed)

Re-running the six-block envelope set against the new record surfaced a
latent defect in the committed `lock_detector` bench at the pinned klt:
with the leg declaring `(UP DN LOCK VDD VSS)` and klt 0.8.0 ordering the
extracted `.SUBCKT` alphabetically (`DN LOCK UP VDD VSS`), `klt pex`
refuses the extracted leg pre-flight (`pin_order_mismatch`, exit 4, 3/3
rows `error`, `extracted: null`) — the positional `Xdut` line would wire UP
and DN to the wrong pins. The committed envelope (RECORD-004, klt
0.9.3.dev3) was produced by a build that ordered the pins differently.

Fix, following the tool's own guidance and the other five blocks: the leg
is re-flattened with `pins=DN,LOCK,UP,VDD,VSS` (only the `.subckt` header
changes; device cards identical; leg `sha256:0c8979120498b10bee26b5cbab41d6fcb2f3d48075c3155489fef3b700e3479b`),
`tb_lock_detector.sp` instantiates `Xdut DN LOCK UP VDD VSS pll_lock_detector`,
and `run-klt-pex.sh` / `leg-provenance.json` name the same order. The
envelope was re-run against the authoritative record
`20261010-012952-a4ca1b8` (klt 0.8.0 / KLayout 0.30.12 / ngspice-47):
`status: pass`, 3/0/0, `pin_order_mismatch: null`, `body_bias: biased`.
Every delta reproduces RECORD-004 to the printed digit
(`lock_cross1_t` +33.569 %, `lock_cross2_t` +16.918 %, `idd_lock_avg`
-91.225 %), which also confirms the 0.9.3 run mapped the pins correctly.
The gate's `pins=` presence check, leg hash and re-flatten compare cover
the change.

## 6. Why the authoritative record did not move — #646

The gates derive one record from `4.analog` and require every block's LVS
there to be `match`. In the new record, produced at the pinned klt 0.8.0,
`loop_filter` (0/3), `vco` (38/45) and `lock_detector` (37/41) are
`mismatch` on byte-identical GDS, identical requests and identical
reference sha256 that all matched at klt 0.6.0+gdaf06a51afaf (the
authoritative record). The 29 `vco` mismatches are unit-scaled
`w_um`/`a`/`p` on the custom `cap_cmomi`/resistor classes, paired-net name
conflicts (`XBIAS_dega` vs `BIAS_DEGA`) and extracted-vs-nominal `r`.
Running the current flow at 0.6.0 is not a route (`mom_cap_reference`
needs klayout-tools#2334). Filed as #646 with the reproduction; not worked
around here. Consequence for this record: `4.analog`, `2.*`, `4.digital`,
item 3, `7.digital`, `11.digital` and `STALE_PENDING` are untouched, and
the tier report is not regenerated.

A second, smaller obstacle for the eventual move is recorded in #646 too:
klt writes `os.path.realpath` of its input, so `klt pex` on a
`record_store.py`-deduplicated record (symlinked GDS) records
`layout.path = …/reports/objects/<sha256>`, which the gate's path check
rejects today. The envelope in §4 carries that spelling.

## 7. Not delivered: the 640 MHz schematic-vs-extracted comparison

#519 asks for N=64 and N=127 at `mos_tt`/27 C/3.3 V and `mos_tt`/125 C/3.3 V
on the repaired schematic and on the extraction of the new routed GDS,
scored with the `sg13cmos5l-divider-max-frequency` collector. Not run.
What it needs, so the next step does not re-derive it:

- The extracted leg must be the **PEX** netlist (with parasitics). The
  layout record's `pll_divider_chain.extracted.spice` is the device-level
  LVS extraction (`X$` devices only, 0 `R$`/`C$`), and `run-klt-pex.sh`
  writes `pll_divider_chain.pex.spice` into a `mktemp -d` it deletes.
  Run `klt pex --extract-only` on the routed GDS with the runner's deck,
  top and `--pins` list. Keep the output netlist. In extract-only mode,
  klt 0.8.0 reports `not_checked` (exit 4) because it skips measurement.
  The archived extraction declares these 12 ports in order.

  ```spice
  .SUBCKT pll_divider_chain CKIN CKIN_VCO DIVOUT FB P0 P1 P2 P3 P4 P5 VDD_DIV VSS
  ```

- Include the PEX netlist in the self-contained DUT snapshot. This wrapper
  exposes the max-frequency deck's `divider_chain` interface.

  ```spice
  .subckt divider_chain CKIN CKIN_VCO P0 P1 P2 P3 P4 P5 FB DIVOUT VDD_DIV VSS
  Xpex CKIN CKIN_VCO DIVOUT FB P0 P1 P2 P3 P4 P5 VDD_DIV VSS pll_divider_chain
  .ends divider_chain
  ```

  Map each extracted-leg `.ic` through the wrapper to the corresponding
  internal PEX node. For example, the schematic's `v(xdiv.xd0.xdffq.m)`
  becomes `v(xdiv.xpex.XD0_XDFFQ_M)`. Apply the same mapping to the other
  latch states. Tie the PEX global `vsubs` to 0 V, the same bias the
  max-frequency deck applies to `sub!`.

From the repository root, set `PINNED_PDK` to the pinned `ihp-sg13cmos5l`
tree, `EXTRACTED_DUT` to the repo-relative path of that snapshot, and
`OUT` to a fresh comparison directory. Render the same four coarse-grid
units in each leg's own directory.

```sh
bench=sim/sg13cmos5l-divider-max-frequency
units=n64_mos_tt_27c_3v3_f0640,n127_mos_tt_27c_3v3_f0640,n64_mos_tt_125c_3v3_f0640,n127_mos_tt_125c_3v3_f0640
python3 -I "$bench/testbench/gen_maxfreq_requests.py" --pinned-pdk "$PINNED_PDK" \
  --dut-snapshot "$bench/netlist-snapshots/divider_chain_repaired.spice" \
  --outdir "$OUT/schematic" coarse --units "$units"
python3 -I "$bench/testbench/gen_maxfreq_requests.py" --pinned-pdk "$PINNED_PDK" \
  --dut-snapshot "$EXTRACTED_DUT" --outdir "$OUT/extracted" coarse --units "$units"
```

Submit each leg's `coarse.request.json` with `klt sim --backend batch
--wait-for-capacity 600`. Score each report with `collect_maxfreq.py
--phase coarse`, using that leg's generator directory for `--manifestdir`
and a separate `--outdircorners` for its results. Require an `exact`
verdict for every point on both legs. Each needs at least four settled FB
periods, with exactly N rising CKIN edges in every half-open interval
`[FB rise, next FB rise)`. A hot N=127 count of 126 fails even if both
legs agree. Archive the requests, decks, per-period counts, tool and PDK
revisions, and layout and reference hashes alongside the comparison.

## 8. Remaining steps for #519, in order

1. After the #646 LVS fix, generate a new six-block SG13CMOS5L layout
   record from the repaired design. Set `candidate` to its record directory
   and require `python3 -B manifests/check_lvs_coverage.py --record "$candidate"`
   to pass for all six blocks. The archived `20261220-143917-dab6b138`
   records the three mismatches in §6 and cannot serve as the successor.
2. Verify clean divider DRC and hash the candidate's `pll_divider_chain.gds`.
   Its extraction, matching LVS, both clean §3 ERC reads and PEX input must
   all name those bytes. Reuse the archived ERC reads only if their input
   hash matches and the supply and well-tie specs still apply. Otherwise
   regenerate them on the candidate and verify the rail and tie results in
   §3. Use the candidate GDS for the retained parasitic extraction in §7.
3. Run §7 with that extraction and the repaired schematic. Keep the divider
   in `STALE_PENDING` and withhold `4.digital`, `7.digital` and `11.digital`
   until all four points pass on both legs. Archive any failure on #519.
4. After the comparison passes, stage the promotion as one change. Point
   `4.analog` at the passing successor so `run-klt-pex.sh` selects it.
   Re-flatten the repaired divider into `dut/`, refresh its source and leg
   hashes in `leg-provenance.json`, and run the six single-corner PEX
   envelopes against that record. Resolve the #646 PEX path check so it
   accepts the candidate GDS's own object-store target (§6). Verify each
   envelope's input path and hash against its block in the successor.
5. Update `2.analog`, `2.digital`, item 3's DRC command and hash, and the
   analog citations for nominal PEX and the ERC/LVS pair to match the
   successor. Reuse analog ERC only for matching inputs. Restore
   `4.digital` with the successor LVS, `7.digital` with its passing nominal
   PEX envelope, and `11.digital` with the clean ERC and matching LVS on
   the same divider hash. Remove only the divider
   entry from `STALE_PENDING`, restore `4.digital` in the DRC gate's
   citation tuple, and have the two stale-pending tests inject the exception.
6. Regrade with `klt signoff` and confirm all three restored digital rows
   grade met. Run `manifests/check_pex_coverage.py`, `scripts/run_gates.py`
   and the `signoff.yml` tier-report byte comparison before publishing the
   promotion. If any check fails, retain the pending state.

## Conditions

- **Tools**: `klt 0.8.0` (PyPI release, `layout/requirements.txt` pin) with
  `klayout 0.30.12` pinned to match `.github/workflows/signoff.yml`, in the
  flow's own `layout/.venv`. The venv initially resolved klayout 0.30.14;
  both layout flows were re-run at 0.30.12 so every committed provenance
  block names the grading engine (GDS bytes were identical at both).
  Deck `sg13cmos5l` `sha256:5a43b8eb0e1a4c228169cd33d820bf75ca5640812587f68c07f24f4aa2a1738f`.
- **Simulator**: ngspice-47 (`/home/ubuntu/.local/bin/ngspice`), both legs
  `--backend local`, pinned to two cores (`taskset -c 0,1`) on the shared
  worker. `divider_chain` took 681 s wall, `lock_detector` 181 s.
- **PDK revisions**: `sim/README.md` pins PDK ihp-sg13cmos5l revision
  607e18d4bd9214a52575c194b4181ef449f9252f and PDK ihp-sg13g2 revision
  5cccb161f7492697cfa52eb14dc03beb00bdca9e; both trees were read from
  `/home/ubuntu/share/pdk`, a release-tarball install rather than a git
  checkout, so the revision above is the pin, not a run attestation — every
  envelope's own `provenance.pdk.version` is null (as in every committed
  envelope).
- **Host**: AWS dispatch worker, x86-64 Linux, 8 vCPU shared. Nothing
  host-wide was installed or changed; `KLT_SIM_BACKEND=batch` was exported
  by the daemon and every run here used `--backend local` (single corner).
