# DR-021: screen an ERR-steered current ratio for the lock detector

- **Status**: proposed
- **Date**: proposed 2026-12-29, evidence updated 2027-01-01
- **Decided by**: pending #296, proposed under #762
- **Evidence**: [ratio RECORD-001](../../sim/sg13g2-lock-detector-ratio/records/RECORD-001-ratio-current-screen.md),
  [ratio RECORD-002](../../sim/sg13g2-lock-detector-ratio/records/RECORD-002-delay-balance-pfd.md),
  [ratio RECORD-003](../../sim/sg13g2-lock-detector-ratio/records/RECORD-003-settling-rule-50mhz-near.md),
  [ratio RECORD-004](../../sim/sg13g2-lock-detector-ratio/records/RECORD-004-cold-pfd-trajectories.md),
  [ratio RECORD-005](../../sim/sg13g2-lock-detector-ratio/records/RECORD-005-hot-ss-50mhz-pfd.md),
  [ratio RECORD-006](../../sim/sg13g2-lock-detector-ratio/records/RECORD-006-hot-ss-gear-pfd.md),
  [ratio RECORD-007](../../sim/sg13g2-lock-detector-ratio/records/RECORD-007-cold-extremum-corner-coverage.md),
  [ratio RECORD-008](../../sim/sg13g2-lock-detector-ratio/records/RECORD-008-24mhz-corner-coverage.md),
  [ratio RECORD-009](../../sim/sg13g2-lock-detector-ratio/records/RECORD-009-24mhz-gaps-and-longer-runs.md),
  [ratio RECORD-010](../../sim/sg13g2-lock-detector-ratio/records/RECORD-010-3mhz5-first-attempts.md),
  [ratio RECORD-011](../../sim/sg13g2-lock-detector-ratio/records/RECORD-011-50mhz-first-attempts.md),
  [ratio RECORD-012](../../sim/sg13g2-lock-detector-ratio/records/RECORD-012-switched-side-coverage.md),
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

**Outcome remains open.** All 135 SG13G2 delay pairs clear both 2.5 ns
floors. RECORD-004 tests the two PFD polarities cycle by cycle at
`mos_ff_res_wcs_cap_wcs_m40_3p6V`, where the estimated 50 MHz release
lies 44 ps below the ceiling. RECORD-005 adds 50 MHz traces at
`mos_ss_res_wcs_cap_wcs_125_3V` and `mos_ss_res_bcs_cap_bcs_125_3V`, the
estimated assertion and release minima. RECORD-006 repeats those corners
with GEAR and `trtol=1` and adds 24.4 MHz. RECORD-007 adds the cold FF
extremum at 24.4 and 50 MHz and 24.4 MHz runs at 28 further corners.
RECORD-008 adds 24.4 MHz runs at 77 further corners. RECORD-009 adds first
attempts at 21 more, bracket-gap widths and 120 µs runs. RECORD-010 adds
first attempts at the other 134 corners at 3.5 MHz and the last six at
24.4 MHz. RECORD-011 adds first attempts at the other 132 corners at
50 MHz. RECORD-012 adds widths for the rows that lacked an endpoint. Its
[combined grid](../../sim/sg13g2-lock-detector-ratio/corners/sustained-cover50/trips.csv)
gives the measured bounds and outstanding evidence for every operating point
under the RECORD-004 settling rule.

| MHz | Pass | Miss | Unresolved | Missing |
|---:|---:|---:|---:|---:|
| 3.5 | 0 | 0 | 263 | 7 |
| 24.4 | 29 | 0 | 241 | 0 |
| 50 | 0 | 0 | 257 | 13 |

The missing column counts grades. Every row has a sustained PFD attempt at all
three frequencies; a missing row has a trip with no confirmed endpoint. One
RECORD-008 pass is unresolved: a longer run above its release OUT bound ended
unsettled (RECORD-009). Of 96 sign-traces run for 120 µs, 27 settled.

