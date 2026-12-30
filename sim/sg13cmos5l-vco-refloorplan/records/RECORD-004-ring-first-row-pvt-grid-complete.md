# RECORD-004: PVT grid on the ring-first `pll_vco`, complete (#759)

**Both arms have a common open-loop window over all 135 conditions.** All 1836
units of each arm are `ok`: none incomplete, non-oscillating, partial-swing or
unsettled. This completes the grid of
[RECORD-003](RECORD-003-ring-first-row-pvt-grid-partial.md).

- **DUT**: layout record `20261230-024900-abed8d59-vco`, `pll_vco.gds`
  sha256 `34262859ec52a5cbfe7fb3a7556e6b00cf8ccf0fb7bd72b1c3f27378585da8ef`,
  unchanged since RECORD-002. `ext` is its full extraction
  (`layout-full`, decap retained); `sch` is the matched schematic
  `design/sg13cmos5l/netlist/vco.spice` at `abed8d59`.
- **Netlists** ([snapshots](../netlist-snapshots/34262859/), sha256):
  `sch.spice` `960cee0e...`, `layout-full.spice` `c68d5459...`. Each grid
  report's `netlist_closure` carries the one for its arm.
- **PDK**: `ihp-sg13cmos5l` `f7bca32694fe3d58be0cc7d9df4b9f5db7161a14`,
  `ihp-sg13g2` release 0.3.0 (`5cccb161f7492697cfa52eb14dc03beb00bdca9e`).
  All grid reports record the same staged model and OSDI SHA-256 values.
- **Tools**: ngspice 47 on the fleet (backend `batch`). Client klt for the
  first submission is 0.10.16.dev562+g112e1aafc092 as stated in RECORD-003 (and
  recorded in `attr.sim.json.gz`), but the provenance of its four grid reports
  (`main_*`, `fill_*`) names 0.10.17.dev127+g6e1caf0e336e. The `topup*`
  reports name 0.10.17.dev176+gc5ec5c2239c1.
- **Input check**: `reduce.py` refuses a grid or top-up report whose recorded
  DUT netlist is not its arm's snapshot, or whose staged model and OSDI hashes
  differ from [`model-inputs.json`](../testbench/model-inputs.json).
- **Differences from the reference inputs** (`2AMLogic/sg13cmos5l-pll` at
  `d399bc44`): the netlists are this repository's; the OSDI objects are those
  of [RECORD-002](RECORD-002-ring-first-row-nominal-pex.md), where `psp103`
  and `psp103_nqs` differ from the cold-start list.
- **Evidence**: [requests and reports](../reports/grid-34262859/),
  [per-point results](../corners/grid-34262859-complete/results.csv) (its
  `report` column names the source of every unit),
  [computed summary](../corners/grid-34262859-complete/summary.md). Rebuild
  the last two with `python3 testbench/reduce.py`.

## How it was completed

RECORD-003 had no collected result for 16 shards (1608 units). The original
reports list 12 of them as `unlaunched` and four (402 units, including
`klt-sim-436df7308c62` in `main_sch`) as `unknown`; no terminal fleet state is
recorded here for those four, so they may have started.
`testbench/topup.py` wrote requests for exactly the 1608 units (1005 `sch`, 603
`ext`), with `gen.py`'s decks, netlists, measurements and options. Their
reports are `topup*` in the evidence directory. No unit that had a collected
result was run again or replaced.

## Common window (MHz)

135 conditions: every declared process section, -40 / 27 / 125 C, 2.97 / 3.3 /
3.63 V (3.63 V is above the PDK's HV rating).

| arm | all supplies | 2.97 and 3.3 V | 3.3 V only |
|---|---|---|---|
| `sch` | 619.38 to 1087.88 | 619.38 to 1087.88 | 611.69 to 1138.77 |
| `ext` | **526.96 to 855.94** | 526.96 to 855.94 | 522.94 to 907.64 |

The three band-selection rules (re-chosen at every PVT point; one code per die;
one code for all) give the same window in every cell of this table. Band code
`11` alone covers it.

Limiting conditions over all supplies, `VCTRL` at its grid end:

| arm | edge | process | temp | supply | band | `VCTRL` |
|---|---|---|---:|---:|---|---:|
| `ext` | upper, 855.94 | `ss` (`res_wcs`) | 125 C | 2.97 V | `11` | 2.7 V |
| `ext` | lower, 526.96 | `ss` with `res_bcs` | -40 C | 2.97 V | any | 0.3 V |
| `sch` | upper, 1087.88 | `ss` (`res_wcs`) | 125 C | 2.97 V | `11` | 2.7 V |
| `sch` | lower, 619.38 | `ss` with `res_bcs` | -40 C | 2.97 V | any | 0.3 V |

Over the 1836 matched points, extracted/schematic frequency is 0.777 to 0.863
(mean 0.835). The #759 target of greater than 0.78 is defined at the nominal
point, where it is 0.850 (RECORD-002); some PVT points are below 0.78.

## Limits

- The window belongs to the VCO alone. **Divider compatibility of the 855.94
  MHz upper edge is pending** #735 (no extracted divider limit for the current
  front end).
- The extractor is a first-order lumped model (RECORD-002).
- There is no ratified frequency specification here; this is not a spec pass.
