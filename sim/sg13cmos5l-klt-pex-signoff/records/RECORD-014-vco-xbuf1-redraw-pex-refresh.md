# RECORD-014: `vco` nominal PEX envelope refreshed for the XBUF1 redraw (#188, #356)

- **Slug**: `sg13cmos5l-klt-pex-signoff`
- **Issue**: #356, within PR #354 (#188). Supersedes the `vco` envelope of
  RECORD-012; earlier records are unchanged.
- **Layout record**: `layout/sg13cmos5l-pll/reports/20261225-163316-cc8284e2`,
  `pll_vco.gds` sha256
  `72577aed7432919c03b374bedae6c1b6e1a1a5ca90ced00cbec7244d2395dd30`.
  `XBUF1` is drawn as `MBP1` (8.5u) and `MBN1` (4u).
- **Legs**: `dut/pll_vco.schematic.sp` (sha256
  `b51fbef87315c8fa012eeadc49dbfc92df17b1f64e31ee7b62056f46f1609e66`, re-flattened),
  `dut/tb_vco.sp` and `requests/vco.request.json` unchanged.
- **PDK**: `/home/ubuntu/share/pdk` (`ihp-sg13cmos5l`, the `f7bca326…` install
  per its `.pdk-store.json`; a release-tarball install). **This is not the
  `sim/README.md` pin**, so the revision below is the pin, not an attestation
  of what ran: PDK ihp-sg13cmos5l revision
  607e18d4bd9214a52575c194b4181ef449f9252f. The same applies to RECORD-011's
  host runs. The envelope records no PDK version. Deck `sg13cmos5l`,
  `sha256:5a43b8eb...1738f`.
- **Tooling**: klt 0.8.0, KLayout 0.30.12 (throwaway `uvx` environment),
  ngspice-47, `--backend local`, one corner (`mos_tt`, 27 C, 3.3 V).

## Command

```
PDK_ROOT=/home/ubuntu/share/pdk KLT=<klt 0.8.0> \
    sim/sg13cmos5l-klt-pex-signoff/run-klt-pex.sh vco
```

## Result

`reports/pex.vco.json`: `status: pass`, 1 corner, no failed or errored
measurement, `body_bias: biased` with 0 unbiased devices.

| `clk_period_s` | schematic | extracted | delta |
|---|---|---|---|
| this record | 1.41962 ns | 3.60963 ns | +154.27 % |
| RECORD-012 (before the redraw) | 1.46022 ns | 3.66469 ns | +150.97 % |

## Limits

Nominal single corner only, with no spec bound applied. It does not measure
duty cycle, so it says nothing about the 45-55 % result of
`../sg13cmos5l-vco-duty-cycle` RECORD-003 after layout. The other five
envelopes were not re-run: their GDS files are byte-identical to the previous
record's and `manifests/check_pex_coverage.py` binds them.
