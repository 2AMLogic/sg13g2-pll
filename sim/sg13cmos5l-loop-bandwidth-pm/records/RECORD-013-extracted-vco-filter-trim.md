# RECORD-013: current filter and modeled DR-020 on the extracted-VCO grid

**SG13CMOS5L, issue #763, 2026-12-29.** Select one trim code for a whole
(band, VCTRL interval, reference frequency) tuple. With independent
capacitor perturbations, the current filter meets draft rows 6/6a on two
tuples and the modeled retune on three. Every passing tuple occupies at
most seven of the 45 corners. [DR-022](../../../spec/decision-records/DR-022-extracted-vco-filter-trim.md)

| Geometry | Capacitor spread | Pass / 51 reachable | Fail / 51 | Pass / 27 reachable at every corner | Unreachable / 136 | Untested reachable tuples |
|---|---|---:|---:|---:|---:|---:|
| Current extracted filter | Zero | 8 | 43 | 0 | 85 | 0 |
| Current extracted filter | ±20.6% proxy | 2 | 49 | 0 | 85 | 0 |
| Modeled DR-020, fixed wiring | Zero | 11 | 40 | 2 | 85 | 0 |
| Modeled DR-020, fixed wiring | ±20.6% proxy | 3 | 48 | 0 | 85 | 0 |

## Inputs and jobs

