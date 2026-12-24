# XD0 structural candidates for issue #514

At 1136 MHz the nominal N=64 waveform in max-frequency RECORD-001 has 80 CK
edges per FB period, but only 32 ck1 edges. The downstream counts are ideal.
RECORD-003's registered `P.Q` one-shot repaired the low-frequency odd-code
failure. DR-017 sized XD0's toggle flop and DR-018 sized its swallow path.
Both experiments start from `netlist-snapshots/divider_chain_swallow_sized.spice`,
the committed post-DR-018 schematic netlist, and keep the one-shot.

Both candidates replace XD0's NAND3/inverter/NOR2 swallow path with one
static AOI31. It implements the same next-state equation
`DQ = !(Q | (MODIN & P & MODOUT))`. They also replace both rising-edge flops
in XD0. The `dynamic_tg` flop removes the keeper loops and the second clock
inverter from the transmission-gate master/slave. The `tspc` flop removes
the complementary clock path and samples through a precharge/evaluate stage.
These changes target the time from one input edge to valid toggle and modulus
state at the next. XD0's launch path (`XN2`, `XI2`) keeps DR-018's 1.25x
widths, and XD1 through XD5 and XFRT retain their committed circuits. All six
programming bits feed their original cells.

## Fleet campaign

`gen_frontend_dut.py` renders each candidate netlist into
`netlist-snapshots/divider_chain_<topology>.spice` from the DR-018 snapshot.
The comparator is the DR-018 snapshot itself. Requests, manifests, per-unit
deck hashes, reports and collected artifacts live under `frontends/<dut>/`
for `dut` in `committed`, `dynamic_tg` and `tspc`. Per-unit decks and the
staged pinned-PDK closure are re-rendered by the generator and are not
committed.

From the repository root, set `PINNED_PDK` to the pinned ihp-sg13cmos5l tree
with its ihp-sg13g2 sibling (the eleven staged files must match
`testbench/maxfreq/staged_pdk.sha256.csv`).

```bash
set -e
bench=sim/sg13cmos5l-divider-max-frequency
tb=$bench/testbench
for t in dynamic_tg tspc dynamic_tg_sized; do
    python3 -I "$tb/gen_frontend_dut.py" $t "$bench/netlist-snapshots/divider_chain_$t.spice"
done
for dut in committed dynamic_tg tspc dynamic_tg_sized; do
    case $dut in committed) snap=swallow_sized;; *) snap=$dut;; esac
    out=$tb/frontends/$dut
    python3 -I "$tb/gen_maxfreq_requests.py" --pinned-pdk "$PINNED_PDK" \
        --dut-snapshot "$bench/netlist-snapshots/divider_chain_$snap.spice" \
        --outdir "$out" \
        --max-units-per-job 36 --max-workers 8 --job-timeout-s 3000 detail
    diff <(cut -d, -f1,3 "$tb/maxfreq/staged_pdk.sha256.csv") \
         <(cut -d, -f1,3 "$out/staged_pdk.sha256.csv")
    klt sim "$out/detail.request.json" --backend batch --wait-for-capacity 600 \
        -o "$out/run-detail" --report-out "$out/detail.report.json"
    mkdir -p "$out/corners"
    python3 -I "$tb/collect_maxfreq.py" "$out/run-detail" "$out/detail.report.json" \
        --phase detail --manifestdir "$out" --outdircorners "$out/corners"
done
```

The `detail` phase screens 36 endpoint units per design: 640 and 1562 MHz,
both endpoint codes, nine corners. One shard runs them eight at a time on a
16-vCPU worker inside a caller-stated 3000 s bound, so the phase needs one
fleet launch. The shared fleet budget is often oversubscribed; a submit that
ends in `batch_no_capacity` writes no receipt, and the same `--submit-only`
submits the design again. A launched single shard is read back with
`--attach <job id>`. An earlier submit of the committed screen used twelve
three-unit shards, of which one launched; it was read back with
`--attach <shard map> --collect-partial`. The
results are in `records/RECORD-004-divider-xd0-structural-candidates.md`.

In each unit's `edges_*.json`, `vdd_div_draw_a` is the mean current delivered
by the divider supply, integrated over the ratio scoring window. Band-top
units also save both XFRT edge polarities and the internal master/slave
voltages. Read them with `sim/sg13cmos5l-divider-retiming-sizing/testbench/analyze_waves.py
<unit-dir>/waves.txt <vdd>`. Attribute settled transitions using the last CK
rise preceding the corresponding FB edge, as in retiming-sizing RECORD-003.
Inspect the internal waveforms for skipped transitions or a stopped output.

The `coarse` and `refine` phases render into the same directory as `detail`
and use the generator's default three-unit shards. Collect each with
`collect_maxfreq.py`, then run `collect_maxfreq.py --merge "$out"
--manifestdir "$out" --outdircorners "$out/corners"` to produce
`$out/brackets.json`. Pass that file with `--brackets` to the `refine` phase,
collect and merge again, then use the refined brackets with `firstfail` for
per-stage counts. Generate and score `alln` for the candidate carried
forward. That request covers N=64 through 127 at 1562 MHz across all nine
corners (576 units).

## Earlier local diagnostic

Before the candidates were re-derived from the DR-018 chain, one local
ngspice-47 `detail` unit per design (`n64_mos_tt_27c_3v3_f1562_detail`, 1562
MHz, N=64, 27 C, 3.3 V) ran against the DR-017 based netlists. The committed
chain counted 128 in both settled periods and both candidates counted 64 in
five. [`nominal-local.csv`](../../corners/frontends/nominal-local.csv) records
each run's staged DUT hash, and
[`nominal-local-xfrt.csv`](../../corners/frontends/nominal-local-xfrt.csv) holds
the XFRT crossing pairs. Those DUT bytes differ from the current snapshots in
the two retained launch-path gates, so the fleet campaign re-measures every
point.
