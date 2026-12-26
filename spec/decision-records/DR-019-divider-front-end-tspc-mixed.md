# DR-019: The divider chain's first three stages are the `tspc_mstg_xd2` front end (XD0 as AOI31, TSPC toggle and transmission-gate modulus; XD1 and XD2 as `div23_cell_fast`)

- **Status**: proposed
- **Date**: 2026-12-26
- **Decided by**: Builder agent, issue #514
- **Related**: #514 (this change and its schematic-level evidence), #735 (the layout, LVS,
  ERC and PEX refresh it makes due), #515 (the registered-modulus repair this cell keeps),
  #519 (the sized cells it replaces), spec row 3, R-3, DR-001 Decision 3, DR-002 Decision 0,
  DR-012, DR-016, DR-017, DR-018
- **Evidence**: `sim/sg13cmos5l-divider-max-frequency/records/RECORD-004-divider-xd0-structural-candidates.md`,
  `sim/sg13cmos5l-divider-max-frequency/records/RECORD-005-divider-xd1-xd2-structural-candidates.md`,
  `sim/sg13cmos5l-divider-max-frequency/records/RECORD-006-divider-mixed-xd0-nine-corner-screen.md`,
  `sim/sg13cmos5l-divider-max-frequency/records/RECORD-007-divider-all-code-nine-corner-brackets.md`

## Context

Row 3 requires every integer N from 64 to 127 with no holes, and R-3 records that its
retiming closure at the 1562.0 MHz top of band is unmet and not relaxed. RECORD-001 isolated
the limit to the first stage: at the band top `XD0` swallows CKIN edges while every later
stage keeps its ideal count, and the committed chain's last exact frequency for N=64 is 880 to
1312 MHz across the nine-corner star. DR-012's opposite-edge experiment on `XFRT` gave calculated
closing bounds of 1301 MHz at `mos_tt`/-40 C and 1332 MHz at `mos_tt`/27 C. DR-017 and DR-018
widened XD0's toggle flop and swallow path. DR-018 measured the sized chain at 640 MHz.

On the batch fleet, with the unchanged bench (RECORD-001's decks, scoring and nine-corner
star):

- RECORD-004: replacing XD0 alone with a dynamic front end (one static AOI31 swallow gate and
  either a dynamic transmission-gate or a TSPC toggle flop) divides exactly for N=64 at
  1562 MHz at all nine corners, but N=127 fails at eight of them, in XD1's modulus loop.
- RECORD-005: converting XD1 and XD2 the same way lifts that bound; the remaining failures are
  two XD0 mechanisms at `mos_tt`/125 C, and `mos_ss`/27 C and 2.97 V for the TSPC XD0.
- RECORD-006: the mixed XD0 is exact at all 36 endpoint units, the first design exact for
  N=127 at 1562 MHz at every corner.
- RECORD-007: every integer N from 64 to 127 divides exactly at 1562.0 MHz at all nine
  corners (576 of 576 units), N=64 and N=127 are exact at every swept frequency from 640 to
  1562 MHz at 5 of the nine corners (four coarse corners remain unmeasured), and the
  chain keeps the 640 MHz floor DR-018 asked of whatever replaces XD0.

## Decision

No spec change: row 3's bound, R-3's text and row 1's 1562.0 MHz ceiling stay as they are;
only row 3's evidence citation moves. On both PDK trees the chain's first three stages are the
design the fleet scored as `tspc_mstg_xd2`, at unit device widths:

- `div23_cell_first` (XD0) keeps the committed next-state equation
  `DQ = !(Q | (MODIN & P & MODOUT))` and the DR-016 one-shot (`MODOUT' = P.Q`) and is five
  instances instead of seven: `XSW` is `swallow_aoi31` (the NAND3, inverter and NOR2 of the
  swallow path as one static AOI31), `XDFFQ` is `dff_tspc` (the toggle flop: positive-edge
  TSPC, no complementary clock, no keepers), `XPB` is `inv_hv`, `XLAND` is `and_tg` (the launch
  AND of Q and P through a transmission gate controlled by P and its complement PB) and
  `XDFFM` is `dff_dynamic_tg` (the keeper-less transmission-gate master/slave modulus flop).
- `XD1` and `XD2` of `divider_chain.sch` are `div23_cell_fast`: the same AOI31 and TSPC
  toggle flop with the committed NAND2 and inverter launch.
- `XD3` to `XD5`, `XFRT` and the registered modulus are unchanged, and all six programming
  bits feed their original cells.
