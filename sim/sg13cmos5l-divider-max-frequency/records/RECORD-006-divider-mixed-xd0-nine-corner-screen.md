# RECORD-006: the mixed XD0 front end (tspc_mstg_xd2) divides exactly at every screened point at all 9 corners on the batch fleet, N=127 at 1562 MHz included; the all-code sweep is partly measured

Issue #514. Part of #16 (row 3 context). Bench: `sim/sg13cmos5l-divider-max-frequency/`. Continues RECORD-005
(the XD1/XD2 conversion and the local hot-corner diagnostics). Decision record: DR-012, which carries an
appended update.

## What this record claims

1. **`tspc_mstg_xd2` is exact at all 36 endpoint units of the existing bench on the batch fleet**: N=64 and
   N=127 at 640 and 1562 MHz at the 9 corners (`mos_tt`, `mos_ss`, `mos_ff`, `mos_sf`, `mos_fs` at 27 C/3.3 V;
   `mos_tt` at -40 C and 125 C; `mos_tt` at 2.97 V and 3.63 V), five scored FB periods each. It is the first
   candidate in this bench exact for N=127 at the band top at every corner. RECORD-005 had it as a local
   diagnostic at five hot-corner units; this is its fleet screen, same decks, same scoring.
2. **The fleet `mech` units agree.** All 11 are exact, and every scored period carries the ideal swallow
   vector: `XD0..XD4 = 1, 1, 1, 1, 1` for N=127 and `0, 0, 0, 0, 0` for N=64.
3. **The two XD0 mechanisms RECORD-005 named are not present.** On the fleet dumps the one-shot `net1` is
   high for 0.76 to 1.16 CK periods at every corner (0.90 to 1.05 at eight of nine), where `tspc_xd2` held
   it high for 10 CK periods at 125 C; and XD0's launch `dmodout` falls 494 to 519 ps after its CK rise at
   125 C and 1562 MHz, 121 ps or more before the next rise, where `tspc_xd2`'s fell 30 ps after it.
4. **Retimed FB capture at 1562 MHz** is reported per corner and polarity on the unchanged `XFRT`: both
   polarities capture at k+1 at `mos_tt`/27 C, `mos_sf`, `mos_fs` and -40 C, at k+2 at `mos_ss`/27 C and
   125 C, and at `mos_ff`, 2.97 V and 3.63 V the rising edges capture at k+1 and the falling edges at k+2.
5. **`VDD_DIV` current**: at 640 MHz, where the committed chain also divides exactly, the candidate draws
   45 to 49 % less at every corner for both codes. At 1562 MHz it draws 5 to 34 % less than the committed
   chain's miscounting units. Its current rises 2.4 times from 640 to 1562 MHz and N=127 draws only 5 to 8 %
   more than N=64, so RECORD-005's open question on the `_xd2` currents does not arise for this design.
6. **The all-code sweep at 1562 MHz is not complete.** 320 of its 576 units ran on the fleet and every one is exact: all 64 codes at `mos_tt`/27 C,
   `mos_ss`/27 C, 125 C, 2.97 V and 3.63 V. The fast bundle (`mos_ff`, `mos_sf`, `mos_fs`) and -40 C did not run, so
   this record does not yet show the no-holes half of row 3 on the full star.

Spec row 3 is unchanged: this record does not show every N exact at 1562 MHz at all 9 corners, and no
per-corner bracket is measured in it.

## Method

### The DUT

