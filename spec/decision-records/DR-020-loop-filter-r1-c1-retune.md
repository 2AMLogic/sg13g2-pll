# DR-020: joint R1/C1 retune of `loop_filter` to hold row 6a at band 00, f_ref = 4.5 MHz

- **Status**: proposed
- **Date**: 2026-12-29
- **Decided by**: Builder agent, issue #334

## Context

On the replacement PDK tree DR-008's `fast` point fails row 6a: PM 43.490 deg
with the DR-010 Amendment 1 pump
([RECORD-011](../../sim/sg13cmos5l-loop-bandwidth-pm/records/RECORD-011-amended-cp-pm.md)),
44.345 deg with no pump at all
([RECORD-010](../../sim/sg13cmos5l-loop-bandwidth-pm/records/RECORD-010-issue330-fast-slow-anchor-offset-cause.md)),
while `slow` sits within 0.2 % of the 450 kHz ceiling. Evidence for this
decision:
[RECORD-012](../../sim/sg13cmos5l-loop-bandwidth-pm/records/RECORD-012-issue334-joint-r1-c1-c2-retune.md).

## Decision

Retune `loop_filter` to:

| Element | From | To |
|---|---|---|
| `XR1` (`rppd`, R1) | `w=0.6u l=810u` | `w=0.6u l=770u` |
| `XC1` (`cap_cmomi`, C1) | `w=40u l=40u` | `w=40u l=48u` |
| `XC2` (`cap_cmomi`, C2) | `w=10u l=10u` | unchanged |

Other `cap_cmomi` parameters, the DR-007 (3.75 uA) and DR-008 (11 uA) trim
codes, DR-007, DR-008 and row 6a are unchanged.

Measured, amended pump on VCTRL, 0.3 to 2.9 V (pre-layout):

| Point | min PM (deg) | max f_c (Hz) |
|---|---|---|
| DR-008 `fast`, -40 C | 46.133 (margin 1.133) | 338849 |
| DR-008 `typ`, 27 C | 51.130 | 363470 |
| DR-008 `slow`, 125 C | 56.557 | 427599 (5.0 % under 450 kHz) |
| DR-007 `slow`, 125 C | 53.525 | 349616 |

## Alternatives considered

- **Pump VOUT capacitance reduction alone**: with the pump removed `fast` PM is
  44.345 deg, still below 45.
- **Trim recentring alone**: at 11 uA the unloaded `slow` f_c is already
  451.93 kHz; raising Icp for `fast` PM raises it further.
- **R1 alone** (`l` = 730 to 770 um): lowers `fast` PM (41.9 deg at 770 um).
- **C2 alone** (`l` = 8 or 12 um): `fast` PM 44.23 / 42.41 deg.
- **C1 alone** (`l` = 44 um): passes (45.70 deg, 447815 Hz unloaded `slow`), but
  only 0.5 % under the ceiling.
- **`l` = 750 um / C1 `l` = 52 um**: more margin on both (46.77 deg, 419.7 kHz
  in the coarse scan) for a further 4 um of C1 length; not needed to pass.

## Consequences

- Files a follow-up change must edit (not edited here):
  `design/sg13cmos5l/loop_filter.sch` and
  `design/sg13cmos5l/netlist/loop_filter.spice` (regenerate with
  `klt netlist`). Sim snapshots and benches that freeze the old geometry stay
  as history; new runs need a new snapshot.
- C1 area grows by about 20 % (320 um^2 of drawn `w*l`); R1 shortens by 40 um.
- Records that used the 810/40/10 filter (loop PM, `loop-filter-momcap`,
  closed-loop lock) do not describe the retuned filter. MOM-cap band,
  mismatch, supply, PEX and lock behaviour are not evaluated at the new values.
- The operating points (Kvco, fvco, N, Icp) are those of RECORD-002 to 004,
  measured on the previous PDK tree and not re-measured.
- **28 of RECORD-002's 30 (band, interval, f_ref) tuples are unchecked at the
  new values** (fleet capacity; see RECORD-012). This decision closes only band
  00, f_ref = 4.5 MHz. Run the committed `tuples` request before editing the
  schematic; a failing tuple would need a different trim code or a new record.
