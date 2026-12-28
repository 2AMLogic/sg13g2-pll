# RECORD-007: tspc_mstg_xd2 divides exactly for every N from 64 to 127 at 1562 MHz at all nine corners on the batch fleet, and for N=64 and N=127 at all 16 coarse frequencies at five corners

Issue #514. Part of #16 (row 3 context). Bench: `sim/sg13cmos5l-divider-max-frequency/`. Continues RECORD-006
(the nine-corner endpoint and mechanism screen of the same design). Decision record: DR-019 (new, the landing);
DR-012 carries an appended update.

## What this record claims

1. **Every integer N from 64 to 127 divides exactly at 1562.0 MHz at all 9 corners.** 576 of 576 all-code units
   (`mos_tt`, `mos_ss`, `mos_ff`, `mos_sf`, `mos_fs` at 27 C/3.3 V; `mos_tt` at -40 C and 125 C; `mos_tt` at
   2.97 V and 3.63 V), five scored FB periods each, no miscount at any code. This is the no-holes half of row 3
   at the top of band, on the full star. RECORD-006 had 320 of the 576; the 256 units of `mos_ff`, `mos_sf`,
   `mos_fs` and -40 C ran in this pass, 64 of 64 exact at each.
2. **N=64 and N=127 are exact at every swept frequency of the 16-point coarse grid at 5 of 9 corners** (640 to
   1536 MHz in 64 MHz steps, then 1562 MHz): 160 of 288 units, all exact. The per-corner bracket is one-sided,
   exact up to the band top, at every measured corner and for both codes: there is no first failure to interpolate
   (`refine`) and none to attribute (`firstfail`). Capacity refusals and a Spot interruption left four
   coarse corners unmeasured. Their brackets remain open under #514. RECORD-006 measured the
   640 MHz floor at all nine corners.
3. **The retimed `FB` capture edge and the `VDD_DIV` current** are RECORD-006's measurements of the same decks
   (job `klt-sim-4dc3eff1676e`, restated below): both `FB` polarities capture at k+1 at `mos_tt`/27 C,
   `mos_sf`, `mos_fs` and -40 C, at k+2 at `mos_ss`/27 C and 125 C, and rising at k+1 with falling at k+2 at
   `mos_ff`, 2.97 V and 3.63 V; the current is 45 to 49 % below the committed chain's at 640 MHz at every
   corner.
4. **The candidate is landed** under `design/` and `design/sg13cmos5l/` (DR-019): `div23_cell_first` (XD0) is
   `XSW` (`swallow_aoi31`), `XDFFQ` (`dff_tspc`), `XPB` (`inv_hv`), `XLAND` (`and_tg`) and `XDFFM`
   (`dff_dynamic_tg`); `XD1` and `XD2` of `divider_chain.sch` are `div23_cell_fast`. Both `divider_chain.spice`
   exports equal `netlist-snapshots/divider_chain_tspc_mstg_xd2.spice`, the netlist the fleet simulated, block
   for block (`testbench/frontends/compare_schematic_export.py`: 0 differences). The layout, LVS, ERC and PEX
   refresh is #735; `divider_chain` is `STALE_PENDING` in `manifests/_common.py` until it lands.

Spec row 3's bound, R-3 and row 1's 1562.0 MHz ceiling are unchanged; only row 3's evidence citation moves.
This is schematic-level evidence: nothing here is extracted, and whether the k+1/k+2 retiming at 1562 MHz is
acceptable stays R-3's ratification question.

## Method

### The DUT

Unchanged from RECORD-006: `testbench/gen_frontend_dut.py` renders `netlist-snapshots/divider_chain_tspc_mstg_xd2.spice`
(sha256 `20cdd1b3a0dcabe2…`) from `divider_chain_swallow_sized.spice`, the byte-identical snapshot of the committed
DR-017/DR-018 chain. XD0 keeps the unit-width `swallow_aoi31`, the positive-edge TSPC toggle flop, the keeper-less
transmission-gate master/slave modulus flop and the one-transmission-gate launch; XD1 and XD2 are `div23_cell_fast`;
XD3 to XD5, `XFRT` and the registered modulus are the committed cells. The decks do not depend on the DUT and hash
to the committed `alln.decks.sha256.csv` (576) and `coarse.decks.sha256.csv` (288), re-rendered on this host and
compared file by file before any submit.

### The pinned closure on this host

