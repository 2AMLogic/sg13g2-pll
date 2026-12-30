# RECORD-015: DR-024 production extraction over both nine-corner matrices

**Qualification under #735 remains open.** The redrawn divider passes the recorded failing case
and every endpoint unit, and misses 4 all-code units.

| Matrix | Units | Exact (every scored FB period counts N) | Missed | Fleet jobs |
|---|---:|---:|---:|---:|
| `detail`: N=64 and 127 at 640 and 1562 MHz | 36 | 36 | 0 | 3 |
| `alln`: every N from 64 to 127 at 1562 MHz | 576 | 572 | 4 | 36 |

## The recorded points, against the baseline

| N | MOS / °C / V, 1562 MHz | DR-019 extraction `c07fceff` | DR-024 extraction `60e7d4e3` |
|---:|---|---|---|
| 127 | tt / 27 / 2.97 | 253, 253; 1.608 mA | **127 ×5**; 2.348 mA |
| 64 | tt / 27 / 3.30 | 64 ×5; 2.675 mA | **64 ×5**; 2.575 mA |

Both DR-024 values were first measured as single local units and repeat in the fleet matrix.

## Misses

All are one count high or low, at `mos_ss`, 27 °C, 3.3 V. The same codes pass in schematic.

| N | Word (P5..P0) | MOS | °C | VDD | MHz | CKIN per scored FB period |
|---:|---|---|---:|---:|---:|---|
| 66 | 000010 | mos_ss | 27 | 3.3 | 1562 | 65, 66, 66, 66, 66 |
| 75 | 001011 | mos_ss | 27 | 3.3 | 1562 | 74, 76, 75, 74, 76 |
| 77 | 001101 | mos_ss | 27 | 3.3 | 1562 | 76, 77, 78, 77, 77 |
| 79 | 001111 | mos_ss | 27 | 3.3 | 1562 | 80, 79, 79, 78, 79 |

## Divider current and power (row 11)

Mean `VDD_DIV` current over the 36 extracted endpoint units, averaged from `2N/f` to `7.5N/f`,
CKIN = CKIN_VCO, FB and DIVOUT unloaded; power is that current times the unit's supply. The nine
corners are RECORD-007's (five MOS corners at 27 °C/3.3 V, tt at -40 and 125 °C, tt at 2.97 and
3.63 V).

| Frequency | Units | Mean current (mA), range | Mean power (mW), range |
|---|---:|---|---|
| 640 MHz | 18 | 1.097 (0.927 to 1.277) | 3.631 (2.753 to 4.637) |
| 1562 MHz | 18 | 2.652 (2.247 to 3.102) | 8.776 (6.674 to 11.262) |
| all | 36 | 1.874 | 6.204 |

## Lead for the next increment

[Sixteen netlist edits](../corners/pex-dr019-lmin/screen/failing-codes.csv) of this extraction at
the four missing codes all count exactly. The smallest widens XD0 alone by 1.25. These are not
drawn circuits and were not run at any other code or corner.

## Provenance

- Layout record `20261230-155727-357e023a`; GDS SHA-256
  `ecdad0416394ded2e1817037e970ca95034bb73bcea4dfe8152ceaa2a1ee034e`.
- Raw extraction, staged verbatim:
  [`refresh735/lmin/pll_divider_chain.pex.spice`](../../sg13cmos5l-klt-pex-signoff/reports/refresh735/lmin/pll_divider_chain.pex.spice),
  SHA-256 `60e7d4e34fd2a09524592ab13f6955236e50ef6fa704e38ff052e8a991f9feba`.
- PDK revisions: `ihp-sg13cmos5l` `f7bca32694fe3d58be0cc7d9df4b9f5db7161a14` and `ihp-sg13g2`
  `5cccb161f7492697cfa52eb14dc03beb00bdca9e`;
  [staged model hashes](../corners/pex-dr019-lmin/staged_pdk.sha256.csv).
- Spot batch fleet, ngspice-47, runner klt 0.10.0. Tables:
  [endpoints](../corners/pex-dr019-lmin/extracted/maxfreq-detail.csv),
  [all codes](../corners/pex-dr019-lmin/extracted/maxfreq-alln.csv), with each request's deck
  digests, shard map (fleet job IDs) and full report beside them.

To reproduce, run `gen_maxfreq_requests.py {detail,alln} --pex` with the raw extraction above as
`--dut-snapshot`, then `klt sim` and `collect_maxfreq.py` as in RECORD-012.
