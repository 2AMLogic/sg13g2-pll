# SG13G2 current-ratio lock detector (#762)

[RECORD-001](records/RECORD-001-ratio-current-screen.md) grades the available
measurements. [RECORD-002](records/RECORD-002-delay-balance-pfd.md) adds the
delay pairs, more estimates and a partial PFD-driven ladder
([combined grades](corners/trips_pfd_delay.csv)). [DR-021](../../spec/decision-records/DR-021-lock-detector-current-ratio.md)
proposes the mechanism and leaves qualification open.
[RECORD-003](records/RECORD-003-settling-rule-50mhz-near.md) replaces the
settling rule and adds PFD points; its grades are
[trips_pfd_bounded.csv](corners/trips_pfd_bounded.csv). The
[810-row table](corners/trips.csv) covers the expected grid. Missing denotes
an absent trip observation for at least one start. Estimates only place widths.

[RECORD-004](records/RECORD-004-cold-pfd-trajectories.md) checks the drive on
every simulated clock cycle of its cold-corner runs. Its [trip table](corners/sustained/trips.csv)
contains measured bounds, matched delays and a reason for every gap. The last
two columns preserve RECORD-003's provisional verdict and notes for the same
frequency, PVT and sign.

[RECORD-005](records/RECORD-005-hot-ss-50mhz-pfd.md) adds drive-verified 50 MHz
runs at the two 125 °C, 3.0 V SS corners. Its
[combined grid](corners/sustained-hot50/trips.csv) applies the RECORD-004 rule to
both sets of traces and supersedes the RECORD-004 table. A
[screening table](corners/sustained-hot50/observations_flat.csv) notes flat tails;
it grades no trip.

[RECORD-006](records/RECORD-006-hot-ss-gear-pfd.md) adds 24.4 and 50 MHz runs
at the same corners with `--gear --pwl --trtol 1`. Its
[grid](corners/sustained-hot-gear/trips.csv) applies the same rule to all three
sets of traces and supersedes the RECORD-005 table. The `a_grade` and
`d_grade` columns report the band criterion. RECORD-006 also applies
DR-015's 1% width limit to the bracket counts and identifies the mixed-settings
assertion bracket at hot `res_wcs`, 50 MHz, REF leading.

[RECORD-007](records/RECORD-007-cold-extremum-corner-coverage.md) adds the cold
FF extremum at 24.4 and 50 MHz and 24.4 MHz runs at 28 further corners. Its
[grid](corners/sustained-gear-r7/trips.csv) applies the same rule to all four
sets of traces and supersedes the RECORD-006 table. Replay it with:

```bash
mkdir -p W
(cat corners/sustained/checkpoints.csv
 for d in sustained-hot50 sustained-hot-gear sustained-gear-r7; do
   gzip -dc corners/$d/checkpoints.csv.gz | tail -n +2
 done) > W/all.csv
python3 -B testbench/sustained.py replay W/all.csv W/points.csv W/trips.csv
cmp W/points.csv corners/sustained-gear-r7/observations.csv
cmp W/trips.csv corners/sustained-gear-r7/trips.csv
```

The RECORD-006 grid replays with:

```bash
mkdir -p W
(cat corners/sustained/checkpoints.csv
 gzip -dc corners/sustained-hot50/checkpoints.csv.gz | tail -n +2
 gzip -dc corners/sustained-hot-gear/checkpoints.csv.gz | tail -n +2) > W/all.csv
python3 -B testbench/sustained.py replay W/all.csv W/points.csv W/trips.csv
cmp W/points.csv corners/sustained-hot-gear/observations.csv
cmp W/trips.csv corners/sustained-hot-gear/trips.csv
```

To rebuild these decks, follow the hot-corner sequence below with
`corners/sustained-hot-gear/requests-and-receipts.tar.xz` (`tar -xJf`), job names
`bcs50`, `wcs50`, `m24`, `f24` and `f50`, frequency `24.4e6` for `m24` and `f24`,
and the extra flags `--gear --pwl --trtol 1`.

The RECORD-007 archive (`corners/sustained-gear-r7/`) follows the same sequence
and flags. Its job names and purposes are in the record; `c50*` and `h50` use
`50e6`, the others `24.4e6`, `g*` and `k*` omit `--split-signs`, and `q*` use
`--timeout 3000` (the others 3450).

[RECORD-008](records/RECORD-008-24mhz-corner-coverage.md) adds 24.4 MHz runs at
77 further corners. Its [grid](corners/sustained-grid24/trips.csv) supersedes the
RECORD-007 table. Replay it with:

```bash
mkdir -p W
(cat corners/sustained/checkpoints.csv
 for d in sustained-hot50 sustained-hot-gear sustained-gear-r7 sustained-grid24; do
   gzip -dc corners/$d/checkpoints.csv.gz | tail -n +2
 done) > W/all.csv
python3 -B testbench/sustained.py replay W/all.csv W/points.csv W/trips.csv
cmp W/points.csv corners/sustained-grid24/observations.csv
cmp W/trips.csv corners/sustained-grid24/trips.csv
```

Its archive holds jobs `n00`-`n12` and `n22`-`n34`, each with `points.csv` for
`ladder-build --points` at `24.4e6` and the flags `--stim pfd --trace --gear
--pwl --trtol 1 --timeout 3450`.

[RECORD-009](records/RECORD-009-24mhz-gaps-and-longer-runs.md) adds 24.4 MHz
first attempts, bracket-gap widths and 120 µs runs. Its
[grid](corners/sustained-grid24b/trips.csv) supersedes the RECORD-008 table.
Replay it with:

```bash
mkdir -p W
(cat corners/sustained/checkpoints.csv
 for d in sustained-hot50 sustained-hot-gear sustained-gear-r7 sustained-grid24 sustained-grid24b; do
   gzip -dc corners/$d/checkpoints.csv.gz | tail -n +2
 done) > W/all.csv
python3 -B testbench/sustained.py replay W/all.csv W/points.csv W/trips.csv
cmp W/points.csv corners/sustained-grid24b/observations.csv
cmp W/trips.csv corners/sustained-grid24b/trips.csv
```

Its archive holds jobs `n00`-`n06`, `f00`-`f04` and `l00`-`l05`, each with
`points.csv` for `ladder-build --points` at `24.4e6` and the flags `--stim pfd
--trace --gear --pwl --trtol 1 --timeout 3450`.

[RECORD-010](records/RECORD-010-3mhz5-first-attempts.md) adds 3.5 MHz first
attempts and the last 24.4 MHz corners. Its
[grid](corners/sustained-grid3p5/trips.csv) supersedes the RECORD-009 table.
Replay it with:

```bash
mkdir -p W
(cat corners/sustained/checkpoints.csv
 for d in sustained-hot50 sustained-hot-gear sustained-gear-r7 sustained-grid24 sustained-grid24b sustained-grid3p5; do
   gzip -dc corners/$d/checkpoints.csv.gz | tail -n +2
 done) > W/all.csv
python3 -B testbench/sustained.py replay W/all.csv W/points.csv W/trips.csv
cmp W/points.csv corners/sustained-grid3p5/observations.csv
cmp W/trips.csv corners/sustained-grid3p5/trips.csv
```

