# sg13cmos5l-klt-pex-signoff

The nominal `klt pex` envelopes cover six routed blocks (T1 item 7, #152).
For the re-floorplanned VCO, [RECORD-016](records/RECORD-016-ring-first-row-vco-nominal-pex.md)
binds analog item 7 to layout record `20261230-024900-abed8d59-vco`. The
other five envelopes bind by GDS hash to `20261230-184536-558d9e4a`, the full record named
by the manifest's `4.analog` citation. [RECORD-017](records/RECORD-017-dr019-divider-nominal-pex.md)
records the DR-019 divider refresh and [RECORD-018](records/RECORD-018-dr024-divider-nominal-pex.md)
the DR-024 sizing change. The compact DR-024 layout supplies the current divider envelope.
[RECORD-019](records/RECORD-019-dr024-compact-divider-nominal-pex.md)
This slug is separate from `../sg13cmos5l-postlayout-pex-pvt/` (ngspice PVT
campaign) because item 7 accepts only a `klt pex` JSON envelope, which that
campaign never produced.

```
dut/        schematic legs (flattened from design/sg13cmos5l/netlist/ by
            flatten-schematic.py) + the klt sim testbench bodies
requests/   klt sim request JSONs (one nominal corner each)
reports/    verbatim `klt pex --format json` envelopes -- what the manifest cites
records/    RECORD-NNN, append-only
compare640/ issue #519's matched 640 MHz schematic-vs-PEX divider comparison (RECORD-006)
refresh683/ #683's retained cp parasitic netlist, extracted-side testbench copies and per-leg corner decks (RECORD-012)
run-klt-pex.sh          regenerates one reports/pex.<block>.json
flatten-schematic.py    hierarchical design netlist -> one flat .subckt
```

`PDK_ROOT=<parent of ihp-sg13cmos5l> [KLT=<klt>] [PEX_WORK=<dir>] ./run-klt-pex.sh <pfd|cp|loop_filter|vco|divider_chain|lock_detector>`

The runner asks `manifests/check_pex_coverage.py --print-gds <block>` for
its input. A block's `layout_record` entry in `leg-provenance.json` selects
its published single-block refresh. Blocks without that entry use the full record. `PEX_WORK` keeps klt's working directory (the extracted
`pll_<block>.pex.spice`) instead of deleting it. The committed envelopes are
klt 0.8.0 / KLayout 0.30.12 / ngspice-47 (RECORD-011 and RECORD-012; before
#519, `klt 0.6.0+g1eb3e4bfd0f5` and ngspice-46 -- see each RECORD);
pin `klayout==0.30.12` in the venv after `setup-venv.sh`, which resolves a
newer wheel, when an envelope must name the engine the grade job pins. The installed
`psp103`/`psp103_nqs`/`mosvar` OSDI objects target OSDI v0.4. ngspice-46
loads them. ngspice-42 (OSDI v0.3 only) fails at model load. `--backend batch`
refuses `osdi_preload`.

Every request is a single corner and runs with `--backend local`. A
multi-corner or Monte Carlo version must be expressed as `klt sim` corners /
`monte_carlo` and dispatched to the batch fleet; none was run here.
`lock_detector`'s envelope landed in #157 (RECORD-004) — it was withheld
through #152's audit because the committed PEX snapshot predated the #136
substrate-split re-route. Since #519 (RECORD-005) its leg declares the pins
in the extracted, alphabetical order (`DN,LOCK,UP,VDD,VSS`): `klt pex` reuses
the testbench's positional `Xdut` line on both legs, and the pinned klt 0.8.0
orders the extracted `.SUBCKT` alphabetically, so any other order trips its
`pin_order_mismatch` pre-flight.

**Earlier sized divider (#519, RECORD-011).** From #515 until #519's
promotion its evidence was **stale-pending**: the design export carried the
XD0 repair (then the DR-017/DR-018 sizing) while the gated envelope and leg
described the pre-repair layout, so the block sat in `STALE_PENDING` and the
manifest withheld `7.digital`. The chain of records under `reports/refresh519/`
and `records/` is the history (RECORD-005 layout refresh, RECORD-006 the failed
first extraction, RECORD-007 to RECORD-010 the loading diagnosis, the floorplan
remedy and the sizing, each candidate archived uncited). RECORD-010's second
candidate, record `20261221-034901-49a4c45a`, passes the matched 640 MHz
comparison 8 of 8 on its own full extraction, and RECORD-011 promotes it: the
sized leg is `dut/pll_divider_chain.schematic.sp`, the six canonical envelopes
are bound to that record. Five use the #652 successor archive's bytes. The
divider envelope was re-run against the sized flat leg, and its retained
extraction matches the R11 raw netlist byte for byte. R11 used the
hierarchical schematic snapshot of the same export and the direct extracted
DUT derived from that raw netlist. `STALE_PENDING` was empty as of #519, and `4.digital`,
`7.digital` and `11.digital` grade `met` again. The mechanism is kept and
negative-tested.

`compare640/` is that comparison: the retained PEX netlist of the candidate
GDS, its presentation as the max-frequency bench's DUT (`build-extracted-dut.py`),
the `.ic` map, both legs' staged decks and requests, the per-period counts and
`score.py`, the pass criterion. It is two legs at four operating points, not a
single-corner `klt pex` delta, so it is not an item-7 envelope and cannot be
cited by the manifest; the record carries it.

## Integrity gate (issue #170)

`manifests/check_pex_coverage.py` (run in `.github/workflows/signoff.yml`,
negative-tested by `manifests/test_check_pex_coverage.py`) validates all six
envelopes, not just the two the manifest cites: status pass, body bias
`biased` with zero unbiased devices, block identity and
`provenance.input.content_hash` against the GDS in the authoritative layout
record (the record's own GDS path, or the exact `reports/objects/<sha256>`
store target its `record_store.py` symlink resolves to -- the path klt records
for a deduplicated record, #646), and that each `dut/pll_<block>.schematic.sp` leg equals a fresh
re-flatten of its `design/sg13cmos5l/netlist/` export. `leg-provenance.json`
records the export, leg and flattener hashes. When a design export changes the
gate fails and names the block: the evidence is stale and must be regenerated
(re-flatten, `run-klt-pex.sh`, re-verify); editing the hashes alone cannot pass
because the re-flatten compare is independent. Old results are never rewritten.

**`cp` is fresh since #683 (RECORD-012).** Issue #165 / DR-010 replaced
`cp_dumpbuf` (source follower -> tracking 5T-OTA pair), #671's Amendment 1
re-sized six of its devices, and each time the `cp` export moved ahead of
its layout: `cp` was carried as a `STALE_PENDING` entry from #165 until
#195, and again from #671 until #683. #683 redrew `pll_cp` for the Amendment
1 sizing (LVS `match` 28/28 devices, 22/22 nets, DRC and ERC clean),
re-flattened the leg, re-ran all six envelopes against the new record, and
emptied `STALE_PENDING`. The mechanism is kept and negative-tested. **The cp
envelope now observes the dump buffer.** Each cp request measures the output
current as before and, beside it, `VDUMP`, `VOUT` and the tracking offset
`VDUMP - VOUT` on both legs: `VDUMP` is an internal node of the nine-pin
DUT on both legs (the extraction's star hub keeps the net's name), read
hierarchically as `v(xdut.vdump)`, a post-analysis vector read that adds no
element. `check_pex_coverage.py` holds cp to those rows (`CP_TRACKING`). At
the nominal 10 uA point the offset is -76.0 / +71.9 mV on the schematic leg
and -76.3 / +72.2 mV extracted. One point, no `limits`: the post-layout
tracking PVT campaign is #672's.

This proves **nominal evidence integrity**, not a complete PVT or spec pass:
one corner per block, no `limits` declared. All six routed blocks are gated
since #157 (RECORD-004); a `pex.<block>.json` for a block the gate does not
list still fails the check.
