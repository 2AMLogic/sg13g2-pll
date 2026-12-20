# RECORD-006: divider_chain 640 MHz schematic-vs-PEX comparison: schematic leg exact, extracted leg does not toggle FB; promotion withheld (issue #519)

- **Slug**: `sg13cmos5l-klt-pex-signoff`
- **Issue**: #519. This is the matched 640 MHz comparison RECORD-005 §7 left
  pending, on the successor layout record `20261220-151915-125f9674` (#650):
  the repaired schematic against the parasitic-extracted redrawn divider, same
  drive, word, timestep and scoring window. RECORD-001..005 and the earlier
  layout records are unchanged.
- **Status of #519**: **not delivered.** The schematic leg is `exact` at all
  four points. The extracted leg produces no FB edge at any of them (`fb-stopped`
  in the collector; CKIN runs, the first stage misses clocks): under the `klt pex`
  lumped-RC model the median 10%–90% rise time at the first stage's output
  (`xdiv.ck1`) increases from 0.316 ns to 1.064 ns (§5). The issue's own
  gate -- "retain pending status until fresh evidence supports restoration" --
  therefore holds: `4.analog`, the leg, the nominal envelopes, `STALE_PENDING`
  and the digital citations are exactly as RECORD-005 left them (§6).

## 1. What this record delivers

| Item | Where |
| --- | --- |
| Retained PEX netlist of the candidate GDS | `compare640/pex/pll_divider_chain.pex.spice` |
| Extracted leg's DUT, `.ic` map and their builder | `compare640/dut/`, `compare640/build-extracted-dut.py` |
| Both legs' staged decks, requests, manifests, PDK/DUT stamps | `compare640/schematic/`, `compare640/extracted/` |
| Per-period counts and verdicts, the `klt sim` reports, each unit's ngspice stdout | `compare640/results/` |
| The pass criterion, machine-checked (exit 1 today) | `compare640/score.py`, `compare640/results/summary.json` |
| Local probes that isolate the cause | `compare640/diag/` |
| Six nominal envelopes re-produced on the successor record, uncited | `reports/refresh519/successor-20261220-151915-125f9674/` |

## 2. Inputs and identities

| Artifact | Identity |
| --- | --- |
| Candidate layout record | `layout/sg13cmos5l-pll/reports/20261220-151915-125f9674/` (#650): all six blocks LVS `match`, extract `extracted`, DRC `clean` at klt 0.8.0 / KLayout 0.30.12 |
| `pll_divider_chain.gds` | `sha256:49c33ed0bf3a526eb86f7ba66ba903846112ea28388aaa0d65d9dee626323a9a` (a `record_store.py` symlink to `reports/objects/<that sha256>`; the other five block GDS are byte-identical to `20261010-012952-a4ca1b8`) |
| `lvs.divider_chain.json` | `match`, 394/394 devices, 181/181 nets, 0 errors, against `divider_chain.reference.spice` (`sha256:f58ddf8d…e916c`) |
| Design export | `design/sg13cmos5l/netlist/divider_chain.spice` `sha256:eb91753a…28b0`; a fresh `flatten-schematic.py` run reproduces RECORD-005's archived leg (`sha256:37f31345…beb6`) byte for byte |
| Retained PEX netlist | `compare640/pex/pll_divider_chain.pex.spice`, `sha256:a112e375c39b024b686e100d7dcf522fce6d98ff4f965ee91b2db55071c775cb`, 31 758 lines, 394 devices, 181 nets |
| Schematic leg | `sim/sg13cmos5l-divider-max-frequency/netlist-snapshots/divider_chain_repaired.spice` `sha256:dbf50e9f…8a8a` (RECORD-003's chain) |
| Extracted leg | `compare640/dut/divider_chain.pex.spice` `sha256:d3105189…a24`: the retained netlist with two lines renamed (§3) |
| `.ic` map | `compare640/dut/ic-map.json`, `sha256:fab411a3…fe036`, 26 nodes |

## 3. The extracted leg

RECORD-005 §7 planned to retain the netlist from `klt pex --extract-only`.
At the pinned klt 0.8.0 that mode cannot be reached: with no testbench it
exits 1 (`at least one testbench request is required`), with one it exits 1
(`--extract-only cannot be combined with a testbench request`). Both error
documents are archived in `compare640/pex/klt-0.8.0-extract-only-*.json`;
the current klt (0.10.9.dev15) runs the mode and yields the same netlist bytes
(`a112e375…`). The retained netlist is therefore the `-o` output of the
nominal envelope run itself (`run-klt-pex.sh divider_chain` with `PEX_WORK`,
klt 0.8.0 / KLayout 0.30.12): the same GDS, deck, top, declared pins and tool
build the nominal envelope measured. Filed as 2AMLogic/klayout-tools#10050.

`build-extracted-dut.py` presents that netlist as the bench's DUT. The deck
instantiates `divider_chain` with the design export's port order, so the
builder renames the PEX subcircuit to `divider_chain`, reorders its formal
ports to the bench's order, and ties the PEX global `vsubs` to 0 V at the
deck's top level (the bias the deck gives `sub!`). Lines 23 and 31758 of the
retained netlist are the only ones that differ; every device and parasitic
card is verbatim. The builder refuses an unexpected port list, a second
`.subckt`, a missing `vsubs`, or any of the 26 latch nets not being drawn.

**A wrapper subcircuit must not be used.** The first form wrapped the PEX
netlist in `.subckt divider_chain … Xpex … pll_divider_chain` and mapped the
latch states to `xdiv.pex.XD0_XDFFQ_M`, as RECORD-005 §7 sketched. ngspice-47
then reports `Warning : IC on non-existent node` for all 26 `.ic` entries and
drops the symmetry break: the operating point falls back to gmin stepping and
the count is not the bench's measurement. With the PEX subcircuit instantiated
directly (`.ic v(xdiv.XD0_XDFFQ_M)`, the form `dut/tb_divider_chain.sp`
already drives this netlist with) all 26 resolve and the latch nodes start at
exactly 0 V. Operating-point-only probes on the same deck pin this down: a
wrapper, a PEX-first ordering, and a wrapper around any node (`ck1`, ports
included) all drop the `.ic`; direct instantiation keeps it. The warning can
appear only on stderr. For each unit, `score.py` reads the 26 latch nodes
from the hash-checked deck and requires a 0 V entry for every one in
stdout's initial transient solution. A missing table, missing node or wrong
voltage fails the unit.

The first extracted submission used that wrapper (jobs
`klt-sim-16f193013f84`, `klt-sim-cb6a54c9a9da`). It was abandoned as soon as
the local probe showed the warning and was never attached or collected;
nothing from it is evidence.

## 4. Decks, pinned PDK, batch route

Both legs were rendered by `gen_maxfreq_requests.py coarse --units` with the
four matched points. The schematic leg's decks are byte-identical to
RECORD-003's committed coarse decks for the same units (sha256
`6dd718ef…`, `83cd6a94…`, `57676341…`, `2c8db2b2…`). The extracted leg's
decks differ from them in the 26 `.ic` node names only (every non-`.ic` line
compared equal), through the new `--ic-map` option; its per-unit `timeout_s`
is 3000 s instead of 900 s because the parasitic netlist is several times
slower -- a scheduling bound, not a deck property.

Model bytes: the generator staged the pinned legacy tree
`ihp-sg13cmos5l 607e18d4bd9214a52575c194b4181ef449f9252f`, materialised from
its exact-commit tarball (sha256
`a9f30df3b7c9e6eb12bd2fa5213651fa299841e9a39ed0c8f797ef99e0e8658e`) beside a
symlink to the installed `ihp-sg13g2` (tag v0.3.0, the pin), so the model
symlinks resolve as RECORD-003's did. `compare640/*/staged_pdk.sha256.csv`
is row for row RECORD-003's manifest (11 files, same source paths and
sha256), identical between the legs, and the fleet's own `unit.json`
`includes` hashes equal it. The host install at `/home/ubuntu/share/pdk` is
not that tree: it is the `f7bca326…` install of `sim/README.md`'s install
step, whose `sg13g2_moshv_*`, `sg13g2_svaricaphv_*` and OSDI bytes differ
from the pin. A first render from that install was discarded before
submission.

Every unit ran on the fleet through `klt sim --backend batch
--wait-for-capacity 600` (`--submit-only`, then `--attach` on the shard map),
submitted by klt `0.10.9.dev15+ge557e470f9c1`, run by ngspice-47:

| Leg | Shape | Jobs | Unit status |
| --- | --- | --- | --- |
| schematic | 4 units, 2 per job, pool width 1, 900 s per unit | `klt-sim-764d6e979740`, `klt-sim-e51a402d087f` | 4 x `pass` |
| extracted | 4 units, 1 per job, pool width 1, 3000 s per unit | `klt-sim-27b057571c1f`, `klt-sim-796c2639e5f8`, `klt-sim-cf6022f3bd3e`, `klt-sim-1590fda1951f` | 4 x `pass` (exit 0) |

Two more extracted jobs (`klt-sim-8559e5aa2be1`, `klt-sim-31909ac4f9e0`, the
two N=127 units at a 3400 s bound) were submitted as a hedge against the
3000 s bound, which the originals did not reach; they are not evidence.
Each leg was collected by `collect_maxfreq.py --phase coarse` into its own
`results/<leg>/`, pointed at that leg's generator directory.

## 5. Results

To pass, each fleet unit must report `pass`. Its deck hash, the staged deck
list and the collector CSV row must match the bytes of the archived deck.
The included `decks/divider_chain.spice` must match the leg's source in §2
byte for byte. The scorer checks ngspice's reported analysis temperature
against the point and verifies the 26 latch voltages, then uses the collector to
recompute the counts and verdict from stdout against the leg's scoring
window. The CSV must agree. Both legs must be `exact` on at least
`SCORE_PERIODS = 4` settled FB periods, with exactly N rising CKIN edges in
every half-open interval `[FB rise, next FB rise)`. A hot N=127 period of 126 fails even if both legs agree.

| Point | N | Schematic: verdict / scored periods / CKIN edges per period / engine s | Extracted: verdict / scored periods / CKIN edges per period / engine s |
| --- | --- | --- | --- |
| `mos_tt` / 27 °C / 3.3 V, 640 MHz | 64 | `exact` / 5 / 64 64 64 64 64 / 167 s | `fb-stopped` / 0 / none / 1388 s |
| `mos_tt` / 27 °C / 3.3 V, 640 MHz | 127 | `exact` / 5 / 127 127 127 127 127 / 337 s | `fb-stopped` / 0 / none / 2596 s |
| `mos_tt` / 125 °C / 3.3 V, 640 MHz | 64 | `exact` / 5 / 64 64 64 64 64 / 166 s | `fb-stopped` / 0 / none / 1595 s |
| `mos_tt` / 125 °C / 3.3 V, 640 MHz | 127 | `exact` / 5 / 127 127 127 127 127 / 337 s | `fb-stopped` / 0 / none / 2642 s |

`score.py`: **COMPARISON FAIL** (exit 1), 4 of 8 leg/point results `exact`. Every unit ran to `TSTOP` with exit 0. The initial transient tables in `results/<leg>/stdout-<unit>.txt` show all 26 latch nodes at the requested 0 V in all eight runs. All four extracted units are `fb-stopped`. Engine time on the fleet: schematic 1008 s over four units, extracted 8221 s; the parasitic netlist costs about 8x the schematic's per point. `results/summary.json` holds the per-unit verdicts, counts, durations and deck hashes. `python3 -I sim/sg13cmos5l-klt-pex-signoff/compare640/score.py` reproduces the verdict from the committed files.

Corner coverage: two corners (`mos_tt` at 27 °C and 125 °C, 3.3 V), two
programming words, one frequency, two legs -- eight leg/point results. This
is a modulus check of the #515 repair, not a maximum-frequency sweep and not
PVT.

**What the extracted leg did.** `score.py` exits 1: **COMPARISON FAIL**, 4 of
8. On every extracted unit ngspice ran to `TSTOP` with exit 0, CKIN produced
its 525 (N=64) or 1029 (N=127) rising edges, no `.ic` was dropped, and FB
never crossed VDD/2: the collector finds fewer than two FB edges in the
window and records `fb-stopped`. This is not a 126-count modulus miss; the
chain does not get as far as a wrong count.

**Cause, isolated on the local host** (`compare640/diag/`: the N=64,
`mos_tt`/27 °C deck with the transient cut to 64 ns and fifteen nodes dumped
at 20 ps; up-crossings of VDD/2 counted per node):

| Leg | `ck` | `ck1` | `ck2` | `ck3` | `ck4` | `ck5` | `fb` | XD0 `dffq.m` |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| schematic | 41 | 20 | 10 | 5 | 3 | 2 | 1 | 21 |
| extracted (PEX, as submitted) | 41 | 5 | 3 | 2 | 1 | 1 | **0** | 15 |
| extracted, the install's model files instead of the staged pin | 41 | 5 | 3 | 2 | 1 | 1 | **0** | 15 |
| extracted, every capacitor removed (R kept) | 41 | 20 | 10 | 5 | 3 | 2 | 1 | 21 |
| extracted, as submitted, at a 100 MHz CKIN (128 ns) | 13 | 6 | 3 | 2 | 1 | 1 | 1 | 7 |

The dumps are `compare640/diag/run/waves-*.txt.gz` (`summarize.py` reproduces
the table, `summary.txt` is its output); `make_probes.py` re-renders the probe
decks from the committed ones, and `diag/run/*.sp` are those decks. With
the four schematic latch vectors addressed through the schematic hierarchy,
ngspice-47 reproduced the decompressed `waves-schematic.txt.gz` byte for
byte (sha256 `73b328623889a6f095ae9f9f13938ad7b3a89cff5f33d8898396bf399181ce22`).
The 100 MHz row divides by two at every stage, as the nominal envelope says.

Removing the PEX capacitances restores the schematic edge counts. With
capacitances present, XD0 misses clock edges. In the two 64 ns, 640 MHz
as-submitted traces, the first rising 1.65 V crossing at `xdiv.ck1` occurs
7.902 ns after transient start for the extracted leg and 2.157 ns for the
schematic. The median rise time from 0.33 V to 2.97 V (10%–90% of VDD) is
1.064 ns over five extracted rises and 0.316 ns over twenty schematic rises.
Each crossing time is linearly interpolated between adjacent 20 ps samples. The
model files are not the cause: the install's set, the one the nominal
envelope ran, gives the same counts as the staged pin. The slowdown is the
extracted wire capacitance, not the device cards: the PEX
netlist carries **16.3 pF to `vsubs` over 181 nets** (mean 90 fF) besides its
coupling capacitors -- `ck1` 154 fF, `mod0` 129 fF, the XD0 latch nodes 66 fF
each -- on a route of 234 415 µm (RECORD-005 §2), against a schematic that
carries none. Whether that capacitance is what the silicon will see, or the
`sg13cmos5l` deck's parasitic model overstates it for this route, is the open
question; it is a PDK/deck/tool question before it is a circuit one
(`CLAUDE.md`), and it is not settled here.

The same PEX netlist divides by 64 at 100 MHz with the install's models in the
nominal envelope (RECORD-005 §4, `-0.002 %`), so the extracted chain works
with a 10 ns clock period, 6.4 times the 1.5625 ns period at 640 MHz.

## 6. What is deliberately unchanged

The issue's acceptance criteria make the promotion conditional on all four
matched points passing on both legs, so none of it was applied:

- `4.analog`, `2.*`, item 3, `7.*`, `11.analog` keep their citations; `4.digital`,
  `7.digital`, `11.digital` stay uncited; `STALE_PENDING` still names
  `divider_chain` (#519); `dut/pll_divider_chain.schematic.sp`,
  `leg-provenance.json` and the six committed `reports/pex.<block>.json` are
  RECORD-005's state; `manifests/sg13g2-pll.tier-report.json` is untouched
  (11 of 22 rows `met`).
- `manifests/check_pex_coverage.py` now accepts, beside the record's own GDS
  path, exactly the object-store target that GDS's symlink resolves to when
  that object is named by the GDS's sha256 -- the path klt records for a
  deduplicated record (RECORD-005 §6) -- with the recorded-hash check
  unchanged. This half of the #646 obstacle is independent of the comparison
  and is needed by any future promotion; another block's object, an arbitrary
  path or name, a store outside the record tree and a stale hash still fail
  (seven regression cases). It changes no verdict today: the authoritative
  record is not deduplicated.
- The six nominal envelopes were re-produced on the successor record (klt
  0.8.0, KLayout 0.30.12, ngspice-47, one corner; all `status: pass`,
  `body_bias: biased`; every delta equal to the committed envelope to the
  printed digit; `pex.divider_chain.json` byte-identical to RECORD-005's
  archived copy). They are kept uncited under
  `reports/refresh519/successor-20261220-151915-125f9674/` so the promotion
  does not have to re-run them. A first pass made before KLayout was pinned in
  the venv (`setup-venv.sh` resolves 0.30.14) gave the same verdicts, deltas
  and extracted netlist, and was replaced.

## 7. Friction, disclosed

- `klt pex --extract-only` is unreachable at klt 0.8.0 (§3). Runs as
  documented on the current dev build; filed as 2AMLogic/klayout-tools#10050.
- ngspice-47 silently ignores `.ic` on every node of a subcircuit reached
  through a wrapper subcircuit instance, while the same nodes resolve one
  level deep (§3). `score.py` guards it.
- `klt sim --cancel` could not read the job status through this host's
  provision script (`S3 would not say what …/status.json holds`); one of the
  two abandoned jobs stayed in the fleet until it exited (1814 s). Two
  `--attach` calls failed the same way once each and succeeded on retry.
- `layout/bin/setup-venv.sh` resolves KLayout 0.30.14, not the 0.30.12 the
  grade job pins; `layout/requirements.txt` is unchanged.
- The nominal envelopes name the PDK only as an install path (klt 0.8.0
  records `provenance.pdk.version: null`), as every committed envelope does.
  That install is the `f7bca326…` tree, not the `607e18d4` pin the
  comparison's model bytes were staged from. The comparison and the nominal
  envelope therefore do not share model bytes; both are stated, neither is
  inferred.

## Conditions

- **Tools**: klt 0.8.0 (PyPI release, `layout/requirements.txt` pin) with
  KLayout 0.30.12 pinned in the worktree's `layout/.venv` (extraction and
  nominal envelopes); klt `0.10.9.dev15+ge557e470f9c1` as the submitting
  client. Deck `sg13cmos5l`
  `sha256:5a43b8eb0e1a4c228169cd33d820bf75ca5640812587f68c07f24f4aa2a1738f`.
- **Simulator**: ngspice-47. Nominal envelopes `--backend local`, two cores
  each (`divider_chain` 856 s); the comparison on the batch fleet; the §5
  probes on the local host.
- **PDK revisions**: extraction from `/home/ubuntu/share/pdk`
  (`ihp-sg13cmos5l`, the `f7bca32694fe…` install). Comparison model bytes:
  the `sim/README.md` pins, `ihp-sg13cmos5l 607e18d4bd9214a52575c194b4181ef449f9252f`
  and `ihp-sg13g2 5cccb161f7492697cfa52eb14dc03beb00bdca9e`, staged beside
  every deck and verified against RECORD-003's manifest.
- **Host**: AWS dispatch worker, x86-64 Linux, shared. Nothing host-wide was
  installed or changed; the venv, the pinned-PDK tree and the work files
  lived in the worktree and `/tmp`.

## Reproduction

Run from the root of a scratch checkout of this PR. The nominal runner reads
the manifest and overwrites the local envelopes. Set `PDK_ROOT` to the parent
of the nominal install listed above and `PINNED_PDK` to the §4 comparison
tree. Export both variables. `KLT` selects the nominal klt 0.8.0 binary.
The batch commands below use the dev client on `PATH`.

```sh
signoff=sim/sg13cmos5l-klt-pex-signoff
cmp=$signoff/compare640
record=layout/sg13cmos5l-pll/reports/20261220-151915-125f9674
gds=$record/pll_divider_chain.gds
manifest=manifests/sg13g2-pll.json
work=$(mktemp -d "$PWD/compare640.XXXXXX")

# Select the candidate record and the repaired schematic for this scratch run.
jq --arg file "$record/lvs.lock_detector.json" '.evidence["4.analog"].file = $file' \
  "$manifest" > "$work/manifest.json"
cp "$work/manifest.json" "$manifest"
cp "$signoff/reports/refresh519/pll_divider_chain.schematic.sp" "$signoff/dut/"
echo "37f31345c191883631695d035e59cd71bac6985cf18f380100e49d826d7cbeb6  $signoff/dut/pll_divider_chain.schematic.sp" | sha256sum -c -
for block in pfd cp loop_filter vco divider_chain lock_detector; do
  mkdir -p "$work/pex/$block"
  PEX_WORK="$work/pex/$block" KLT="${KLT:-layout/.venv/bin/klt}" \
    "$signoff/run-klt-pex.sh" "$block" || exit 1
done

# Both GDS arguments enter the header of the extracted DUT snapshot.
digest=$(sha256sum "$gds" | cut -d' ' -f1)
python3 -I "$cmp/build-extracted-dut.py" --pex "$work/pex/divider_chain/pll_divider_chain.pex.spice" \
  --source-gds "$gds" --layout-gds "sha256:$digest" \
  --out "$work/dut/divider_chain.pex.spice" --ic-map "$work/dut/ic-map.json"
cmp "$work/dut/divider_chain.pex.spice" "$cmp/dut/divider_chain.pex.spice"
cmp "$work/dut/ic-map.json" "$cmp/dut/ic-map.json"

units=n64_mos_tt_27c_3v3_f0640,n127_mos_tt_27c_3v3_f0640,n64_mos_tt_125c_3v3_f0640,n127_mos_tt_125c_3v3_f0640
bench=sim/sg13cmos5l-divider-max-frequency
python3 -I "$bench/testbench/gen_maxfreq_requests.py" --pinned-pdk "$PINNED_PDK" \
  --dut-snapshot "$bench/netlist-snapshots/divider_chain_repaired.spice" --outdir "$work/schematic" coarse --units "$units"
python3 -I "$bench/testbench/gen_maxfreq_requests.py" --pinned-pdk "$PINNED_PDK" \
  --dut-snapshot "$work/dut/divider_chain.pex.spice" --outdir "$work/extracted" coarse --units "$units" \
  --ic-map "$work/dut/ic-map.json" --timeout-s 3000
for leg in schematic extracted; do
  stage=$work/$leg
  run=$stage/run-coarse
  results=$work/results/$leg
  mkdir -p "$results"
  klt sim "$stage/coarse.request.json" --backend batch --submit-only --wait-for-capacity 600 -o "$run" --format json
  klt sim "$stage/coarse.request.json" --backend batch --attach "$run/batch-shards.json" \
    -o "$run" --format json --report-out "$stage/coarse.report.json"
  python3 -I "$bench/testbench/collect_maxfreq.py" "$run" "$stage/coarse.report.json" \
    --phase coarse --manifestdir "$stage" --outdircorners "$results"
  # Keep the complete stdout, including the initial transient table and CKIN/FB measurements.
  jq -r '.units[] | [.id, .stdout] | @tsv' "$stage/coarse.report.json" |
    while read -r unit logfile; do cp "$run/$logfile" "$results/stdout-$unit.txt"; done
done
python3 -I "$cmp/score.py" --root "$work"   # recorded comparison exits 1
```

For the §5 probes, keep the generated decks and staged models from that run.

```sh
python3 -I "$cmp/diag/make_probes.py" --compare640 "$work" --out "$work/probes" \
  --share-pdk "$PDK_ROOT/ihp-sg13cmos5l/libs.tech/ngspice"
for deck in "$work"/probes/waves-*.sp; do ngspice -b "$deck"; done
python3 -I "$cmp/diag/summarize.py" "$work"/probes/waves-*.txt
```