Its archive holds jobs `m00`-`m01` (`24.4e6`), `s00`, `s01`, `s03`, `s05` and
`b00`-`b06` (`3.5e6`), each with `points.csv` for `ladder-build --points` and the
flags `--stim pfd --trace --gear --pwl --trtol 1`. The deck timeouts are in the
record.

[RECORD-011](records/RECORD-011-50mhz-first-attempts.md) adds 50 MHz first
attempts. Its [grid](corners/sustained-grid50/trips.csv) supersedes the
RECORD-010 table. Replay it with:

```bash
mkdir -p W
(cat corners/sustained/checkpoints.csv
 for d in sustained-hot50 sustained-hot-gear sustained-gear-r7 sustained-grid24 sustained-grid24b sustained-grid3p5 sustained-grid50; do
   gzip -dc corners/$d/checkpoints.csv.gz | tail -n +2
 done) > W/all.csv
python3 -B testbench/sustained.py replay W/all.csv W/points.csv W/trips.csv
cmp W/points.csv corners/sustained-grid50/observations.csv
cmp W/trips.csv corners/sustained-grid50/trips.csv
```

Its archive holds jobs `a00`-`a16` and `d00`-`d16` without `d08`, each with
`points.csv` for `ladder-build --points` at `50e6` and the flags `--stim pfd
--trace --gear --pwl --trtol 1 --split-signs --timeout 1750`.

[RECORD-012](records/RECORD-012-switched-side-coverage.md) adds widths for the
rows that lacked an endpoint and a screen of how close to a trip the settling
rule can confirm a non-switching copy. Its
[grid](corners/sustained-cover50/trips.csv) supersedes the RECORD-011 table.
Replay the grid and the screen with:

```bash
mkdir -p W
(cat corners/sustained/checkpoints.csv
 for d in sustained-hot50 sustained-hot-gear sustained-gear-r7 sustained-grid24 sustained-grid24b sustained-grid3p5 sustained-grid50 sustained-cover50; do
   gzip -dc corners/$d/checkpoints.csv.gz | tail -n +2
 done) > W/all.csv
python3 -B testbench/sustained.py replay W/all.csv W/points.csv W/trips.csv
cmp W/points.csv corners/sustained-cover50/observations.csv
cmp W/trips.csv corners/sustained-cover50/trips.csv
python3 -B testbench/settle_reach.py W/all.csv W/reach.csv
cmp W/reach.csv corners/sustained-cover50/settle_reach.csv
```

Its archive holds jobs `a00`-`a02` (`24.4e6`), `b00`-`b01` (`3.5e6`),
`c00`-`c20` without `c11` (`50e6`), `p00`-`p03` (`24.4e6`), `q00`-`q04`
(`50e6`) and `r00` (`3.5e6`), each with `points.csv` for `ladder-build
--points` and the flags `--stim pfd --trace --gear --pwl --trtol 1
--split-signs`. The deck timeouts are in the record.

[RECORD-013](records/RECORD-013-missing-rows-and-cycle-calls.md) adds runs for
the rows that graded missing and 3.5 MHz release widths, and evaluates the
moving-away call at every cycle boundary of a monotone final dwell
(`--cycle-calls`). Its [grid](corners/sustained-r13/trips.csv) supersedes the
RECORD-012 table. The [same checkpoints under the RECORD-004 calls](corners/sustained-r13/trips_checkpoint_calls.csv)
and the [fields that differ](corners/sustained-r13/cycle_call_changes.csv) are
published beside it. The default replay is unchanged, so every command above
still reproduces its table. Replay both grids, their differences and the
[prefix check](corners/sustained-r13/prefix_check.csv) with:

```bash
mkdir -p W
(cat corners/sustained/checkpoints.csv
 for d in sustained-hot50 sustained-hot-gear sustained-gear-r7 sustained-grid24 sustained-grid24b sustained-grid3p5 sustained-grid50 sustained-cover50 sustained-r13; do
   gzip -dc corners/$d/checkpoints.csv.gz | tail -n +2
 done) > W/all.csv
python3 -B testbench/sustained.py replay W/all.csv W/points.csv W/trips.csv --cycle-calls
cmp W/points.csv corners/sustained-r13/observations.csv
cmp W/trips.csv corners/sustained-r13/trips.csv
python3 -B testbench/sustained.py replay W/all.csv W/points_old.csv W/trips_old.csv
cmp W/trips_old.csv corners/sustained-r13/trips_checkpoint_calls.csv
python3 -B testbench/sustained.py changes W/trips_old.csv W/trips.csv W/changes.csv
cmp W/changes.csv corners/sustained-r13/cycle_call_changes.csv
python3 -B testbench/prefix_check.py W/all.csv W/prefix.csv
cmp W/prefix.csv corners/sustained-r13/prefix_check.csv
```

The prefix check cuts every completed trace at each checkpoint boundary, grades
the prefix and compares a settled call with the cycles recorded after the cut.
A completed trace that is short, conflicting or inconsistent stops it with an
error. It takes one to two minutes and grades no trip.

Its archive holds jobs `c11` and `t00`-`t02` (`50e6`), `h00`, `e00`, `e01`, `e03` and `e04`
(`3.5e6`), each with `points.csv` for `ladder-build --points` and the flags
`--stim pfd --trace --pwl --trtol 1 --split-signs`. Jobs `t00`-`t02` use the
trapezoidal default; the others add `--gear`. The deck timeouts are in the
record. [unlaunched_points.csv](corners/sustained-r13/unlaunched_points.csv)
lists the planned 3.5 MHz widths that did not run, with a header row and the
job name in front.

[RECORD-014](records/RECORD-014-checkpoint-drift-call-and-unlaunched-widths.md)
runs those 3.5 MHz widths and 50 MHz widths at three worst corners. It also
resolves the bounded test's drift over a whole checkpoint where adjacent VWIN
means show none (`--checkpoint-drift`). Its [grid](corners/sustained-r14/trips.csv)
supersedes the RECORD-013 table. The [same checkpoints under the RECORD-013 calls](corners/sustained-r14/trips_record013_calls.csv)
and the [fields that differ](corners/sustained-r14/checkpoint_drift_changes.csv)
are published beside it. A final margin that depends on checkpoint drift
requires a measured decay and 40 µs of bounded confirmation. Opposing settled
rails at one width exclude it from both bounds regardless of run length.
Every command above still reproduces its table. To replay both grids, their
differences, the [prefix check](corners/sustained-r14/prefix_check.csv), the
[margin screen](corners/sustained-r14/margin_screen.csv) and the
[reach screen](corners/sustained-r14/settle_reach.csv), run these commands.

