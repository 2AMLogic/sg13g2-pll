# RECORD-010: why the C_cp = 0 anchor does not reproduce RECORD-003/004 at `fast` / `slow` (issue #330)

- **Slug**: `sg13cmos5l-loop-bandwidth-pm`
- **Issue**: #330 (Part of #16). Follows [RECORD-009](RECORD-009-issue203-fast-slow-bundle-pm-with-real-cp.md) (#203, PR #332).
- **Append-only.** No earlier record, template, script, request, snapshot,
  report or corners file is edited. New artifacts only:
  `../reports/issue330/ab/` (decks, `.dat`, `run_ab.sh`,
  `run_pdk_ab.sh`, `pm.py`).
- **Runs**: nine single-unit local `ngspice -b` runs (`ngspice-46`, one corner
  each, sequential). No grid, no batch submit, no re-run of the RECORD-009 jobs
  `klt-sim-eac8c7058128` / `klt-sim-305db5c52616`.
- **Tooling**: `ngspice-46` (`~/.local/bin/ngspice`), x86-64 Linux shared
  worker. The previous tree (`old` in the decks) was a clean checkout of
  `ihp-sg13cmos5l` revision `607e18d4bd9214a52575c194b4181ef449f9252f`,
  the cold-start pin at the time of the runs. The replacement (`cur`) was
  the worker's broker install. The file hashes below identify its inputs.
  RECORD-009 documents that its `f7bca326` install label also names the
  later CMOS5L pin, but the cold-start installation reads a different
  `resistors_mod.lib` from its SG13G2 sibling.
- **Reduction**: `pm.py` interpolates the |T| = 1 crossing (log-f, log-|T|) of
  `wrdata` output; PM = 180 deg + phase there. At the committed
  `fast` input it returns the same 44.345 deg `klt` measured.
- **Offline check**: from this bench directory, run
  `python3 -I testbench/test_issue330_anchors.py` to compare the nine archived
  sweeps with the published anchor values and exercise both replay drivers.
- **Worker replay.** Run `bash reports/issue330/ab/run_ab.sh` for the three
  deck variants and `bash reports/issue330/ab/run_pdk_ab.sh` for the six
  tree comparisons. Both use the archived decks, filter snapshots and
  `.spiceinit` files, which reference the original worker's PDK paths.
  Each variant prints its fresh directory under `${TMPDIR:-/tmp}`, where
  it keeps the simulator log and any new trace. A measurement requires a
  successful ngspice run and a descending unity-gain crossing.

## Cause

**Changing the PDK tree reproduces the anchor offsets.** The
`ihp-sg13cmos5l` checkout in `/home/ubuntu/share/pdk` was replaced on
2026-10-15 (the previous tree survives as
`ihp-sg13cmos5l.bak-20261015T153636Z`, git `607e18d4`, 2026-08-25;
`RECORD-004` was committed 2026-08-30). `cornerRES.lib` changed in the
`res_bcs` / `res_wcs` sections:

| | previous checkout | replacement broker install |
|---|---|---|
| `res_bcs` `rsh_rhigh` / `dw_rppd_par` | 1020 / (not defined) | 1160 / **+0.03e-6** |
| `res_wcs` `rsh_rhigh` / `dw_rppd_par` | 1700 / (not defined) | 1560 / **-0.03e-6** |
| `res_typ` | `res_area = res_rpara = 1.0` | all `d*` params 0.0 |
| `cornerRES.lib` sha256 (first 16) | `2c18502104146804` | `c6d749e72cfa2e06` |
| `resistors_mod.lib` sha256 (first 16) | `c2329110bcb66894` | `7c77da0c0419c8a3` |
| `r3_cmc.osdi` sha256 (first 16) | `4fead17bc2e9cbfe` | `746f86fd1b89c309` |

The replacement `res_bcs` / `res_wcs` apply a +/-0.03 um width bias to `rppd`, and
the filter's R1 is `rppd w=0.6u` (DR-006), so the bias is +/-5 % of its width.
The replacement `res_typ` section has zero width bias. The 49.043 deg
nominal match was measured with the legacy library. RECORD-005 reports
49.0432 deg for DR-008 at `typ`, 27 C, with `cornerRES.lib` hash prefix
`2c18502104146804`. RECORD-009 imports that row. Its replacement-tree
batch run covered only `fast` at -40 C and `slow` at 125 C, so the
replacement-tree `typ` anchor remains unmeasured.
[Nominal report](../reports/sim.pm_ccp_nominal.json) ·
[Fast/slow batch report](../reports/issue203/sim.pm_ccp_bundles.batch.json)

