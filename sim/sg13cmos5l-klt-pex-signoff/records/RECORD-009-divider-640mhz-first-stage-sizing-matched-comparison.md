# RECORD-009: the first stage's sized clock chain and Q driver, and the matched comparison on its own extraction (issue #519)

- **Slug**: `sg13cmos5l-klt-pex-signoff`
- **Issue**: #519. RECORD-008 left the matched 640 MHz comparison at 6 of 8
  and named localized sizing of `XD0.XDFFQ`'s clock inverters and Q driver as
  the next remedy. This record lands that sizing on both PDK trees at x1.25
  (DR-017), re-runs the physical chain on the sized design (§3) and the hot
  probes on its own extraction (§4), and re-runs the matched comparison (§6).
  The comparison is **7 of 8**: the hot N=64 point and both 27 C points are
  exact on the extracted leg, and the hot N=127 point counts 128. §7 shows
  why: the swallow's return path reaches the toggle flop's D at the sampling
  edge, no device of `XDFFQ` is on it, and widening the whole swallow path of
  XD0 by the same 1.25 restores 127 in a control on this extraction.
  Nothing in the manifest, the gated leg, the nominal envelopes,
  `STALE_PENDING` or the digital citations moved. RECORD-001..008 and the
  earlier layout records are unchanged.
- **Status of #519**: **not delivered.** The scoped sizing is landed and
  measured, the comparison moved from 6 to 7 of 8, and the remaining miscount
  is measured to a path and a control. What remains is in §8.

## 1. What this record delivers

| Item | Where |
| --- | --- |
| `dff_tg_hv_first` and `inv1p25x_hv` on both PDK trees; XD0's `XDFFQ` on the sized flop | `design/`, `design/sg13cmos5l/`, DR-017 |
| Single-cell width variants seeded with their cell in the cell-locality split | `layout/bin/cmos5l_floorplan.py` |
| Layout record (54 groups), divider GDS `sha256:1dd299cd…374e` | `layout/sg13cmos5l-pll/reports/20261220-234004-bbec8b04/` |
| SG13G2 placement record with the sized export | `layout/pll/reports/20261220-234307-10caba30/` |
| ERC on that GDS (supply, well tie) | `layout/sg13cmos5l-pll/reports/20261220-234800-bbec8b04-erc/` |
| Nominal PEX envelope on that GDS, archived uncited | `reports/refresh519/candidate-20261220-234004-bbec8b04/`, `compare640-r9/pex/` |
| Hot probes, 640-768 MHz, and the x1.1 / x1.2 controls on this extraction | `compare640-r9/diag/`, `compare640-r9/diag/size/` |
| x1.05-x1.20 controls on the RECORD-008 extraction | `compare640-r9/diag/r8-fine/` |
| Matched comparison, both legs, strict scorer (7 of 8) | `compare640-r9/` |
| Settled-window sizing controls and the XD0 swallow-path timing | `compare640-r9/diag/settled/`, `compare640-r9/diag/modulus/` |
| Tools: `make_hot_probes.py`, `settled_counts.py`, `modulus_path.py`; `scale_devices.py --targets`; `replay_probes.py --root`; `score.py --schematic-dut` | `compare640/`, `compare640/diag/` |

## 2. The decision: x1.25, the smallest tested scale

On the RECORD-008 extraction, between the x1 and x1.25 RECORD-008 tested, the
same 125 C / 640 MHz 64 ns probes on both programming words give these
rising crossings at 1.65 V (`diag/r8-fine/`):