```bash
mkdir -p W
(cat corners/sustained/checkpoints.csv
 for d in sustained-hot50 sustained-hot-gear sustained-gear-r7 sustained-grid24 sustained-grid24b sustained-grid3p5 sustained-grid50 sustained-cover50 sustained-r13 sustained-r14; do
   gzip -dc corners/$d/checkpoints.csv.gz | tail -n +2
 done) > W/all.csv
python3 -B testbench/sustained.py replay W/all.csv W/points.csv W/trips.csv --cycle-calls --checkpoint-drift
cmp W/points.csv corners/sustained-r14/observations.csv
cmp W/trips.csv corners/sustained-r14/trips.csv
python3 -B testbench/sustained.py replay W/all.csv W/points_old.csv W/trips_old.csv --cycle-calls
cmp W/trips_old.csv corners/sustained-r14/trips_record013_calls.csv
python3 -B testbench/sustained.py changes W/trips_old.csv W/trips.csv W/changes.csv
cmp W/changes.csv corners/sustained-r14/checkpoint_drift_changes.csv
python3 -B testbench/prefix_check.py W/all.csv W/prefix.csv --checkpoint-drift
cmp W/prefix.csv corners/sustained-r14/prefix_check.csv
python3 -B testbench/margin_screen.py W/all.csv W/margin.csv
cmp W/margin.csv corners/sustained-r14/margin_screen.csv
python3 -B testbench/settle_reach.py W/all.csv W/reach.csv --checkpoint-drift
cmp W/reach.csv corners/sustained-r14/settle_reach.csv
```

Replay without either option gives the grid under the RECORD-004 calls alone.
The margin screen applies the checkpoint-drift margin test, without its 40 µs
confirmation, to every checkpoint at which a copy is still on its starting
rail, and reports whether the copy left that rail later. Like the prefix check
it grades no trip. The two together take three to four minutes.

Its archive holds jobs `e02`, `e05`, `e06` and `e07` (`3.5e6`) and `w00`
(`50e6`), each with `points.csv` for `ladder-build --points` and the flags
`--stim pfd --trace --gear --pwl --trtol 1 --split-signs`. The deck timeouts
are in the record.

[RECORD-015](records/RECORD-015-50mhz-continuation-reruns.md) repeats, for
longer, the 50 MHz widths that held their rail in RECORD-011 and RECORD-012
and ended before the settling rule had 40 µs of confirming continuation. Its
[grid](corners/sustained-r15/trips.csv) supersedes the RECORD-014 table and
uses the same three sets of calls. The [same checkpoints under the RECORD-013 calls](corners/sustained-r15/trips_record013_calls.csv),
the [fields that differ](corners/sustained-r15/checkpoint_drift_changes.csv)
and the [fields that the new runs changed](corners/sustained-r15/new_run_changes.csv)
in the RECORD-014 grid are published beside it. No rule changed, so every
command above still reproduces its table.

`testbench/continuation_screen.py` placed the reruns. For each copy that is
open only for want of continuation, it appends whole checkpoints that repeat
the last recorded VWIN mean and LOCK rail until the settling rule settles the
trace, and regrades the grid with those assumed continuations. It is a forecast
for placing runs. It writes no observation or trip grid and grades no trip: each
row's forecast verdict is in `row_if_confirmed`, beside the measured
`row_verdict`.
[continuation_forecast.csv](corners/sustained-r15/continuation_forecast.csv) is
the screen of the checkpoints through RECORD-014, which this record's runs
test. [continuation_screen.csv](corners/sustained-r15/continuation_screen.csv)
is the screen of the checkpoints through RECORD-015, for the next runs. To
replay the grids, their differences, both continuation screens, the
[prefix check](corners/sustained-r15/prefix_check.csv), the
[margin screen](corners/sustained-r15/margin_screen.csv) and the
[reach screen](corners/sustained-r15/settle_reach.csv), run these commands.

```bash
mkdir -p W
(cat corners/sustained/checkpoints.csv
 for d in sustained-hot50 sustained-hot-gear sustained-gear-r7 sustained-grid24 sustained-grid24b sustained-grid3p5 sustained-grid50 sustained-cover50 sustained-r13 sustained-r14; do
   gzip -dc corners/$d/checkpoints.csv.gz | tail -n +2
 done) > W/r14.csv
(cat W/r14.csv; gzip -dc corners/sustained-r15/checkpoints.csv.gz | tail -n +2) > W/all.csv
python3 -B testbench/sustained.py replay W/all.csv W/points.csv W/trips.csv --cycle-calls --checkpoint-drift
cmp W/points.csv corners/sustained-r15/observations.csv
cmp W/trips.csv corners/sustained-r15/trips.csv
python3 -B testbench/sustained.py replay W/all.csv W/points_old.csv W/trips_old.csv --cycle-calls
cmp W/trips_old.csv corners/sustained-r15/trips_record013_calls.csv
python3 -B testbench/sustained.py changes W/trips_old.csv W/trips.csv W/changes.csv
cmp W/changes.csv corners/sustained-r15/checkpoint_drift_changes.csv
python3 -B testbench/sustained.py changes corners/sustained-r14/trips.csv W/trips.csv W/new.csv
cmp W/new.csv corners/sustained-r15/new_run_changes.csv
python3 -B testbench/continuation_screen.py W/r14.csv W/forecast.csv
cmp W/forecast.csv corners/sustained-r15/continuation_forecast.csv
python3 -B testbench/continuation_screen.py W/all.csv W/screen.csv
cmp W/screen.csv corners/sustained-r15/continuation_screen.csv
python3 -B testbench/prefix_check.py W/all.csv W/prefix.csv --checkpoint-drift
cmp W/prefix.csv corners/sustained-r15/prefix_check.csv
python3 -B testbench/margin_screen.py W/all.csv W/margin.csv
cmp W/margin.csv corners/sustained-r15/margin_screen.csv
python3 -B testbench/settle_reach.py W/all.csv W/reach.csv --checkpoint-drift
cmp W/reach.csv corners/sustained-r15/settle_reach.csv
```

Replay without either option gives the grid under the RECORD-004 calls alone.
Each continuation screen takes about a minute. The prefix check and the margin
screen together take three to four minutes.

Its archive holds jobs `x00`-`x23` and `x25` (`50e6`), each with `points.csv`
for `ladder-build --points` and the flags `--stim pfd --trace --gear --pwl
--trtol 1 --split-signs`. The deck timeouts are in the record. Jobs `x24`, `x26`
and `x27` never launched; their widths are in
[unlaunched_points.csv](corners/sustained-r15/unlaunched_points.csv).

[RECORD-016](records/RECORD-016-24mhz-continuation-reruns-and-measured-extreme-screen.md)
repeats, for longer, the 24.4 MHz widths that the RECORD-015 continuation
screen forecast to complete a passing row. Its
[grid](corners/sustained-r16/trips.csv) supersedes the RECORD-015 table and
uses the same three sets of calls. The [same checkpoints under the RECORD-013 calls](corners/sustained-r16/trips_record013_calls.csv),
the [fields that differ](corners/sustained-r16/checkpoint_drift_changes.csv)
and the [fields that the new runs changed](corners/sustained-r16/new_run_changes.csv)
in the RECORD-015 grid are published beside it. No rule changed, so every
command above still reproduces its table.

`testbench/margin_screen.py --measured-extreme` is new. It screens a candidate
margin that takes the extreme VWIN reached during a checkpoint in place of the
two-cycle mean less a worst-case ripple, and compares each passing checkpoint
with the recorded continuation, as the margin screen does. It is opt-in and
grades no trip: no grid reads it, and without the option the margin screen is
unchanged. [margin_screen_measured_extreme.csv](corners/sustained-r16/margin_screen_measured_extreme.csv)
is that screen of the checkpoints through RECORD-016.
[fleet_attempts.csv](corners/sustained-r16/fleet_attempts.csv) lists every
launch attempt of the planned jobs with its outcome. To replay the grids,
their differences, the [continuation screen](corners/sustained-r16/continuation_screen.csv),
the [prefix check](corners/sustained-r16/prefix_check.csv), both margin
screens and the [reach screen](corners/sustained-r16/settle_reach.csv), run
these commands.