This pass ran on a worker whose `~/share/pdk/ihp-sg13cmos5l` is the artifact-broker install of `f7bca326`
(synced 2026-11-23), which carries its own regular copies of the shared model cards and OSDI objects where the
pin's split-repository tree tracks symlinks into the sibling `ihp-sg13g2`. `stage_pinned_pdk.py` dereferences what
it finds, so staging from that tree would have shipped bytes that differ from every earlier record of this bench:
`mm_ok=0` for `mm_ok=1` in `sg13g2_moshv_mod` and its mismatch twin, `vj = 0.3357` for `0.1` on the `dsubw`
diode in `sg13g2_svaricaphv_mod`, and three OSDI files of different bytes. The eleven files were staged instead
from a scratch `PDK_ROOT` that restores the pin's layout (`ihp-sg13g2` as the `v0.3.0` tree; `ihp-sg13cmos5l` as a
copy whose `models/`, `osdi/` and device-symbol entries that exist in the sibling are relative symlinks into
it). The re-rendered `staged_pdk.sha256.csv` equals RECORD-006's and RECORD-001's in all eleven rows, source paths
included. The same pair exports both committed `divider_chain.spice` files byte-identically, where the broker
tree alone appends `mm_ok=1` to every device line and fails `netlist.sh --check`.

### The screens

`alln` (576 units: N = 64 to 127 at 1562 MHz at the nine corners) is RECORD-006's committed request. Its 320
run units are RECORD-006's; the 256 that RECORD-006's refused shards never ran are the four committed
`alln_rest_{ff,sf,fs,m40}.request.json` (64 decks each, copied unchanged from `alln`), each submitted on its own
with `submit_until_launched.sh` and read back with `--attach <job id>`. A unit's verdict is the same whichever
request ran it.

`coarse` (288 units: N in {64, 127} x 16 frequencies x 9 corners) was run as the nine committed
`coarse_<corner>.request.json` (32 units each), the same split of the committed `coarse.request.json`, one fleet
launch per corner (5 of the nine collected by this record), collected with `--phase coarse` and merged with
`collect_maxfreq.py --merge` into `corners/max-freq-by-corner.csv` and `brackets.json`. `refine` renders nothing for a one-sided bracket and was
not run; `firstfail` names the first failing frequency of each cell and had none to run.

