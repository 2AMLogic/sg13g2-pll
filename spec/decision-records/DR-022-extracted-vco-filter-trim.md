# DR-022: trim selection on the SG13CMOS5L extracted-VCO grid

- **Status**: proposed
- **Date**: 2026-12-29
- **Decided by**: Builder, issue #763

## Context

Draft rows 6/6a require phase margin ≥45° and crossover strictly below
`f_ref/10`. R-6 asks which partial-corner results can count toward an operating
specification. At 3.3 V the extracted VCO can reach 51 of the 136 tested
(band, VCTRL interval, reference) tuples. Of these, 27 are reachable at all
45 MOS × resistor × temperature corners. [RECORD-013](../../sim/sg13cmos5l-loop-bandwidth-pm/records/RECORD-013-extracted-vco-filter-trim.md)

## Decision

Retain the 0.6 × 810 µm R1 and 40 × 40 µm C1. The following conditional trim rule
meets both limits in the continuous-time model across the reachable corners
and the assumed ±20.6% capacitor spread. All entries use N = 64. The record gives the
limiting values for all other reachable settings and identifies the
unreachable tuples. [per-tuple results](../../sim/sg13cmos5l-loop-bandwidth-pm/records/RECORD-013-extracted-vco-filter-trim.md#results-by-operating-point).

| Filter | Band | VCTRL (V) | Reference (MHz) | Trim (µA) | Reachable / 45 | Min PM (°) | Max crossover / ceiling (kHz) |
|---|---|---|---:|---:|---:|---:|---:|
| Current | 11 | 1.5–2.1 | 7.5 | 3.75 | 7 | 48.522 | 654.283 / 750 |
| Current | 11 | 2.1–2.7 | 9.0 | 5 | 3 | 46.745 | 592.426 / 900 |

At 7.5 MHz the PM minimum occurs at fs/bcs/−40 °C, pump up. At 9 MHz it
occurs at ff/bcs/27 °C, pump up. Both crossover maxima occur at ff/typ/−40 °C,
pump down. In both rows, minimum PM takes low C1, high C2 and low wiring
capacitance. Maximum crossover takes all three low.

## Alternatives considered

DR-020 uses R1 length 770 µm and C1 of 40 × 48 µm. With modeled devices
and the current layout wiring it supports the same two trims and adds one
conditional setting. The modeled extrema for all three are below.

| Band | VCTRL (V) | Reference (MHz) | Trim (µA) | Reachable / 45 | Min PM (°) at MOS/res/°C | Max crossover / ceiling (kHz) at MOS/res/°C |
|---|---|---:|---:|---:|---|---|
| 00 | 1.5–2.1 | 5.5 | 5 | 5 | 45.030 at fs/bcs/−40 | 383.809 / 550 at ff/bcs/−40 |
| 11 | 1.5–2.1 | 7.5 | 3.75 | 7 | 50.752 at fs/bcs/−40 | 630.437 / 750 at ff/typ/−40 |
| 11 | 2.1–2.7 | 9.0 | 5 | 3 | 48.915 at ff/bcs/27 | 569.760 / 900 at ff/typ/−40 |

The pump states and capacitor directions at these limits are the same as for
the current filter. The added setting has 0.030° of modeled PM headroom. No
tuple reachable at all 45 corners passes over spread with either geometry.

## Consequences

DR-020 remains a pre-layout proposal. Its outstanding 28-of-30 tuple check
uses different VCO inputs and must precede any schematic edit. Adoption
would also require a regenerated netlist, a filter redraw, LVS and fresh
PEX. The present evidence supports the two conditional current-filter
entries above. Full-range trim selection and the partial-coverage ruling in
R-6 remain open. Bands 01/10, 3.0/3.6 V, mismatch and closed-loop dynamics
are outside this comparison. [DR-020](DR-020-loop-filter-r1-c1-retune.md)
