# DR-023: record high-code SG13CMOS5L `cp` mismatch and compliance as characterization

- **Status**: proposed
- **Date**: 2026-12-29
- **Decided by**: Builder agent, issue #764. The choice between
  characterization and a requirement was auto-selected under `--yolo`
  (80% confidence, round `decide-20261229T1805Z`, recorded on issue #764).
  It is **not** an operator ruling and not a ratification.

## Context

A sweep in the sibling repo (`2AMLogic/sg13cmos5l-pll`,
[record `20261228-231800-ce4b8a0`](https://github.com/2AMLogic/sg13cmos5l-pll/blob/9170b160fecd59cd1263c4e782ba8fcb8301568a/sim/sg13cmos5l-bias-trim/records/20261228-231800-ce4b8a0.md),
data in [`cp.csv`](https://github.com/2AMLogic/sg13cmos5l-pll/blob/9170b160fecd59cd1263c4e782ba8fcb8301568a/sim/sg13cmos5l-bias-trim/corners/20261228-231800-ce4b8a0/cp.csv))
found that static up/dn mismatch and current compliance of this repo's `cp`
(`design/sg13cmos5l/`, revision `ed38c28`) degrade at the highest trim codes.
R-12 has no limit that applies to this.

Conditions of the measurement:

- schematic-level DC; neither the pump nor its bias is extracted;
- `bias_trim` driving `cp`, with an ideal 10 uA reference into `bias_trim`;
- 135 PVT points (5 MOS × 3 resistor corners × -40/27/125 C ×
  3.0/3.3/3.6 V), 21 control voltages from 0.3 V to VDD - 0.4 V;
- no random mismatch in the DC grid;
- PDK IHP-Open-PDK `f7bca326`.

Two claims of that record (startup, code ordering under mismatch) were later
withdrawn and re-run. Neither concerns the DC grid used here.

Mismatch is `(Iup - Idn) / mean(Iup, Idn)`, signed value of largest
magnitude over the grid. The window is where **both** leg currents stay
within ±10% of the code's nominal at every PVT point. The ±10% is the
bench's reporting band, not a limit.

| Code | Nominal | Worst mismatch, full sweep | Worst mismatch, VOUT >= 0.9 V | Common per-leg ±10% window |
|---|---:|---:|---:|---|
| 5 | 20 uA | +7.298% | -1.565% | 0.300 V to VDD - 0.400 V |
| 6 | 40 uA | +14.450% | -4.397% | 0.445 V to VDD - 0.400 V |
| 7 | 80 uA | +27.807% | -17.272% | 0.590 V to VDD - 0.545 V |

The code 6 and 7 full-sweep mismatch extremes are both at `ss` / `res_bcs`,
125 C, 3.0 V; code 5's is at `ss` / `res_typ`, 125 C, 3.6 V. The windows stop
at sampled points, and VDD - 0.400 V is the top of the sweep.

## Decision

1. **The behaviour above is characterization.** No mismatch limit, per-leg
   current limit or control-voltage window is added to the spec, and the
   result grades nothing as pass or fail. No ratified or proposed bound
   changes.
2. **R-12 stays open** for whether any `cp` mismatch limit must exist for T1.
   This record covers only the high-code behaviour.
3. **The question reopens** if any of these happens:
   - a required operating point uses code 6 or 7 (or, for mismatch, code 5)
     over a control-voltage range that reaches the degraded region;
   - a system requirement or measurement (reference spur, row 10; static
     phase offset against the lock-detector window, row 16; lock or phase
     error, row 7) shows that a `cp` limit is needed there;
   - extracted or closed-loop results, or a change to `cp` or its bias,
     show materially worse behaviour than the table.

   A reopened limit must state its codes, VCTRL and PVT envelope and the
   system metric it derives from, and keep static up/dn mismatch separate
   from per-leg current error.

## Alternatives considered

- **Derive a requirement at the highest codes now** — not chosen. The sweep
  shows no PLL-level effect, and the operating envelope that would bind a
  limit is not defined.
- **Set the limit at the measured values** — rejected. Where a sweep ends is
  not where a requirement starts (DR-013).

## Consequences

- No new simulation, circuit change or grading change follows.
- The effect on the operating PLL is **not established**, in either
  direction. DR-013's closed-loop mismatch span (about ±12%) was measured on
  a different deck and is narrower than the +14.450% and +27.807% extremes,
  so it does not cover them.
- The sweep does not show how much of the edge behaviour comes from the pump
  and how much from the bias. That needs real and ideal bias compared over
  the same VOUT sweep.
- The pre-layout 30-tuple scan of the current filter
  (`sim/sg13cmos5l-loop-bandwidth-pm/corners/results_resized.csv`) has no
  tuple meeting both bandwidth criteria at 40 or 80 uA, and DR-022's entries
  use 3.75 and 5 uA. This is partial coverage, not a proof that codes 6 and 7
  are unused; a trim table that selects them triggers Decision 3.
- The data stays in the sibling repo, linked at a fixed commit.
