# RECORD-010: DR-010 Amendment 1 charge pump, open-loop charge per switching pulse across trim code, held VOUT and PVT (RECORD-006's method on the amended DUT) — actual Q0 is −15.34 to −2.73 fC at 2.5–20 uA; with the idle offset matched, the dump-level term there is −0.46 to +1.51 fC and the buffer term −4.69 to +3.03 fC

- **Slug**: `sg13cmos5l-cp-icp-trim`
- **Issue**: #672 ("Low `Icp x T_ref`", the third of the four campaigns the
  issue tracks; decision in
  `spec/decision-records/DR-010-cp-dumpbuf-tracking-ota-pair.md`, Amendment 1).
  Append-only: RECORD-001..009, their decks, requests, snapshots, reports and
  `corners/` files are byte-identical to the implementation base `7e9bc84e`
  (= `origin/main` at build time). This record adds:
  `../testbench/gen_pulse_charge_r2.py`, `../testbench/collect_pulse_r2.py`,
  `../testbench/test_gen_pulse_charge_r2.py`, the three decks
  `../testbench/tb_cp_pulse_r2_{actual,ideal,matched}.sp`,
  `../testbench/cp_pulse_r2_variant.diff`, five
  `../testbench/pulse_r2_*.request.json` files,
  `../testbench/pinned-closure.pulse-r2.csv`, six reports under
  `../reports/`, `../reports/pulse-r2-batch-receipts/` and the tag directory
  `../corners/pulse-r2/`.
- **DUT**: `../netlist-snapshots/cp_otabuf_r2.spice` (sha256
  `d251fd5edff40c3d21028598bed6bd806fba299b80d60f2767db7e8a63836d39`),
  RECORD-009's DR-010 Amendment 1 snapshot; the generator refuses to emit
  unless it still hashes to that value and its body equals
  `design/sg13cmos5l/netlist/cp.spice`. Every report's
  `environment.netlist_closure` and every job's `runner_netlist_closure` carry
  that hash (`../corners/pulse-r2/dut-closure-check.json`).
- **Control DUTs** (diagnostic, not designs): `cp_idbuf`, a copy of the
  snapshot's top-level `cp` subcircuit with its six-pin
  `XBUF VOUT IBN IBP VDUMP VDD VSS cp_dumpbuf` replaced by an ideal VCVS
  (`EDUMP VDUMP vdofs VOUT VSS 1` + `Eofs vdofs VSS OFS VSS 1e-4`) and one
  added pin, written inline in the ideal deck; the leaf subcircuits are still
  the snapshot's own. The diff is committed as
  `../testbench/cp_pulse_r2_variant.diff` and the collector re-derives every
  deck from the generator and checks its sha256 against the report. RECORD-006's
  `cpdiag_build.py` cannot make this edit: its regex expects the five-pin XBUF
  of the 2026-10-09 snapshot.
- **Decks**: `tb_cp_pulse_r2_actual.sp` (sha256 `b27dee488cca…`) instantiates
  the snapshot's `cp`; `tb_cp_pulse_r2_ideal.sp` (sha256 `fa1952658e9c…`)
  instantiates `cp_idbuf` with FOFS = 0 for the zero-offset measurement. The corrected
  `tb_cp_pulse_r2_matched.sp` (sha256 `f9f2d60d0ce6…`) uses the same circuit with a new
  banner. It commands FOFS = (VDUMP_actual − VOUT_actual) / 1e-4 at each operating point.
- **Corner coverage**: 6 trim codes (2.5, 5, 10, 20, 40, 80 uA) x 3 held-VOUT
  values (0.50, 1.20, 2.40 V) x 17 corners (5 MOS corners x {−40, 27, 125} C
  at 3.3 V, plus `mos_tt` / 27 C at 3.0 and 3.6 V) x 3 controls (`actual`, `ideal0`,
  `matched`): 918 grid units, every one run, collected and passing. With the two probes,
  920 units contribute to the tables.
  An earlier 306-unit attempt at the matched control reflected the actual VDUMP offset
  about VOUT. It is rejected, no number of it is cited, and its raw report is retained as
  `../reports/sim.pulse_r2_reversed_offset.json`.
