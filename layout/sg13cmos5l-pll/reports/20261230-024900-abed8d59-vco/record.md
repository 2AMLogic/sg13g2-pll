# PLL SG13CMOS5L layout record — `20261230-024900-abed8d59-vco`

- **klt**: `klt 0.8.0`
- **PDK variant requested**: `ihp-sg13cmos5l`
- **PDK resolved**: `ihp-sg13cmos5l` at `/home/ubuntu/.cache/loom/session-scratch/f3f2619f-20b2-4d48-9b4a-edf18ebb6255/pdk759/root` (via --pdk-root flag)
- **Deck**: `sg13cmos5l` (`sha256:5a43b8eb0e1a4c228169cd33d820bf75ca5640812587f68c07f24f4aa2a1738f`), device classes: nfet, pfet, cap_cmomi, cap_cmomf, resistor

## Verdict: **45 / 45 devices drawn**, **45 / 45 DRC-clean**, **45 / 45 re-extracted matching the schematic**; 1 / 1 blocks composed and routed (33 nets), 1 DRC-clean, 1 device-count-matched, **1 / 1 LVS `match`**

Drawn *and routed* by this repo's own `cmos5l_devices.py` / `cmos5l_route.py` — at an earlier pin, every `klt gen` generator and `klt gen-compose`'s router rejected the `ihp-sg13cmos5l` PDK family (klayout-tools#1462); **this run's own re-probe (below) shows that gap fixed at the current pin**, but `klt gen-compose`'s own router was separately measured routing only 1 of 13 nets on this design's smallest block past that fix -- the unsolved layer/track assignment across nets that is tracked open as klayout-tools#1962, the gap the closed klayout-tools#1467 channel-track fix hands off to -- that measurement predates this pin and has not been repeated against it this run, so this flow continues to draw and route via this repo's own `cmos5l_devices.py`/`cmos5l_route.py` rather than switching to `klt gen-compose`'s router on the strength of an unconfirmed fix. **Verified entirely by `klt`**: `klt drc --deck sg13cmos5l`, `klt extract --deck sg13cmos5l --pdk ihp-sg13cmos5l` and `klt lvs`. Every device not drawn is a recorded, tracked upstream gap — see `layout/sg13cmos5l-pll/README.md`'s friction log, never a silent drop.

### Per-block

| Block | Groups drawn | Devices drawn | Devices | Group DRC clean | Group re-extract matches | Composed | Nets routed | Block DRC | Block re-extract matches schematic | Block LVS |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `vco` | 35/35 | 45 | 45 | 45 | 45 | yes | 33 | clean | yes | **match** (devices 45/45, nets 33/33) |

### Routing

`klt gen-compose` was re-probed this run against a throwaway two-pad cell on this same PDK, once placement-only and once with `routing` — the raw responses are `gen-compose.probe.*.json`:

- placement-only: exit 0 (accepted)
- with `routing`: exit 0 (accepted)

**Both probes above are now accepted.** That rejection was the gap **klayout-tools#1462** tracked, and it **closed upstream on 2026-08-30T04:31Z**; the current pin (see `layout/requirements.txt`) is on or after that fix, so `klt gen-compose`'s router no longer rejects the `ihp-sg13cmos5l` PDK family outright on this throwaway two-pad probe cell. That is **not**, by itself, confirmation that `gen-compose`'s router handles a real multi-net block — which is what the next probe measures.

#### Generator-drawn footprints, re-measured

klayout-tools#1462 — the gap that made this flow draw its own footprints — is closed, and `klt gen mos_array`/`res_array` do now draw on `ihp-sg13cmos5l`. Drawing is not the bar, though: a generator-drawn footprint has to carry the **ratified thick-oxide flavour** (DR-002 Decision 0), put a **biased, schematic-named body** under every PMOS, and report **terminal columns at least 0.6 µm apart** so `cmos5l_route.py`'s riser scheme can escape them. Each is measured below on this design's own group parameters, with the raw responses in `gen.probe.*.json` / `drc.genprobe_*.json` / `extract.genprobe_*.json`:

| Generator probe | Source group | Draws | DRC | Extracts as | Riser column pitch | Body port | Unbiased PMOS bodies |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `mos_array` (`mos_nfet`) | `vco_nfet_w2_l0p28_XS1` | yes | clean | `nfet`×1 → `sg13_lv_nmos` | 0.35 µm ❌ under 0.6 µm | **no** | 0 |
| `mos_array` (`mos_pfet`) | `vco_pfet_w5_l0p28_XS1` | yes | clean | `pfet`×1 → `sg13_lv_pmos` | 0.35 µm ❌ under 0.6 µm | **no** | 0 |
| `res_array` (`res`) | `vco_resrhigh_w0p5_l8` | yes | clean | `rhigh`×1 | 8.42 µm ✅ | **no** | 0 |

`drc_hints.notes[]` the generator itself reported on these requests:

- `family 'sg13cmos5l' declares no S/D implant role ('nplus') for flavor 'nfet' -- no implant mask was drawn`
- `family 'sg13cmos5l' declares no S/D implant role ('pplus') for flavor 'pfet' -- no implant mask was drawn`
- `params.voltage_flavor 'thick_oxide' has no marker layer resolved for the resolved PDK family ('sg13cmos5l') -- no marker was drawn`

Interconnect is therefore drawn by `cmos5l_route.py`: one vertical `Metal2` riser per device terminal, one horizontal `Metal3` trunk per net in a channel above the row, `Via1`/`Via2` between them, and the net name written on `Metal3.pin` (30/2) — the layer this deck's own `EXTRACTION_DECK.metal_labels` reads. Every net and every terminal's net membership comes from `plan.json`'s own `groups[].members[].ports` map, which is derived from the committed schematic netlist rather than typed in.

| Block | Terminals routed | Nets | Wire length (µm) | Nets the layout cannot complete |
| --- | --- | --- | --- | --- |
| `vco` | 159 | 33 | 5553.87 | — |

### Devices recorded but never drawn

- none: every planned device was drawn.

### LVS status

`klt lvs` is run per composed block against that block's own committed schematic netlist (derived into the plain-element reference form and committed as `<block>.reference.spice`, so this evidence is self-contained). Per-block, read out of `lvs.<block>.json` rather than asserted:

- `vco` — **match**, devices 45/45, nets 33/33, pins 33/6; `mismatch_count` 1 (topology.flattened: 1)

The reference for every block is the plain-element text this run itself derived from the committed schematic netlist and committed as `<block>.reference.spice`: MOS/resistor `X` cards converted by `klayout_tools.netlist_normalize` (the same conversion `reference.form: "subckt-call"` performs); each `cap_cmomi` card rewritten into the unit-suffixed `X ... cap_cmomi W=<um>U L=<um>U` shape `klt lvs`'s custom-device-class reader (klayout-tools#1942/#1944, carried at this repo's pin) recognises, with `m=` expanded one card per unit to match the one-marker-per-unit footprint; and each converted resistor card given the resistance `klt extract` itself computes for the card's own `L`/`W` (`klayout_tools.extract.resistor_r_ohm_for_geometry`) plus its `A`/`P` in the reader's SI units (`A=<um^2>P`, `P=<um>U`, issue #646). Resistor blocks also carry `options.compare_parameters` naming every parameter of every drawn-resistor class, so `L`/`W`/`A`/`P` take part in the compare instead of being disclosed as `device.geometry_not_compared`. The rewrite is caller-side because no request shape derives the card itself -- see the README's LVS section and friction log.

### Device flavor

sg13_hv_nmos/sg13_hv_pmos (3.3V thick-oxide CMOS) throughout, per spec/decision-records/DR-002-supply-device-flavor.md Decision 0

See `plan.json` for the full derived device plan, `build.json` for the per-group and per-block results, and `drc.<cell>.json` / `extract.<cell>.json` / `lvs.<block>.json` for the raw `klt` responses each claim above was read out of.
