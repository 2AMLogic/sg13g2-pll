# RECORD-012: DR-019 extracted divider endpoints

The DR-019 divider with disjoint Metal3 trunks sharing tracks divides exactly
at N=64, 1562 MHz, 27 °C and 3.3 V. **At N=127 and 2.97 V it divides by
253 in both complete scored FB periods.** Qualification under #735 remains open.
The [612-row unit ledger](../corners/pex-dr019/results.csv) lists every requested
condition. Its separate columns distinguish measured local endpoints and fleet
coverage. Zero batch units completed.

## Measurements

Each local run uses ngspice-47 through klt 0.10.15 (KLayout 0.30.14).
CKIN and CKIN_VCO share an ideal 1562 MHz source with 80 ps edges. FB and DIVOUT
are unloaded. A crossing is a rising edge at half of the unit's VDD.
The scoring and supply-current averaging window starts at `2N/f` and ends at
`7.5N/f`. An exact result requires N input edges in every one of five
complete FB periods. Power is the mean current drawn from VDD_DIV multiplied
by the DC supply voltage. The figures cover the divider domain alone.

| Routing | MOS | °C | VDD | N / word | Window (ns) | CKIN / FB rises in full trace | CKIN counts per scored FB period | Mean current (mA) | Mean power (mW) |
|---|---|---:|---:|---|---|---|---|---:|---:|
| One trunk per track | tt | 27 | 3.30 | 64 / 000000 | 81.946–307.298 | 544 / 0 | none, FB stopped | 3.28169 | 10.829577 |
| Shared tracks | tt | 27 | 3.30 | 64 / 000000 | 81.946–307.298 | 544 / 9 | 64, 64, 64, 64, 64 | 2.67453 | 8.825949 |
| Shared tracks | tt | 27 | 2.97 | 127 / 111111 | 162.612–609.795 | 1048 / 5 | 253, 253 | 1.60815 | 4.776206 |

The initial redraw used the layout generator at `f61c67c6`. It toggled
through DIVOUT, but the XFRT retiming master stayed below 0.341 V in the
scoring window. CLKB/CKBB route lengths were 846.44/695.46 µm. With
disjoint trunk spans sharing tracks those lengths fall to 131.24/159.06 µm
and total routed wire drops from 57,578.96 to 23,663.96 µm. The same N=64
deck then produced nine FB rising edges. The [initial trace and crossings](../corners/pex-dr019/initial/)
and [shared-track measurements](../corners/pex-dr019/compact/) retain the comparison.

At low supply each of the two N=127 periods had stage counts
`253 → 63 → 31 → 15 → 7 → 3 → 1` (CKIN through DIVOUT), with one FB
rising edge. The first departing stage is XD0. These measurements leave
the separate R-3 capture-edge decision open.

## Low-voltage controls

All three controls used the same models and the N=127, 2.97 V, 27 °C,
1562 MHz endpoint. The schematic used the current design export. Both
physical trials passed block DRC and LVS. Tightening routing alone in these
trials did not restore division at this endpoint.

| Trial | Source GDS SHA-256 | Staged DUT SHA-256 | CKIN counts per scored FB period | Mean current / power |
|---|---|---|---|---|
| [1 µm group spacing, weighted TSPC signals](../corners/pex-dr019/tight-row/) | `ea3e3d40eefff171dcdadfd65a831a701b3e8213cfbeef23d1e399c8d6ea7e40` | `b2d3bfd8bafcb8ca3a6e1a4c5650bd407d643f02f44da031ed44e090d41b69d1` | 253, 253 | 1.57254 mA / 4.670444 mW |
| [Paired n/p device rows, upper Metal4 risers](../corners/pex-dr019/paired-rows/) | `4a983429bcd674197408a3d93ce695a276455c93614a499113f865665f3e98eb` | `4ea568b48d26ff0a190f755c6e3e5f267acbcb02d86e4aa9631720198a7237a3` | 253, 253 | 1.52412 mA / 4.526636 mW |
| [DR-019 schematic control](../corners/pex-dr019/schematic/) | — | `38d700beef5fe89011d398b9cf34fd32a25e2c93d65fe20843bad01cd9e92d4c` | 127, 127, 127, 127, 127 | 1.84359 mA / 5.475462 mW |