`testbench/gen_frontend_dut.py` renders `netlist-snapshots/divider_chain_tspc_mstg_xd2.spice` (sha256
`20cdd1b3a0dcabe2…`) from `divider_chain_swallow_sized.spice`, the byte-identical snapshot of the committed
DR-017/DR-018 chain, as RECORD-005 describes: XD0 keeps the unit-width `swallow_aoi31`, replaces its toggle
flop with the positive-edge TSPC flop and its modulus flop with the keeper-less transmission-gate
master/slave, and launches the modulus through one transmission gate (`and_tg`); XD1 and XD2 are
`div23_cell_fast` (unit AOI31, TSPC flops, committed NAND2/inverter launch); XD3 to XD5, `XFRT` and the
registered modulus are the committed cells. The decks do not depend on the DUT
(`136084ed…` for `n64_mos_tt_27c_3v3_f1562_detail`, RECORD-005's value).

### The screens

The generator's `detail` phase as in RECORD-004 and RECORD-005: 36 units, one shard running them eight at a
time on a 16-vCPU spot worker. The `mech` phase (11 units: N=127 at 1562 MHz at the nine corners plus both
codes at `mos_tt`/125 C/640 MHz) dumps two FB periods of the stage outputs, the modulus registers and XD0's
launch and flop nodes. Both were submitted by the previous pass with `--submit-only` and read back here with
`--attach <job id>`; nothing was re-launched.

`testbench/frontends/xd0_launch_evidence.py WAVES_CSV_GZ` reads a collected `mech` dump: the CK period, every
run of `net1` high in CK periods and the gaps between them, the fall and rise of `xd0_dq` and `xd0_dmodout`
after the CK rise at or before them, and the lowest and highest level of the XD0 flops' internal nodes.
`testbench/test_frontend_tools.py` covers it on synthetic dumps and asserts, on the nine committed N=127
band-top dumps, that `net1` is never high for more than 1.25 CK periods.

The capture edge is `analyze_waves.py` on each band-top unit's `waves.txt`, settled edges only (the first two
edges of each polarity dropped), as in RECORD-005.

### The all-code sweep and its order

`alln` (576 units: N = 64 to 127 at 1562 MHz at the nine corners) is the committed request, launched as eight
72-unit shards in request order. That order visits the corners as `mos_tt`/27 C, `mos_ss`, `mos_ff`, `mos_sf`,
`mos_fs`, -40 C, 125 C, 2.97 V, 3.63 V, so 125 C and 2.97 V, two of the three corners where `tspc_xd2` counts 128,
sit in its last two shards. Because the fleet admitted about one worker at a time (below), the same
192 decks of the three corners (125 C, `mos_ss`, 2.97 V) were also submitted first as `alln_hot.request.json`: the same ids, bytes and hashes, three 64-unit
shards, in that order. A unit's verdict is the same whichever request ran it.

## Results

### Verdicts at the four endpoints (batch fleet)

Each cell is `exact` (every scored FB period counts N) with the five counts.

`tspc_mstg_xd2`, `detail`, job `klt-sim-4dc3eff1676e`:

| Corner | N=64 @ 640 MHz | N=127 @ 640 MHz | N=64 @ 1562 MHz | N=127 @ 1562 MHz |
| --- | --- | --- | --- | --- |
| `mos_tt`/27 C/3.3 V | exact (64 x5) | exact (127 x5) | exact (64 x5) | exact (127 x5) |
| `mos_ss`/27 C/3.3 V | exact (64 x5) | exact (127 x5) | exact (64 x5) | exact (127 x5) |
| `mos_ff`/27 C/3.3 V | exact (64 x5) | exact (127 x5) | exact (64 x5) | exact (127 x5) |
| `mos_sf`/27 C/3.3 V | exact (64 x5) | exact (127 x5) | exact (64 x5) | exact (127 x5) |
| `mos_fs`/27 C/3.3 V | exact (64 x5) | exact (127 x5) | exact (64 x5) | exact (127 x5) |
| `mos_tt`/-40 C/3.3 V | exact (64 x5) | exact (127 x5) | exact (64 x5) | exact (127 x5) |
| `mos_tt`/125 C/3.3 V | exact (64 x5) | exact (127 x5) | exact (64 x5) | exact (127 x5) |
| `mos_tt`/27 C/2.97 V | exact (64 x5) | exact (127 x5) | exact (64 x5) | exact (127 x5) |
| `mos_tt`/27 C/3.63 V | exact (64 x5) | exact (127 x5) | exact (64 x5) | exact (127 x5) |

The `mech` job `klt-sim-4ffb9468661e` repeats the nine N=127 band-top units with the same counts and
currents to the last digit, and is exact for N=127 and N=64 at `mos_tt`/125 C/640 MHz.

Against RECORD-005: `tspc_xd2`, the same chain with the TSPC modulus flop and the NAND2/inverter launch in
XD0, counts 128 at `mos_ss`/27 C, `mos_tt`/125 C and 2.97 V. The three XD0 changes of `tspc_mstg_xd2` are
what differ, and those three corners are exact here.

### XD0 launch timing on the fleet mech dumps

`xd0_launch_evidence.py` on each N=127 band-top `mech` dump; delays are medians. `dq` is the toggle flop's
D, the AOI31 output.