- **PDK**: `ihp-sg13cmos5l` revision `607e18d4bd9214a52575c194b4181ef449f9252f`
  and `ihp-sg13g2` revision `5cccb161f7492697cfa52eb14dc03beb00bdca9e`
  (`sim/README.md`'s pins), staged as the same 11-file closure RECORD-008/009
  verified (`../testbench/pinned-closure.pulse-r2.csv`; the generator imports
  RECORD-008's own `verify_pinned_closure` and refuses any other bytes).
- **Tooling**: `klt` client `0.10.11.dev228+gc34c96787d28`, fleet runner
  `0.10.0`, `ngspice-47` (KLU) on the fleet worker, `c7i.4xlarge` spot
  instances, 8 workers per job at one thread each. The matched grid was
  submitted from a second fleet host with client `0.10.11.dev303+g98d2c3c7804b`
  (same runner `0.10.0`, `runner_compatibility: match`, the same ngspice binary
  `b53a1e33…` on all four runner sides); three of its four shards ran on
  `m6i.4xlarge` spot instances and one on `c7i.4xlarge`.

## What this measures, and why

RECORD-006 of `../sg13cmos5l-closed-loop-lock` found, on the 2026-10-09
source-follower dump buffer, that every UP and every DN turn-on removes
20–23 fC from the loop filter because each leg's switch-common node idles one
V_GS (0.94 V) below VOUT; the pair costs −41.3 fC per reference cycle, which
the loop repays with an UP lead of −Q0 / (Icp · T_ref) reference periods (8.2 %
at 20 MHz and 10 uA). DR-010 replaced the follower with a tracking buffer whose
idle offset is now 7–77 mV (RECORD-009), but the per-pulse intercept was never
re-measured on the amended DUT, and its consequence had not been expressed per
reference cycle: at the smallest charge per cycle (the 2.5 uA code at the
highest `f_ref`) a few fC is a large fraction of Icp · T_ref.

This record measures the signed per-pulse charge of UP-only, DN-only and
simultaneous pulses at three widths and fits Q(w) = I·w + Q0 per mode, with the
operating conditions as request axes, and normalizes the simultaneous-pulse
intercept Q0 by the measured correcting-leg current magnitude times a reference period. It is
the open-loop, isolated-pulse bench: it predicts the static phase error a
locked loop would need in order to replace Q0 each cycle (RECORD-006's
"predicted phase error" form); it is not a closed-loop measurement.

## Method (RECORD-006's, with four stated differences)

The `cp` alone, driven by ideal unit-amplitude PWL sources scaled by VDD (no
`pfd`, no loop); VOUT held by the ideal source `Vout`, the delivered current
read through the 0 V probe `Vpr` (i > 0 = into the filter side). UP-only,
DN-only and simultaneous ("both") pulses of 1.6, 3.2 and 6.4 ns, 250 ps edges,
twice each, RECORD-006's order. Per pulse the deck integrates i(Vpr) from 1 ns
before the pulse to 60 ns after its end (`q<k>`), then over the remainder of
the gap (`qt<k>`, the settling check); `ip<k>` is the baseline just before each
pulse, `ipl<k>` the average current over 1–6 ns of the widest pulse.

1. **Spacing 60 → 100 ns, window +12 → +60 ns.** The amended buffer recovers
   from each pulse with a tail of tens of ns at the 2.5 uA code and 125 C. On
   the slowest unit the simultaneous 6.4 ns pulse integrates to −8.0 fC once
   settled against −7.55 fC over RECORD-006's +12 ns window (a single-unit
   local probe before this grid, not evidence here). The committed `qt<k>`
   now bounds what the window misses: below 0.0031 fC over any pulse of the
   918 grid units (`settling-check.json`), and VDUMP returns to within 97 µV of its
   idle level by the end of every actual run.
2. **The idle output current is carried per pulse.** The amended buffer's
   input pair draws up to 73 pA of gate current at 125 C (−6.5 fA to 73 pA
   over the actual grid), about 0.002 fC over the longer window; the fit uses
   q − ip·(w + 61 ns). The correction moves Q0 by less than 0.0048 fC; RECORD-006
   subtracted nothing because its baseline was fA.
3. **Operating conditions are request axes.** Trim code, held VOUT and the
   offset rail are `corners.units` rails (`Vbias`, `Vout`, `Vofs`) next to
   `Vdd`: the four bias currents are `v(Vbias) × 1 µA` behavioural sources (the
   rail's value in uA is the trim code, electrically the sibling decks'
   `dc <IREF>` sources), and the supply endpoints scale the pulse drive.
4. **A 10 ps internal timestep.** At RECORD-006's 50–100 ps the switch
   commutation spikes are under-resolved: on the slowest unit the UP-only
   1.6 ns charge reads 4.141 / 3.943 / 3.963 / 3.969 fC at tmax 50 / 20 / 10 /
   5 ps (ngspice-47, the committed deck, single-unit local probe), so 10 ps is
   within 0.006 fC of the 5 ps value at one third of its cost. Units take
   30.4–34.9 s (actual), 19.5–20.8 s (ideal0) and 20.9–26.8 s (matched, mostly
   on `m6i.4xlarge`) on the fleet.

The fit uses six points per mode (three widths x two repetitions) and reports
Q0 per repetition as well.

## What was run

| Request (`../testbench/`, all new) | Units | Batch job(s) | Result | Report (`../reports/`) |
|---|---|---|---|---|
| `pulse_r2_probe_actual.request.json` (`mos_ss`/125 C/3.3 V, 2.5 uA, VOUT 1.20 V) | 1 | `klt-sim-616ac580f937` | pass | `sim.pulse_r2_probe_actual.json` |
| `pulse_r2_probe_ideal0.request.json` (same corner, the ideal deck) | 1 | `klt-sim-8b52fe9decb9` | pass | `sim.pulse_r2_probe_ideal0.json` |
| `pulse_r2_actual.request.json` (306 units) | 306 | 4 shards, below | **306 pass** | `sim.pulse_r2_actual.json` |
| `pulse_r2_ideal0.request.json` (306 units) | 306 | 4 shards, below | **306 pass** | `sim.pulse_r2_ideal0.json` |
| Original reversed-offset request (superseded) | 306 | 4 shards, below | rejected as a matched control | `sim.pulse_r2_reversed_offset.json` |
| `pulse_r2_matched.request.json` (corrected phase B, 306 units) | 306 | 4 shards, below | **306 pass** | `sim.pulse_r2_matched.json` |


Each 306-unit request is split by klt into four balanced jobs of at most 77
units (`max_units_per_job` 100, a stated 1500 s job wall), at most four in
flight. All jobs ran on spot instances in `us-east-1`, `aws-batch-fleet`,
`runner_compatibility: match`: `c7i.4xlarge` for every job except three shards
of the matched grid, named below. Per job: job id, instance type, elapsed
and capacity wait for accepted runs in `../corners/pulse-r2/batch-jobs.csv`. Unit counts come from receipts or, for a single missing count, the grid total less the other shards. Receipts are in
`../reports/pulse-r2-batch-receipts/`; the two retained receipts of the rejected
reversed-offset attempt are in its `rejected-reversed-offset/` directory.

- `actual`: `klt-sim-96b945007788` (370 s, capacity wait 327 s / 4 attempts),
  `klt-sim-56db570d63e8` (336 s, 356 s / 4), `klt-sim-68d69c157cf5` (323 s,
  52 s / 2), `klt-sim-78dd98e1723d` (323 s, 566 s / 5; this shard had been
  submitted but never launched and was launched again by the client).
- `ideal0`: `klt-sim-09380550d5c6` (215 s, 66 s / 2), `klt-sim-3c8043e23704`
  (229 s, 58 s / 2), `klt-sim-2fc5bfc48af8` (220 s, 63 s / 2), `klt-sim-9ffe35b8cc24`
  (214 s, 1141 s / 10; submitted but never launched, launched again).
- Reversed-offset attempt: `klt-sim-72b6cfb5a20e` (213 s, 60 s / 2), `klt-sim-262f6b61e46d` (212 s,
  67 s / 2), `klt-sim-0cf7205415fd` (211 s, 1135 s / 10) and `klt-sim-de783db1aec0`
  (211 s, 1142 s / 10), both submitted but never launched and launched again.
- `matched`: `klt-sim-144457852178` (231 s, `c7i.4xlarge`, 77 units),
  `klt-sim-dfc9eb61d4eb` (290 s, `m6i.4xlarge`, 77), `klt-sim-a6afe3fbe0dc` (290 s,
  `m6i.4xlarge`, 76) and `klt-sim-fc879cf3efd7` (270 s, `m6i.4xlarge`, 76). All four
  launched on the first attempt with no capacity wait. One invocation, one round
  (`pulse_r2_matched.batch-run-history.json` beside the four receipts).

The `ideal0` and historical reversed-offset grids were resubmitted as one batch set with the
ideal probe while the fleet was saturated: 19 `batch_no_capacity` refusals in
that invocation (17 in the `actual`/`ideal0` one), every one waited out under
`--wait-for-capacity 600`; the three shards whose 600 s budget was exhausted
were left submitted and launched again by the client on a later pass.

All 306 actual units, 303 of the 306 zero-offset units, 303 of the 306 matched
units and both probes report the `info` diagnostic `dc_homotopy_recovery` (dynamic gmin
stepping recovers the DC operating point), as RECORD-008/009's decks do; all
values are finite and graded. **No grid ran locally and no `ngspice` was
started on the build host for this record**: the single-unit probes named
under "Method" sized the window and the timestep and are not evidence.

## Command

From `sim/sg13cmos5l-cp-icp-trim` (`RUN` is a scratch directory, not
committed; `KLT_SIM_BACKEND=batch` is exported by the host daemon):

```
python3 -I testbench/gen_pulse_charge_r2.py \
    --pinned-pdk /home/ubuntu/share/pdk/ihp-sg13g2
klt sim --batch-set testbench/pulse_r2_probe_actual.request.json \
    testbench/pulse_r2_probe_ideal0.request.json \
    --wait-for-capacity 600 --capacity-retries 3 --portable-paths \
    -o RUN/probes/out --format json --report-out RUN/probes/set-report.json
klt sim --batch-set testbench/pulse_r2_actual.request.json \
    testbench/pulse_r2_ideal0.request.json \
    --wait-for-capacity 600 --capacity-retries 3 --portable-paths \
    -o RUN/grid/out --format json --report-out RUN/grid/set-report.json
python3 -I testbench/collect_pulse_r2.py \
    --pinned-closure testbench/pinned-closure.pulse-r2.csv --out-dir corners/pulse-r2 \
    probe_actual=reports/sim.pulse_r2_probe_actual.json \
    probe_ideal0=reports/sim.pulse_r2_probe_ideal0.json \
    actual=reports/sim.pulse_r2_actual.json ideal0=reports/sim.pulse_r2_ideal0.json
# Corrected phase B, on a batch submitter with the pinned PDK.
python3 -I testbench/gen_pulse_charge_r2.py \
    --pinned-pdk /home/ubuntu/share/pdk/ihp-sg13g2 --offsets corners/pulse-r2/offsets.csv
klt sim testbench/pulse_r2_matched.request.json --backend batch \
    --wait-for-capacity 600 --portable-paths \
    -o RUN/matched/out --format json --report-out reports/sim.pulse_r2_matched.json
# Retain the new batch receipts with reports/pulse-r2-batch-receipts/.
python3 -I testbench/collect_pulse_r2.py --complete \
    --pinned-closure testbench/pinned-closure.pulse-r2.csv --out-dir corners/pulse-r2 \
    probe_actual=reports/sim.pulse_r2_probe_actual.json \
    probe_ideal0=reports/sim.pulse_r2_probe_ideal0.json \
    actual=reports/sim.pulse_r2_actual.json ideal0=reports/sim.pulse_r2_ideal0.json \
    matched=reports/sim.pulse_r2_matched.json
```

The first collector invocation is the phase A pass: it writes `offsets.csv`, which the phase B
generator reads, from the `actual` grid alone. The last invocation reproduces the committed
tables from the five accepted reports. On the original submission, the actual grid and its
probe ran once. The zero-offset probe and grid were submitted with the now-rejected offset
grid. The corrected phase B commands ran afterwards (2026-12-22, submitted 14:25 UTC,
collected 14:32 UTC): the generator re-derived every deck and request byte for byte against
the pinned closure before the submit, and `offsets.csv` is byte-identical before and after the
final collection. Request sha256 values for the accepted runs are
actual `70b9c3bd…`, ideal0 `dd1aaf51…`, matched `860eff93…` (deck `f9f2d60d…`), probe actual
`0cd9f4ba…` and probe ideal0 `c94ce618…`. The historical reversed
request was `d9844230…` (commit `330dabed`) and its retained batch report is `f0280f30…`.
Report hashes for the accepted runs are actual `93da44be…`, ideal0 `4d9ab3f7…`, matched
`aedb207b…`, probe actual `050d2f2a…` and probe ideal0 `c5429182…`. The variant diff is
`fd3346aba…` and the pinned closure is `e44c5796a…`.

Attempt history, disclosed: the first `ideal0` and `matched` grids and the
first ideal probe ran on an earlier banner of the ideal deck (the same
circuit body; the banner named only the `ideal0` control): jobs
`klt-sim-0d048d8637a5`, `klt-sim-4ba683aea36e`, `klt-sim-8c6a5c5c0d45`,
`klt-sim-6fddcbf35273` (`ideal0`), `klt-sim-fd35c030bebb`,
`klt-sim-cfc7073f3dcf`, `klt-sim-02de87475e91`, `klt-sim-dc98bd8643a5`
(`matched`) and `klt-sim-2a0ece59ccf7` (probe). To keep the committed deck's
banner true for both controls it serves, that text was corrected and the two
grids and the probe were re-run; no number from the first run is cited. Its
per-member receipts are kept under
`../reports/pulse-r2-batch-receipts/superseded-first-attempt/`, beside the
three set reports of the invocations themselves (`probes`, `phaseA`,
`phaseAB2`): the first two carry the final `actual` members and the
superseded ideal ones, the third the accepted zero-offset run and the rejected offset run
(whose two retained per-shard receipts are under `rejected-reversed-offset/`). The fleet was
saturated during the re-run: the ideal probe's first resubmission met three
`batch_no_capacity` refusals and its client was terminated at the tool's time
cap; the three queued 1-unit jobs it left (`klt-sim-1377fe2a4ceb`,
`klt-sim-fa18d71ca505`, `klt-sim-a62b3754b3ee`) were cancelled with
`klt sim --cancel` and the probe was resubmitted with the grids. The `actual`
grid and its probe ran once.

## Provenance checks

- **Reconciliation** (`grid-reconciliation.json`): each report against the
  request that defines its grid. 920 of 920 units (2 + 306 x 3; 0 missing, 0
  duplicated, 0 unexpected, every corner identity equal to its request's),
  92 measurements per unit, every declared row present once and no undeclared
  row, header totals equal to the rows counted, all 920 `pass`.
- **Staged PDK** (`staged-pdk-check.json`): in the five accepted reports every one of
  the 11 `staged_model_inputs` has a `source_sha256` equal to the pinned
  value, and every one of the 14 runner sides (two probes, twelve shards) carried
  the same staged digests (`models_staged`); the fleet image's own PDK tree
  contributed no model byte.
- **DUT and deck closure** (`dut-closure-check.json`): each report's
  `netlist_sha256` equals the committed deck, the deck equals what the
  generator derives from the committed snapshot, and every runner side carries
  the staged deck digest and `cp_otabuf_r2.spice` at `d251fd5e…`.
- **Probe = grid unit** (`probe-consistency.json`): both probes are
  byte-identical to their grid's unit at the same condition (92 of 92
  measurements equal). The collector fails when any one of the 92 differs, the
  plateau currents and node voltages included, and names each differing
  measurement with both values.
- **Settling** (`settling-check.json`): the remainder after the integration
  window is below 0.0031 fC (actual) and 0.0030 fC (ideal0, matched) over any pulse,
  against the 0.02 fC bound the collector enforces.
- **Ideal levels** (`matched-check.json`): every zero-offset unit measures idle VDUMP equal
  to VOUT. The matched check compares the two measured idle VDUMP values at each condition
  (20 µV tolerance) and separately checks the scaled rail against the actual signed offset.
  All 306 matched units measure the actual grid's idle VDUMP exactly at the six-digit
  resolution of the transient average (largest difference 0 V), and every scaled FOFS rail
  equals the signed actual offset to within 3.1e-16 V. The offset is positive at 186
  conditions and negative at 120, and the matched control has its sign at all 306. For
  example, at `mos_ss`, 125 °C, 3.3 V, 80 µA, VOUT = 0.50 V, the matched control and the
  actual cp both measure 0.534082 V, where the rejected attempt measured 0.465918 V. All 306
  units of that attempt miss the tolerance (largest difference 68.164 mV).
- **Against RECORD-009**: the actual deck's idle signed offset at VOUT 2.40 V,
  10 uA code, agrees with RECORD-009's DC grid (`ofs_off_at2p40_mv_10`) to
  within 0.016 mV at all 15 MOS/temperature corners.

## Results

Every value is in `../corners/pulse-r2/`: `units.csv` (920 units: idle levels,
settling and baseline figures), `pulses.csv` (16 560 applied pulses),
`fits.csv` (2 760 unit x mode fits), `offsets.csv` (306 conditions),
`per-cycle.csv` (4 600 unit x reference-frequency rows),
`decomposition.csv` (306 conditions x three controls, with the level and buffer terms). Sign convention:
positive charge = into the filter; a negative intercept is charge the loop
must replace with an UP lead, i.e. a positive static phase error.

### Quality of the fits

Max residual of the six-point line over the 2 760 fits: median 0.017 fC, 90th
percentile 0.11 fC, max 0.94 fC (the actual cp, 80 uA code at VOUT 2.40 V and 125 C, UP-only: the delivered
current is still settling inside the 1.6 ns pulse, 0.2 % of a 520 fC pulse;
0.18 fC at most at the 2.5 uA code).
Q0 per repetition agree to a median of 0.014 fC (90th percentile 0.075, max
0.24 fC). The baseline correction moves Q0 by less than 0.0048 fC.

### Idle levels (actual deck)

Signed idle offset VDUMP − VOUT of the amended buffer, over the 17 corners,
per code and held VOUT (mV):

| code | VOUT 0.50 V | VOUT 1.20 V | VOUT 2.40 V |
|---|---|---|---|
| 2.5 uA | +0.81 .. +3.07 | +1.88 .. +4.13 | −7.17 .. −5.02 |
| 5 uA | +1.07 .. +2.36 | +1.39 .. +3.63 | −8.35 .. −4.70 |
| 10 uA | +1.52 .. +3.22 | +0.87 .. +3.10 | −9.32 .. −4.59 |
| 20 uA | +3.02 .. +5.44 | +0.31 .. +2.52 | −10.71 .. −4.91 |
| 40 uA | +6.63 .. +14.25 | −0.79 .. +1.52 | −12.09 .. −7.02 |
| 80 uA | +14.51 .. +34.08 | −2.86 .. +0.21 | −15.39 .. −8.17 |

The switch-common nodes do not idle at the buffer's level alone. `sw_p − VDUMP`
is +1.5 .. +93 mV at VOUT 2.40 V but +0.53 .. +1.08 V at VOUT 0.50 V (every
code), and it does not move at turn-on there (2.5 uA, `mos_tt`/27 C: 1.1674 V
idle, 1.1678 V on): the P-leg's steering PMOS passes its leg current in
saturation as a source follower one V_GS above its gate rail whenever that
level exceeds VOUT, so at low VOUT the node is a cascode point and the
dump level never reaches it. `sw_n − VDUMP` is −0.3 .. −57 mV everywhere and
tracks VOUT when on. The dump level therefore reaches only the N leg's node
at low VOUT. The matched control measures this: at VOUT 0.50 V the level term
of the UP-only pulse is below 0.03 fC at all 102 conditions, and that of the
DN-only pulse is +0.22 to +8.98 fC ("What the three controls separate", below).

### Per-pulse intercept per trim code and held VOUT (actual, 17 corners each)

Signed Q0 in fC: the both-pulse minimum and maximum over the 17 corners with
their corners (mos/T/Vdd/VOUT), and the UP-only / DN-only ranges:

| code | VOUT | Q0 both min | at | Q0 both max | at | Q0 up | Q0 dn |
|---|---|---|---|---|---|---|---|
| 2.5 uA | 0.50 V | **−15.34** | tt/27/3.6/0.50 | −11.91 | sf/125/3.3/0.50 | +0.08 .. +0.22 | −17.05 .. −13.88 |
| 2.5 uA | 1.20 V | −11.96 | tt/27/3.6/1.20 | −9.01 | tt/27/3.0/1.20 | −0.66 .. +0.11 | −13.55 .. −9.82 |
| 2.5 uA | 2.40 V | −8.49 | ff/27/3.3/2.40 | −6.73 | ss/−40/3.3/2.40 | −5.20 .. −3.79 | −5.25 .. −3.11 |
| 5 uA | 0.50 V | −15.29 | tt/27/3.6/0.50 | −11.95 | sf/125/3.3/0.50 | +0.19 .. +0.42 | −16.59 .. −13.78 |
| 5 uA | 1.20 V | −11.95 | tt/27/3.6/1.20 | −8.80 | tt/27/3.0/1.20 | −0.45 .. +0.29 | −13.51 .. −9.71 |
| 5 uA | 2.40 V | −8.27 | ff/27/3.3/2.40 | −6.39 | ss/−40/3.3/2.40 | −5.67 .. −3.76 | −4.98 .. −2.78 |
| 10 uA | 0.50 V | −15.19 | tt/27/3.6/0.50 | −11.76 | sf/125/3.3/0.50 | +0.57 .. +0.87 | −15.97 .. −13.45 |
| 10 uA | 1.20 V | −11.88 | tt/27/3.6/1.20 | −8.36 | tt/27/3.0/1.20 | +0.02 .. +0.71 | −13.49 .. −9.54 |
| 10 uA | 2.40 V | −7.64 | ff/27/3.3/2.40 | −5.57 | ss/−40/3.3/2.40 | −6.49 .. −3.52 | −4.55 .. −2.18 |
| 20 uA | 0.50 V | −14.84 | tt/27/3.6/0.50 | −10.91 | ss/125/3.3/0.50 | +1.51 .. +1.94 | −15.48 .. −12.41 |
| 20 uA | 1.20 V | −11.59 | tt/27/3.6/1.20 | −7.41 | tt/27/3.0/1.20 | +1.18 .. +1.97 | −13.48 .. −9.28 |
| 20 uA | 2.40 V | −6.17 | ff/27/3.3/2.40 | −2.73 | tt/27/3.0/2.40 | −6.22 .. −2.67 | −3.73 .. −1.11 |
| 40 uA | 0.50 V | −14.37 | fs/−40/3.3/0.50 | −9.02 | ss/125/3.3/0.50 | +3.86 .. +4.54 | −14.76 .. −10.29 |
| 40 uA | 1.20 V | −10.84 | tt/27/3.6/1.20 | −5.39 | tt/27/3.0/1.20 | +3.68 .. +4.53 | −13.45 .. −8.78 |
| 40 uA | 2.40 V | −2.31 | ff/−40/3.3/2.40 | +1.85 | ss/125/3.3/2.40 | −2.59 .. +0.27 | −2.02 .. +0.98 |
| 80 uA | 0.50 V | −12.76 | ff/−40/3.3/0.50 | −4.27 | ss/125/3.3/0.50 | +8.46 .. +9.63 | −13.19 .. −5.51 |
| 80 uA | 1.20 V | −8.69 | tt/27/3.6/1.20 | −0.11 | ss/125/3.3/1.20 | +8.39 .. +9.66 | −12.62 .. −5.08 |
| 80 uA | 2.40 V | +6.01 | ff/−40/3.3/2.40 | +10.03 | ss/−40/3.3/2.40 | +1.20 .. +6.96 | +1.51 .. +4.92 |

Readings:

- **The per-cycle error charge of the amended cp is −15.34 to −2.73 fC at the
  2.5–20 uA codes** (204 conditions across all three held VOUT values), nearly independent of the
  trim code (the switch devices do not change with it) and shrinking in
  magnitude with VOUT, from VOUT 0.50 V (−12 to −15 fC) to VOUT 2.40 V (−2 to
  −8 fC); at 40 uA it is −14.4 to +1.9 fC and at 80 uA −12.8 to +10.0 fC. The
  largest magnitude is −15.34 fC at `mos_tt`/27 C/3.6 V, VOUT 0.50 V, where
  the 5, 10 and 20 uA codes read within 0.5 fC of it and 40 and 80 uA −14.0
  and −12.1 fC. At 80 uA and VOUT 2.40 V the intercept changes sign (+6.0 to
  +10.0 fC): the UP leg's own turn-on then dominates.
- **It is the N leg's turn-on that carries it.** Q0 UP-only is −6.5 to +9.7 fC
  (0 to +2 fC at the low codes and VOUT 0.50–1.20 V, growing with the code),
  Q0 DN-only is −17.1 to +4.9 fC (−17 to −9 fC at the low codes); the
  simultaneous intercept is close to the DN-only one there. The sum Q0_up +
  Q0_dn differs from Q0_both by −3.6 .. +10.2 fC (median −1.0): the two legs'
  transients do not superpose exactly at the 80 uA code and VOUT 0.50–1.20 V.

### What the three controls separate

Q0 of the simultaneous pulse per code and held VOUT (fC): the mean over the 17
corners for each control, then `level` = matched − ideal0 (the effect of the
idle dump level alone, on an ideal buffer) and `buffer` = actual − matched (the
change on replacing that ideal buffer, held at the same idle level, by the
real one), each as its mean and its range over the 17 corners. By construction
actual = ideal0 + level + buffer at every condition.

| code | VOUT | actual | matched | ideal0 | level | level range | buffer | buffer range |
|---|---|---|---|---|---|---|---|---|
| 2.5 uA | 0.50 V | −13.43 | −12.66 | −13.04 | +0.38 | +0.22 .. +0.66 | −0.77 | −3.43 .. +1.41 |
| 2.5 uA | 1.20 V | −10.28 | −10.41 | −10.77 | +0.36 | +0.19 .. +0.61 | +0.14 | −1.11 .. +1.27 |
| 2.5 uA | 2.40 V | −7.48 | −9.97 | −9.74 | −0.24 | −0.26 .. −0.15 | +2.49 | +1.95 .. +3.03 |
| 5 uA | 0.50 V | −13.43 | −12.41 | −12.85 | +0.44 | +0.27 .. +0.72 | −1.02 | −3.50 .. +1.12 |
| 5 uA | 1.20 V | −10.15 | −10.12 | −10.41 | +0.29 | +0.14 .. +0.53 | −0.03 | −1.27 .. +1.10 |
| 5 uA | 2.40 V | −7.20 | −9.53 | −9.25 | −0.28 | −0.31 .. −0.18 | +2.33 | +1.88 .. +2.81 |
| 10 uA | 0.50 V | −13.33 | −11.77 | −12.40 | +0.63 | +0.40 .. +0.99 | −1.56 | −3.75 .. +0.46 |
| 10 uA | 1.20 V | −9.85 | −9.43 | −9.66 | +0.23 | +0.09 .. +0.45 | −0.41 | −1.67 .. +0.74 |
| 10 uA | 2.40 V | −6.48 | −8.59 | −8.27 | −0.32 | −0.37 .. −0.22 | +2.11 | +1.77 .. +2.67 |
| 20 uA | 0.50 V | −12.91 | −10.02 | −11.27 | +1.25 | +0.99 .. +1.51 | −2.89 | −4.69 .. −1.12 |
| 20 uA | 1.20 V | −9.17 | −7.98 | −8.13 | +0.16 | +0.03 .. +0.36 | −1.20 | −2.58 .. +0.02 |
| 20 uA | 2.40 V | −4.66 | −6.57 | −6.22 | −0.35 | −0.46 .. −0.25 | +1.92 | +1.59 .. +2.84 |
| 40 uA | 0.50 V | −11.84 | −5.96 | −9.03 | +3.07 | +2.76 .. +3.73 | −5.88 | −7.42 .. −4.26 |
| 40 uA | 1.20 V | −7.72 | −5.00 | −5.04 | +0.05 | −0.07 .. +0.22 | −2.72 | −4.27 .. −1.42 |
| 40 uA | 2.40 V | +0.07 | −1.97 | −1.25 | −0.72 | −1.39 .. −0.28 | +2.04 | +1.30 .. +2.58 |
| 80 uA | 0.50 V | −9.07 | +2.49 | −4.61 | +7.10 | +6.02 .. +9.00 | −11.56 | −13.18 .. −9.72 |
| 80 uA | 1.20 V | −3.95 | +1.53 | +1.64 | −0.11 | −0.31 .. +0.02 | −5.48 | −7.06 .. −4.15 |
| 80 uA | 2.40 V | +8.11 | +6.35 | +8.04 | −1.69 | −2.48 .. −0.98 | +1.76 | +1.18 .. +2.22 |

Bounds over single conditions (`level_both_c`, `buffer_both_c` in
`decomposition.csv`):

| codes | conditions | level term (fC) | buffer term (fC) |
|---|---|---|---|
| 2.5 uA | 51 | −0.26 .. +0.66 | −3.43 .. +3.03 |
| 2.5–10 uA | 153 | −0.37 .. +0.99 | −3.75 .. +3.03 |
| 2.5–20 uA | 204 | −0.46 .. +1.51 | −4.69 .. +3.03 |
| 40 uA | 51 | −1.39 .. +3.73 | −7.42 .. +2.58 |
| 80 uA | 51 | −2.48 .. +9.00 | −13.18 .. +2.23 |

- **The dump-level term is small at the low codes and has the sign of the
  idle offset.** RECORD-006 measured the level term as −36.6 fC of its −41.3 fC
  (ideal follower with vs without the 0.937 V shift, 10 uA, nominal; VDUMP
  below VOUT, a negative term). On the amended buffer it is −0.26 to +0.66 fC
  at the 2.5 uA code and −0.46 to +1.51 fC up to 20 uA. It is positive wherever
  VDUMP idles above VOUT and negative wherever it idles below, RECORD-006's
  sign relation, at all 306 conditions (all 102 at VOUT
  0.50 V positive, all 102 at 2.40 V negative, 84 positive and 18 negative at
  1.20 V). It grows with the offset at 40–80 uA and VOUT 0.50 V (+2.76 to
  +9.00 fC, where the offset is +6.6 to +34.1 mV) and is carried by the N leg
  there: the DN-only level term is +0.22 to +8.98 fC at VOUT 0.50 V against
  under 0.03 fC for UP-only.
- **Most of the intercept is there with an ideal buffer at zero offset.**
  `ideal0`, with a stiff dump node at exactly VOUT, intercepts at −13.95 to
  +10.46 fC over the 306 conditions and at −13.95 to −5.10 fC at the 2.5–20 uA
  codes, where the actual cp reads −15.34 to −2.73 fC. Its source is not
  isolated by these controls; the steering switches' own commutation charge is
  the candidate RECORD-006 named for the same floor (−8.1 fC for its
  `ideal_dump` at 10 uA, VOUT 2.387 V; here −8.27 fC mean at 10 uA, VOUT
  2.40 V).
- **The real buffer moves the intercept by −4.69 to +3.03 fC at the 2.5–20 uA
  codes**, by held VOUT: −4.69 to +1.41 fC at 0.50 V, −2.58 to +1.27 fC at
  1.20 V and +1.59 to +3.03 fC at 2.40 V, where it offsets part of the floor.
  At 40 and 80 uA and VOUT 0.50 V it is −7.42 to −4.26 fC and −13.18 to
  −9.72 fC: the largest single term of the 80 uA intercept there, opposite in
  sign to the level term.
- **With an ideal dump node the two legs superpose.** Q0_up + Q0_dn − Q0_both
  is within −0.14 .. +0.17 fC for both ideal controls, against −3.6 ..
  +10.2 fC on the actual cp: the non-superposition named above comes with the
  real buffer.
- **Per reference cycle at the 2.5 uA code**, as a share of the actual cp's
  charge per cycle (`q_cycle_c`, UP leg, fit slope): the level term is −0.04
  to +0.09 % of T_ref at 3.5060 MHz and −0.29 to +0.65 % at 24.4058 MHz; the
  buffer term is −0.48 to +0.49 % and −3.33 to +3.38 %. The two ideal controls
  predict a static phase error of their own (`per-cycle.csv`) of 1.22–1.95 %
  (ideal0) and 1.25–1.90 % (matched) at 3.5060 MHz, and 8.49–13.60 % and
  8.72–13.25 % at 24.4058 MHz, at or above 5 % at all 51 conditions there as
  the actual cp is (6.69–14.91 %). The 5 % crossing at the smallest charge per
  cycle therefore does not depend on the buffer's level error.

- **Bias loading of the control** (disclosed, RECORD-006's named confound):
  replacing XBUF removes its supply branch and its input-pair gate load on
  VOUT. Idle `i(Vdd)` at `mos_tt`/27 C/3.3 V, VOUT 1.20 V: actual −15.6 uA
  against ideal0 −7.5 uA at 2.5 uA, −60.6 against −30.0 uA at 10 uA, −414.7
  against −240.1 uA at 80 uA; the buffer's own current is 2.2–3.2 uA per uA of
  trim code. The idle output current at 27 C is 10 fA on both decks.

### Plateau currents

The UP-leg fit slope I (dQ/dw over 1.6–6.4 ns, the current that converts a
pulse-width change into charge) is 99.99–101.11 % of the nominal code at
VOUT 0.50–1.20 V (all codes) and dips to 87.6 % at VOUT 2.40 V, 2.5 uA
(2.189 µA); the direct 6.4 ns plateau average (2.317–2.425 µA at 2.5 uA)
differs from the slope by up to 10.34 % relative to the slope at 2.5 uA
(2.41541 µA plateau, 2.189045 µA slope at `mos_tt`, 27 °C, 3.0 V, VOUT 2.40 V) and under 0.6 % at 40–80 uA.
At short pulse widths the delivered currents are not the DC trim table's:
against RECORD-009's `mm_at2p40_pct` (−0.36 .. −0.24 % at 10 uA, VOUT 2.40 V)
the up/dn mismatch from the fit slopes differs by up to 10.1 pp at 2.5 uA and
1.8 pp at 10 uA, and the mismatch from the 6.4 ns plateau by up to 2.8 pp and
1.1 pp. The switch-common nodes settle with the leg's time constant, which at
the 2.5 uA code is longer than the pulse. `per-cycle.csv` therefore normalizes
twice: by the fit slope and, in its `*_pl_*` columns, by the 6.4 ns plateau
(below).

### The error per reference cycle

Phase error (%) = −100 Q0_both / (|I_correcting| · T_ref). A deficit requires an UP
interval. An excess requires a DN interval (25 of the 306 actual conditions).
The table uses the correcting-leg fit slope. For each code and reference
frequency it gives the largest prediction
over 3 VOUT values and 17 corners, its corner (mos/T/Vdd/VOUT), then the
smallest, then how many of the 51 are at or above the 5 % criterion of
`target-spec.md` row 7's dual-lock definition. Reference endpoints are
DR-014's corner union (3.5060–24.4058 MHz) and PVT intersection
(4.3167–17.4029 MHz), and the real-divider loop's own 600 MHz / N = 64 tuple.

| Icp code | 3.5060 MHz (union floor) | 4.3167 MHz (intersection floor) | 9.3750 MHz (600 MHz, N = 64) | 17.4029 MHz (intersection ceiling) | 24.4058 MHz (union ceiling) |
|---|---|---|---|---|---|
| 2.5 uA | 2.14 (tt/27/3.6/0.50); min 0.96; ≥ 5 %: 0/51 | 2.64 (tt/27/3.6/0.50); min 1.18; 0/51 | 5.73 (tt/27/3.6/0.50); min 2.57; **7/51** | 10.63 (tt/27/3.6/0.50); min 4.77; **49/51** | **14.91** (tt/27/3.6/0.50); min 6.69; **51/51** |
| 5 uA | 1.06; min 0.45; 0/51 | 1.31; min 0.55; 0/51 | 2.84; min 1.19; 0/51 | 5.28; min 2.21; **4/51** | 7.40; min 3.10; **24/51** |
| 10 uA | 0.53; min 0.19; 0/51 | 0.65; min 0.24; 0/51 | 1.41; min 0.51; 0/51 | 2.62; min 0.95; 0/51 | 3.67; min 1.33; 0/51 |
| 20 uA | 0.26; min 0.05; 0/51 | 0.32; min 0.06; 0/51 | 0.69; min 0.13; 0/51 | 1.28; min 0.23; 0/51 | 1.80; min 0.33; 0/51 |
| 40 uA | 0.13; min −0.02; 0/51 | 0.15; min −0.02; 0/51 | 0.34; min −0.04; 0/51 | 0.62; min −0.08; 0/51 | 0.87; min −0.11; 0/51 |
| 80 uA | 0.06; min −0.04; 0/51 | 0.07; min −0.05; 0/51 | 0.15; min −0.12; 0/51 | 0.28; min −0.22; 0/51 | 0.39; min −0.31; 0/51 |

(The worst condition of every cell at the 2.5–10 uA codes is
`mos_tt`/27 C/3.6 V, VOUT 0.50 V; at 40 uA `mos_fs`/−40 C/3.3 V, VOUT 0.50 V
and at 80 uA `mos_ff`/−40 C/3.3 V, VOUT 0.50 V, where Q0 is most negative. A
negative figure means the intercept has the other sign: the loop would need a
DN lead.)

- **The requested 2.5 uA / lowest-`f_ref` case** (3.5060 MHz, the slow-bundle
  floor 445.3 MHz / 127): charge per cycle 624–717 fC, error 0.96–2.14 % of
  T_ref over the 51 conditions (1.26–1.67 % at VOUT 1.20 V, the band the
  real-divider loop settles in). At the intersection floor, 4.3167 MHz:
  1.18–2.64 %.
- **The smallest feasible charge per cycle** (fixed Icp: the highest `f_ref`,
  24.4058 MHz, the fast-bundle ceiling 1562.0 MHz / 64): 2.5 uA delivers
  89.7–103.1 fC per cycle and the error is **6.69–14.91 % of T_ref**, above
  the 5 % criterion at all 51 conditions (8.75–11.63 % at VOUT 1.20 V; 14.43 %
  worst over the 3.3 V corners alone). At 5 uA, 195–207 fC per cycle, 3.10–7.40 %
  (24 of 51 at or above 5 %). At 10 uA, 408–419 fC, 1.33–3.67 %.
- **Where the 2.5 uA code crosses 5 %**: the reference frequency at which
  I_up · 5 % / |Q0| is reached is 8.2–10.5 MHz at VOUT 0.50 V, 10.5–13.9 MHz
  at 1.20 V and 13.8–18.2 MHz at 2.40 V over the 17 corners; the 5 uA code
  crosses at 16.5–21.1, 21.1–28.6 and 29.7–39.3 MHz; the 10 uA code above
  33 MHz, outside the union.
- **Feasible tuples and holes, in the charge-error sense only** (loop
  stability and divider exactness are separate records, DR-007/DR-008 and
  row 3): with the 5 % criterion, every (Icp, `f_ref`) tuple of the union is
  inside it at 10 uA and above; the 2.5 uA code is inside it only below about
  8–18 MHz and the 5 uA code only below about 17–39 MHz, by held VOUT. The
  2.5 uA and 5 uA codes above those frequencies are the holes this campaign
  names. The 24.4058 MHz ceiling itself is not reachable at every corner
  (DR-014) and exact division at 1562 MHz is unmet (R-3, #514), so that tuple
  is infeasible for reasons of its own as well.
- **Normalizing by the 6.4 ns plateau average instead of the fit slope**
  (`phase_err_pl_pct`) changes the predicted error by a median of 1.2 %
  relative (at most 9.4 %, at one 2.5 uA condition): 1.00–2.23 % at the
  requested 2.5 uA / 3.5060 MHz case and 6.99–15.52 % at 24.4058 MHz. The
  endpoint verdicts stand (0 of 51 and 51 of 51 at or above 5 %); at the
  margins three cells move by one to three conditions (2.5 uA at 9.375 MHz:
  7 → 10 of 51; 2.5 uA at 17.4029 MHz: 49 → 50; 5 uA at 17.4029 MHz: 4 → 5).

## What this does not bound

- **Open loop, isolated pulses, VOUT held by an ideal source.** The
  normalization predicts the static phase a locked loop needs; it is not a
  closed-loop measurement, and no row-7 number is ratified from it. RECORD-006
  found its own open-loop prediction within 0.02 pp of the closed loop for
  its control and 0.12 pp for its ideal-switch variant, and 0.57 pp off for
  the variant whose lead was shortest. The commutation spikes of ±140 µA over
  about 100 ps (14 fC) would move VOUT by of order 0.1 V on the loop's 100 fF
  C2 in the real loop; this bench holds VOUT and cannot show that. The
  closed-loop static phase across PVT on this cp and the current sized divider
  is the fourth campaign of #672 and is still owed.
- **Three held-VOUT points** (0.50, 1.20, 2.40 V), not the 0.30–3.0 V output
  range; the 0.30 V and 2.70 V ends of the tracking window, where the offset
  is largest, are not measured.
- **The six original trim codes only.** The 3.75 uA and 11 uA fine codes of
  DR-007/DR-008 are not in this grid.
- **Schematic leg, systematic only.** No extraction (RECORD-013's two-leg idle
  grid has no charge-domain counterpart) and no Monte Carlo (RECORD-005 of
  `../sg13cmos5l-cp-icp-trim-mc` is the idle offset only).
- **Pulse widths 1.6–6.4 ns.** The PFD's own reset window is shorter than
  1.6 ns at some conditions; Q(w) is slightly curved there (fit residual up to
  0.18 fC at 2.5 uA, 0.94 fC at 80 uA and 2.40 V). RECORD-006's width sweep
  showed the reset window moves the error by under 0.02 pp.
- **The DC trim table is not reproduced at short pulses** (above): the fit
  slope is an effective current over 1.6–6.4 ns, not the steady-state Icp of
  RECORD-009; a loop-gain analysis should keep using RECORD-009's DC table and
  read this record only for charge per cycle.
- No spec row is edited. The 5 % figure is the existing dual-lock criterion,
  quoted, not a new bound.

## Still owed (tracked in #672)

Row 7 (static phase error) across PVT on the amended cp with the current sized
divider at the 600 MHz tuple, `mos_ss`/125 C included (#514 is related, not a
blocker); Monte Carlo on the extracted leg, which no open issue tracks. The
Monte Carlo offset (RECORD-005 of `../sg13cmos5l-cp-icp-trim-mc`) and the
post-layout idle tracking (RECORD-013 of `../sg13cmos5l-klt-pex-signoff`) are
delivered.

## Tooling, inputs, reproduction

- **Simulator:** `ngspice-47` (KLU) on the fleet worker (`/usr/local/bin/ngspice`,
  binary sha256 `b53a1e33…`); `num_threads=1`, `numdgt=12` in each unit's
  `.spiceinit` (klt reports `batch_ngspice_init_unverified` for the fleet jobs:
  the runner reports the init digest, not its application). Measurements carry
  six significant digits.
- **PDK:** `/home/ubuntu/share/pdk/ihp-sg13g2` (release install `0.3.0`,
  byte-identical to the pin, `provenance-migration.md`), verified by content
  against the committed manifests. OSDI objects: `psp103.osdi` sha256
  `2e4299c4…`, `psp103_nqs.osdi` `839b1644…`, `mosvar.osdi` `25e64a37…`.
- **Inputs (sha256):** `cp_otabuf_r2.spice` `d251fd5e…` (full value above);
  decks, requests, diff and closure under "Command"; reports above.
- **Runtime:** per unit 30.4–34.9 s (actual), 19.5–20.8 s (ideal0), 20.9–26.8 s
  (matched); per shard 5.4–6.2 min (actual), 3.6–3.8 min (ideal0), 3.9–4.8 min
  (matched). Capacity waits under "What was run".
- **Self-test:** `python3 -I ../testbench/test_gen_pulse_charge_r2.py` (stdlib
  only) passes: the pulse plan and windows, the PWL drive, the measurement
  cards against the events, the `cp_idbuf` derivation (and its refusal of the
  five-pin XBUF), the FOFS sign and scale, the 306 distinct corner ids in
  klt's spelling, the offsets file, the per-mode fit with the baseline
  correction, the reconciliation of a report against its request, and the
  collector's failure paths over a previously successful output directory (a
  missing measurement, a zero correcting current, a probe that differs from its
  grid's unit only in a plateau current).
- Repo base `7e9bc84e`.
