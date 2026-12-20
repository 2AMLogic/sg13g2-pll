# sg13cmos5l-klt-pex-signoff

`klt pex` envelopes (T1 item 7, issue #152) for the routed blocks of the
layout record the manifest's `4.analog` citation names. That is
`20261010-012952-a4ca1b8` since #195 (RECORD-002); RECORD-001 measured
`20261003-183059-dc5644a`. This slug is separate from
`../sg13cmos5l-postlayout-pex-pvt/` (ngspice PVT campaign) because item 7
accepts only a `klt pex` JSON envelope, which that campaign never produced.

```
dut/        schematic legs (flattened from design/sg13cmos5l/netlist/ by
            flatten-schematic.py) + the klt sim testbench bodies
requests/   klt sim request JSONs (one nominal corner each)
reports/    verbatim `klt pex --format json` envelopes -- what the manifest cites
records/    RECORD-NNN, append-only
compare640/ issue #519's matched 640 MHz schematic-vs-PEX divider comparison (RECORD-006)
run-klt-pex.sh          regenerates one reports/pex.<block>.json
flatten-schematic.py    hierarchical design netlist -> one flat .subckt
```

`PDK_ROOT=<parent of ihp-sg13cmos5l> [KLT=<klt>] [PEX_WORK=<dir>] ./run-klt-pex.sh <pfd|cp|loop_filter|vco|divider_chain|lock_detector>`

The runner binds to the directory of the manifest's `4.analog` citation, the
same derivation the gate uses, so it cannot run against a record the gate does
not check. `PEX_WORK` keeps klt's working directory (the extracted
`pll_<block>.pex.spice`) instead of deleting it. The committed envelopes were
produced with `klt 0.6.0+g1eb3e4bfd0f5` and ngspice-46 (see each RECORD);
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

`divider_chain`'s evidence is **stale-pending** (#519 in `STALE_PENDING`):
its design export carries the #515 repair while the gated envelope and leg
still describe the pre-repair layout. The regenerated leg and nominal
envelope are archived, not promoted, under `reports/refresh519/` until the
successor layout passes six-block LVS (#646) and both legs pass all four
640 MHz cases (RECORD-005 §§7–8). The successor record `20261220-151915-125f9674`
passes six-block LVS (#650), and RECORD-006 ran the comparison: the repaired
schematic divides by 64 and by 127 at all four points, the parasitic-extracted
chain does not toggle FB at 640 MHz, so the entry stays and the manifest is
unchanged. `reports/refresh519/successor-20261220-151915-125f9674/` keeps the
six nominal envelopes RECORD-006 re-produced on that record, uncited, for the
promotion once the extracted leg passes.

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

**`cp` is fresh again (#195, RECORD-002).** Issue #165 / DR-010 replaced
`cp_dumpbuf` (source follower -> tracking 5T-OTA pair). From #165 until #195,
`cp` was carried as a `STALE_PENDING` entry. #195 redrew `pll_cp` (LVS
`match` 28/28 devices, 22/22 nets, DRC and ERC clean), re-flattened the leg,
re-ran all five envelopes against the new record, and emptied
`STALE_PENDING`. The mechanism is kept and negative-tested. **The cp
envelope still measures only the output current**, at DC, with one leg
steered to `VOUT`. It does not observe `VDUMP` tracking, so the DR-010
buffer's post-layout behaviour is not evidenced here (see RECORD-002's
limits).

This proves **nominal evidence integrity**, not a complete PVT or spec pass:
one corner per block, no `limits` declared. All six routed blocks are gated
since #157 (RECORD-004); a `pex.<block>.json` for a block the gate does not
list still fails the check.