| Corner | `net1` high, CK periods (min/max) | `dmodout` fall / rise after CK (ps) | `dq` fall / rise after CK (ps) | modulus flop `m` high (V) |
| --- | --- | --- | --- | --- |
| `mos_tt`/27 C/3.3 V | 1.02/1.03 | 409 / 319 | 375 / 524 | 2.94 |
| `mos_ss`/27 C/3.3 V | 0.90/1.02 | 433 / 361 | 408 / 573 | 2.42 |
| `mos_ff`/27 C/3.3 V | 1.03/1.03 | 376 / 289 | 345 / 484 | 3.35 |
| `mos_sf`/27 C/3.3 V | 1.04/1.05 | 433 / 307 | 369 / 532 | 3.23 |
| `mos_fs`/27 C/3.3 V | 1.00/1.01 | 376 / 334 | 381 / 519 | 2.67 |
| `mos_tt`/-40 C/3.3 V | 1.03/1.03 | 324 / 278 | 333 / 459 | 3.36 |
| `mos_tt`/125 C/3.3 V | 0.76/1.16 | 502 / 371 | 420 / 525 | 2.65 |
| `mos_tt`/27 C/2.97 V | 0.93/1.02 | 430 / 357 | 402 / 560 | 2.29 |
| `mos_tt`/27 C/3.63 V | 1.03/1.04 | 382 / 304 | 351 / 498 | 3.57 |

At 125 C the one-shot is shortest and longest (0.76 and 1.16 periods) and the launch is slowest, and the
period is still exact: `net1` is low at the CK edge where `mod0` is high, so XD0 swallows once. The gaps
between `net1` runs are 0.82 to 2.15 periods, the one-and-two pattern of a divide-by-three Q.

**A margin to carry forward.** The modulus flop's master storage node `xd0_dffm_m` has no keeper, and at the
band top it charges only within the 320 ps CK-low phase: its highest level is 73 to 80 % of VDD at `mos_ss`,
125 C, `mos_fs` and 2.97 V (2.42, 2.65, 2.67 and 2.29 V) against 89 % at `mos_tt`/27 C. At 640 MHz and 125 C,
with a 780 ps CK-low phase, the same node reaches 3.95 V. The node drives one inverter, so the units are
exact, but the high-level noise margin is about 0.9 V where a full-swing node would give about 1.8 V. Layout
extraction adds capacitance to that node. A keeper on `xd0_dffm_m`, or a static modulus flop with the
transmission-gate launch, is the first variant to screen if the extracted chain loses a corner.

### Mean VDD_DIV current (mA), batch fleet

`tspc_mstg_xd2` (`detail`), and in brackets the committed DR-017/DR-018 chain from RECORD-004 at the same
point, which miscounts at 1562 MHz and so is not a like-for-like load there.

| Corner | N=64 @ 640 MHz | N=127 @ 640 MHz | N=64 @ 1562 MHz | N=127 @ 1562 MHz |
| --- | --- | --- | --- | --- |
| `mos_tt`/27 C/3.3 V | 0.822 [1.490] | 0.884 [1.723] | 2.019 [2.442] | 2.138 [2.741] |
| `mos_ss`/27 C/3.3 V | 0.790 [1.431] | 0.849 [1.652] | 1.929 [2.130] | 2.028 [2.350] |
| `mos_ff`/27 C/3.3 V | 0.860 [1.559] | 0.925 [1.804] | 2.127 [2.600] | 2.263 [2.937] |
| `mos_sf`/27 C/3.3 V | 0.824 [1.494] | 0.886 [1.728] | 2.027 [2.453] | 2.144 [2.756] |
| `mos_fs`/27 C/3.3 V | 0.820 [1.487] | 0.883 [1.719] | 2.012 [2.433] | 2.134 [2.728] |
| `mos_tt`/-40 C/3.3 V | 0.816 [1.479] | 0.877 [1.709] | 2.014 [2.821] | 2.148 [3.270] |
| `mos_tt`/125 C/3.3 V | 0.841 [1.523] | 0.905 [1.759] | 2.033 [2.139] | 2.135 [2.428] |
| `mos_tt`/27 C/2.97 V | 0.720 [1.304] | 0.772 [1.504] | 1.754 [1.960] | 1.844 [2.159] |
| `mos_tt`/27 C/3.63 V | 0.930 [1.682] | 1.001 [1.949] | 2.293 [2.781] | 2.445 [3.141] |

At 640 MHz the ratio to the committed chain is 0.55 for N=64 and 0.51 for N=127 at every corner. From 640 to
1562 MHz the current rises 2.36 to 2.47 times at every point, where RECORD-005's `_xd2` designs barely
changed, and N=127 draws 5 to 8 % more than N=64, where they drew 2.3 times more. The row 11 figure waits for
the all-code sweep and for extraction.

