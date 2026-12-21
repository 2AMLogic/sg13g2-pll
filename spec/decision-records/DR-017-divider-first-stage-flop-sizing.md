# DR-017: The first divider stage's toggle flop drives its clock chain and Q at 1.25x the unit inverter width

- **Status**: proposed
- **Date**: 2026-12-21
- **Decided by**: Builder agent, issue #519
- **Related**: #519 (this sizing and its extracted evidence), #514 (the 1562 MHz
  front-end redesign, which can replace this cell), #515 (the registered-modulus
  repair this cell keeps), spec row 3, DR-001 Decision 3, DR-002 Decision 0,
  DR-016
- **Evidence**: `sim/sg13cmos5l-klt-pex-signoff/records/RECORD-006-divider-640mhz-pex-compare-extracted-fb-stopped.md`,
  `sim/sg13cmos5l-klt-pex-signoff/records/RECORD-007-divider-640mhz-extracted-loading-diagnosis-cell-locality.md`,
  `sim/sg13cmos5l-klt-pex-signoff/records/RECORD-008-divider-640mhz-order-search-forward-weights-hot-bracket.md`,
  `sim/sg13cmos5l-klt-pex-signoff/records/RECORD-009-divider-640mhz-first-stage-sizing-matched-comparison.md`

## Context

The extracted `divider_chain` stopped dividing at 640 MHz because its wire, not
the deck, loaded the first stage (RECORD-006, RECORD-007). The cell-locality
placement brought the matched comparison to 6 of 8: at `mos_tt`/27 C the
extracted chain counts exactly, at 125 C the first stage drops clock edges
(14 `ck1` edges for 41 input edges, N=64 and N=127 alike). RECORD-008 measured
the bracket: the extracted first stage divides by two through 608 MHz and
fails at 640 MHz, while the schematic stage passes at 864 MHz (RECORD-003).
RECORD-008 section 2 shows the placement search is within a few fF of what the
single-row routing style allows, so the remaining remedy is drive.

On the RECORD-008 extraction, scaling the six devices of `XD0.XDFFQ`'s clock
inverters (`XICLK`, `XICKBB`) and Q driver (`XBQ`) by a constant width is the
control that restores the divide. Refining that control between the scales
RECORD-008 tested gives 16, 17, 18 and 20 rising `ck1` crossings at 1.65 V on
both words at x1.05, x1.10, x1.15 and x1.20, respectively. At x1.10, N=64
completes 16 rises from 0.33 V to 2.97 V. At x1.20, the N=127 swallow path
(`net1`) toggles twice. At x1.25, `net1` toggles 20 times at N=127 and the
cascade gives 20/10/5/3/2 on both words (RECORD-009 section 2). x1.25 is
therefore the smallest tested width scale that restores the short-probe
cascade on both words and MODOUT toggling at N=127 at `mos_tt`/125 C and
640 MHz.

## Decision

No spec change. On both PDK trees the first stage's toggle flop, XD0's `XDFFQ`
in `div23_cell_first`, is `dff_tg_hv_first`:

- `dff_tg_hv_first` is `dff_tg_hv` with three of its seven inverters on
  `inv1p25x_hv` instead of `inv_hv`: the clock inverters `XICLK` and `XICKBB`
  and the Q driver `XBQ`. `inv1p25x_hv` is `inv_hv` with every width scaled
  by 1.25: PMOS 6.25u, NMOS 2.5u, `l=0.5u` as before. No other value changes;
- the topology, every instance name, the four latch inverters (`XIM`, `XIMF`,
  `XIS`, `XISF` on `inv_hv`), the four transmission gates and the pin
  interface are `dff_tg_hv`'s, and `div23_cell_first`'s registered modulus
  (DR-016) is untouched;
- every other `dff_tg_hv` instance keeps `inv_hv` throughout: XD0's `XDFFM`,
  XD1..XD5 and the retime flop `XFRT`;
- `inv_hv` and `dff_tg_hv` themselves are unchanged, so the other five blocks'
  exports are byte-identical.

