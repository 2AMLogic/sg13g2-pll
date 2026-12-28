# RECORD-012: the #683 refresh -- Amendment 1 cp leg, the six nominal PEX envelopes on the redrawn record, and the VDUMP observation

- **Slug**: `sg13cmos5l-klt-pex-signoff`
- **Issue**: #683. #671 (DR-010 Amendment 1) re-sized six `cp_dumpbuf`
  devices and left the `cp` leg, the `pll_cp` layout and every PEX envelope
  bound to it describing the previous sizing, so `cp` sat in
  `STALE_PENDING`. This record performs the refresh: the re-sized, flattened
  cp leg moves to `dut/`, the six canonical nominal `klt pex` envelopes are
  bound to the redrawn layout record `20261222-020503-1db2f293`, the cp
  benches gain the `VDUMP` observation RECORD-002 said they lacked, and
  the `cp` entry leaves `STALE_PENDING`.
- **Status of #683**: **all four acceptance criteria delivered.** The
  redrawn `pll_cp` is LVS `match` 28/28 devices and 22/22 nets, DRC clean
  and ERC clean (`layout/sg13cmos5l-pll/reports/20261222-020503-1db2f293/`,
  `reports/20261222-021928-82b2290c-erc/`); the manifest's record-bound
  citations and all six envelopes describe the export #671 landed;
  `check_pex_coverage.py` passes with no stale-pending entry and holds cp's
  tracking rows; the cp envelope reports finite `VDUMP` and `VOUT` on both
  legs at the nominal point with the output-current rows preserved.

## Conditions

- **Tool**: `klt 0.8.0` (the `layout/requirements.txt` pin, installed by
  `layout/bin/setup-venv.sh` into the gitignored `layout/.venv`) with
  `klayout==0.30.12` pinned over the newer wheel that install resolves -- the
  engine `signoff.yml`'s grade job pins. Deck `sg13cmos5l`
  `sha256:5a43b8eb0e1a4c228169cd33d820bf75ca5640812587f68c07f24f4aa2a1738f`,
  `released: true`.
- **Simulator**: ngspice-47 (`/home/ubuntu/.local/bin/ngspice`, the host
  install), `OMP_NUM_THREADS=2`, one corner, `--backend local`. The
  requests' absolute `osdi_preload` paths into the install ran unmodified.
- **PDK**: `/home/ubuntu/share/pdk` (`ihp-sg13cmos5l`, a release-tarball
  install, so the revision below is the pin, not a run attestation). PDK
  revisions per `sim/README.md`'s pins: PDK `ihp-sg13cmos5l` revision
  `607e18d4bd9214a52575c194b4181ef449f9252f`, PDK `ihp-sg13g2` revision
  `5cccb161f7492697cfa52eb14dc03beb00bdca9e`.
- **Corner**: one nominal corner per block (`mos_tt`, 27 C, 3.3 V), the
  requests otherwise as RECORD-011 committed them except cp's two (section
  4). **No PVT grid was run.**
- **Host**: AWS dispatch worker, x86-64. Nothing host-wide was installed or
  changed; `layout/.venv` is gitignored and the scratch directories were
  removed.

## 1. What this record delivers

| Item | Where |
| --- | --- |
| Re-sized, flattened cp leg (6 device cards differ from the previous leg) | `dut/pll_cp.schematic.sp`, `leg-provenance.json` |
| cp benches with the `VDUMP` observation; requests declaring four measurements each | `dut/tb_cp_up.sp`, `dut/tb_cp_dn.sp`, `requests/cp_{up,dn}.request.json` |
| Six canonical nominal PEX envelopes on record `20261222-020503-1db2f293` | `reports/pex.{pfd,cp,loop_filter,vco,divider_chain,lock_detector}.json` |
| Retained cp parasitic netlist, the extracted-side testbench copies and the four per-leg corner decks | `reports/refresh683/` |
| Manifest citations on the record; `STALE_PENDING` retired; the gate holds cp's tracking rows | `manifests/sg13g2-pll.json`, `manifests/sg13g2-pll.tier-report.json`, `manifests/_common.py`, `manifests/check_pex_coverage.py` and its test |

## 2. The leg

