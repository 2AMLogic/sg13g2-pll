# RECORD-001: SG13G2 current-ratio lock detector, partial two-sign ladder and balance screen

## Scope and verdict

Issue #762, [DR-021](../../../spec/decision-records/DR-021-lock-detector-current-ratio.md).
Neither screened circuit has demonstrated full coverage. The direct ERR candidate's
release estimate comes within 0.0022 of the upper limit at 50 MHz (44 ps).
The delayed WIDE alternative already exceeds the assertion ceiling in the 24.4 MHz
screen. A settled miss for ERR has yet to be established. Hold the topology decision
under #296 until the missing measurements are available.

[trips.csv](../corners/trips.csv) enumerates 135 consumer corners × two signs at each
frequency, including every missing sign and start. The grid is five MOS sections,
three paired resistor/capacitor sections, −40/27/125 °C and 3.0/3.3/3.6 V.
Each row is one sign of the UP/DN displacement. Counts include delay availability.

| MHz | Pass | Miss | Unresolved | Missing | Ladder observations |
|---:|---:|---:|---:|---:|---|
| 3.5 | 0 | 0 | 133 | 137 | 1,080 rail and voltage measurements |
| 24.4 | 0 | 0 | 0 | 270 | none |
| 50 | 0 | 0 | 0 | 270 | none |

A missing row lacks a usable bound for at least one start. At 3.5 MHz the
assertion grades are 135 unresolved and 135 missing. Release has 4 in band,
262 unresolved and 4 missing. The four in-band release brackets are both signs
of `mos_sf_res_wcs_cap_wcs_27_3V` and `mos_ss_res_wcs_cap_wcs_27_3V`.
No row has both trips bracketed by observed IN and OUT points. The two higher
frequencies have estimates only where the balance files contain that tag.
All other tags in the grid lack even that estimate.

## Settling and grading

[ladder_raw_3p5mhz.csv](../corners/ladder_raw_3p5mhz.csv) preserves the original
measurements and historical settled bits. Replay recomputes the bits from the
printed measures. Each deck has both signs. UP leads for pos, DN for neg.
Start VWIN discharged at 0.7 V for assertion and charged at VDD − 0.5 V for
release. Pulse widths are the tested displacement plus 0.5 ns and 0.5 ns,
with 100 ps edges. Observe two consecutive two-period windows ending at
21.1429 us. LOCK below 30% throughout the final window is IN, above 70% is
OUT. A mixed final window can be one late
crossing, so it brackets nothing until a second run of a different duration is
also mixed, which establishes chatter. A longer settled run resolves it, and
the row's `note` keeps the history. For a rail to constrain a trip, the
VWIN mean must rise for IN or fall for OUT. Even a small move toward the
opposite state can precede a late transition. Equal printed means hide drift
(301 copies here). Longer runs are needed at 339 distinct widths across the grid.

At a repeated width the longest successful transient determines the rail and
drift. Conflicting IN/OUT rails are reported, equal-duration disagreements cannot
bracket a trip. The largest settled IN and smallest settled OUT bound each
trip. Zero as a lower bound represents zero pulse width when only OUT was
seen. A bracket extending to zero cannot prove the lower band edge. See
`note` for each excluded point. The steady grade requires observations on
both sides of both trips. Reach requires the upper bounds within half a period.

DR-015 Decision 3 requires 0.11–0.25 assertion and 0.18–0.37 release as
fractions of T. Both rising delays must clear 2.5 ns. Separation must reach
max(0.25 × bare, 0.25 × loaded, 0.0275 × T). The candidate adds ERR loads
XIE and XMSA. All 135 bare/loaded pairs are outstanding. Floor, separation
limit and hysteresis grades are NA at every frequency. The measured bound
on separation, where present, is independent of that limit. The previous
cell's delay table cannot qualify this circuit.

## Current-balance screen

The two partial CSVs each cover 95/135 corners per frequency (all ff, ss, tt,
14 sf, zero fs). The decks force each feedback state, clamp VWIN at the
corresponding measured Schmitt threshold and interpolate the zero of average
hold current at widths 0.12 and 0.30 T, extrapolating outside that interval.
These are positive-sign placement estimates only. They contribute zero passes.

