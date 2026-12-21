# Work Plan

Current backlog state maintained by the Loom Guide role.

<!-- guide:plan-body:start -->
_Generated: 2026-12-21T18:59:34Z (snapshot; compare against live labels)_
## Operator Attention: Merge-Risk-Hold Pileup

Judge-approved PRs under a hold (`loom:blocked` or `loom:operator`) — a human merge decision, or the prerequisite shown, is missing.

_None._

## Very Important

`loom:very-important` (one counts per workspace); every stage takes these first.

- **#514**: divider_chain: structural redesign of the high-speed front end (XD0 first) so the chain divides exactly at 1562 MHz across the 9-corner star (row 3, R-3, DR-012 follow-up) *(held)*

## Important

`loom:important`; taken before unlabelled work.

- **#182**: sim records: backfill PDK revision for pre-gate records and pin ihp-sg13g2 (T1 item 9)
- **#217**: Item 9 campaign: SG13G2 divider, lock-detector, and VCO provenance
- **#218**: Item 9 campaign: integrate resolved provenance and regenerate tier evidence *(held)*
- **#250**: Re-stamp SG13CMOS5L PDK pin from klayout-tools (IHP-Open-PDK dev f7bca326) *(held)*
- **#303**: sim: full-PVT 50 MHz lock_detector bench plus 3.5/24.4 MHz range-end re-runs (part of #296)

## Ready

Human-approved issues (`loom:issue`) ready for implementation — excluding held (`loom:blocked`/`loom:operator`/`loom:frozen`), `loom:building`, and issues with an open linked PR (native admission `OPEN_PR`; listed under Issues with Open PRs).

- **#674**: Honor tree-qualified PDK revisions in recovery addenda
- **#677**: characterization: RECORD-005 dataset labels the buffer loop-gain set points as VDUMP (they are VOUT)

## Issues with Open PRs (Not Dispatchable)

`loom:issue` issues an open linked PR already holds — native admission would refuse them (`OPEN_PR`); listed with the PR and its stage, not counted above.

- **#203**: loop-bandwidth-pm: DR-008 fast tuple projected below 45 deg PM once the real cp VOUT capacitance is in the loop; run the fast/slow grid and re-close — open PR #332 (held)

## In Progress

Issues currently being built (`loom:building`).

- **#303**: sim: full-PVT 50 MHz lock_detector bench plus 3.5/24.4 MHz range-end re-runs (part of #296)

## PRs Awaiting Review

PRs waiting on Judge (`loom:review-requested`).

- **#335**: sim: attribute fast/slow anchor offset to PDK cornerRES drift (RECORD-007) *(held)*

## Approved (Awaiting Merge)

PRs that passed review (`loom:pr`); unmarked PRs are queued for Champion auto-merge, PRs marked `*(held …)*` are not (the hold decides).

- **#676**: docs: refresh the roadmap to 2026-12-21

## Proposed

Issues carrying `loom:curated`.

- **#182**: sim records: backfill PDK revision for pre-gate records and pin ihp-sg13g2 (T1 item 9) *(curated)*
- **#203**: loop-bandwidth-pm: DR-008 fast tuple projected below 45 deg PM once the real cp VOUT capacitance is in the loop; run the fast/slow grid and re-close *(curated)*
- **#212**: Item 9 campaign: charge-pump and divider-retiming provenance *(curated)* *(held)*
- **#217**: Item 9 campaign: SG13G2 divider, lock-detector, and VCO provenance *(curated)*
- **#231**: Item 9 campaign (#212 part 2/4): supersede cp-icp-trim RECORD-003/004 (fine-trim grids) *(curated)* *(held)*
- **#303**: sim: full-PVT 50 MHz lock_detector bench plus 3.5/24.4 MHz range-end re-runs (part of #296) *(curated)*
- **#320**: Item 9 campaign (#214 part 2/3): supersede loop-bandwidth-pm RECORD-003/004 (close-gap grids) *(curated)* *(held)*
- **#330**: sim: reconcile fast/slow PM anchor with RECORD-004 before closing the DR-008 fast gap *(curated)* *(held)*
- **#514**: divider_chain: structural redesign of the high-speed front end (XD0 first) so the chain divides exactly at 1562 MHz across the 9-corner star (row 3, R-3, DR-012 follow-up) *(curated)* *(held)*
- **#518**: sim: transient-noise period-jitter method bench for the free-running vco (row 8 method gap, R-7; depends on klayout-tools#5772) *(curated)* *(held)*
- **#550**: Committed envelope content_hash for spec/target-spec.md serializes every open spec PR against main *(curated)* *(held)*
- **#671**: cp_dumpbuf: idle tracking offset exceeds the 100 mV DR-010 bound at the 80 uA trim code at mos_ss/125 C and mos_sf/125 C (RECORD-008); bounded re-sizing *(curated)*
- **#677**: characterization: RECORD-005 dataset labels the buffer loop-gain set points as VDUMP (they are VOUT) *(curated)*

## Proposed (Architect / Hermit)

_None._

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
| Important | 5 |
| Ready (`loom:issue`, net of holds/building/open-linked-PRs) | 2 |
| In Progress (`loom:building`) | 1 |
| Held, no other bucket | 7 |
| PRs awaiting review | 1 |
| Approved PRs awaiting merge | 1 |
| Curated | 13 |
| Architect / Hermit proposals | 0 |
| Active epics | 5 |
<!-- guide:plan-body:end -->
