# RECORD-011: fast / slow PM with the DR-010 Amendment 1 charge pump on VCTRL (issue #330)

- **Slug**: `sg13cmos5l-loop-bandwidth-pm`
- **Issue**: #330 (Part of #16). Follows [RECORD-009](RECORD-009-issue203-fast-slow-bundle-pm-with-real-cp.md)
  and [RECORD-010](RECORD-010-issue330-fast-slow-anchor-offset-cause.md).
- **Append-only.** No earlier record, template, request, snapshot, report or
  corners file is edited. DR-007, DR-008 and spec row 6a are unchanged.

## Result

**Charge pump:** DR-010 **Amendment 1** (#671),
`../../sg13cmos5l-cp-icp-trim/netlist-snapshots/cp_otabuf_r2.spice`, SHA-256
`d251fd5edff40c3d21028598bed6bd806fba299b80d60f2767db7e8a63836d39`.
Operating points (Kd, Kv, N), loop filter (`loop_filter_resized.spice`), f_ref
4.5 MHz and band 00 are RECORD-009's. Row 6/6a: PM >= 45 deg and f_c < 450 kHz.

| Tuple | Interval | min PM (deg) | max f_c (Hz) | Row 6/6a |
|---|---|---|---|---|
| DR-008 `fast`, -40 C | own (0.3-0.9 V) | 43.769 @ 0.7 V | 361114 @ 0.5 V | **fail** |
| DR-008 `fast`, -40 C | full (0.3-2.9 V) | 43.490 @ 2.7 V | 361369 @ 2.1 V | **fail** |
| DR-008 `slow`, 125 C | own (0.3-0.9 V) | 54.088 @ 0.7 V | 448780 @ 0.3 V | pass |
| DR-008 `slow`, 125 C | full (0.3-2.9 V) | 53.724 @ 2.7 V | 449326 @ 2.1 V | pass |
| DR-007 `slow`, 125 C | own (0.9-1.5 V) | 51.131 @ 0.9 V | 369271 @ 1.5 V | pass |
| DR-007 `slow`, 125 C | full (0.3-2.9 V) | 50.711 @ 2.9 V | 369302 @ 2.3 V | pass |

**DR-008 `fast` fails row 6a with the amended pump** (PM below 45 deg at every
VCTRL point; its unloaded anchor, 44.345 deg, is already below the floor).
DR-008 `slow` and DR-007 `slow` pass. DR-008 `slow` f_c is within 0.2 % of the
450 kHz ceiling. These are pre-layout results on these two bundles only.

### Change from RECORD-009

Both columns use the same operating points, filter and model bytes.
**RECORD-009 = pre-Amendment-1 pump** (`../netlist-snapshots/cp_otabuf.spice`);
**here = Amendment 1 pump**.

| Tuple | Interval | min PM, pre-amendment | min PM, Amendment 1 | change (deg) | max f_c, pre-amendment (Hz) | max f_c, Amendment 1 (Hz) | change (Hz) |
|---|---|---|---|---|---|---|---|
| DR-008 `fast`, -40 C | own | 43.788 @ 0.7 V | 43.769 @ 0.7 V | -0.019 | 361169 @ 0.3 V | 361114 @ 0.5 V | -55 |
| DR-008 `fast`, -40 C | full | 43.648 @ 2.7 V | 43.490 @ 2.7 V | -0.158 | 361442 @ 2.1 V | 361369 @ 2.1 V | -73 |
| DR-008 `slow`, 125 C | own | 54.116 @ 0.7 V | 54.088 @ 0.7 V | -0.028 | 448860 @ 0.3 V | 448780 @ 0.3 V | -80 |
| DR-008 `slow`, 125 C | full | 53.916 @ 2.7 V | 53.724 @ 2.7 V | -0.192 | 449434 @ 2.1 V | 449326 @ 2.1 V | -108 |
| DR-007 `slow`, 125 C | own | 51.158 @ 0.9 V | 51.131 @ 0.9 V | -0.027 | 369349 @ 1.5 V | 369271 @ 1.5 V | -78 |
| DR-007 `slow`, 125 C | full | 50.880 @ 2.9 V | 50.711 @ 2.9 V | -0.169 | 369380 @ 2.3 V | 369302 @ 2.3 V | -78 |

The amendment lowers minimum PM by 0.02-0.03 deg on the own intervals and by
0.16-0.19 deg over the full sweep, and lowers maximum f_c by 55-108 Hz. The
largest increase in idle cp capacitance is at high VCTRL (at 2.7 V, `fast`,
16.72 to 20.60 fF).

## Controls

| Tuple | Broker anchor (deg) | Unloaded PM / f_c (Hz) | Bias-only PM / f_c (Hz) | unloaded - anchor | bias-only - unloaded (3 decimals) |
|---|---|---|---|---|---|
| DR-008 `fast` | 44.345 | 44.3446 / 362846 | 44.3448 / 362847 | 0.000 | 0.000 |
| DR-008 `slow` | 54.953 | 54.9531 / 451931 | 54.9533 / 451932 | 0.000 | 0.000 |
| DR-007 `slow` | 51.751 | 51.7514 / 371174 | 51.7515 / 371175 | 0.000 | +0.001 |

All are within the 0.001 deg bound. The one 0.001 deg difference (DR-007
`slow`) is the same one the archived run has, a rounding boundary.

## Input identity

Both reports list 18 `staged_model_inputs`. For each, the full staged
`sha256`, the `source_sha256` and the worker-side hash equal those in the
matching RECORD-009 report (`pm` against `sim.pm_ccp_bundles.batch.json`,
`cout` against `sim.cout_bundles.batch.json`): **no mismatch**. The PM deck's
`cap_cmomi.lib` include (`ea8e1e2b...`) and filter snapshot (`5c829308...`)
also match.

| Input | staged sha256 (= worker) | source_sha256 |
|---|---|---|
| `cornerMOShv.lib` | `40c4140415a2a2e92d2f42fd64e026d1c04d800708b7a5b663ef083206ddfd62` | `5a1f862dc304fdfe2fb9758b15d54809a688d83c3ce981dad2e8473b3e93481a` |
| `cornerRES.lib` | `bd2fdd7cf19ec817c23c1539c7ab013612e959b8b0698e0a482a7af5ca91d0f9` | `c6d749e72cfa2e06e4a14fac3f5662541bf6197b89265ecbedd632fd3503c425` |
| `psp103.osdi` | `dba873bcef3f1978b30d66a4dcb661f79c6f6386c29da8841712d84399e13f1a` | `dba873bcef3f1978b30d66a4dcb661f79c6f6386c29da8841712d84399e13f1a` |
| `psp103_nqs.osdi` | `ad99ea641e0b88b29125a786e77f3dcb3b206b5e116e23c2a265783658e69754` | `ad99ea641e0b88b29125a786e77f3dcb3b206b5e116e23c2a265783658e69754` |
| `mosvar.osdi` | `cded61b14fbe50f74453e995a00f4876664328fd477badf672e5b2405cae5973` | `cded61b14fbe50f74453e995a00f4876664328fd477badf672e5b2405cae5973` |
| `cap_cmomi.osdi` | `972ff31c1dd8658f7399f2ec9212d0220344c356a77570b5b3ee925155119a83` | `972ff31c1dd8658f7399f2ec9212d0220344c356a77570b5b3ee925155119a83` |
| `cap_cmomf.osdi` | `d44927b3dbcc9a0906125da35fbb9cb23d9abdf20f6dddda0394e81fb165ac18` | `d44927b3dbcc9a0906125da35fbb9cb23d9abdf20f6dddda0394e81fb165ac18` |
| `r3_cmc.osdi` | `746f86fd1b89c309cbec7b23e661a66ee80b2d897ea229bc8e3fcc3757a673c3` | `746f86fd1b89c309cbec7b23e661a66ee80b2d897ea229bc8e3fcc3757a673c3` |
| `sg13g2_moshv_mod.lib` | `bf75d51ba73ab6c40bdb76306c9df74f80229db42ee63e3f4cc30a1911645af2` | `58ce3084c253f2d3753c3b95386e8f4b81dcadfed4f4503dce56862a556c3328` |
| `sg13g2_svaricaphv_mod.lib` | `b6ae39c7334c75c222ecdee9d6b04c9be48657e91351429aebac47d1192a9abb` | `b6ae39c7334c75c222ecdee9d6b04c9be48657e91351429aebac47d1192a9abb` |
| `sg13g2_moshv_mismatch.lib` | `2e9612bdb8252c281f422511039dc9b3ea983892aec89f8ef3361592e68fed09` | `2e9612bdb8252c281f422511039dc9b3ea983892aec89f8ef3361592e68fed09` |
| `sg13g2_moshv_mod_mismatch.lib` | `97eba3d2d47596488e0e128f950dc30742d1da80cdeec1f7385a9e13cb460936` | `75c30f6975aad4cfe95af7c80fcea142ab0df6c9d7667c09120c7d0c9b814801` |
| `sg13g2_svaricaphv_mod_mismatch.lib` | `064e1c751508149f2674914c1791c418195c55fff7d82236d20c2c79f49030fe` | `064e1c751508149f2674914c1791c418195c55fff7d82236d20c2c79f49030fe` |
| `sg13g2_moshv_stat.lib` | `cd30f22637e41fdbbaba506ebe0f17746b8438027e4651a7a87b241a39d68903` | `cd30f22637e41fdbbaba506ebe0f17746b8438027e4651a7a87b241a39d68903` |
| `resistors_mod.lib` | `7c77da0c0419c8a332550da3f934f530262bd452734090db827b68ff88d09c43` | `7c77da0c0419c8a332550da3f934f530262bd452734090db827b68ff88d09c43` |
| `resistors_mod_mismatch.lib` | `ce5ea8559df174fbdad8192e45e5d65772ae3af90af61ba295419b2cb5154b29` | `ce5ea8559df174fbdad8192e45e5d65772ae3af90af61ba295419b2cb5154b29` |
| `resistors_stat.lib` | `9e34411ed09a569323adec8181e4bdd6832af279c9e05b181f00cb2e5d696db6` | `9e34411ed09a569323adec8181e4bdd6832af279c9e05b181f00cb2e5d696db6` |
| `sg13g2_moshv_parm.lib` | `eea5bbed39184cb1e2654ae29425a9ed6ee2f2341d6cb76c472591c75237bd35` | `eea5bbed39184cb1e2654ae29425a9ed6ee2f2341d6cb76c472591c75237bd35` |

**What differs from RECORD-009 besides the pump: the tools.**

| | RECORD-009 | this record |
|---|---|---|
| Engine | ngspice-46 | ngspice-47 |
| Client klt | 0.9.2.dev661+g1de5c0432aad | 0.10.15.dev615+ga14b44f11295 |
| Runner klt | see its report | 0.10.0 |

The unloaded controls reproduce RECORD-009's to 0.001 deg under the newer
tools, so no material engine effect shows on the loop without the pump. The
pump-loaded comparison was not separately repeated on ngspice-46.

- PDK install label (client, artifact broker): PDK ihp-sg13cmos5l revision
  f7bca32694fe3d58be0cc7d9df4b9f5db7161a14. As RECORD-009 and RECORD-010
  explain, the label does not identify the model bytes; the hashes above do.
  A cold-start two-tree install reads different resistor and MOS cards.

## Reproduce

From `../testbench/`:

    python3 gen_issue330_amended_requests.py
    klt sim pm_amended.request.json --backend batch --wait-for-capacity 600 \
        --report-out ../reports/issue330-amended/sim.pm_amended.batch.json -o ../reports/issue330-amended/pm
    klt sim cout_amended.request.json --backend batch --wait-for-capacity 600 \
        --report-out ../reports/issue330-amended/sim.cout_amended.batch.json -o ../reports/issue330-amended/cout
    python3 summarize_issue330_amended.py --check   # offline, from the committed reports

The generator writes absolute PDK paths under `$PDK_ROOT` (default
`/home/ubuntu/share/pdk`). Compare the report hashes with the table above
before comparing numbers.

## Receipts

| Request | Corners | Fleet job | Instance | State | Receipt |
|---|---|---|---|---|---|
| `pm_amended.request.json` | `fast`/-40 C, `slow`/125 C | `klt-sim-cd7f8bbf7a18` | `c7i.4xlarge` spot | done, exit 0, 2/2 pass | `../reports/issue330-amended/pm/batch-receipt.json` |
| `cout_amended.request.json` | `fast`/-40 C, `slow`/125 C | `klt-sim-c977a6171095` | `c7i.4xlarge` spot | done, exit 0, 2/2 pass | `../reports/issue330-amended/cout/batch-receipt.json` |

Each corner reports one `dc_homotopy_recovery` info diagnostic (DC operating
point recovered by dynamic gmin stepping). No local simulation was run.

## Method

- PM bench: RECORD-009's loops, with only the pump include changed and the
  `typ` tuple dropped. `dec 200 10 1e9` AC. PM = 180 deg + phase at |T| = 1.
  Own intervals: low 0.3-0.9 V, mid 0.9-1.5 V.
- Loading bench: idle pump (UP = DN = 0) alone on its own ammeter, at 11 uA
  (DR-008) and 3.75 uA (DR-007). C = Im(I)/omega at 400 kHz and 1 MHz,
  G = Re(I) at 1 MHz. The PM bench holds the pump's full small-signal
  admittance in the loop; C and G are reported for reference.
- Per-point data: [`../corners/issue330-amended.csv`](../corners/issue330-amended.csv).

## Per-point results (42 tuple-voltage combinations)

In the RECORD-009 column, C is for the pre-amendment pump.

### DR-008 `fast`, -40 C

| VCTRL (V) | own | cp C (fF, 400 kHz / 1 MHz) | cp G (nS) | RECORD-009 C (fF) | PM (deg) | f_c (Hz) | row 6/6a |
|---|---|---|---|---|---|---|---|
| 0.3 | yes | 11.954 / 11.954 | -0.574 | 11.407 | 43.845 | 361093 | fail |
| 0.5 | yes | 11.691 / 11.672 | -0.204 | 11.294 | 43.858 | 361114 | fail |
| 0.7 | yes | 13.756 / 13.772 | -1.451 | 13.326 | 43.769 | 360839 | fail |
| 0.9 | yes | 12.040 / 12.042 | -0.882 | 11.561 | 43.840 | 361086 | fail |
| 1.1 |  | 10.593 / 10.593 | -0.535 | 10.082 | 43.901 | 361296 | fail |
| 1.3 |  | 10.382 / 10.382 | -0.537 | 9.870 | 43.910 | 361327 | fail |
| 1.5 |  | 10.269 / 10.269 | -0.535 | 9.757 | 43.914 | 361343 | fail |
| 1.7 |  | 10.188 / 10.188 | -0.533 | 9.675 | 43.918 | 361355 | fail |
| 1.9 |  | 10.129 / 10.129 | -0.532 | 9.616 | 43.920 | 361364 | fail |
| 2.1 |  | 10.093 / 10.093 | -0.532 | 9.580 | 43.922 | 361369 | fail |
| 2.3 |  | 10.126 / 10.126 | -0.538 | 9.639 | 43.920 | 361365 | fail |
| 2.5 |  | 15.066 / 15.067 | -0.742 | 14.394 | 43.716 | 360642 | fail |
| 2.7 |  | 20.607 / 20.601 | 0.065 | 16.722 | 43.490 | 359824 | fail |
| 2.9 |  | 17.739 / 17.736 | -0.087 | 14.610 | 43.608 | 360236 | fail |

### DR-008 `slow`, 125 C

| VCTRL (V) | own | cp C (fF, 400 kHz / 1 MHz) | cp G (nS) | RECORD-009 C (fF) | PM (deg) | f_c (Hz) | row 6/6a |
|---|---|---|---|---|---|---|---|
| 0.3 | yes | 12.590 / 12.590 | -0.753 | 12.099 | 54.160 | 448780 | pass |
| 0.5 | yes | 13.036 / 12.865 | 0.339 | 12.711 | 54.140 | 448605 | pass |
| 0.7 | yes | 13.719 / 13.748 | -1.741 | 13.307 | 54.088 | 448526 | pass |
| 0.9 | yes | 12.976 / 12.985 | -1.367 | 12.551 | 54.135 | 448703 | pass |
| 1.1 |  | 11.446 / 11.448 | -0.863 | 10.992 | 54.231 | 449075 | pass |
| 1.3 |  | 10.787 / 10.787 | -0.706 | 10.320 | 54.272 | 449237 | pass |
| 1.5 |  | 10.613 / 10.613 | -0.698 | 10.144 | 54.283 | 449281 | pass |
| 1.7 |  | 10.518 / 10.518 | -0.695 | 10.049 | 54.289 | 449305 | pass |
| 1.9 |  | 10.459 / 10.459 | -0.696 | 9.990 | 54.293 | 449320 | pass |
| 2.1 |  | 10.436 / 10.436 | -0.699 | 9.970 | 54.294 | 449326 | pass |
| 2.3 |  | 10.583 / 10.583 | -0.718 | 10.255 | 54.285 | 449290 | pass |
| 2.5 |  | 14.918 / 14.920 | -0.913 | 14.345 | 54.016 | 448204 | pass |
| 2.7 |  | 19.675 / 19.677 | -0.602 | 16.562 | 53.724 | 446999 | pass |
| 2.9 |  | 19.618 / 19.144 | 3.254 | 16.206 | 53.744 | 446854 | pass |

### DR-007 `slow`, 125 C

| VCTRL (V) | own | cp C (fF, 400 kHz / 1 MHz) | cp G (nS) | RECORD-009 C (fF) | PM (deg) | f_c (Hz) | row 6/6a |
|---|---|---|---|---|---|---|---|
| 0.3 |  | 12.201 / 12.203 | -1.330 | 11.726 | 51.084 | 368959 | pass |
| 0.5 |  | 12.881 / 12.790 | -0.666 | 12.504 | 51.050 | 368811 | pass |
| 0.7 |  | 12.967 / 13.017 | -2.721 | 12.538 | 51.041 | 368843 | pass |
| 0.9 | yes | 11.319 / 11.324 | -1.450 | 10.857 | 51.131 | 369126 | pass |
| 1.1 | yes | 10.771 / 10.771 | -1.161 | 10.299 | 51.161 | 369222 | pass |
| 1.3 | yes | 10.614 / 10.614 | -1.214 | 10.143 | 51.170 | 369252 | pass |
| 1.5 | yes | 10.510 / 10.510 | -1.225 | 10.038 | 51.176 | 369271 | pass |
| 1.7 |  | 10.433 / 10.433 | -1.225 | 9.961 | 51.180 | 369285 | pass |
| 1.9 |  | 10.379 / 10.378 | -1.227 | 9.907 | 51.183 | 369295 | pass |
| 2.1 |  | 10.347 / 10.346 | -1.231 | 9.874 | 51.184 | 369301 | pass |
| 2.3 |  | 10.345 / 10.344 | -1.239 | 9.873 | 51.185 | 369302 | pass |
| 2.5 |  | 10.613 / 10.613 | -1.284 | 10.310 | 51.170 | 369254 | pass |
| 2.7 |  | 17.086 / 17.092 | -1.322 | 15.139 | 50.822 | 368071 | pass |
| 2.9 |  | 19.364 / 18.920 | 2.915 | 16.025 | 50.711 | 367550 | pass |

## Not covered

- The joint R1/C1/C2 scan, replacement-tree `typ` coverage and the new decision
  record (#334).
- Layout parasitics (PEX); supply, mismatch, the #139 lock-detector grid.