```bash
mkdir -p W
(cat corners/sustained/checkpoints.csv
 for d in sustained-hot50 sustained-hot-gear sustained-gear-r7 sustained-grid24 sustained-grid24b sustained-grid3p5 sustained-grid50 sustained-cover50 sustained-r13 sustained-r14 sustained-r15 sustained-r16; do
   gzip -dc corners/$d/checkpoints.csv.gz | tail -n +2
 done) > W/all.csv
python3 -B testbench/sustained.py replay W/all.csv W/points.csv W/trips.csv --cycle-calls --checkpoint-drift
cmp W/points.csv corners/sustained-r16/observations.csv
cmp W/trips.csv corners/sustained-r16/trips.csv
python3 -B testbench/sustained.py replay W/all.csv W/points_old.csv W/trips_old.csv --cycle-calls
cmp W/trips_old.csv corners/sustained-r16/trips_record013_calls.csv
python3 -B testbench/sustained.py changes W/trips_old.csv W/trips.csv W/changes.csv
cmp W/changes.csv corners/sustained-r16/checkpoint_drift_changes.csv
python3 -B testbench/sustained.py changes corners/sustained-r15/trips.csv W/trips.csv W/new.csv
cmp W/new.csv corners/sustained-r16/new_run_changes.csv
python3 -B testbench/continuation_screen.py W/all.csv W/screen.csv
cmp W/screen.csv corners/sustained-r16/continuation_screen.csv
python3 -B testbench/prefix_check.py W/all.csv W/prefix.csv --checkpoint-drift
cmp W/prefix.csv corners/sustained-r16/prefix_check.csv
python3 -B testbench/margin_screen.py W/all.csv W/margin.csv
cmp W/margin.csv corners/sustained-r16/margin_screen.csv
python3 -B testbench/margin_screen.py W/all.csv W/extreme.csv --measured-extreme
cmp W/extreme.csv corners/sustained-r16/margin_screen_measured_extreme.csv
python3 -B testbench/settle_reach.py W/all.csv W/reach.csv --checkpoint-drift
cmp W/reach.csv corners/sustained-r16/settle_reach.csv
```

Replay without either option gives the grid under the RECORD-004 calls alone.

Its archive holds jobs `y00`-`y04` (`24.4e6`), each with `points.csv` for
`ladder-build --points` and the flags `--stim pfd --trace --gear --pwl
--trtol 1 --split-signs --timeout 3300`.
[unlaunched_points.csv](corners/sustained-r16/unlaunched_points.csv) lists the
22 planned widths that did not run, with a header row and the job name in
front: the 16 that RECORD-015 left unlaunched at 50 MHz and six at -40 °C
`res_wcs` corners at 24.4 MHz.

[RECORD-017](records/RECORD-017-cold-160us-runs-and-measured-extreme-call.md)
runs 18 of those 22 widths: six at -40 °C `res_wcs` corners at 24.4 MHz for
160 µs, and 12 at six corners at 50 MHz. Its [grid](corners/sustained-r17/trips.csv) supersedes the RECORD-016
table and uses the same three sets of calls. The [same checkpoints under the RECORD-013 calls](corners/sustained-r17/trips_record013_calls.csv),
the [fields that differ](corners/sustained-r17/checkpoint_drift_changes.csv)
and the [fields that the new runs changed](corners/sustained-r17/new_run_changes.csv)
in the RECORD-016 grid are published beside it. The default replay and the
three sets of calls are unchanged, so every command above still reproduces its
table.

`sustained.py replay --measured-extreme` is new and needs `--checkpoint-drift`.
It puts the RECORD-016 margin candidate inside the settling rule. Where the
checkpoint-drift margin fails, the candidate takes the margin from the VWIN
extreme that the checkpoint recorded on the side of the flipping threshold.
The projected travel, the 50 mV guard, the measured decay and the 40 µs of
confirmation are those of the checkpoint-drift call. A copy that an existing
call settles keeps that call and its evidence. The candidate is opt-in and
gives no grid of record: [trips_measured_extreme_candidate.csv](corners/sustained-r17/trips_measured_extreme_candidate.csv)
is the candidate grid, published for the ruling that DR-021 asks for, and
[measured_extreme_changes.csv](corners/sustained-r17/measured_extreme_changes.csv)
lists every graded field in which it differs from the grid.

`prefix_check.py` and `continuation_screen.py` take `--measured-extreme` too.
`prefix_check.py --candidate-guard V` replaces the guard of the candidate
margin only; `0` asks whether an uncontradicted result rests on the guard.
[continuation_forecast_measured_extreme.csv](corners/sustained-r17/continuation_forecast_measured_extreme.csv)
is the candidate continuation screen of the checkpoints through RECORD-016,
which placed the 32 widths at 3.5 MHz that this record planned and could not
launch.
[continuation_screen_measured_extreme.csv](corners/sustained-r17/continuation_screen_measured_extreme.csv)
is that screen of the checkpoints through RECORD-017, for the next runs.
[fleet_attempts.csv](corners/sustained-r17/fleet_attempts.csv) lists every
launch attempt with its outcome. To replay the grids, their differences, the
screens and the checks, run these commands.

```bash
mkdir -p W
(cat corners/sustained/checkpoints.csv
 for d in sustained-hot50 sustained-hot-gear sustained-gear-r7 sustained-grid24 sustained-grid24b sustained-grid3p5 sustained-grid50 sustained-cover50 sustained-r13 sustained-r14 sustained-r15 sustained-r16; do
   gzip -dc corners/$d/checkpoints.csv.gz | tail -n +2
 done) > W/r16.csv
(cat W/r16.csv; gzip -dc corners/sustained-r17/checkpoints.csv.gz | tail -n +2) > W/all.csv
python3 -B testbench/sustained.py replay W/all.csv W/points.csv W/trips.csv --cycle-calls --checkpoint-drift
cmp W/points.csv corners/sustained-r17/observations.csv
cmp W/trips.csv corners/sustained-r17/trips.csv
python3 -B testbench/sustained.py replay W/all.csv W/points_old.csv W/trips_old.csv --cycle-calls
cmp W/trips_old.csv corners/sustained-r17/trips_record013_calls.csv
python3 -B testbench/sustained.py changes W/trips_old.csv W/trips.csv W/changes.csv
cmp W/changes.csv corners/sustained-r17/checkpoint_drift_changes.csv
python3 -B testbench/sustained.py changes corners/sustained-r16/trips.csv W/trips.csv W/new.csv
cmp W/new.csv corners/sustained-r17/new_run_changes.csv
python3 -B testbench/sustained.py replay W/all.csv W/points_candidate.csv W/trips_candidate.csv \
  --cycle-calls --checkpoint-drift --measured-extreme
cmp W/trips_candidate.csv corners/sustained-r17/trips_measured_extreme_candidate.csv
python3 -B testbench/sustained.py changes W/trips.csv W/trips_candidate.csv W/candidate.csv
cmp W/candidate.csv corners/sustained-r17/measured_extreme_changes.csv
python3 -B testbench/continuation_screen.py W/r16.csv W/forecast.csv --measured-extreme
cmp W/forecast.csv corners/sustained-r17/continuation_forecast_measured_extreme.csv
python3 -B testbench/continuation_screen.py W/all.csv W/screen.csv
cmp W/screen.csv corners/sustained-r17/continuation_screen.csv
python3 -B testbench/continuation_screen.py W/all.csv W/screen_candidate.csv --measured-extreme
cmp W/screen_candidate.csv corners/sustained-r17/continuation_screen_measured_extreme.csv
python3 -B testbench/prefix_check.py W/all.csv W/prefix.csv --checkpoint-drift
cmp W/prefix.csv corners/sustained-r17/prefix_check.csv
python3 -B testbench/prefix_check.py W/all.csv W/prefix_candidate.csv --checkpoint-drift --measured-extreme
cmp W/prefix_candidate.csv corners/sustained-r17/prefix_check_measured_extreme.csv
python3 -B testbench/prefix_check.py W/all.csv W/prefix_no_guard.csv --checkpoint-drift --measured-extreme \
  --candidate-guard 0
cmp W/prefix_no_guard.csv corners/sustained-r17/prefix_check_measured_extreme_no_guard.csv
python3 -B testbench/margin_screen.py W/all.csv W/margin.csv
cmp W/margin.csv corners/sustained-r17/margin_screen.csv
python3 -B testbench/margin_screen.py W/all.csv W/extreme.csv --measured-extreme
cmp W/extreme.csv corners/sustained-r17/margin_screen_measured_extreme.csv
python3 -B testbench/settle_reach.py W/all.csv W/reach.csv --checkpoint-drift
cmp W/reach.csv corners/sustained-r17/settle_reach.csv
```

