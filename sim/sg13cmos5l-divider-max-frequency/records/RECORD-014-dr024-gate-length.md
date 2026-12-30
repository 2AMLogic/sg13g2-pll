# RECORD-014: gate length recovers the DR-019 miss; DR-024 schematic evidence

**Screen.** The 32 variants in the [screen table](../corners/pex-dr019-lmin/screen/results.csv)
are edits of RECORD-012's raw extraction, run as RECORD-013's were: one unit each at N=127,
`mos_tt`, 27 °C, 2.97 V, 1562 MHz, with the extracted wiring parasitics unchanged. They are
leads, not circuits. [`screen_frontend735.py`](../testbench/screen_frontend735.py) renders them.
"Minimum length" is L = 0.45 um NFET, 0.40 um PFET.

| Variant | CKIN per scored FB period | Mean current (mA) |
|---|---|---:|
| `base` | 253, 253 | 1.608 |
| `lmin_xd0` (XD0 only) | 128 ×5 | 2.388 |
| `lmin_xd012` (XD0 to XD2, DR-024) | **127 ×5** | 2.347 |
| `lmin_all` | **127 ×5** | 2.297 |
| `keeper_m`, `keeper_ms` (no length change) | 253, 253 | 1.635, 1.654 |

No single XD0 sub-block at twice its width recovers the point at L = 0.5 um.

**Schematic evidence** for the DR-024 export
([snapshot](../netlist-snapshots/divider_chain_tspc_mstg_xd2_lmin.spice), equal block for block
to `design/sg13cmos5l/netlist/divider_chain.spice`), with RECORD-007's two nine-corner matrices:

| Matrix | Units | Exact (every scored FB period counts N) | Missed | Fleet jobs |
|---|---:|---:|---:|---:|
| `detail`: N=64 and 127 at 640 and 1562 MHz | 36 | 36 | 0 | 5 |
| `alln`: every N from 64 to 127 at 1562 MHz | 576 | 576 | 0 | 36 |

Endpoint mean `VDD_DIV` current is 0.797 mA at 640 MHz and 1.957 mA at 1562 MHz over 18
conditions each, against DR-019's 0.856 and 2.083 mA (RECORD-006's table).

Tables: [endpoints](../corners/pex-dr019-lmin/schematic/maxfreq-detail.csv),
[all codes](../corners/pex-dr019-lmin/schematic/maxfreq-alln.csv), with each request's deck
digests, shard map (fleet job IDs) and full report beside them.

## Provenance

Spot batch fleet, ngspice-47, runner klt 0.10.0, client klt 0.10.17.dev470+g5347285bf265.
PDK revisions: `ihp-sg13cmos5l` `f7bca32694fe3d58be0cc7d9df4b9f5db7161a14` and `ihp-sg13g2`
`5cccb161f7492697cfa52eb14dc03beb00bdca9e`;
[staged model hashes](../corners/pex-dr019-lmin/staged_pdk.sha256.csv). The corner matrices are
RECORD-007's: five MOS corners at 27 °C/3.3 V, tt at -40 and 125 °C, tt at 2.97 and 3.63 V.
