# DR-012: Row 3 retiming closure is not reachable by `dff_tg_hv` width sizing alone

- **Status**: proposed
- **Date**: 2026-11-11
- **Decided by**: Builder agent, issue #189
- **Related**: #189, #362, spec row 3, R-3, DR-001 (T1 items 8 and 9)
- **Evidence**: `sim/sg13cmos5l-divider-retiming-sizing/records/RECORD-001-xfrt-latch-sizing-sweep.md`, `sim/sg13cmos5l-divider-retiming-sizing/records/RECORD-002-retime-and-structural.md`, `sim/sg13cmos5l-divider-retiming-sizing/records/RECORD-003-capture-edge-waveform.md`

## Context

R-3 leaves two branches open: accept a lower top-of-band, or re-close the one-edge retiming at 1562.0 MHz
by a sizing campaign. RECORD-001 (this issue) ran the first part of that campaign.

## Decision

No spec change. Record that width sizing of the forward TGs, storage inverters, feedback and output
buffer of `dff_tg_hv` (8 variants incl. base) leaves the tt/27 and ff/-40 setup floor at 500 to 600 ps,
against a measured `t_arr` of 484.9 ps and a 640.2 ps period; only the ss/125 bracket improved
(1000-1500 to 600-700 ps). The sizing branch of R-3 is therefore not shown to close, and remains open
until a structural alternative is evaluated.

## Alternatives considered

- **Ratify a lower top-of-band now** — premature: this record is a partial campaign (no 9-corner retime of
  any resized variant), so it does not give the numeric bound ratifiers would need.
- **Continue width sizing only** — the data show no tt/ff sensitivity to it.

## Consequences

R-3 is unchanged. Follow-ups: retime the feedback-weakened variants at 9 corners; evaluate a structural
change (shorter ripple path, or an opposite-edge / pre-scaled retiming). Row 11's divider figure stays gated.

## Update (RECORD-002, issue #189 remaining increment)

Still proposed; spec unchanged. RECORD-002 retimed the feedback-weakened variants at the resolved corners
(N=64 and N=127) and evaluated one structural alternative (opposite-edge retiming of `XFRT`). Findings:

- Width sizing leaves the deck-arithmetic closing bound at 822 to 852 MHz at the worst resolved corner
  (tt/-40 C); 918 to 922 MHz at tt/27 C.
- Opposite-edge retiming raises it to 1301 MHz (tt/-40 C) and 1332 MHz (tt/27 C), still below 1562.0 MHz,
  and it does not give a single capture edge (k+0.5 vs k+1.5 depending on arrival).
- At ss/27 C and tt/125 C the divider core stops dividing between 1400 and 1562 MHz in every variant, so
  no `XFRT` change can reach 1562.0 MHz there; that needs chain-stage sizing.
- The in-situ `tfb - tdiv` data are consistent with next-edge (k+1) capture, not the one-period-late
  reading of RECORD-003, and conflict with the isolated setup deck. Unresolved.

Consequence: ratifiers should not choose a lower top-of-band from the 825 to 1277 MHz figures until a
waveform-level check of the in-situ capture edge is done. Layout and spec untouched.

## Update (RECORD-003, issue #362: the Finding 4 waveform check)

Still proposed; spec unchanged. RECORD-003 saved the `XFRT` D, CK, Q and internal nodes for the base chain at
1562 MHz, N=64, tt/27 C and tt/-40 C only (batch `wrdata`). Result:

- The rising `DIVOUT` edge is captured at the next CK edge (k+1) with a stretched clk->Q of 451 ps (tt/27 C)
  and 387 ps (tt/-40 C); the k+2 reading of nrange RECORD-003 Finding 4 is excluded for the rising edge.
- The falling `DIVOUT` edge is captured one period later (k+2): the first CK edge gives a marginal master
  capture that recovers; the retimed `FB` falls 1251 ps (tt/27 C) / 1122 ps (tt/-40 C) after `DIVOUT`,
  about one `T_vco` more than the rising delay, so the retimed output is duty-distorted at 1562 MHz.
- The isolated setup deck disagrees because it scores a capture only when `Q` is correct within T/4 (160 ps);
  the in-situ captures resolve in 387 to 488 ps. The 500 to 600 ps bracket bounds fast clk->Q, not logical
  correctness. Not reproduced in an isolated deck.

Consequence: the 825 to 1277 MHz deck-arithmetic figures are not a logical-failure bound and should not be
used alone to pick a lower top-of-band; whether duty-distorted, k+1/k+2 retiming at 1562.0 MHz is acceptable is
a ratification question, with the other seven corners' waveforms still missing. R-3 is unchanged.

## Update (RECORD-005, issue #514: the front end converted through XD2)

Still proposed; spec unchanged. RECORD-005 read RECORD-004's band-top units per FB period
(`swallows(XD_i) = ck_i - 2 * ck_(i+1)`) and extended the structural candidates from XD0 to XD1 and XD2
(schematic level, batch fleet). Findings:

- The N=127 miscounts at 1562 MHz of the XD0-replaced candidates are a missed swallow in XD1: every scored
  125 reads `XD0..XD4 = 1, 0, 1, 1, 1`. XD1 swallows only where the committed flop's clk->Q is 571 ps or less,
  because `mod1` reaches XD1's modulus register at least 1204 ps after the `ck1` edge that opened its window,
  before a NAND2 and an inverter, against the 1280 ps `ck1` period.