Replay without any option gives the grid under the RECORD-004 calls alone.
`W/points_candidate.csv` holds the candidate's observations; they are not
committed. Each prefix check takes four to five minutes and each continuation
screen two to three.

Its archive holds jobs `v00` (`24.4e6`, `--timeout 3450`) and `x24` and `x26`
(`50e6`, `--timeout 3000`), each with `points.csv` for `ladder-build --points`
and the flags `--stim pfd --trace --gear --pwl --trtol 1 --split-signs`.
[unlaunched_points.csv](corners/sustained-r17/unlaunched_points.csv) lists the
36 planned widths that did not run, with a header row and the job name in
front: four at 50 MHz (`x27`) and 32 release widths at 3.5 MHz (`z00`,
`--timeout 1000`).

[RECORD-018](records/RECORD-018-planned-3mhz5-and-50mhz-widths-and-candidate-test.md)
runs all 36 of those widths: the four at 50 MHz (`x27`) and the 32 release
widths at 3.5 MHz, as two jobs (`z00`, `z01`) of 17 and 15 widths for 106 to
134 µs. Its [grid](corners/sustained-r18/trips.csv) supersedes the RECORD-017
table and uses the same three sets of calls. The [same checkpoints under the RECORD-013 calls](corners/sustained-r18/trips_record013_calls.csv),
the [fields that differ](corners/sustained-r18/checkpoint_drift_changes.csv)
and the [fields that the new runs changed](corners/sustained-r18/new_run_changes.csv)
in the RECORD-017 grid are published beside it. No call changed, so every
command above still reproduces its table.

The 3.5 MHz widths are the first continuation test of the measured-extreme
candidate. Each copy repeats an 81.1 µs run that the candidate was chosen on, so
this is not a test on traces it had not seen. The 63 completed copies add 24.9
to 52.9 µs; the other aborted at 64.6 µs, before the end of its earlier run. The
candidate settles 62 of the 63 and its [candidate grid](corners/sustained-r18/trips_measured_extreme_candidate.csv)
holds the first 62 passes at 3.5 MHz; it still grades nothing.
[measured_extreme_changes.csv](corners/sustained-r18/measured_extreme_changes.csv)
lists every graded field in which it differs from the grid.
[continuation_screen.csv](corners/sustained-r18/continuation_screen.csv) and
[continuation_screen_measured_extreme.csv](corners/sustained-r18/continuation_screen_measured_extreme.csv)
are the two continuation screens of the checkpoints through RECORD-018, for
the next runs, and [fleet_attempts.csv](corners/sustained-r18/fleet_attempts.csv)
lists every launch attempt with its outcome. To replay the grids, their
differences, both screens and the checks, run these commands.

```bash
mkdir -p W
( cat corners/sustained/checkpoints.csv
  for d in sustained-hot50 sustained-hot-gear sustained-gear-r7 sustained-grid24 sustained-grid24b sustained-grid3p5 sustained-grid50 sustained-cover50 sustained-r13 sustained-r14 sustained-r15 sustained-r16; do
    gzip -dc corners/$d/checkpoints.csv.gz | tail -n +2
  done ) > W/r16.csv
( cat W/r16.csv; gzip -dc corners/sustained-r17/checkpoints.csv.gz | tail -n +2 ) > W/r17.csv
( cat W/r17.csv; gzip -dc corners/sustained-r18/checkpoints.csv.gz | tail -n +2 ) > W/all.csv
python3 -B testbench/sustained.py replay W/all.csv W/points.csv W/trips.csv --cycle-calls --checkpoint-drift
cmp W/points.csv corners/sustained-r18/observations.csv
cmp W/trips.csv corners/sustained-r18/trips.csv
python3 -B testbench/sustained.py replay W/all.csv W/points_old.csv W/trips_old.csv --cycle-calls
cmp W/trips_old.csv corners/sustained-r18/trips_record013_calls.csv
python3 -B testbench/sustained.py changes W/trips_old.csv W/trips.csv W/changes.csv
cmp W/changes.csv corners/sustained-r18/checkpoint_drift_changes.csv
python3 -B testbench/sustained.py changes corners/sustained-r17/trips.csv W/trips.csv W/new.csv
cmp W/new.csv corners/sustained-r18/new_run_changes.csv
python3 -B testbench/sustained.py replay W/all.csv W/points_candidate.csv W/trips_candidate.csv \
  --cycle-calls --checkpoint-drift --measured-extreme
cmp W/trips_candidate.csv corners/sustained-r18/trips_measured_extreme_candidate.csv
python3 -B testbench/sustained.py changes W/trips.csv W/trips_candidate.csv W/candidate.csv
cmp W/candidate.csv corners/sustained-r18/measured_extreme_changes.csv
python3 -B testbench/continuation_screen.py W/all.csv W/screen.csv
cmp W/screen.csv corners/sustained-r18/continuation_screen.csv
python3 -B testbench/continuation_screen.py W/all.csv W/screen_candidate.csv --measured-extreme
cmp W/screen_candidate.csv corners/sustained-r18/continuation_screen_measured_extreme.csv
python3 -B testbench/prefix_check.py W/all.csv W/prefix.csv --checkpoint-drift
cmp W/prefix.csv corners/sustained-r18/prefix_check.csv
python3 -B testbench/prefix_check.py W/all.csv W/prefix_candidate.csv --checkpoint-drift --measured-extreme
cmp W/prefix_candidate.csv corners/sustained-r18/prefix_check_measured_extreme.csv
python3 -B testbench/prefix_check.py W/all.csv W/prefix_no_guard.csv --checkpoint-drift --measured-extreme \
  --candidate-guard 0
cmp W/prefix_no_guard.csv corners/sustained-r18/prefix_check_measured_extreme_no_guard.csv
python3 -B testbench/margin_screen.py W/all.csv W/margin.csv
cmp W/margin.csv corners/sustained-r18/margin_screen.csv
python3 -B testbench/margin_screen.py W/all.csv W/extreme.csv --measured-extreme
cmp W/extreme.csv corners/sustained-r18/margin_screen_measured_extreme.csv
python3 -B testbench/settle_reach.py W/all.csv W/reach.csv --checkpoint-drift
cmp W/reach.csv corners/sustained-r18/settle_reach.csv
```

