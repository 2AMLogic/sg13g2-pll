# Work Plan

Current backlog state maintained by the Loom Guide role.

<!-- guide:plan-body:start -->
_Generated: 2026-12-31T16:19:08Z (snapshot; compare against live labels)_
## Operator Attention: Merge-Risk-Hold Pileup

Judge-approved PRs under a hold (`loom:blocked` or `loom:operator`) — a human merge decision, or the prerequisite shown, is missing.

_None._

## Very Important

`loom:very-important` (one counts per workspace); every stage takes these first.

- **#735**: divider_chain: qualify the compact DR-024 extraction across nine corners *(held)*

## Important

`loom:important`; taken before unlabelled work.

- **#762**: lock_detector: decision record and PVT evidence for a threshold mechanism that can meet DR-015's trip band at 3.5, 24.4 and 50 MHz (part of #296)

## Ready

Human-approved issues (`loom:issue`) ready for implementation — excluding held (`loom:blocked`/`loom:operator`/`loom:frozen`), `loom:building`, and issues with an open linked PR (native admission `OPEN_PR`; listed under Issues with Open PRs).

_None._

## Issues with Open PRs (Not Dispatchable)

`loom:issue` issues an open linked PR already holds — native admission would refuse them (`OPEN_PR`); listed with the PR and its stage, not counted above.

_None._

## In Progress

Issues currently being built (`loom:building`).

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
- **#296**: lock_detector at 50 MHz: LOCK active-low as netlisted, thresholds at 25-50 % of T_ref, falling trip unreachable in many corners *(curated)* *(held)*
- **#735**: divider_chain: qualify the compact DR-024 extraction across nine corners *(curated)* *(held)*
- **#762**: lock_detector: decision record and PVT evidence for a threshold mechanism that can meet DR-015's trip band at 3.5, 24.4 and 50 MHz (part of #296) *(curated)*

## Proposed (Architect / Hermit)

- **#791**: Use one Icp midpoint sampler for the full and fine trim grids *(hermit)*
- **#797**: Use the shared CSV writer for five DR-010 pinned PDK manifests *(hermit)*
- **#799**: Apply one ERC defect policy to both item 11 partitions *(hermit)*
- **#803**: Share lock-detector primary/retry selection and keep duty bound to the graded attempt *(hermit)*
- **#811**: Centralize cap_cmomi OSDI setup in the three local CMOS5L runners *(hermit)*
- **#812**: Share DR-010 measurement and extrema table construction *(hermit)*
- **#813**: Share PDK provenance lookup and formatting across both layout record renderers *(hermit)*

## Epics

- **#6**: Track the gap to T1 sim-validated / bronze (klayout-tools design-evidence tiers) *(held)*
- **#182**: sim records: backfill PDK revision for pre-gate records and pin ihp-sg13g2 (T1 item 9)
- **#199**: Item 9: campaign to recover or replace unpinned measurement evidence
- **#217**: Item 9 campaign: SG13G2 divider, lock-detector, and VCO provenance
- **#250**: Re-stamp SG13CMOS5L PDK pin from klayout-tools (IHP-Open-PDK dev f7bca326)

## Backlog Balance

| Bucket | Count |
|------|-------|
| Operator merge-risk holds | 0 |
| Very important | 1 |
| Important | 1 |
| Ready (`loom:issue`, net of holds/building/open-linked-PRs) | 0 |
| In Progress (`loom:building`) | 1 |
| Held, no other bucket | 1 |
| PRs awaiting review | 0 |
| Approved PRs awaiting merge | 0 |
| Curated | 5 |
| Architect / Hermit proposals | 7 |
| Active epics | 5 |
<!-- guide:plan-body:end -->