The pinned source is `2AMLogic/sg13cmos5l-pll` at
`3f8d303e0e2fbbf1dc9980290f5a5927b717c749`. Its sub-block pin is
`ed38c2847a5e5288d55516b733421a5e5ed4a6c4` in this repository. The
schematic filter, pump and two GDS hashes below also match this repository
at `c57f5b93`. The layout record is `20261225-163316-cc8284e2`.
[Source measurements and receipts](https://github.com/2AMLogic/sg13cmos5l-pll/tree/3f8d303e0e2fbbf1dc9980290f5a5927b717c749/sim/sg13cmos5l-loop-cap-spread)

| Input | SHA-256 | Use |
|---|---|---|
| `pll_loop_filter.gds` | `8a3c9e3ee57f2b414133b9a4b0ff7a0cf3a8be889940cfaa3780587565debce3` | Current filter layout |
| `loop_filter.spice` | `0a3f551bffdbc76388011d873b85f159ad066489b09970600495e255edd6724d` | Schematic geometry reference |
| `pex/out/pll_loop_filter_pex.spice` | `d988828bbb292f27207ed3d11aa322c4dc8e51da57dcb3939b06938a6e3352bc` | Baseline devices and wiring |
| `pll_vco.gds` | `72577aed7432919c03b374bedae6c1b6e1a1a5ca90ced00cbec7244d2395dd30` | Routed VCO |
| `layout-20261225-klt06e558f0.spice` | `628efcea15aeec36a95a39fad912dacda914e91f4c1def3f2163666b129c120e` | Full VCO extraction, source arm `asis`, klt 0.10.14 |
| `cp.spice` | `f2f1e8887861508d3aea27f2830a7bc86dc708ee0d63b8d0e5161fd8d5e45a75` | Schematic DR-010 Amendment 1 pump, both currents and idle output admittance |

PDK ihp-sg13cmos5l revision `f7bca32694fe3d58be0cc7d9df4b9f5db7161a14`
is the source fleet install stamp. The source records describe the artifact
install and staged model bytes. Simulations used ngspice-47 with fleet
runner klt 0.10.0. The filter extraction used klt
`0.10.15.dev615+ga14b44f11295`. Its ngspice deck grounds the substrate
through its port and drops the global declaration. The same-GDS LVS matched
3 devices and 4 nets against the layout reference and compared resistor
parameters. The PEX itself used no schematic reference. [Filter LVS](../../../layout/sg13cmos5l-pll/reports/20261225-163316-cc8284e2/lvs.loop_filter.json)

| Source job | Evidence used |
|---|---|
| `klt-sim-7ed4d37ee252` | Filter two-port, C1/C2 AC, whole-filter AC controls, pump DC current and idle admittance |
| `klt-sim-116f732d289c`, `klt-sim-f1c09e6ceade` | Full-extraction VCO sweep and crossed-resistor points from the VCO range bench |
| `klt-sim-3a98c1fde104` | Remaining extracted VCO samples. All 48 repeated samples match exactly |
| `klt-sim-3ea6a0d80b39` | Independent pre-layout check at both device geometries, four unloaded operating points each, from [RECORD-012](RECORD-012-issue334-joint-r1-c1-c2-retune.md) |

This comparison reuses those measurements. A separate nine-unit candidate
passive AC request was attempted with the sibling client's
`klt sim request.json --backend batch --require-pdk-match --wait-for-capacity 600`.
It used the nine `lf_*` decks from the source grid with R1 length 770 µm and
C1 length 48 µm in both the two-port and whole-filter device cards.
`klt-sim-cfbdeb3f1c1f` stopped before upload for lack of the AWS CLI.
With the CLI installed, `klt-sim-83cc1674cd90` stopped at upload because
the submit profile was unavailable. Neither ID produced simulation data.

## Model and coverage

The bench evaluates the source's continuous-time loop
`T(f) = Icp × Kvco × Z(f) / (j2πfN)`. It composes the measured resistor
two-port, two device admittances, extracted wiring RC and idle pump
admittance. It interpolates each complex table on log frequency and bisects
the unity-gain crossing. It evaluates up and down currents separately at
the VCTRL interval midpoint. The PM and crossover limiters can differ.

- **Current filter.** R1 is 0.6 × 810 µm, C1 is 40 × 40 µm and C2 is
  10 × 10 µm. The source's composed impedance agrees with full-filter
  ngspice AC within 0.04276% across all nine resistor/temperature combinations,
  nominal and with C1/C2 factors of 0.8/1.2.
- **DR-020 model.** Set R1 to 0.6 × 770 µm and C1 to 40 × 48 µm. At fixed
  width the model scales R1 conductance by 810/770 and its susceptance by
  770/810. This approximates contact/end effects. Scale the measured C1
  admittance by the geometry-specific `cap_cmomi` main-capacitance ratio
  2.049745/1.691196 = 1.212009 (finger quantization and double feed included).
  C2 and the baseline wiring R and C are held fixed. There is no candidate
  GDS or PEX. [Candidate capacitance calculation](../../sg13cmos5l-lock-detector-window/testbench/cmomi_nominal.py)
- **Independent geometry control.** Remove the wiring and pump admittance
  and use RECORD-012's own Icp, Kvco and N for its unloaded points. Across
  both geometries the worst PM difference is 0.0010° and the worst relative
  crossover difference is 0.0039%. This checks the device approximation
  at those points. Candidate routing remains unknown.
- **PVT and tuning.** 3.3 V, MOS tt/ff/ss/fs/sf × resistor typ/bcs/wcs
  × −40/27/125 °C, bands 00/11. Each extracted VCO curve has five measured
  VCTRL samples. Use secant Kvco on 0.3–0.9 (low), 0.9–1.5 (mid),
  1.5–2.1 (upper) and 2.1–2.7 V (top). The 17 reference frequencies in
  MHz are 1.5, 1.8, 2.15, 2.5, 3.0, 3.6, 4.5, 5.5, 6.5, 7.5, 9, 11, 13,
  16, 19, 22 and 24.4. Trim magnitudes in µA are 2.5, 3.75, 5, 10, 11,
  20, 40 and 80.
- **Divider selection.** Intersect the integers 64–127 with
  `ceil(f_lo/f_ref)…floor(f_hi/f_ref)` at each corner. Choose the member
  nearest the measured frequency midpoint (ties to even before clamping).
  An empty intersection is unreachable. Of 6,120 tuple/corner pairs, 1,711
  are reachable and evaluated for every trim and both geometries. All 450
  VCO samples exist. No pairs are unmeasured.
- **Spread.** Scale the C1, C2 and wiring capacitances independently by
  `1 ± 14/68` (±20.5882%) at all eight box corners, plus nominal. The source
  derives 14/68 from the 54/68/82 aF/µm² vertical inter-metal area capacitance
  in the SG13CMOS5L process specification, Rev. 0.2 §3.7. The lateral fingers
  dominate `cap_cmomi`; the PDK provides no measured MoM process spread.
  This is a sensitivity calculation. The selected passing codes also undergo
  a five-level-per-axis check at every reachable corner and both pump states.
  [Source and proxy derivation](https://github.com/2AMLogic/sg13cmos5l-pll/blob/3f8d303e0e2fbbf1dc9980290f5a5927b717c749/sim/sg13cmos5l-loop-cap-spread/records/20261229-004034-0de45fd.md)
- **Trim rule.** For each tuple and spread case, take the minimum PM and
  maximum crossover of each code across all its reachable corners. A code
  passes if min PM ≥45° and max crossover < `f_ref/10`. Among passing
  codes, or among all eight if none pass, maximize the smaller fractional
  margin `min(PM/45 − 1, 1 − fc/ceiling)`. An exact tie uses the lower
  current. All verdicts use the unrounded extrema.

## Results by operating point

Each filter column gives **trim in µA / minimum PM in degrees / maximum
crossover in kHz** over the spread proxy. Bold entries meet both limits.
Every other entry shows the best failing code. The ceiling column is in kHz.
The [tuple table](../corners/issue763/tuples.csv) gives the zero-spread
choice as well and identifies each limiting MOS/resistor/temperature/N,
pump state and C1/C2/wiring factors.

| Band | Interval | Reference (MHz) | Corners / 45 | Ceiling | Current extracted | DR-020 model |
|---|---|---:|---:|---:|---|---|
| 00 | low | 1.5 | 14 | 150 | 10 / 29.266 / 226.0 | 10 / 30.707 / 214.3 |
| 00 | low | 1.8 | 37 | 180 | 11 / 24.372 / 265.0 | 11 / 25.589 / 251.9 |
| 00 | low | 2.15 | 45 | 215 | 11 / 23.382 / 301.2 | 11 / 24.548 / 287.0 |
| 00 | low | 2.5 | 45 | 250 | 11 / 25.079 / 337.3 | 11 / 26.329 / 322.1 |
| 00 | low | 3 | 45 | 300 | 11 / 27.202 / 387.1 | 11 / 28.553 / 370.6 |
| 00 | low | 3.6 | 16 | 360 | 11 / 29.572 / 382.0 | 11 / 31.035 / 364.7 |
| 00 | mid | 1.8 | 29 | 180 | 3.75 / 29.996 / 201.3 | 5 / 35.569 / 231.2 |
| 00 | mid | 2.15 | 45 | 215 | 5 / 31.079 / 276.2 | 5 / 32.611 / 262.6 |
| 00 | mid | 2.5 | 45 | 250 | 5 / 33.186 / 307.5 | 5 / 34.815 / 292.9 |
| 00 | mid | 3 | 45 | 300 | 5 / 35.763 / 353.9 | 5 / 37.505 / 338.0 |
| 00 | mid | 3.6 | 45 | 360 | 5 / 38.388 / 393.2 | 5 / 40.243 / 376.3 |
| 00 | mid | 4.5 | 12 | 450 | 5 / 40.674 / 382.1 | 5 / 42.623 / 363.6 |
| 00 | upper | 2.15 | 27 | 215 | 5 / 34.521 / 257.7 | 5 / 36.205 / 244.7 |
| 00 | upper | 2.5 | 45 | 250 | 5 / 31.207 / 285.9 | 5 / 32.745 / 272.0 |
| 00 | upper | 3 | 45 | 300 | 5 / 33.714 / 326.9 | 5 / 35.365 / 311.8 |
| 00 | upper | 3.6 | 45 | 360 | 5 / 36.386 / 375.9 | 5 / 38.156 / 359.4 |
| 00 | upper | 4.5 | 39 | 450 | 5 / 39.525 / 426.1 | 5 / 41.425 / 408.4 |
| 00 | upper | 5.5 | 5 | 550 | 5 / 42.992 / 403.0 | **5 / 45.030 / 383.8** |
| 00 | top | 2.15 | 1 | 215 | 5 / 36.308 / 198.5 | 5 / 38.063 / 187.8 |
| 00 | top | 2.5 | 23 | 250 | 5 / 27.798 / 250.7 | 5 / 29.174 / 238.0 |
| 00 | top | 3 | 45 | 300 | 5 / 28.824 / 282.9 | 5 / 30.248 / 269.1 |
| 00 | top | 3.6 | 45 | 360 | 5 / 31.151 / 323.9 | 5 / 32.686 / 308.8 |
| 00 | top | 4.5 | 45 | 450 | 5 / 34.301 / 385.2 | 5 / 35.978 / 368.4 |
| 00 | top | 5.5 | 24 | 550 | 5 / 37.128 / 398.7 | 5 / 38.930 / 380.6 |
| 11 | low | 1.5 | 14 | 150 | 3.75 / 24.741 / 181.9 | 5 / 29.588 / 207.8 |
| 11 | low | 1.8 | 37 | 180 | 5 / 21.356 / 233.1 | 5 / 22.426 / 221.1 |
| 11 | low | 2.15 | 45 | 215 | 5 / 20.383 / 264.0 | 5 / 21.402 / 251.0 |
| 11 | low | 2.5 | 45 | 250 | 5 / 21.880 / 292.8 | 5 / 22.973 / 278.9 |
| 11 | low | 3 | 45 | 300 | 5 / 23.762 / 335.6 | 5 / 24.947 / 320.5 |
| 11 | low | 3.6 | 25 | 360 | 5 / 25.875 / 335.8 | 5 / 27.163 / 319.8 |
| 11 | mid | 1.8 | 17 | 180 | 2.5 / 34.995 / 292.5 | 2.5 / 36.700 / 278.4 |
| 11 | mid | 2.15 | 45 | 215 | 2.5 / 30.663 / 292.5 | 2.5 / 32.175 / 278.4 |
| 11 | mid | 2.5 | 45 | 250 | 2.5 / 32.111 / 325.2 | 2.5 / 33.691 / 310.1 |
| 11 | mid | 3 | 45 | 300 | 2.5 / 34.662 / 372.8 | 2.5 / 36.356 / 356.4 |
| 11 | mid | 3.6 | 45 | 360 | 2.5 / 37.281 / 433.7 | 2.5 / 39.090 / 415.8 |
| 11 | mid | 4.5 | 45 | 450 | 2.5 / 40.341 / 498.9 | 2.5 / 42.276 / 479.6 |
| 11 | mid | 5.5 | 16 | 550 | 2.5 / 41.531 / 473.4 | 2.5 / 43.516 / 453.4 |
| 11 | upper | 2.5 | 7 | 250 | 2.5 / 34.154 / 268.8 | 2.5 / 35.820 / 255.5 |
| 11 | upper | 3 | 41 | 300 | 2.5 / 30.173 / 296.9 | 3.75 / 37.517 / 386.9 |
| 11 | upper | 3.6 | 45 | 360 | 3.75 / 37.842 / 450.2 | 3.75 / 39.675 / 431.9 |
| 11 | upper | 4.5 | 45 | 450 | 3.75 / 41.058 / 540.0 | 3.75 / 43.022 / 519.8 |
| 11 | upper | 5.5 | 45 | 550 | 2.5 / 38.109 / 455.5 | 2.5 / 39.952 / 437.1 |
| 11 | upper | 6.5 | 38 | 650 | 3.75 / 45.405 / 716.1 | 3.75 / 47.531 / 692.6 |
| 11 | upper | 7.5 | 7 | 750 | **3.75 / 48.522 / 654.3** | **3.75 / 50.752 / 630.4** |
| 11 | top | 3 | 1 | 300 | 5 / 41.459 / 252.5 | 5 / 43.427 / 239.8 |
| 11 | top | 3.6 | 29 | 360 | 5 / 30.641 / 360.8 | 5 / 32.152 / 344.7 |
| 11 | top | 4.5 | 45 | 450 | 5 / 33.638 / 422.7 | 5 / 35.285 / 405.0 |
| 11 | top | 5.5 | 45 | 550 | 5 / 36.569 / 495.2 | 5 / 38.346 / 475.9 |
| 11 | top | 6.5 | 45 | 650 | 5 / 39.029 / 573.2 | 5 / 40.908 / 552.4 |
| 11 | top | 7.5 | 34 | 750 | 5 / 42.299 / 644.3 | 5 / 44.311 / 622.0 |
| 11 | top | 9 | 3 | 900 | **5 / 46.745 / 592.4** | **5 / 48.915 / 569.8** |

Every grid tuple absent from this table is unreachable at all 45 corners.
This includes all references ≥11 MHz. The [reachability table](../corners/issue763/reachability.csv.gz)
lists each of the 6,120 pairs with the measured endpoints and selected N
where reachable. The [corner extrema](../corners/issue763/corners.csv.gz)
give the evidence for each code, including failures, in 54,752 rows
(1,711 × 8 codes × 2 geometries × 2 spread cases). The five-level interior
check found the same limiting envelope for each of the five passing
geometry/tuple entries. [Passing trims and limiting conditions](../../../spec/decision-records/DR-022-extracted-vco-filter-trim.md)

## Reconciliation with the earlier studies

The replay checks N, nominal extrema and spread extrema for all 13,688
baseline corner/trim rows against the extracted-VCO study at its published
precision (0.001° PM and 0.1 kHz crossover). This gives the reported 2/51
passing over spread and 43/51 failing at zero spread. Baseline band 11 upper
at 7.5 MHz and top at 9 MHz exist at 7 and 3 corners respectively, all at
N = 64. The candidate gains band 00 upper at 5.5 MHz on five corners, also
all at N = 64.

The schematic-VCO study reported 27/45 reachable tuples passing over spread.
It used the same extracted filter and schematic pump. Extraction lowers the
VCO secant gains to 0.33–0.40 of their schematic values, depending on interval.
The earlier study used only the 12 reference frequencies starting at 3.6 MHz
and discarded a point whenever its rounded midpoint N was outside 64–127.
The extracted study added five low references and accepts an in-range N
anywhere inside the measured interval. The studies share six tuple names
and zero reachable corners at those same names. The earlier N rule would
drop all ten corners of the two baseline passes. [Extracted-VCO comparison](https://github.com/2AMLogic/sg13cmos5l-pll/blob/3f8d303e0e2fbbf1dc9980290f5a5927b717c749/sim/sg13cmos5l-loop-cap-spread/records/20261229-085824-c34f860.md)

At DR-008 (band 00 low, 4.5 MHz, 11 µA) the schematic-VCO study reported
43.8° and 546 kHz at zero spread, against 45° and 450 kHz. The highest
extracted frequency in this interval across all corners is 254.901 MHz.
Even N = 64 requires 288 MHz, so this tuple has no extracted PM or crossover
for either filter. At DR-007 (band 00 mid, 4.5 MHz, 3.75 µA), 12 corners are
reachable. Over spread the fixed code gives 36.527° / 312.765 kHz on the
current filter and 38.304° / 296.563 kHz on modeled DR-020. Each misses PM.

## Interpretation and gaps

The modeled retune gains 0.030° of PM headroom at its one additional passing
tuple. Its only zero-spread passes with all 45 corners reachable are band 11
upper at 5.5 MHz and band 11 top at 6.5 MHz. Both lose margin over the proxy.
R-6 and spec-wide filter/trim selection remain open.

The result is conditional on first-order extraction. VCO devices extrapolate
the HV model below its stated length range. The full-extraction arm includes
the decap finger routing as extracted; its series resistance is uncertain.
Filter wiring capacitance can overlap the capacitor model's own substrate
contribution. Candidate wiring after a redraw, sampled-loop and closed-loop
dynamics, divider timing, intra-interval VCO slope variation, bands 01/10,
3.0/3.6 V and mismatch are untested. The source's schematic-VCO transient
check does not validate these extracted-VCO points. DR-020's separate
RECORD-002 tuples request remains a precondition for changing the schematic.

## Reproduce

From this repository root, fetch the sibling commit and run the stdlib
reduction. The wrapper reads the pinned Git objects, independent of the
sibling's working tree. The committed control tables and capacitor model
come from this repository.

```bash
set -euo pipefail
work=$(mktemp -d)
git init -q "$work/source"
git -C "$work/source" fetch --depth=1 https://github.com/2AMLogic/sg13cmos5l-pll.git \
    3f8d303e0e2fbbf1dc9980290f5a5927b717c749
bench=sim/sg13cmos5l-loop-bandwidth-pm
out="$work/results"
"$bench/testbench/run_issue763.sh" "$work/source" "$out"
cmp "$bench/corners/issue763/tuples.csv" "$out/tuples.csv"
for table in reachability corners; do
    diff <(gzip -dc "$bench/corners/issue763/$table.csv.gz") <(gzip -dc "$out/$table.csv.gz")
done
```

To rerun the source SPICE batches, the pinned
sibling records provide the requests, generation commands and PDK staging.
Their grid submit command uses `klt sim _build/request.json --backend batch
--require-pdk-match --wait-for-capacity 600`; the VCO fill uses
`klt sim --batch-set <workdir>/vco_asis.request.json --wait-for-capacity 600`.
The source documents its VCO staged-model comparison using report hashes and
the 48 repeated samples. [Source filter/pump bench](https://github.com/2AMLogic/sg13cmos5l-pll/blob/3f8d303e0e2fbbf1dc9980290f5a5927b717c749/sim/sg13cmos5l-loop-cap-spread/testbench/gen_decks.py)
[Source VCO fill](https://github.com/2AMLogic/sg13cmos5l-pll/blob/3f8d303e0e2fbbf1dc9980290f5a5927b717c749/sim/sg13cmos5l-loop-cap-spread/testbench/gen_vco.py)