| Scale | `ck1` of 41, N=64 | N=127 | `net1` (XD0's MODOUT), N=127 | `ck1` 10-90 ns |
| --- | --- | --- | --- | --- |
| x1 | **14** | **14** | 1 | 0.547 |
| x1.05 | **16** | **16** | 8 | 0.523 |
| x1.10 | **17** | **17** | 8 | 0.505 |
| x1.15 | **18** | **18** | 5 | 0.487 |
| x1.20 | 20 | 20 | **2** | 0.472 |
| x1.25 (RECORD-008) | 20 | 20 | 20 | 0.458 |

At x1.10, the N=64 waveform completes 16 rises from 0.33 V to 2.97 V.

x1.25 is the smallest tested width scale that gives the exact cascade
20/10/5/3/2 on both words, and x1.20 still loses the N=127 swallow path's
toggling inside the 64 ns window. DR-017 takes x1.25. The design is
`dff_tg_hv_first`: `dff_tg_hv` with `XICLK`, `XICKBB` and `XBQ` on
`inv1p25x_hv` (PMOS 6.25u, NMOS 2.5u, `l=0.5u`), instantiated only as `XDFFQ`
of `div23_cell_first`. Every other flop keeps `inv_hv`, and the other five
blocks' exports are byte-identical: only `divider_chain.spice` changed on
either tree.

The exports were regenerated with xschem 3.4.7 against a scratch tree laid
out as `netlist.yml` builds it (the `f7bca326…` install's cmos5l subtree
beside the 0.3.0 sg13g2 tree it links into), where `netlist.sh --check`
passes on all six blocks of both trees. The host's own cmos5l install
resolves its device symbols to copies that append `mm_ok=1` to every device
line; its netlists would not have matched CI's regeneration gate.
`design/netlist.stamp.json`, the item-1 inventory (54 schematics), its
envelope (78 checks) and the tier report are regenerated; no item status
changes.

## 3. The physical result

`run-pll-cmos5l-layout-flow.sh` at klt 0.8.0 / KLayout 0.30.14 from the
committed tree at `bbec8b04`, record `20261220-234004-bbec8b04`:

- **divider_chain**: 54 groups, every group DRC-clean and re-extracted matching
  the schematic, block DRC clean with 0 violations, 394 devices / 181 nets,
  **LVS `match` 394/394 devices, 181/181 nets**. The plan gains two
  width-variant groups of three devices (`divider_chain_nfet_w2p5_l0p5`,
  `divider_chain_pfet_w6p25_l0p5`); `split_group_by_cell` now returns a
  single-cell group with its `cell`, so the search seeds it inside its cell,
  and the chosen order puts the pair directly after `XDFFQ`'s own chunk:
  `XD0_3 | XD0_1 | w2p5, w6p25 | XD0_0 | XD0_2` (n- and p-group of each
  chunk adjacent). Routed wire 78 350 um (RECORD-008: 78 218). `pll_divider_chain.gds`
  is `sha256:1dd299cd448aa1690aaab1776f8ee66dcb892ca215e25fc719abcc25a3b1374e`.
- **The other five blocks are byte-identical** to `20261220-221427-8d323954`
  (`cmp` on each GDS), and `check_lvs_coverage.py --record` passes for all
  six blocks of the new record.
- **SG13G2**: `run-pll-layout-flow.sh`, record `20261220-234307-10caba30`:
  `divider_chain` 4/4 groups drawn, 394 devices, block re-extract matching the
  schematic. The placement-only flow has no deck-based DRC/LVS; the other
  blocks' verdicts are the previous record's.
- **ERC** (`run-erc.sh` in `20261220-234800-bbec8b04-erc`, committed specs
  unchanged): both specs `erc_status: clean`, 0 findings, 117 gates,
  `VDD_DIV` and `VSS` one island each, `provenance.input.content_hash` equal
  to the record's GDS. By net, the `gates` table differs from RECORD-008's in
  the sized gates' areas (`CKIN` and `XD0.XDFFQ.SB` 7.0 -> 7.875 um²,
  `XD0.XDFFQ.CLKB` 10.5 -> 11.375 um²) and in the per-level metal areas of the
  re-routed nets; its gate ids are positional and are renumbered.
- **Nominal PEX envelope** (klt 0.8.0 / KLayout 0.30.14 / ngspice-47, one
  corner): `status: pass`, 2/0/0, `body_bias: biased`, every mismatch field
  null, `div_period_s` delta -0.001 %, `ck_period_s` 0.0 %, input bound to
  the GDS hash above and reference to the sized export's flattened leg
  (`sha256:6abbcb6e…eefb`). Archived uncited under
  `reports/refresh519/candidate-20261220-234004-bbec8b04/` and
  `compare640-r9/pex/`. It was run with `divider_chain.host-osdi.request.json`,
  the committed request with only its three `osdi_preload` paths moved to this
  host's rebuilt OSDI objects (Friction), so it records an external request
  and is not a candidate for the canonical envelope. The retained netlist is
  `sha256:b7cb8b8c27fdaf71da6b755da49cb501285efb4767dbd483ae7049ce01d464e5`
  (`compare640-r9/pex/`).

Per net, PEX netlist beside `cap_model.py` on this record's own
`compose.divider_chain.json`, with RECORD-008's PEX value:

| Net | Track | Trunk um | Riser um | Model fF | PEX fF | RECORD-008 PEX fF |
| --- | --- | --- | --- | --- | --- | --- |
| `ck1` | 0 | 349.3 | 35.1 | 25.4 | 27.0 | 30.2 |
| `XD0.XDFFQ.CLKB` | 5 | 105.1 | 51.8 | 10.8 | 12.3 | 9.6 |
| `XD0.XDFFQ.CKBB` | 10 | 122.4 | 56.6 | 12.3 | 13.6 | 10.9 |
| `XD0.XDFFQ.S` | 11 | 39.5 | 61.3 | 7.3 | 9.0 | 11.5 |
| `XD0.XDFFQ.SB` | 12 | 119.8 | 63.8 | 12.7 | 13.8 | 11.5 |
| `XD0.XDFFQ.M` | 6 | 69.2 | 57.7 | 8.9 | 11.3 | 11.5 |
| `XD0.XDFFM.CLKB` | 3 | 94.0 | 42.2 | 9.3 | 10.7 | 10.0 |
| `XD0.XDFFM.CKBB` | 7 | 56.2 | 45.8 | 7.2 | 8.3 | 10.1 |
| `XD0.XDFFM.M` | 4 | 108.9 | 48.1 | 10.8 | 13.2 | 13.2 |
| `XD0.dq` | 1 | 154.6 | 19.5 | 11.5 | 13.2 | 11.5 |
| `XD0.dmodout` | 16 | 357.9 | 51.8 | 27.2 | 28.6 | 26.7 |
| `net1` (XD0's MODOUT) | 18 | 292.5 | 56.6 | 23.3 | 24.2 | 23.3 |
| `CKIN` | 2 | 214.5 | 19.2 | 15.4 | 15.8 | 11.2 |
| `P0` | 15 | 89.4 | 50.4 | 9.7 | 10.1 | 10.6 |
| `mod0` | 21 | 428.2 | 96.2 | 35.2 | 36.2 | 36.2 |

Over all 181 nets the model gives 5.739 pF against the PEX's 6.278 pF (ratio
1.094). The re-placed first stage has a shorter `ck1` and longer `CKIN`,
`CLKB` and `CKBB` routes. `XICLK` loads `CKIN` at its input and drives
`CLKB`. `XICKBB` drives `CKBB`, and `XBQ` drives `ck1`.

## 4. The hot probes on this extraction

`make_hot_probes.py` renders, from this root's own 125 C decks, the 64 ns
probe of RECORD-008 (fifteen nodes at 20 ps) at 640 MHz and above; run
locally with ngspice-47 on both legs with the pinned model cards and this
host's rebuilt OSDI objects (`diag/summary.txt`, `diag/edge_stats.txt`). VDD/2
up-crossings in 64 ns, and `xdiv.ck1`'s median 10 %-90 % rise:

| CKIN MHz | Leg | N | `ck` | `ck1` | `ck2` | `ck3` | `ck4` | `ck5` | `net1` | `ck1` rise ns |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 640 | extracted | 64 | 41 | **20** | 10 | 5 | 3 | 2 | 0 | 0.446 |
| 640 | extracted | 127 | 41 | **20** | 10 | 5 | 3 | 2 | **20** | 0.452 |
| 672 | extracted | 64 | 43 | **15** | 7 | 4 | 2 | 1 | 0 | 0.467 |
| 672 | extracted | 127 | 43 | **15** | 7 | 4 | 2 | 1 | 2 | 0.466 |
| 704 | extracted | 64 | 46 | **15** | 8 | 4 | 2 | 1 | 0 | 0.443 |
| 704 | extracted | 127 | 46 | **15** | 8 | 4 | 2 | 1 | 0 | 0.449 |
| 736 | extracted | 64 | 48 | **16** | 8 | 4 | 2 | 1 | 0 | 0.442 |
| 736 | extracted | 127 | 48 | **16** | 8 | 4 | 2 | 1 | 0 | 0.448 |
| 768 | extracted | 64 | 50 | **12** | 6 | 3 | 2 | 1 | 0 | 0.441 |
| 768 | extracted | 127 | 50 | **12** | 6 | 3 | 2 | 1 | 12 | 0.447 |
| 640 | schematic | 64 | 41 | 20 | 10 | 5 | 3 | 2 | 0 | 0.330 |
| 640 | schematic | 127 | 41 | 20 | 10 | 5 | 3 | 2 | 20 | 0.336 |
| 768 | schematic | 64 | 50 | 24 | 12 | 6 | 3 | 2 | 0 | 0.329 |
| 768 | schematic | 127 | 50 | 24 | 12 | 6 | 3 | 2 | 24 | 0.335 |

- At 640 MHz and 125 C the sized first stage divides by two on both words
  where RECORD-008's unsized stage gave 14. `ck1`'s rise is 0.45 ns against
  0.55 ns (unsized, this probe) and 0.33 ns (schematic).
- The measured bracket at 125 C is now **640 MHz pass, 672 MHz fail**; no
  frequency between them was tested. RECORD-008's was 608 pass, 640 fail.
- The schematic leg of the sized design passes this probe at 768 MHz.

**The 64 ns probe screens the divide-by-two only.** MODIN of XD0 is XD1's
MODOUT, which asserts only once the modulus chain has settled; inside 64 ns
`mod0` never rises, no swallow can be decided, and `net1` toggling only shows
the MODOUT flop reloading. The two hot probes pass and the hot N=127 point of
the settled comparison still fails (§6); §7's tools look at the settled
window.

## 5. Sizing controls on this extraction

**Diagnostic controls, not extractions and not a design.** The six `XDFFQ`
devices of this record's DUT scaled a further x1.1 (x1.375 overall) and x1.2
(x1.5 overall) with `scale_devices.py`, same probes (`diag/size/`):

