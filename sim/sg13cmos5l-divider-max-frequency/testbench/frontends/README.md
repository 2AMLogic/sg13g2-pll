# XD0 structural candidates for issue #514

At 1136 MHz the nominal N=64 waveform in max-frequency RECORD-001 has 80 CK
edges per FB period, but only 32 ck1 edges. The downstream counts are ideal.
RECORD-003's registered `P.Q` one-shot repaired the low-frequency odd-code
failure. DR-017 subsequently sized XD0's toggle flop. Both experiments start
from `netlist-snapshots/divider_chain_sized.spice`, the post-DR-017 schematic
netlist, and keep the one-shot.

Both candidates replace XD0's NAND3/inverter/NOR2 swallow path with one
static AOI31. It implements the same next-state equation
`DQ = !(Q | (MODIN & P & MODOUT))`. They also replace both rising-edge flops
in XD0. The `dynamic_tg` flop removes the keeper loops and the second clock
inverter from the transmission-gate master/slave. The `tspc` flop removes
the complementary clock path and samples through a precharge/evaluate stage.
These changes target the time from one input edge to valid toggle and modulus
state at the next. XD1 through XD5 and XFRT retain their committed circuits.
All six programming bits feed their original cells.

## Nominal diagnostic

One local ngspice-47 diagnostic per design used the `detail` unit
`n64_mos_tt_27c_3v3_f1562_detail` (1562 MHz, N=64, 27 °C, 3.3 V).
At this point the committed chain lost edges in XD0. Both candidates restored
the CK/ck1 ratio to 2 and had the ideal downstream counts. The current includes
the entire divider at the specified input frequency. The committed chain's
output switched at half the intended rate.

| DUT | CK edges per settled FB period | Scored periods | DIVOUT rise / fall capture | Mean VDD_DIV current |
| --- | ---: | ---: | --- | ---: |
| Committed sized chain | 128 | 2 | k+1 / k+1 | 2.389 mA |
| Dynamic transmission gate + AOI31 | 64 | 5 | k+1 / k+1 | 2.617 mA |
| TSPC + AOI31 | 64 | 5 | k+1 / k+1 | 2.727 mA |

The score and current use the bench's 81.946–307.298 ns settled window.
The 50% crossing pairs in that window are in
[`nominal-local-xfrt.csv`](../../corners/frontends/nominal-local-xfrt.csv).
[`nominal-local.csv`](../../corners/frontends/nominal-local.csv) identifies
the exact deck and staged DUT bytes for each run. All 11 staged PDK files
matched the RECORD-001 manifest. The nine-corner bounds and all-code results
are pending fleet measurements.

## Run on the fleet

From the repository root, set `PINNED_PDK` to the pinned ihp-sg13cmos5l tree
with its ihp-sg13g2 sibling and `WORK` to a fresh absolute output directory.

```bash
set -e
bench=sim/sg13cmos5l-divider-max-frequency
tb=$bench/testbench
mkdir -p "$WORK"
for name in dynamic_tg tspc; do
    python3 -I "$tb/gen_frontend_dut.py" "$name" "$WORK/$name.spice"
done
cp "$bench/netlist-snapshots/divider_chain_sized.spice" "$WORK/committed.spice"

name=tspc  # repeat for dynamic_tg and the matched committed control
phase=detail
out=$WORK/$name
python3 -I "$tb/gen_maxfreq_requests.py" --pinned-pdk "$PINNED_PDK" \
    --dut-snapshot "$WORK/$name.spice" --outdir "$out" "$phase"
diff <(cut -d, -f1,3 "$tb/maxfreq/staged_pdk.sha256.csv") \
     <(cut -d, -f1,3 "$out/staged_pdk.sha256.csv")
klt sim "$out/$phase.request.json" --backend batch --wait-for-capacity 600 \
    -o "$out/run-$phase" --report-out "$out/$phase.report.json"
mkdir -p "$out/corners"
python3 -I "$tb/collect_maxfreq.py" "$out/run-$phase" "$out/$phase.report.json" \
    --phase "$phase" --manifestdir "$out" --outdircorners "$out/corners"
```

The `detail` phase screens 36 endpoint units per design. In each unit's
`edges_*.json`, `vdd_div_draw_a` is the mean current delivered by the divider
supply, integrated over the ratio scoring window. Band-top units also save
both XFRT edge polarities and the internal master/slave voltages. Read them
with `sim/sg13cmos5l-divider-retiming-sizing/testbench/analyze_waves.py
<unit-dir>/waves.txt <vdd>`. Attribute settled transitions using the last CK
rise preceding the corresponding FB edge, as in retiming-sizing RECORD-003.
Inspect the internal waveforms for skipped transitions or a stopped output.

For each candidate, generate, submit and collect `coarse` in its own output
directory as above. Run `collect_maxfreq.py --merge "$out" --manifestdir
"$out" --outdircorners "$out/corners"` to produce `$out/brackets.json`.
Pass that file with `--brackets` to the `refine` phase, collect and merge
again, then use the refined brackets with `firstfail` for per-stage counts.
Generate and score `alln` for the candidate carried forward. That request
covers N=64 through 127 at 1562 MHz across all nine corners (576 units).
