# DR-018: The first divider stage's swallow path carries the same 1.25x widths as its toggle flop

- **Status**: proposed
- **Date**: 2026-12-21
- **Decided by**: Builder agent, issue #519
- **Related**: #519 (this sizing and its extracted evidence), #514 (the 1562 MHz
  front-end redesign, which can replace this cell), #515 (the registered-modulus
  repair this cell keeps), spec row 3, DR-001 Decision 3, DR-002 Decision 0,
  DR-016, DR-017
- **Evidence**: `sim/sg13cmos5l-klt-pex-signoff/records/RECORD-009-divider-640mhz-first-stage-sizing-matched-comparison.md`,
  `sim/sg13cmos5l-klt-pex-signoff/records/RECORD-010-divider-swallow-path-sizing-matched-chunks.md`

## Context

DR-017 sized the first stage's toggle flop and moved the matched 640 MHz
comparison from 6 to 7 of 8; the hot N=127 point still counted 128. RECORD-009
section 7 measured why: after the swallowing CKIN edge MODOUT falls at 939 ps
and the toggle flop's D, three gates later, crosses mid-supply at 1567 ps
against the next edge at 1562 ps, so that edge's toggle is missed. No device
of `XDFFQ` is on that path -- widening its six devices to x1.5 or x2 still
counts 128 -- while a control widening the whole swallow path of XD0 by the
same 1.25 counts 127 on all five settled periods on the same extraction.
The four smaller selections tested there (MODOUT flop, launch, swallow
term, and MODOUT flop plus launch) each count 128. The path is the
one-clock-period loop DR-016 named and left unprobed: MODOUT's clk-to-Q
through `XN3`, `XI1` and `XNOR`
to the toggle flop's D, with the launch from Q through `XN2` and `XI2` into
the MODOUT flop beside it.

## Decision

No spec change. On both PDK trees the eighteen swallow-path devices of
`div23_cell_first` carry DR-017's 1.25x widths (PMOS 6.25u, NMOS 2.5u,
`l=0.5u`), on the branches the control names:

- `XDFFM`, the MODOUT flop, is `dff_tg_hv_first` (six devices);
- `XI1` and `XI2` are `inv1p25x_hv` (four);
- `XN2` is `nand2_hv_first`: `nand2_hv` with its A2 branch, Q's, widened
  (`MP2`, `MN2`); `XN3` is `nand3_hv_first`: `nand3_hv` with its A1 and A3
  branches, MODIN's and MODOUT's, widened (`MP1`, `MP3`, `MN1`, `MN3`) and
  its P branch at the unit widths (six);
- `XNOR` is `nor2_hv_first`: `nor2_hv` with its A branch, Q's, widened
  (`MP1`, `MN1`) (two).

Each `_first` gate is the shared gate with only those devices widened;
topology, instance names and pin interfaces are the shared gate's, and the
shared gates are unchanged, so the other five blocks' exports are
byte-identical. With DR-017's six, twenty-four devices of XD0 carry the
1.25x widths; XD1..XD5 and `XFRT` keep the unit cells, and the registered
modulus (DR-016) is untouched. The minimum sufficient sizing remains
undetermined. The smaller selections were tested on RECORD-009's extraction,
and the passing matched-chunk extraction has yet to be screened with a subset.

On the sized design's first extraction with packed width-variant pieces,
the hot point counts 126. The `dmodout` transition leads the sampling edge
by 21–22 ps in the failed MODOUT capture (RECORD-010 sections 3–7). The layout
flow now cuts a cell's width variant on the cell's own sub-block boundaries so each sized
piece sits beside the unit-width piece of its sub-blocks, and ranks the
launch and return nets with the toggle loop; on that extraction the hot
point is exact (RECORD-010 sections 8-10). That is a floorplan change under
#519, not part of this decision, but the two land together: the sizing is
only demonstrated on a wire that keeps it local.

## Alternatives considered

- **The control as RECORD-009 measured it, on the flow's packed chunks** --
  the launch into the MODOUT flop fails: `XI2` lands two groups from `XN2`,
  `XD0.nm` grows from 28 to 322 um of trunk, and the hot point counts 126
  (RECORD-010 section 6).
- **A faster Q driver instead** -- x1.5 on the toggle flop's `XBQ` opens the
  one-shot again on that extraction and the count returns to 128, the
  release failure; x1.5 on both flops' `XBQ` with `XNOR`'s t1 branch, and
  with every gate of XD0 whole at x1.25, still count 128 (RECORD-010
  section 7). The tested sizing controls on that wire all miscount.
  Whether another sizing would work on that wire remains unknown.
- **Leaving the two branches Q drives at the unit widths** -- un-widening
  `XN2`'s and `XNOR`'s Q branches together on that extraction gives 137/138.
  Each branch's individual necessity remains unknown.
- **Sizing the whole of XD0** -- every gate and both flops: no measured gain
  on the first extraction (above), and more load on `ck1` and `P0` for it.
- **Parameterising `nand2_hv`, `nand3_hv`, `nor2_hv`** -- the sizing could be
  an instance parameter with the unit size as default. That edits three cells
  other blocks instantiate and puts their exports in play; three local cells
  leave the other five exports byte-identical.
- **RECORD-009's layout with only DR-017's sizing** -- the hot point counted
  128 and the release path missed the next toggle.
- **A faster first-stage topology** -- DR-001's deferred fallback and #514's
  subject. It addresses 1562 MHz, not the 640 MHz closure this record steps
  toward.

## Consequences

- `design/lib/netlist-export.sh` lists `nand2_hv_first`, `nand3_hv_first` and
  `nor2_hv_first` in the `divider_chain` export's expected subcircuits on
  both PDK trees, and `manifests/inventories/item-1.json` has 60 schematics.
  Only the two `divider_chain` exports change; the device count (394) and
  net count (181) do not.
- The layout plan's two width-variant groups split into four matched pieces
  per flavour beside their unit-width pieces (60 placement groups on
  `divider_chain`). The sized layout passes DRC, LVS and ERC, the other five
  blocks' GDS are byte-identical (RECORD-010 section 9).
- The matched 640 MHz comparison on the sized, locally placed extraction is
  in RECORD-010 section 10. The margin is tied to `mos_tt` at 125 C; it is
  not a nine-corner result, and the supply current of the sized stage is
  not measured.
- #514 can replace XD0 wholesale. Its acceptance should keep RECORD-003's
  exact-divide criterion for whatever cell lands there and treat this
  sizing as the 640 MHz floor it measured.