| Control | N | 640 MHz: `ck1` of 41, rise ns | 672 MHz: `ck1` of 43 | 704 MHz: `ck1` of 46 | 736 MHz: `ck1` of 48 |
| --- | --- | --- | --- | --- | --- |
| x1.375 | 64 | 20, 0.417 | **17** | **15** | -- |
| x1.375 | 127 | 20, 0.422 | **17** | **15** | -- |
| x1.5 | 64 | 20, 0.394 | **18** | **15** | **16** |
| x1.5 | 127 | 20, 0.398 | **18** (`net1` 6) | **15** | **16** |

At 672 MHz, both programming words give 15, 17 and 18 rising `ck1` crossings
per 43 `CKIN` crossings at x1.25, x1.375 and x1.5 overall, respectively.
Both larger controls recover edges and still fail the short probe. The
limiting path at 672 MHz remains undetermined. Section 7 separately measures
the settled N=127 swallow path at 640 MHz.

## 6. The matched comparison on this layout

Same generator, collector and scorer as RECORD-006 to 008, same four points.
Schematic leg: a new frozen snapshot of the sized export,
`netlist-snapshots/divider_chain_sized.spice` (`sha256:0c97ce28…fe9e`, equal
to `design/sg13cmos5l/netlist/divider_chain.spice` at `bbec8b04`). Extracted
leg: the direct DUT `build-extracted-dut.py` built from the retained netlist
(26 `.ic` nodes, same `.ic` map `sha256:fab411a3…e036` as RECORD-008, DUT
`sha256:097739a7…2c`). Same pinned model bytes: `staged_pdk.sha256.csv` equal
to RECORD-008's on all eleven files in both legs. Submitted by klt
`0.10.10.dev9+g34b4689b3c87`, run by ngspice-47 on the fleet through `klt sim
--backend batch --wait-for-capacity 600`; every unit `pass` (exit 0). Scored
with `score.py --root compare640-r9 --schematic-dut <snapshot>
--extracted-dut compare640-r9/dut/divider_chain.pex.spice --ic-map
compare640-r9/dut/ic-map.json`.

| Point | N | Schematic | This layout, extracted |
| --- | --- | --- | --- |
| `mos_tt` / 27 C, 640 MHz | 64 | `exact` 5 x 64 | `exact` 5 x 64 |
| `mos_tt` / 27 C, 640 MHz | 127 | `exact` 5 x 127 | `exact` 5 x 127 |
| `mos_tt` / 125 C, 640 MHz | 64 | `exact` 5 x 64 | `exact` 5 x 64 |
| `mos_tt` / 125 C, 640 MHz | 127 | `exact` 5 x 127 | `miscount` 5 x **128** |

**COMPARISON FAIL**, 7 of 8 (`score.py` exit 1). Extracted jobs
`klt-sim-8fa613e26011`, `klt-sim-bd68b456b0ee`, `klt-sim-a69ef623ccd6`,
`klt-sim-080a33ca79e9` (engine time 194 / 381 / 191 / 521 s); schematic jobs
`klt-sim-db88f2c57fd0`, `klt-sim-d6502f98b95e` (168 / 334 / 158 / 319 s). The
fleet's worker PDK is the `f7bca326…` install with `models_staged: false`, as
in RECORD-007 and RECORD-008.

Against RECORD-008's 6 of 8, the hot N=64 point is now exact (it was
`96`, two periods). The hot N=127 point is `128` on every period from the
first, where RECORD-008 had `191` on two: the chain divides by 128, the
weight-1 swallow never fires. Every other stage is exact in the collector's
per-period counts, so the first stage decides it.

## 7. The remaining miscount: the swallow's return path

### Settled-window controls (`diag/settled/`)

`settled_counts.py` runs the hot N=127 unit's own committed deck -- the full
transient and per-edge `.meas` cards -- against a control DUT and scores the
settled periods as the scorer does. On this record's DUT, at `mos_tt`/125 C
and 640 MHz, five settled periods each:

| Control (`scale_devices.py --targets`) | Devices | Settled counts |
| --- | --- | --- |
| as extracted (XDFFQ at x1.25) | -- | 128 128 128 128 128 |
| `xdffq` x1.2 (x1.5 overall) | 6 | 128 128 128 128 128 |
| `xdffq` x1.6 (x2 overall) | 6 | 128 128 128 128 128 |
| `xdffm`: the MODOUT flop's clock inverters and Q driver, x1.25 | 6 | 128 128 128 128 128 |
| `launch`: `XN2`'s Q branch and `XI2`, x1.25 | 4 | 128 128 128 128 128 |
| `term`: `XN3`'s MODOUT and MODIN branches and `XI1`, x1.25 | 6 | 128 128 128 128 128 |
| `xdffm,launch` x1.25 | 10 | 128 128 128 128 128 |
| `xdffm,launch,term,xnor` x1.25 (the whole swallow path) | 18 | **127 127 127 127 127** |

