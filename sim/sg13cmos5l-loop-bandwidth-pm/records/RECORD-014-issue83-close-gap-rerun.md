# RECORD-014: broker comparison for the 3.75 µA band 00 mid-interval gap (#320)

This comparison uses the broker resistor cards. The cold-start rerun for
RECORD-003 and RECORD-004 remains open under #320.

The historical filter clears both limits at its one reachable corner. At a
4.5 MHz reference, the slow bundle gives **371.174 kHz and 51.751°**, against
a crossover ceiling of 450 kHz and a phase-margin floor of 45°. The rerun
reproduces the original verdict. RECORD-003 measured 359.2385 kHz and
49.973°. [Original RECORD-003](RECORD-003-issue83-close-band00-mid-fref4p5-pm-gap.md) · [Rerun CSV](../corners/results_resized_issue83_finetrim_rerun320.csv)

## Historical operating point

The DUT is the frozen `netlist-snapshots/loop_filter_resized.spice` at
`e54bd37`, SHA-256 `5c8293087b5867fbeec32552a57ce54aa4e5a1b3572e7da86cacc874f921843a`.
Both batch reports identify this snapshot in `environment.netlist_closure`.
The original slow bundle uses `res_wcs` at 125 °C, N=119 and
Kvco=168.3806 MHz/V. The 3.75 µA trim uses the historical measured UP current
of 3.750478 µA at 3.3 V supply and 1.65 V pump output.
[Original operating point](../corners/results_resized_issue83_finetrim.csv) · [Pump input](../../sg13cmos5l-cp-icp-trim/corners/results_issue83_finetrim.csv)

The deck drives the real resized R1/C1/C2 filter with an ideal
Icp/(2π) transconductor, integrates its output with gain 2π·Kvco and applies
1/N feedback. It uses the original AC sweep of 200 points/decade from 10 Hz
to 1 GHz. ngspice measures frequency and phase at the 0 dB crossing.
The original script interpolated log magnitude against log frequency.
RECORD-010's separate A/B experiment on the same broker models gives
371172.5 Hz and 51.751° for this point with the original reduction.
[Template](../testbench/tb_loop_ac_real_resized.sp.tmpl) · [A/B experiment](RECORD-010-issue330-fast-slow-anchor-offset-cause.md)

