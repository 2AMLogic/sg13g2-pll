# DR-024: The divider's XD0 to XD2 front end is drawn at the 3.3 V minimum gate length

- **Status**: proposed
- **Date**: 2026-12-30
- **Decided by**: Builder agent, issue #735
- **Related**: DR-019 (the front end this re-sizes), DR-002 Decision 0, #735, spec row 3, R-3,
  row 1, row 11
- **Evidence**: `sim/sg13cmos5l-divider-max-frequency/records/RECORD-014-dr024-gate-length.md`

## Context

DR-019's front end, drawn and extracted, divides by 253 instead of 127 at `mos_tt`/27 C/2.97 V,
1562 MHz (RECORD-012). Two other placements did not recover it, and RECORD-013's width edits
needed XD0 at three times its drawn width and 4.00 mA. Every device in the chain was drawn at
L = 0.5 um. The 3.3 V devices' DRC minimum is 0.45 um for NFET (`Gat.a3`) and 0.40 um for PFET
(`Gat.a4`), which RECORD-013 did not try.

## Decision

On both PDK trees, every device in XD0, XD1 and XD2 is drawn at L = 0.45 um (NFET) or 0.40 um
(PFET). Widths, topology, pinout and device count are unchanged.

- `swallow_aoi31`, `dff_tspc`, `and_tg`, `dff_dynamic_tg` are used only by the front end and
  are re-sized in place.
- `inv_hv`, `nand2_hv` and `tgate_hv` are shared with other blocks, so the front end
  instantiates new `inv_hv_lmin`, `nand2_hv_lmin` and `tgate_hv_lmin` cells.
- XD3 to XD5, XFRT and every other block are unchanged.

No spec change: row 3's bound, row 1's 1562.0 MHz ceiling and R-3's text stay as written.

## Current cost

Negative: the re-sized front end draws less than DR-019's in schematic simulation. Mean
`VDD_DIV` current over the 18 endpoint conditions at each frequency (RECORD-014):

| Schematic mean | DR-019 | DR-024 |
|---|---:|---:|
| 640 MHz | 0.856 mA | 0.797 mA |
| 1562 MHz | 2.083 mA | 1.957 mA |

On the failing point the extracted netlist edit draws 2.35 mA against the miscounting
baseline's 1.61 mA (a divider that miscounts is not a like-for-like load), and the smallest
passing width-only variant drew 4.00 mA.

## Alternatives considered

- **Width sizing** (RECORD-013): passes the one point only at XD0 x3 with XD1 x2 or x2.5, at
  4.00 mA or more.
- **Minimum length on XD0 alone**: counts 128 on the failing point (RECORD-014).
- **Minimum length plus wider XD0 and XD1** (RECORD-014, `lmin_w0_*`): passes the point at
  2.50 to 3.84 mA. Not screened at other codes. It is a lead for the misses below.
- **Keeper on the modulus flop** (DR-019's named first variant), alone: does not recover the
  point (RECORD-014, `keeper_m`, `keeper_ms`). The static modulus flop was not screened.
- **Minimum length on the whole chain**: passes the point, but changes XD3 to XD5 and XFRT,
  which are not where the failure is.

## Consequences

- Schematic: all 36 endpoint and all 576 all-code units are exact (RECORD-014).
- Extracted: the redrawn layout is exact at the recorded failing point, all 36 endpoint units
  and 572 of 576 all-code units. **It does not close #735**: N=66, 75, 77 and 79 miss by one
  count at `mos_ss`, 27 C (RECORD-015). Widening XD0 by 1.25 recovers those four in a netlist
  edit; that is a lead, not part of this decision.
- Minimum-length devices have more threshold variation and leakage than 0.5 um ones. Neither
  mismatch Monte Carlo nor leakage has been run for this front end.
- The SG13G2 export changes with the CMOS5L one. Its evidence is the CMOS5L run on the shared
  device models; no SG13G2 layout exists.
- The 640 MHz floor is checked at N=64 and N=127 at nine corners (schematic and extracted).