- With XD1 and XD2 converted as well, N=127 divides exactly at 1562 MHz at 8 of 9 corners (dynamic
  transmission-gate flops) and 6 of 9 (TSPC). `mos_ss`/27 C, one of the corners the RECORD-002 update recorded
  as stopping between 1400 and 1562 MHz, is exact for N=64 and N=127 at both band ends with the dynamic
  transmission-gate flops and for every screened point except N=127 at 1562 MHz with TSPC, so a structural
  change of the first three cells replaces the "needs chain-stage sizing" consequence there.
- `mos_tt`/125 C fails in XD0 by two measured mechanisms (the keeper-less transmission-gate flop's toggle loop
  does not settle within the period; the TSPC modulus register misses zeros that arrive after its precharge
  phase), and the keeper-less flop gives different verdicts on two correct simulators at 640 MHz. The TSPC
  front end also counts 128 at `mos_ss`/27 C and 2.97 V, in XD0.
- No per-corner bracket is measured for any converted design, and the 1562.0 MHz top of band is not exact for
  N=127 at all nine corners.

Consequence: R-3 is unchanged and no lower top of band follows from these endpoints. The remaining limit is
XD0 at 125 C and at the slow corners; the brackets, the all-code sweep and any landing stay on #514.

## Update (RECORD-006, issue #514: the mixed XD0 is exact at every screened point)

Still proposed; spec unchanged. RECORD-006 screens `tspc_mstg_xd2` on the batch fleet with the unchanged bench:
XD0 with the AOI31 swallow gate, the TSPC toggle flop, the keeper-less transmission-gate modulus flop and the
one-transmission-gate launch; XD1 and XD2 as `div23_cell_fast`. Findings:

- It divides exactly at all 36 endpoint units: N=64 and N=127 at 640 and 1562 MHz at all nine corners. It is
  the first candidate exact for N=127 at the band top at every corner, and the three corners where the TSPC
  front end of the RECORD-005 update counts 128 (`mos_ss`/27 C, `mos_tt`/125 C, 2.97 V) are exact.
- The two XD0 mechanisms of the RECORD-005 update are absent on the fleet dumps: the one-shot is high for
  0.76 to 1.16 CK periods at every corner, and XD0's launch is valid 121 ps or more before the next CK rise
  at 125 C and 1562 MHz.
- On the unchanged retimer both FB polarities capture at k+1 at `mos_tt`/27 C, `mos_sf`, `mos_fs` and -40 C,
  at k+2 at `mos_ss`/27 C and 125 C, and rising at k+1 with falling at k+2 at `mos_ff`, 2.97 V and 3.63 V.
  Every count is taken on FB and none changes.
- At 640 MHz it draws 45 to 49 % less `VDD_DIV` current than the committed chain at every corner.
- The modulus flop's keeper-less master node reaches 73 to 80 % of VDD at the band top at `mos_ss`, `mos_fs`,
  125 C and 2.97 V. It is exact there, with about half the noise margin of a full-swing node, and extraction
  adds capacitance to it.
- Not shown: every N from 64 to 127 at 1562 MHz at all nine corners. The all-code sweep is partly measured
  because the fleet held about two workers for every client, and no per-corner bracket is measured. Nothing is
  landed under `design/`.

Consequence: R-3 is unchanged and no lower top of band follows from these endpoints. What remains is the
all-code sweep, the brackets and the landing of this candidate, with a keeper on the modulus master node as
the first variant to screen if the extracted chain loses a corner.

## Update (RECORD-007, issue #514: every N exact at 1562 MHz at all nine corners; the front end is landed)

Still proposed; spec unchanged. RECORD-007 completes the all-code sweep of `tspc_mstg_xd2` on the batch fleet
and measures its per-corner brackets, and DR-019 lands the design under `design/` on both PDK trees. Findings:

- Every integer N from 64 to 127 divides exactly at 1562.0 MHz at all nine corners: 576 of 576 units, five scored
  FB periods each, no miscount at any code.
- N=64 and N=127 are exact at every one of the 16 coarse frequencies from 640 to 1562 MHz at 5 of the nine
  corners, so the per-corner bracket is one-sided at every measured corner (exact up to the band top); the other
  4 coarse launches were refused by the fleet: the RECORD-001 bounds of 880 to
  1312 MHz for N=64 and 656 to 880 MHz for N=127 are replaced by a design exact at the ceiling itself, and the
  640 MHz floor DR-018 measured is kept.
- The retimed `FB` capture edge and the `VDD_DIV` current are RECORD-006's (same decks): k+1 at four corners,
  k+2 at two, mixed at three; 45 to 49 % less current than the committed chain at 640 MHz.
- The `_first` cells DR-017 and DR-018 sized are no longer instantiated; those records stay the measured history
  of the sized cell. `divider_chain` is `STALE_PENDING` under #735 until the redraw's LVS, ERC and PEX land.

Consequence: R-3 is unchanged and no lower top of band follows. The structural follow-up this record named is
closed at schematic level; what remains is the extracted chain (#735, with the keeper on XD0's modulus master
node as the first variant if a corner is lost) and the ratification of the k+1/k+2 retiming, which this update
does not settle.
