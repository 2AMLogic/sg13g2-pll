# Work Plan

Current backlog state maintained by the Loom Guide role.

<!-- guide:plan-body:start -->
_Generated: 2026-12-30T14:39:20Z (snapshot; compare against live labels)_
## Operator Attention: Merge-Risk-Hold Pileup

Judge-approved PRs under a hold (`loom:blocked` or `loom:operator`) — a human merge decision, or the prerequisite shown, is missing.

_None._

## Very Important

`loom:very-important` (one counts per workspace); every stage takes these first.

- **#735**: divider_chain: recover exact DR-019 extracted division and qualify nine corners

## Important

`loom:important`; taken before unlabelled work.

- **#182**: sim records: backfill PDK revision for pre-gate records and pin ihp-sg13g2 (T1 item 9)
- **#217**: Item 9 campaign: SG13G2 divider, lock-detector, and VCO provenance
- **#218**: Item 9 campaign: integrate resolved provenance and regenerate tier evidence
- **#250**: Re-stamp SG13CMOS5L PDK pin from klayout-tools (IHP-Open-PDK dev f7bca326) *(held)*
- **#550**: Committed envelope content_hash for spec/target-spec.md serializes every open spec PR against main
- **#762**: lock_detector: decision record and PVT evidence for a threshold mechanism that can meet DR-015's trip band at 3.5, 24.4 and 50 MHz (part of #296)

## Ready

Human-approved issues (`loom:issue`) ready for implementation — excluding held (`loom:blocked`/`loom:operator`/`loom:frozen`), `loom:building`, and issues with an open linked PR (native admission `OPEN_PR`; listed under Issues with Open PRs).

_None._

## Issues with Open PRs (Not Dispatchable)

`loom:issue` issues an open linked PR already holds — native admission would refuse them (`OPEN_PR`); listed with the PR and its stage, not counted above.

_None._

## In Progress

Issues currently being built (`loom:building`).

- **#218**: Item 9 campaign: integrate resolved provenance and regenerate tier evidence
- **#550**: Committed envelope content_hash for spec/target-spec.md serializes every open spec PR against main
- **#735**: divider_chain: recover exact DR-019 extracted division and qualify nine corners
- **#762**: lock_detector: decision record and PVT evidence for a threshold mechanism that can meet DR-015's trip band at 3.5, 24.4 and 50 MHz (part of #296)

## PRs Awaiting Review

PRs waiting on Judge (`loom:review-requested`).

_None._

## Approved (Awaiting Merge)

PRs that passed review (`loom:pr`); unmarked PRs are queued for Champion auto-merge, PRs marked `*(held …)*` are not (the hold decides), and PRs marked `*(draft: not queued)*` are drafts the Champion queue skips.

_None._

## Proposed

Issues carrying `loom:curated`.

- **#182**: sim records: backfill PDK revision for pre-gate records and pin ihp-sg13g2 (T1 item 9) *(curated)*
- **#217**: Item 9 campaign: SG13G2 divider, lock-detector, and VCO provenance *(curated)*
- **#218**: Item 9 campaign: integrate resolved provenance and regenerate tier evidence *(curated)*
- **#296**: lock_detector at 50 MHz: LOCK active-low as netlisted, thresholds at 25-50 % of T_ref, falling trip unreachable in many corners *(curated)* *(held)*
- **#550**: Committed envelope content_hash for spec/target-spec.md serializes every open spec PR against main *(curated)*
- **#735**: divider_chain: recover exact DR-019 extracted division and qualify nine corners *(curated)*
- **#762**: lock_detector: decision record and PVT evidence for a threshold mechanism that can meet DR-015's trip band at 3.5, 24.4 and 50 MHz (part of #296) *(curated)*

## Proposed (Architect / Hermit)

- **#734**: Share the VCO duty-cycle replay generator and extractor *(hermit)* *(held)*
- **#743**: Share waveform parsing and edge timing in the divider diagnostics *(hermit)* *(held)*
- **#744**: Remove unused span bookkeeping between divider annealing rounds *(hermit)* *(held)*
- **#757**: Consolidate the SG13G2 and SG13CMOS5L Kvco table sweep *(hermit)*
- **#760**: Reuse the shared LVS wrapper reader in the ERC gate *(hermit)*
- **#770**: Share request-to-report reconciliation across DR-010 collectors *(hermit)*
- **#771**: Share the AC runner across SG13CMOS5L loop-bandwidth replays *(hermit)*
- **#775**: Compare PEX schematic replay bytes without temporary netlists *(hermit)*
- **#784**: Remove the unused nominal divisor from divider edge counting *(hermit)*
- **#785**: Render lock-detector batch ladder decks in process *(hermit)*

## Epics

- **#6**: Track the gap to T1 sim-validated / bronze (klayout-tools design-evidence tiers) *(held)*
- **#182**: sim records: backfill PDK revision for pre-gate records and pin ihp-sg13g2 (T1 item 9)
- **#199**: Item 9: campaign to recover or replace unpinned measurement evidence
- **#217**: Item 9 campaign: SG13G2 divider, lock-detector, and VCO provenance
- **#250**: Re-stamp SG13CMOS5L PDK pin from klayout-tools (IHP-Open-PDK dev f7bca326) *(held)*

## Backlog Balance

| Bucket | Count |
|------|-------|
| Operator merge-risk holds | 0 |
| Very important | 1 |
| Important | 6 |
| Ready (`loom:issue`, net of holds/building/open-linked-PRs) | 0 |
| In Progress (`loom:building`) | 4 |
| Held, no other bucket | 1 |
| PRs awaiting review | 0 |
| Approved PRs awaiting merge | 0 |
| Curated | 7 |
| Architect / Hermit proposals | 10 |
| Active epics | 5 |
<!-- guide:plan-body:end -->