### Retimed FB capture edge at 1562 MHz

Settled edges only, `analyze_waves.py` on each unit's `waves.txt`; k+n counts CK rises from the DIVOUT edge
to its capture.

`tspc_mstg_xd2`:

| Corner | N=64 rise | N=64 fall | N=127 rise | N=127 fall |
| --- | --- | --- | --- | --- |
| `mos_tt`/27 C/3.3 V | k+1 | k+1 | k+1 | k+1 |
| `mos_ss`/27 C/3.3 V | k+2 | k+2 | k+2 | k+2 |
| `mos_ff`/27 C/3.3 V | k+1 | k+2 | k+1 | k+2 |
| `mos_sf`/27 C/3.3 V | k+1 | k+1 | k+1 | k+1 |
| `mos_fs`/27 C/3.3 V | k+1 | k+1 | k+1 | k+1 |
| `mos_tt`/-40 C/3.3 V | k+1 | k+1 | k+1 | k+1 |
| `mos_tt`/125 C/3.3 V | k+2 | k+2 | k+2 | k+2 |
| `mos_tt`/27 C/2.97 V | k+1 | k+2 | k+1 | k+2 |
| `mos_tt`/27 C/3.63 V | k+1 | k+2 | k+1 | k+2 |

No cell alternates between two edges. `XFRT` is the committed cell, so its delays are RECORD-004's: at
`mos_tt`/27 C/3.3 V an FB edge follows its DIVOUT edge by 944 to 959 ps and its capture CK edge by 427 to
500 ps; at 125 C by 1634 to 1653 ps and 1105 to 1206 ps. The k+2 corners are the ones where that clk->Q
outlasts the time from the DIVOUT edge to the next CK rise, so the retimer misses one edge and takes the
next; every CK count in this record is taken on FB and is unchanged by it. At `mos_ff`, 2.97 V and 3.63 V
the two polarities capture at different edges, the duty distortion DR-012's RECORD-003 update describes. A
uniform k+2 shifts FB against DIVOUT by one CK period; the mixed one shifts only the falling edge, by one
CK period in an FB period of N: 0.8 % of the period at N=127 and 1.6 % at N=64, half that as a duty change.

### All-code sweep at 1562 MHz

`alln` and `alln_hot`, batch fleet, five scored FB periods per unit as in the endpoint screen. Per-unit
rows are in `corners/maxfreq-alln.csv` and `corners-hot/maxfreq-alln.csv`.

| Corner | Codes run | Exact | Miscounting codes (counts) | Codes not run |
| --- | --- | --- | --- | --- |
| `mos_tt`/27 C/3.3 V | 64 of 64 | 64 | none | none |
| `mos_ss`/27 C/3.3 V | 64 of 64 | 64 | none | none |
| `mos_ff`/27 C/3.3 V | 0 of 64 | 0 | none | 64 to 127 |
| `mos_sf`/27 C/3.3 V | 0 of 64 | 0 | none | 64 to 127 |
| `mos_fs`/27 C/3.3 V | 0 of 64 | 0 | none | 64 to 127 |
| `mos_tt`/-40 C/3.3 V | 0 of 64 | 0 | none | 64 to 127 |
| `mos_tt`/125 C/3.3 V | 64 of 64 | 64 | none | none |
| `mos_tt`/27 C/2.97 V | 64 of 64 | 64 | none | none |
| `mos_tt`/27 C/3.63 V | 64 of 64 | 64 | none | none |

320 of 576 units run: 320 exact, 0 miscounting, 256 not run.

Every code from 64 to 127 divides exactly at 1562 MHz at five corners: the nominal point, `mos_ss`, 125 C, 2.97 V
and 3.63 V. Three of the five are the corners where `tspc_xd2` counts 128 for N=127. One miscount at any code
would end the candidate and there is none, but the fast bundle and -40 C are not measured: they are the shards
the fleet refused, and RECORD-004 found XD0's extra swallows at the fast corners of the XD0-only candidates.
Five corners do not make the sweep.

### Fleet capacity in this pass

