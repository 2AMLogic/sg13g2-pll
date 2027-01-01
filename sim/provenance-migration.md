# Item 9 provenance migration — inventory and dispositions (issue #210)

Phase 1 of the #199 campaign (Part of #182). This file classifies every
record grandfathered in `_GRANDFATHERED` /
`KNOWN_DEFECTS` (`manifests/check_testbench_coverage.py`) under the addendum
contract from #198 (`sim/README.md` § "Provenance addenda"). It also records
how today's `ihp-sg13g2` pin was established.

**The #210 inventory phase changed no evidence.** At its base all 37 records
were unresolved and item 9 was `unmet`. Execution went to the batch issues
#211–#217. The integration audit (#218, § "Integration audit") traces all
37 associations. Row 37's PDK input evidence landed under #801 and is
verified there.
The "Today's pins", "Finding" and
"Contemporaneous host evidence" sections below are the dated #210 text.

- Base: `main` @ `71d71ed04bb61c2df5c7dae9cc129af80bab97cc`, 2026-10-10.
- Inventory host: `loom-worker-1`, x86-64 Linux.
- Scope: 37 records across 15 benches. That is exactly the `_GRANDFATHERED`
  tuple, cross-checked mechanically (§ "Live verification").

## Today's pins

| Tree | Pin | How established |
|---|---|---|
| `ihp-sg13cmos5l` | `607e18d4bd9214a52575c194b4181ef449f9252f` | Unchanged from #179. The worker's `~/share/pdk/ihp-sg13cmos5l` is a clean git checkout (`git status --porcelain` empty). Its reflog has a single entry, `clone` at 2026-08-25 15:54:11 UTC, with no later checkout. |
| `ihp-sg13g2` | `5cccb161f7492697cfa52eb14dc03beb00bdca9e` | **New (this issue).** Upstream `IHP-GmbH/IHP-Open-PDK` tag `v0.3.0` (lightweight tag, commit date 2026-03-11T13:53:59Z). Verified against the worker's installed tree with a separate user-space checkout (§ "Pin verification"). |

Moved since: #731 (2026-12-25) re-pinned `ihp-sg13cmos5l` to
`f7bca32694fe3d58be0cc7d9df4b9f5db7161a14` without rerunning anything. The
68 `sg13cmos5l-*` records that cite the former pin each carry an
`old-revision` addendum (`sim/README.md`, "Provenance addenda"). That
includes the shortened checkout citation `at git 607e18d4bd92…` in
`sg13cmos5l-closed-loop-lock` RECORD-006. Its `superseded` addendum still
covers the partial rerun. The original sibling SG13G2 revision remains
unestablished.
This file's inventory, and its "today", are as of the base commit above.

The worker's `ihp-sg13g2` tree is a release-tarball install. Its
`.fetched-version` marker reads `0.3.0` (mtime 2026-08-24 23:18 UTC). It
matches `2AMLogic/klayout-tools`'s `scripts/fetch-ihp-sg13g2.sh`, which
pins `IHP_OPEN_PDK_VERSION="0.3.0"` and writes that marker. Every tracked
file's mtime is 2026-03-11 13:53, the tag's commit time as preserved by the
tarball. The only later content is the host-local additions listed below:
- `libs.tech/ngspice/osdi/*.osdi` (built 2026-08-25 13:17);
- `__pycache__/`;
- a 2026-09-09 clone of the `openems_ihp_sg13g2` submodule at `b67d46a2`.
  It is not the gitlink `e29417aa`, and ngspice never reads it.
- `klayout/python/pycell4klayout-api/source`.

