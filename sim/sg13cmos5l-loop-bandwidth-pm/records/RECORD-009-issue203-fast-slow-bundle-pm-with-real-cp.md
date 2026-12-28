# RECORD-009: measured `fast` / `slow` PM with the real idle `cp` on VCTRL (issue #203)

- **Slug**: `sg13cmos5l-loop-bandwidth-pm`
- **Issue**: #203 (Part of #16). Follows `RECORD-005` (#196).
- **Append-only.** No earlier record, template, script, request, snapshot,
  report or corners file is edited. Every artifact cited below is new:
  `../reports/issue203/`, `../corners/results_resized_issue203_ccp_bundles.csv`,
  `../corners/cout_issue203_bundles.csv`.
- **Claim under test**: `RECORD-005` projected, from an off-bundle `typ`
  sensitivity, that the DR-008 `fast` tuple drops below the 45 deg floor of
  spec row 6a once the real `cp` is on VCTRL. This record replaces that
  projection with a run on the `fast` / `slow` bundles.

## What was run

Both requests were submitted **unchanged** to the Spot batch fleet with
`klt sim <request> --backend batch --wait-for-capacity 600`. No local grid was
run. This is the first live `--backend batch` run of an `ihp-sg13cmos5l`
request (klayout-tools#2727), and it completed.

| Request | Corners | Fleet job | Instance | State |
|---|---|---|---|---|
| `pm_ccp_bundles.request.json` | `fast`/-40 C, `slow`/125 C | `klt-sim-eac8c7058128` | `m7i.4xlarge` spot | done, exit 0, 2/2 pass |
| `cout_bundles.request.json` | `fast`/-40 C, `slow`/125 C | `klt-sim-305db5c52616` | `c7i.8xlarge` spot | done, exit 0, 2/2 pass |

- Client: `klt 0.9.2.dev661+g1de5c0432aad`. Runner and engine versions, model
  library hashes, netlist hashes and per-corner measurements are in the two
  full reports `../reports/issue203/sim.pm_ccp_bundles.batch.json` and
  `sim.cout_bundles.batch.json` (re-fetched with `--attach <job id>`;
  receipts under `../reports/issue203/*/batch-receipt.json`).
- Model inputs, identified by hash: both reports list 18
  `staged_model_inputs` (name, staged `sha256`, `source_sha256`), and each
  staged hash equals the worker-side hash of the same name under
  `environment.remote.worker_environment.model_inputs`
  (`pdk_stamp_comparison: match`). Those hashes are the identity of record
  for the models and OSDI objects. `models_lib_sha256`
  (`5a1f862dc304fdfe2fb9758b15d54809a688d83c3ce981dad2e8473b3e93481a`,
  `cornerMOShv.lib`) is one of them, not a tree hash.
- PDK install label: PDK ihp-sg13cmos5l revision
  f7bca32694fe3d58be0cc7d9df4b9f5db7161a14. This is the `version` in
  `.pdk-store.json` of the client's artifact-broker install
  (`/home/ubuntu/share/pdk/ihp-sg13cmos5l`, not a git checkout), and the
  string `sim/README.md` carries as `PDK-PIN ihp-sg13cmos5l` since #731
  (the pin still named the legacy `607e18d4...` commit when the run was
  made). **It is a label, not a statement that the model bytes are those of
  that upstream tree.** The broker install holds regular copies of the model
  cards. At that upstream commit CMOS5L links shared cards into the SG13G2
  sibling, and in the `sim/README.md` cold-start install (sibling at the
  `ihp-sg13g2` pin) two of them differ from what ran:

  | Card | Ran (`source_sha256`) | Cold-start sibling |
  |---|---|---|
  | `resistors_mod.lib` | `7c77da0c...` | `c2329110...` |
  | `sg13g2_moshv_mod.lib` | `58ce3084...` | `d4b348b4...` |

  The resistor card is an input of the no-cp anchor too. A rerun from the
  cold-start trees is therefore not the same model closure; identify these
  results by the staged and worker hashes in the reports.
- The first `klt sim` run printed its report to stdout only (`-o` holds just
  the receipt), so the reports were recovered by re-attaching to the finished
  jobs; nothing was re-simulated.
- Reduction: `testbench/summarize_issue196.py`, unmodified, run on a scratch
  copy of this slug directory so the committed `RECORD-005` outputs and
  reports were not overwritten; its two CSV outputs were then saved under the
  new names above. The `typ` rows come from the committed `RECORD-005`
  nominal reports and reproduce its numbers.

## Result: measured PM per tuple (spec row 6/6a: PM >= 45 deg, f_c < f_ref/10 = 450 kHz)

**Historical charge pump.** Every number and verdict below is for the frozen
`../netlist-snapshots/cp_otabuf.spice`, which is the DR-010 pump **before
Amendment 1** (#671). Amendment 1 resized the dump-buffer mirror loads and
PMOS input pair, including the VOUT-connected `XMP1` (W 6 um there, 9 um in
`design/sg13cmos5l/netlist/cp.spice`), whose input capacitance this campaign
measures. These jobs do not measure the present schematic's PM.

| Tuple | Bundle | PM before (deg) | Anchor, no cp (deg) | PM after, own interval | PM after, full range | max f_c (Hz) | Verdict (own / full) |
|---|---|---|---|---|---|---|---|
| DR-008 band 00 / low | `fast` | 45.592 | **44.345** | 43.788 @ 0.7 V | 43.648 @ 2.7 V | 3.614e5 | **fail / fail** |
| DR-008 band 00 / low | `typ` | 49.043 | 49.043 | 48.390 | 48.231 | 3.834e5 | pass / pass |
| DR-008 band 00 / low | `slow` | 53.454 | **54.953** | 54.116 @ 0.7 V | 53.916 @ 2.7 V | 4.494e5 | pass / pass |
| DR-007 band 00 / mid | `slow` | 49.973 | **51.751** | 51.158 @ 0.9 V | 50.880 @ 2.9 V | 3.694e5 | pass / pass |

`slow` f_c stays under the 450 kHz ceiling, but DR-008 `slow` is within 0.6 %
of it (449.43 kHz full range). Cp idle capacitance on the `fast` / `slow`
bundles, 11 uA code, full range: 9.58-16.72 fF (`fast`), 9.97-16.56 fF
(`slow`), against 9.75-16.58 fF at `typ`.

**Measured verdicts: DR-008 `fast` fails row 6a; DR-008 `slow`, DR-008 `typ` and
DR-007 `slow` pass.** The `fast` fail matches the sign of the `RECORD-005`
projection (44.93 / 44.77 deg projected, 43.79 / 43.65 deg measured).

## Caveat that decides how far this verdict can be used: the anchor does not reproduce

`RECORD-005` defines the C_cp = 0 anchor as a regression gate that "must
reproduce" the committed `RECORD-003`/`004` PM. At `typ` it does (49.043 =
49.043). On the new bundles it **does not**:

| Tuple | PM before | Anchor | Offset |
|---|---|---|---|
| DR-008 `fast` | 45.592 | 44.345 | -1.247 deg |
| DR-008 `slow` | 53.454 | 54.953 | +1.499 deg |
| DR-007 `slow` | 49.973 | 51.751 | +1.778 deg |

- The bias-only control equals the anchor in all four, so the offset is not
  the VCTRL bias network.
- The part of the change that is the cp itself is consistent and small:
  -0.557 deg (own interval) and -0.697 deg (full range) at `fast`, versus the
  -0.658 / -0.818 deg the `typ` sensitivity predicted.
- About 1.25 deg of the `fast` shortfall below the committed 45.592 is
  therefore **not** caused by the cp. The cause is not established here. Until
  it is, this bench does not reproduce `RECORD-004`'s own `fast` result with the
  cp removed, so the absolute `fast` fail (and the absolute `slow` passes)
  are measured on a bench whose baseline is unexplained.
- Not claimed: that DR-008 `fast` truly fails, or that its true margin is
  positive. Claimed: the unchanged request gives 43.65-43.79 deg at `fast`.

## Closure decision record: not written

The issue asks for a new decision record when a tuple fails. None is added,
because any retune verified on this bench would be verified against a
baseline that is 1.25 deg away from the one DR-008 (status: proposed) was
derived on. DR-007,
DR-008 and spec row 6a are unchanged. The open items are tracked in the
follow-up issue linked from the PR.

## Not covered

- Layout parasitics (PEX), as in `RECORD-005`.
- Supply, mismatch and the #139 lock-detector grid.