- The DR-017 and DR-018 `_first` gates (`dff_tg_hv_first`, `inv1p25x_hv`, `nand2_hv_first`,
  `nand3_hv_first`, `nor2_hv_first`) are no longer instantiated by any block. They stay as
  sources until #735 decides their removal.

Both `divider_chain.spice` exports equal `netlist-snapshots/divider_chain_tspc_mstg_xd2.spice`,
the netlist the fleet simulated, block for block (`compare_schematic_export.py`, 0 differences).

This is schematic-level evidence. The committed `pll_divider_chain.gds` still implements the
sized chain, so `divider_chain` is `STALE_PENDING` under #735 and items 4.digital, 7.digital
and 11.digital are withheld until that redraw, its LVS, ERC and PEX, and the extracted
nine-corner screen land.

Two questions this record does not settle:

- **The retimed `FB` capture edge.** On the unchanged `XFRT`, both `FB` polarities capture at
  k+1 at `mos_tt`/27 C, `mos_sf`, `mos_fs` and -40 C, at k+2 at `mos_ss`/27 C and 125 C, and
  rising at k+1 with falling at k+2 at `mos_ff`, 2.97 V and 3.63 V (RECORD-006, RECORD-007).
  Every count is taken on `FB` and none changes, but the mixed case is the duty distortion
  DR-012's RECORD-003 update describes; whether k+1/k+2 retiming at 1562.0 MHz is acceptable
  stays the ratification question DR-012 left open.
- **Extraction.** XD0's modulus master node has no keeper and charges only within the CKIN-low
  phase; at the band top it reaches 73 to 80 % of VDD at `mos_ss`, 125 C, `mos_fs` and 2.97 V
  (RECORD-006). It is exact there with about half the noise margin of a full-swing node, and
  layout adds capacitance to it. A keeper on that node, or a static modulus flop with the
  transmission-gate launch, is the first variant to screen if the extracted chain loses a
  corner.

## Alternatives considered

- **Width sizing of XD0** (DR-017, DR-018) preserved the 640 MHz floor in the matched schematic
  and extracted comparison at `mos_tt`/27 C and 125 C. RECORD-004 screens that sized chain at
  the band endpoints.
- **Opposite-edge retiming of XFRT** (DR-012) reached the calculated bounds above. The core
  stopped dividing between 1400 and 1562 MHz at `mos_ss`/27 C and `mos_tt`/125 C in every
  variant of that experiment.
- **Replacing XD0 only** (`dynamic_tg`, `tspc`, RECORD-004) -- exact for N=64 at the band top at
  all nine corners, but N=127 fails at eight of them because XD1's modulus loop misses its
  swallow: the next stage becomes the limit, as #514's third step anticipated.
- **The XD0 dynamic front ends carried through XD2** (`dynamic_tg_xd2`, `tspc_xd2`, RECORD-005)
  -- N=127 exact at the band top at 8 and 6 corners; at 125 C the keeper-less toggle loop does
  not settle within the period and the TSPC modulus register misses late zeros, and `tspc_xd2`
  counts 128 at `mos_ss`/27 C, `mos_tt`/125 C and 2.97 V. The three XD0 changes of the carried
  design are what differ, and those corners are exact.
- **A fixed divide-by-2 ahead of the programmable chain** -- halves the first stage's clock
  rate but leaves only even N reachable, so it does not meet row 3 and is out of scope.
- **A lower top of band** -- not proposed; R-3 stays as written.

## Consequences

- Only `divider_chain.spice` changes on either tree (both regenerated and re-stamped); the
  other five exports are byte-identical. `design/lib/netlist-export.sh`'s expected set for
  `divider_chain` is the landed cells, and `manifests/inventories/item-1.json` has 70
  schematics (the five new cells on both trees) with its envelope re-attested.
- `divider_chain` is listed in `STALE_PENDING` under #735: items 4.digital, 7.digital and
  11.digital grade `unmet/no_evidence` until the redraw's LVS, ERC and PEX are promoted, as
  #515's repair did under #519 and #671's re-sizing under #683.
- Row 11's divider figure stays open: RECORD-006 and RECORD-007 give the schematic-level
  `VDD_DIV` current (45 to 49 % below the committed chain at 640 MHz at every corner); the
  extracted figure waits for #735.
- Issue #672 tracks the separate row 7 closed-loop campaign at 600 MHz with N=64 and a
  9.375 MHz reference. Its committed requests use the DR-018 divider snapshot.
- DR-017 and DR-018 remain the measured 640 MHz floor of the sized cell and history for this
  one; RECORD-007 shows the landed chain keeps that floor.
