# DR-016: The first ÷2/3 cell of `divider_chain` is `div23_cell_first`, whose swallow one-shot re-times `P.Q` instead of `MODIN.Q`

- **Status**: proposed
- **Date**: 2026-12-20
- **Decided by**: Builder agent, issue #515
- **Related**: #515 (this repair), #514 (the 1562 MHz front-end redesign, which may
  replace this cell), #519 (layout, LVS and PEX refresh), spec row 3, DR-001
  Decision 3 ("one cell to verify, replicated"), DR-012
- **Evidence**: `sim/sg13cmos5l-divider-max-frequency/records/RECORD-002-hot-divider-modulus-diagnosis.md`,
  `sim/sg13cmos5l-divider-max-frequency/records/RECORD-003-hot-divider-modulus-repair.md`

## Context

DR-001 Decision 3 chose the cascaded ÷2/3 chain and listed "one cell to verify,
replicated" as its consequence. RECORD-002 measured the cost of replicating one
cell into the first stage. A `div23_cell` limits each swallow to one clock cycle
with `MODOUT' = MODIN.Q`: the stage re-times its own MODIN and ANDs it back into
the swallow term `t1 = MODIN.P.MODOUT`. In the first stage MODIN is launched by
that cell's own `Q`, through the next cell's MODOUT flop, so the capture has to
fit one CKIN period: two `dff_tg_hv` clk-to-Q delays plus NAND2 and INV, 1.65 ns
at `mos_tt`/125 C against the 1.5625 ns period at 640 MHz. The flop captures
the pulse two CK periods late, after MODIN has de-asserted, so the swallow term
never asserts in that cycle. At 125 C and 640 MHz, with N=127, the frozen chain
counts 126 input cycles per feedback period at `mos_ss`, `mos_sf`, `mos_fs` and
`mos_tt`, and 127 at `mos_ff`. The two additional odd-word spot checks were at
`mos_tt`, where N=65 counted 64 and N=95 counted 94 (RECORD-002 and RECORD-003,
Part A).

## Decision

No spec change. On both PDK trees the first stage of `divider_chain` (XD0) is
`div23_cell_first`:

- identical to `div23_cell` in logic, devices and sizing except that the AND
  gate before the MODOUT flop takes `P` where `div23_cell` takes `MODIN`, so
  the one-shot is `MODOUT' = P.Q`;
- the swallow term remains `t1 = MODIN.P.MODOUT`. MODOUT holds the value of
  `P.Q` sampled at the preceding active CK edge. With P asserted, sampling Q
  high opens the one-cycle swallow window even after Q has fallen. In the
  repaired `mos_tt`/125 C trace at 498.38 ns, Q is 0.0066 V while MODIN,
  MODOUT and t1 are each about 3.30 V.
- the next cell's modulus now reaches the swallow term through MODIN directly,
  with two CKIN periods instead of one;
- with `P = 0` the MODOUT flop holds 0, where `div23_cell`'s follows
  `MODIN.Q` to no effect (`P = 0` already forces `t1 = 0`), so even words
  switch no more than before;
- stages XD1..XD5 keep `div23_cell`: their MODOUT feeds the previous stage
  and has two or more CKIN periods for that capture.

`div23_cell_first`'s MODOUT output has no downstream consumer.

## Alternatives considered

- **Wider gates on the launch path** — RECORD-002 probe P2: doubling the four
  drivers leaves the flop clk-to-Q within 2 %, because it is set by the flop's
  own clock buffer and pass gates; the path stays 1.65 ns.
- **Clock the next cell one inverter earlier (a `QN` tap)** — RECORD-002 probe
  P3: closes `mos_tt`/125 C by 0.057 ns and is still 0.127 ns late at
  `mos_ss`/125 C. It shortens the same one-period path without removing it.
- **Drop MODOUT from the swallow term (`t1 = MODIN.P`)** — not a one-shot: with
  MODIN high at two consecutive decision edges the stage would swallow every
  cycle and `Q` would never rise again. The MODOUT term is what ends a swallow.
- **Delay XD0's capture clock** — the `MODIN.Q` pulse is only valid for about
  0.9 ns per period at 125 C, so the extra margin would come from clock duty
  and from a delay chain tracking a flop delay across PVT; neither is
  characterised here.
- **Apply `MODOUT' = P.Q` to all six stages** — the same logic change in
  `div23_cell` itself. It would re-time the one-shot of five stages whose
  capture RECORD-002 shows succeeding, and retire the one-cell chain DR-001
  named, to fix a path only XD0 has. Stages XD1..XD5 keep their verified cell.
- **A faster first-stage flop (TSPC / E-TSPC)** — DR-001's deferred, swappable
  first-cell fallback. It addresses the 1562 MHz closure (#514), not this
  one-period capture, which fails from 640 MHz.

## Consequences

- The chain has two cells to verify instead of one. `design/lib/netlist-export.sh`
  lists `div23_cell_first` in the `divider_chain` export's expected subcircuits
  on both PDK trees, and `manifests/inventories/item-1.json` has 50 schematics.
- For N=64, the repaired chain matches RECORD-001's verdict at every coarse point
  of the 9-corner grid. Its scored FB edges move by at most one 20 ps timestep.
- N=127 has no N−1 failures in the swept 640 to 1562 MHz grid (RECORD-001
  had 52 N=127 units at a flat 126). It is exact at 640 MHz at all nine
  corners, and its last-exact frequency rises at every corner, to within one
  coarse step of N=64's at seven of them. The N=65 and N=95 spot checks are
  exact on the repaired chain at `mos_tt`/125 C and 640 MHz.
- The remaining N=127 miscounts are all at or above N. At every corner's first
  failing point the per-stage cascade is `128/63/31/15/7/3/1/1` (RECORD-003):
  `128 - 2*63 = 2` where `P0 = 1`, so XD0 divides one cycle too many (two
  ÷3 cycles per FB period) and every later stage is exact. The only
  one-clock-period loop left in `div23_cell_first` is MODOUT (clk-to-Q) →
  NAND3 → INV → NOR → the toggle flop's D, the loop `div23_cell` always had
  after a successful capture; RECORD-003 does not probe which edge inside
  XD0 loses that race. That probe and the 1562 MHz closure are #514's.
  Stages XD1..XD5 still carry the one-own-period capture that XD0 gave up:
  RECORD-003 measures that launch chain at 1.08 to 1.52 ns, and XD1's clock
  period is two or three CKIN periods (1.28 to 1.92 ns at 1562 MHz), so #514
  should check XD1's modulus capture at top of band rather than assume XD0
  is the only stage to fail.
- Not measured here: the supply current of the repaired chain, and the
  switching cost of XD0's MODOUT flop, which now follows `Q` instead of the
  next cell's swallow requests. #514 reports `VDD_DIV` current for the
  candidate it carries.
- Layout, LVS and PEX of the new cell belong to #519. #514's structural
  redesign can replace XD0 wholesale; its acceptance should keep RECORD-003's
  640 MHz nine-corner exact-divide criterion for whatever cell lands there.