Scoring is RECORD-001's throughout: per-FB-period rising-edge counts of CKIN from `.meas` VDD/2 crossings, five
scored FB periods per unit inside [2.0*N/f, 7.5*N/f], `exact` when every one counts N.
The [offline replay](../testbench/frontends/README.md#replay-record-007-offline) rebuilds the
all-code table from archived edge crossings and the coarse bounds from the archived rows.

## Results

### All-code sweep at 1562 MHz (batch fleet)

`corners-record-007/maxfreq-alln.csv` contains one measured row per requested unit. It uses
320 distinct results from RECORD-006 and the 256 new edge files in `corners-record-007/`.
For the 16 units measured in both RECORD-006 tables, it uses the row from `corners/`.
Both runs agree on all five counts for each overlap.

| Corner | Codes run | Exact | Miscounting codes (counts) | Codes not run |
| --- | --- | --- | --- | --- |
| `mos_tt`/27 C/3.3 V | 64 of 64 | 64 | none | none |
| `mos_ss`/27 C/3.3 V | 64 of 64 | 64 | none | none |
| `mos_ff`/27 C/3.3 V | 64 of 64 | 64 | none | none |
| `mos_sf`/27 C/3.3 V | 64 of 64 | 64 | none | none |
| `mos_fs`/27 C/3.3 V | 64 of 64 | 64 | none | none |
| `mos_tt`/-40 C/3.3 V | 64 of 64 | 64 | none | none |
| `mos_tt`/125 C/3.3 V | 64 of 64 | 64 | none | none |
| `mos_tt`/27 C/2.97 V | 64 of 64 | 64 | none | none |
| `mos_tt`/27 C/3.63 V | 64 of 64 | 64 | none | none |

576 of 576 units run: 576 exact, 0 miscounting, 0 not run. The 256 units of this pass: `mos_ff` job
`klt-sim-b326dbff5cac`, `mos_sf` job `klt-sim-28a030ae531a`, -40 C job `klt-sim-a94805d16bb2`, `mos_fs` job
`klt-sim-1bd664e0dcfa`; every unit `pass`, 92 to 198 s each.

### Per-corner brackets, N=64 and N=127 (batch fleet)

`corners/max-freq-by-corner.csv`; every measured cell reads `exact at every swept frequency (up to 1562 MHz)`.

| Corner | N=64: exact frequencies of 16 | N=127: exact frequencies of 16 | Job |
| --- | --- | --- | --- |
| `mos_tt`/27 C/3.3 V | unmeasured (Spot interruption) | unmeasured (Spot interruption) | `klt-sim-47a1f0ec9e1f` |
| `mos_ss`/27 C/3.3 V | not run (fleet capacity) | not run (fleet capacity) | — |
| `mos_ff`/27 C/3.3 V | 16 | 16 | `klt-sim-7fbc89a70646` |
| `mos_sf`/27 C/3.3 V | 16 | 16 | `klt-sim-8b5922045b60` |
| `mos_fs`/27 C/3.3 V | not run (fleet capacity) | not run (fleet capacity) | — |
| `mos_tt`/-40 C/3.3 V | 16 | 16 | `klt-sim-257c045294c6` |
| `mos_tt`/125 C/3.3 V | 16 | 16 | `klt-sim-97829699b06e` |
| `mos_tt`/27 C/2.97 V | not run (fleet capacity) | not run (fleet capacity) | — |
| `mos_tt`/27 C/3.63 V | 16 | 16 | `klt-sim-590f5cf8daee` |

Against RECORD-001: the committed chain's last exact frequency for N=64 was 880 to 1312 MHz across the star, and
N=127 was exact only up to 656 to 880 MHz at eight corners with no exact point at `mos_tt`/125 C.

### Retimed FB capture edge and VDD_DIV current (RECORD-006, restated)

Same decks, same units as RECORD-006's `detail` job `klt-sim-4dc3eff1676e`; nothing was re-run. At 1562 MHz both
`FB` polarities capture at k+1 at `mos_tt`/27 C, `mos_sf`, `mos_fs` and -40 C, at k+2 at `mos_ss`/27 C and
125 C, and rising at k+1 with falling at k+2 at `mos_ff`, 2.97 V and 3.63 V; no cell alternates between two
edges, and every CK count is taken on `FB`, so none changes. At 640 MHz the candidate draws 0.720 to 0.930 mA
(N=64) and 0.772 to 1.001 mA (N=127) against the committed chain's 1.304 to 1.682 mA and 1.504 to 1.949 mA, 0.55
and 0.51 of it at every corner; at 1562 MHz, 1.754 to 2.293 mA (N=64) and 1.844 to 2.445 mA (N=127). The row 11
figure waits for extraction.

### The landing

- `design/sg13cmos5l/div23_cell_first.sch` and `design/div23_cell_first.sch`: the seven DR-017/DR-018 instances
  (`XN3`, `XI1`, `XNOR`, `XDFFQ`, `XN2`, `XI2`, `XDFFM`) are the five landed ones, in the order the snapshot
  carries them (`XSW`, `XDFFQ`, `XPB`, `XLAND`, `XDFFM`); the header names the circuit, its evidence and the
  carried margin.
- `design/sg13cmos5l/divider_chain.sch` and `design/divider_chain.sch`: `XD1` and `XD2` are `div23_cell_fast`.
- `design/lib/netlist-export.sh`: the `divider_chain` export's expected set is the landed cells.
- Both `divider_chain.spice` exports are regenerated with `klt netlist` (xschem 3.4.7) beside the pin's PDK pair
  and `netlist.sh --check` is green on both trees; `design/netlist.stamp.json` is re-stamped. The export was
  compared with the simulated snapshot before the netlists were regenerated (a scratch wiring on 2026-12-26,
  0 differences) and again after.
- `manifests/inventories/item-1.json` has 70 schematics (the five new cells on both trees) and its envelope is
  re-attested at klt 0.8.0 (94/94 checks); `manifests/sg13g2-pll.json` re-pins it.
- `manifests/_common.py` lists `divider_chain` in `STALE_PENDING` under #735, the manifest withholds
  `4.digital`, `7.digital` and `11.digital`, and the tier report is regenerated at klt 0.8.0: those three rows
  grade `unmet/no_evidence` until #735's redraw, LVS, ERC and PEX are promoted (the #515 and #671 precedent).
- `spec/target-spec.md` row 3's evidence citation names this record; its bound text and R-3 are untouched.

### Fleet capacity in this pass

Every submit carried `--wait-for-capacity 600` through `submit_until_launched.sh`. From 05:08Z the fleet reported
48 to 112 vCPU in use with launch reservations and unconfirmed holds of 128 to 288 vCPU against the 224 budget
(the oldest 27 to 28 h old), so each launch waited on its own 600 s window and was refused `batch_no_capacity` between 1 and 33 times
before admission. Thirteen requests waited at once at the start (the four all-code remainders and nine coarse
corners); the fleet admitted 1 to 2 per release: -40 C at 05:11Z, `mos_ff` and `coarse_ff27c` at 05:33Z,
`mos_sf` at 05:39Z, `coarse_tt3v63` at 05:45Z, `coarse_m40c` at 06:01Z and `coarse_tt125c` at 06:03Z, then
`coarse_sf27c` at 07:10Z. The launches of `mos_tt`/27 C (reclaimed by Spot at 616 s on its first admission, 06:41Z, and resubmitted), `mos_ss`/27 C, `mos_fs`/27 C and 2.97 V were still refused at the record's cutoff (07:27Z). A 64-unit all-code shard ran 1114 to 1213 s on one 16-vCPU spot worker (`c7i.4xlarge` or
`m6i.4xlarge`); a 32-unit coarse shard 596 to 927 s. No grid was run locally.

