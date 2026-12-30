# RECORD-013: what the DR-019 extracted low-voltage miss is sensitive to

**This is a diagnosis. Qualification under #735 remains open**, and no layout or
schematic changed. Every variant below is an edit of the raw extracted netlist.
A widened device keeps the extracted wiring parasitics, so a passing variant is
a sizing lead, not a circuit that has been drawn, matched or extracted.

All 28 units use RECORD-012's failing condition: N=127, `mos_tt`, 27 °C,
2.97 V, 1562 MHz. "Exact" means 127 CKIN rising edges in each of five complete
scored FB periods. The unedited `base` variant reproduces RECORD-012: 253, 253
at 1.60815 mA.

The [result table](../corners/pex-dr019-diag/results.csv) holds every variant's
counts, mean `VDD_DIV` current, DUT digest and deck digest.

## Capacitance removed or scaled (widths unchanged)

| Variant | Capacitors removed | CKIN per scored FB period |
|---|---|---|
| `base` | none | 253, 253 |
| `noC` | all | **127 ×5** |
| `halfC` | all scaled by 0.5 | 128 ×5 |
| `noC_coupling` | net-to-net only | 253, 253 |
| `noC_outside_xd0_io` | everything not on XD0, `ck1`, `CKIN`, `mod0`, `net1` | 253, 253 |
| `noC_mod0`, `noC_net1`, `noC_xd0_pb` | that one net | 253, 253 |
| `noC_xd0_internal` | XD0 internal nets | 129 ×5 |
| `noC_xd0_io` | XD0 internal, `ck1`, `CKIN`, `mod0`, `net1` | 128 ×5 |
| `noC_ck1_ckin` | `ck1`, `CKIN` | 130 ×5 |
| `noC_dq_path` | XD0 `dq`, swallow gate, Q flop, `ck1` | 128 ×5 |
| `noC_xd0_dff` | XD0 flop nets | 134 ×4 |

No single-net removal among those tried changes the result. Removing only the
coupling capacitors does not either. Several groups of capacitance to ground
move XD0 off its 253 state, but only removing all capacitance reaches 127.
Resistance was not isolated.

## Widths scaled (all capacitance kept)

W, AS, AD, PS and PD of every device with an internal net in the named cell are
multiplied. Devices whose nets are all block-level nets are not scaled. L is
unchanged.

| XD0 | XD1 | XD2 | CKIN per scored FB period | Mean current (mA) |
|---:|---:|---:|---|---:|
| 1.5 | 1 | 1 | 129 ×5 | 2.70406 |
| 2 | 1 | 1 | 128 ×5 | 3.02138 |
| 3 | 1 | 1 | 128 ×5 | 3.62675 |
| 2 | 2 | 1 | 131 ×5 | 3.32654 |
| 2 | 2.5 | 1 | 165, 167, 161 | 3.03531 |
| 2 | 2 | 2 | 128 ×5 | 3.59219 |
| 3 | 1.5 | 1 | 128 ×5 | 3.80130 |
| 3 | 2 | 1 | **127 ×5** | 4.00026 |
| 3 | 2.5 | 1 | **127 ×5** | 4.18161 |
| 3 | 3 | 1 | 128 ×5 | 4.34837 |
| 3 | 2 | 1.5 | **127 ×5** | 4.10053 |

`all_x2` (every cell including XFRT at 2) gives 128 ×5 at 4.23985 mA.

Width alone can recover 127 at this one point, but the passing region is
bounded on both sides in XD1 and needs XD0 at three times its drawn width.
The smallest passing variant draws 4.00 mA (11.9 mW at 2.97 V), against
1.61 mA for the miscounting base. None of these has been checked at another
corner, frequency or code.

With XD0 at 2, exact division also returns if all capacitance is halved
(`w0_2_halfC`), if clock and modulus net capacitance is removed
(`w0_2_noC_clocks`), or if XD1 internal capacitance is removed
(`w0_2_noC_xd1_internal`).

## What this implies for #735

RECORD-012's two alternate placements did not recover division. The netlist
edits here agree: halving every extracted capacitor, a large reduction for
routing to achieve, still miscounts at unchanged widths. Closing #735 therefore
looks to need a front-end sizing or topology change (a decision record against
DR-019) together with shorter XD0 and XD1 routing, followed by the full
nine-corner campaign. This record does not choose that change.

## Provenance

- Source GDS SHA-256 `b3b06e8f0053de86fd7ad38f0d6524c1c02bf98564cef242df06509f78c895ca`
  (layout record `20261230-122639-870e62d1`); raw extraction SHA-256
  `c07fceff47c85e402336c1498d330f2a4913bb891b87392a2b53b48aecd0c6b5`.
- PDK revisions: `ihp-sg13cmos5l` `f7bca32694fe3d58be0cc7d9df4b9f5db7161a14`
  and `ihp-sg13g2` `5cccb161f7492697cfa52eb14dc03beb00bdca9e`.
- [Staged model manifest](../corners/pex-dr019-diag/staged_pdk.sha256.csv). The
  model libraries and `mosvar.osdi` have RECORD-012's digests. `psp103.osdi` and
  `psp103_nqs.osdi` are a different compilation and do not.
- One Spot batch job, `klt-sim-01ee7fcde8d8`, ngspice-47, runner klt 0.10.0,
  client klt 0.10.17.dev469+g7d787d69e6a3. 28 of 28 units returned.
  [Full report](../corners/pex-dr019-diag/report.json.gz), with per-unit logs for
  `base` and the three passing width variants beside it.

To reproduce, run `gen_maxfreq_requests.py detail --pex` for the one unit, then
follow the header of
[`diag_parasitics.py`](../testbench/diag_parasitics.py).