This measurement covers the chosen code only. The intermediate-code scan,
other operating points, charge-pump current remeasurement (#231), real pump
loading (#203) and closed-loop behavior lie outside this grid. The original
Linux host's PDK revisions remain unknown.

## Broker batch jobs shared with RECORD-015

| Request | Corner coverage | Job | Worker | Result |
|---|---|---|---|---|
| [Probe](../reports/sim.rerun320_probe.json) | slow, 125 °C | `klt-sim-6ccf414a19e7` | m6i.4xlarge | 1/1 completed |
| [Grid](../reports/sim.rerun320_bundles.batch.json) | fast, −40 °C · typ, 27 °C · slow, 125 °C | `klt-sim-8682d469bfe8` | c6i.8xlarge | 3/3 completed |

The probe finished at 20:07:19 UTC on 2026-11-11. The grid was submitted at
20:07:24 UTC. Both used client klt 0.9.2.dev661+g1de5c0432aad, runner
klt 0.9.0 and ngspice-46 on the x86-64 Spot batch fleet. Each corner
evaluated four independent loops on one deck. Each CSV takes a loop's
measurements only from its assigned resistor section and temperature.
The requests had no measurement limits. The CSV applies the historical
criteria `fc < fref/10` and `PM >= 45°`. All four published frequency and
phase-margin pairs also match RECORD-012's independent unloaded controls at
the original filter geometry (810/40/10 µm). [Control rows](../corners/issue334-confirm.csv)

## PDK and model identity

The submission host, `loom-worker`, had a broker install stamped PDK ihp-sg13cmos5l revision
`f7bca32694fe3d58be0cc7d9df4b9f5db7161a14`. The installed sibling
was reported as ihp-sg13g2 revision `5cccb161f7492697cfa52eb14dc03beb00bdca9e`
(v0.3.0). The request staged the broker copies under the CMOS5L path.
The capacitor card matches the CMOS5L subtree and all four resistor-library
source hashes match the SG13G2 subtree of **the same unified upstream commit
`f7bca326`**. The cold-start pair resolves the resistor models into its
v0.3.0 sibling and yields different bytes.

| Input | Broker source SHA-256 prefix | Cold-start source SHA-256 prefix |
|---|---|---|
| `cap_cmomi.lib` | `ea8e1e2b2efc` | `ea8e1e2b2efc` |
| `cornerRES.lib` | `c6d749e72cfa` | `2c1850210414` |
| `resistors_mod.lib` | `7c77da0c0419` | `c2329110bcb6` |

Both reports carry the full source and staged digests for the four resistor
libraries and three compiled OSDI objects. All seven staged hashes match the
worker's `model_inputs`. The capacitor library enters separately through the
deck include and appears in `netlist_closure`. The reports identify the
compiled binaries by hash and give no worker PDK checkout revision. The two
records apply to these broker model bytes. [Upstream resistor cards](https://github.com/IHP-GmbH/IHP-Open-PDK/tree/f7bca32694fe3d58be0cc7d9df4b9f5db7161a14/ihp-sg13g2/libs.tech/ngspice/models) · [Cold-start pins](../../README.md#cold-start) · [Comparison on the same bench](RECORD-009-issue203-fast-slow-bundle-pm-with-real-cp.md)

## Broker comparison replay

From the repository root, verify both CSVs offline from the committed grid:

```sh
tb=sim/sg13cmos5l-loop-bandwidth-pm/testbench
python3 "$tb/summarize_rerun320.py" --check
```

To repeat the batch measurement, use a scratch checkout and set `PDK_ROOT`
to the parent of the matching broker installation. The original request
paths use `/home/ubuntu/share/pdk`. The generator checks the model hashes
with `--verify-models`. The archived deck retains its pre-publication number
in a comment so its hash matches both reports.

```sh
set -e
cd sim/sg13cmos5l-loop-bandwidth-pm/testbench
python3 gen_rerun320_requests.py --verify-models
out=$(mktemp -d)
klt sim rerun320_probe.request.json --backend batch --wait-for-capacity 600 \
    -o "$out/probe" --report-out "$out/probe.json"
klt sim rerun320_bundles.request.json --backend batch --wait-for-capacity 600 \
    -o "$out/grid" --report-out "$out/grid.json"
python3 summarize_rerun320.py --report "$out/grid.json" --check
```

## Pinned replacement campaign

Use the [two-tree cold start](../../README.md#cold-start) and compile the
CMOS5L OSDI objects there. Set `PDK_ROOT` to the parent of the two trees.
The generator checks the four SG13G2 resistor cards and the CMOS5L MOM card
against the [#319 library hashes](../corners/staged_pdk_rerun319.sha256.csv).
It records the three locally compiled OSDI hashes alongside them. The probe
check verifies those eight inputs before grid submission. The reducer checks
the source and staged hashes by name across both jobs and checks the staged
hashes against each worker. The new CSVs use the suffix `_rerun320_pinned.csv`.

```sh
set -e
cd sim/sg13cmos5l-loop-bandwidth-pm/testbench
python3 gen_rerun320_requests.py --pinned
out=$(mktemp -d)
klt sim rerun320_pinned_probe.request.json --backend batch --wait-for-capacity 600 \
    -o "$out/probe" --report-out "$out/probe.json"
python3 summarize_rerun320.py --pinned --probe "$out/probe.json"
klt sim rerun320_pinned_bundles.request.json --backend batch --wait-for-capacity 600 \
    -o "$out/grid" --report-out "$out/grid.json"
python3 summarize_rerun320.py --pinned --probe "$out/probe.json" --report "$out/grid.json"
```