`flatten-schematic.py` (unchanged, `sha256:1dbb3810…7155`) re-flattens
`design/sg13cmos5l/netlist/cp.spice`
(`sha256:f2f1e8887861508d3aea27f2830a7bc86dc708ee0d63b8d0e5161fd8d5e45a75`)
into `dut/pll_cp.schematic.sp`
(`sha256:c4d695cb1795c7e1629681ec9f2329caae23e316bacbbf061ef4882b0bfccb6c`),
run from this directory so the header's relative source path matches the
gate's own re-flatten.

Against the previous gated leg (`sha256:968f09e0…eb81`, the 2026-10-09
sizing) exactly six device cards differ, all in `XBUF`:

| Card | Previous | Amendment 1 |
| --- | --- | --- |
| `XXBUF_MN3`, `XXBUF_MN4` | `sg13_hv_pmos w=24u l=1u` | `sg13_hv_pmos w=96u l=2u` |
| `XXBUF_MP1`, `XXBUF_MP2` | `sg13_hv_pmos w=6u l=0.5u` | `sg13_hv_pmos w=9u l=0.5u` |
| `XXBUF_MP3`, `XXBUF_MP4` | `sg13_hv_nmos w=16u l=1u` | `sg13_hv_nmos w=64u l=2u` |

28 device cards, 22 nets and the nine-pin positional DUT as before.
`leg-provenance.json` carries the new `source_sha256` and `leg_sha256`; its
`flattener_sha256` is unchanged. No hash was typed: both values are the
digests of the regenerated files, and the gate's independent re-flatten
compares bytes.

## 3. The six canonical envelopes

