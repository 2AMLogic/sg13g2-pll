# Row 7 on the Amendment 1 charge pump and DR-018 divider

Issue #672 repeats the 17 **real-divider** conditions from RECORD-003 at
600 MHz. The files in `row7/` are simulation inputs. The earlier 16/17 lock
verdict belongs to the earlier circuit.

| Frozen DUT | SHA-256 of the source export at `89c4efa2` | SHA-256 including the snapshot header |
| --- | --- | --- |
| `cp-dr010-amendment1.spice` | `f2f1e8887861508d3aea27f2830a7bc86dc708ee0d63b8d0e5161fd8d5e45a75` | `fc167723df79b2736582983d82c7945d5653675046f08e4d0b6706b00db2630f` |
| `divider_chain-dr018.spice` | `8a5c4401a295bf7d8c9084dd6a9cf3ff0230147a613ae511aca4e7d4c088a03a` | `fefbe8bb7672d7d07ac50c59014895c58522aa435e352f30e550e5b969d8f782` |

The generator uses RECORD-003's real-arm circuit, solver tolerances, 100 ps
maximum timestep, latch initial conditions, 1.23 V VCTRL warm start and 10 µs
window. It retains the ideal filter capacitors (1.691196 pF and 0.1001529 pF),
omits the VCO decoupling capacitor and holds the resistor model at `res_typ`.
Band is `00`, N is 64, reference is 9.375 MHz and bias is 10 µA. The five
MOS corners run at −40, 27 and 125 °C at 3.3 V. The 3.0 and 3.6 V endpoints
use `mos_tt` at 27 °C. Only `mos_ss` at −40 °C uses `uic`, as in RECORD-003.
The grid uses one unit per fleet job. These deterministic transients use no
random draws or seeds.

## Generate and verify the inputs

From this directory, set `PINNED_PDK` to the pinned CMOS5L tree or its SG13G2
model provider. The pins are `ihp-sg13cmos5l` at
`607e18d4bd9214a52575c194b4181ef449f9252f` and `ihp-sg13g2` at
`5cccb161f7492697cfa52eb14dc03beb00bdca9e`. Generation checks all 12 model
cards and four compiled OSDI objects against RECORD-003's `pvt/pinned-closure.csv`
and writes the resolved source paths into the run directory.

```sh
run=$(mktemp -d)
python3 -I gen_row7_requests.py --pinned-pdk "$PINNED_PDK" "$run"
for file in row7/*; do cmp "$file" "$run/${file##*/}" || exit 1; done
```

## Run and score

Run the single `mos_ss`, 125 °C, 3.3 V probe first on the batch fleet.
Check that the job completed, that the closure matches and that finite
reference, feedback and VCO edge series cover their requested windows.
A measured failure to lock at this corner is a valid probe outcome.

```sh
klt sim "$run/probe.request.json" --backend batch --wait-for-capacity 600 \
  -o "$run/probe-job" --format json --report-out "$run/probe.report.json"
python3 -I pvt_metrics.py --real-netlist row7/pll_3v3.cir \
  --pinned-closure pvt/pinned-closure.csv --out-dir "$run/probe-score" \
  "$run/probe.report.json"
```

After validating the probe, submit the grid. It repeats the probe corner
independently. Run KLT from the run directory with a relative output path so
the envelope records each member as `grid-jobs/<request>/report.json`.

```sh
(
  cd "$run" || exit 1
  klt sim --batch-set 3v3.request.json cold-uic.request.json \
    3v0.request.json 3v6.request.json --wait-for-capacity 600 \
    --capacity-retries 3 -o grid-jobs --format json --report-out grid.report.json
)
```

Keep the envelope, member reports (including raw crossings), shard maps and
receipts together. To score an archived run, set `run` to its new directory
and run this block from the testbench directory.

```sh
python3 -I pvt_metrics.py --pinned-closure pvt/pinned-closure.csv \
  --real-netlist row7/pll_3v0.cir --real-netlist row7/pll_3v3.cir \
  --real-netlist row7/pll_3v6.cir --expected-units row7/units.csv \
  --out-dir "$run/grid-score" "$run/grid.report.json"
```

RECORD-003's scorer checks both strict bounds on each reference cycle
(absolute relative frequency error <1% and absolute phase error <5% of the
reference period). Lock requires at least 20 consecutive passing cycles and
all of the final 20 to pass. For locked units, `lock_time_s` is the start of
the longest passing run from warm start. Report the final-20 phase statistics
separately. The `pred_divider` column describes the historical RECORD-001
ideal-clock divider sweep. It supplies no frequency bound on the DR-018 divider.

Supply additional **grid** reports as arguments if units are retried. The
first passing attempt with a measured lock verdict supplies the unit row.
All reported jobs remain in the job history. A missing unit or an attempt
without usable edges has no measured verdict.
Retain its reason and the traces from failures in the next evidence record.
Cold-start acquisition, other bands, bias and divider settings, and extracted
closed-loop operation are outside this grid.
