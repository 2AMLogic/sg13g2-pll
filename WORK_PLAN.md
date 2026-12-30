# Work Plan

Current backlog state maintained by the Loom Guide role.

<!-- guide:plan-body:start -->
_Generated: 2026-12-29T14:22:32Z (snapshot; compare against live labels)_
## Operator Attention: Merge-Risk-Hold Pileup

Judge-approved PRs under a hold (`loom:blocked` or `loom:operator`) — a human merge decision, or the prerequisite shown, is missing.

- **#761**: layout: re-floorplan SG13CMOS5L pll_vco with XCDECAP above the routing channel *(held: champion merge-risk hold)*

## Very Important

`loom:very-important` (one counts per workspace); every stage takes these first.

- **#514**: divider_chain: bracket exact-N limits of five SG13CMOS5L comparison front ends

## Important

`loom:important`; taken before unlabelled work.

- **#182**: sim records: backfill PDK revision for pre-gate records and pin ihp-sg13g2 (T1 item 9)
- **#212**: Item 9 campaign: charge-pump and divider-retiming provenance *(held)*
- **#214**: Item 9 campaign: loop-bandwidth and loop-filter provenance *(held)*
- **#217**: Item 9 campaign: SG13G2 divider, lock-detector, and VCO provenance
- **#218**: Item 9 campaign: integrate resolved provenance and regenerate tier evidence *(held)*
- **#231**: Item 9 campaign (#212 part 2/4): supersede cp-icp-trim RECORD-003/004 (fine-trim grids) *(held)*
- **#250**: Re-stamp SG13CMOS5L PDK pin from klayout-tools (IHP-Open-PDK dev f7bca326) *(held)*
- **#320**: Item 9 campaign (#214 part 2/3): supersede loop-bandwidth-pm RECORD-003/004 (close-gap grids) *(held)*
- **#735**: divider_chain: redraw pll_divider_chain for the landed #514 front end and refresh its LVS, ERC and PEX (retire STALE_PENDING) *(held)*
- **#762**: lock_detector: decision record and PVT evidence for a threshold mechanism that can meet DR-015's trip band at 3.5, 24.4 and 50 MHz (part of #296)
- **#763**: SG13CMOS5L loop filter and trim ladder miss PM >= 45 deg / f_c < f_ref/10 at 18 of 45 operating points (extracted filter, assumed cap spread)

## Ready

Human-approved issues (`loom:issue`) ready for implementation — excluding held (`loom:blocked`/`loom:operator`/`loom:frozen`), `loom:building`, and issues with an open linked PR (native admission `OPEN_PR`; listed under Issues with Open PRs).

_None._

## Issues with Open PRs (Not Dispatchable)

`loom:issue` issues an open linked PR already holds — native admission would refuse them (`OPEN_PR`); listed with the PR and its stage, not counted above.

- **#762**: lock_detector: decision record and PVT evidence for a threshold mechanism that can meet DR-015's trip band at 3.5, 24.4 and 50 MHz (part of #296) — open PR #766 (in review)

## In Progress

Issues currently being built (`loom:building`).

- **#514**: divider_chain: bracket exact-N limits of five SG13CMOS5L comparison front ends
- **#759**: Re-floorplan the SG13CMOS5L pll_vco with the decoupling capacitor in place

## PRs Awaiting Review

PRs waiting on Judge (`loom:review-requested`).

- **#766**: sim: partial ratio-current lock_detector candidate and bench (part of #762)
- **#767**: feat(sim): verify divider sweep inputs and replay comparison history

## Approved (Awaiting Merge)

PRs that passed review (`loom:pr`); unmarked PRs are queued for Champion auto-merge, PRs marked `*(held …)*` are not (the hold decides), and PRs marked `*(draft: not queued)*` are drafts the Champion queue skips.

- **#761**: layout: re-floorplan SG13CMOS5L pll_vco with XCDECAP above the routing channel *(held: champion merge-risk hold)*

## Proposed

Issues carrying `loom:curated`.

- **#182**: sim records: backfill PDK revision for pre-gate records and pin ihp-sg13g2 (T1 item 9) *(curated)*
- **#217**: Item 9 campaign: SG13G2 divider, lock-detector, and VCO provenance *(curated)*
- **#231**: Item 9 campaign (#212 part 2/4): supersede cp-icp-trim RECORD-003/004 (fine-trim grids) *(curated)* *(held)*
- **#296**: lock_detector at 50 MHz: LOCK active-low as netlisted, thresholds at 25-50 % of T_ref, falling trip unreachable in many corners *(curated)* *(held)*
- **#320**: Item 9 campaign (#214 part 2/3): supersede loop-bandwidth-pm RECORD-003/004 (close-gap grids) *(curated)* *(held)*
- **#514**: divider_chain: bracket exact-N limits of five SG13CMOS5L comparison front ends *(curated)*
- **#550**: Committed envelope content_hash for spec/target-spec.md serializes every open spec PR against main *(curated)* *(held)*
- **#756**: signoff: bump the klt pin from 0.8.0 to a release with --records/--resolve and re-grade *(curated)* *(held)*
- **#759**: Re-floorplan the SG13CMOS5L pll_vco with the decoupling capacitor in place *(curated)*
- **#762**: lock_detector: decision record and PVT evidence for a threshold mechanism that can meet DR-015's trip band at 3.5, 24.4 and 50 MHz (part of #296) *(curated)*
- **#764**: sg13cmos5l cp: up/down mismatch and compliance degrade at the two highest trim codes *(curated)* *(held)*

## Proposed (Architect / Hermit)

- **#734**: Share the VCO duty-cycle replay generator and extractor *(hermit)* *(held)*
- **#743**: Share waveform parsing and edge timing in the divider diagnostics *(hermit)* *(held)*
- **#744**: Remove unused span bookkeeping between divider annealing rounds *(hermit)* *(held)*
- **#757**: Consolidate the SG13G2 and SG13CMOS5L Kvco table sweep *(hermit)*
- **#760**: Reuse the shared LVS wrapper reader in the ERC gate *(hermit)*

## Epics

- **#6**: Track the gap to T1 sim-validated / bronze (klayout-tools design-evidence tiers) *(held)*
- **#182**: sim records: backfill PDK revision for pre-gate records and pin ihp-sg13g2 (T1 item 9)
- **#199**: Item 9: campaign to recover or replace unpinned measurement evidence
- **#217**: Item 9 campaign: SG13G2 divider, lock-detector, and VCO provenance
- **#250**: Re-stamp SG13CMOS5L PDK pin from klayout-tools (IHP-Open-PDK dev f7bca326) *(held)*

## Backlog Balance

| Bucket | Count |
|------|-------|
| Operator merge-risk holds | 1 |
| Very important | 1 |
| Important | 11 |
| Ready (`loom:issue`, net of holds/building/open-linked-PRs) | 0 |
| In Progress (`loom:building`) | 2 |
| Held, no other bucket | 1 |
| PRs awaiting review | 2 |
| Approved PRs awaiting merge | 1 |
| Curated | 11 |
| Architect / Hermit proposals | 5 |
| Active epics | 5 |
<!-- guide:plan-body:end -->