Replay without any option gives the grid under the RECORD-004 calls alone.
`W/points_candidate.csv` holds the candidate's observations; they are not
committed. Each prefix check takes four to five minutes and each continuation
screen two to three.

Use each job's own `points.csv` in the [archive](corners/sustained-r18/requests-and-receipts.tar.xz)
with `ladder-build --points` and `--stim pfd --trace --gear --pwl --trtol 1 --split-signs`.
The 32 widths called `z00` in RECORD-017's plan split across two jobs in plan order.

| Job | Frequency | Timeout | Widths | Decks |
|---|---|---|---:|---:|
| `x27` | `50e6` | `--timeout 3000` | 4 | 8 |
| `z00` | `3.5e6` | `--timeout 1000` | 17 | 34 |
| `z01` | `3.5e6` | `--timeout 1000` | 15 | 30 |

Run `python3 -B testbench/test_run_tbr.py -k test_r18_archived` to rebuild
the requests offline and check the deck IDs, job reports and metadata.
The two continuation screens list the widths for the next runs.

[RECORD-019](records/RECORD-019-3mhz5-continuation-near-trip-and-release-ceiling.md)
runs the 102 continuation widths that RECORD-018 left at 3.5 MHz, 301 µs runs at 30
unseen widths near the release trip at the -40 °C `res_wcs` corners, and three
widths at the 50 MHz release ceiling. Its [grid](corners/sustained-r19/trips.csv)
supersedes the RECORD-018 table and uses the same calls. No verdict changed; the
largest confirmed 50 MHz release edge fell from 0.36790 to 0.36320. The
[candidate grid](corners/sustained-r19/trips_measured_extreme_candidate.csv) still
grades nothing.

`testbench/run_outcomes.py` is new. It writes one row per sign-trace
([run_outcomes.csv](corners/sustained-r19/run_outcomes.csv)): the calls the trace
satisfies, when the supporting call came, projected and observed travel, final
margin, and its prefix calls with and without the candidate's guard. With
`--decay-refusals` it lists the traces that the candidate refuses for their
resolved decay time and when in the run that happened
([decay_refusals.csv](corners/sustained-r19/decay_refusals.csv)). It grades no trip.

Replay with `W/r18.csv` built as `W/all.csv` in the RECORD-018 commands above:

```bash
( cat W/r18.csv; gzip -dc corners/sustained-r19/checkpoints.csv.gz | tail -n +2 ) > W/all.csv
gzip -dc corners/sustained-r19/checkpoints.csv.gz > W/new.csv
R=corners/sustained-r19
python3 -B testbench/sustained.py replay W/all.csv W/points.csv W/trips.csv --cycle-calls --checkpoint-drift
cmp W/points.csv $R/observations.csv && cmp W/trips.csv $R/trips.csv
python3 -B testbench/sustained.py replay W/all.csv W/points_old.csv W/trips_old.csv --cycle-calls
cmp W/trips_old.csv $R/trips_record013_calls.csv
python3 -B testbench/sustained.py changes W/trips_old.csv W/trips.csv W/changes.csv
cmp W/changes.csv $R/checkpoint_drift_changes.csv
python3 -B testbench/sustained.py changes corners/sustained-r18/trips.csv W/trips.csv W/new_runs.csv
cmp W/new_runs.csv $R/new_run_changes.csv
python3 -B testbench/sustained.py replay W/all.csv W/points_candidate.csv W/trips_candidate.csv \
  --cycle-calls --checkpoint-drift --measured-extreme
cmp W/trips_candidate.csv $R/trips_measured_extreme_candidate.csv
python3 -B testbench/sustained.py changes W/trips.csv W/trips_candidate.csv W/candidate.csv
cmp W/candidate.csv $R/measured_extreme_changes.csv
python3 -B testbench/run_outcomes.py W/new.csv W/outcomes.csv && cmp W/outcomes.csv $R/run_outcomes.csv
python3 -B testbench/run_outcomes.py W/all.csv W/decay.csv --decay-refusals && cmp W/decay.csv $R/decay_refusals.csv
```

The continuation, prefix, margin and reach screens take the same options as for
RECORD-018 and compare with the files of the same name in `corners/sustained-r19/`.

Each job's `points.csv` is in the [archive](corners/sustained-r19/requests-and-receipts.tar.xz).
Build with `--stim pfd --trace --pwl --trtol 1 --split-signs`, plus `--gear` where marked.

| Job | Frequency | Timeout | Gear | Widths | Decks |
|---|---|---:|---|---:|---:|
| `y00`, `y02` | `3.5e6` | 850 | yes | 26 each | 52 each |
| `y01`, `y03` | `3.5e6` | 850 | yes | 25 each | 50 each |
| `n35` | `3.5e6` | 1700 | yes | 15 | 30 |
| `n50` | `50e6` | 3400 | yes | 3 | 6 |
| `t35` | `3.5e6` | 1700 | no | 6 | 12 |
| `m35` | `3.5e6` | 1100 | no | 17 | 34 |

`python3 -B testbench/test_run_tbr.py -k r19` replays the grids and rebuilds the requests.

[RECORD-020](records/RECORD-020-inside-starts-enclose-held-copies.md)
adds inside starts: second runs of a width whose VWIN begins between the flipping
threshold and the level where the ordinary copy rests. If that run holds LOCK and
moves away from the threshold until it meets the ordinary copy, the resting level is
enclosed from both sides. `sustained.py replay --inside <checkpoints>` turns that
test into an opt-in settling call (`sustained.enclosure`). Without the option every
command above still reproduces its table. The [grid](corners/sustained-r20/trips.csv)
supersedes the RECORD-019 table and holds 524 passes (198 at 3.5 MHz, 166 at 24.4 MHz,
160 at 50 MHz), 0 misses and 286 unresolved rows. The same checkpoints
[without the enclosure call](corners/sustained-r20/trips_record014_calls.csv) and
[without the checkpoint-drift call](corners/sustained-r20/trips_record013_calls_enclosure.csv)
are published beside it.

`testbench/inside_start.py place` lists inside starts for the copies that a grid leaves
open (`--control` lists copies that left their rail late), and `inside_start.py outcomes`
tests every inside start against the ordinary copies of its width, whole and cut at
every checkpoint. It grades no trip. Inside starts live in their own
[checkpoint file](corners/sustained-r20/inside_checkpoints.csv.gz); `replay` never reads them as trip observations.

Replay with `W/r19.csv` built as `W/all.csv` in the RECORD-019 commands above:

