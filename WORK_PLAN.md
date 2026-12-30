# Work Plan

Current backlog state maintained by the Loom Guide role.

<!-- guide:plan-body:start -->
_Generated: 2026-12-30T14:27:28Z (snapshot; compare against live labels)_
## Very Important

- **#735**: divider_chain: recover exact DR-019 extracted division and qualify nine corners

## Important

- **#182**: sim records: backfill PDK revision for pre-gate records and pin ihp-sg13g2 (T1 item 9)
- **#217**: Item 9 campaign: SG13G2 divider, lock-detector, and VCO provenance
- **#218**: Item 9 campaign: integrate resolved provenance and regenerate tier evidence
- **#250**: Re-stamp SG13CMOS5L PDK pin from klayout-tools (IHP-Open-PDK dev f7bca326) *(held)*
- **#550**: Committed envelope content_hash for spec/target-spec.md serializes every open spec PR against main
- **#762**: lock_detector: decision record and PVT evidence for a threshold mechanism that can meet DR-015's trip band at 3.5, 24.4 and 50 MHz (part of #296)

## Ready

_None._

## In Progress

- **#550**: Committed envelope content_hash for spec/target-spec.md serializes every open spec PR against main
- **#735**: divider_chain: recover exact DR-019 extracted division and qualify nine corners
- **#762**: lock_detector: decision record and PVT evidence for a threshold mechanism that can meet DR-015's trip band at 3.5, 24.4 and 50 MHz (part of #296)

## Proposed

- **#182**: sim records: backfill PDK revision for pre-gate records and pin ihp-sg13g2 (T1 item 9)
- **#217**: Item 9 campaign: SG13G2 divider, lock-detector, and VCO provenance
- **#296**: lock_detector at 50 MHz: LOCK active-low as netlisted, thresholds at 25-50 % of T_ref, falling trip unreachable in many corners *(held)*
- **#550**: Committed envelope content_hash for spec/target-spec.md serializes every open spec PR against main
- **#735**: divider_chain: recover exact DR-019 extracted division and qualify nine corners
- **#762**: lock_detector: decision record and PVT evidence for a threshold mechanism that can meet DR-015's trip band at 3.5, 24.4 and 50 MHz (part of #296)

## Proposed (Architect / Hermit)

- **#734**: Share the VCO duty-cycle replay generator and extractor
- **#743**: Share waveform parsing and edge timing in the divider diagnostics
- **#744**: Remove unused span bookkeeping between divider annealing rounds
- **#757**: Consolidate the SG13G2 and SG13CMOS5L Kvco table sweep
- **#760**: Reuse the shared LVS wrapper reader in the ERC gate
- **#770**: Share request-to-report reconciliation across DR-010 collectors
- **#771**: Share the AC runner across SG13CMOS5L loop-bandwidth replays
- **#775**: Compare PEX schematic replay bytes without temporary netlists
- **#784**: Remove the unused nominal divisor from divider edge counting
- **#785**: Render lock-detector batch ladder decks in process

## Epics

- **#6**: Track the gap to T1 sim-validated / bronze (klayout-tools design-evidence tiers) *(held)*
- **#182**: sim records: backfill PDK revision for pre-gate records and pin ihp-sg13g2 (T1 item 9)
- **#199**: Item 9: campaign to recover or replace unpinned measurement evidence
- **#217**: Item 9 campaign: SG13G2 divider, lock-detector, and VCO provenance
- **#250**: Re-stamp SG13CMOS5L PDK pin from klayout-tools (IHP-Open-PDK dev f7bca326) *(held)*

## Pending Curation

- **#218** can integrate item 9 after #781 and #782. Coverage passes with 0 unresolved records out of 37. #250 awaits integration.

## PRs with Changes Requested

- **#783**: Measure cold-corner PFD trip bounds for the SG13G2 lock detector (part of #762)

## Backlog Balance

22 open issues, 3 building, 0 ready for dispatch. Four issues carry dependency or human holds (#5, #6, #250 and #296).
<!-- guide:plan-body:end -->