| MHz | ERR assertion / T | ERR release / T | minimum estimated separation / T |
|---:|---:|---:|---:|
| 3.5 | 0.1717–0.1809 | 0.2825–0.3049 | 0.1106 |
| 24.4 | 0.1492–0.1794 | 0.2672–0.3428 | 0.1175 |
| 50 | 0.1348–0.1783 | 0.2556–0.3678 | 0.1205 |

At each frequency, include both signs of `mos_ss_res_wcs_cap_wcs_125_3V`
(low assertion), `mos_ss_res_bcs_cap_bcs_125_3V` (low release and closest
separation) and `mos_ff_res_wcs_cap_wcs_m40_3p6V` (high assertion and release)
in settled follow-up. Re-select extremes after filling the other 40 corners.
WIDE's 24.4 MHz assertion estimate exceeds 0.25 at 82/95 corners and release
exceeds 0.37 at 95/95. At 50 MHz the WIDE fit is degenerate when both test
pulses lie inside the delay window. Discard those extrapolations.

## Inputs and reproduction

All three jobs used the hand-written
[lock_detector_ratio](../netlist-snapshots/lock_detector_ratio.spice) at
`4ea80d447e8049861f3b1975152f33e8d29458b9`, SHA256
`cfa49ac8e559f8489e7a8ce86d9f87c38d3b2c3484d40c82fd211e8ee244512d`.
The balance decks clone the top cell twice, forcing XMPS to VDD or VSS.
For WIDE only, XIE and XMSA sense WIDE in those clones.

| Fleet job | Artifact in corners/ | Drive |
|---|---|---|
| `klt-sim-c51e1f8eaab7` | ladder_raw_3p5mhz.csv | ERR |
| `klt-sim-340c5bf82169` | balance_estimate_err_partial.csv | ERR |
| `klt-sim-6331f928fd6b` | balance_estimate_wide_partial.csv | WIDE |

All three use PDK ihp-sg13g2 revision `5cccb161f7492697cfa52eb14dc03beb00bdca9e`.
The decks select cornerMOShv.lib, cornerRES.lib and cornerCAP.lib by the
mos/res/cap columns. The [staged manifest](../corners/staged_pdk.sha256.csv)
identifies the included models and psp103, psp103_nqs, mosvar and r3_cmc
OSDI objects by SHA256. The fleet target for reproduction is ngspice-47,
as in the [window bench](../../sg13g2-lock-detector-window/records/RECORD-004-fullpvt-two-sign-trip-ladder.md).
The three original runner version reports are absent from this snapshot.
Retrieve them before relying on engine provenance. The delay submission
attempt using klt 0.9.2.dev111 stopped before upload for lack of fleet credentials.
A later 135-deck submission (`klt-sim-7a5f3525da0b`, klt 0.10.16.dev180) was
refused `batch_no_capacity` after a 600 s capacity wait and returned no results.

[Reproduction commands](../README.md) cover offline replay and request generation.
The 3.5 MHz measurements used paired ideal UP/DN pulses, which cannot observe
the REF/FB displacement of DR-015 Decision 3. They are a screen
(`method` = `IDEAL_SCREEN`), and only PFD-driven rows (`PFD_LADDER`) can grade
`pass` or a ladder `miss`. The bench builds those with `--stim pfd`; none has
been run over the grid. The balance CSVs were reduced before the reducer began
checking each averaging interval and abort messages, and their work directories
were not kept, so those checks have not been applied to them. They only place
widths. The delay builder connects design/netlist/pfd.spice to the candidate and measures
the bare step and loaded ERR-to-ERRD crossing with XNW present. REF leads FB
by 14 ns. The reducer also reports loaded minus bare in seconds. The 135
delay simulations, longer
ladders including worst-case transitions on both signs, and SG13CMOS5L remain
open. This record claims no continuous-frequency, mismatch or layout coverage.