No device of `XDFFQ` is on the path that keeps N=127 at 128, and doubling
`XDFFQ`'s drive does not reach it. The tested smaller swallow-path controls
(`xdffm`, `launch`, `term`, and `xdffm,launch`) count 128; the whole path at
the same x1.25 counts 127. Standalone `xnor` and three-group combinations
are untested, so the minimum sufficient sizing remains undetermined. The
passing control retains this record's wire; qualification requires its own
extraction.

### Which edge loses (`diag/modulus/`)

`modulus_path.py` renders the same deck with twenty XD0 modulus-path nodes
sampled from 396 to 620 ns. The FB rising crossings at 415.50 and 615.50 ns
bound one complete period. The five settled counts in §6 come from the full
transient. The diagnostic times the crossings against the CKIN edge that
swallows (the first rising edge after `mod0` rises with Q low and MODOUT
high) and the next two measured CKIN edges:

| After the swallowing edge | 10 % | 50 % | 90 % |
| --- | --- | --- | --- |
| `XD0_XDFFM_S` (MODOUT flop's slave node) falls | 186 ps | 491 ps | 976 ps |
| `net1` (MODOUT) falls | 820 ps | 939 ps | 1065 ps |
| `XD0_nt` (NAND3) rises | 1004 ps | 1133 ps | 1297 ps |
| `XD0_t1` (swallow term) falls | 1174 ps | 1251 ps | 1325 ps |
| `XD0_dq` (the toggle flop's D) rises | 1343 ps | **1567 ps** | 1856 ps |

The measured next CKIN edge is at 1562 ps and the following edge is at
3125 ps. `dq` crosses mid-supply at the edge that should sample it high.
Q first rises 4024 ps after the swallowing edge, after the following CKIN
edge, consistent with a missed toggle. MODOUT's clk-to-Q alone is
0.94 ns at 125 C on this extraction (the MODOUT flop's unit Q driver on
24 fF), and the three gates behind it need a further 0.63 ns. This is the
loop DR-016 named and left unprobed: MODOUT (clk-to-Q) -> NAND3 -> INV ->
NOR -> the toggle flop's D, the one-clock-period loop `div23_cell` always
had after a successful capture. The launch into the MODOUT flop is tight but
holds: on an ordinary toggle Q falls 977 ps after its edge, `dmodout` reaches
the flop's master node at 1462 ps, 100 ps before the edge that samples it.

## 8. What remains

1. **Consider sizing XD0's swallow path.** On top of this record's `XDFFQ`
   sizing, the passing control applies x1.25 to 18 MOS devices in
   `div23_cell_first`, across one flop and five gates. It widens six devices
   in `XDFFM` (its clock inverters and Q driver), two in `XN2` (Q branch),
   two in `XI2`, four in `XN3` (MODOUT and MODIN branches), two in `XI1` and
   two in `XNOR` (Q branch). Preserve those branch selections when mapping
   the control to the schematic. This additional sizing is a separate
   decision under #519. Its layout changes the wire, so repeat §3–§6 before
   promotion.
2. **Promotion** (RECORD-005 section 8) once a strict 8/8 passes: the
   canonical divider envelope has to come from `run-klt-pex.sh` with the
   committed request, which this host cannot run (Friction); the candidate
   envelope here is archived uncited.
3. **Restore `4.digital`, `7.digital` and `11.digital`** after that.

## Friction, disclosed

- **The install's OSDI objects do not run on this host.** Every ngspice run
  that evaluates a MOS device dies with `internal error -- illegal
  instruction`: the install's `psp103`, `psp103_nqs` and `mosvar` objects
  carry AVX-512 code (3 335 `zmm` instructions in `psp103.osdi`; OpenVAF's
  default `--target_cpu native` on the build host), and this host has no
  AVX-512. The three objects were rebuilt natively from the installed tree's
  own Verilog-A with OpenVAF-reloaded `20260616-3-g0e83f1ed`
  (`sha256 f8277552…`, `a5d85745…`, `6092b3de…`), and cross-checked before
  use: all twenty archived RECORD-008 probe decks replay to a `summary.txt`
  and an `edge_stats.txt` identical to the committed ones. Every local run in
  this record used them; the comparison and nothing else ran on the fleet.
  This is a property of the provisioned install, not of `klt`; the worker
  spec's fix is to build the objects for a portable target. Nothing filed
  upstream as a tool defect.
- **The committed nominal request cannot run here either**: its three
  `osdi_preload` entries are absolute paths into that install, so
  `run-klt-pex.sh` would load the AVX-512 objects. The candidate envelope was
  produced from the committed request with those three paths moved
  (`divider_chain.host-osdi.request.json`, archived beside it).
- **A scratch-tree script of this session wrote into the shared install.** A
  loop that meant to populate a scratch PDK root followed a symlink and
  created nine self-referential symlinks inside
  `/home/ubuntu/share/pdk/ihp-sg13cmos5l/libs.tech/*` (one in each technology
  directory and one in `ngspice/models`). They were identified by their
  targets and timestamps and removed in the same session; no file content
  changed. Only the directory mtimes remain moved.
- `klt pex --extract-only` remains unreachable at klt 0.8.0
  (2AMLogic/klayout-tools#10050); the retained netlist is again the nominal
  runner's `PEX_WORK` output.

## Conditions

- **Tools**: klt 0.8.0 (`layout/requirements.txt` pin) with KLayout 0.30.14
  in the worktree's `layout/.venv` for drawing, DRC, extraction, LVS, ERC and
  PEX; klt `0.10.10.dev9+g34b4689b3c87` as the submitting client. Deck
  `sg13cmos5l` `sha256:5a43b8eb0e1a4c228169cd33d820bf75ca5640812587f68c07f24f4aa2a1738f`.
- **Simulator**: ngspice-47; the comparison on the batch fleet, the probes,
  the controls and the nominal envelope on the local host with the rebuilt
  OSDI objects of the first Friction item.
- **PDK**: extraction, DRC, LVS and ERC from `/home/ubuntu/share/pdk`
  (`ihp-sg13cmos5l`, the `f7bca326…` install). Comparison model bytes: the
  `sim/README.md` pins (`ihp-sg13cmos5l 607e18d4bd9214a52575c194b4181ef449f9252f`,
  `ihp-sg13g2 5cccb161f7492697cfa52eb14dc03beb00bdca9e`), staged beside
  every deck from the `ihp-sg13g2` install as RECORD-008 describes.
- **Design export**: `design/sg13cmos5l/netlist/divider_chain.spice`
  `sha256:0c97ce28d5631b617f0e0c5d3b961ee5a883e2cb509c2fd8f6a95fa1e289fe9e`
  and `design/netlist/divider_chain.spice`
  `sha256:12d88faf4d81137280d86cf1a1187b3781e41bf979d3e49d48f790fc6bc961b4`
  at `bbec8b04`.

## Reproduction

Run from the root of a checkout of this commit, with `PDK_ROOT` set to the
nominal install's parent, `KLT` to the worktree venv's klt 0.8.0, `LOCAL` to
a tree whose three MOS OSDI objects run on the host (Friction),
`PINNED_PDK` to the pinned `ihp-sg13cmos5l` tree (with its sibling pinned
`ihp-sg13g2` model files and the eleven staged inputs matching the archived
manifest hashes in §6), and `CI_LAYOUT_PDK_ROOT` to a PDK root laid out as
`netlist.yml` builds it (section 2). The batch commands use the dev client on `PATH`. The archived
decks name the absolute path of the checkout they were rendered in, so a
replay compares summaries, not deck bytes.

```bash
set -euo pipefail
signoff=sim/sg13cmos5l-klt-pex-signoff
cmp=$signoff/compare640
diag=$cmp/diag
root=$signoff/compare640-r9
record=layout/sg13cmos5l-pll/reports/20261220-234004-bbec8b04
work=$(mktemp -d "$PWD/compare640-r9.XXXXXX")

# 2: the exports regenerate from the schematics; the stamp and the envelope follow.
PDK_ROOT="$CI_LAYOUT_PDK_ROOT" design/netlist.sh --check
PDK_ROOT="$CI_LAYOUT_PDK_ROOT" design/sg13cmos5l/netlist.sh --check
python3 -B manifests/check_netlist_stamp.py
"$KLT" signoff --attest 1 --inventory manifests/inventories/item-1.json --check manifests/inventories/item-1.envelope.json

# 3: the flow regenerates the record (the compose record is deterministic).
PDK_ROOT="$PDK_ROOT" layout/bin/run-pll-cmos5l-layout-flow.sh
python3 -B manifests/check_lvs_coverage.py --record "$record"
KLT="$KLT" PDK_ROOT="$PDK_ROOT" bash layout/sg13cmos5l-pll/reports/20261220-234800-bbec8b04-erc/run-erc.sh
gds=sha256:1dd299cd448aa1690aaab1776f8ee66dcb892ca215e25fc719abcc25a3b1374e
printf '%s  %s\n' "${gds#sha256:}" "$record/pll_divider_chain.gds" | sha256sum -c -
(cd "$signoff" && python3 -I flatten-schematic.py ../../design/sg13cmos5l/netlist/divider_chain.spice \
  divider_chain pll_divider_chain CKIN,CKIN_VCO,DIVOUT,FB,P0,P1,P2,P3,P4,P5,VDD_DIV,VSS > "$work/leg.sp")
printf '%s  %s\n' 6abbcb6e1bb7f4ccac65a273b03c2748679d404de56921ad3d65e3d25c11eefb "$work/leg.sp" | sha256sum -c -

# 4-6: both matched legs on the pinned model bytes.
python3 -I "$cmp/build-extracted-dut.py" --pex "$root/pex/pll_divider_chain.pex.spice" \
  --source-gds "$record/pll_divider_chain.gds" --layout-gds "$gds" \
  --out "$work/dut/divider_chain.pex.spice" --ic-map "$work/dut/ic-map.json"
cmp "$work/dut/divider_chain.pex.spice" "$root/dut/divider_chain.pex.spice"
units=n64_mos_tt_27c_3v3_f0640,n127_mos_tt_27c_3v3_f0640,n64_mos_tt_125c_3v3_f0640,n127_mos_tt_125c_3v3_f0640
python3 -I sim/sg13cmos5l-divider-max-frequency/testbench/gen_maxfreq_requests.py \
  --pinned-pdk "$PINNED_PDK" --dut-snapshot sim/sg13cmos5l-divider-max-frequency/netlist-snapshots/divider_chain_sized.spice \
  --outdir "$work/schematic" coarse --units "$units"
python3 -I sim/sg13cmos5l-divider-max-frequency/testbench/gen_maxfreq_requests.py \
  --pinned-pdk "$PINNED_PDK" --dut-snapshot "$work/dut/divider_chain.pex.spice" \
  --ic-map "$work/dut/ic-map.json" --outdir "$work/extracted" coarse --units "$units" --timeout-s 1800
# Compare staged names and hashes on both legs. Source paths depend on the host.
python3 - "$root" "$work" <<'PY'
import csv
import sys
from pathlib import Path

def hashes(root, leg):
    with (root / leg / "staged_pdk.sha256.csv").open(newline="") as stream:
        return {row["staged_name"]: row["sha256"] for row in csv.DictReader(stream)}

archive, generated = map(Path, sys.argv[1:])
for leg in ("schematic", "extracted"):
    if hashes(generated, leg) != hashes(archive, leg):
        raise SystemExit(f"{leg}: staged PDK bytes differ from the archive")
PY
cmp "$work/schematic/decks/divider_chain.spice" "$root/schematic/decks/divider_chain.spice"
for leg in schematic extracted; do
  stage=$work/$leg; run=$stage/run-coarse; results=$work/results/$leg; mkdir -p "$results"
  klt sim "$stage/coarse.request.json" --backend batch --submit-only --wait-for-capacity 600 -o "$run" --format json
  klt sim "$stage/coarse.request.json" --backend batch --attach "$run/batch-shards.json" \
    -o "$run" --format json --report-out "$stage/coarse.report.json"
  python3 -I sim/sg13cmos5l-divider-max-frequency/testbench/collect_maxfreq.py "$run" "$stage/coarse.report.json" \
    --phase coarse --manifestdir "$stage" --outdircorners "$results"
  jq -r '.units[] | [.id, .stdout] | @tsv' "$stage/coarse.report.json" |
    while IFS=$'\t' read -r unit logfile; do cp "$run/$logfile" "$results/stdout-$unit.txt"; done
done
score_status=0
python3 -I "$cmp/score.py" --root "$work" --schematic-dut sim/sg13cmos5l-divider-max-frequency/netlist-snapshots/divider_chain_sized.spice \
  --extracted-dut "$work/dut/divider_chain.pex.spice" --ic-map "$work/dut/ic-map.json" || score_status=$?
test "$score_status" -eq 1  # expected comparison failure at 7/8
diff <(jq '[.results[] | {leg, unit, verdict, counts}]' "$root/results/summary.json") \
     <(jq '[.results[] | {leg, unit, verdict, counts}]' "$work/results/summary.json")
```

### Replay the archived probes, controls and the swallow-path timing

The replay tool verifies each archived RECORD-008/009 deck and its DUT
against `compare640/diag/archived_probe_duts.csv`, which records their
SHA-256 hashes and archive-relative paths. The original checkout paths in
these decks may be absent and the archive root may be renamed. For newly
rendered decks the `probe-dut-sha256` comment records the selected DUT's hash
and its path relative to the comparison root when contained in that root.
Replay verifies those bytes before staging them. If an override outside the
comparison root has moved, re-render with its actual path.

```bash
set -euo pipefail
probes=$(mktemp -d "$PWD/compare640-r9-probes.XXXXXX")
for a in 1.1 1.2; do  # section 5: the controls rebuild byte for byte
  python3 -I "$diag/scale_devices.py" "$root/dut/divider_chain.pex.spice" --alpha "$a" --out "$probes/dut-size$a.spice"
  cmp "$probes/dut-size$a.spice" "$root/diag/size/dut-size$a.spice"
done
for a in 1.05 1.1 1.15 1.2; do  # section 2
  python3 -I "$diag/scale_devices.py" "$signoff/compare640-r8/dut/divider_chain.pex.spice" --alpha "$a" --out "$probes/dut-size$a.spice"
  cmp "$probes/dut-size$a.spice" "$root/diag/r8-fine/dut-size$a.spice"
done
# 4 and 7: the archived probe decks re-render from this root, then replay with
# the pinned cards and the host's OSDI objects. A deck names its checkout's
# absolute path and its own wave file, so the re-render is compared with both
# blanked. New decks also carry a probe-dut-sha256 comment; omit it only for
# this comparison with the historical deck format.
blank() { sed -E -e '/^\* probe-dut-sha256: /d' -e "s#/[^ ]*/sim/sg13cmos5l-klt-pex-signoff/#<repo>/sim/sg13cmos5l-klt-pex-signoff/#g" -e "s#^(wrdata ')\S+#\1<out>#" "$1"; }
python3 -I "$diag/make_hot_probes.py" --compare640 "$root" --out "$probes" --tag r9 --legs extracted \
  --words 64,127 --freqs-mhz 640,672,704,736,768
python3 -I "$diag/make_hot_probes.py" --compare640 "$root" --out "$probes" --tag r9 --legs schematic \
  --words 64,127 --freqs-mhz 640,768
python3 -I "$diag/modulus_path.py" render --compare640 "$root" --out "$probes/modulus" --tag r9
for f in "$probes"/waves-*.sp; do diff <(blank "$f") <(blank "$root/diag/$(basename "$f")"); done
diff <(blank "$probes/modulus/waves-extracted-125c-n127-modulus-r9.sp") \
     <(blank "$root/diag/modulus/waves-extracted-125c-n127-modulus-r9.sp")
python3 -I "$diag/replay_probes.py" --root "$root" --pinned-pdk "$LOCAL" --out "$probes/out" \
  "$root/diag/"waves-*.sp "$root/diag/size/"waves-*.sp "$root/diag/r8-fine/"waves-*.sp \
  "$root/diag/modulus/"waves-*.sp
for series in bracket size r8-fine; do
  python3 -I "$diag/summarize.py" "$probes/out/$series/"waves-*.txt > "$probes/out/$series/summary.txt"
  python3 -I "$diag/edge_stats.py" "$probes/out/$series/"waves-*.txt > "$probes/out/$series/edge_stats.txt"
done
diff "$probes/out/bracket/summary.txt" "$root/diag/summary.txt"
diff "$probes/out/bracket/edge_stats.txt" "$root/diag/edge_stats.txt"
diff "$probes/out/size/summary.txt" "$root/diag/size/summary.txt"
diff "$probes/out/r8-fine/summary.txt" "$root/diag/r8-fine/summary.txt"
python3 -I "$diag/modulus_path.py" analyze "$probes/out/modulus/waves-extracted-125c-n127-modulus-r9.txt" | diff - "$root/diag/modulus/summary.txt"

# 7: the settled-window controls, on the same DUT, one full transient each.
python3 -I "$diag/scale_devices.py" "$root/dut/divider_chain.pex.spice" --alpha 1.2 --out "$probes/xdffq-x1p2.spice"
python3 -I "$diag/scale_devices.py" "$root/dut/divider_chain.pex.spice" --alpha 1.6 --out "$probes/xdffq-x1p6.spice"
for g in xdffm launch term; do
  python3 -I "$diag/scale_devices.py" "$root/dut/divider_chain.pex.spice" --alpha 1.25 --targets "$g" --out "$probes/$g-1p25.spice"
done
python3 -I "$diag/scale_devices.py" "$root/dut/divider_chain.pex.spice" --alpha 1.25 --targets xdffm,launch --out "$probes/xdffm-launch-1p25.spice"
python3 -I "$diag/scale_devices.py" "$root/dut/divider_chain.pex.spice" --alpha 1.25 --targets xdffm,launch,term,xnor --out "$probes/path-1p25.spice"
python3 -I "$diag/settled_counts.py" --compare640 "$root" --leg extracted --unit n127_mos_tt_125c_3v3_f0640 \
  --pinned-pdk "$LOCAL" --out "$probes/settled" \
  --dut asis="$root/dut/divider_chain.pex.spice" --dut xdffq-x1p2="$probes/xdffq-x1p2.spice" --dut xdffq-x1p6="$probes/xdffq-x1p6.spice" \
  --dut xdffm-1p25="$probes/xdffm-1p25.spice" --dut launch-1p25="$probes/launch-1p25.spice" --dut term-1p25="$probes/term-1p25.spice" \
  --dut xdffm-launch-1p25="$probes/xdffm-launch-1p25.spice" --dut path-1p25="$probes/path-1p25.spice" | diff - "$root/diag/settled/summary.txt"
python3 -I -m unittest discover -s "$diag" -p "test_*.py"
```

The record's own unit tests cover the split, the sized groups' locality and
the scorer's `--schematic-dut` (`layout/tests`, `compare640/test_score.py`,
`compare640/diag/test_*.py`).