All six are bound to the blocks of record `20261222-020503-1db2f293`
(`layout.path` is the `record_store.py` object each GDS symlink resolves
to, the spelling `check_pex_coverage.gds_citations` accepts since #646) and
were produced by `run-klt-pex.sh`'s exact command: klt 0.8.0, KLayout
0.30.12, ngspice-47 (`/home/ubuntu/.local/bin/ngspice`), deck
`sg13cmos5l` (`sha256:5a43b8eb…1738f`), `--backend local`, one corner
(`mos_tt`, 27 C, 3.3 V). Every envelope: `status: pass`, nothing failed or
errored, `body_bias: biased` with zero unbiased devices,
`pin_order_mismatch` / `pin_count_mismatch` / `flat_dut_mismatch` null,
`model_mismatch` null (`lock_detector`'s benign `count_only` excepted, as
RECORD-004), `corner_count: 1`, `reference_netlist` and every
`schematic_netlist` the committed `dut/` leg at its committed sha256.

**Five are byte-identical to the envelopes they replace.** The redraw
changed only `pll_cp.gds`; the other five GDS in
`20261222-020503-1db2f293` are byte-identical to
`20261221-034901-49a4c45a` (`cmp` on all five), so their sha256-named
objects, and therefore each envelope's `layout.path`, are the same. All six
were re-run rather than copied, and the five came back with RECORD-011's
own file hashes: `pfd` `c9087b9c…`, `loop_filter` `6bfde340…`, `vco`
`e5296a96…`, `divider_chain` `f7e1c44c…`, `lock_detector` `b73b5b50…`.
Their `delta[]` rows reproduce RECORD-011 to the printed digit
(`git status` names only `pex.cp.json` under `reports/`). Wall: 14 s, 2 s,
15 s, 231 s and 141 s.

| Block | Row | Schematic | Extracted | delta % |
| --- | --- | --- | --- | --- |
| `pfd` | `up_avg` / `dn_avg` | 0.0444679 / 0.374396 | 0.0790905 / 0.409042 | +77.86 / +9.254 |
| `loop_filter` | `t63_nz_s` (s) | 6.88192e-7 | 8.92463e-7 | +29.682 |
| `vco` | `clk_period_s` (s) | 1.46022e-9 | 3.66469e-9 | +150.968 |
| `divider_chain` | `div_period_s` / `ck_period_s` (s) | 6.40005e-7 / 1.0e-8 | 6.4e-7 / 1.0e-8 | -0.001 / 0.0 |
| `lock_detector` | `lock_cross1_t` / `lock_cross2_t` / `idd_lock_avg` | | | +33.569 / +16.918 / -91.225 |

**One regenerated: `cp`** (below). Envelope
`sha256:929009cfe6200a88127ab6a8702dbe44f7da95a244197fef9f35e148f63a4b15`,
extraction 28 devices / 22 nets, netlist
`sha256:cae95b24a584e665d504e6608e3c528f86b992fadeba6bec6e92376502441b50`.
The retained netlist in `reports/refresh683/pll_cp.pex.spice` carries that
same digest, so it is exactly the extraction the envelope measured.

## 4. cp: the VDUMP observation

RECORD-002's standing limit was that these benches "do not observe the
DR-010 buffer": each request measured `i(Vout)` alone. Each request now
declares four measurements, in this order:

| Row | Expression | Meaning |
| --- | --- | --- |
| `icp_up_a` / `icp_dn_a` | `i(Vout)` | the steered leg's mirrored output current (unchanged) |
| `vdump_up_v` / `vdump_dn_v` | `v(xdut.vdump)` | the dump buffer's output, the idle leg's switch-common node |
| `vout_up_v` / `vout_dn_v` | `v(vout)` | the node `VDUMP` must track (held by `Vout`) |
| `vtrack_up_v` / `vtrack_dn_v` | `v(xdut.vdump) - v(vout)` | the tracking offset, `VDUMP - VOUT` |

**Same node on both legs, non-loading, pin contract preserved.** `VDUMP` is
an internal net of `.subckt cp`, not one of its nine pins, so it is internal
to `pll_cp` on both legs: the flattened schematic leg keeps it as the net
`VDUMP`, and the extraction keeps it as the star hub `VDUMP` with its
terminal nodes `VDUMP__t0…` behind the net's series resistors
(`RVDUMP_t0 VDUMP__t0 VDUMP 20.3` in the retained netlist). `klt pex` reuses
the testbench's positional `Xdut DN IBN IBP ICN ICP UP VDD VOUT VSS pll_cp`
line verbatim on the extracted side and re-points only the DUT `.include`
(`reports/refresh683/cp_*.extracted-dut-testbench.spice`), so
`v(xdut.vdump)` names the same physical node on both. The probe is a
post-analysis vector read: the four corner decks
(`reports/refresh683/cp_{up,dn}.{schematic,extracted}.corner.cir`) carry
the identical `let` lines after one `op`, and no element is added to either
circuit. The DUT stays a nine-pin positional instance; `--pins` in
`run-klt-pex.sh` is unchanged; `pin_count_mismatch`, `pin_order_mismatch`
and `flat_dut_mismatch` are null.

`manifests/check_pex_coverage.py` now holds cp to this (`CP_TRACKING`): each
request must declare exactly those four measurements in order, and the
envelope must carry one `pass` delta row per measurement with finite
schematic and extracted values. A request reverted to the output current
alone fails the gate (`test_check_pex_coverage.py`: missing row, non-finite
value on either leg, non-`pass` row, request no longer declaring the
observation, and the requirement not extending to siblings).

**Bench conditions** (both benches, one corner): `mos_tt`, 27 C, `VDD` 3.3
V, `VOUT` held at 1.65 V by `Vout`, `Iref` 10 uA into each of `IBP`, `ICP`,
`IBN`, `ICN`, `UP`/`DN` at 3.3/0 V (`cp_up`: the p leg steered to `VOUT`,
the n leg to `VDUMP`) and 0/3.3 V (`cp_dn`: the reverse). This is the
nominal 10 uA operating point the RECORD-001 bench already used, **not**
DR-010 Amendment 1's 80 uA idle condition and not a PVT point.

| Row | Schematic leg | Extracted leg | Extracted - schematic | delta % | Previous envelope (RECORD-011) |
| --- | --- | --- | --- | --- | --- |
| `icp_up_a` (A) | 1.000047e-5 | 9.993491e-6 | -6.98 nA | -0.07 | 1.001459e-5 (+0.141 %) |
| `vdump_up_v` (V) | 1.574014 | 1.573666 | -0.347 mV | -0.022 | not measured |
| `vout_up_v` (V) | 1.65 | 1.65 | 0 | 0.0 | not measured |
| `vtrack_up_v` (V) | -0.0759864 | -0.0763338 | -0.347 mV | -0.457 | not measured |
| `icp_dn_a` (A) | -1.00175e-5 | -1.00174e-5 | +0.10 nA | +0.001 | -1.00214e-5 (-0.039 %) |
| `vdump_dn_v` (V) | 1.721858 | 1.72219 | +0.332 mV | +0.019 | not measured |
| `vout_dn_v` (V) | 1.65 | 1.65 | 0 | 0.0 | not measured |
| `vtrack_dn_v` (V) | +0.0718580 | +0.0721897 | +0.332 mV | +0.462 | not measured |

Read off the table:

- **Every value is finite on both legs**, and `VOUT` is the held 1.65 V on
  both, as the bench defines it.
- **The tracking offset at this point is -76.0 mV (`cp_up`) and +71.9 mV
  (`cp_dn`) on the schematic leg, -76.3 mV and +72.2 mV on the extracted
  leg.** Post-layout parasitics move it by -0.35 mV and +0.33 mV -- under
  half a percent of the offset, and the same sign. The redrawn layout's
  extracted routing (22 nets, 5293.66 um of wire, against 4112.49 um on the
  #195 cp) does not degrade the buffer's tracking at this point.
- **The two current rows are preserved and the schematic values are
  unchanged to every printed digit.** The extracted currents moved
  (`+0.141 %` to `-0.07 %`, `-0.039 %` to `+0.001 %`) because `pll_cp` was
  redrawn: the dump buffer still does not carry the steered leg's current,
  so this is the new routing's parasitic load, not the re-sized buffer.
- Both offsets are inside DR-010 Amendment 1's 100 mV bound, but at the
  nominal 10 uA point only. **This is not the 80 uA idle PVT result**: that
  evidence is `sg13cmos5l-cp-icp-trim` RECORD-009 (schematic), and its
  post-layout PVT campaign stays with #672 (item 3 of this issue). The
  requests declare no `limits`, so every row is `pass` by construction --
  these are measured facts, not graded ones.

## 5. The manifest and the gates

- `manifests/sg13g2-pll.json`: every record-bound citation moved to
  `20261222-020503-1db2f293` together (`2.analog`, `2.digital`, `3`,
  `4.analog`, `4.digital`, and the LVS halves of `11.analog` and
  `11.digital`), because four gates derive the one authoritative record from
  `4.analog`. `11.analog`'s ERC half is the `lock_detector` read of the new
  analog ERC record `20261222-021928-82b2290c-erc` (#683's cp re-run, the
  four unchanged blocks copied verbatim from #195's record). `7.analog`
  and `7.digital` are unchanged: they pin the vco and divider GDS hashes,
  which the redraw did not move.
- `manifests/_common.py`: `STALE_PENDING` is empty (#195 retired `cp`'s
  first entry, #519 `divider_chain`'s, #683 `cp`'s second). Every block is
  held to the full freshness checks.
- `manifests/check_pex_coverage.py`: `CP_TRACKING` (section 4).
- `manifests/check_erc_coverage.py`: cp's ERC build pin is the repo's
  pinned `klt 0.8.0` and its bundled deck hash (`BLOCK_BUILD`); the gate
  accepts the `{path, scope}` `file` form klt 0.8.0 writes for a
  deduplicated GDS, as its own object-store target only.
- Tests: `test_check_pex_coverage.py` asserts the empty `STALE_PENDING`
  state and injects blocks for the mechanism's negative cases;
  `test_cp_export_change_is_stale` now holds a moved cp export to the
  freshness checks with no exception; `test_check_erc_coverage.py` gains
  the input-file-form cases.

Verified on this host: `check_pex_coverage.py` (`stale-pending: none`),
`check_lvs_coverage.py`, `check_drc_coverage.py`, `check_erc_coverage.py`
(`11.analog met ... 11.digital met, defects none`), their unit tests,
`python3 -B scripts/run_gates.py` (every gate), and the tier report
regenerated at the pinned grading build (klt 0.8.0, `klayout==0.30.12`).

## Limits of this record

- One corner per block, no `limits` declared: nominal evidence integrity,
  not a PVT or spec pass. The vco/pfd/loop_filter deltas are large and real.
- The cp tracking observation is one nominal 10 uA point on two benches.
  Its PVT and Monte Carlo versions are #672's, to be expressed as `klt sim`
  corners / `monte_carlo` on the batch fleet; none was run here.
- `lock_detector`'s envelope remains RECORD-004's read, byte-identical.