The size is necessary and measured, not sufficient. On the sized layout's own
extraction the first stage divides by two again at `mos_tt`/125 C and 640 MHz
on both words, and the matched comparison passes 7 of 8 points (RECORD-009).
The hot N=127 point counts 128: the swallow's return path, MODOUT's clk-to-Q
through `XN3`, `XI1` and `XNOR` to the toggle flop's D, reaches D at the
sampling edge. That path has no device of `XDFFQ` in it, and widening
`XDFFQ`'s six devices further changes nothing there (x1.5 and x2 overall still
count 128). Widening the whole swallow path of XD0 by the same 1.25 restores
127 in a control on the same extraction; that is a second sizing decision,
outside the scope this record decides.

## Alternatives considered

- **x1.5 or x2 on the same six devices** -- pass the RECORD-008 64 ns control
  with a faster `ck1` rise (0.403 and 0.341 ns against 0.458 ns). On the
  640 MHz settled comparison they count 128 like x1.25 (RECORD-009 section 7).
  In the 672 MHz short probes on the sized extraction, x1.375 and x1.5
  overall give 17 and 18 rising `ck1` crossings per 43 `CKIN` crossings on
  both words, up from 15 at x1.25. Both still fail, and the limiting path at
  672 MHz remains undetermined (section 5).
- **Widening the swallow path of XD0** applies x1.25 to 18 MOS devices across
  one flop and five gates. The control widens six devices in `XDFFM` (clock
  inverters and Q driver), two in `XN2` (Q branch), two in `XI2`, four in
  `XN3` (MODOUT and MODIN branches), two in `XI1` and two in `XNOR` (Q branch).
  It restores N=127 at 125 C and 640 MHz on the sized extraction. The tested
  smaller controls (`xdffm`, `launch`, `term` and `xdffm,launch`) all count
  128. Standalone `xnor` and three-group combinations remain untested, so the
  minimum sufficient sizing remains undetermined. The 18-device control is
  the candidate for a separate sizing decision under #519.
- **Parameterising `inv_hv` and `dff_tg_hv`** -- the sizing could be an instance
  parameter with the unit size as default. That edits two cells every block
  instantiates and puts every block's export in play; two local cells leave the
  other five exports byte-identical.
- **Sizing every flop or every stage** -- XD1..XD5 have at least twice XD0's
  period budget and pass the extracted comparison at both temperatures
  (RECORD-006 to RECORD-009). Widening them adds load for no measured gain.
- **Shorter wires** -- RECORD-008 section 2: the remaining first-stage wire
  joins the n- and p-groups of two chunks, and a Metal4 trunk saves 6 % per
  um against the deck's sidewall-dominated coefficients.
- **A faster first-stage topology** -- DR-001's deferred fallback and #514's
  subject. It addresses 1562 MHz, not the 640 MHz closure this record steps
  toward.

## Consequences

- `design/lib/netlist-export.sh` lists `dff_tg_hv_first` and `inv1p25x_hv` in
  the `divider_chain` export's expected subcircuits on both PDK trees, and
  `manifests/inventories/item-1.json` has 54 schematics. Both `divider_chain`
  exports change; the device count (394) and net count (181) do not.
- The layout plan gains two width-variant groups of three devices, which the
  cell-locality split keeps inside XD0's run of placement groups. The sized
  layout record passes DRC, LVS and ERC (RECORD-009 section 3).
- The matched 640 MHz comparison moves from 6 of 8 to 7 of 8. The margin on
  the first stage's divide-by-two at 125 C is one tested step (640 MHz passes,
  672 MHz fails), and the hot N=127 point stays open until the swallow path is
  sized. The decision is tied to `mos_tt`; it is not a nine-corner result.
- The first stage draws more switching current than before; the supply
  current of the sized chain is not measured in this record.
- #514 can replace XD0 wholesale. Its acceptance should keep RECORD-003's
  exact-divide criterion for whatever cell lands there and treat this size as
  the 640 MHz floor it measured.
