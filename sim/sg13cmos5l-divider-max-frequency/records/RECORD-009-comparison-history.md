# RECORD-009: Replay of five comparison endpoint screens and the DR-018 baseline at 640 MHz

Part of #514. The five archived endpoint screens contain 141 exact observations
and 39 miscounts. Two earlier schematic coarse runs also contain four points
from the requested baseline grid. They have five exact FB periods in each run.
**All 188 observations have provisional worker-input provenance.** Their
counts can be replayed, but none establishes a frequency bracket on a common
executed PDK closure. The five-design campaign still needs 1,440 verified
coarse measurements across 90 design/corner/code cells.

## Endpoint observations

Each ngspice-47 batch job measured both codes at 640 and 1562 MHz on the
nine-corner star. All 18 observations per design at 640 MHz are exact.
The last two columns count corners with at least one wrong CKIN count in a
settled FB period at 1562 MHz. Every exact observation had five scored
periods. A wrong count can be observed in fewer periods.

| Design | Staged DUT SHA-256 prefix | Batch job | N=64 miscounts at 1562 MHz | N=127 miscounts at 1562 MHz |
| --- | --- | --- | ---: | ---: |
| `dynamic_tg` | `d2a6a9b95491d26b` | `klt-sim-bc12856b803e` | 0 | 8 |
| `tspc` | `852cf51b3efc36eb` | `klt-sim-3bff2e4d4794` | 0 | 8 |
| `dynamic_tg_xd2` | `61ad9c6c9f1157f6` | `klt-sim-a48422d343b7` | 1 | 1 |
| `tspc_xd2` | `3d9b3b0e5d74cfbb` | `klt-sim-9833a609bc7a` | 0 | 3 |
| `committed` | `8a5c4401a295bf7d` | `klt-sim-a7e13f73ba26` | 9 | 9 |

The detailed screens and their stage counts are archived under
`testbench/frontends/<design>/` in RECORD-004 and RECORD-005. Their top-level
decks include additional probes. An endpoint observation at the same clock
frequency does not fill a missing coarse deck.

## Baseline coarse observations in the layout bench

The schematic legs in `sg13cmos5l-klt-pex-signoff/compare640-r10` and
`compare640-r11` staged the pre-DR-019 benchmark DUT,
`netlist-snapshots/divider_chain_swallow_sized.spice`. The four reported
deck hashes in each leg match `testbench/frontends/committed/coarse.decks.sha256.csv`.
At 640 MHz, `mos_tt` and 3.3 V, each job measured both endpoint codes.

| Archive | Temperature | Batch job | CKIN counts per FB period |
| --- | ---: | --- | --- |
| `compare640-r10` | 27 °C | `klt-sim-129eae7e210e` | 5 × 64 and 5 × 127 |
| `compare640-r10` | 125 °C | `klt-sim-e5bdeeae4264` | 5 × 64 and 5 × 127 |
| `compare640-r11` | 27 °C | `klt-sim-f8e25283a159` | 5 × 64 and 5 × 127 |
| `compare640-r11` | 125 °C | `klt-sim-2a1703249064` | 5 × 64 and 5 × 127 |

These are eight observations of **four distinct coarse points**. The original
stdout and edge archives are under each run's `results/schematic/` directory.
The extracted legs and RECORD-001's earlier schematic represent other DUTs.

## Inputs and replay

The historical **staged** inputs were
PDK ihp-sg13cmos5l revision 607e18d4bd9214a52575c194b4181ef449f9252f and its linked sibling
PDK ihp-sg13g2 revision 5cccb161f7492697cfa52eb14dc03beb00bdca9e.
Each staged manifest matches the eight model libraries and three OSDI objects
in `testbench/maxfreq/staged_pdk.sha256.csv`. RECORD-004 also describes a
worker-file check on `dynamic_tg`. The archived report rows for all nine jobs
lack include hashes, and their run directories lack the worker completion
records that could supply them. The submit-side hashes and installed PDK
stamps cannot verify the executed closure for these observations.

From the repository root, replay the [per-attempt table](../corners/frontends/comparison-history.csv).
It includes each unit's job, corner, counts, full deck and staged DUT hashes,
and worker-closure status. The replay matches the report to its receipt or
shard map and recounts CKIN crossings between FB edges in the generated
scoring window.

```bash
set -o pipefail
bench=sim/sg13cmos5l-divider-max-frequency
python3 -IB "$bench/testbench/replay_comparison_history.py" |
    cmp - "$bench/corners/frontends/comparison-history.csv"
```
