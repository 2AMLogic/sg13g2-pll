# RECORD-001: SG13CMOS5L `pfd` + `cp` + `loop_filter`, open-loop charge per reference cycle at one schematic corner — identical 750 ps UP/DN pulses remove 11.06 fC at 1.19 V (10.88 fC with the real detector); the charge changes sign at an FB delay of 2.15 ns, within 6 ps from a 10 ps to a 2.5 ps step; an ideal complement drive (no delay, slower edges, input-width pulse) takes 6.6 fC off it

- **Slug**: `sg13cmos5l-pfd-cp-equal-pulse-charge`
- **Issue**: #846 ("cp: test whether equal UP/DN pulses explain the reported
  2 ns phase offset"). A diagnosis of one operating point. It changes no
  design file and no spec row. Every earlier record, deck and result in `sim/`
  is untouched; this bench is new.
- **DUT**: three snapshots frozen from `design/sg13cmos5l/netlist/` at
  `94fb3361e03104fb9e0624604aea0fc6f675f15e`, each the live netlist behind a
  two-line provenance header:
  `../netlist-snapshots/pfd.spice` (sha256
  `1d60d06d65a02942d6cb9cc0f279e4ef0d030f163ccf68ad53fd22a08a702b50`),
  `../netlist-snapshots/cp.spice` (sha256
  `e6b7cdb33fc49b66995378382b73a59feb1bc1915c1ab5ae72756894ad25ce36`, the
  DR-010 Amendment 1 pump) and `../netlist-snapshots/loop_filter.spice`
  (sha256 `bf35a7f025cfd0bd77504ef944d302c0b61b1c5ee000d8d69ee120fe545bf218`).
  The generator refuses to render unless they still hash to these values.
- **Control DUT** (a diagnostic, not a design): `cp_zc`, the snapshot's
  top-level `cp` with `UPB` and `DNB` driven by zero-delay ideal inversions
  (`BUPB UPB VSS V=v(VDD,VSS)-v(UP,VSS)`, likewise `BDNB`), so each complement
  also takes its input's edges and width. `XIUP` and `XIDN`
  stay on `UP` and `DN` as loads and drive two otherwise unconnected nodes.
  `../testbench/run/decks/dut/cp_zc.spice` (sha256 `fa7504267b41…`), generated
  from the snapshot; the leaf subcircuits are the snapshot's own.
- **Decks**: 36, under `../testbench/run/decks/`, written by
  `../testbench/gen_requests.py`. `../testbench/run/units.csv` lists each
  unit's axes and deck sha256; `../testbench/run/request.json` (sha256
  `471ee396e5f2…`) is the request that ran.
- **Corner coverage**: one corner, by the issue's scope: `mos_tt` / `res_typ` /
  `cap_typ`, 27 °C, 3.3 V, ideal 10 µA bias, 9.375 MHz. No process, temperature
  or supply axis (`../corners/matrix.md`). 36 units over stimulus, starting
  `VCTRL`, FB delay, maximum step and one diagnostic pump variant; all 36 ran
  and passed.
