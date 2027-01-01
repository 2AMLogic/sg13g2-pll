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

RECORD-005 showed the XD0-only candidates are bounded at 1562 MHz by XD1's
modulus loop, so the `_xd2` topologies convert XD1 and XD2 the same way, as
`div23_cell_fast` with the same flop and the unit-width AOI31. `tspc_mstg_xd2`,
`tspc_tgl_xd2` and `tg_static_xd2` are XD0 variants aimed at the 125 C point
(`tg_static.spice`, `launch_tg.spice`, `swallow_2x.spice`); RECORD-005
scores the first two `_xd2` designs on the fleet and holds the others as local
diagnostics. RECORD-006 scores `tspc_mstg_xd2` on the fleet after its five
local units passed: it is exact at every screened point at all nine corners
and is the design the all-code sweep and the brackets are queued on.

## Fleet campaign

### Collecting the five comparison sweeps for #514

Use one common model and OSDI manifest for all five designs and all phases.
Pass it to the generator with `--expected-manifest` and to the collector
with `--comparison-pdk`. Use a fresh evidence directory for each DUT and
retain each report, its receipt or shard map and its downloaded unit records.
For example, after collecting a batch job into `$run`, run the following
from the repository root. Here `$inputs` is that design's generator output
and `$results` is its results directory.

```bash
set -e
tb=sim/sg13cmos5l-divider-max-frequency/testbench
mkdir -p "$results/corners"
python3 -IB "$tb/collect_maxfreq.py" "$run" "$report" --phase coarse \
    --manifestdir "$inputs" --comparison-pdk "$common_manifest" --outdircorners "$results/corners"
python3 -IB "$tb/collect_maxfreq.py" --merge "$results" --manifestdir "$inputs" \
    --comparison-pdk "$common_manifest" --outdircorners "$results/corners"
```

The collector checks each measured unit's deck, DUT, model and OSDI hashes.
For an older worker whose report omits include hashes, it reads the matching
`run/<unit>/unit.json`. A `stdout.bin`, `stderr.bin` or `waves.txt` that
differs from its digest in the report or that record is rejected. A `resumed`
unit keeps the evidence from the job that ran it: collect that job's report into
the same results directory before the retry's report. The retry's receipt or
shard map need only cover the units it dispatched. The edge artifact keeps the job ID, hash source and
worker digests for offline replay. The merge checks them again and recounts
the archived crossings. It emits all 18 corner/code cells per design and
lists the outstanding coarse frequencies in each cell's `missing_coarse_mhz`.
An exact point needs five complete FB periods with N CKIN edges in every
period. Short exact traces remain incomplete. A measured miscount stands even
if a higher frequency recovers. `recovered_exact_mhz` lists those later
frequencies. A missing lower frequency defers first-failure diagnosis.

Generate `refine` from the resulting `brackets.json`. It requests intermediate
frequencies for both losses and recoveries. Collect with the same
manifest and merge again. Generate `firstfail` after refinement. Comparison
brackets schedule a stage diagnostic at a measured floor failure or once the
first two-sided boundary is at most 16 MHz wide. The diagnostic archives each
stage's rising-edge counts per FB period. Its `first_departing_stage_per_period`
names the first XD cell whose input count minus twice its output count differs
from that cell's programmed bit. If the six local counts match, the diagnostic
checks for one DIVOUT rise per FB period and reports `XFRT` on a mismatch.
A null entry means all seven counts matched. A stopped FB yields no complete
periods to diagnose. Keep earlier refinement decks or their original hash
manifests when rendering subsequent requests.
For `committed`, split its full coarse request with `subset_request.py` as
needed, using e.g. `--select _mos_tt_27c_3v3_ --max-units-per-job 32` for
the nominal corner.

[RECORD-009](../../records/RECORD-009-comparison-history.md) inventories the
historical observations and gives their offline replay command. The historical
endpoint and baseline rows have provisional worker attribution.

[RECORD-010](../../records/RECORD-010-comparison-partial-brackets.md) holds the
first common-closure increment: 864 of 1,440 coarse points and part of the
refinements, under `<design>/record-010/`. Replay it with
`python3 -IB testbench/replay_record_010.py`.

[RECORD-011](../../records/RECORD-011-comparison-complete-brackets.md) completes
the sweep: all 1,440 coarse points, the 90 cell bounds and the first departing
stage of every bracketed cell. Its `<design>/record-011/` holds only the new
launches, and `python3 -IB testbench/replay_record_011.py` overlays them on
`record-010/`. A follow-up run adds its own directory in the same way. Its
replay checks its own launches, then ends in `merged_cells` and `write_cells`
from `replay_record_010.py`, as RECORD-011's does.