Every submit carried `--wait-for-capacity 600`. Between 05:27Z and 07:05Z the fleet reported 160 to 512 vCPU
in flight against `BATCH_MAX_VCPU` 224, held by 5 to 16 launch reservations whose oldest was 23 to 24 h old, so
one to three 16-vCPU workers ran at once for every client and each refused shard spent its 600 s. Of the eleven
shards submitted for the all-code sweep, five launched. The stale holds are tracked as 2AMLogic/2am#10101 and
2AMLogic/2am#10172. No grid was run locally.

## What this record does not contain

- The complete all-code sweep (576 units): 320 units are exact and the 256 units of `mos_ff`, `mos_sf`,
  `mos_fs` and -40 C did not run (fleet capacity). The shard maps of both requests are committed with the
  reports; `klt sim alln.request.json --backend batch --resume` harvests the finished shards and launches
  the rest.
- Per-corner exact-N brackets (`coarse`/`refine`) of any design. The `coarse` request of `tspc_mstg_xd2` is
  rendered as four 72-unit shards; its first launch was refused at every shard and none is scored.
- Brackets for `dynamic_tg_xd2` and `tspc_xd2`.
- Any schematic, netlist, layout, extraction or LVS evidence: nothing is landed under `design/` until a
  design divides exactly for every N at 1562 MHz at all 9 corners.

## Provenance

- **PDK**: PDK ihp-sg13cmos5l revision 607e18d4bd9214a52575c194b4181ef449f9252f — the `sim/README.md` pin,
  staged byte-exact beside the decks (per-file sha256 in `testbench/frontends/tspc_mstg_xd2/staged_pdk.sha256.csv`,
  names and hashes identical to RECORD-001's `testbench/maxfreq/staged_pdk.sha256.csv`; closure into PDK
  ihp-sg13g2 revision 5cccb161f7492697cfa52eb14dc03beb00bdca9e). The eleven files were checked against the
  committed manifest before the jobs were read back; the fleet image's own `/opt/pdk` tree is not what the
  decks include.
- **DUT**: `netlist-snapshots/divider_chain_tspc_mstg_xd2.spice`, staged as `decks/divider_chain.spice` with
  its sha256 in `staged_dut.sha256`.
- **Tools**: ngspice-47 on the worker (banner in each report's `worker_environment`); runner klt 0.10.0;
  client klt `0.10.11.dev996+gb83f9a0a2bd5`. Workers: spot, us-east-1, `m6i.4xlarge`, eight units at a time.
- **Batch route**: `tspc_mstg_xd2` endpoint screen, job `klt-sim-4dc3eff1676e` (launched 2026-12-24T04:41Z,
  1067 s); `tspc_mstg_xd2` mech, job `klt-sim-4ffb9468661e` (launched 04:42Z, 456 s); receipts in the design's
  `run-detail/` and `run-mech/`. All-code sweep: `klt-sim-ba35bd998504` (`mos_tt`/27 C, all codes, and
  `mos_ss` N=64 to 71; launched 05:42Z) and `klt-sim-d11b2d205611` (3.63 V; 06:06Z) from `alln`;
  `klt-sim-7c80d6883264` (2.97 V; 06:00Z), `klt-sim-a8223445b9af` (125 C; 06:22Z) and `klt-sim-22b4305a8cde`
  (`mos_ss`, all codes; 06:29Z) from `alln_hot`, the last two after one `--resume` pass. Receipts:
  `alln.report.json` carries the two `alln` jobs. `alln_hot` was rendered as three 64-unit shards; its first pass
  launched only the 2.97 V shard, and the later `--resume` pass rewrote `run-alln_hot/batch-shards.json` with the
  other two (125 C, `mos_ss`). `alln_hot.report.json` is the all-resumed merge of the three and names no job
  (`environment.remote` is absent). The 2.97 V job is attested by `alln_hot-2v97.report.json`, read back afterwards
  with `--attach klt-sim-7c80d6883264` on `alln_hot-2v97.request.json` (the 64 decks of that shard; nothing
  re-simulated): 64 of 64 `pass`, deck sha256 equal to `alln.decks.sha256.csv`, and its re-collected edge files
  byte-identical to those in `corners-hot/`. `run-alln/batch-shards.json` and `run-alln_hot/batch-shards.json`
  are the dispatch state at the end of this pass, the shards still to run included.
- **Scoring**: `testbench/collect_maxfreq.py --phase detail` and `--phase mech` into the design's `corners/`,
  `--phase alln` into `corners/` (`alln`) and `corners-hot/` (`alln_hot`); the collector's `vdd_div_draw_a` is
  covered by `testbench/test_collect_maxfreq.py`.
