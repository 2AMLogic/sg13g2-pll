# RECORD-003: PVT grid on the ring-first `pll_vco`, partial (#759)

**The common open-loop window is not established for either arm.** The batch
fleet was at its shared vCPU limit and many shards never ran.

- **DUT**: layout record `20261230-024900-abed8d59-vco`, `pll_vco.gds`
  sha256 `34262859ec52a5cbfe7fb3a7556e6b00cf8ccf0fb7bd72b1c3f27378585da8ef`;
  matched schematic `design/sg13cmos5l/netlist/vco.spice` at `abed8d59`.
  Both netlists are in [`netlist-snapshots/34262859/`](../netlist-snapshots/34262859/).
- **Grid**: the reference grid (`2AMLogic/sg13cmos5l-pll` at `d399bc44`), 135
  PVT conditions, 1836 units per arm.
- **Tools and models**: klt 0.10.16.dev562+g112e1aafc092 (client), ngspice 47
  on the fleet. Models and OSDI objects were staged from the RECORD-002
  installation; each report records their SHA-256.
- **PDK**: `ihp-sg13cmos5l` `f7bca32694fe3d58be0cc7d9df4b9f5db7161a14`,
  `ihp-sg13g2` release 0.3.0 (`5cccb161f7492697cfa52eb14dc03beb00bdca9e`).
- **Evidence**: [requests and reports](../reports/grid-34262859/),
  [shard job ids](../reports/grid-34262859/jobs.json),
  [per-point results](../corners/grid-34262859/results.csv),
  [computed summary](../corners/grid-34262859/summary.md). Rebuild the last
  two with `python3 testbench/reduce.py`.

## Coverage

| arm | `ok` | partial swing / unsettled / no oscillation | incomplete | PVT points fully simulated |
|---|---:|---:|---:|---:|
| `sch` | 831 | 0 | 1005 | 45 of 135 |
| `ext` | 1233 | 0 | 603 | 81 of 135 |

Every incomplete unit is in a shard with no collected result
(`lost_shard`). Every unit that returned passed the swing and period-agreement
rules.

## What the partial data bounds

Intersecting only the fully simulated points gives an outer bound: the other
points can only narrow it. **These are not supported ranges.**

| arm | window over all 135 conditions is at most (MHz) | from fully simulated points |
|---|---|---:|
| `sch` | 618.86 to 1087.88 | 45 |
| `ext` | 526.96 to 887.19 | 81 |

So the extracted arm's upper edge is **no higher than 887.19 MHz** (set so far
at `ss` with `res_bcs`, 125 C, 2.97 V). It may be lower. The two arms cover
different points, so their bounds are not a like-for-like comparison. Over the
726 points `ok` in both arms, extracted/schematic frequency is 0.780 to 0.862
(mean 0.837).

The nominal diagnostic request (six netlists, one point) completed on the
fleet: schematic 1.413 ns and full PEX 1.664 ns, matching RECORD-002.

## Open

- Run the missing units and re-reduce. Some shards were still running on the
  fleet when the client stopped; `jobs.json` lists every job id.
- Divider compatibility of the upper edge: **pending** #735.