The experiment changes the resistor card, its corner parameters and its OSDI
model together. It isolates the tree change but does not measure each file's
contribution. The three replacement hashes match the `source_sha256` entries
in [RECORD-009's batch report](../reports/issue203/sim.pm_ccp_bundles.batch.json).
The three previous-checkout hashes match the files listed in the
[RECORD-006 staged-model inventory](../corners/staged_pdk_rerun319.sha256.csv)
from `ihp-sg13g2` revision `5cccb161f7492697cfa52eb14dc03beb00bdca9e`.
The local A/B decks record the CMOS5L include
paths. The matching hashes identify these files without establishing a
separate checkout revision for the sibling on the A/B worker.

## Evidence

### A/B on DR-008 `fast` (-40 C), replacement PDK, one corner each

All three use `tb_loop_ac_real_resized.sp.tmpl` with the inputs the klt request
already carries for `dr008_fast_nocp`
(Kd 1.750782e-6, Kv 4.619851e8, 1/N 0.0078740157; these equal
Icp/2pi, 2pi*Kvco, 1/127 from `RECORD-004`'s row, so the operating-point feed
is not the cause).

| Variant | Deck difference vs original | f_c (Hz) | PM (deg) |
|---|---|---|---|
| A `orig` | original template: `cornerRES res_bcs`, `.option temp=-40` | 3.628450e5 | 44.345 |
| B `mosff` | A plus `.lib cornerMOShv.lib mos_ff` (what the klt request adds) | 3.628450e5 | 44.345 |
| C `mosff_dottemp` | B with `.temp -40` instead of `.option temp` | 3.628450e5 | 44.345 |

`diff tb_A_orig.sp tb_B_mosff.sp` shows the added `.lib` line and the
changed `wrdata` output filename. All three decks give the batch run's PM.

### Anchor on the previous and replacement PDK trees (three tuples, original deck)

| Tuple | Corner | Committed PM | Previous tree PM / f_c | Replacement PM / f_c | Committed f_c |
|---|---|---|---|---|---|
| DR-008 band 00 / low | `fast`, res_bcs, -40 C | 45.592 | **45.592** / 3.686111e5 | 44.345 / 3.628450e5 | 3.686111e5 |
| DR-008 band 00 / low | `slow`, res_wcs, 125 C | 53.454 | **53.454** / 4.352370e5 | 54.953 / 4.519307e5 | 4.352370e5 |
| DR-007 band 00 / mid | `slow`, res_wcs, 125 C | 49.973 | **49.973** / 3.592385e5 | 51.751 / 3.711725e5 | 3.592385e5 |

On the previous tree all three PM *and* f_c values equal the committed
`RECORD-003`/`004` values to every printed digit. On the replacement tree
the PM values equal `RECORD-009`'s anchors (44.345, 54.953, 51.751 deg).
Its batch crossover frequencies differ from these local reductions by up to 1.5 Hz.

### Gate (`RECORD-005`: the C_cp = 0 anchor "must reproduce" the committed PM)

The anchor reproduces the committed PM exactly (difference 0.000 deg, to the
3 decimals the committed CSVs carry) at all three tuples when the previous PDK
tree is used. On the replacement tree the offsets are -1.247, +1.499 and
+1.778 deg. Reproducing the earlier numbers on the previous checkout does
not identify which PDK bytes the original RECORD-003/004 runs read.

## Row 6a on the replacement broker install

`RECORD-009` measured real-cp PM on the replacement model inputs using the
frozen `cp_otabuf.spice` from **before DR-010 Amendment 1** (#671). The own-
and full-range PM values below come from those batch measurements. The amended pump and
the cold-start PDK pair have no real-cp measurement in this comparison.

| Tuple | Corner | Anchor, no cp | PM with real cp, own / full range | Row 6a (>= 45 deg) |
|---|---|---|---|---|
| DR-008 band 00 / low | `fast`, -40 C | 44.345 | 43.788 / 43.648 | **fails**, and fails with no cp at all |
| DR-008 band 00 / low | `slow`, 125 C | 54.953 | 54.116 / 53.916 | passes |
| DR-007 band 00 / mid | `slow`, 125 C | 51.751 | 51.158 / 50.880 | passes |

Under the previous tree the DR-008 `fast` anchor passed (45.592 deg; about 45.0 / 44.9
with the cp's measured -0.56 / -0.70 deg, a projection, not a run, and
borderline). On the replacement model inputs the anchor is already 0.655 deg
below the floor. **DR-008 `fast` fails row 6a on that bench**, with either
the unloaded anchor or the historical cp.

### Which of the three closures could work (arithmetic on measured numbers)

The issue lists: fine-trim recentre, joint R1/C1/C2 retune, lower cp VOUT
capacitance.

- **Lower cp VOUT capacitance** cannot close it: with the cp removed entirely
  the `fast` anchor is 44.345 deg, still below 45. Best case recovers only the
  cp's own 0.56-0.70 deg.
- **Fine-trim recentre** cannot close it by itself: on the replacement tree the
  `slow` anchor f_c is already 451.93 kHz at 11 uA, above the 450 kHz ceiling
  (449.4 kHz with the cp). `fast` needs more Icp for PM, `slow` needs less for
  f_c. Extrapolating `RECORD-004`'s ~1.5 deg/uA `fast` slope (previous tree)
  to the 0.655 deg deficit gives roughly +0.45 uA, about +4 % Icp and about +4 %
  `slow` f_c, past the ceiling. That slope is extrapolated from an older tree,
  not measured.
- **Joint R1/C1/C2 retune** is the only remaining option, but picking its values
  needs a verified scan on the replacement tree across all (band, interval, f_ref)
  tuples. That is a batch grid and is not done here.

## Closure decision record: not written

No `DR-0NN` is added. The elimination above leaves one family of fixes, but a
decision record has to state the values design can lock to, and none were
measured here. Writing a DR that picks a retune without a scan would be a claim
without a testbench. DR-007, DR-008 and spec row 6a are unchanged. The retune
scan and its DR are tracked in #334.

## klt friction

No klt issue is filed. The cause is PDK content drift, not klt behaviour: klt
applied the sections correctly (variants A/B/C agree) and its report already
carries the `cornerRES.lib` hash that distinguishes the two trees.

## Not covered

- The joint R1/C1/C2 retune scan and its decision record (#334).
- Layout parasitics (PEX); supply, mismatch, the #139 lock-detector grid.
- Whether `RECORD-001`..`004`'s other tuples shift on the replacement tree.
  This comparison covers the three non-typ tuples from `RECORD-009`.