### Rendering and submitting the decks

`gen_frontend_dut.py` renders each candidate netlist into
`netlist-snapshots/divider_chain_<topology>.spice` from the DR-018 snapshot.
The comparator is the DR-018 snapshot itself. Requests, manifests, per-unit
deck hashes, reports and collected artifacts live under `frontends/<dut>/`
for `dut` in `committed`, `dynamic_tg`, `tspc`, `dynamic_tg_sized`,
`dynamic_tg_xd2`, `tspc_xd2` and `tspc_mstg_xd2`. Per-unit decks and the
staged pinned-PDK closure are re-rendered by the generator and are not
committed.

From the repository root, set `PINNED_PDK` to the tree exposing the
[historical divider closure](../../../README.md#historical-divider-closure).
Each render checks the eleven staged files against the recorded manifest.

```bash
set -e
bench=sim/sg13cmos5l-divider-max-frequency
tb=$bench/testbench
campaign=$(mktemp -d)
for t in dynamic_tg tspc dynamic_tg_sized dynamic_tg_xd2 tspc_xd2 \
         tspc_mstg_xd2 tspc_tgl_xd2 tg_static_xd2; do
    python3 -I "$tb/gen_frontend_dut.py" "$t" "$campaign/divider_chain_$t.spice"
done
for dut in committed dynamic_tg tspc dynamic_tg_sized dynamic_tg_xd2 tspc_xd2 \
          tspc_mstg_xd2; do
    case $dut in
        committed) snapshot=$bench/netlist-snapshots/divider_chain_swallow_sized.spice ;;
        *) snapshot=$campaign/divider_chain_$dut.spice ;;
    esac
    out=$campaign/$dut
    python3 -I "$tb/gen_maxfreq_requests.py" --pinned-pdk "$PINNED_PDK" \
        --expected-manifest "$tb/maxfreq/staged_pdk.sha256.csv" \
        --dut-snapshot "$snapshot" \
        --outdir "$out" \
        --max-units-per-job 36 --max-workers 8 --job-timeout-s 3000 detail
    klt sim "$out/detail.request.json" --backend batch --wait-for-capacity 600 \
        -o "$out/run-detail" --report-out "$out/detail.report.json"
    mkdir -p "$out/corners"
    python3 -I "$tb/collect_maxfreq.py" "$out/run-detail" "$out/detail.report.json" \
        --phase detail --manifestdir "$out" --outdircorners "$out/corners"
done
```

Submit one shard at a time when the fleet is tight: `--submit-only
--wait-for-capacity 600 -o "$out/run-detail"` prints the job id, then
`klt sim "$out/<phase>.request.json" --backend batch --attach <job id> -o
"$out/run-<phase>" --report-out "$out/<phase>.report.json"` reads it back.

The `mech` phase (11 units per design: N=127 at 1562 MHz at the nine corners
plus both codes at `mos_tt`/125 C/640 MHz) dumps the XD0 to XD2 modulus path
for two FB periods:

```bash
out=$campaign/$dut
python3 -I "$tb/gen_maxfreq_requests.py" --pinned-pdk "$PINNED_PDK" \
    --expected-manifest "$tb/maxfreq/staged_pdk.sha256.csv" \
    --dut-snapshot "$campaign/divider_chain_$dut.spice" \
    --outdir "$out" --max-units-per-job 11 --max-workers 8 --job-timeout-s 3000 mech
```

Collect it with `--phase mech`. The per-stage swallow vector of any scored
unit, with each stage output's clk->Q when a wave dump is passed, is

```bash
python3 -I "$tb/frontends/swallow_evidence.py" \
    "$out/corners/edges_<uid>.json" "$out/corners/waves-<uid>.csv.gz"
```

`swallows(XD_i) = ck_i - 2 * ck_(i+1)` per FB period; the ideal N=127 period
reads `1,1,1,1,1`. XD0's one-shot and launch timing on a collected `mech`
dump are

```bash
python3 -I "$tb/frontends/xd0_launch_evidence.py" \
    "$out/corners/waves-<uid>_mech.csv.gz"
```

It prints the runs of `net1` high in CK periods and the fall and rise of
`xd0_dmodout` and of `xd0_dq` (the AOI31 output) after the CK rise that
launched them.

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
and by default use three-unit shards. When the fleet is tight, pass
`--max-units-per-job 72 --max-workers 8 --job-timeout-s 3000` as well: the
caller-stated bound packs the 288-unit `coarse` grid into four shards of one
fleet launch each (a shard runs its units eight at a time, about 1900 s).
Collect each with `collect_maxfreq.py --comparison-pdk "$tb/maxfreq/staged_pdk.sha256.csv"
--phase <phase> --manifestdir "$out" --outdircorners "$out/corners"
"$out/run-<phase>" "$out/<phase>.report.json"`, then run `collect_maxfreq.py --merge
"$out" --manifestdir "$out" --outdircorners "$out/corners"
--comparison-pdk "$tb/maxfreq/staged_pdk.sha256.csv"` to produce
`$out/brackets.json`. Pass that file with `--brackets` to the `refine` phase,
collect and merge again, then use the refined brackets with `firstfail` for
per-stage counts. A cell starts refinement once it has an exact point, a failure,
and measurements at every coarse frequency below that failure.

The merge reads the generated refinement units from `manifest.json` in
`--manifestdir` (by default the merge output directory). The manifest
retains earlier requests if a later coarse result narrows the bracket.
A completed measurement from either phase counts at its frequency, including
when a duplicate attempt ends in an engine error. The CSV records the lowest
observed failure. If any lower requested frequency lacks a measurement,
`brackets.json` lists it in `missing_lower_mhz`, keeps the observation in
`observed_fail_mhz`, and leaves `first_fail_mhz` null. Once the lower coarse
points are measured, regenerating `refine` requests the outstanding lower
refinement points. Merge their results before generating the diagnostic. A
one-sided partial sweep reports `NA` for resolution.

Historical replay only: omitting `--comparison-pdk` scores without worker
input hashes or the five-period rule, so do not use it for the #514
comparison. In that legacy mode the phase CSVs alone reproduce RECORD-001 and
RECORD-003, which refined established coarse brackets. For a partial replay of an older run that
requested refinement across coarse gaps, supply its original generator
directory with `--manifestdir` so the merge can recover the full request.

Generate and score `alln` for the candidate carried
forward. That request covers N=64 through 127 at 1562 MHz across all nine
corners (576 units).

## All-code sweep when the fleet is tight

The shared fleet budget is often held by stale launch reservations (160 to
512 vCPU in flight against `BATCH_MAX_VCPU` 224), which leaves about two
16-vCPU workers for every client. A sharded request then loses every shard
whose 600 s capacity wait runs out. Run it as a blocking sharded request
with a concurrency cap below the shard count, so each shard's wait starts
when its own launch does, and repeat with `--resume`, which harvests the
finished shards and launches only the rest. Stage the decks and pinned
models in scratch before submitting.

```bash
set -e
bench=sim/sg13cmos5l-divider-max-frequency
tb=$bench/testbench
archive=$tb/frontends/tspc_mstg_xd2
alln_inputs=$(mktemp -d)
python3 -IB "$tb/gen_maxfreq_requests.py" --pinned-pdk "$PINNED_PDK" \
    --expected-manifest "$archive/staged_pdk.sha256.csv" \
    --dut-snapshot "$bench/netlist-snapshots/divider_chain_tspc_mstg_xd2.spice" \
    --outdir "$alln_inputs" --max-units-per-job 72 --max-workers 8 --job-timeout-s 3000 alln
cmp "$archive/alln.decks.sha256.csv" "$alln_inputs/alln.decks.sha256.csv"
```

```bash
run=$(mktemp -d)
klt sim "$alln_inputs/alln.request.json" --backend batch --resume --wait-for-capacity 600 \
    --max-units-per-job 72 --max-concurrent-jobs 4 --max-workers 8 \
    -o "$run/units" --report-out "$run/alln.report.json"
```

Use the same scratch directory when resuming this run.

`alln` is rendered in the order of the corner star, so its last shards hold
125 C and 2.97 V. `alln_hot.request.json` is the same 192 decks (ids, bytes
and hashes) as three 64-unit shards, 125 C first, then `mos_ss`, then
2.97 V, the corners where `tspc_xd2` counts 128. Copy the request to
`$alln_inputs` and run it first in its own scratch directory, with
`--max-units-per-job 64 --max-concurrent-jobs 3`, and collect it with
`--phase alln --manifestdir "$alln_inputs"` into that run's scratch directory.
A hole there ends the candidate before the other 384 units are spent.
The merged sweep is the union of the two collections by unit id.

### Replay RECORD-007 offline

From the repository root, rebuild the all-code table by recounting the archived
CKIN crossings over each scored FB period. The replay takes the first measured
row for each RECORD-006 unit and adds the units from the four remainder
reports in collection order. Rebuild the coarse bounds from their archived
phase CSV. Both commands read the archive and write their results to scratch.

```bash
set -e
tb=sim/sg13cmos5l-divider-max-frequency/testbench
out=$tb/frontends/tspc_mstg_xd2
replay=$(mktemp -d)
python3 -IB "$tb/replay_record_007.py" > "$replay/maxfreq-alln.csv"
cmp "$replay/maxfreq-alln.csv" "$out/corners-record-007/maxfreq-alln.csv"
mkdir "$replay/coarse"
cp "$out/corners/maxfreq-coarse.csv" "$replay/coarse/"
python3 -IB "$tb/collect_maxfreq.py" --merge "$replay" --outdircorners "$replay/coarse"
cmp "$replay/coarse/max-freq-by-corner.csv" "$out/corners/max-freq-by-corner.csv"
cmp "$replay/brackets.json" "$out/brackets.json"
```

The coarse replay merges 192 rows: 160 exact units at five corners and
32 engine errors from nominal job `klt-sim-47a1f0ec9e1f`. The interrupted
job's receipt and report remain in `run-coarse_tt27c/` and
`coarse_tt27c.report.json` under the DUT directory.

### Replay RECORD-008 offline

Recount the new coarse results from archived CKIN and FB crossings, overlay
them on RECORD-007's coarse rows in scratch, and rebuild the brackets.
The combined replay has 288 exact units and 18 one-sided cells at 1562 MHz.
RECORD-007 reported five of these corners against the submit-host manifest.
All nine coarse jobs still need worker-side model and OSDI evidence to
establish a common historical PDK closure.

Replay the `dynamic_tg_sized` endpoint screen directly from its archived edge
crossings. It has 36 units, 28 exact and eight miscounts, with five scored
periods per unit.

The replay checks each new report's job ID against its batch receipt and
compares each unit's recorded duration with the edge metadata before scoring.

From the repository root, run the following commands.

```bash
set -e
tb=sim/sg13cmos5l-divider-max-frequency/testbench
record008=$tb/frontends/tspc_mstg_xd2/record-008
sized=$tb/frontends/dynamic_tg_sized
replay=$(mktemp -d)
mkdir "$replay/coarse"
python3 -IB "$tb/replay_record_008.py" coarse > "$replay/coarse/maxfreq-coarse.csv"
cmp "$replay/coarse/maxfreq-coarse.csv" "$record008/corners/maxfreq-coarse.csv"
python3 -IB "$tb/collect_maxfreq.py" --merge "$replay" --outdircorners "$replay/coarse"
cmp "$replay/coarse/max-freq-by-corner.csv" "$record008/corners/max-freq-by-corner.csv"
cmp "$replay/brackets.json" "$record008/brackets.json"
python3 -IB "$tb/replay_record_008.py" detail > "$replay/maxfreq-detail.csv"
cmp "$replay/maxfreq-detail.csv" "$sized/corners/maxfreq-detail.csv"
```

### Submit a fresh shard

When fleet capacity is limited, submit each corner's committed request
separately. Use the staged `alln_inputs` directory above for the request and
decks. Give each new launch and its report a fresh scratch directory.
For example, submit the `mos_ff` remainder and set `job` to the job ID from
its submit receipt before attaching.

```bash
run=$(mktemp -d)
request=$alln_inputs/alln_rest_ff.request.json
cp "$archive/alln_rest_ff.request.json" "$request"
"$tb/frontends/submit_until_launched.sh" "$request" "$run/units"
```

```bash
klt sim "$request" --backend batch --attach "$job" \
    -o "$run/units" --report-out "$run/alln_rest_ff.report.json"
mkdir "$run/corners"
python3 -IB "$tb/collect_maxfreq.py" "$run/units" "$run/alln_rest_ff.report.json" \
    --phase alln --manifestdir "$alln_inputs" --outdircorners "$run/corners"
```

`submit_until_launched.sh` repeats the `--submit-only --wait-for-capacity 600`
submit while the refusal is `batch_no_capacity` or `batch_concurrency_cap`
and stops at the first launch or at any other failure (`--max-attempts N`
bounds it); its receipt is `OUTDIR/submit.json` and klt's own is
`OUTDIR/batch-receipt.json`.

`subset_request.py` copies the selected `decks[]` entries of a committed request
(same ids, paths and bytes) and drops every unit a collector CSV already scored,
so the request is exactly what a refused shard never ran; the four committed
`alln_rest_{ff,sf,fs,m40}.request.json` files are the 256 units RECORD-006 left
(64 codes each). `batch_no_capacity` and `batch_concurrency_cap` are both
capacity refusals: repeat the submit; the collector keeps an unrun unit's
`engine-error` row until a report carries it. `coarse_<corner>.request.json`
(32 units: both codes x 16 frequencies of one corner, nine files) is the same
split of the `coarse` grid, so each launch completes a corner's bracket;
collect with `--phase coarse`, then `--merge`.

## Schematic sources of the carried candidate (landed)

The `tspc_mstg_xd2` circuit is landed (issue #514, DR-019, `design/README.md`): `XSW`
(`swallow_aoi31`), `XDFFQ` (`dff_tspc`), `XPB` (`inv_hv`), `XLAND` (`and_tg`) and `XDFFM`
(`dff_dynamic_tg`) are the instances of `div23_cell_first.sch`, and `XD1` and `XD2` of
`divider_chain.sch` are `div23_cell_fast`, on both PDK trees. Both committed
`divider_chain.spice` exports equal `netlist-snapshots/divider_chain_tspc_mstg_xd2.spice`
block for block: the snapshot's `dff_tg_hv_first`, `inv1p25x_hv`, `nand2_hv_first`,
`nand3_hv_first` and `nor2_hv_first` are defined but never instantiated (the DR-018 text
keeps them; an export does not emit an unused cell), and those five cells stay under
`design/` as unreferenced sources until #735's layout refresh decides their removal.

`schematic_cells.py` reads such a label-driven cell as SPICE from its text (the same lines
`klt netlist` writes), and `compare_schematic_export.py` compares two xschem-style netlists
block by block, order-insensitive. `test_frontend_tools.py` checks with them, without
xschem, that the reader reproduces both committed `divider_chain.spice` exports and that
the five cells equal their blocks in `netlist-snapshots/divider_chain_tspc_mstg_xd2.spice`,
the netlist the fleet simulated.

The export was taken beside the PDK pair the committed netlists were exported with. A host
whose `ihp-sg13cmos5l` install carries its own copies of the device symbols (the
artifact-broker install of `f7bca326`, whose symbol format appends `mm_ok=@mm_ok`) exports
every device line with `mm_ok=1` and fails `netlist.sh --check` against the committed
netlists; the CI pair (`netlist.yml`: `ihp-sg13g2` at the last commit before the `mm_ok`
symbol change, with `ihp-sg13cmos5l`'s device symbols resolving into it) exports them as
committed. On such a host rebuild that layout in a scratch `PDK_ROOT`: `ihp-sg13g2` as the
`v0.3.0` tree and `ihp-sg13cmos5l` as a copy whose `libs.tech/xschem/sg13cmos5l_pr/<device>.sym`
(and `libs.tech/ngspice/{models,osdi}/<file>`) entries that also exist in the sibling are
relative symlinks into `ihp-sg13g2`. The same scratch pair stages the pinned model closure:
`stage_pinned_pdk.py` dereferences those symlinks, so the eleven staged files hash to
`testbench/maxfreq/staged_pdk.sha256.csv` (RECORD-007's provenance); the broker install's own
copies differ from the pin in `mm_ok`, in `dsubw vj` and in the three OSDI builds, and must
not be staged.

```bash
cp -a design /tmp/scratch/design      # only for a wiring experiment; the landed tree exports as is
PDK_ROOT=<pinned-layout tree pair> PDK=ihp-sg13cmos5l klt netlist --backend local \
    --rcfile design/sg13cmos5l/xschemrc --no-provenance-header \
    --format json -o /tmp/scratch/candidate.spice design/sg13cmos5l/divider_chain.sch
python3 -I "$tb/frontends/compare_schematic_export.py" /tmp/scratch/candidate.spice \
    "$bench/netlist-snapshots/divider_chain_tspc_mstg_xd2.spice"
```

On 2026-12-24 (a scratch wiring, PR #725) and on 2026-12-26 (the landed tree, before the
netlists were regenerated) that export differed from the snapshot in nothing.

## Local replays

Host policy keeps grids on the fleet and allows single units locally. The
local units behind RECORD-005's hot-corner diagnostics are one `klt sim
<request> --backend local` run each of a `--units` render into a scratch
directory, collected with the same collector;
[`xd2-local.csv`](../../corners/frontends/xd2-local.csv) lists them with the
staged DUT and deck hashes. They are diagnostics, never a scored result.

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