```bash
R=corners/sustained-r20
( cat W/r19.csv; gzip -dc $R/checkpoints.csv.gz | tail -n +2 ) > W/all.csv
gzip -dc $R/inside_checkpoints.csv.gz > W/inside.csv
python3 -B testbench/sustained.py replay W/all.csv W/points.csv W/trips.csv \
  --cycle-calls --checkpoint-drift --inside W/inside.csv
cmp W/points.csv $R/observations.csv && cmp W/trips.csv $R/trips.csv
python3 -B testbench/sustained.py replay W/all.csv W/p14.csv W/t14.csv --cycle-calls --checkpoint-drift
cmp W/t14.csv $R/trips_record014_calls.csv
python3 -B testbench/sustained.py replay W/all.csv W/p13.csv W/t13.csv --cycle-calls --inside W/inside.csv
cmp W/t13.csv $R/trips_record013_calls_enclosure.csv
python3 -B testbench/sustained.py changes W/t14.csv W/trips.csv W/enclosure.csv && cmp W/enclosure.csv $R/enclosure_changes.csv
python3 -B testbench/sustained.py changes corners/sustained-r19/trips.csv W/t14.csv W/new.csv && cmp W/new.csv $R/new_run_changes.csv
python3 -B testbench/inside_start.py outcomes W/all.csv W/inside.csv W/outcomes.csv && cmp W/outcomes.csv $R/inside_outcomes.csv
```

Each job's `points.csv` is in the [archive](corners/sustained-r20/requests-and-receipts.tar.xz). Build a job with
`ladder-build --inside-points` (`--points` for `f50`) and `--stim pfd --trace --pwl --trtol 1 --split-signs`, plus
`--gear` except for `a35r`, `a24`, `c50t` and `e24a`. The deck timeout is `options.timeout_s` in its `request.json`.
`python3 -B testbench/test_run_tbr.py -k r20 -k enclos -k inside_deck` replays the grids, rebuilds the requests and tests the call.

## Replay the hot-corner grids

```bash
mkdir -p W
(cat corners/sustained/checkpoints.csv
 gzip -dc corners/sustained-hot50/checkpoints.csv.gz | tail -n +2) > W/all.csv
python3 -B testbench/sustained.py replay W/all.csv W/points.csv W/trips.csv
cmp W/points.csv corners/sustained-hot50/observations.csv
cmp W/trips.csv corners/sustained-hot50/trips.csv
python3 -B testbench/sustained.py replay W/all.csv W/points.csv W/trips.csv --flat-tail
cmp W/points.csv corners/sustained-hot50/observations_flat.csv
```

The fleet kills a whole job at 3600 s. These runs used at most 10 decks per job
(8 for the 100 µs runs), one 16-vCPU instance each. A 60 µs deck took up to about
800 s and a 100 µs deck about 1000 s.

## Regenerate the hot-corner decks

The [hot archive](corners/sustained-hot50/requests-and-receipts.tar.gz) holds,
for each job, `points.csv`, `meta.json`, `dut.json`, the klt receipts and the
**already staged** request under `request/`. It has no source decks, so do not
run `stage-models` or `collect` on an extracted directory. Rebuild each job in
a fresh directory, stage it, and compare it with the archive. Use the SG13G2
v0.3.0 model and compiled OSDI bytes in the
[manifest](corners/staged_pdk.sha256.csv). The job names are `wcs_a`, `wcs_d`,
`bcs_a`, `bcs_d`, `l_wa`, `l_wd`, `l_ba` and `l_bd`; `wcs_a` is shown.

```bash
mkdir -p W/archive
tar -xzf corners/sustained-hot50/requests-and-receipts.tar.gz -C W/archive
name=wcs_a
job=W/$name
python3 -B testbench/run_tbr.py ladder-build "$job" 50e6 \
  netlist-snapshots/lock_detector_ratio.spice --points "W/archive/$name/points.csv" \
  --stim pfd --trace --split-signs --timeout 3450
python3 -B ../sg13g2-lock-detector-window/testbench/run_tb303.py stage-models "$job" "$PDK_ROOT/ihp-sg13g2"
diff <(cut -d, -f1,3 "$job/pinned-request/staged_pdk.sha256.csv" | tr -d '\r' | sort) \
     <(cut -d, -f1,3 corners/staged_pdk.sha256.csv | tr -d '\r' | sort)
# Digest comparison: every staged deck and the request must match byte for byte.
diff -r -x models -x osdi -x staged_pdk.sha256.csv "W/archive/$name/request" "$job/pinned-request"
```

Both `diff` commands must print nothing. The deck comparison includes each
deck's stamped digest line. To rerun the job and check the new results:

```bash
klt sim "$job/pinned-request/request.json" --backend batch --wait-for-capacity 600 \
  -o "$job/out" --report-out "$job/out/report.json"
python3 -B testbench/sustained.py collect "W/$name.csv" "$job"
```

## Replay the sustained trajectories

Run these commands from this bench directory. The checkpoint table records
both signs, including incomplete trajectories. Each block contains the extrema
of all its per-cycle drive measurements and the count of cycles that failed.
The collector also writes each cycle’s time-weighted VWIN mean and LOCK rail
(`I` for low, `O` for high, `T` for mixed), in cycle order. Replay tests
every overlapping four-cycle drift window and every two-cycle rail dwell,
including those crossing block boundaries. Two confirmed rail changes under
verified constant drive fail the steady-flag grade. Older block summaries
can establish every cycle’s rail when the whole block stayed low or high.
They carry no per-cycle VWIN confirmation. RECORD-004 gives the coverage
of the extended columns and marks unavailable measurements `NA`.
Replay checks coverage through the scheduled stop before grading a completed
run. Separate deck and waveform hashes identify repeats at the same width.

```bash
mkdir -p W
python3 -B testbench/test_run_tbr.py
python3 -B testbench/sustained.py replay corners/sustained/checkpoints.csv W/points.csv W/trips.csv
cmp W/points.csv corners/sustained/observations.csv
cmp W/trips.csv corners/sustained/trips.csv
```

To collect new trajectories, pass `--stim pfd --trace` to `ladder-build`.
Stage the pinned models as below. A completed deck has a native `trace.tsv`
and a klt `unit.json` receipt. `--split-signs` puts each PFD polarity in
its own deck when one copy's convergence failure interrupts the other. The
collector checks the stamped request, the staged deck hash, all model and OSDI hashes in the receipt, and the waveform
hash before reducing it. Pass each attempt's work directory separately.

```bash
python3 -B testbench/sustained.py collect W/checkpoints.csv W/first W/retry
python3 -B testbench/sustained.py replay W/checkpoints.csv W/points.csv W/trips.csv
```

The [archived requests and receipts](corners/sustained/requests-and-receipts.tar.gz)
contain each run's original five-column points file, stamped source decks,
request and metadata, plus each deck's klt receipt and ngspice output streams.
The checkpoints identify each original native waveform by SHA-256. Rerun
the archived decks with the pinned models and engine to regenerate the
full solver mesh. The
[engine reports](corners/sustained/reports/) use the same run names.
To repeat a specific run, unpack into a fresh work directory. This example
repeats the 3.5 MHz PWL retry. Use the SG13G2 v0.3.0 model and compiled
OSDI bytes identified in the [manifest](corners/staged_pdk.sha256.csv).