- **PDK**: `ihp-sg13cmos5l` revision `f7bca32694fe3d58be0cc7d9df4b9f5db7161a14`
  and `ihp-sg13g2` revision `5cccb161f7492697cfa52eb14dc03beb00bdca9e`
  (`sim/README.md`'s pins). Every model card and OSDI object was staged beside
  the decks and shipped with the job; no unit resolved a file on the worker
  (`host_resolved` is empty on all 36). The 18 staged files are listed with
  their hashes in `../testbench/pinned-closure.csv`. Sixteen come from the
  submitting host's `ihp-sg13g2` release install and are, name for name and
  hash for hash, the closure of
  `../../sg13cmos5l-closed-loop-real-divider/testbench/pvt/pinned-closure.csv`
  (MOS HV and resistor cards, four OSDI objects). `cap_cmomi.lib` and
  `cap_cmomi.osdi` come from its `ihp-sg13cmos5l` install and carry the hashes
  of `../../sg13cmos5l-loop-bandwidth-pm/testbench/staged_pdk_rerun320_pinned.sha256.csv`.
  The identification rests on those hashes, not on a git checkout of either
  tree. The generator refuses any other bytes. The collector requires one
  passing report row per unit whose `include_sha256` is exactly the set of
  files that deck loads (these 18 plus its `dut/` snapshots), with these
  hashes and nothing host-resolved.
  `cap_typ` is realised by including `cap_cmomi.lib` directly: on the
  submitting host the `cap_typ` section of `cornerCAP.lib` includes that card
  and `cap_cmomf.lib`, and the DUT has no `cap_cmomf` device. That host's
  `cornerCAP.lib` was not compared with the pin.
- **Tooling**: `klt` client `0.10.19.dev196+g24795d255fd2`, fleet runner
  `0.10.0` (`runner_compatibility: match`), backend `batch`, one job
  `klt-sim-eb1dacfcb027` on a `c7i.4xlarge` spot instance with eight workers.
  `ngspice-47` on the worker (binary sha256 `e12148baf532…e741e1314`,
  `engine_version` "47" on every unit), SPARSE 1.3 solver, one thread
  (`set num_threads=1`, the `.spiceinit` klt wrote in each unit directory).
  Analysis time 5.6 to 50 s per unit; the job ran 110 s. The 0.10.0 runner
  reports neither the init lines nor a stdout hash, so the hashes in
  `../reports/units.sha256.csv` are the collector's own, taken from the
  collected files.
- **Two runs that are not evidence.** A first submission of the same 36 decks
  as five jobs waited 44 minutes on `batch_no_capacity` (shared vCPU budget),
  launched one job (`klt-sim-3a12113bdca8`, seven `complement` units) and was
  stopped; its one never-started job (`klt-sim-369dc0b583ed`) was cancelled.
  The request was then re-rendered as one job. The 36 deck hashes did not
  change, and the single job supplies every number below. Before either, one
  deck was run once with `ngspice -b` on the submitting host as a syntax
  check.

## What this measures, and why

The [original report](https://github.com/2AMLogic/sg13g2-pll/issues/846)
attributes the whole-PLL static phase of about 2 ns at 9.375 MHz to the pump:
with `UP` and `DN` pulsed together it removes about 11 fC from the filter per
reference cycle. Its probe drove the pump from the real `pfd` with REF and FB
aligned, so `UP` and `DN` were not identical (754 ps and 767 ps), and it read
the charge and the widths in different cycles.

`../../sg13cmos5l-cp-icp-trim` RECORD-010 measured the per-pulse charge of the
`cp` alone, with isolated 1.6 to 6.4 ns pulses and an ideal source holding
`VOUT`. It has no `pfd`, no filter and no pulse as short as the detector's
reset pulse. `../../sg13cmos5l-closed-loop-real-divider` RECORD-005 measured
the static phase of the closed loop. Neither compares the two short-pulse
stimuli on the same filter.

This record does that in one open-loop bench. The frozen `cp` drives the
frozen `loop_filter`; the `UP` and `DN` inputs come either from the frozen
`pfd` or from two ideal sources carrying one identical pulse card. It then
sweeps the FB delay on the `pfd` arm to find where the charge per cycle
changes sign, at three maximum time steps. Last, it compares the pump with a
matched control whose complementary switch drives are ideal. That bears on one
of the report's two suggested causes, the arrival of the true and complement
drives, but does not isolate it: the control changes the complements' edges
and width as well as their delay.

It is open loop: nothing closes the loop, `VCTRL` drifts from cycle to cycle,
and no static phase is measured here.

## Definitions

**Reference cycle.** The period is 1 / 9.375 MHz = 106.667 ns. REF slot k
(k = 1, 2, 3) starts at 20 ns + (k − 1) × 106.667 ns. Cycle k is the one-period
window that opens 5 ns before slot k: cycle 1 is 15.000 to 121.667 ns, cycle 2
is 121.667 to 228.333 ns, cycle 3 is 228.333 to 335.000 ns. These are the
windows of the original probe; its "cycle 2" figure (−10.90 fC) is this
record's cycle 2. Every table reports cycle 2: both widths, the charge and the
pre-pulse levels are read in that one cycle.

**Charge.** `Vs` is a 0 V source from the pump output `o` to the filter node
`vc`. The charge of cycle k is the integral of `i(Vs)` over the whole window,
positive into the filter. The window spans one full period, so the charge
includes whatever flows while the pump idles. The probe sits between the pump
and the filter: charge stored on the pump's own output node is on the pump
side and is not counted separately.

**Pre-pulse levels.** `VCTRL` (`v(vc)`), `XLEGP.sw` (`v(xcp.xlegp.sw)`) and
`VDUMP` (`v(xcp.vdump)`) are sampled 3 ns into the window, 2 ns before the
slot starts. The starting `VCTRL` is the `.ic` on `vc`, `o` and the filter's
internal node; the pre-pulse `VCTRL` of cycle 2 differs from it by what
cycle 1 left.

**Widths and edges.** Every width is the time between the rising and the
falling crossing of VDD/2 = 1.65 V, on `v(up)` and `v(dn)` at the pump's pins.
Edge times are 10 % to 90 % (0.33 V and 2.97 V).

**Detector stimulus.** REF and FB are ideal 0 to 3.3 V pulses with 100 ps
linear ramps and 50 % duty. "FB delay" is the delay of FB's ramp after REF's.
`UP` and `DN` are whatever the `pfd` produces.

**Ideal stimulus.** `UP` and `DN` come from two ideal sources with the same
`PULSE` card, so they are identical and simultaneous by construction. The
pulse is 750 ps between its 50 % crossings and crosses 50 % on the way up
450 ps after the slot starts. There is no `pfd` in these decks. Two edge
shapes are used, both linear:

| Shape | Rise ramp, 0–100 % | Fall ramp, 0–100 % | Flat top | Why |
|---|---|---|---|---|
| `e100` | 100 ps | 100 ps | 650 ps | a fast edge |
| `epfd` | 300 ps | 450 ps | 375 ps | the detector's own edges |

**Bias and supply.** Four ideal 10 µA sources on `IBP`, `ICP`, `IBN` and
`ICN`; one ideal 3.3 V supply; 27 °C.

**Solver.** `tran <step> <stop> 0 <step>` with the maximum step equal to the
print step (10, 5 or 2.5 ps), ngspice's default tolerances and integration
method, one thread. The 10 ps decks run three cycles; the 5 ps and 2.5 ps
decks run two.

## Results

Every number is in `../corners/`; `../corners/raw-measurements.csv` holds each
value as the deck printed it.

### Equal pulses: the detector against identical ideal pulses

Cycle 2, 10 ps maximum step (`../corners/equal-pulse.csv`). Charge is positive
into the filter.

| Start `VCTRL` (V) | Stimulus | UP width (ps) | DN width (ps) | DN − UP (ps) | Charge, cycle 2 (fC) | Minus the detector's (fC) | Pre-pulse `VCTRL` (V) | `XLEGP.sw − VDUMP` (V) |
|---|---|---|---|---|---|---|---|---|
| 0.80 | `pfd`, coincident REF and FB | 755.4 | 766.2 | +10.9 | −12.55 |  | 0.7842 | +0.472 |
| 0.80 | ideal, `e100` | 750.0 | 750.0 | +0.0 | −15.18 | −2.63 | 0.7809 | +0.476 |
| 0.80 | ideal, `epfd` | 750.0 | 750.0 | +0.0 | −12.95 | −0.40 | 0.7838 | +0.473 |
| 1.19 | `pfd`, coincident REF and FB | 754.1 | 767.3 | +13.2 | −10.88 |  | 1.1766 | +0.111 |
| 1.19 | ideal, `e100` | 750.0 | 750.0 | +0.0 | −12.42 | −1.54 | 1.1742 | +0.113 |
| 1.19 | ideal, `epfd` | 750.0 | 750.0 | +0.0 | −11.06 | −0.18 | 1.1763 | +0.111 |
| 1.65 | `pfd`, coincident REF and FB | 751.3 | 766.3 | +15.0 | −5.91 |  | 1.6427 | +0.018 |
| 1.65 | ideal, `e100` | 750.0 | 750.0 | +0.0 | −9.28 | −3.37 | 1.6383 | +0.018 |
| 1.65 | ideal, `epfd` | 750.0 | 750.0 | +0.0 | −5.85 | +0.06 | 1.6427 | +0.018 |
| 2.10 | `pfd`, coincident REF and FB | 748.9 | 763.2 | +14.3 | −3.41 |  | 2.0957 | +0.010 |
| 2.10 | ideal, `e100` | 750.0 | 750.0 | +0.0 | −7.31 | −3.91 | 2.0908 | +0.010 |
| 2.10 | ideal, `epfd` | 750.0 | 750.0 | +0.0 | −3.18 | +0.22 | 2.0960 | +0.010 |

- The pump removes charge at all four starting voltages with either stimulus.
- Identical pulses with the detector's edge shape (`epfd`) remove 12.95, 11.06,
  5.85 and 3.18 fC. The detector's own pulses remove 12.55, 10.88, 5.91 and
  3.41 fC. The two differ by −0.40 to +0.22 fC.
- The detector's `DN` is 10.9 to 15.0 ps wider than its `UP`. At 10 µA that
  width is 0.11 to 0.15 fC.
- The same 750 ps pulses with 100 ps edges (`e100`) remove 1.37 to 4.13 fC
  more than with the detector's edge shape. The charge depends on the edge
  rate of `UP` and `DN`, not on their width alone.
- `XLEGP.sw − VDUMP` before the pulse is 0.47 V at 0.80 V, 0.11 V at 1.19 V,
  0.018 V at 1.65 V and 0.010 V at 2.10 V, the same for the three stimuli to
  4 mV.
- By cycle 2 `VCTRL` is 4 to 19 mV below its starting value, because cycle 1
  removed charge too.

The three cycles of each unit (fC). Cycle 1 to cycle 2 moves by at most
0.34 fC and cycle 2 to cycle 3 by at most 0.09 fC (0.11 fC over all 27
units that run three cycles):

| Start `VCTRL` (V) | Stimulus | Cycle 1 (fC) | Cycle 2 (fC) | Cycle 3 (fC) |
|---|---|---|---|---|
| 0.80 | `pfd`, coincident REF and FB | −12.37 | −12.55 | −12.57 |
| 0.80 | ideal, `e100` | −14.84 | −15.18 | −15.27 |
| 0.80 | ideal, `epfd` | −12.74 | −12.95 | −12.98 |
| 1.19 | `pfd`, coincident REF and FB | −10.69 | −10.88 | −10.94 |
| 1.19 | ideal, `e100` | −12.24 | −12.42 | −12.48 |
| 1.19 | ideal, `epfd` | −10.86 | −11.06 | −11.12 |
| 1.65 | `pfd`, coincident REF and FB | −5.80 | −5.91 | −5.95 |
| 1.65 | ideal, `e100` | −9.34 | −9.28 | −9.37 |
| 1.65 | ideal, `epfd` | −5.70 | −5.85 | −5.86 |
| 2.10 | `pfd`, coincident REF and FB | −3.37 | −3.41 | −3.41 |
| 2.10 | ideal, `e100` | −7.24 | −7.31 | −7.32 |
| 2.10 | ideal, `epfd` | −3.18 | −3.18 | −3.21 |

The detector's pulses in cycle 2 (`../corners/units.csv`):

| Start `VCTRL` (V) | UP rise / fall, 10–90 % (ps) | DN rise / fall, 10–90 % (ps) | DN rises after UP (ps) | DN falls after UP (ps) | UP rises after REF (ps) |
|---|---|---|---|---|---|
| 0.80 | 235 / 357 | 257 / 375 | +7.5 | +18.5 | 385 |
| 1.19 | 235 / 357 | 252 / 370 | +4.5 | +17.8 | 385 |
| 1.65 | 237 / 361 | 248 / 365 | −0.1 | +14.9 | 388 |
| 2.10 | 240 / 368 | 244 / 360 | −4.3 | +10.0 | 392 |

The current through the probe has not died when a window closes. Over the
last 10 ns of cycle 2 it averages −3.07, −2.18, −1.16 and −0.67 nA on the four
detector units (−0.02 fC over those 10 ns at 1.19 V). It is inside the
integral.

### FB delay that balances the charge, at three maximum steps

Real `pfd`, starting at 1.19 V, cycle 2 (`../corners/delay-sweep.csv`,
`../corners/summary.json`):

| Max step (ps) | FB delay (ns) | UP width (ps) | DN width (ps) | Charge, cycle 2 (fC) | Charge, cycle 1 (fC) | Pre-pulse `VCTRL` (V) | `XLEGP.sw − VDUMP` (V) |
|---|---|---|---|---|---|---|---|
| 10 | 0.00 | 754.1 | 767.3 | −10.878 | −10.691 | 1.1766 | +0.111 |
| 10 | 1.00 | 1723.1 | 733.0 | −7.307 | −7.130 | 1.1809 | +0.108 |
| 10 | 2.00 | 2722.9 | 732.8 | −1.168 | −1.128 | 1.1883 | +0.103 |
| 10 | 2.25 | 2972.9 | 732.7 | +0.715 | +0.705 | 1.1905 | +0.101 |
| 5 | 0.00 | 753.5 | 766.8 | −10.877 | −10.687 | 1.1766 | +0.111 |
| 5 | 1.00 | 1722.6 | 732.5 | −7.272 | −7.099 | 1.1809 | +0.108 |
| 5 | 2.00 | 2722.4 | 732.3 | −1.136 | −1.097 | 1.1883 | +0.103 |
| 5 | 2.25 | 2972.4 | 732.2 | +0.742 | +0.733 | 1.1905 | +0.101 |
| 2.5 | 0.00 | 753.4 | 766.7 | −10.844 | −10.654 | 1.1766 | +0.111 |
| 2.5 | 1.00 | 1722.5 | 732.4 | −7.258 | −7.083 | 1.1809 | +0.108 |
| 2.5 | 2.00 | 2722.3 | 732.2 | −1.121 | −1.080 | 1.1883 | +0.103 |
| 2.5 | 2.25 | 2972.2 | 732.1 | +0.758 | +0.750 | 1.1905 | +0.101 |

| Max step (ps) | Charge at 0 ns (fC) | Minus the 10 ps value (fC) | Bracket (ns) | Zero crossing (ns) | Minus the 10 ps value (ps) | Charge per ns of delay, 0→1 / 1→2 / 2→2.25 ns (fC/ns) |
|---|---|---|---|---|---|---|
| 10 | −10.878 | +0.000 | 2.00 to 2.25 | 2.155 | +0.0 | 3.57 / 6.14 / 7.53 |
| 5 | −10.877 | +0.002 | 2.00 to 2.25 | 2.151 | −3.9 | 3.60 / 6.14 / 7.51 |
| 2.5 | −10.844 | +0.035 | 2.00 to 2.25 | 2.149 | −5.9 | 3.59 / 6.14 / 7.52 |

- The charge changes sign between 2.00 and 2.25 ns at all three steps. The
  straight line through those two points crosses zero at 2.155 ns (10 ps),
  2.151 ns (5 ps) and 2.149 ns (2.5 ps): 2.02 % of the reference period.
- From a 10 ps to a 2.5 ps step the charge at zero delay moves by 0.035 fC
  (0.3 %) and the crossing by 5.9 ps. Identical ideal `epfd` pulses at 1.19 V
  give −11.056 fC at 10 ps and −11.062 fC at 2.5 ps.
- Delay adds charge slowly. The first nanosecond of FB delay lengthens `UP`
  by 969 ps and shortens `DN` by 34 ps, which is 10.0 fC at 10 µA; it adds
  3.57 fC. The second nanosecond adds 6.14 fC, and the rate between 2.00 and
  2.25 ns is 7.53 fC/ns.
- So the balancing delay is not the removed charge divided by the pump
  current: 10.88 fC at 10 µA is 1.09 ns, and the measured crossing is
  1.98 times that.
- With FB late, `DN` is the reset pulse alone (733 ps) and `UP` is the delay
  plus 723 ps.

### Complement drive against an ideal control

The original report suggested matching the arrival of the true and
complement drives: `UP` and `DN` reach one switch of each pair directly and
the other through `inv_hv`. As drawn, the complement crosses VDD/2 this long
after its input does (cycle 2, `cp` units):

| Start `VCTRL` (V) | Drive | `UPB` falls after `UP` rises (ps) | `UPB` rises after `UP` falls (ps) | `DNB` falls after `DN` rises (ps) | `DNB` rises after `DN` falls (ps) |
|---|---|---|---|---|---|
| 0.80 | ideal, `e100` | 41.0 | 45.9 | 54.8 | 52.2 |
| 0.80 | ideal, `epfd` | 49.7 | 81.6 | 72.0 | 95.7 |
| 0.80 | `pfd`, coincident REF and FB | 51.2 | 76.5 | 76.2 | 92.7 |
| 1.19 | ideal, `e100` | 41.1 | 46.3 | 54.3 | 50.2 |
| 1.19 | ideal, `epfd` | 49.7 | 81.7 | 71.1 | 89.4 |
| 1.19 | `pfd`, coincident REF and FB | 51.2 | 76.6 | 75.4 | 85.0 |
| 1.65 | ideal, `e100` | 41.1 | 50.1 | 52.4 | 48.7 |
| 1.65 | ideal, `epfd` | 49.7 | 86.9 | 67.5 | 86.0 |
| 1.65 | `pfd`, coincident REF and FB | 51.1 | 81.8 | 70.4 | 79.9 |
| 2.10 | ideal, `e100` | 41.3 | 53.5 | 49.3 | 48.2 |
| 2.10 | ideal, `epfd` | 49.9 | 95.7 | 60.9 | 85.4 |
| 2.10 | `pfd`, coincident REF and FB | 51.1 | 90.5 | 63.2 | 79.3 |

`cp_zc` removes that delay, and it changes two other properties of the
complements. Its sources copy the input, so `UPB` and `DNB` take the edge
times and width of `UP` and `DN` in place of the inverters' own. Cycle 2, `cp`
→ `cp_zc` (`../corners/complement-waveforms.csv`; the width is that of the low
pulse at VDD/2):

| Start `VCTRL` (V) | Stimulus | `UPB` fall / rise, 10–90 % (ps) | `UPB` low width (ps) | `DNB` fall / rise, 10–90 % (ps) | `DNB` low width (ps) |
|---|---|---|---|---|---|
| 0.80 | ideal, `e100` | 34.4 / 48.3 → 80.0 / 80.0 | 754.9 → 750.0 | 45.7 / 67.5 → 80.0 / 80.0 | 747.4 → 750.0 |
| 0.80 | ideal, `epfd` | 68.4 / 102.0 → 240.0 / 360.0 | 781.9 → 750.0 | 83.9 / 132.8 → 240.0 / 360.0 | 773.7 → 750.0 |
| 0.80 | `pfd`, coincident REF and FB | 67.5 / 96.3 → 234.5 / 355.0 | 780.6 → 756.6 | 91.2 / 132.3 → 255.6 / 371.0 | 782.8 → 767.0 |
| 1.19 | ideal, `e100` | 34.5 / 47.9 → 80.0 / 80.0 | 755.2 → 750.0 | 43.4 / 64.2 → 80.0 / 80.0 | 745.9 → 750.0 |
| 1.19 | ideal, `epfd` | 68.5 / 101.5 → 240.0 / 360.0 | 782.0 → 750.0 | 80.6 / 128.1 → 240.0 / 360.0 | 768.3 → 750.0 |
| 1.19 | `pfd`, coincident REF and FB | 67.9 / 96.0 → 234.6 / 355.7 | 779.4 → 755.1 | 86.2 / 124.9 → 251.3 / 366.1 | 776.9 → 767.5 |
| 1.65 | ideal, `e100` | 37.4 / 47.1 → 80.0 / 80.0 | 759.0 → 750.0 | 39.9 / 60.8 → 80.0 / 80.0 | 746.3 → 750.0 |
| 1.65 | ideal, `epfd` | 72.4 / 98.7 → 240.0 / 360.0 | 787.2 → 750.0 | 75.4 / 121.8 → 240.0 / 360.0 | 768.5 → 750.0 |
| 1.65 | `pfd`, coincident REF and FB | 72.9 / 92.6 → 236.2 / 358.5 | 782.0 → 752.5 | 79.5 / 116.9 → 247.2 / 361.1 | 775.8 → 766.4 |
| 2.10 | ideal, `e100` | 40.8 / 49.8 → 80.0 / 80.0 | 762.2 → 750.0 | 36.0 / 56.2 → 80.0 / 80.0 | 748.9 → 750.0 |
| 2.10 | ideal, `epfd` | 77.6 / 104.0 → 240.0 / 360.0 | 795.8 → 750.0 | 71.0 / 115.1 → 240.0 / 360.0 | 774.5 → 750.0 |
| 2.10 | `pfd`, coincident REF and FB | 78.3 / 99.1 → 239.0 / 364.7 | 788.3 → 750.2 | 73.0 / 109.6 → 243.3 / 356.8 | 779.3 → 763.7 |

In `cp_zc` the complement edges are 2.7 to 3.6 times slower with `epfd`
pulses, 2.8 to 3.9 times with the detector and 1.2 to 2.3 times with `e100`.
The low pulses are 18 to 46 ps narrower with `epfd`, 9 to 38 ps narrower with
the detector, and between 12 ps narrower and 4 ps wider with `e100`. The
charge differences below are therefore the effect of the whole complement
drive (delay, edge rate and width together), not of its delay.

Each row compares `cp_zc` with the as-drawn `cp` under the same stimulus,
cycle 2, 10 ps (`../corners/complement-drive.csv`). With the ideal stimulus
the two pumps see the same `UP` and `DN` waveforms by construction. With the
detector they do not quite, and the widths are shown:

| Start `VCTRL` (V) | Stimulus | `cp` (fC) | `cp_zc` (fC) | `cp_zc` − `cp` (fC) | Share of the `cp` charge | Cycle 1: `cp` / `cp_zc` / difference (fC) | UP width, `cp` / `cp_zc` (ps) | DN width, `cp` / `cp_zc` (ps) |
|---|---|---|---|---|---|---|---|---|
| 0.80 | ideal, `e100` | −15.18 | −4.39 | +10.79 | 71 % | −14.84 / −4.39 / +10.45 | 750.0 / 750.0 | 750.0 / 750.0 |
| 0.80 | ideal, `epfd` | −12.95 | −6.37 | +6.58 | 51 % | −12.74 / −6.25 / +6.49 | 750.0 / 750.0 | 750.0 / 750.0 |
| 0.80 | `pfd`, coincident REF and FB | −12.55 | −6.02 | +6.53 | 52 % | −12.37 / −5.92 / +6.45 | 755.4 / 756.5 | 766.2 / 767.0 |
| 1.19 | ideal, `e100` | −12.42 | −2.54 | +9.88 | 80 % | −12.24 / −2.58 / +9.65 | 750.0 / 750.0 | 750.0 / 750.0 |
| 1.19 | ideal, `epfd` | −11.06 | −4.47 | +6.58 | 60 % | −10.86 / −4.40 / +6.46 | 750.0 / 750.0 | 750.0 / 750.0 |
| 1.19 | `pfd`, coincident REF and FB | −10.88 | −4.40 | +6.48 | 60 % | −10.69 / −4.32 / +6.37 | 754.1 / 755.1 | 767.3 / 767.5 |
| 1.65 | ideal, `e100` | −9.28 | −1.78 | +7.51 | 81 % | −9.34 / −1.74 / +7.61 | 750.0 / 750.0 | 750.0 / 750.0 |
| 1.65 | ideal, `epfd` | −5.85 | −1.80 | +4.05 | 69 % | −5.70 / −1.78 / +3.93 | 750.0 / 750.0 | 750.0 / 750.0 |
| 1.65 | `pfd`, coincident REF and FB | −5.91 | −1.97 | +3.95 | 67 % | −5.80 / −1.94 / +3.85 | 751.3 / 752.5 | 766.3 / 766.4 |
| 2.10 | ideal, `e100` | −7.31 | −0.53 | +6.79 | 93 % | −7.24 / −0.54 / +6.70 | 750.0 / 750.0 | 750.0 / 750.0 |
| 2.10 | ideal, `epfd` | −3.18 | −0.29 | +2.90 | 91 % | −3.18 / −0.28 / +2.90 | 750.0 / 750.0 | 750.0 / 750.0 |
| 2.10 | `pfd`, coincident REF and FB | −3.41 | −0.72 | +2.68 | 79 % | −3.37 / −0.71 / +2.66 | 748.9 / 750.1 | 763.2 / 763.7 |

- The charge depends strongly on how the complements are driven. With
  identical pulses of the detector's edge shape, the ideal complement drive
  takes 6.58, 6.58, 4.05 and 2.90 fC off the charge removed, which is 51 %,
  60 %, 69 % and 91 % of it.
- The share that belongs to the delay alone is unresolved. No unit changes the
  delay while holding the complements' edges and width, so these runs neither
  confirm nor refute the report's timing suggestion.
- With the real detector the figures are 6.53, 6.48, 3.95 and 2.68 fC (52 %
  to 79 %). In `cp_zc` the detector's `UP` is 1.1 to 1.3 ps wider and its `DN`
  0.1 to 0.8 ps wider than in `cp`. `XIUP` and `XIDN` no longer drive the
  switch gates there, so the load they put on `UP` and `DN` is not quite the
  same.
- With 100 ps edges the difference is larger, 6.79 to 10.79 fC.
- In cycle 2 the two pumps start from different `VCTRL` (at 1.19 V: 1.1766 V
  for `cp`, 1.1845 V for `cp_zc`), since cycle 1 removed different charge.
  Cycle 1 starts both from the same `VCTRL`, and its differences are within
  0.34 fC of cycle 2's.
- What `cp_zc` still removes falls with `VCTRL`: 6.37, 4.47, 1.80 and 0.29 fC
  with `epfd` pulses; 6.02, 4.40, 1.97 and 0.72 fC with the detector. Over the
  same four voltages `XLEGP.sw − VDUMP` falls from 0.47 V to 0.010 V. This
  record did not test the UP leg, so that is a correlation and no more.

### Comparison with the original report

| Quantity | Original report | This record |
|---|---|---|
| Charge per cycle, detector, REF and FB aligned, 1.19 V | −10.9 fC (its cycle-2 reading −10.90 fC) | −10.88 fC (10 ps), −10.84 fC (2.5 ps) |
| `UP` / `DN` widths in that run | 754 / 767 ps, read one cycle after the charge | 754.1 / 767.3 ps, in the same cycle as the charge |
| Same, identical `UP` and `DN` | not measured | −11.06 fC (`epfd`), −12.42 fC (`e100`) |
| Detector at 0.80 / 1.65 / 2.10 V | −12.5 / −6.0 / −3.5 fC | −12.55 / −5.91 / −3.41 fC; identical `epfd` pulses −12.95 / −5.85 / −3.18 fC |
| FB delay for zero charge, 1.19 V | 2.15 ns, interpolated | bracket 2.00 to 2.25 ns; 2.155 ns (10 ps), 2.149 ns (2.5 ps) |
| First nanosecond of extra `UP` | +3.6 fC | +3.57 fC (10 ps), +3.59 fC (2.5 ps) |
| Rate near the crossing | 7.6 µA | 7.53 fC/ns between 2.00 and 2.25 ns |
| Ideal zero-delay inversion, detector, 1.19 V | −5.2 fC, inverters replaced | −4.40 fC, inverters kept as loads; −4.47 fC with identical `epfd` pulses |
| `XLEGP.sw − VDUMP` at 0.80 / 1.19 / 1.65 V | 0.47 / 0.11 / 0.02 V | 0.472 / 0.111 / 0.018 V, and 0.010 V at 2.10 V |

The original report's open-loop figures are reproduced. Its ideal-bias and
ideal-`VDUMP`-buffer rows and its closed-loop runs were not repeated.

Against the earlier records: `../../sg13cmos5l-cp-icp-trim` RECORD-010's
nominal 10 µA, 1.20 V isolated-pulse fit has an intercept of −10.10 fC and
predicts 0.940 % of this reference period (the `lock_point` row of its
`corners/pulse-r2/per-cycle.csv`). The intercept is close to the
charge measured here at 1.19 V. The prediction divides it by the full pump
current; the delay sweep above shows why the loop needs about twice that
delay. `../../sg13cmos5l-closed-loop-real-divider` RECORD-005 measured
1.845 % (1.97 ns) at nominal in the closed loop, and this open-loop bench
crosses zero at 2.02 % (2.15 ns).

## Recommendation

1. **The reported charge is real and is the pump's.** Identical `UP` and `DN`
   pulses remove the same charge as the detector's to within 0.4 fC at all
   four voltages. The detector's 11 to 15 ps of extra `DN` width is worth
   0.11 to 0.15 fC at 10 µA.
2. **The 2.15 ns balancing delay holds at a finer step.** It moves 5.9 ps
   between a 10 ps and a 2.5 ps maximum step.
3. **A pump change is worth pursuing as a scoped design study of the
   complement drive. This evidence does not make it a blocker.**
   - For: an ideal complement drive takes off 60 % of the charge at 1.19 V
     (6.5 of 11 fC) and at least half of it at every voltage tested, with
     identical pulses and with the real detector alike.
   - Against: the static phase is inside the 5 % criterion of
     `spec/target-spec.md` R-2 at every locked condition RECORD-005 measured
     (at most 2.264 %). `cp_zc` is an ideal control, so a real circuit will
     recover less. It leaves 4.4 fC at 1.19 V and 6.0 to 6.4 fC at 0.80 V.
   - Not known: which property of the complement drive matters. `cp_zc`
     changes delay, edge rate and width together. A study should separate
     them first, starting with a control that removes the delay and keeps the
     inverters' edges and width; matching arrival times alone is not shown to
     recover any stated part of the 6.5 fC.
   - Not known: the delay that balances `cp_zc` was not measured, so this
     record does not say how much static phase such a change would remove.
4. **If a change is tried**, this bench is its first acceptance test (the
   equal-pulse charge over the four voltages and the delay sweep), ahead of
   RECORD-010's PVT grid and any closed-loop run. The low-voltage behaviour
   of the UP leg is an untested candidate for what remains.

No spec row is proposed or changed.

## What this does not bound

- One corner, schematic, ideal bias and supply. No PVT, no mismatch, no
  extracted netlist.
- Open loop. No static phase is measured. `VCTRL` drifts between cycles, so
  cycle 2 does not start at the stated starting voltage: it starts 4 to
  19 mV below it in the equal-pulse units, between 0.5 mV above and 14 mV
  below it in the delay sweep, and 0.4 to 8 mV below it with `cp_zc`.
- Nothing loads `VCTRL` but the filter and the pump: no `vco` input.
- The probe sits between the pump and the filter. Charge on the pump's own
  output node is on the pump side of it.
- The zero crossing is a straight line across a 0.25 ns bracket in which the
  rate is still rising (6.14 fC/ns before it, 7.53 fC/ns inside it).
- Only the complement drive was varied, and only as a whole. Its delay, edge
  rate and width were not separated. The UP leg at low `VCTRL`, the dump
  buffer and the bias pins were not tested.
- `cp_zc` drives the switch complements from ideal sources with the input's
  own edge shape and width. It is not a circuit that can be drawn.
- Only the maximum step was varied. Tolerances and the integration method
  are ngspice's defaults; the 5 ps and 2.5 ps decks cover two cycles.
- `cap_typ` rests on `cap_cmomi.lib` alone (see PDK above).

## Command

From the repository root, with `PDK_ROOT` the parent of the two PDK trees
(`sim/README.md`, "Cold start"):

```bash
B=sim/sg13cmos5l-pfd-cp-equal-pulse-charge
out=$(mktemp -d)

# 1. render the 36 decks and the request, stage and hash-check the models
python3 -I $B/testbench/gen_requests.py --outdir "$out/run" --pdk-root "$PDK_ROOT"
python3 -I $B/testbench/gen_requests.py --check     # committed run/ == a fresh render

# 2. run on the batch fleet (one job, 36 decks)
klt sim "$out/run/request.json" --backend batch --wait-for-capacity 600 \
    -o "$out/units" --report-out "$out/report.json"

# 3. copy the report and each unit's stdout into reports/, derive corners/
python3 -I $B/testbench/collect.py harvest --report "$out/report.json" --outdir "$out/units"
python3 -I $B/testbench/collect.py tables
```

Offline, from the committed files alone:

```bash
python3 -I $B/testbench/collect.py --check     # corners/ == a fresh derivation from reports/
python3 -B $B/testbench/test_equal_pulse.py
```

One deck also runs without klt, from the rendered directory, because every
path in it is relative to the deck: `(cd "$out/run/decks" && ngspice -b
pfd_v1p19_d0p00_t10.sp)`.