The trial directories retain DRC, LVS, compressed GDS and klt unit
measurements for the two physical variants. To reproduce a trial, expand its
GDS, run `klt extract` with the same deck, pins and `--parasitics` as the
nominal run, then select its one unit with the generator's `--units` option.
Only the shared-track six-block record supplies the manifest's divider evidence.

## Physical and model inputs

| Routing | Source GDS SHA-256 | Raw extraction SHA-256 |
|---|---|---|
| Initial | `4bc135c9ed8c545d7864f1cc9f0e38eadab092963e2367906bf2bfeb3412315f` | `3d11b5a6804fab8accf00261cd6984021daf0c10627a061ff6b72ead7e6ddf96` |
| Shared tracks | `b3b06e8f0053de86fd7ad38f0d6524c1c02bf98564cef242df06509f78c895ca` | `c07fceff47c85e402336c1498d330f2a4913bb891b87392a2b53b48aecd0c6b5` |

The [nominal PEX record](../../sg13cmos5l-klt-pex-signoff/records/RECORD-017-dr019-divider-nominal-pex.md)
binds the shared-track GDS to the flattened schematic. The [initial inputs](../../sg13cmos5l-klt-pex-signoff/reports/refresh735/initial/)
retain the earlier extraction, GDS and nominal envelope. Both were extracted
with klt 0.8.0 and KLayout 0.30.12. The endpoint bench stages each raw DUT
verbatim, uses its declared pin order, ties `vsubs` to ground and maps the
initial conditions and probes to the extracted node names.

PDK revisions: `ihp-sg13cmos5l` `f7bca32694fe3d58be0cc7d9df4b9f5db7161a14`
and `ihp-sg13g2` `5cccb161f7492697cfa52eb14dc03beb00bdca9e`.
The [model manifest](../corners/pex-dr019/staged_pdk.sha256.csv) identifies
the eight model libraries and three generic OSDI objects. The local klt
reports retain the actual DUT and model digests read by each unit.

## Fleet submission and replay

The 36 `detail` and 576 `alln` decks use RECORD-007's nine-corner star.
The [detail shard map](../corners/pex-dr019/compact/detail-batch-shards.json) lists
the five attempted IDs `klt-sim-b1c098a4153e`, `klt-sim-6ff06738a7ec`,
`klt-sim-841f40edff8d`, `klt-sim-fa03460c6a0d` and `klt-sim-b3ae3ce1d995`.
S3 staging failed with [`batch_launch_credentials`](../corners/pex-dr019/compact/detail-submit-error.json)
because the submission profile was unavailable. All five have null launch
timestamps. The all-code request was rendered and has no launch ID.

To reproduce from the repository root, set `out` to a fresh directory and
`PDK_ROOT` to the cold-start trees' parent. The batch collector verifies each
job receipt and the worker's deck, DUT and model digests before scoring.

```sh
bench=sim/sg13cmos5l-divider-max-frequency
inputs="$bench/corners/pex-dr019"
raw=sim/sg13cmos5l-klt-pex-signoff/reports/refresh735/pll_divider_chain.pex.spice
for phase in detail alln; do
  python3 -I "$bench/testbench/gen_maxfreq_requests.py" "$phase" --pex \
    --pinned-pdk "$PDK_ROOT/ihp-sg13cmos5l" --expected-manifest "$inputs/staged_pdk.sha256.csv" \
    --dut-snapshot "$raw" --outdir "$out/requests" --timeout-s 3000 \
    --max-units-per-job 8 --job-timeout-s 3600 --max-workers 8
  cmp "$out/requests/$phase.decks.sha256.csv" "$inputs/$phase.decks.sha256.csv"
  klt sim "$out/requests/$phase.request.json" --backend batch --wait-for-capacity 600 \
    -o "$out/run-$phase" --report-out "$out/$phase.report.json"
  mkdir -p "$out/corners"
  python3 -IB "$bench/testbench/collect_maxfreq.py" "$out/run-$phase" "$out/$phase.report.json" \
    --phase "$phase" --manifestdir "$out/requests" --outdircorners "$out/corners" \
    --comparison-pdk "$inputs/staged_pdk.sha256.csv"
done
python3 -IB "$bench/testbench/replay_record_012.py" | cmp - "$inputs/results.csv"
```