```bash
mkdir -p W
tar -xzf corners/sustained/requests-and-receipts.tar.gz -C W
job=W/cold35_pwl
python3 -B ../sg13g2-lock-detector-window/testbench/run_tb303.py stage-models "$job" "$PDK_ROOT/ihp-sg13g2"
diff <(cut -d, -f1,3 "$job/pinned-request/staged_pdk.sha256.csv" | tr -d '\r' | sort) \
     <(cut -d, -f1,3 corners/staged_pdk.sha256.csv | tr -d '\r' | sort)
klt sim "$job/pinned-request/request.json" --backend local --max-workers 1 \
  -o "$job/out" --report-out "$job/out/report.json"
python3 -B testbench/sustained.py collect W/one-run.csv "$job"
```

## Replay without a simulator

From this directory, regenerate the table and a headerless follow-up list.
Replay recomputes settlement from the measurements in the original raw file.
The default rule is RECORD-003's `bounded`; `--rule drift-sign` reproduces the
RECORD-001 and RECORD-002 tables. The historical settled bits used a 2 mV allowance. Their original pass tally
also used the previous DUT's delay table.

```bash
B=testbench/run_tbr.py
python3 -B testbench/test_run_tbr.py
mkdir -p W
python3 -B "$B" replay corners/ladder_raw_3p5mhz.csv W/trips.csv \
  --freq 3.5e6 24.4e6 50e6 --rule drift-sign --retry-points W/longer.csv
cmp W/trips.csv corners/trips.csv
```

The combined RECORD-002 table is replayed from the same ideal-pulse file plus
the PFD raw files (PFD rows take precedence):

```bash
python3 -B "$B" replay corners/ladder_raw_3p5mhz.csv W/trips_pfd.csv \
  --repeats corners/ladder_raw_pfd_3p5mhz_shard0.csv corners/ladder_raw_pfd_extremes.csv \
  --freq 3.5e6 24.4e6 50e6 --delay corners/delay_candidate_135.csv --rule drift-sign
cmp W/trips_pfd.csv corners/trips_pfd_delay.csv
python3 -B "$B" replay corners/ladder_raw_3p5mhz.csv W/bounded.csv \
  --repeats corners/ladder_raw_pfd_*.csv --freq 3.5e6 24.4e6 50e6 \
  --delay corners/delay_candidate_135.csv
cmp W/bounded.csv corners/trips_pfd_bounded.csv
```

The committed 50 MHz near-estimate widths were placed from the `partial` and
`remaining` estimates only (a corner without one borrows `mos_tt`):

```bash
python3 "$B" points W/p50.csv 50e6 --seconds 14e-6 \
  --est corners/balance_estimate_err_{partial,remaining}.csv
```

For follow-up points, add the later `retry3` estimates, which move the widths at
three corners. Then build with `ladder-build ... --points`:

```bash
python3 "$B" points W/p50_next.csv 50e6 --seconds 14e-6 \
  --est corners/balance_estimate_err_{partial,remaining,retry3}.csv
```

The bounded rule reads two further tables: the per-corner maximum discharge
current and the PFD drive check. PFD decks built now measure ERR duty
themselves. `ladder-reduce` reads that duty and the LOCK measurements from the
same saved output, and a PFD observation that lacks its own duty cannot pass.
Only `replay` looks duties up in the committed check. To regenerate either table:

```bash
python3 "$B" imax-build W/imax netlist-snapshots/lock_detector_ratio.spice
python3 "$B" imax-reduce W/imax W/discharge_imax.csv      # after the fleet run
python3 "$B" drive-reduce W/drive.csv W/slow W/fast       # PFD work directories
```

## Fleet follow-up

Use the PDK tree and OSDI builds in the record. Run each shard in its own work
directory. Compare staged names and digests to the committed manifest before
submitting. A missing estimate borrows the matching mos_tt value for placement.
Build into a new work directory each time: the builders refuse one that holds
results, and the reducers reject output that does not print the request deck's
digest.

The ladder's default `--stim ideal` drives UP and DN directly. It is a screen
and never yields `pass` or `miss` from the ladder. Qualification needs
`--stim pfd` (REF/FB through `design/netlist/pfd.spice`, both signs) at the
bracketing and near-trip widths, using a `--points` file.

```bash
mkdir -p W
B=testbench/run_tbr.py
N=netlist-snapshots/lock_detector_ratio.spice
T=../sg13g2-lock-detector-window/testbench/run_tb303.py
python3 "$B" delay-build W/delay "$N"
python3 "$B" ladder-build W/slow 3.5e6 "$N" --points W/longer.csv
python3 "$B" ladder-build W/mid 24.4e6 "$N" --est corners/balance_estimate_err_partial.csv
python3 "$B" ladder-build W/fast 50e6 "$N" --est corners/balance_estimate_err_partial.csv
python3 "$B" bal-build W/err "$N" --drive ERR
python3 "$B" bal-build W/wide "$N" --drive WIDE
```

For a drive-verified fleet shard, start with all three estimate files and
request both PFD traces. This example generates nine complete corners at
50 MHz. The remaining indices are 1/15 through 14/15. Repeat at the other
two frequencies with their own points files and work directories. With this
point order, the predicted extrema at each frequency fall on shard 13/15
for the hot assertion minimum, 7/15 for the hot release minimum and
5/15 for the cold upper-edge candidate.
The short first pass can confirm a transition moving away from its flip threshold.
Extend unresolved points to test the 40 µs bound against their continuation.

```bash
python3 "$B" points W/placed.csv 50e6 --seconds 20e-6 \
  --est corners/balance_estimate_err_{partial,remaining,retry3}.csv
job=W/grid50_0
python3 "$B" ladder-build "$job" 50e6 "$N" --points W/placed.csv --stim pfd \
  --trace --gear --pwl --trtol 1 --timeout 3600 --shard-by-corner --shard 0/15
```

Stage and submit each grid work directory to the batch backend. Omitting
`--shard-by-corner` reproduces RECORD-003's point-index shards.

```bash
python3 "$T" stage-models "$job" "$PDK_ROOT/ihp-sg13g2"
klt sim "$job/pinned-request/request.json" --backend batch --wait-for-capacity 600 \
  -o "$job/out" --report-out "$job/out/report.json"
```

Reduce the candidate delay decks once for all three frequencies. The reducer
checks the snapshot SHA on the delay table and work directories. Omit
`--delay` for trip-only inspection. Keep later evidence in new files.

```bash
python3 "$B" bal-reduce W/err W/err.csv
python3 "$B" bal-reduce W/wide W/wide.csv
python3 "$B" delay-reduce W/delay W/delay.csv
python3 "$B" ladder-reduce W/raw.csv W/new.csv W/slow W/mid W/fast --delay W/delay.csv
python3 "$B" replay corners/ladder_raw_3p5mhz.csv W/combined.csv --repeats W/raw.csv \
  --freq 3.5e6 24.4e6 50e6 --delay W/delay.csv --retry-points W/retry.csv
```

Add `--stim pfd` to the `ladder-build` commands whose results should qualify.
The retry list does not record the stimulus, so split it by the `stim` column of
the raw rows when mixing both.

Each retry line gives corner tag, start (a or d), width fraction, Hz and
duration in seconds. Both signs share a deck. A retry doubles the longest
duration when either sign is missing or drifting. Refine one-sided and wide
brackets with additional widths in the same format. Check each conflict in
the combined table before counting a pass.
