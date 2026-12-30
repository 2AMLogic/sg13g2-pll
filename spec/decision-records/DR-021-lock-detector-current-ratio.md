# DR-021: screen an ERR-steered current ratio for the lock detector

- **Status**: proposed
- **Date**: 2026-12-29
- **Decided by**: pending #296, proposed under #762
- **Evidence**: [ratio RECORD-001](../../sim/sg13g2-lock-detector-ratio/records/RECORD-001-ratio-current-screen.md),
  [ratio RECORD-002](../../sim/sg13g2-lock-detector-ratio/records/RECORD-002-delay-balance-pfd.md),
  [ratio RECORD-003](../../sim/sg13g2-lock-detector-ratio/records/RECORD-003-settling-rule-50mhz-near.md),
  [window RECORD-003](../../sim/sg13g2-lock-detector-window/records/RECORD-003-50mhz-trip-band.md)
  and [window RECORD-004](../../sim/sg13g2-lock-detector-window/records/RECORD-004-fullpvt-two-sign-trip-ladder.md)

## Context

[DR-006](DR-006-lock-detector-fref-dependent-threshold.md) accepts the original
SG13CMOS5L detector's frequency dependence. At 50 MHz the proposed 25%
assertion ceiling is 5 ns. The four-inverter delay spread prevents a single
swept capacitor sizing from meeting that ceiling at the slow end and the
2.5 ns floor at the fast end. The measured two-sign ladder also shows
out-of-band trips at 3.5 MHz after resizing.

## Decision

Screen direct XOR error duty with matched currents. ERR steers a 25-unit
sink between the integrating capacitor and a dump node. A four-unit pull-up
charges the capacitor. Active-low LOCK adds three units while locked.
At balance the error duty approaches the charge/discharge current ratio.
Switching delay, compliance, ripple and feedback move both crossings.

**Outcome: neither "carry forward" nor "return to #296" is supported yet**
(RECORD-003). All 135 delay pairs clear both 2.5 ns floors. No PFD-driven row
is a settled miss. No row is a pass, because brackets are wider than 1% of
T_ref or a side is unobserved. Coverage is incomplete: missing rows number 48
at 3.5 MHz, 266 at 24.4 MHz and 231 at 50 MHz, of 270 each. The extreme corners
are not confirmed. Aborts and fleet gaps alone do not reject the candidate, so
keep #296 open. Current-balance estimates cover 135/135 corners; the thinnest
estimated margin is the 0.37 release ceiling at 50 MHz. The returned 50 MHz PFD
points put release below the estimate where they settle. Grading now uses the
bounded settling rule in RECORD-003, which was defined after RECORD-002 had
shown the previous rule's defect; its relaxation-time bound rests on one
single-corner probe. Six saved PFD observations had the complementary pulse
width and are excluded; the remaining saved ones have not had their drive
checked, so their brackets are provisional.

Carrying forward needs zero measured misses and zero missing PFD rows, settled
confirmation at the extremes and an explicit unresolved list. Returning to #296
needs a named binding requirement that the screened candidates fail, with
evidence identifying the condition.

Relation to earlier records: DR-006 accepts that the committed detector's trip
depends on f_ref because it is an absolute delay window. This mechanism
replaces that absolute time with a current ratio, a fraction of T_ref, so it
would supersede that acceptance for SG13G2 only if adopted. It aims at
DR-015's provisional band and changes none of its limits. This proposal preserves [DR-015](DR-015-lock-detector-fref-50mhz-and-lock-polarity.md)
Decisions 3 and 4, row 16 and the ratified DR-006 baseline.

Retain XDW with XNW connected to measure row 16's rising delay pair on
the actual candidate. WIDE no longer controls discharge. The chain thus
provides a delay measurement and contributes load and switching power.
It provides no minimum-pulse filtering in the new flag path. Require both
2.5 ns floors and the full delay-dependent separation test. The consumer
must decide if a functional minimum pulse window is required before adoption.

## Alternatives considered

- The fixed-delay resizing screen excluded 8,400 choices at 50 MHz.
- Steering the same currents with WIDE reintroduces the absolute time window.
  At 24.4 MHz its estimated assertion reaches 0.3375 and estimated release
  exceeds 0.37 throughout the 95 measured balance corners.

## Consequences

Budget roughly 75 µA static bias pending measurement. Check current matching
and compliance, the narrowed Schmitt feedback and late transitions on both
signs. Complete the candidate delay sweep, all three frequency ladders,
settled worst cases and the PFD bench before selecting a schematic. Layout,
paired mismatch and wrapper qualification follow separately. The candidate
delay sweep is complete; the rest of that list is not. The current
ratio principle carries over to SG13CMOS5L. Rebuild its mirrors, resistor,
capacitor and Schmitt sizing for that process, then repeat the complete
two-sign and delay grids on the declared pins under DR-015 Decision 3a.
All SG13CMOS5L results for this mechanism are outstanding.