434 assertion and 77 release brackets lie in band; 421 and 52 of them are also
at most 1% of `T_ref` wide. Release lower edges are nearly unmeasured at
3.5 MHz (2 rows) and 50 MHz (6 rows). At the cold FF extremum at 50 MHz both signs
bracket the release trip at 0.33780–0.36280, wider than the limit. The upper
edge is 0.0072 period (144 ps) under the 0.37 ceiling. It replaces
RECORD-004's REF-leading bound of 0.35780: the 32.08 µs TRAP/PULSE run at
that width settled OUT, while RECORD-007's 80.08 µs GEAR/PWL/`trtol=1` run
ended IN with insufficient VWIN margin. The two runs differ in solver
settings and length. The grid records conflicting states and takes no bound
from 0.35780. The evidence-supported outcome is still open: there is no
measured miss, and 20 rows grade missing.

At the two hot corners at 50 MHz the final LOCK rails of RECORD-005's 40
first-pass traces (TRAP) change over between 0.1298 and 0.1401 periods for assertion and between 0.2456 and
0.2744 for release, inside both bands. These are screening observations where
the settling rule does not accept the point. The rule also has a structural
limit at 50 MHz: its projected-travel term is at least 100 mV, so a width that
does not switch must sit that far from the threshold, plus ripple and guard.
A flat VWIN tail does not remove this limit, because a slow relaxation can
still cross the threshold. RECORD-005 lists flat tails as screening
observations; they bound no trip.

The smallest measured lower bound on separation is 2.01 ns at
`mos_ss_res_bcs_cap_bcs_125_3V`, 50 MHz, FB leading, against 1.472 ns required.
That row meets the bracket, separation and steady-flag tests, and stays
unresolved on unsettled attempts at other widths. The missing coverage leaves
carry-forward open. No verified requirement failure excludes the ratio candidate.

The 3.5 MHz discharged-start trace at 0.18990 period supports the 40 µs
projection at that width. A charged-start trace at 0.28490 period has
local effective decay times up to 105.4 µs. Both signs held LOCK low for
353 driven cycles, but the bounded rule alone cannot qualify this width.
At 3.5 MHz both assertion brackets span exactly 0.01000 period. The
FB-leading release bracket also meets that width at 0.29385–0.30385.
Other near-trip widths still lack confirmed rail stability. RECORD-004 put
the cold FF 50 MHz REF-leading release upper bound at 0.35780 period and left
the FB-leading edge open: its flag switched high at 0.37000, then drifted in
reverse. RECORD-007 supersedes both with the 0.36280 upper edge above. At 24.4 MHz the 0.21500-period REF-leading assertion trial
also reversed drift while LOCK stayed high.

Four near-trip widths end on different LOCK rails between TRAP/PULSE and
GEAR/PWL/`trtol=1` (RECORD-006). The TRAP attempts are unsettled. At hot
`res_wcs`, 50 MHz, REF leading, the combined assertion bracket meets the
band and width criteria using one edge from each setting. Each setting
alone supplies a one-sided bound. Measuring a shift in the settled trip
requires two-sided settled bounds under both settings. A carry-forward
decision still needs a tolerance convergence check at the bracketing widths.

The RECORD-012 reach screen estimates the closest width to a trip at which a
non-switching copy can pass the margin test. It exceeds 1% of `T_ref` in 22 of
37 fitted release trips at 24.4 MHz and 19 of 20 at 50 MHz (64 fits in all, of
810 trips). For those, the present settling rule is predicted not to produce a
passing bracket at any run length. This limits the qualification method and
excludes no candidate. A carry-forward decision at those corners needs a
settling bound justified by relaxation evidence, with every grade change
reported.

RECORD-003 provides the earlier provisional grid. Six saved observations
had complementary PFD pulses. The remaining saved widths that lacked a
drive check still require a measurement before they can bound a trip.

Carrying forward needs zero measured misses and zero missing PFD rows, settled
confirmation at the extremes and an explicit unresolved list. Returning to #296
needs a named binding requirement that the screened candidates fail, with
evidence identifying the condition.

DR-006 accepts that the committed detector's trip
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
signs. Complete the two-sign PFD ladders and confirm the measured worst
cases at all three frequencies before selecting a schematic. Layout, paired
mismatch and wrapper qualification follow separately. The current ratio
principle carries over to SG13CMOS5L. Rebuild its mirrors, resistor,
capacitor and Schmitt sizing for that process, then repeat the complete
two-sign and delay grids on the declared pins under DR-015 Decision 3a.
All SG13CMOS5L results for this mechanism are outstanding.