## What this record does not contain

- Issue #514 tracks the four missing coarse corners above, brackets of the other candidates and applicable
  first-failure runs. RECORD-004 and RECORD-005 screen `dynamic_tg`, `tspc`, `dynamic_tg_xd2` and
  `tspc_xd2` at the two band ends only; their 16-frequency brackets (nine launches each) were not submitted in
  this pass, which spent its admissions on the carried design's sweep and brackets. Their endpoint verdicts stand:
  N=127 miscounts at 1562 MHz at 8 of 9 corners for the XD0-only pair and at 125 C (both) and at `mos_ss`/27 C
  and 2.97 V (`tspc_xd2`) for the XD2 pair.
- Any extracted, layout, LVS or ERC evidence of the landed chain: #735.
- Closed-loop lock and static phase at 600 MHz (N=64, 9.375 MHz reference), tracked by #672 for row 7.
- A ruling on the retimed `FB` capture edge: DR-012's RECORD-003 question is unchanged.

## Provenance

- **PDK**: PDK ihp-sg13cmos5l revision 607e18d4bd9214a52575c194b4181ef449f9252f — the `sim/README.md` pin, staged
  byte-exact beside the decks (per-file sha256 in `testbench/frontends/tspc_mstg_xd2/staged_pdk.sha256.csv`, names,
  source paths and hashes identical to RECORD-001's `testbench/maxfreq/staged_pdk.sha256.csv`; closure into PDK
  ihp-sg13g2 revision 5cccb161f7492697cfa52eb14dc03beb00bdca9e). Staged from a scratch pair restoring the pin's
  symlink layout (above); the host's broker install of `f7bca326` was checked and differs from the pin in seven of
  the eleven files.
- **DUT**: `netlist-snapshots/divider_chain_tspc_mstg_xd2.spice`, staged as `decks/divider_chain.spice` with its
  sha256 `20cdd1b3a0dcabe2…` in `staged_dut.sha256`; after the landing, equal block for block to
  `design/sg13cmos5l/netlist/divider_chain.spice` (sha256 `38d700beef5fe890…`).
- **Tools**: ngspice-47 on the worker (banner in each report's `worker_environment`); runner klt 0.10.0; client klt
  `0.10.13.dev69+g313afe9c48c3`. Workers: spot, us-east-1, `c7i.4xlarge` or `m6i.4xlarge`, eight units at a time.
  Export: `klt netlist` 0.10.11 with xschem XSCHEM V3.4.7; attestation and grade at klt 0.8.0 (the CI pin).
- **Batch route**: all-code remainders `alln_rest_m40` job `klt-sim-a94805d16bb2` (launched 05:11Z, 1114 s),
  `alln_rest_ff` job `klt-sim-b326dbff5cac` (05:33Z, 1269 s), `alln_rest_sf` job `klt-sim-28a030ae531a`
  (05:39Z, 1271 s), `alln_rest_fs` job `klt-sim-1bd664e0dcfa` (06:32Z, 1213 s); coarse `coarse_ff27c` job `klt-sim-7fbc89a70646`
  (05:33Z, 596 s), `coarse_tt3v63` job `klt-sim-590f5cf8daee` (05:45Z, 786 s), `coarse_m40c` job
  `klt-sim-257c045294c6` (06:01Z, 927 s), `coarse_tt125c` job `klt-sim-97829699b06e` (06:03Z, 677 s),
  `coarse_sf27c` job `klt-sim-8b5922045b60` (07:10Z, 818 s). Receipts are in
  `run-<request>/submit.json` and `batch-receipt.json`. See `alln_rest_*.report.json`
  and `coarse_*.report.json`, each naming its job in `environment.remote`. RECORD-006's 320 all-code units keep
  their jobs (`klt-sim-ba35bd998504`, `klt-sim-d11b2d205611`, `klt-sim-7c80d6883264`, `klt-sim-a8223445b9af`,
  `klt-sim-22b4305a8cde`).
- **Scoring**: `testbench/collect_maxfreq.py --phase alln` into `corners-record-007/` for this pass (RECORD-006 inputs in `corners/` and `corners-hot/`),
  `--phase coarse` into `corners/`, then `--merge` for `max-freq-by-corner.csv` and `brackets.json`.