`sim/sg13g2-hbt-characterization/records/RECORD-001` (#181) independently
cited the same commit, from blob-hash identity of six model files. The
verification here covers the whole tree.

Both pins are **today's reproducibility targets**. Neither is evidence of
what any individual historical record ran against. The contract keeps the
two apart: a `recovered` addendum carries the historical revision, and the
gate reports it if it differs from the pin.

## Finding: every SG13CMOS5L transistor-level record is mixed-PDK

The upstream `ihp-sg13cmos5l` repository tracks these paths as git symlinks
(mode `120000`) into the sibling `../../../../ihp-sg13g2/` tree:
- under `libs.tech/ngspice/models/`: 26 model cards, among them
  `cornerMOShv.lib`, `cornerMOSlv.lib`, `cornerMOSCAP.lib`,
  `cornerRES.lib`, `resistors_mod*.lib`, `resistors_stat.lib`,
  `sg13g2_moshv_*.lib`, `sg13g2_moslv_*.lib`, `sg13g2_moscap_*.lib`,
  `sg13g2_svaricaphv_*.lib`, `sg13g2_esd.lib`, `sg13g2_bondpad.lib`;
- under `libs.tech/ngspice/osdi/`: `psp103.osdi`, `psp103_nqs.osdi`,
  `mosvar.osdi`, `r3_cmc.osdi`.

The only real CMOS5L-owned simulation files are `cap_cmomi`/`cap_cmomf`
(`.lib` and `.osdi`), `cornerCAP.lib`, `cornerDIO.lib`, `cornerPNP.lib`,
`diodes.lib` and the `pnpMPA` cards.

Every `sg13cmos5l-*` bench with records loads at least one symlinked file:
- 11 of them load `cornerMOShv.lib`;
- the two MOM-cap benches load `r3_cmc.osdi`, and `loop-filter-momcap`
  also loads `cornerRES.lib`;
- `klt-pex-signoff` loads both through `klt`.

So all 34 SG13CMOS5L records read content from **both** trees, whatever the
slug says. In practice:

- A `recovered` addendum for any of them needs one `ADDENDUM-PDK` line per
  tree (`ihp-sg13cmos5l` *and* `ihp-sg13g2`).
- A superseding rerun in an `sg13cmos5l-*` bench could not cite its
  `ihp-sg13g2` revision until #221 added a tree-qualified comparison:
  `check_record()` compares a tree-qualified citation against that tree's pin
  from `tree_pins`. This was reproduced with a probe record outside the repo. It
  was filed as **#221** (closed 2026-10-11) and no longer blocks the rerun path of #211–#216.
- `klt` envelopes cannot carry this provenance either:
  `provenance.pdk.version` is `null` for git-checkout and tarball installs,
  and the sibling tree is not named. Filed upstream as
  `2AMLogic/klayout-tools#3070`.

### `schmitt_rewire` (explicit mixed-PDK evidence)

`sg13cmos5l-lock-detector-window/corners/schmitt_rewire.csv` is written by
`testbench/run_schmitt_rewire.sh`. That script requires `PDK_ROOT` to hold
both trees and loops over `(pdk, netlist)` pairs. The CSV's own `pdk`
column, counted here, splits as:

| `pdk` value | rows | DUT netlist |
|---|---|---|
| `ihp-sg13cmos5l` | 54 | `design/sg13cmos5l/netlist/lock_detector.spice` (`schmitt_hv`) |
| `ihp-sg13g2` | 54 | `design/netlist/lock_detector.spice` (`schmitt_hv`) |

The only record consuming it is
`sg13cmos5l-lock-detector-window/records/RECORD-003-hysteresis-fix.md` (#66),
in its 108-row "measured on both PDKs" table. For that record the slug is
wrong twice:
- the 54 `ihp-sg13cmos5l` rows still read `ihp-sg13g2` model cards through
  the symlinks;
- the other 54 rows are pure `ihp-sg13g2` runs (`PDK=ihp-sg13g2`, OSDI from
  that tree).

Its addendum, recovered or superseding, has to account for both arms
separately. `schmitt_crowbar_variants.csv` (RECORD-004, 180 rows) is
`ihp-sg13cmos5l`-only by its `pdk` column, but it is still mixed through
the symlinks.

Mixed-PDK claims that are *not* in a `pdk` column:
- `sg13g2-divider-repair-reverification/RECORD-001` transfers the
  non-re-run stages' numbers from the CMOS5L-tree campaign
  (`sg13cmos5l-divider-nrange-retiming/RECORD-003`), on a `cmp`
  byte-identity argument.
- `sg13g2-vco-kvco-table/RECORD-001` only *compares* against the CMOS5L
  table and does not depend on it.

## Contemporaneous host evidence available

| Id | Evidence | Applies to |
|---|---|---|
| E1 | `loom-worker-1` Claude Code session transcripts under `~/.claude/projects/-home-ubuntu-GitHub-sg13g2-pll/`. Sessions `b1b5d53a…` (subagent `a7138a92…`) and `d62d0f84…` (subagent `a8f933b5…`) show the record's runs executing in `.loom/worktrees/issue-159` with `PDK_ROOT=/home/ubuntu/share/pdk PDK=ihp-sg13cmos5l`, between 2026-10-08T23:31Z and 2026-10-09T00:36Z. `ngspice --version` in the same session printed `ngspice-46`. On this host `~/.local/bin/ngspice` is still ngspice-46 and `/usr/bin/ngspice` is ngspice-42. The CMOS5L reflog (one clone, 2026-08-25) and the `ihp-sg13g2` tree state above both predate the run. **Not durable:** the transcripts exist only on this host and are not committed. #211 must quote the relevant lines, with the file hashes, in the addendum's evidence. | `sg13cmos5l-closed-loop-real-divider/RECORD-001` |
| E2 | The record's own bytes. Its "Tooling" section cites `~/share/pdk/ihp-sg13cmos5l` at git `607e18d4bd92…`, a 12-hex prefix consistent with the pin. It also cites OSDI sha256 prefixes `psp103` `2e4299c4…`, `psp103_nqs` `839b1644…`, `mosvar` `25e64a37…`, `r3_cmc` `4fead17b…`, "symlinked from the sibling `ihp-sg13g2` tree". All four equal the objects in `loom-worker-1`'s `ihp-sg13g2/libs.tech/ngspice/osdi/` today. The **`ihp-sg13g2` half is weaker.** The record hashes only the compiled OSDI objects, not the `ihp-sg13g2` model cards (`cornerMOShv.lib` etc.). Tying those to `v0.3.0` relies on the OSDI objects being host builds that sit in the `v0.3.0` tarball tree. #211 must decide whether that is enough, and otherwise supersede. | `sg13cmos5l-closed-loop-lock/RECORD-006` |
| — | Nothing else. 33 records were committed 2026-08-29 … 2026-09-23, before the oldest transcript on this host (2026-10-03). The transcripts here contain no producing run for the later `lock-detector-window/RECORD-005` (2026-10-03) or `klt-pex-signoff/RECORD-001` (2026-10-08). No PR body carries a `host=` provenance marker. Of the 35, 22 name "x86-64 Linux" or a `/home/ubuntu` Linux worker, but not *which* worker. Workers receive `~/share/pdk` by tar copy from a sibling (`2AMLogic/2am` `infra/aws/loom-worker/new-worker.md` § PDKs), so worker-1's state is evidence about worker-1 only. 9 records ran (wholly or partly) on an arm64 macOS host whose trees are unknown, and 4 name no host. | the other 35 |

Recovery is still possible for an x86-64 "superseded" row if an operator
produces, from the *producing* worker, a transcript or log of the run plus
that worker's PDK reflog and tree state. That record would then move to
`recovered`. Without it, the honest disposition is a superseding rerun.

## Inventory (37 records)

Legend:
- **Scope**: `N` means one PVT point, local single runs allowed by host
  policy. `G` means a multi-corner grid, which must go through the
  `klt sim` batch fleet.
- **PDK tree(s) read**: `cmos5l + g2 (symlinked)` means `ihp-sg13cmos5l`
  with its model cards and/or OSDI resolved into `ihp-sg13g2` (see above).
- **Evidence consumers**: from `git grep` of the record's file name at
  base. Duplicate file names are filtered by slug. The gate's own
  `_GRANDFATHERED` list and the record itself are excluded.
  - `src` = `characterization/sources.json`
  - `sum` = `characterization/SUMMARY.md`
  - `base` = `characterization/records_baseline.json`
  - `spec` = `spec/target-spec.md`
  - `prop` = `docs/chipalooza/challenge-6-proposal.md`
  - `DR-NNN` = `spec/decision-records/`
  - a bare `RECORD-NNN` = another record in the same bench
- **Disposition**: `recovered` means historical provenance is recoverable
  from evidence E1/E2. "Candidate" means the batch must still verify it
  and write the addendum. `superseded` means a new same-bench rerun that
  cites the original, carries the current pins, and replaces the evidence
  claim.

| # | Record (`sim/`-relative) | Added | Scope | PDK tree(s) read | Contemporaneous host evidence | Evidence consumers | Disposition | Batch |
|---|---|---|---|---|---|---|---|---|
| 1 | `sg13cmos5l-closed-loop-lock/records/RECORD-001-closed-loop-lock-spur-power.md` | `1da08d7` 2026-08-30 | N, multi-run | cmos5l + g2 (symlinked) | arm64 macOS (host/tree unknown) | base, prop, spec | superseded | #211 |
| 2 | `sg13cmos5l-closed-loop-lock/records/RECORD-002-pfd-reset-parity-root-cause.md` | `65e2cb6` 2026-08-30 | N, multi-run | cmos5l + g2 (symlinked) | arm64 macOS (host/tree unknown) | base, design/sg13cmos5l/pfd.sch, prop | superseded | #211 |
| 3 | `sg13cmos5l-closed-loop-lock/records/RECORD-003-pfd-reset-fix-closed-loop-rerun.md` | `d633b9d` 2026-08-30 | N, multi-run | cmos5l + g2 (symlinked) | x86-64 Linux, `~/share/pdk`; worker not named | base, prop | superseded | #211 |
| 4 | `sg13cmos5l-closed-loop-lock/records/RECORD-004-icp-mismatch-phase-error-diagnostic.md` | `f38b0ee` 2026-08-30 | N, multi-run | cmos5l + g2 (symlinked) | arm64 macOS (host/tree unknown) | base | superseded | #211 |
| 5 | `sg13cmos5l-closed-loop-lock/records/RECORD-005-cascbias-real-cp-static-phase-error-rerun.md` | `f54b9ef` 2026-08-30 | N | cmos5l + g2 (symlinked) | x86-64 Linux, `~/share/pdk`; worker not named | sum, src, prop | superseded | #211 |
| 6 | `sg13cmos5l-closed-loop-lock/records/RECORD-006-cp-dynamic-charge-term-diagnostic.md` | `41699d8` 2026-10-08 | N, multi-run | cmos5l + g2 (symlinked) | x86-64 Linux shared worker; **record cites** cmos5l `607e18d4bd92` and OSDI sha256 prefixes that match worker-1 today | base, spec | superseded (E2 failed validation, #224; partial rerun landed, #239: ADDENDUM-006 -> RECORD-013, `control_probe` + `ideal_dump` only) | #211 |
| 7 | `sg13cmos5l-closed-loop-real-divider/records/RECORD-001-repaired-divider-in-loop-nominal.md` | `33fd583` 2026-10-09 | N | cmos5l + g2 (symlinked) | **loom-worker-1**, 2026-10-08/09 session transcripts (E1) | sum, src, sim/README, spec | recovered (E1 validated, #224: ADDENDUM-001) | #211 |
| 8 | `sg13cmos5l-cp-icp-trim/records/RECORD-001-icp-trim-and-mismatch.md` | `b37918d` 2026-08-30 | G | cmos5l + g2 (symlinked) | x86-64 Linux, `~/share/pdk`; worker not named | base, prop, spec | superseded | #212 |
| 9 | `sg13cmos5l-cp-icp-trim/records/RECORD-002-cascode-bias-mismatch-remeasure.md` | `f54b9ef` 2026-08-30 | G | cmos5l + g2 (symlinked) | x86-64 Linux, `~/share/pdk`; worker not named | sum, src, prop, spec | superseded | #212 |
| 10 | `sg13cmos5l-cp-icp-trim/records/RECORD-003-issue83-finetrim-icp.md` | `e54bd37` 2026-08-30 | G (targeted) | cmos5l + g2 (symlinked) | x86-64 Linux, `~/share/pdk`; worker not named | sum, src, prop, sg13cmos5l-loop-bandwidth-pm/RECORD-003, DR-007, spec | superseded | #212 |
| 11 | `sg13cmos5l-cp-icp-trim/records/RECORD-004-issue79-finetrim-icp.md` | `a724ddd` 2026-08-30 | G (targeted) | cmos5l + g2 (symlinked) | arm64 macOS (host/tree unknown); cap_cmom* rebuilt locally | sum, src, prop, sg13cmos5l-loop-bandwidth-pm/RECORD-004, DR-008, spec | superseded | #212 |
| 12 | `sg13cmos5l-divider-nrange-retiming/records/RECORD-001-nrange-retiming-margin.md` | `1d824d3` 2026-08-30 | G | cmos5l + g2 (symlinked) | not stated; `~/share/pdk` | base, prop | superseded | #212 |
| 13 | `sg13cmos5l-divider-nrange-retiming/records/RECORD-002-pdk-root-token-fix-reverification.md` | `b8a14c8` 2026-08-30 | G (partial re-run) | cmos5l + g2 (symlinked) | Linux worker, `/home/ubuntu/share/pdk`; worker not named | base | superseded | #212 |
| 14 | `sg13cmos5l-divider-nrange-retiming/records/RECORD-003-divider-repair-reverification.md` | `a95a887` 2026-09-22 | G | cmos5l + g2 (symlinked) | Linux worker, `/home/ubuntu/share/pdk`; worker not named | sum, src, prop, sg13g2-divider-repair-reverification/RECORD-001, spec | superseded (rerun landed, #233: ADDENDUM-001 -> RECORD-004; same logic outcomes) | #212 |
| 15 | `sg13cmos5l-klt-pex-signoff/records/RECORD-001-klt-pex-nominal-envelopes.md` | `e56e14a` 2026-10-08 | N, 5 blocks | cmos5l + g2 (symlinked); envelope `pdk.version` is null | not stated; klt 0.6.0 envelopes | sum, src, spec | superseded (rerun landed, #255: ADDENDUM-001 -> RECORD-003, all 5 blocks, old-layout nominal only) | #213 |
| 16 | `sg13cmos5l-lock-detector-window/records/RECORD-001-window-hysteresis-chatter.md` | `db36732` 2026-08-30 | G | cmos5l + g2 (symlinked) | x86-64 Linux, `~/share/pdk`; worker not named (arm64 verification of a fix also mentioned) | base, design/README.md, prop, sim/PORTING-osdi-host-arch.md | superseded (rerun landed, #327: ADDENDUM-004 -> RECORD-009, full 92-point grid; **resolved**) | #213 |
| 17 | `sg13cmos5l-lock-detector-window/records/RECORD-002-resized-window-hysteresis-chatter.md` | `07e1866` 2026-08-30 | G | cmos5l + g2 (symlinked) | arm64 macOS (host/tree unknown) | base, design/README.md, design/sg13cmos5l/delaywin_hv.sch, design/sg13cmos5l/lock_detector.sch | superseded (rerun landed, #328: ADDENDUM-005 -> RECORD-010, full grid; **resolved**) | #213 |
| 18 | `sg13cmos5l-lock-detector-window/records/RECORD-003-hysteresis-fix.md` | `a595772` 2026-08-30 | G | cmos5l + g2 (symlinked); **plus the explicit `ihp-sg13g2` arm of `schmitt_rewire.csv`** | x86-64 Linux, `~/share/pdk`; worker not named | base, design/README.md, design/sg13cmos5l/lock_detector.sch, design/sg13cmos5l/schmitt_hv.sch, DR-006, spec | superseded (rerun landed, #329: ADDENDUM-002 -> RECORD-007, `schmitt_rewire` grid only; **resolved**) | #213 |
| 19 | `sg13cmos5l-lock-detector-window/records/RECORD-004-crowbar-current-mitigation.md` | `36e4bae` 2026-08-31 | G | cmos5l + g2 (symlinked) | x86-64 Linux, `~/share/pdk`; worker not named | sum, src, design/README.md, manifests/test_check_spec_citations.py, sim/README, spec | superseded (rerun landed, #331: ADDENDUM-003 -> RECORD-008, `run_schmitt_crowbar.sh` 180-point grid on the batch fleet; RECORD-004's closed-loop/ladder evidence not rerun) | #213 |
| 20 | `sg13cmos5l-lock-detector-window/records/RECORD-005-rpu-body-on-vss.md` | `3fd7967` 2026-10-03 | N | cmos5l + g2 (symlinked) | x86-64 Linux, `~/share/pdk`; worker not named; `/home/ubuntu/.local/bin/ngspice` | sum, src, prop, layout/sg13cmos5l-pll/README.md, spec | superseded (rerun landed, #256: ADDENDUM-001 -> RECORD-006, nominal only; full-PVT grid landed as RECORD-011 with two disclosed gaps, #139 closed; **resolved**) | #213 |
| 21 | `sg13cmos5l-loop-bandwidth-pm/records/RECORD-001-loop-bandwidth-phase-margin.md` | `b37918d` 2026-08-30 | G | cmos5l + g2 (symlinked) | x86-64 Linux, `~/share/pdk`; worker not named | sum, src, design/README.md, prop | superseded | #214 |
| 22 | `sg13cmos5l-loop-bandwidth-pm/records/RECORD-002-icp-input-refresh.md` | `f54b9ef` 2026-08-30 | G | cmos5l + g2 (symlinked) | x86-64 Linux, `~/share/pdk`; worker not named | sum, src, sg13cmos5l-cp-icp-trim/RECORD-002 | superseded | #214 |
| 23 | `sg13cmos5l-loop-bandwidth-pm/records/RECORD-002-r1-resize-full-fref-range.md` | `ffec56a` 2026-08-30 | G | cmos5l + g2 (symlinked) | x86-64 Linux, `~/share/pdk`; worker not named | sum, src, prop, sg13cmos5l-cp-icp-trim/RECORD-003, sg13cmos5l-cp-icp-trim/RECORD-004, sim/sg13cmos5l-cp-icp-trim/testbench/run_issue79_finetrim.sh, sim/sg13cmos5l-cp-icp-trim/testbench/run_issue83_finetrim.sh, RECORD-003, RECORD-004, sim/sg13cmos5l-loop-bandwidth-pm/testbench/run_issue79_finetrim.sh, sim/sg13cmos5l-loop-bandwidth-pm/testbench/run_issue83_finetrim.sh, DR-007, DR-008, spec | superseded | #214 |
| 24 | `sg13cmos5l-loop-bandwidth-pm/records/RECORD-003-issue83-close-band00-mid-fref4p5-pm-gap.md` | `e54bd37` 2026-08-30 | G (targeted) | cmos5l + g2 (symlinked) | x86-64 Linux, `~/share/pdk`; worker not named | sum, src, prop, sg13cmos5l-cp-icp-trim/RECORD-003, DR-007, spec | superseded (#320, ADDENDUM-009 → RECORD-014. Slow passes at 359.240 kHz and 49.973° on the pinned models with the original pump current (#231)) | #214 |
| 25 | `sg13cmos5l-loop-bandwidth-pm/records/RECORD-004-issue79-close-band00-low-fref4p5-pm-gap.md` | `a724ddd` 2026-08-30 | G (targeted) | cmos5l + g2 (symlinked) | arm64 macOS (host/tree unknown); cap_cmom* rebuilt locally | sum, src, prop, manifests/test_check_spec_citations.py, sg13cmos5l-cp-icp-trim/RECORD-004, DR-008, spec | superseded (#320, ADDENDUM-010 → RECORD-015. All three bundles pass on the pinned models and reproduce the original figures. A broker-model comparison fails fast PM and slow crossover) | #214 |
| 26 | `sg13cmos5l-loop-filter-momcap/records/RECORD-001-rc-corner-momcap-sensitivity.md` | `fac4e4a` 2026-08-30 | G | cmos5l + g2 (symlinked) (`cornerRES.lib`, `r3_cmc.osdi`) | not stated; `~/share/pdk` | base, design/README.md, prop, sim/sg13cmos5l-loop-filter-momcap/corners/matrix.md | superseded | #214 |
| 27 | `sg13cmos5l-loop-filter-momcap/records/RECORD-002-r1-resize-momcap.md` | `ffec56a` 2026-08-30 | G | cmos5l + g2 (symlinked) (`cornerRES.lib`, `r3_cmc.osdi`) | x86-64 Linux, `~/share/pdk`; worker not named | sum, src, sim/sg13cmos5l-loop-filter-momcap/corners/matrix.md, spec | superseded | #214 |
| 28 | `sg13cmos5l-postlayout-pex-pvt/records/RECORD-001-postlayout-pex-pvt-vco-and-cp.md` | `d5355e1` 2026-09-19 | G, PEX | cmos5l + g2 (symlinked) | x86-64 Linux, `~/share/pdk`; worker not named; klt 0.4.0 | sum, src, prop, sim/sg13cmos5l-postlayout-pex-pvt/README.md, spec | superseded (rerun landed, #323: ADDENDUM-001 -> RECORD-005, rebuilt from `d5355e1` and re-extracted, 21 klt sim requests on the batch fleet; vco, cp `up`/`dn` and RC attribution reproduce to within ~3 %, cp `both`-state rows do not, cp operating-point method disclosed) | #215 |
| 29 | `sg13cmos5l-postlayout-pex-pvt/records/RECORD-002-floorplan-aware-vco-route.md` | `ff8b653` 2026-09-21 | G, PEX | cmos5l + g2 (symlinked) | x86-64 Linux, `~/share/pdk`; worker not named; klt `729ee531e176` | sum, src, prop, sim/sg13cmos5l-postlayout-pex-pvt/README.md, spec | superseded (rerun landed, #324: ADDENDUM-003 -> RECORD-007; reproduces the original, no figure replaced, consumers unchanged) | #215 |
| 30 | `sg13cmos5l-postlayout-pex-pvt/records/RECORD-003-postlayout-pex-pvt-pfd-and-lock-detector.md` | `07751ca` 2026-09-21 | G, PEX | cmos5l + g2 (symlinked) | x86-64 Linux **and** arm64 macOS (re-measured on both) | sum, src, prop, sim/sg13cmos5l-postlayout-pex-pvt/README.md | superseded (rerun landed, #325: ADDENDUM-002 -> RECORD-006, `run_pfd.sh` and `run_lock_detector.sh` rerun unmodified through a deck-replay bridge on the batch fleet; schematic arm, `reflead` rows, 101/102 window-control points and capacitor rows reproduce, `fblead` mode inversion, resistor extraction, ladder classes and window deviation magnitude do not, first two PDK-tree attributed) | #215 |
| 31 | `sg13cmos5l-postlayout-pex-pvt/records/RECORD-004-postlayout-pex-pvt-loop-filter-and-divider-chain.md` | `bd62f15` 2026-09-23 | G, PEX | cmos5l + g2 (symlinked) | x86-64 Linux, `~/share/pdk`; worker not named (8-core) | sum, src, prop, sim/sg13cmos5l-postlayout-pex-pvt/README.md | superseded (rerun landed, #326: ADDENDUM-004 -> RECORD-008, loop-filter and divider-chain runners on the batch fleet; divider N reproduces, loop-filter absolute R1 does not, PDK-tree attributed) | #215 |
| 32 | `sg13cmos5l-vco-decap-momcap/records/RECORD-001-decap-momcap-sensitivity.md` | `fac4e4a` 2026-08-30 | G | cmos5l + g2 (symlinked) (`r3_cmc.osdi`) | not stated; `~/share/pdk` | base, design/README.md, prop, sim/sg13cmos5l-vco-decap-momcap/corners/matrix.md, spec | superseded | #216 |
| 33 | `sg13cmos5l-vco-duty-cycle/records/RECORD-001-duty-cycle-and-vco-current.md` | `b37918d` 2026-08-30 | G | cmos5l + g2 (symlinked) | x86-64 Linux, `~/share/pdk`; worker not named | base, prop, manifests/test_check_spec_citations.py, spec | superseded (rerun landed, #317: ADDENDUM-001 -> RECORD-002; not byte-identical, 31/300 below 45 %) | #216 |
| 34 | `sg13cmos5l-vco-kvco-table/records/RECORD-001-kvco-band-code-table.md` | `db5ec6a` 2026-08-29 | G | cmos5l + g2 (symlinked) | arm64 build host (cap_cmom* failed to load); x86-64 also named | sum, src, prop, sim/sg13cmos5l-divider-nrange-retiming/testbench/tb_div_retime.sp.tmpl, DR-005, spec | superseded (rerun landed, #318: ADDENDUM-001 -> RECORD-002, full 60-point grid on the batch fleet but on the **pinned** tree, staged per deck; byte-identical, no consumer re-pointed) | #216 |
| 35 | `sg13g2-divider-repair-reverification/records/RECORD-001-divider-repair-reverification.md` | `e643c39` 2026-09-23 | G (partial; rest transferred) | g2 (fresh runs) + **cmos5l-tree results transferred** from `sg13cmos5l-divider-nrange-retiming/RECORD-003` | Linux worker, `/home/ubuntu/share/pdk`; worker not named | sum, src, spec | superseded (rerun landed, #235: ADDENDUM-001 -> RECORD-002, opconv/hold/func on the batch fleet; transferred CMOS5L setup/retime evidence excluded, owed to #233) | #217 |
| 36 | `sg13g2-lock-detector-window/records/RECORD-001-resized-window-hysteresis-chatter.md` | `40b020e` 2026-08-31 | G | g2 | x86-64 Linux, 8 cores, `~/share/pdk/ihp-sg13g2`; worker not named | sum, src, design/README.md, sim/README, sim/sg13g2-lock-detector-window/README.md, sim/sg13g2-lock-detector-window/corners/matrix.md, spec | superseded (rerun landed, #236: ADDENDUM-001 -> RECORD-002, full reported matrix on the batch fleet, byte-identical; sizing sweeps not rerun) | #217 |
| 37 | `sg13g2-vco-kvco-table/records/RECORD-001-kvco-band-code-table.md` | `b3031f6` 2026-09-09 | G | g2 | arm64 macOS (host/tree unknown) | sum, src, manifests/test_check_spec_citations.py, spec | Superseded addendum landed. Replacement inputs verified (ADDENDUM-002). | #237 under #217 |

Totals:
- 1 `recovered`: #7 (E1 validated, ADDENDUM-001). #6 (E2) failed validation
  and is `superseded`.
- 36 `superseded` addenda.
- Every one of the 34 `sg13cmos5l-*` rows is mixed-PDK.
- #18 also carries the explicit `ihp-sg13g2` `schmitt_rewire` arm.
- #35 transfers CMOS5L-tree results.

## Candidate validation outcomes (issue #224)

- **Row 7, `sg13cmos5l-closed-loop-real-divider/RECORD-001`: E1 validated.**
  `ADDENDUM-001-provenance-recovered.md` quotes the producing-run commands,
  the in-session `ngspice-46` banner and the tree-state evidence, with
  transcript hashes. The `rerun168` ngspice-47 divider-speed logs are
  explicitly outside its scope.
- **Row 6, `sg13cmos5l-closed-loop-lock/RECORD-006`: E2 failed validation.
  No addendum is written; disposition is now `superseded`.** The OSDI hashes
  and the `607e18d4bd92` prefix do match `loom-worker-1` today, but that is
  the record's own bytes checked against today's tree, not contemporaneous
  evidence:
  - The record was committed 2026-10-08T23:36Z, before the oldest transcript
    on this host (2026-10-08T23:29Z start; the first mention of its `cpdiag_*`
    artifacts is 2026-10-09T00:40Z, a later reader). There is no producing
    session, so the host cannot be tied to `loom-worker-1`.
  - Its tool is `ngspice-47` from a `/tmp/b209-ngs` scratch build. That
    binary no longer exists on this host, so the cited sha256 `825bee45...`
    cannot be checked.
  - The record never names the `ihp-sg13g2` revision, and hashes only four
    compiled OSDI objects, not the model cards it also read.
  Recovering from this would be inferring the revision from today's
  install, which the contract forbids. Follow-up: a superseding rerun in
  `sg13cmos5l-closed-loop-lock` (single nominal diagnostic; the multi-run
  variants must go through `klt sim`), which was blocked on #221 because it
  must cite the `ihp-sg13g2` revision.
  **Update (#239):** the rerun landed as `RECORD-013-cp-dynamic-charge-term-rerun-pinned.md`
  with `ADDENDUM-006-record-006-superseded.md` (`superseded`). Coverage is
  partial by design: `control_probe` and `ideal_dump` (closed loop and
  open-loop pulse bench) were rerun locally; the remaining variants were
  submitted to the batch fleet and refused by its instance cap
  (`BATCH_MAX_CONCURRENT_INSTANCES=8`) and are recorded as not rerun.
- **Row 20, `sg13cmos5l-lock-detector-window/RECORD-005`: resolved by rerun
  (#256).** `ADDENDUM-001-record-005-superseded.md` ->
  `RECORD-006-rpu-body-on-vss-rerun-pinned.md` (`superseded`; no recovery of
  the original environment). The nominal single corner was rerun with both
  PDK pins, ngspice-46 and klt 0.7.1.dev256 on `loom-worker-3`, against the
  frozen DUT snapshot — byte-identical to the producing revision (`3fd7967`),
  so no reconstruction was needed — through `run_rerun256.sh` (`run.sh` with
  the output suffix changed only; the one drift since `3fd7967`,
  `testbench/gen_ladder.py` -> `sim/tools/gen_lock_ladder.py`, is a file
  relocation). All seven outputs reproduce RECORD-005's committed
  `*_bodyfix_nominal.*` set byte-identically. Scope is nominal-only, same as
  the original: the full-PVT grid subsequently ran as `RECORD-011` (#139 closed), and no consumer was
  changed because no figure was replaced.

- **Row 35, `sg13g2-divider-repair-reverification/RECORD-001`: resolved by rerun
  (#235).** `ADDENDUM-001-record-001-superseded.md` ->
  `RECORD-002-divider-repair-reverification-rerun-pinned.md` (`superseded`; no
  recovery of the original environment). The `opconv`, `hold` and `func`
  stages were re-measured as `klt sim` requests on the batch fleet (23 jobs,
  ngspice-46, runner klt 0.9.0, `ihp-sg13g2` repo pin 5cccb161 — the runner's
  PDK stamp was unreadable, so the fleet-side revision is not observed)
  against the unchanged frozen snapshot, after a one-corner probe
  (`klt-sim-1bf42451d437`). All rows shared with RECORD-001's CSVs reproduce;
  `reltol=0.005` collapses at both probe corners (kept as failed corners).
  RECORD-001's transferred CMOS5L `setup`/`retime` evidence is not re-measured
  and is excluded from the new claim (replacement owed to #233). No consumer
  figure was re-pointed (sources.json only lists RECORD-002).

- **Row 14, `sg13cmos5l-divider-nrange-retiming/RECORD-003`: resolved by rerun (#233).**
  `ADDENDUM-001-record-003-superseded.md` ->
  `RECORD-004-divider-repair-reverification-rerun-pinned.md` (`superseded`; no
  recovery of the original environment). All five stages were rerun on the klt
  batch fleet as 76 pre-composed decks (`testbench/gen_rerun233_requests.py`,
  the same templates and matrices as `run.sh`) against the frozen DUT snapshot,
  byte-identical to the producing revision (`a95a887`). The fleet worker exposes
  no git revision; its OSDI objects and `cornerMOShv.lib` are sha256-identical
  to the pinned trees (the record says so and claims no more). 20/20 divide
  ratios exact and 9/9 hold as originally; analog values differ only in the last
  printed digit; the `reltol=5e-3` arms fail as originally. RECORD-001/002
  (broken DUT) are not part of this and stay grandfathered. No consumer changed.

- **Row 17, `sg13cmos5l-lock-detector-window/RECORD-002`: resolved by rerun
  (#328).** `ADDENDUM-005-record-002-superseded.md` ->
  `RECORD-010-resized-window-hysteresis-chatter-rerun-batch.md` (`superseded`).
  The full grid was rerun as `klt sim` batch deck-list requests (probe
  `klt-sim-2b9efd5902c3`; phases `klt-sim-332a5a5443e3`, `-93491bd10e67`,
  `-de093cb26886`; runner klt 0.9.0, ngspice-46) against the DUT at `07e1866`
  (frozen snapshot, byte-identical). Window, Schmitt and C reproduce; `rhigh` R
  is 4.5-8.7 % lower; 17 of 18 ladder corners converge (one fails with an
  ngspice timestep error under every solver setting, retained as an NA row) and
  one corner's assert threshold differs. Runner PDK revision unverified
  (klayout-tools#5318, #3462). No consumer was changed.

- **Row 18, `sg13cmos5l-lock-detector-window/RECORD-003`: resolved by rerun
  (#329).** `ADDENDUM-002-record-003-superseded.md` ->
  `RECORD-007-hysteresis-fix-rerun-pinned.md` (`superseded`). The
  `schmitt_rewire` grid (108 rows, cmos5l and explicit `ihp-sg13g2` arms
  reported separately) was rerun as 12 `klt sim` batch requests (probe
  `klt-sim-5a775113a446`, runner klt 0.9.0, ngspice-46) on DUT netlists
  reconstructed from `a595772`. Three arms reproduce exactly; the
  cmos5l-rewired arm differs by up to ~2 mV per trip point. The runner's PDK
  revision is unverified (stamp unreadable; klayout-tools#5318, #3462). No
  consumer was changed.

- **Row 16, `sg13cmos5l-lock-detector-window/RECORD-001`: resolved by rerun
  (#327).** `ADDENDUM-004-record-001-superseded.md` ->
  `RECORD-009-window-hysteresis-chatter-rerun-pinned.md` (`superseded`). The
  full 92-point grid was rerun as three `klt sim` batch deck-list requests
  (probe `klt-sim-1a2d7ff81cdd`; runner klt 0.9.0, ngspice-46) on files
  reconstructed from `db36732` via `batch_grid_db36732.py`. Window, Schmitt,
  tstep and C values are byte-identical; 92/92 chatter and 0.219-0.409 ns
  reproduce; R(XRPU) is 4-9 % lower (PDK `rhigh` drift) and one ladder
  threshold shifts a step. Runner PDK revision unverified. No consumer was
  changed.

- **Row 34, `sg13cmos5l-vco-kvco-table/RECORD-001`: resolved by a fleet
  rerun on the pinned tree (#318).** `ADDENDUM-001-record-001-superseded.md`
  -> `RECORD-002-kvco-band-code-table-rerun-pinned.md` (`superseded`; no
  recovery of the original environment). The full 60-point grid ran as one
  `klt sim` deck-list request on the batch fleet (job `klt-sim-9c012bb4ecf5`,
  ngspice-47 on the worker, runner klt 0.9.0; single-unit pre-probe
  `klt-sim-58490b6bd691`), and **all 60 `period_s` values are byte-identical**
  to the committed `corners/results.csv`, so RECORD-001's table, its
  band-selection and Kvco-nonconstancy findings and its 1562.0 MHz
  top-of-band figure stand and no consumer was re-pointed.
  Unlike the other fleet reruns in this campaign, the cited revisions here are
  **the bytes that ran, not a repo pin taken on trust for a worker whose tree
  `klt` reports as unstamped**: the fleet image's CMOS5L tree
  is the unpinned `f7bca326`, so the pinned `607e18d4` checkout's corner-library
  closure and OSDI objects were staged per deck through `klt sim`'s deck-list
  preservation contract (relative `.lib`/`.include`/`pre_osdi` targets ship
  from the submitting host). Every unit's `host_resolved` list is empty and
  all 60 share one staged-include hash set; all 12 staged libraries resolve
  into the `ihp-sg13g2` `5cccb161` tree through the CMOS5L checkout's own
  symlinks. This is the route the sibling attempt under #320 lacked, and it
  does **not** substitute for the pinned-vs-`f7bca326` comparison owed to
  #250/#218. 14 of 60 units needed dynamic gmin stepping (disclosed, all
  exit 0, all byte-identical). Device coverage is explicitly **not** claimed
  identical to the original: a separate probe (`klt-sim-a8b56f40dc7e`) shows
  both pinned `cap_cmom*` OSDI objects load on the x86-64 worker and the
  snapshot's own `XCDECAP` device simulates at 5.315078 pF, where the
  original's arm64 host could load neither, while the rerun still keeps
  `XCDECAP` stripped exactly as `run.sh` does.

- **Row 33, `sg13cmos5l-vco-duty-cycle/RECORD-001`: resolved by fleet rerun
  (#317).** `ADDENDUM-001-record-001-superseded.md` ->
  `RECORD-002-duty-cycle-and-vco-current-rerun-fleet.md` (`superseded`; no
  recovery of the original environment). All 300 grid runs plus the 8
  timestep runs went to the batch fleet as one 308-deck `klt sim` request
  (job `klt-sim-2ce90b38ce36`, ngspice-46, runner klt 0.9.0) against the frozen
  DUT snapshot. The fleet worker's PDK tree has no `SOURCES` stamp, so the
  two pins are cited as the pins, supported by identical sha256 of the six
  OSDI objects and both corner libraries on the worker; they were not read
  from the worker. The rerun does **not** reproduce RECORD-001 byte-for-byte
  (duty 43.71-51.50 % vs 43.74-51.56 %; 31 of 300 points below 45 % vs 30,
  all at -40 C; supply current within 2.2 %). The failing result is retained,
  and no consumer was re-pointed: `spec/target-spec.md` and
  `docs/chipalooza/challenge-6-proposal.md` still cite RECORD-001's figures,
  which is a spec matter for a decision record.

- **Row 15, `sg13cmos5l-klt-pex-signoff/RECORD-001`: resolved by rerun (#255).**
  `ADDENDUM-001-record-001-superseded.md` -> `RECORD-003-klt-pex-nominal-rerun-pinned.md`
  (`superseded`; no recovery of the original environment). All five blocks
  were rerun at the nominal corner on the reconstructed original inputs
  (layout `20261003-183059-dc5644a`, dut/requests from `e56e14a`) with both
  PDK pins, klt 0.7.1.dev228 and ngspice-46; every delta reproduces. Scope is
  the OLD layout record only: the current PEX envelopes (`reports/pex.*.json`,
  RECORD-002) and whole-design sign-off are not refreshed, and no consumer was
  changed because none of its figures was replaced.

- **Rows 12-13, `sg13cmos5l-divider-nrange-retiming/RECORD-001` and `RECORD-002`: resolved by rerun (#232).**
  `ADDENDUM-002-nrange-retiming-margin-superseded.md` ->
  `RECORD-005-nrange-retiming-margin-rerun-pinned.md` and
  `ADDENDUM-003-pdk-root-token-fix-superseded.md` ->
  `RECORD-006-pdk-root-token-fix-rerun-pinned.md` (`superseded`; no recovery of
  the original environment). The pre-repair `divider_chain` snapshot is
  byte-identical at both producing commits, and both variants (as-drawn and
  `fbfix`) were rerun through `klt sim` on the batch fleet (runner klt 0.9.0,
  ngspice-46; 12 jobs). `hold`, `setup`, `opconv` ran in full; the 100 MHz
  baseline and top-of-band `retime` ran at the nominal corner only. Reproduced:
  hold (18/18), setup (36/36), `fbfix` N = 64.00 and `idd`, `fbfix` retime
  figures. **Not reproduced**: the as-drawn `opconv` non-convergence, the
  as-drawn dead-chain state, and the all-`NA` as-drawn `retime`. The
  `ihp-sg13cmos5l` tree used is the unified install pin
  (`f7bca326...`), not the legacy `PDK-PIN` commit; the worker did not stamp
  its tree, so that discrepancy is reported in the records, not resolved. No
  consumer was changed because no figure was replaced.

- **Row 37, `sg13g2-vco-kvco-table/RECORD-001`: superseded (#237).**
  `ADDENDUM-001-superseded.md` -> `RECORD-002-kvco-band-code-table-rerun.md`
  (`superseded`; no recovery of the original environment). The full 60-run matrix
  was rerun on the batch fleet as one `klt sim` decks request (probe job
  `klt-sim-b0522cef1561`, grid job `klt-sim-a102ccafc592`; ngspice-46, klt runner
  0.9.0): 60/60 units ran, 0 `NA`, all 60 periods identical to RECORD-001. The
  report records the input paths and fleet image, and RECORD-002 cites the
  repository pin, which the job itself did not observe.
  [`ADDENDUM-002`](sg13g2-vco-kvco-table/records/ADDENDUM-002-worker-inputs.md)
  (#801) later identified the loaded model and OSDI files.

## Execution batches

Batch status at `ad8a0ea848ca0b74e4d5a92f415efe29c321b57f` (2026-12-30),
with row 37 updated at `947ea1a572075c7a37188ca309fc73edd510e5c1`. The counts describe the
landed addenda. The audit below records the evidence and scope of each run.

| Batch | Rows | Recovered | Superseded | State |
|---|---|---|---|---|
| #211 closed-loop lock + real divider | 1–7 | 1 (#7) | 6 | Closed completed 2026-10-12. Row 6 is a partial rerun. |
| #212 charge pump + divider retiming | 8–14 | 0 | 7 | Closed completed 2026-12-30. Rows 10–11 landed last (#231, PR #782). |
| #213 PEX sign-off + lock detector | 15–20 | 0 | 6 | Closed `not planned` 2026-11-12, after all six reruns landed. |
| #214 loop bandwidth + loop filter | 21–27 | 0 | 7 | Closed completed 2026-12-30. Rows 24–25 landed last (#320, PR #781). |
| #215 post-layout PEX/PVT | 28–31 | 0 | 4 | Closed completed 2026-11-12. Recovered or superseded provenance does not make stale layout evidence current. |
| #216 SG13CMOS5L VCO family | 32–34 | 0 | 3 | Closed completed 2026-12-13. |
| #217 SG13G2 divider, lock detector, VCO | 35–37 | 0 | 3 | The execution children #235–#237 landed addenda. Row 37's fleet inputs are verified (#801). |

## Integration audit (#218, 2026-12-30)

Each row was traced from its addendum to the committed rerun record (or, for
row 7, the recovery evidence). "PDK inputs" separates what the run **staged or
read from a checked local tree** from what was only **cited from a repo pin**
for a fleet worker whose tree was not observed. "Former pin" means CMOS5L
`607e18d4`, the pin when the run was made and marked `old-revision` since
#731. The cold-start pins in `sim/README.md` are today's targets and say
nothing about any historical run. No original's attribution was upgraded.

Jobs are listed in the named record. "No committed report" means the job ids
appear in the record and the reduced CSVs are committed, but the raw `klt sim`
job report is not.

| Row | Evidence (same bench) | Command, job or host | Tools | PDK inputs | Result scope and retained limitations |
|---|---|---|---|---|---|
| 1 | RECORD-010 | `run.sh`, local, `loom-worker-3` | ngspice-46 | former pin + SG13G2 `5cccb161`, host trees | Full Part A and B, one PVT point. Not byte-identical. |
| 2 | RECORD-008 | both PFD diagnostics, local, `loom-worker-3` | ngspice-46 | former pin + `5cccb161`, host trees | **One of four standalone-PFD cases (patched, REF leads FB) did not reproduce.** |
| 3 | RECORD-009 | `run.sh`, local, `loom-worker-3` | ngspice-46 | former pin + `5cccb161`, host trees | Four CSVs byte-identical. One PVT point. |
| 4 | RECORD-012 | ICP-equalised diagnostic, local, `loom-worker-3` | ngspice-46 | former pin + `5cccb161`, host trees | Outcome reproduced, trace not byte-identical. |
| 5 | RECORD-011 | `run_closed_loop_cascbias.sh`, local, `loom-worker-3` | ngspice-46 | former pin + `5cccb161`, host trees | Trace byte-identical. Nominal point only. |
| 6 | RECORD-013 | partial diagnostic, local, `loom-worker-3` | ngspice-46 | former pin + `5cccb161`, host trees | **Partial:** `control_probe` and `ideal_dump` only. The other variants were not rerun (fleet refused the submit) and are not superseded. |
| 7 | ADDENDUM-001 (`recovered`) | producing `run.sh` commands, `loom-worker-1` | ngspice-46 | recovered: CMOS5L `607e18d4` + `5cccb161` | Nominal only. The issue-#168 ngspice-47 reruns are outside the recovery. The quoted session transcripts are host-local; the addendum's quotations and hashes are the committed evidence. |
| 8 | RECORD-006 | `gen_rerun_requests.py`, fleet from `loom-worker-1`, job reports committed | ngspice-46, runner klt 0.9.0 | Submitter staged from a CMOS5L bundle labelled `f7bca326` and sibling SG13G2 install tagged `0.3.0`. See the file-level comparison below. | Full grid with a regenerated harness, not the original script. |
| 9 | RECORD-007 | as row 8 | ngspice-46, runner klt 0.9.0 | Same staging source and file-level comparison as row 8. | Full grid, historical `cp` at `f54b9ef`, not today's design. |
| 10 | RECORD-011 | `gen_finetrim_rerun231.py`, job `klt-sim-7bbcd80b…`, report committed | ngspice-47, runner klt 0.10.9 | HV MOS model and OSDI bytes staged from the pinned SG13G2 tree `5cccb161`; the CMOS5L pin `f7bca326` uses the sibling's cards. | One code, one PVT point. `both` residual differs 0.02 %; homotopy recovery disclosed. |
| 11 | RECORD-012 | `gen_finetrim_rerun231.py`, three fleet jobs, reports committed | ngspice-47, runner klt 0.10.9 | Same staged inputs as row 10. | One code, three points. Original arm64 macOS environment not reproduced. |
| 12 | RECORD-005 | `klt sim` fleet, submitted 2026-11-11 | ngspice-46, runner klt 0.9.0 | SG13G2 `5cccb161`; CMOS5L attributed to the dispatching host's install, **worker revision not independently established** | Baseline and retime nominal only. **As-drawn `opconv` non-convergence, dead-chain state and `retime` NAs did not reproduce.** |
| 13 | RECORD-006 | shares row 12's jobs | as row 12 | as row 12 | **As-drawn `opconv` and `retime` did not reproduce**; 16 retime rows not rerun. |
| 14 | RECORD-004 | `gen_rerun233_requests.py`, fleet from `loom-worker-2`, `corners/rerun-batch-provenance.json` committed | ngspice-46 | cited pins; worker OSDI and `cornerMOShv.lib` hash-identical, no worker revision | All five stages at the original reduced matrices. |
| 15 | RECORD-003 | five nominal `klt pex` runs, local, `loom-worker-3` | ngspice-46, klt 0.7.1.dev228 | former pin + `5cccb161`, host trees | **Old layout, nominal only.** Does not refresh current PEX. |
| 16 | RECORD-009 | fleet deck lists; no committed report | ngspice-46, runner klt 0.9.0 | **pins cited, not verified on the runner** | Full 92-point grid. `rhigh` R differs 4–9 %, one ladder step moves. |
| 17 | RECORD-010 | fleet deck lists; no committed report | ngspice-46, runner klt 0.9.0 | **pins cited, not verified** | 17 of 18 ladder corners; one failed corner retained; R differs 4.5–8.7 %. |
| 18 | RECORD-007 | 12 fleet requests; no committed report | ngspice-46, runner klt 0.9.0 | **pins cited, not verified** | `schmitt_rewire` grid only, both tree arms. CMOS5L-rewired arm differs up to 2.3 mV. |
| 19 | RECORD-008 | `gen_rerun331_requests.py`, four fleet jobs, reports committed | ngspice-46, runner klt 0.9.0 | staged: former pin + `5cccb161` | Crowbar grid only. Closed-loop and ladder evidence not rerun; `i_midband` not reproduced. |
| 20 | RECORD-006 | `run_rerun256.sh`, local, `loom-worker-3` | ngspice-46 (scratch build) | former pin + `5cccb161`, host trees | Nominal only, byte-identical. |
| 21 | RECORD-006 | `gen_rerun319.py`, fleet from `loom-worker-1`/`-2`; no committed report | ngspice-47, runner klt 0.9.0 | staged: former pin + `5cccb161` | Full grid byte-identical; original verdicts (including failures) retained. |
| 22 | RECORD-007 | as row 21 | as row 21 | as row 21 | Full grid byte-identical. |
| 23 | RECORD-008 | as row 21 | as row 21 | as row 21 | 0 verdict flips of 426. The original CSV used the pre-#72 Icp table. An earlier run on the image tree flipped 14 and is kept as PDK drift. |
| 24 | RECORD-014 | `gen_rerun320_requests.py --pinned`, probe + grid jobs, reports committed | ngspice-47, runner klt 0.10.9 | staged pins, identified by library hashes, not a git checkout | One code. **The broker-model comparison is retained and is not the replacement evidence.** |
| 25 | RECORD-015 | as row 24 | as row 24 | as row 24 | All three bundles pass on the pinned cards. **On the broker cards fast PM (44.345°) and slow crossover (451.931 kHz) fail.** Fast PM margin is 0.592°. |
| 26 | RECORD-003 | `gen_rerun321.py`, fleet from `loom-worker-1`; no committed report | ngspice-46, runner klt 0.9.0 | **CMOS5L inferred `f7bca326`; runner revision unobserved** | Full 27 rows, not byte-identical (R1 0.15–0.90 %). |
| 27 | RECORD-004 | as row 26 | as row 26 | as row 26 | R1 differs 0.99–6.25 %; **the 44.15×–44.18× scale claim does not reproduce.** |
| 28 | RECORD-005 | 21 fleet requests from `loom-worker-2`, `corners/jobs-rerun323.csv` committed | ngspice-46, runner klt 0.9.0 | **worker revision unstamped, pins unverified** | **cp `both`-state rows do not reproduce.** |
| 29 | RECORD-007 | layout, PEX, LVS on `loom-worker-4`; 33 fleet jobs in `corners/rerun-324/jobs.json` | ngspice-46, klt `729ee531e176` extraction | model cards staged; **OSDI objects from the runner image, unverified** | All 120 Matrix A periods agree to printing precision. The 210 RC-attribution periods differ by up to 0.098%, beyond rounding. The unstaged image-tree attempt is retained. |
| 30 | RECORD-006 | deck-replay bridge, 6 fleet requests | ngspice-46, runner klt 0.9.0 | **evidence that the batch image did not run the CMOS5L pin** | Mixed reproduction: `fblead` inversion, resistor extraction, ladder classes and window deviation do not reproduce. |
| 31 | RECORD-008 | deck-replay bridge, 54 units | ngspice-46, runner klt 0.9.0 | **batch image CMOS5L tree is not the pin** | Division ratio reproduces; loop-filter absolute R1 does not. |
| 32 | RECORD-002 | four fleet jobs, reports committed | ngspice-46 | **submitter trees only; worker model card unproven** | Full grid; poles within 0.16 %; crossing method change and `cdecap_f` sign error disclosed. |
| 33 | RECORD-002 | job `klt-sim-2ce90b38ce36` from `loom-worker-1` | ngspice-46, runner klt 0.9.0 | pins cited; hashes match, commits not read from the worker | 308 runs. **31 of 300 points below the 45 % duty floor**; not byte-identical. |
| 34 | RECORD-002 | job `klt-sim-9c012bb4ecf5` from `loom-worker-4` | ngspice-47, runner klt 0.9.0 | staged: former pin + `5cccb161`, clean checkout | 60 of 60 periods byte-identical. `XCDECAP` stripped as in `run.sh`. |
| 35 | RECORD-002 + [ADDENDUM-002](sg13g2-divider-repair-reverification/records/ADDENDUM-002-worker-inputs.md) | 23 fleet jobs from `loom-worker-1`, reports committed | ngspice-46, runner klt 0.9.0 | **Image attribution (#832).** Four model files match `5cccb161`. Two independent probes on the same image confirm the top library and four OSDIs. The divider jobs reported no worker file hashes. | `opconv`, `hold`, `func` only. **Transferred CMOS5L `setup`/`retime` results are excluded.** `reltol=0.005` corners fail. |
| 36 | RECORD-002 | `run_batch.py`, 31 fleet jobs from `loom-worker-2`, `corners/batch_rerun236/jobs.tsv` committed | ngspice-46, runner klt 0.9.0 | SG13G2 pin cited; seven loaded files verified by hash, no image version marker | Reported matrices only. **Sizing sweeps not rerun.** |
| 37 | RECORD-002 + ADDENDUM-002 | `gen_rerun.py`, probe `klt-sim-b0522cef1561` and [grid job `klt-sim-a102ccafc592`](sg13g2-vco-kvco-table/testbench/rerun/out/report.json) | ngspice-46, runner klt 0.9.0 | **Verified by file hash:** 16 model files match the `5cccb161` blobs and four OSDIs match bytes measured on the job's AMI. The job emitted no PDK digests of its own. | 3 bundles x 4 band codes x 5 VCTRL = 60 of 60 periods identical to RECORD-001. Frozen `vco.spice` snapshot, pre-layout, not the full corner cross product. The original arm64 macOS environment stays unknown. |

### PDK attribution and item 9 status

Rows 8–9 cite former CMOS5L pin `607e18d4` and SG13G2 pin `5cccb161` for
historical context. The actual staging source was the local
`~/share/pdk` install: a CMOS5L bundle labelled `f7bca326` and an SG13G2
release labelled `0.3.0`. The staged `cornerMOShv.lib` hash
`5a1f862dc304fdfe2fb9758b15d54809a688d83c3ce981dad2e8473b3e93481a`
matches the single card in RECORD-005's local report from the former checkout.
The file match covers that card. RECORD-006/007 list the staged OSDI hashes
and disclose that neither staging tree's commit was read.

Both item 9 partitions cite the attestation envelope. Rows 16–18, 21–23 and
26–27 have job ids and reduced CSVs in the repository. The grade covers
shipped testbenches, cold-start commands and pins. The limitations in the
table above still apply to each result.

Today's CMOS5L pin is `f7bca32694fe3d58be0cc7d9df4b9f5db7161a14`. Reruns of the
former-pin results on it stay tracked in #250.

#### Row 37 verification (2026-12-30)

The [documented replay](sg13g2-vco-kvco-table/testbench/REPLAY-002.md) was run
on `loom-worker` x86-64 at `947ea1a5`: hash-checked public inputs, OSDIs
rebuilt, then `replay_record002.py`. It passed. It confirmed:

- **Job:** the probe and grid reports name `klt-sim-b0522cef1561` and
  `klt-sim-a102ccafc592` on `ami-095c25ae241a4d360`, with 1 and 60 passing
  units and none errored or timed out.
- **Loaded inputs:** each unit resolved the three corner libraries and four
  OSDIs. The model closure matches the Git blobs at the pin. The four OSDIs
  and the MOS and resistor libraries match the same-image hash probe. The
  remaining models rest on the verified artifact installation, as
  [ADDENDUM-002](sg13g2-vco-kvco-table/records/ADDENDUM-002-worker-inputs.md)
  states.
- **Frozen snapshot:** the staged `vco.spice` equals
  `netlist-snapshots/vco.spice`, and every submitted and worker-expanded deck
  regenerates byte for byte.
- **Scope:** all 60 raw periods match both `results.csv` and
  `results-rerun.csv`.

This is a verification of archived measurements. No new simulation was run.

### Consumer review

`characterization/sources.json`, `records_baseline.json` and the generated
`SUMMARY.md` were checked against the replacements. No change was justified:

- Row 37's replacement reproduced all 60 periods, so
  `sg13g2-vco-kvco-table`'s figures and their consumers are unchanged.
- `cp-icp-finetrim` already reads rows 10–11's rerun CSVs, and
  `loop-bw-pm-finetrim-rerun320` lists rows 24–25's pinned CSVs beside the
  historical tables DR-007/DR-008 cite.
- Where a rerun reproduced its original, the figure cited from the original
  stands.
- Where a rerun did not reproduce (the retained limitations above), it ran on
  a non-pin or unobserved tree, a different engine or a new harness. It does
  not by itself replace a figure.
- Row 33's duty-cycle figures are still quoted from RECORD-001 by
  `spec/target-spec.md` and the Chipalooza proposal. Changing a spec citation
  needs a decision record.

## Pin verification (live, 2026-10-10, `loom-worker-1`)

The commands below were run in a fresh temporary directory. Nothing was
written to `~/share/pdk` or to any host-wide path. `TMPDIR` was unset, so
`mktemp` used `/tmp`.

```console
$ D=$(mktemp -d /tmp/issue210-ihp-open-pdk.XXXXXX)        # -> /tmp/issue210-ihp-open-pdk.EyxJSe
$ git -C "$D" clone --no-checkout --filter=blob:none https://github.com/IHP-GmbH/IHP-Open-PDK ihp-open-pdk
Cloning into 'ihp-open-pdk'...
$ R=$D/ihp-open-pdk
$ git -C "$R" rev-parse 'v0.3.0^{commit}'; git -C "$R" cat-file -t v0.3.0
5cccb161f7492697cfa52eb14dc03beb00bdca9e
commit
$ git -C "$R" -c advice.detachedHead=false checkout 5cccb161f7492697cfa52eb14dc03beb00bdca9e
HEAD is now at 5cccb161 Merge pull request #865 from IHP-GmbH/dev
$ git -C "$R" remote get-url origin
https://github.com/IHP-GmbH/IHP-Open-PDK
$ git -C "$R" rev-parse HEAD
5cccb161f7492697cfa52eb14dc03beb00bdca9e
$ git -C "$R" describe --tags --exact-match HEAD
v0.3.0
$ git -C "$R" log -1 --format='%H %cI %s' HEAD
5cccb161f7492697cfa52eb14dc03beb00bdca9e 2026-03-11T13:53:59+00:00 Merge pull request #865 from IHP-GmbH/dev
$ git -C "$R" rev-parse HEAD:ihp-sg13g2
09e38a29fdfa9156a5953ca7cd2b0f49e09c785c
$ git -C "$R" ls-remote origin refs/tags/v0.3.0
5cccb161f7492697cfa52eb14dc03beb00bdca9e	refs/tags/v0.3.0
$ git -C "$R" status --porcelain | wc -l
0
$ git -C "$R" ls-files ihp-sg13g2 | wc -l              # includes 5 submodule gitlinks
4907
$ cat ~/share/pdk/ihp-sg13g2/.fetched-version
0.3.0
$ diff -rq "$R/ihp-sg13g2" ~/share/pdk/ihp-sg13g2 | grep -c '^Files '                              # differing files
0
$ diff -rq "$R/ihp-sg13g2" ~/share/pdk/ihp-sg13g2 | grep -vc '^Only in /home/ubuntu/share/pdk/ihp-sg13g2'   # files missing from the install
0
$ diff -rq "$R/ihp-sg13g2" ~/share/pdk/ihp-sg13g2          # all 18 lines: host-local additions only
Only in /home/ubuntu/share/pdk/ihp-sg13g2: .fetched-version
Only in /home/ubuntu/share/pdk/ihp-sg13g2/libs.tech/klayout/python/import_netlist: __pycache__
Only in /home/ubuntu/share/pdk/ihp-sg13g2/libs.tech/klayout/python/pycell4klayout-api: source
Only in /home/ubuntu/share/pdk/ihp-sg13g2/libs.tech/klayout/python/sg13g2_native_pcell_lib: __pycache__
Only in /home/ubuntu/share/pdk/ihp-sg13g2/libs.tech/klayout/python/sg13g2_pycell_lib: __pycache__
Only in /home/ubuntu/share/pdk/ihp-sg13g2/libs.tech/klayout/python/sg13g2_pycell_lib/ihp: __pycache__
Only in /home/ubuntu/share/pdk/ihp-sg13g2/libs.tech/ngspice: osdi
Only in /home/ubuntu/share/pdk/ihp-sg13g2/libs.tech/openems/openems_ihp_sg13g2: .git
Only in /home/ubuntu/share/pdk/ihp-sg13g2/libs.tech/openems/openems_ihp_sg13g2: .gitattributes
Only in /home/ubuntu/share/pdk/ihp-sg13g2/libs.tech/openems/openems_ihp_sg13g2: .gitignore
Only in /home/ubuntu/share/pdk/ihp-sg13g2/libs.tech/openems/openems_ihp_sg13g2: LICENSE
Only in /home/ubuntu/share/pdk/ihp-sg13g2/libs.tech/openems/openems_ihp_sg13g2: README.md
Only in /home/ubuntu/share/pdk/ihp-sg13g2/libs.tech/openems/openems_ihp_sg13g2: doc
Only in /home/ubuntu/share/pdk/ihp-sg13g2/libs.tech/openems/openems_ihp_sg13g2: more_examples
Only in /home/ubuntu/share/pdk/ihp-sg13g2/libs.tech/openems/openems_ihp_sg13g2: pyproject.toml
Only in /home/ubuntu/share/pdk/ihp-sg13g2/libs.tech/openems/openems_ihp_sg13g2: scripts
Only in /home/ubuntu/share/pdk/ihp-sg13g2/libs.tech/openems/openems_ihp_sg13g2: stackup_editor
Only in /home/ubuntu/share/pdk/ihp-sg13g2/libs.tech/openems/openems_ihp_sg13g2: workflow
$ git -C "$R" rev-parse origin/HEAD                       # upstream main has moved on
5e6d592e4002946a4616f798c357f0f3c06cf3b6
$ git -C "$R" diff --stat HEAD origin/HEAD -- ihp-sg13g2/libs.tech/ngspice/models | tail -1
 23 files changed, 1098 insertions(+), 114 deletions(-)
$ sha256sum ~/share/pdk/ihp-sg13g2/libs.tech/ngspice/osdi/*.osdi
25e64a374ab523dbfeb7ffed75dcb8b086ee10f06120a9074bd68b92d7b0fb41  .../mosvar.osdi
2e4299c4683997e26469410dc1ab36b02ced924b1ac0972d6c4eae360e1fc796  .../psp103.osdi
839b164483205601c09032951f6c41d3580f15e506dc40a7202950d3afbdfc7d  .../psp103_nqs.osdi
4fead17bc2e9cbfe3df6f106e9dbd6f2cdcd48c002af9c56c2ca0b0712fce350  .../r3_cmc.osdi
```

CMOS5L tree, read-only:

```console
$ git -C ~/share/pdk/ihp-sg13cmos5l rev-parse HEAD
607e18d4bd9214a52575c194b4181ef449f9252f
$ git -C ~/share/pdk/ihp-sg13cmos5l reflog --date=iso
607e18d HEAD@{2026-08-25 15:54:11 +0000}: clone: from https://github.com/IHP-GmbH/ihp-sg13cmos5l.git
$ git -C ~/share/pdk/ihp-sg13cmos5l status --porcelain | wc -l
0
$ git -C ~/share/pdk/ihp-sg13cmos5l ls-files -s libs.tech/ngspice/models/cornerMOShv.lib libs.tech/ngspice/osdi/psp103.osdi
120000 59bb2f74f7f0a1f9dfcaff025b4e760148800e5f 0	libs.tech/ngspice/models/cornerMOShv.lib
120000 a161715d2fab3411804d8423225e80f004a3b196 0	libs.tech/ngspice/osdi/psp103.osdi
```

## Live verification (this phase)

- `python3 manifests/check_testbench_coverage.py` with the new pin prints
  `OK: 17 benches indexed; 37 grandfathered records, 37 unresolved`. That
  is 37 `known (follow-up #182)` notes, 0 resolved, no DISCREPANCY. The
  manifest still cites no item-9 evidence and the tier report still grades
  item 9 unmet.
- `python3 manifests/test_check_testbench_coverage.py`: 51 tests pass.
  One test needed a fixture fix. `test_unknown_pin_fails_once_nothing_grandfathered`
  relied on the committed README still having an `UNKNOWN` pin. It now
  writes `PDK-PIN ihp-sg13g2 UNKNOWN` into its temporary copy, so it still
  exercises the same check. The gate itself is unchanged.
- `characterization/check_records.py`, `characterization/gen_summary.py --check`
  and `manifests/check_spec_citations.py` still pass.
- Inventory coverage: the 37 paths in the table above are compared
  mechanically with `_GRANDFATHERED`. Both sets are equal, in the same
  order, with no duplicates, and every path exists.
- `git diff --name-status origin/main` lists only:
  - `sim/README.md` (M)
  - `manifests/test_check_testbench_coverage.py` (M, fixture only)
  - this file (A)

  No record, addendum, or evidence consumer is added or changed.
