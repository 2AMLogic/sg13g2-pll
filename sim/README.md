# sim/ — append-only PVT evidence records

This is the first work to land here (previously "Empty until the first work
lands here" — see the repo README's "Repo layout" and `spec/porting-plan.md`
§1.3, "Testbench / corner-harness structure"). The convention below is
carried over **as-is** from `gf180-pll`'s own `sim/README.md` (itself copied
from `2AMLogic/gf180-bandgap`) per that section's own disposition table — it
is methodology, not circuit data, so it needs no per-PDK re-derivation.

## Directory / naming convention

```
sim/
  <slug>/
    testbench/            ngspice deck(s) + any generator script that builds
                           per-corner netlists from them
    netlist-snapshots/    the exact design/**/netlist/*.spice this record
                           simulated, frozen at commit time -- independent of
                           whatever the live export says today
    corners/               the PVT/sensitivity matrix definition and the raw
                           per-corner results (a CSV or equivalent)
    records/               one Markdown file per run, `RECORD-NNN-<title>.md`,
                           numbered and never edited in place
```

One directory per **claim under test**, not per run — `<slug>` names the
claim (e.g. `sg13cmos5l-loop-filter-momcap`), and every new run against that
same claim adds a new `RECORD-NNN` file, not a rewrite of an old one. A
genuinely different DUT (a different block, a different question) gets its
own sibling slug rather than being folded into an existing one.

**Records are append-only.** A record's conclusion can be superseded by a
later record (e.g. a re-run against an updated netlist), but the old record
stays in place, unedited — the evidence trail is the history, not just the
latest answer.

**Netlist provenance.** Every record's `netlist-snapshots/` freezes the
exact `.spice` export it simulated, plus the commit SHA it was frozen at (in
each snapshot's own header comment) — independent of whatever
`design/**/netlist/*.spice` says by the time someone reads the record later.

**PVT corner matrix.** The default sweep is the full process x supply x temp
matrix; any subset (e.g. a passive network with no supply-dependent device,
so "supply corner" does not apply) must state the reason explicitly in the
record, not silently drop an axis. The corner *count* is PDK-specific — see
each record for the axes it actually swept and why.

**Build the OSDI objects for the host that runs ngspice.** At the CMOS5L pin
`f7bca326`, a fresh checkout contains zero CMOS5L OSDI binaries. On every
host, including x86-64 Linux, run
`(cd "$PDK_ROOT/ihp-sg13cmos5l/libs.tech/verilog-a" && ./openvaf-compile-va.sh)`
after installing the sibling trees. It builds all six objects, including
`cap_cmomi` and `cap_cmomf`, in the CMOS5L tree. Install step 3 below lists
the compiler and output paths.

On the legacy split checkout at `607e18d4`, the two MOM capacitors were
tracked x86-64 ELF binaries and the other four objects linked to SG13G2.
Issue #59 verified the rebuilt capacitors against two campaigns on x86-64.
The arm64 macOS build still needs the numeric cross-check for a new
record. See the [historical porting note](PORTING-osdi-host-arch.md).
`sim/tools/check-osdi-arch.sh` checks object headers before a campaign loads
them. For `cap_cmomi`, `sg13cmos5l-lock-detector-window` can use a validated
closed-form substitute and records that choice in the CSV's `source` column.

**Closed-loop internal-timestep bound** and **charge-domain PFD/CP
characterization** (the other two `spec/porting-plan.md` §1.3 methodology
items carried over as-is) apply once a closed-loop or PFD/CP testbench
exists. **No record below is a transistor-level closed-loop testbench**, so
the internal-timestep bound still does not apply. The charge-domain PFD/CP
characterization is *partially* engaged as of issue #27:
`sg13cmos5l-cp-icp-trim` characterises the charge pump's own delivered
current and up/down mismatch, but at DC with the switches held static —
the *charge*-domain (per-reference-cycle, switching) part of that
methodology item is still not exercised, and that record says so in its own
"What this does not bound". As of issue #672
(`sg13cmos5l-cp-icp-trim` `records/RECORD-010-issue672-charge-per-pulse-amendment1-pvt.md`)
the charge-domain part is exercised on the `cp` alone: the signed charge per
switching pulse (UP-only, DN-only, simultaneous) across trim code, held VOUT
and PVT on the DR-010 Amendment 1 buffer, normalized per reference cycle.
An ideal source holds VOUT while the charge pump receives isolated pulses
without a `pfd`. At 10 uA and 9.375 MHz, RECORD-010's largest open-loop
prediction is 1.41 % of the reference period. In the closed-loop measurement
(`sg13cmos5l-closed-loop-real-divider` RECORD-005, #672), 13 of the 16 locked
conditions exceed that prediction in their final-20-cycle phase means, reaching
2.264 %. The seventeenth condition, `mos_tt`/27 °C/3.6 V, fails the frequency
criterion on both runs because the divider miscounts.

## Cold start

Cold-start commands and the PDK revisions this repo pins. For the inputs
and scope of a historical measurement, use its record. Checked by
`manifests/check_testbench_coverage.py` (T1
item 9, issue #179); every bench with a `records/` directory must be indexed
below and vice versa.

**Pinned PDK revisions.** One line per PDK tree, read from this section only by
`sim/tools/cold_start.py` -- the one reader the Item 9 gate and the pinned-PDK
staging helper (`sim/tools/stage_pinned_pdk.py`) share:

```
PDK-PIN ihp-sg13cmos5l f7bca32694fe3d58be0cc7d9df4b9f5db7161a14
PDK-PIN ihp-sg13g2 5cccb161f7492697cfa52eb14dc03beb00bdca9e
```

None of the 37 grandfathered records cites a full PDK commit. One records
a 12-digit checkout prefix (see "Records that cite `607e18d4...`" below).

The `ihp-sg13cmos5l` pin (issue #731) is upstream `IHP-GmbH/IHP-Open-PDK`
commit `f7bca32694fe3d58be0cc7d9df4b9f5db7161a14` (commit date 2026-10-09;
the re-stamp #250 asked for), the `ihp-sg13cmos5l/` subtree that install
step 1 below fetches as an
exact-commit tarball and `.github/workflows/netlist.yml` installs (#252). It
replaced the legacy split-repository commit
`607e18d4bd9214a52575c194b4181ef449f9252f`: the clean git checkout that was
installed at `~/share/pdk` on the worker host as of 2026-10-09 (commit date
2026-08-25; one clone in its reflog, at 2026-08-25 15:54 UTC, and no later
checkout) and the pin until #731. The move reran nothing. Each record citing
the former pin carries an `old-revision` addendum. The gate reports
these citations against the new pin. Reruns on `f7bca326...` are tracked
in #250.

The `ihp-sg13g2` pin (issue #210) is upstream `IHP-GmbH/IHP-Open-PDK` tag
`v0.3.0`, commit `5cccb161f7492697cfa52eb14dc03beb00bdca9e`. The worker's
tree is a release-tarball install (`.fetched-version` = `0.3.0`), not a git
checkout. The pin was established by a separate user-space clone of that
commit (under `/tmp`, nothing host-wide touched), compared with
`diff -rq` against the installed tree:

* every one of the commit's `ihp-sg13g2/` files is present and
  byte-identical (0 differing files);
* the installed tree only *adds* host-local products: the compiled
  `libs.tech/ngspice/osdi/*.osdi`, `__pycache__/`, and submodule content
  the tarball does not carry.

Upstream `main` has since changed 23 `ngspice/models` files, so a fresh
clone of `main` would not reproduce the run environment. Commands and
output: [`provenance-migration.md`](provenance-migration.md) § "Pin
verification".

Both pins are today's reproducibility targets. Neither proves what an
individual record ran against: several records ran on an arm64 macOS host
whose trees are unknown. At `f7bca326`, CMOS5L links most ngspice model
cards and the Verilog-A sources for `psp103`, `psp103_nqs`, `mosvar` and
`r3_cmc` into the sibling SG13G2 tree. The CMOS5L compile script writes
its OSDI outputs to `ihp-sg13cmos5l/libs.tech/ngspice/osdi/`.

An artifact-broker install labelled `f7bca326` can contain regular copies of
models, compiled OSDI objects and device symbols in the CMOS5L tree. Those
copies take precedence over the sibling's files. Use the two-tree install
below for the current pin. For the recorded divider campaign, use the
[historical closure and hash check](#historical-divider-closure).

All 37 existing records (append-only, so not editable) stay grandfathered in
`KNOWN_DEFECTS`, tracked by issue #182. Their per-record inventory and
recovered/superseded associations are in
[`provenance-migration.md`](provenance-migration.md). Removing or breaking
one of these associations fails the gate. All 37 are resolved and none is
withheld, so both item 9 rows cite the attestation envelope (#218). The
grade covers shipped testbenches and cold-start commands. It does not widen
the scope of any historical result.

**Item 9 inventory.** The generator reads every bench index row and both
pins from this section. After changing the index, a pin or an entry point,
regenerate and check the envelope as described in
[`manifests/README.md`](../manifests/README.md#item-9--testbenches-shipped).

### Provenance addenda (append-only migration)

Committed records are never edited, renamed or deleted. A grandfathered
record (`KNOWN_DEFECTS` in `manifests/check_testbench_coverage.py`) is
resolved only by a **new** file `sim/<slug>/records/ADDENDUM-NNN-<topic>.md`
in the same bench, one addendum per original, made of `KEY: value` lines
(other prose is ignored). Four kinds:

```
ADDENDUM-FOR: <slug>/records/RECORD-001-....md   # the original, same bench
ADDENDUM-KIND: recovered
ADDENDUM-SHA256: <sha256 of the original's bytes>  # proves it is unmodified
ADDENDUM-PDK: ihp-sg13g2 <40-hex revision>        # repeat per tree if mixed
ADDENDUM-TOOL: ngspice-46
ADDENDUM-EVIDENCE: <what was recovered, e.g. host PDK checkout log, path/date>
```

```
ADDENDUM-FOR: <slug>/records/RECORD-001-....md
ADDENDUM-KIND: superseded
ADDENDUM-SHA256: <sha256 of the original>
ADDENDUM-RERUN: <slug>/records/RECORD-0NN-....md   # same bench, cites the original by file name
ADDENDUM-EVIDENCE: <what was rerun>
```

```
ADDENDUM-FOR: <slug>/records/RECORD-001-....md     # any existing record, defect-free or not
ADDENDUM-KIND: note
ADDENDUM-SHA256: <sha256 of the original>
ADDENDUM-EVIDENCE: <what the note discloses, e.g. a committed scratch dir is not evidence>
```

```
ADDENDUM-FOR: <slug>/records/RECORD-001-....md     # a record citing a former pin
ADDENDUM-KIND: old-revision
ADDENDUM-SHA256: <sha256 of the original>
ADDENDUM-PDK: ihp-sg13cmos5l <40-hex former pin>   # the cited pin; repeat per tree
ADDENDUM-EVIDENCE: <where the record cites that former pin>
```

* `recovered` establishes the *historical* PDK revision(s) and tool of the old
  run from evidence. Revisions are never inferred from today's installed PDK
  or from the slug; a bench that used both trees lists both `ADDENDUM-PDK`
  lines. A recovered revision that differs from today's pin is kept and
  reported by the gate (the pin is today's reproducibility target, not a claim
  about the past). Contradicting a revision the original itself cites fails.
* `superseded` replaces the *evidence claim* with a new measurement. It must
  not carry `ADDENDUM-PDK`/`ADDENDUM-TOOL`: a new run does not prove the old
  run's environment. The rerun is an ordinary `RECORD-*.md` and must itself
  cite a PDK revision and tool version (and match the pin, or carry an
  `old-revision` addendum of its own).
* `note` is a non-provenance annotation (issue #398): it discloses something
  the record tree should carry -- e.g. that a committed directory is a
  superseded scratch cache and **not evidence** -- without asserting anything
  about the original run's environment. It may target any existing same-bench
  record, defect-free or not (a `recovered`/`superseded` addendum may also
  exist for the same record; a `note` never collides with it), never resolves
  a provenance defect, and must not carry `ADDENDUM-PDK`, `ADDENDUM-TOOL` or
  `ADDENDUM-RERUN`. `ADDENDUM-FOR`/`ADDENDUM-SHA256`/`ADDENDUM-EVIDENCE`
  are validated exactly as for the other kinds.
* `old-revision` (issue #731) marks a record that cites a former pin: a PDK
  revision that was a tree's `PDK-PIN` and no longer is. It asserts that
  citation only. Here `ADDENDUM-PDK` names the **cited former pin**, not the
  revision of the run (unlike `recovered`): a record may cite the pin and also
  say it ran on another tree, or could not tell, and its own text is the only
  authority on that. It names, per tree, a full revision that is listed in the
  gate's `FORMER_PINS`, that the record itself cites and that is off that
  tree's pin today, so a mark cannot excuse an arbitrary revision. Moving a
  pin means adding the outgoing revision to `FORMER_PINS`. For each such citation the gate prints an `old-revision` line
  instead of a DISCREPANCY; nothing else about the record changes. It must
  not carry `ADDENDUM-TOOL` or `ADDENDUM-RERUN`, it resolves no other defect
  (a marked record that cites no revision or no tool version still fails,
  and so fails the gate), and like a `note` it never
  collides with a `recovered`/`superseded` addendum for the same record. It
  reruns nothing: the evidence stays as recorded until a rerun on the pin
  supersedes it (#250).
* A `RECORD-*.md` (including a rerun) may cite revisions for more than one
  known tree, written `PDK <tree> revision <hex>`, `<tree> <hex>` or
  `<tree path> at git <hex>`. Qualified and unqualified citations may wrap
  within a paragraph. Each
  tree-qualified revision is compared with **that tree's** pin; a mismatch is
  a DISCREPANCY unless an `old-revision` addendum marks that tree and
  revision for the record. Use this when a `sg13cmos5l-*` bench reads `ihp-sg13g2`
  content through the upstream symlinks (cite both trees; never drop one).
  A `PDK inputs:` field can name the trees a record used on the same line
  or in indented list items. The gate also
  recognizes explicit sources such as “symlinked from the sibling
  `ihp-sg13g2` tree”. Each named input needs its own revision, including
  when another input has a former-pin mark.
  An unqualified citation uses the bench tree's pin, even when the same
  SHA is also cited separately for another tree. The mark must name the
  former pin of the tree whose citation it covers.
* The gate fails closed on: missing fields, bad hash, dangling or cross-bench
  references, a rerun that does not cite the original (unrelated), cyclic or
  self supersession, duplicate addenda for one record, unknown PDK tree or
  contradictory revisions, an addendum for a record with no defect (a
  provenance kind; a `note` may target one), forbidden `PDK`/`TOOL`/`RERUN`
  fields on a `note`, forbidden `TOOL`/`RERUN` on an `old-revision` mark, an
  `old-revision` mark that names a tree's pin, a revision that is not a
  former pin, or a revision its record does not cite, and an unresolved rerun. Resolved `KNOWN_DEFECTS` entries are retained (reported as
  resolved) until a human removes them. An unresolved one, or an
  `UNKNOWN` pin, fails the gate.

**Install steps** (no host-wide tools; everything is user-space):

1. Export `PDK_ROOT` as the parent directory where you will install the two
   sibling PDK trees. Use an absolute path.
   `ihp-sg13cmos5l` is the `ihp-sg13cmos5l/` subtree of
   `https://github.com/IHP-GmbH/IHP-Open-PDK` (the split
   `IHP-GmbH/ihp-sg13cmos5l` repository is archived). Install pin, fetched as
   an exact-commit tarball and checked before extraction (copy the subtree
   into `$PDK_ROOT/ihp-sg13cmos5l`; do not symlink it, so its relative model
   symlinks resolve to the sibling `ihp-sg13g2`):
   `curl -fsSL -o pdk.tgz https://codeload.github.com/IHP-GmbH/IHP-Open-PDK/tar.gz/f7bca32694fe3d58be0cc7d9df4b9f5db7161a14 && echo "5eb6f8a9b0b2ecc4fa08cc30627668406f85b1a97834f278036c43f0c0dbc70b  pdk.tgz" | sha256sum -c - && tar -xzf pdk.tgz --strip-components=1 -C "$PDK_UNIFIED" IHP-Open-PDK-f7bca32694fe3d58be0cc7d9df4b9f5db7161a14/ihp-sg13cmos5l && cp -a "$PDK_UNIFIED/ihp-sg13cmos5l" "$PDK_ROOT/ihp-sg13cmos5l"`
   This is the `PDK-PIN ihp-sg13cmos5l` revision since #731. Records citing
   the full legacy split-repository commit
   `607e18d4bd9214a52575c194b4181ef449f9252f` each carry an `old-revision`
   addendum ("Records that cite `607e18d4...`" below).
   The `ihp-sg13g2` tree is the `ihp-sg13g2/` subdirectory of
   `https://github.com/IHP-GmbH/IHP-Open-PDK` at its pin:
   `git clone https://github.com/IHP-GmbH/IHP-Open-PDK "$PDK_SRC" && git -C "$PDK_SRC" checkout 5cccb161f7492697cfa52eb14dc03beb00bdca9e`,
   then expose `$PDK_SRC/ihp-sg13g2` as `$PDK_ROOT/ihp-sg13g2`. It must be a
   sibling of `ihp-sg13cmos5l`, whose relative model symlinks resolve into
   it.
2. ngspice 46 with OSDI support (records were produced with `ngspice-46`;
   a few with `ngspice-47`, noted in those records).
3. Put `openvaf-r` or `openvaf` on `PATH`. For CMOS5L on every host,
   including x86-64 Linux, run the following commands from the project root.

   ```bash
   (cd "$PDK_ROOT/ihp-sg13cmos5l/libs.tech/verilog-a" && ./openvaf-compile-va.sh)
   sim/tools/check-osdi-arch.sh "$PDK_ROOT"/ihp-sg13cmos5l/libs.tech/ngspice/osdi/{psp103,psp103_nqs,mosvar,r3_cmc,cap_cmomi,cap_cmomf}.osdi
   ```

   For decks that load OSDI objects from `ihp-sg13g2`, run
   `(cd "$PDK_ROOT/ihp-sg13g2/libs.tech/verilog-a" && ./openvaf-compile-va.sh)`
   to populate that tree's own `libs.tech/ngspice/osdi/` directory.
4. Run the selected command below from the project root. Use a scratch
   checkout for reruns that generate job inputs or results inside the bench.

On a shared worker, multi-corner grids go through `klt sim` to the batch
fleet rather than hand-launched ngspice loops.

**Bench index** (slug, entry point, invocation). Keep one row per entry
point, with the complete Bash command in one code span. The inventory records
each command as an argument vector to `bash -ec`.

| Bench | Entry point | Invocation |
| --- | --- | --- |
| `sg13cmos5l-closed-loop-lock` | `testbench/run.sh` | `PDK=ihp-sg13cmos5l sim/sg13cmos5l-closed-loop-lock/testbench/run.sh` |
| `sg13cmos5l-closed-loop-lock` (mismatch-gain grid, batch fleet) | `testbench/gen_mismatch_gain_requests.py` | `out=$(mktemp -d) && python3 -I sim/sg13cmos5l-closed-loop-lock/testbench/gen_mismatch_gain_requests.py --pinned-pdk "${HISTORICAL_PDK_ROOT:?set the verified historical PDK parent}/ihp-sg13cmos5l" "$out" && klt sim --batch-set "$out"/dc/*/request.json --wait-for-capacity 600 && klt sim --batch-set "$out"/loop/*/request.json --wait-for-capacity 600` |
| `sg13cmos5l-closed-loop-real-divider` | `testbench/run.sh` | `PDK=ihp-sg13cmos5l sim/sg13cmos5l-closed-loop-real-divider/testbench/run.sh` |
| `sg13cmos5l-cp-icp-trim` | `testbench/run.sh` | `PDK=ihp-sg13cmos5l sim/sg13cmos5l-cp-icp-trim/testbench/run.sh` |
| `sg13cmos5l-cp-icp-trim` (#231 fine-trim replacements, batch fleet) | `testbench/gen_finetrim_rerun231.py` | `set -e; out=$(mktemp -d); python3 -I sim/sg13cmos5l-cp-icp-trim/testbench/gen_finetrim_rerun231.py --pinned-pdk "$PDK_ROOT/ihp-sg13g2"; for req in sim/sg13cmos5l-cp-icp-trim/testbench/finetrim_issue{83,79}_mos_*.rerun231.request.json; do name=$(basename "$req" .request.json); klt sim "$req" --backend batch --wait-for-capacity 600 -o "$out/$name" --report-out "$out/$name.json"; done` |
| `sg13cmos5l-cp-icp-trim` (DR-010 dump-buffer PVT / supply / AC grids, batch fleet, pinned closure) | `testbench/gen_otabuf_pvt_pinned.py` | `python3 -I sim/sg13cmos5l-cp-icp-trim/testbench/gen_otabuf_pvt_pinned.py --pinned-pdk "$PDK_ROOT/ihp-sg13g2" && klt sim sim/sg13cmos5l-cp-icp-trim/testbench/otabuf_probe.pinned.request.json --backend batch --wait-for-capacity 600 && klt sim --batch-set sim/sg13cmos5l-cp-icp-trim/testbench/otabuf_pvt.pinned.request.json sim/sg13cmos5l-cp-icp-trim/testbench/otabuf_supply.pinned.request.json sim/sg13cmos5l-cp-icp-trim/testbench/otabuf_cin_pvt.pinned.request.json sim/sg13cmos5l-cp-icp-trim/testbench/otabuf_lg_pvt.pinned.request.json --wait-for-capacity 600` |
| `sg13cmos5l-cp-icp-trim` (DR-010 Amendment 1 dump-buffer PVT / supply / AC grids and the follower control, batch fleet, pinned closure) | `testbench/gen_otabuf_r2_pinned.py` | `python3 -I sim/sg13cmos5l-cp-icp-trim/testbench/gen_otabuf_r2_pinned.py --pinned-pdk "$PDK_ROOT/ihp-sg13g2" && klt sim sim/sg13cmos5l-cp-icp-trim/testbench/otabuf_probe.r2.pinned.request.json --backend batch --wait-for-capacity 600 && klt sim --batch-set sim/sg13cmos5l-cp-icp-trim/testbench/otabuf_pvt.r2.pinned.request.json sim/sg13cmos5l-cp-icp-trim/testbench/otabuf_supply.r2.pinned.request.json sim/sg13cmos5l-cp-icp-trim/testbench/otabuf_cin_pvt.r2.pinned.request.json sim/sg13cmos5l-cp-icp-trim/testbench/otabuf_lg_pvt.r2.pinned.request.json --wait-for-capacity 600 && klt sim sim/sg13cmos5l-cp-icp-trim/testbench/otabuf_control.pinned.request.json --backend batch --wait-for-capacity 600` |
| `sg13cmos5l-cp-icp-trim` (DR-010 Amendment 1 charge per switching pulse, RECORD-006's method, batch fleet, phase A) | `testbench/gen_pulse_charge_r2.py` | `python3 -I sim/sg13cmos5l-cp-icp-trim/testbench/gen_pulse_charge_r2.py --pinned-pdk "$PDK_ROOT/ihp-sg13g2" && klt sim --batch-set sim/sg13cmos5l-cp-icp-trim/testbench/pulse_r2_probe_actual.request.json sim/sg13cmos5l-cp-icp-trim/testbench/pulse_r2_probe_ideal0.request.json --wait-for-capacity 600 && klt sim --batch-set sim/sg13cmos5l-cp-icp-trim/testbench/pulse_r2_actual.request.json sim/sg13cmos5l-cp-icp-trim/testbench/pulse_r2_ideal0.request.json --wait-for-capacity 600` |
| `sg13cmos5l-cp-icp-trim-mc` | `testbench/gen_requests.py` | `out=$(mktemp -d) && python3 -I sim/sg13cmos5l-cp-icp-trim-mc/testbench/gen_requests.py --pinned-pdk "$PDK_ROOT/ihp-sg13cmos5l" && klt sim sim/sg13cmos5l-cp-icp-trim-mc/testbench/mc.request.json --backend batch --wait-for-capacity 600 --report-out "$out/mc.json"` |
| `sg13cmos5l-divider-nrange-retiming` | `testbench/run.sh` | `PDK=ihp-sg13cmos5l sim/sg13cmos5l-divider-nrange-retiming/testbench/run.sh` |
| `sg13cmos5l-divider-max-frequency` | `testbench/gen_maxfreq_requests.py` | `out=$(mktemp -d) && python3 -I sim/sg13cmos5l-divider-max-frequency/testbench/gen_maxfreq_requests.py --pinned-pdk "$PDK_ROOT/ihp-sg13cmos5l" --expected-manifest sim/sg13cmos5l-divider-max-frequency/testbench/maxfreq/staged_pdk.sha256.csv --outdir "$out" coarse && klt sim "$out/coarse.request.json" --backend batch --wait-for-capacity 600` |
| `sg13cmos5l-divider-retiming-sizing` | `testbench/gen_sizing_requests.py` | `python3 -I sim/sg13cmos5l-divider-retiming-sizing/testbench/gen_sizing_requests.py setup b:b && klt sim sim/sg13cmos5l-divider-retiming-sizing/testbench/setup_b-b.request.json --backend batch --wait-for-capacity 600` |
| `sg13cmos5l-klt-pex-signoff` | `run-klt-pex.sh` | `sim/sg13cmos5l-klt-pex-signoff/run-klt-pex.sh vco` |
| `sg13cmos5l-lock-detector-window` | `testbench/run.sh` | `PDK=ihp-sg13cmos5l sim/sg13cmos5l-lock-detector-window/testbench/run.sh` |
| `sg13cmos5l-lock-detector-window` (batch fleet) | `testbench/run_batch.sh` | `sim/sg13cmos5l-lock-detector-window/testbench/run_batch.sh` |
| `sg13cmos5l-supply-range` | `testbench/run_batch.sh` | `sim/sg13cmos5l-supply-range/testbench/run_batch.sh` |
| `sg13cmos5l-pfd-input-threshold` | `testbench/run_batch.sh` | `sim/sg13cmos5l-pfd-input-threshold/testbench/run_batch.sh` |
| `sg13cmos5l-pfd-cp-equal-pulse-charge` (open-loop `pfd` + `cp` + `loop_filter` charge per reference cycle, batch fleet) | `testbench/gen_requests.py` | `out=$(mktemp -d) && python3 -I sim/sg13cmos5l-pfd-cp-equal-pulse-charge/testbench/gen_requests.py --outdir "$out/run" --pdk-root "$PDK_ROOT" && klt sim "$out/run/request.json" --backend batch --wait-for-capacity 600 -o "$out/units" --report-out "$out/report.json"` |
| `sg13cmos5l-loop-bandwidth-pm` | `testbench/run.sh` | `PDK=ihp-sg13cmos5l sim/sg13cmos5l-loop-bandwidth-pm/testbench/run.sh` |
| `sg13cmos5l-loop-bandwidth-pm` (#320 pinned replacements, batch fleet) | `testbench/gen_rerun320_requests.py` | `out=$(mktemp -d) && python3 sim/sg13cmos5l-loop-bandwidth-pm/testbench/gen_rerun320_requests.py --pinned && env -u PDK_ROOT klt sim sim/sg13cmos5l-loop-bandwidth-pm/testbench/rerun320_pinned_probe.request.json --backend batch --wait-for-capacity 600 -o "$out/probe" --report-out "$out/probe.json" && env -u PDK_ROOT klt sim sim/sg13cmos5l-loop-bandwidth-pm/testbench/rerun320_pinned_bundles.request.json --backend batch --wait-for-capacity 600 -o "$out/grid" --report-out "$out/grid.json" && python3 sim/sg13cmos5l-loop-bandwidth-pm/testbench/summarize_rerun320.py --pinned --probe "$out/probe.json" --report "$out/grid.json"` |
| `sg13cmos5l-loop-filter-momcap` | `testbench/run.sh` | `PDK=ihp-sg13cmos5l sim/sg13cmos5l-loop-filter-momcap/testbench/run.sh` |
| `sg13cmos5l-postlayout-pex-pvt` | `testbench/run.sh` | `PDK=ihp-sg13cmos5l sim/sg13cmos5l-postlayout-pex-pvt/testbench/run.sh` |
| `sg13cmos5l-vco-decap-momcap` | `testbench/run.sh` | `PDK=ihp-sg13cmos5l sim/sg13cmos5l-vco-decap-momcap/testbench/run.sh` |
| `sg13cmos5l-vco-duty-cycle` | `testbench/run.sh` | `PDK=ihp-sg13cmos5l sim/sg13cmos5l-vco-duty-cycle/testbench/run.sh` |
| `sg13cmos5l-vco-output-levels` | `testbench/run.sh` | `out=$(mktemp -d) && sim/sg13cmos5l-vco-output-levels/testbench/run.sh "$out"` |
| `sg13cmos5l-vco-period-jitter` | `testbench/run.sh` | `PDK=ihp-sg13cmos5l sim/sg13cmos5l-vco-period-jitter/testbench/run.sh` |
| `sg13cmos5l-vco-period-jitter` (seeded PVT and supply ripple) | `testbench/run_pvt.sh` | `PINNED_PDK="$PDK_ROOT/ihp-sg13cmos5l" PDK=ihp-sg13cmos5l sim/sg13cmos5l-vco-period-jitter/testbench/run_pvt.sh` |
| `sg13cmos5l-vco-refloorplan` | `testbench/run.sh` | `out=$(mktemp -d) && sim/sg13cmos5l-vco-refloorplan/testbench/run.sh "$out"` |
| `sg13cmos5l-vco-kvco-table` | `testbench/run.sh` | `PDK=ihp-sg13cmos5l sim/sg13cmos5l-vco-kvco-table/testbench/run.sh` |
| `sg13g2-pfd-reset-parity` | `testbench/run.sh` | `PDK=ihp-sg13g2 sim/sg13g2-pfd-reset-parity/testbench/run.sh` |
| `sg13g2-divider-repair-reverification` | `testbench/run.sh` | `PDK=ihp-sg13g2 sim/sg13g2-divider-repair-reverification/testbench/run.sh` |
| `sg13g2-hbt-characterization` | `testbench/run.sh` | `PDK=ihp-sg13g2 sim/sg13g2-hbt-characterization/testbench/run.sh` |
| `sg13g2-lock-detector-window` | `testbench/run.sh` | `PDK=ihp-sg13g2 sim/sg13g2-lock-detector-window/testbench/run.sh` |
| `sg13g2-lock-detector-window` (#302, 50 MHz, offline regrade) | `testbench/run_tb50.py` | `out=$(mktemp -d) && python3 sim/sg13g2-lock-detector-window/testbench/run_tb50.py model-regrade sim/sg13g2-lock-detector-window/corners/trip_model_50mhz.csv "$out/trip_model_50mhz.csv" && cmp sim/sg13g2-lock-detector-window/corners/trip_model_50mhz.csv "$out/trip_model_50mhz.csv"` |
| `sg13g2-lock-detector-window` (#303, full PVT, offline regrade) | `testbench/run_tb303.py` | `set -e; out=$(mktemp -d); for mhz in 3p5 24p4 50; do raw=fullpvt_ladder_raw_${mhz}mhz.csv; trips=fullpvt_trips_${mhz}mhz.csv; python3 sim/sg13g2-lock-detector-window/testbench/run_tb303.py signl-regrade "sim/sg13g2-lock-detector-window/corners/$raw" "$out/$raw" "$out/$trips" --rc 700,45 --delay sim/sg13g2-lock-detector-window/corners/fullpvt_delay.csv; cmp "sim/sg13g2-lock-detector-window/corners/$raw" "$out/$raw"; cmp "sim/sg13g2-lock-detector-window/corners/$trips" "$out/$trips"; done` |
| `sg13g2-lock-detector-ratio` | `testbench/run_tbr.py` | `out=$(mktemp -d) && python3 -B sim/sg13g2-lock-detector-ratio/testbench/run_tbr.py replay sim/sg13g2-lock-detector-ratio/corners/ladder_raw_3p5mhz.csv "$out/bounded.csv" --repeats sim/sg13g2-lock-detector-ratio/corners/ladder_raw_pfd_*.csv --freq 3.5e6 24.4e6 50e6 --delay sim/sg13g2-lock-detector-ratio/corners/delay_candidate_135.csv && cmp "$out/bounded.csv" sim/sg13g2-lock-detector-ratio/corners/trips_pfd_bounded.csv` |
| `sg13cmos5l-lock-detector-window` (pinned models, #303) | `testbench/run_pinned303.sh` | `PINNED_PDK="${HISTORICAL_PDK_ROOT:?set the verified historical PDK parent}/ihp-sg13cmos5l" sim/sg13cmos5l-lock-detector-window/testbench/run_pinned303.sh` |
| `sg13g2-vco-kvco-table` | `testbench/run.sh` | `PDK=ihp-sg13g2 sim/sg13g2-vco-kvco-table/testbench/run.sh` |
| `sg13g2-vco-kvco-table` (#237, offline replay of the credited fleet run) | `testbench/replay_record002.py` | `out=$(mktemp -d) && python3 -I sim/sg13g2-vco-kvco-table/testbench/replay_record002.py "${PIN_REPO:?set an IHP-Open-PDK Git checkout containing the pin}" "${REPLAY_PDK:?set the ihp-sg13g2 tree prepared per REPLAY-002.md}" "$out/replay"` |

**Historical PDK closure.** Point `HISTORICAL_PDK_ROOT` at the parent of the
historical CMOS5L checkout and its pinned SG13G2 sibling for the
mismatch-gain fleet replay and the CMOS5L lock-detector #303 replay. For the
recorded Monte Carlo campaign, the generator took the CMOS5L checkout at
`607e18d4bd9214a52575c194b4181ef449f9252f` beside `ihp-sg13g2` at
`5cccb161...`. The generator reads the HV MOS mismatch defaults through
the CMOS5L model symlinks. With the cold-start pair (`ihp-sg13cmos5l`
`f7bca326...`, `ihp-sg13g2` `5cccb161...`), all eight model libraries
match the campaign's SHA-256 digests and both devices default to `mm_ok=1`.
The generator writes all three requests. With **both** trees at
`f7bca326...`, both defaults are `mm_ok=0` and the generator refuses to
write requests. The netlist has no instance-level `mm_ok=` overrides, so
those defaults would suppress mismatch. See
`sg13cmos5l-cp-icp-trim-mc/README.md` and its `records/RECORD-002`.

**`sg13cmos5l-cp-icp-trim`'s `gen_otabuf_pvt_pinned.py` also takes
`$PINNED_PDK`, and there `$PINNED_PDK` is the `ihp-sg13g2` tree, not the
`ihp-sg13cmos5l` one.** The generator points the `.pinned` requests at
the sibling tree and checks the SHA-256 digests of all eleven staged files
against the committed pinned-closure manifests. The eight HV MOS libraries
match with the cold-start pair above. With both trees at `f7bca326...`,
four of those eight libraries differ because the symlinks now resolve
into `ihp-sg13g2` at `f7bca326...`. The generator refuses any digest
mismatch, including in the three locally built OSDI objects. See
`sg13cmos5l-cp-icp-trim/records/RECORD-008`. `gen_otabuf_r2_pinned.py` (the
DR-010 Amendment 1 re-run of the same grids on the re-sized buffer,
`records/RECORD-009`) takes the same `$PINNED_PDK` for the same reason and
reuses that verification.

The batch command for the CMOS5L lock-detector window runs the full grid.
Set `NOMINAL_ONLY=1` before the same invocation for a one-corner probe.
See [BATCH.md](sg13cmos5l-lock-detector-window/testbench/BATCH.md).
For the pinned #303 run and its settling checks, see
[RECORD-012](sg13cmos5l-lock-detector-window/records/RECORD-012-pinned-rerun-and-settling-checks.md).

The mismatch-gain and dump-buffer PVT commands submit the jobs. For their
post-processing and saved report arguments, see
[mismatch-gain RECORD-014](sg13cmos5l-closed-loop-lock/records/RECORD-014-cp-mismatch-phase-error-gain.md)
and the charge-pump [records](sg13cmos5l-cp-icp-trim/records/).
The DR-010 pulse command runs phase A. Follow the collector and matched
control steps under “Command” in
[RECORD-010](sg13cmos5l-cp-icp-trim/records/RECORD-010-issue672-charge-per-pulse-amendment1-pvt.md#command).
The SG13G2 lock-detector commands above regrade committed data offline.
The measurement and request-building procedures are in
[RECORD-003](sg13g2-lock-detector-window/records/RECORD-003-50mhz-trip-band.md),
[RECORD-004](sg13g2-lock-detector-window/records/RECORD-004-fullpvt-two-sign-trip-ladder.md)
and the [ratio bench README](sg13g2-lock-detector-ratio/README.md).
The seeded jitter replay checks staged inputs against the cold-start trees.
The [broker results](sg13cmos5l-vco-period-jitter/corners/fleet_r3/README.md)
used a different model closure.

**Records that cite `607e18d4...`.** `manifests/check_testbench_coverage.py`
lists each record that cites the former CMOS5L pin and the `old-revision`
addendum that marks it. Most cite the full commit.
[`sg13cmos5l-closed-loop-lock/RECORD-006`](sg13cmos5l-closed-loop-lock/records/RECORD-006-cp-dynamic-charge-term-diagnostic.md)
cites the checkout as `at git 607e18d4bd92…`. The sibling SG13G2 revision
is unestablished in that record. Its `superseded` addendum covers the
partial rerun of two variants.

The marks identify citations. Some records name a `f7bca326...` install
as the tree that ran (measured or inferred), some staged the old model bytes
for one step only, and some say the run's revision was never observed. Read the
record's own PDK section (its addendum flags the cases where it differs from
the citation) before choosing a tree. Where it says the simulations read a
`607e18d4...` tree, reproducing them means using that tree:
a clone of the archived split repository
`IHP-GmbH/ihp-sg13cmos5l` at that commit, placed beside the same
`ihp-sg13g2` tree as above (its model cards symlink into it). Where a
generator's own docstring or a record's command line names `607e18d4...` as
"the pin", follow that record's reproduction instructions.

**Loop-bandwidth staged renders.** To reproduce RECORD-006 through
RECORD-008, use the generator from this repo before #731 with the
historical `607e18d4...` CMOS5L and `5cccb161...` SG13G2 checkouts.
For a new render, `gen_rerun319.py render` requires both current pins in
Git checkouts. Set up separate sparse checkouts in a new absolute directory
(`$PDK_WORK`):

```bash
PDK_WORK=$(mktemp -d)
pdk_url=https://github.com/IHP-GmbH/IHP-Open-PDK.git
git init "$PDK_WORK/cmos5l"
git -C "$PDK_WORK/cmos5l" remote add origin "$pdk_url"
git -C "$PDK_WORK/cmos5l" sparse-checkout set ihp-sg13cmos5l/libs.tech/ngspice ihp-sg13cmos5l/libs.tech/verilog-a
git -C "$PDK_WORK/cmos5l" fetch --depth=1 --filter=blob:none origin f7bca32694fe3d58be0cc7d9df4b9f5db7161a14
git -C "$PDK_WORK/cmos5l" checkout --detach FETCH_HEAD

git init "$PDK_WORK/sg13g2"
git -C "$PDK_WORK/sg13g2" remote add origin "$pdk_url"
git -C "$PDK_WORK/sg13g2" sparse-checkout set ihp-sg13g2/libs.tech/ngspice ihp-sg13g2/libs.tech/verilog-a
git -C "$PDK_WORK/sg13g2" fetch --depth=1 --filter=blob:none origin 5cccb161f7492697cfa52eb14dc03beb00bdca9e
git -C "$PDK_WORK/sg13g2" checkout --detach FETCH_HEAD

ln -s "$PDK_WORK/sg13g2/ihp-sg13g2" "$PDK_WORK/cmos5l/ihp-sg13g2"
export PINNED_PDK="$PDK_WORK/cmos5l/ihp-sg13cmos5l"
```

With the compiler from install step 3 on `PATH`, build the objects in this
checkout and render the decks from the project root.

```bash
(cd "$PINNED_PDK/libs.tech/verilog-a" && ./openvaf-compile-va.sh)
python3 -I sim/sg13cmos5l-loop-bandwidth-pm/testbench/gen_rerun319.py render --pinned-pdk "$PINNED_PDK"
```

The CMOS5L model symlinks resolve to the pinned sibling. The generator
checks both Git revisions and verifies the staged library bytes against
their pinned Git blobs. Locally built OSDI objects are identified by their
hashes in the staged manifest. A render using this pair belongs to a new
record.

**The `±3.5 %` that bench grades against is retired** (issue #385).
`spec/decision-records/DR-013-cp-mismatch-limit.md` retires it and proposes
no replacement bound: `sg13cmos5l-closed-loop-lock`'s
`records/RECORD-014-cp-mismatch-phase-error-gain.md` re-measured the gain it
was derived from on the DR-010 `cp` and found it ~30× smaller, of the
opposite sign, and not through the origin.
`sg13cmos5l-cp-icp-trim-mc/records/RECORD-003-regrade-proposed-limit.md`
re-grades the committed 1500 samples against DR-013's evidence-coverage
bound with `klt yield --limits` (99.60 %, `required_n` 154, sample-size
verdict `sufficient`), writing `reports/yield.mc.proposed-limit.json` beside
— never over — `reports/yield.mc.json`. `testbench/mc.request.json` is
unedited, so its `min -3.5 / max 3.5` is history, not a live bound. The
ruling the ratifiers are asked for is `spec/target-spec.md` R-12.

### Historical divider closure

The historical divider manifests identify eight model libraries and three
OSDI objects from the SG13G2 sibling at `5cccb161` (`v0.3.0`). The split
CMOS5L checkout at `607e18d4` exposed them through relative links. On a
broker-install host, reconstruct just the divider's inputs in scratch as
in RECORD-007. Set `SG13G2_V030` to the absolute path of the `ihp-sg13g2`
directory containing those libraries and the original or byte-identical
OSDI builds. These objects were compiled locally.

Run from the project root. The generator checks every staged name and
SHA-256 against the committed manifest before it writes the request.

```bash
set -e
tb=sim/sg13cmos5l-divider-max-frequency/testbench
reference=$tb/maxfreq/staged_pdk.sha256.csv
scratch=$(mktemp -d)
ln -s "${SG13G2_V030:?Set SG13G2_V030 to the v0.3.0 variant directory}" "$scratch/ihp-sg13g2"
export PINNED_PDK="$scratch/ihp-sg13cmos5l"
ng="$PINNED_PDK/libs.tech/ngspice"
mkdir -p "$ng/models" "$ng/osdi"
while IFS=, read -r staged rest; do
    [[ $staged == staged_name ]] && continue
    ln -s "../../../../ihp-sg13g2/libs.tech/ngspice/$staged" "$ng/$staged"
done < "$reference"
out="$scratch/maxfreq"
python3 -IB "$tb/gen_maxfreq_requests.py" anchors --outdir "$out" \
    --pinned-pdk "$PINNED_PDK" --expected-manifest "$reference"
```

Use the same reference for `anchors`, `coarse`, `refine` and `controls`.
The two RECORD-001 anchor decks predate edits to the template comments.
Their PDK hashes and non-comment lines reproduce. The [RECORD-007 all-code
replay](sg13cmos5l-divider-max-frequency/testbench/frontends/README.md#all-code-sweep-when-the-fleet-is-tight)
also checks all 576 deck hashes.
For the RECORD-002 diagnosis, render and submit `diag`, then run
`collect_maxfreq.py RUN REPORT --phase diag` and `diag_events.py` on the
collected `corners/waves-n127_*_dw.csv.gz`. For an intentional run on a
new PDK, use a fresh output directory and omit `--expected-manifest`.
The first phase records its closure for subsequent phases in that directory.

Netlist CI uses a different SG13G2 checkout. Its CMOS5L symbols at
`f7bca326` link into SG13G2 at `2682d8ef`, before the symbol format added
`mm_ok`. The broker's copied MOS symbols emit `mm_ok=1` on device lines,
which makes `netlist.sh --check` report a diff even for an unchanged
schematic. See the [netlist workflow](../.github/workflows/netlist.yml)
and the [divider export recipe](sg13cmos5l-divider-max-frequency/testbench/frontends/README.md#schematic-sources-of-the-carried-candidate-landed).

## PDK scope — two independent campaigns, one convention

This repo targets two PDKs in parallel (`design/README.md` "SG13CMOS5L
port"): the original SG13G2 design directly under `design/`, and the
SG13CMOS5L port under `design/sg13cmos5l/`. Both campaigns use the directory
convention above, distinguished by the `<slug>` prefix (`sg13cmos5l-*` here;
an unprefixed or `sg13g2-*` slug for the original PDK once that campaign
starts). **SG13G2 now has its own campaign** (`sg13g2-lock-detector-window`,
issues #81 and #82, Part of #16 via #78) — see "SG13G2 campaign status" below. Every
earlier campaign issue was scoped to the SG13CMOS5L port only, and none of
those add or edit an SG13G2 result. **One exception worth naming, because it
predates #81 and is a measurement of an SG13G2 netlist living in a
`sg13cmos5l-*` slug**:
`sg13cmos5l-lock-detector-window/corners/schmitt_rewire.csv` (issue #66)
carries a `pdk` column and 54 of its 108 rows measure
`design/netlist/lock_detector.spice`'s `schmitt_hv` on `ihp-sg13g2`. That is
deliberate — issue #66 fixes the same two-net feedback defect in the shared
cell on both PDKs, and "measured on both" is a stronger claim than "measured
on one and argued across". It is filed under the CMOS5L slug rather than
opening an SG13G2 slug for two nets, and it does not constitute an SG13G2
campaign: the SG13G2 `lock_detector`'s own `XRPU`/`XCW`/`XMPD` are still at
their pre-#52 values and nothing here measures them.

## SG13CMOS5L campaign status

Tracks issues #23, #27, #30, #36, #37, #38, #52 and #66 (all Part of #16). #23 owns the
specific obligation `spec/decision-records/DR-003-sg13cmos5l-port-readiness.md`
Finding 2 names: every spec row sensitive to the design's three `cap_cmomi`
MOM-cap instance sites (`loop_filter.XC1`/`XC2`, `vco.XCDECAP`) must be swept
across a plausible MOM-model-uncertainty band, because the installed PDK's
own `cap_cmomi`/`cap_cmomf` models carry **no characterised process-corner
or mismatch spread** (`cornerCAP.lib`'s own header, confirmed directly by
this campaign — see records below) and are "not validated on CMOS5L
silicon." #27 picks up the rows #23 explicitly deferred: the ones needing a
charge-pump characterisation, a loop-level combination of the three
measured block records, or a longer/edge-resolved transient. #36 (split out
of #27) takes row 3 — the `divider_chain`'s own functional N range and
retiming margin — which #27 built an exploratory testbench for but
deliberately never published. #37 (also split out of #27) picks up the
three rows that specifically need a real transistor-level closed loop, none
of which #27's own three records is. #38 measures `lock_detector` (row 16),
never attempted in #27, and closes the MOM-uncertainty gap on its own two
`cap_cmomi` instances (`XCW`/`XDW.XC1`), which are outside DR-003 Finding
2's three-instance list. #52 is the first issue in this campaign to
**change the design and re-measure it**: it re-sizes the three
`lock_detector` devices #38's own record root-caused (`XRPU`, `XCW`,
`XDW.XC1`) and re-runs #38's campaign against the resized block, appending
`RECORD-002` beside `RECORD-001` rather than replacing it. #66 then fixes the
two mechanisms RECORD-002 measured but was out of scope to change
(`schmitt_hv`'s feedback wiring and the `XRPU`/`XMPD` strength ratio) and
runs the campaign a third time, appending `RECORD-003` — closing row 16's
last measurable criterion. **#30 is the first campaign here that measures a
*layout* rather than a schematic**: it re-runs two of the matrices below
against parasitic-annotated netlists extracted from the routed GDS, each
alongside a schematic-level control arm re-run on the same host, and is the
named follow-up issue #24 deferred post-layout PVT to. It adds **no new spec
row and amends none** — it re-measures rows already bounded above and reports
how far layout moves them. The table below is the whole campaign, in the
order the records landed.

| Slug | Claim under test | Spec row(s) (`spec/porting-plan.md` §1.2) | Status |
|---|---|---|---|
| [`sg13cmos5l-loop-filter-momcap`](sg13cmos5l-loop-filter-momcap/) | `loop_filter` R1/C1/C2 corner + MOM-cap-uncertainty sensitivity (zero/pole location) | 6/6a (loop bandwidth / phase margin) | Zero/pole location **bounded** by a real PVT+MOM sweep; the row's own kHz/degree numbers stay `insufficient-evidence` (needed the not-yet-re-derived Kvco table and Icp-trim table; both landed, and `sg13cmos5l-loop-bandwidth-pm` below now closes the row) |
| [`sg13cmos5l-vco-decap-momcap`](sg13cmos5l-vco-decap-momcap/) | `vco.XCDECAP` capacitance value + supply-decoupling pole sensitivity | 8 (period jitter), 12 (supply sensitivity) | Capacitance value **bounded** by a real MOM sweep; the absolute jitter-ps / dB-attenuation numbers stay `insufficient-evidence` (need a post-layout parasitic source impedance and a closed-loop phase-noise method ngspice cannot run today — DR-002 Decision 5) |
| [`sg13cmos5l-vco-kvco-table`](sg13cmos5l-vco-kvco-table/) | Open-loop `vco` frequency vs. `VCTRL` vs. 2-bit band code, real transient sweep (not MOM-cap-sensitive — no `cap_cmomi` instance survives this testbench's own XCDECAP-strip, see that record's "Tooling note") | 4/5 (Kvco bound / band-selection rule) | Kvco-vs-band-code table **bounded** by a real PVT-cornered open-loop sweep (3 corner bundles x 4 band codes x 5 `VCTRL` points); row 6/6a's own loop-bandwidth number is now closed by `sg13cmos5l-loop-bandwidth-pm` below, and row 3 (divider retiming margin) still needs the divider chain's own re-derivation |
| [`sg13cmos5l-cp-icp-trim`](sg13cmos5l-cp-icp-trim/) | `cp` delivered current vs. mirror trim code, and up/down mismatch vs. output voltage (all-MOS DUT — no resistor and no `cap_cmomi` instance, so neither the RES-corner nor the MOM axis applies) | 6/6a (Icp-trim table), 10 (reference spur, mismatch input) | Icp-trim table **bounded** by 306 real DC sweeps (5 MOS corners x 3 temps + a ±10% supply sub-axis x 6 trim codes x 3 switch states): the mirror-referenced ladder tracks its reference to within 0.14% across the whole PVT matrix. Row 10's own dBc number stays `insufficient-evidence` — the *static* mismatch is now real, but a spur level additionally needs switching charge mismatch, the PFD reset window, and a stable loop to define a carrier<br><br>**RECORD-010 (#672, open-loop, isolated pulses, DR-010 Amendment 1 `cp`, 918 grid units on the batch fleet): charge per switching pulse across 6 trim codes x 3 held-VOUT values x 17 corners.** The actual simultaneous-pulse intercept spans −15.34 to −2.73 fC across the 204 conditions at 2.5–20 uA. With VDUMP held at VOUT, the zero-offset control spans −13.95 to +10.46 fC across all codes (−13.95 to −5.10 fC at 2.5–20 uA). The matched control (an ideal buffer at the actual cp's measured idle VDUMP, equal to it at all 306 conditions) puts the dump-level term at −0.46 to +1.51 fC and the real buffer's own term at −4.69 to +3.03 fC across those 204 conditions; at 80 uA they reach +9.00 and −13.18 fC. Using the correcting-leg fit slope, the predicted static phase error is 0.96–2.14 % at 2.5 uA / 3.506 MHz and 6.69–14.91 % at the smallest charge per cycle (2.5 uA, 24.406 MHz), above the 5 % criterion at all 51 conditions; 10 uA and above stay within 3.67 % across the corner union. Using the 6.4 ns plateau current at 2.5 uA gives 1.00–2.23 % at 3.506 MHz and 6.99–15.52 % at 24.406 MHz. At 9.375 MHz, 10 of 51 conditions reach 5 % using the plateau and 7 of 51 using the fit slope. A prediction, not a closed-loop measurement: row 7 across PVT on this `cp` is still owed (#672) |
| [`sg13cmos5l-loop-bandwidth-pm`](sg13cmos5l-loop-bandwidth-pm/) | Linearised open-loop gain around the **real** `loop_filter` subckt, with `Icp` and `Kvco` taken from the two measured records above | 6/6a (loop bandwidth / phase margin) | **`insufficient-evidence` CLEARED — and the bound is a failure to meet the criteria.** `f_c` = 0.33–4.64 MHz, PM = 1.55–20.33° across 90 real-subckt AC runs; **0 of 90 meet the ≥45° criterion** with the as-drawn filter, and `Icp` cannot trade one criterion against the other. A separate proposal sweep (`corners/proposal.csv`, explicitly *not* the committed design) shows `R1` ×20 with the 10 µA trim code meets both criteria at every PVT bundle. Also records that the ported `f_ref` = 1–25 MHz / `N` = 4–64 rows are mutually inconsistent with the measured VCO band |
| [`sg13cmos5l-vco-duty-cycle`](sg13cmos5l-vco-duty-cycle/) | Open-loop `vco` output duty cycle (rising *and* falling 50%-of-rail crossings), plus the ring's own average supply current | 13 (output duty cycle), 11 (power, one domain) | Duty cycle **bounded** by 300 real transient runs (5 MOS corners — including the `mos_sf`/`mos_fs` split corners the Kvco record left open — x 3 temps x 4 band codes x 5 `VCTRL` points): 43.74–51.56%, with **30 of 300 points below the 45% floor**, all at −40 C. Reproduces gf180-pll's own carried-forward duty-cycle design flag on a different process. Row 11 stays `insufficient-evidence` (only the `vdd_vco` and `cp` domains are measured) |
| [`sg13cmos5l-vco-output-levels`](sg13cmos5l-vco-output-levels/) | Open-loop `vco` output levels (settled V_OH / V_OL) into a 50 fF load on `CLK`, as one `klt sim` batch request | 14 (output levels / drive) | **54 of 54 points inside the bounds** (3 PVT bundles x 3 temps x band `00`/`11` x 3 `VCTRL`): worst V_OH 3.003 V vs >= 2.97 V (`mos_ss`, 125 C, band `11`, `VCTRL` 2.7 V, +33 mV), worst V_OL 0.122 V vs <= 0.33 V. Schematic only; `mos_sf`/`mos_fs`, band `01`/`10`, mismatch, post-layout not swept. Spec row not edited (R-10) |
| [`sg13cmos5l-closed-loop-lock`](sg13cmos5l-closed-loop-lock/) | Transistor-level closed loop (`pfd`+`cp`+`loop_filter`+`vco`+`divider_chain`+`lock_detector`, testbench-local wiring — no `pll_top` schematic exists), single PVT point (runtime-cost subset, see that record's own `corners/matrix.md`) | 7 (lock time), 10 (reference spur), 11 (power, remaining domains) | **Row 11 bounded** (with caveats): all five remaining domains measured simultaneously at one operating point — `pfd`+`cp`+`vco`+`lock_detector` = 2.483 mA (8.20 mW); `divider_chain` alone = 7.653 mA (25.26 mW), but flagged as very likely inflated by that block's own known malfunction (see below), not a clean design figure. **Rows 7 and 10 stay `insufficient-evidence`**, but the `pfd` self-reset inverter-parity defect `records/RECORD-002` (issue #50) root-caused is now **fixed and re-verified** (`records/RECORD-003`, issue #56): with the corrected `pfd`, the proposal loop (Part B) achieves genuine **frequency lock** (`Δf`/`f_ref` within 0.03% of `f_ref` for a full microsecond, zero cycle slips — vs. `RECORD-001`'s own monotonically-diverging ≈23% `Δf`) but settles at a stable **static phase error of ≈9.18% of a reference period**, ~1.8× this record's own 5% row-7 threshold, so the dual lock criterion is still not met. **`records/RECORD-004` (issue #70) then confirms the mechanism**: an ideal, diagnostic-only substitution forcing `cp`'s `up`/`dn` currents to be exactly equal (NOT a change to the committed `cp`) collapses the static phase error to a mean of −0.00044% in the pinned dual-tree rerun (`records/RECORD-012-icp-mismatch-diagnostic-rerun-pinned.md`, #228; −0.00235% in the original run; both from 9.176%, `RECORD-003`'s own final-20-cycle window) and to simulator floating-point noise in the fully-settled tail, while also extending the longest continuous dual-lock run from 4 cycles to 41 (41 cycles and the 450 ns `lock_time` reproduce identically in the rerun). RECORD-004's own decision: this is a design-level `cp` current-mirror-matching defect worth mitigating, not an acceptable residual — filed as issue #72. The as-drawn loop (Part A) still does not lock, independently over-determined by the separate `divider_chain` defect (#36). **`records/RECORD-005` (issue #72) then implements and re-runs the real mitigation** (`design/sg13cmos5l/cp.sch` gains an on-chip high-swing cascode bias replica, `spec/decision-records/DR-006`): the DC-measured up/dn mismatch this mitigation targets drops 20x at the loop's own operating point (`sim/sg13cmos5l-cp-icp-trim/records/RECORD-002`: −6.42% → −0.298%), but the closed-loop static phase error only drops from 9.176% to **8.203%** — an ~11% relative reduction, not the ~3,900x collapse RECORD-004's idealized diagnostic showed for the same nominal mechanism — and the longest continuous dual-lock run stays at 4 cycles. **Row 7 still fails for the mitigated design, not just the as-drawn one.** RECORD-005's own analysis: RECORD-004's ideal substitution likely also removed switching/dynamic charge-mismatch effects (already flagged as unmeasured by `sim/sg13cmos5l-cp-icp-trim/RECORD-002`) alongside the DC magnitude term it was built to isolate, and that dynamic term — not DC magnitude, which is now small — is the best-fitting remaining candidate for row 7's residual, though not itself confirmed by a dedicated diagnostic. **This slug's own testbench also hosts `run_closed_loop_vwin_dwell.sh` (issue #76)**, which instruments both `lock_detector` revisions side by side inside a closed-loop acquisition to answer a `sg13cmos5l-lock-detector-window` question (whether `schmitt_hv`'s crowbar current is reachable in real operation, not a claim this slug's own rows track) — see that slug's `records/RECORD-004-crowbar-current-mitigation.md`<br><br>**`RECORD-006` (#150, diagnostic, nominal corner, proposal deck): the 8.2% residual is dump-node charge sharing in `cp`** (`VDUMP` ≈0.94 V below `VOUT`, ≈41 fC per cycle); an ideal `VDUMP = VOUT` reaches 1.05%/locked, but row 7 still fails for the committed design<br><br>**`RECORD-014` (#385, diagnostic, proposal deck, −40/27/125 °C): the mismatch-to-static-phase-error gain on the DR-010 `cp` is −0.0394 to −0.0484 pp/pp — ~30× smaller than the +1.43 pp/pp the `sg13cmos5l-cp-icp-trim-mc` ±3.5% screening limit assumed, and of the opposite sign.** Six injected DC mismatch points spanning −11.998 to +12.009% (±3.1σ), each snapshot's own mismatch measured rather than assumed; a linear-through-origin model is rejected (forcing the intercept to zero multiplies the fit residual by 22×–90×) because the intercept is the DR-010 `cp`'s own 0.75–0.84 pp zero-mismatch residual. The worst static phase error anywhere in the span is 1.3265%, against the 5% criterion. `spec/decision-records/DR-013` retires the ±3.5% value and proposes no replacement bound; target-spec R-12 carries the ruling. **New failure retained: at 125 °C the proposal deck does not acquire lock at any mismatch point, including the unperturbed one** (`vctrl` rails at 3.289 V) — newly visible because every earlier closed-loop record here ran at 27 °C only |
| [`sg13cmos5l-closed-loop-real-divider`](sg13cmos5l-closed-loop-real-divider/) | Nominal-only (`mos_tt`/`res_typ`/27 C/3.3 V, pre-layout) closed loop with the repaired transistor-level `divider_chain` (N=64; 20 MHz / band `11` in RECORD-001, 9.375 MHz / band `00` in RECORD-002), vs. a behavioural /64 control arm; plus a divider-alone speed diagnostic at 200/600/640/1280 MHz (edge counts persisted in `corners/edges_divspeed_*`) | 7 (lock time) | **Row 7 still names no number (nothing ratified from this bench)**: RECORD-001 did not acquire at 20 MHz / band `11` (dual-lock never met in either arm); [`records/RECORD-002`](sg13cmos5l-closed-loop-real-divider/records/RECORD-002-divider-compatible-operating-point-nominal.md) (issue #401) then locks the real-divider arm at the divider-compatible point — band `00`, `f_ref` = 9.375 MHz (600 MHz), dual lock held for the final 91 cycles of a 10 us window, static phase error 1.729% of `T_ref` against the 5% criterion, divider exactly 64 in 93/93 FB periods — nominal-only, pre-layout, warm-started (its `lock_time` is not a row-7 claim), PVT campaign pending (#516). The divider alone divides by 64 at 200, 600 and 640 MHz but by 96 at 1.28 GHz. Not a PVT campaign and no post-layout or sign-off claim; no spec row is ratified from either record. **RECORD-003** (issue #516) then ran the 17-unit PVT campaign at this point on the earlier `cp` and divider: 16/17 lock, `mos_ss`/125 °C fails in the divider. **RECORD-004** (issue #672) re-runs the same 17 conditions on a frozen circuit (DR-010 Amendment 1 `cp`, DR-018 divider, pre-#356 VCO; not the current divider or VCO), partially: 7 of 17 units measured on the batch fleet (the fleet refused the rest for capacity), 6 lock counting the pre-grid probe (grid alone: 5 lock, 1 fails, 11 missing; warm-started 320–1813 ns, static phase 1.103–2.193 % of `T_ref`), `mos_ss`/125 °C (probe) locks, and `mos_tt`/27 °C/3.6 V fails in the divider; ten conditions are unmeasured and row 7 stays open. **RECORD-005** (issue #672) completes that grid on the same frozen circuit and requests: all 17 units measured, 16 lock (warm-started 213–2240 ns, final-20-cycle static phase 1.103–2.264 % of `T_ref` with each of those 20 cycles inside 2.334 % (earlier cycles of a lock run reach higher, still under the 5 % limit), all five −40 °C units included), and `mos_tt`/27 °C/3.6 V fails in the divider again on a bit-identical repeat (63/65 edges in 4 of 19 FB periods on both runs); the grid's own repeat of `mos_ss`/125 °C is bit-identical to the probe and locks at 1.103 %. Row 7 stays open: one condition fails, on a circuit that is not the current divider or VCO. See [`records/RECORD-001`](sg13cmos5l-closed-loop-real-divider/records/RECORD-001-repaired-divider-in-loop-nominal.md) (issue #159, follow-up #168) and [`records/RECORD-002`](sg13cmos5l-closed-loop-real-divider/records/RECORD-002-divider-compatible-operating-point-nominal.md) (issue #401) |
| [`sg13cmos5l-lock-detector-window`](sg13cmos5l-lock-detector-window/) | Real-subckt `lock_detector` assert window, hysteresis, chatter and supply current, plus the `XCW`/`XDW.XC1` MOM-uncertainty sensitivity | 16 (lock-detector targets), 11 (power, one more domain) | **`RECORD-001` (#38, pre-resize): window, hysteresis and no-chatter all bounded, and all three fail the ported criteria at every corner.** Window = 0.219–0.409 ns (target ≥2.5 ns); no hysteresis resolves at the ladder's 0.15×-window step at any of 92 points (target ≥25% of window); **92/92 points chatter**, including at a 10×-window static phase error. Cause is measured directly: the integrating node's own `XRPU`·`XCW` time constant (0.71–1.71 ns) is 23–1412× shorter than the reference period across the whole ported 1–25 MHz range, so `VWIN` fully re-settles every cycle regardless of phase-error size. The ±20% MOM band moves the window 7–8% (not the dominant term) and does not change the chatter/no-hysteresis verdict at any point. Static-phase-offset comparison stays `insufficient-evidence` (needs an unmeasured PFD/CP record); `lock_detector`'s own supply current (0.79–60.3 µA) is bounded, corroborating the combined figure in the `sg13cmos5l-closed-loop-lock` row above with a dedicated per-domain measurement.<br><br>**`RECORD-002` (#52, post-resize): `XRPU` `l=6u`→`l=700u`, `XCW` `w=8u l=8u`→`w=40u l=40u`, `XDW.XC1` `w=4u l=4u`→`w=40u l=40u` — the window and no-chatter criteria now PASS.** Window = 3.688–11.24 ns against the ≥2.5 ns floor at 81/81 points (worst-case margin 1.475×, including an explicit worst-case axis stack RECORD-001's grid did not contain); `steady` at 18/18 ladder corners at a 10×-window static phase error, at both ends of row 2's DR-005-amended 3.5–24.4 MHz range; `R·C` = 2.29–5.58 µs = **8.0–19.5×** the slowest reference period (6.4–23.4× including the ±20% MOM band), against 23–1412× *below* it before. **Hysteresis still fails** (<20% of window vs ≥25%), and RECORD-002 separates the cause into two measured terms that are both outside the three devices #52 resized: `schmitt_hv`'s feedback devices are tied to the wrong rails (0.9–1.6 mV measured, vs 881–979 mV for the classic connection) and — binding over that — the settled-`VWIN`-vs-phase-error transition is ≤0.05× the window wide, set by the `XRPU`/`XMPD` strength ratio, so rewiring the Schmitt alone measurably changes nothing. Row 11's `lock_detector` domain re-bounded at 2.48–95.1 µA for the resized block. One fixed sizing covers the whole amended `f_ref` range, so **row 2 needs no narrowing and no decision record is owed**.<br><br>**`RECORD-003` (#66, post-hysteresis-fix): `schmitt_hv`'s two feedback devices re-tied to the classic connection and `XMPD` `w=2u l=0.5u`→`w=0.25u l=16u` — ALL THREE of row 16's measurable criteria now PASS.** Hysteresis **50–800% of the window, 0 of 21 corners below the ≥25% criterion** (worst case 50%, i.e. 2.0× the criterion, at the 24.4 MHz corners); `steady` at **21/21** at a **20×**-window static phase error (RECORD-002 probed 10×); assert window **3.688–11.24 ns at 102/102** points and `R·C` **byte-identical** to RECORD-002 at 8.0–19.5× `T_ref`, so #52's two passing criteria are re-measured rather than assumed. The two fixes are each necessary and neither is sufficient: `schmitt_hv` goes from **0.88–1.58 mV** to **804 mV–1.058 V** of input-referred hysteresis (measured on **both** PDKs, 108 rows), and `XMPD`'s size is a **two-sided measured bound** — stronger fails the criterion at the fast end, weaker pushes the de-assert threshold past two-thirds of a reference period at the slow end. This record also runs on **x86-64**, so `cap_cmomi.osdi` loads and the `real` DUT variant returns: it closes RECORD-002's own arm64 gap (the closed-form nominal matches the real model to every printed digit; `real` vs. `ideal0.00` moves `twin_r` by ≤0.057%). Row 11's `lock_detector` domain re-bounds to **2.47–234 µA**, the top of which is attributed by control to `schmitt_hv` crowbar current while `VWIN` rests inside the now-wide hysteresis band, not to switching<br><br>**`RECORD-004` (#76, post-crowbar-mitigation): decided by measurement that the crowbar current is an accepted residual in realistic operation, then mitigated anyway.** A `sg13cmos5l-closed-loop-lock` deck (`run_closed_loop_vwin_dwell.sh`) instruments the pre-mitigation block inside a genuine closed-loop acquisition at three initial control voltages, now representative since issue #72's `cp` mismatch closed via #85: **`VWIN` never enters the hysteresis band** (`dwell_frac` = 0.000000 at all three `VC0` points; the pre-#52 control block reaches 0.0001 at one). `schmitt_hv`'s six channel lengths are lengthened `l=0.5u`→`l=2u` regardless (crowbar current 3.2–4.3× lower at every corner, `../sg13cmos5l-lock-detector-window/corners/schmitt_crowbar_variants.csv`, 180 rows; hysteresis-in-volts changes only 0.978–1.036×; the static in-band phase-error zone this cell reaches is unchanged at every corner to within ~1.4 percentage points of `T_ref`) and landed on the SG13G2 sibling `schmitt_hv.sch` in this same change. **All three of row 16's measurable criteria re-verified, unchanged in substance**; row 11's `lock_detector` domain re-bounds to **2.48–113 µA** (10×-window probe, down from 234 µA) / 40.75–103.29 µA (20×-window probe, now the full 21-corner matrix rather than one spot-checked corner)<br><br>**`RECORD-005` (#136, `XRPU` bulk `sub!`→`VSS`, the layout LVS repair): nominal corner only, byte-identical to `RECORD-004`; full grid NOT re-run.** One netlist line changes (`XRPU VDD VWIN sub! rhigh` → `… VSS …`); every deck in this slug already ties `sub!` and `VSS` to 0 V. At `mos_tt`/`res_typ`/27 °C/3.3 V/3.5 MHz/`real` every reduced row (window, R, C, Schmitt, assert/de-assert, hysteresis 300 % of window, `steady`, `trec`, `idd`) is byte-identical to `RECORD-004`; 4/21 raw ladder rows differ by ≤ 20 µV on `VWIN` (solver noise, disclosed). The other 20 ladder corners and the window/Schmitt grids were not run: this host class must send corner grids to the batch fleet, and `klt sim`'s batch backend refuses `ihp-sg13cmos5l` (klayout-tools#2727). Full-PVT verdicts remain `RECORD-004`'s, owed a re-run<br><br>**`RECORD-011` (#139, full grid on the batch fleet, `run_batch.sh`, jobs `klt-sim-4cd2688193ce`/`b42084f0bd7f`/`c47978accdd4`/`91d00c2cba7d`): the full-grid run for the `XRPU`-bulk DUT is done, compared with `RECORD-004`'s `*_crowbarfix` outputs, 0 missing rows.** All R-independent rows (window, Schmitt, tstep, C extraction) match to the last printed digit at 163 of 165 rows; the ladder shifts at 21/21 corners because the PDK `rhigh` card moved after the pins (`f7bca326` vs `607e18d4`, R(XRPU) −4.5 to −8.7 %), so ladder-derived row-16/row-11 results are **not attributed to the DUT alone** (same-PDK control owed to #257). Row 16 criteria hold on the current PDK (0/102 below 2.5 ns, 0/21 below 25 %, `steady` 21/21); row 11 10×-probe 2.49–116 µA. The 20×-window `idd_outlock` probe is not in the batch driver and is still owed; full-grid status for it is not cleared |
| [`sg13cmos5l-divider-nrange-retiming`](sg13cmos5l-divider-nrange-retiming/) | `divider_chain` functional N range + `XFRT` retiming margin at the measured top-of-band frequency, plus the chain's own average supply current | 3 (multiplication ratio / retiming margin), 11 (power, one more domain) | **The committed (as-drawn) design does not function as a divider at any of 9 tested corners** — its `dff_tg_hv` hold path is a self-biased inverter, not a real latch (0/9 corners hold at the rail; settles to a process/supply-dependent mid-rail voltage instead). This is the block-level root cause of the same non-toggling feedback node `sg13cmos5l-closed-loop-lock`'s Part A independently observed in a real closed loop. A proposal variant (`fbfix`, not committed) with a minimal 3-line hold-path fix holds cleanly at the rail in 9/9 corners and divides by exactly `N=64` (one exact simulated calibration point) at a 100 MHz low-frequency baseline, matching the structural `N ∈ [64,127]` formula's floor. Retiming margin at the measured top-of-band frequency (1562.0 MHz) is judged **inadequate** for this specific proposal sizing (its own single-flop setup-time sweep fails to capture at every tested `TSU` up to 300 ps, at all 3 tested corners) — no numeric margin bound is claimed (`insufficient-evidence`, whole-chain transient convergence was not reliably reproducible in this session). The missing-reset / OP-convergence gap is recorded as its own design finding, not routed around. On row 11: the functional `fbfix` variant draws ≈166 µA average at the 100 MHz baseline, ~46× below the 7.653 mA the closed-loop record measured for the as-drawn `divider_chain` — corroborating that row's own flag that its figure is inflated by the malfunction rather than a clean design number (different variant and operating frequency, so corroboration, not a like-for-like substitute) |
| [`sg13cmos5l-divider-max-frequency`](sg13cmos5l-divider-max-frequency/) | `divider_chain` alone, maximum ideal-clock input frequency at which every FB period divides exactly N — N=64/127, the 9-point baseline PVT star, 640→1562 MHz, 16 MHz resolution (the "Divider speed evidence" gap, issue #402) | 3 (divider speed context) | **Bounded, and below row 1's VCO ceiling at every corner**: N=64 exact-N limits 880–1328 MHz across the star (nominal 1120 MHz, first miscount 1136 MHz), N=127 at 0.661–0.675× those (eight two-sided corners; the ninth has no N=127 exact point to ratio against); `mos_tt`/125 C N=127 has no exact point anywhere in 640–1562 MHz — it divides by **126**, a sustained off-by-one, at the bottom of the band (a wrong modulus, not a speed limit). Harness anchored against the closed-loop slug's committed bracket (640 MHz exact, 1.28 GHz = 96 — same byte-identical DUT). First-failing stage named with committed waveform evidence: **XD0** (the first `div23_cell`) misses captures and stretches every FB period (80 edges in, 32 out at 1136 MHz) while `ck1..ck5,fb,divout` stay at the ideal cascade — the same stage the anchor shows off-count at 1.28 GHz. Whole-chain functional limits contradict the row-3 isolated-flop closing brackets in both directions (`tt` corners divide exactly 29–59 % above their brackets; `ff`/27 C miscounts below its 1277 MHz bracket), supporting the in-situ reading `sg13cmos5l-divider-retiming-sizing` RECORD-002 flagged unresolved. Resolution control: bound re-verified at half the sampling step; failing-point edge counts are timestep-sensitive (85 vs 88 at 1152 MHz, 10 vs 20 ps) and reported as solver-dependent. Pinned-PDK bytes staged with every job; 191 batch job ids in `corners/batch-jobs.csv`. **`RECORD-002` (#515, diagnosis only, same DUT) names the one-sided cell's mechanism.** At `mos_tt`/125 C/N=127/640 MHz the first departing stage is **XD0**: `ck=126` against `ck1..ck5,fb,divout = 63,31,15,7,3,1,1` (the N=127 ideal) — one un-swallowed cycle per FB period. Measured on a 19-vector modulus-path wave dump: the launch chain into XD0's MODOUT flop (two `dff_tg_hv` clk-to-Q + NAND2/INV, 1.65 ns at 125 C) misses the intended CK edge by 0.091 ns. The flop captures two 1.5625 ns CK periods late, at +3.125 ns relative to the intended edge, and MODOUT rises at +3.744 ns, after MODIN ends. The 27 C control's MODOUT rises at +0.451 ns relative to the intended edge. At mos_tt/125 C, N=127 is exact at 100 and 200 MHz, divides by 126 at the sampled 640–832 MHz points, and counts 137/136 at 896 MHz (RECORD-001). The onset lies between 200 and 640 MHz, with 320 and 480 MHz outstanding. At 640 MHz, N=127 is exact through 85 C and divides by 126 at 105 C in mos_tt. At 125 C, mos_ff is exact and mos_fs divides by 126. The measured odd words N=65 and N=127 each lose one, and the measured even words divide exactly, consistent with a lost weight-1 swallow. The 100 MHz slow/hot control divides exactly under both drive shapes. DR-024 subsequently passed both schematic matrices in RECORD-014. On the compact extraction, the four slow-corner misses from RECORD-015 and both endpoint controls now count exactly at 1562 MHz. Both full extracted matrices remain open in #735. [RECORD-016](sg13cmos5l-divider-max-frequency/records/RECORD-016-dr024-compact-extracted-divider.md) |
| [`sg13cmos5l-divider-retiming-sizing`](sg13cmos5l-divider-retiming-sizing/) | `dff_tg_hv` width-sizing sweep against the row-3 one-edge retiming closure (issue #189) | 3 (retiming closure, R-3) | **Closure at 1562.0 MHz not reached; partial campaign.** Uniform width scaling breaks the chain; per-group sizing (8 variants) leaves the tt/27 and ff/-40 setup floor at 500 to 600 ps (needs `t_arr` <= ~140 ps vs 484.9 ps measured); only ss/125 improved (1000-1500 to 600-700 ps, feedback weakened). No resized variant has a measured `t_arr`, so no improved closing bound is claimed. RECORD-002: 9-corner retime of feedback-weakened variants + opposite-edge retiming (best deck bound 1301 MHz at tt/-40 C, still short); ss/27 C and tt/125 C divider core stops dividing between 1400 and 1562 MHz; in-situ capture looks k+1, conflicting with the setup-deck reading (unresolved). RECORD-003 (waveforms, tt/27 C and tt/-40 C, 1562 MHz): rising `DIVOUT` is captured k+1 with clk->Q 387 to 451 ps (nrange RECORD-003's k+2 reading excluded), falling `DIVOUT` is captured k+2 (retimed `FB` duty-distorted by about one period); the isolated setup deck only scores `Q` correct within 160 ps, which explains the disagreement; spec unchanged |
| [`sg13cmos5l-postlayout-pex-pvt`](sg13cmos5l-postlayout-pex-pvt/) | **Post-layout**: the `vco` and `cp` campaigns above re-run against parasitic-annotated netlists `klt extract --deck sg13cmos5l --parasitics` produced from the ROUTED layout, each alongside a schematic-level control arm re-run on the same host | 4/5 (Kvco), 6/6a (Icp trim) -- re-measured post-layout, not re-derived | **Real extracted parasitics WERE modelled** -- stated in as many words, per issue #30's own AC: klt's curated `sg13cmos5l` metal R/C coefficients (klayout-tools#2126, merged 2026-09-19, closing #2113), with `metals_without_coefficient` EMPTY for all six routed blocks. Extraction re-run from a clean upstream checkout and reproduces the committed netlists byte-identically. **`cp` (LVS match, 20/20 devices): the ratified Icp-trim table survives post-layout unchanged** -- +0.055..+0.632% (UP) / +0.017..+0.211% (DN) over 306 PVT points, worst case 0.51 uA on a 2.5-80 uA ladder. **`vco`: 0.4768-0.5312x the schematic frequency at 60/60 points** (band 223.7-789.5 MHz vs. 445.3-1562.0 MHz), attributed by a 7-variant diagnostic to **~99% parasitic CAPACITANCE** (extracted device geometry alone: 0.69%; parasitic R: a further ~0.7 pp). **Three caveats the record states rather than implies**: (a) that 2x is an UPPER BOUND set by routing style, not a floorplan prediction -- this flow draws 7178 um of wire for a ~45-device ring VCO, 413 um on `ring1` alone, and a C-scaling bracket puts a 10x-less-wire floorplan near -6..-10%; (b) `vco` has NO confirmed layout-vs-schematic topology match, so part of its deviation could be the unmatched comparison (bounded, not root-caused); (c) the deck's coefficients are the uncalibrated public-data starter values klayout-tools' own docstring says they are. Both control arms reproduce their committed campaigns (VCO 60/60 byte-identical; `cp` to 4.9e-5%). **No spec row is amended** on a non-representative floorplan |
| [`sg13cmos5l-klt-pex-signoff`](sg13cmos5l-klt-pex-signoff/) | Nominal `klt pex` envelopes for six routed blocks. The VCO uses single-block record `20261230-024900-abed8d59-vco`. The other five bind to `20261230-184536-558d9e4a` by GDS hash. RECORD-019 measures the compact DR-024 divider at 100 MHz | 7 (post-layout) | `RECORD-001`: all five `body_bias: biased`; deltas not graded (no limits): vco period +151 %, loop_filter t63 +29.6 %, pfd up_avg +77.8 %, cp +0.17 %/-0.05 %, divider ratio 64.0 both legs.<br><br>**`RECORD-002` (#195): re-bound to the DR-010 `pll_cp` redraw.** All five were re-run on the new record. The four unchanged blocks reproduce RECORD-001 exactly. cp is now +0.141 %/-0.039 % (Icp at DC only; the bench does not observe `VDUMP` tracking). Needs an OSDI-v0.4 ngspice (ngspice-46); the host's ngspice-42 cannot load the PDK's `psp103`, and `--backend batch` refuses `osdi_preload`.<br><br>**`RECORD-012` (#683): re-bound to the DR-010 Amendment 1 `pll_cp` redraw.** All six were re-run on the new record; the five unchanged blocks' envelopes are byte-identical to RECORD-011's. The cp leg is re-flattened from the export #671 landed, and the cp benches now observe the dump buffer: `VDUMP`, `VOUT` and the tracking offset `VDUMP - VOUT` beside `Icp`, read on both legs through the unchanged nine-pin DUT (`v(xdut.vdump)`). At the nominal 10 uA point the offset is -76.0 / +71.9 mV (up / dn) on the schematic leg and -76.3 / +72.2 mV extracted; `Icp` is -0.07 % / +0.001 % on the redrawn routing. `STALE_PENDING` is empty; `check_pex_coverage.py` holds cp to those rows. The post-layout tracking PVT campaign is #672's. **RECORD-015 (#759)** measures 1.41402 ns schematic and 2.07947 ns extracted on the re-floorplanned VCO. RECORD-016 supplies the current VCO envelope (1.41402 ns schematic, 1.66397 ns extracted). |
| [`sg13cmos5l-vco-refloorplan`](sg13cmos5l-vco-refloorplan/) | Post-layout check of the #759 `pll_vco` re-floorplan: nominal `klt pex` on the VCO-only layout record, and the declared 135-condition grid | 7 (post-layout) | `RECORD-002`: nominal extracted/schematic frequency 0.850 (target > 0.78 met). `RECORD-004`: grid complete (1836 units per arm), extracted common window 526.96 to 855.94 MHz; divider compatibility pending #735 |
| [`sg13cmos5l-pfd-input-threshold`](sg13cmos5l-pfd-input-threshold/) | Reference-input (`REF`) electrical levels of the committed `pfd`: DC trip points of the REF edgedet's internal nodes (`d1`, `xd5`, `ntmp`) plus 32-step edge-registration ladders at the row-2 range endpoints (3.5 / 24.4 MHz, 30 / 70 % duty), on the batch fleet | 2 (row-2 input stimulus), R-5 | **Row-2 input levels measured, not proposed** (issue #403; the V_IL/V_IH values stay DR-002's ruling): at every corner of the 9-point correlated bundle x VDD box the still-registering window comfortably accepts a rail-to-rail drive. Binding V_IL: low levels up to **1.306 V** (43.5 % of VDD) still register every rising edge, at `typ` and `fast` 3.0 V; binding V_IH: high levels down to **2.032 V** (56.5 % of VDD) still register, bound by `typ`/3.6 V. Boundaries are bundle+VDD-driven — byte-identical at both frequency endpoints and both duty extremes at every corner (no stimulus dependence resolved at the ~96 mV ladder resolution; the 30 %-duty/24.4 MHz shortest-high-time point does not bind) — and the DC trip sits at 43.5–47.8 % of VDD. The V_IL boundary brackets the DC `d1` trip at 32/36 stimulus points (the 4 misses are one corner, 3.9 mV inside one ladder step) and the V_IH boundary sits +0.218 to +0.364 V above it (near-trip highs degrade the `set_up` pulse below mid-rail before the inverter's static trip is crossed). 81/81 batch units (probe + 6 shards, one `batch_no_capacity` refusal resubmitted). `mos_sf`/`mos_fs`, mismatch, post-layout and DR-005's proposed 1–25 MHz widening are not swept; no spec value proposed |

**Still deferred, and explicitly `insufficient-evidence`** (follow-up issues
filed off #27, each Part of #16):

| Spec row | Why it is still open |
|---|---|
| 3 — divider retiming margin, numeric bound only (#36) | The functional half of this row is now **closed** by `sg13cmos5l-divider-nrange-retiming` (above): the committed design does not divide at any tested corner (root cause: a `dff_tg_hv` hold path that is a single inversion loop, not a bistable latch — the same defect `sg13cmos5l-closed-loop-lock`'s Part A saw as a non-toggling feedback node), and a proposal variant's low-frequency `N=64` behaviour is bounded against the structural `N ∈ [64,127]` range. What remains open is the narrower gap: the specific top-of-band (1562.0 MHz) retiming-margin *number* stays `insufficient-evidence` — the whole-chain transient there was not reliably reproducible within that session's compute budget, so the qualitative "inadequate margin" conclusion rests on a lighter-weight single-flop setup-time sweep instead |
| 7 — lock time (#37) | `sg13cmos5l-closed-loop-lock` attempted this directly. `records/RECORD-001` found neither loop acquiring lock; `records/RECORD-002` (issue #50) root-caused Part B's own non-convergence to a `pfd` self-reset inverter-parity defect; `records/RECORD-003` (issue #56) fixes that defect and re-runs both decks. Part B now **frequency-locks** (zero cycle slips, `Δf`/`f_ref` within 0.03% of `f_ref` held for the full final microsecond) but settles at a stable ≈9.18%-of-`T_ref` static phase error, above the 5% threshold this record's own row-7 criterion uses. `records/RECORD-004` (issue #70) then **confirms** the previously-stated-but-unconfirmed hypothesis: a diagnostic-only substitution forcing `cp`'s `up`/`dn` currents exactly equal collapses that residual to noise-level (mean −0.00044% in the pinned dual-tree rerun, `RECORD-012`; −0.00235% in the original run, vs. 9.176%) and extends the longest dual-lock-holding run from 4 to 41 cycles (identical in the rerun), with the reset-chain delay-symmetry candidate correspondingly ruled out as a material contributor. Still `insufficient-evidence` for the COMMITTED design (no mitigated `cp` has been built or verified yet — that is issue #72's own scope), but the causal chain is now bounded rather than merely plausible, and a specific design-level mitigation path (tighten `cp`'s current-mirror matching) is identified. Part A still does not lock, independently over-determined by the separate `divider_chain` defect (#36). **`records/RECORD-005` (issue #72) implements that mitigation** (`design/sg13cmos5l/cp.sch`'s on-chip cascode bias replica, `DR-006`) and re-runs Part B against the real, transistor-level mitigated block: the static phase error drops only to **8.203%** (from 9.176%), still above the 5% threshold — **row 7 stays `insufficient-evidence`/fails for the mitigated design too**, and the causal weight shifts from the now-small DC magnitude mismatch (−0.298% at this operating point) toward an unconfirmed but best-fitting switching/dynamic charge-mismatch candidate RECORD-005 names but does not itself isolate **`records/RECORD-006` (issue #150) isolates that candidate on the same proposal deck, nominal corner only: it is dump-node charge sharing, not switch timing or the PFD reset window.** `cp_dumpbuf` (an NMOS source follower) holds `VDUMP` ≈0.94 V below `VOUT`, so every UP and every DN turn-on pulls ≈20–23 fC out of the filter to recharge the leg's switch-common node (open-loop: −41.3 fC per pulse pair, same sign for both legs, width-independent). That predicts 8.22% vs. 8.20% measured. An ideal `VDUMP = VOUT` diagnostic gives 1.05% with a 45-cycle lock (lock time 250 ns); restoring only the 0.94 V level shift brings 7.40% back; ideal switches give 5.18%; and reset-window changes (overlap 0.86×/1.17×) move the error by ≤0.012 pp. **Row 7 still fails for the committed design**; the proposed fix (make `VDUMP` track `VOUT` at DC) is a separately scoped `cp.sch` change **Nominal real-divider re-run (issue #159, evidence retained in #168):** with the repaired `divider_chain` in the loop at 20 MHz / band `11`, the N=64 loop did not acquire and the divider alone miscounts at 1.28 GHz (96 edges per FB period) — see [`sg13cmos5l-closed-loop-real-divider/records/RECORD-001`](sg13cmos5l-closed-loop-real-divider/records/RECORD-001-repaired-divider-in-loop-nominal.md). [`RECORD-002`](sg13cmos5l-closed-loop-real-divider/records/RECORD-002-divider-compatible-operating-point-nominal.md) (issue #401) later ran the divider-compatible point — band `00`, `f_ref` = 9.375 MHz (600 MHz) — where the real-divider arm acquires and holds the dual-lock criterion for the final 91 cycles of a 10 us window at 1.729% of `T_ref` static phase error (warm start; nominal-only, pre-layout; PVT campaign pending, #516). Neither record is a PVT or post-layout result, and no spec row is ratified from them — row 7 still names no number |
| 10 — reference spur (#37) | `sg13cmos5l-closed-loop-lock` attempted this directly; stays `insufficient-evidence` — even post-`pfd`-fix (`records/RECORD-003`, issue #56), Part B is frequency-locked but not phase-locked within row 7's own criterion, so there is still no stable, locked carrier to define a spur around per this row's own requirement |

Row 16 (lock-detector window/hysteresis/chatter) is no longer deferred —
`sg13cmos5l-lock-detector-window` (#38) bounds it, and the bound is a
failure to meet the ported criteria at every corner; (#52) then re-sizes
the block and re-measures it — the assert-window and no-chatter criteria
pass at every corner re-measured, with the hysteresis criterion still
failing and its cause separated into two measured terms outside that
resize's own scope; (#66) then fixes both of those terms and re-measures
again — **all three of row 16's measurable criteria now pass**, hysteresis
at 50–800% of the window against a ≥25% target with 0 of 21 corners below
it. The "≥ 2× worst static phase offset" half of the row stays
`insufficient-evidence` (see the campaign table above). Row 11 (power) is likewise no longer deferred as a whole: every
domain has now been measured somewhere in the campaign table — `vdd_vco`
(#27), `cp` (#27), the five remaining domains simultaneously at one
operating point (#37), `lock_detector` per-domain (#38) and
`divider_chain` per-domain (#36) — though the as-drawn `divider_chain`
figure carries the malfunction caveat noted in both of those rows, so a
clean whole-PLL total still waits on the design fixes (#56). Row 3 is the
only row above whose *functional* question is answered while a numeric
sub-bound stays open. None of the remaining deferred rows is
MOM-cap-sensitive in DR-003 Finding 2's own sense, so they remain outside
that record's specific obligation even though they are open
`spec/porting-plan.md` "re-derive" rows.

## SG13G2 campaign status

Tracks issues #81, #82 (Part of #16 via #78), #97 and #120. #81/#82 are
Phases 1/2 and 2/2 of the decomposition #78's own Scope section calls for
("stand up the slug + extract R/C" then "re-derive and re-measure"); both
have landed. #97 is a second, independent SG13G2 slug — the SG13G2 twin of
the SG13CMOS5L port's own `sg13cmos5l-vco-kvco-table` (issue #23). #120 is
the third: re-verification of the #112 divider repair ported to the
non-port `design/` tree.

| Slug | Claim under test | Spec row(s) (`spec/porting-plan.md` §1.2) | Status |
|---|---|---|---|
| [`sg13g2-lock-detector-ratio`](sg13g2-lock-detector-ratio/) | Matched-current lock detector candidate (DR-021) | 16 (lock-detector targets) | [RECORD-001](sg13g2-lock-detector-ratio/records/RECORD-001-ratio-current-screen.md) has partial 3.5 MHz bounds, estimates and the outstanding two-sign grid. [RECORD-018](sg13g2-lock-detector-ratio/records/RECORD-018-planned-3mhz5-and-50mhz-widths-and-candidate-test.md) is the latest PFD-driven grid: 287 pass (136 at 24.4 MHz, 151 at 50 MHz), 0 miss, 523 unresolved, 0 missing of 810 with the RECORD-013 cycle-boundary call and the RECORD-014 opt-in checkpoint-drift bounded call, which is checked against recorded continuations only (up to 136 µs at four -40 °C `res_wcs` corners); 42 pass, 0 miss, 768 unresolved, 0 missing without the checkpoint-drift call; 29 pass, 0 miss, 781 unresolved, 0 missing under the RECORD-004 calls alone. Its opt-in measured-extreme call grades nothing; on reruns of 32 of the 3.5 MHz widths it was chosen on (24.9 to 52.9 µs of new continuation on the 63 of 64 copies that completed), its forecast held for every copy that completed with a resolved decay of at most 40 µs (62 of 63), and its candidate grid holds the first 62 passes at 3.5 MHz. |
| [`sg13g2-lock-detector-window`](sg13g2-lock-detector-window/) | Real-subckt SG13G2 `lock_detector` assert window, hysteresis, chatter and supply current, plus `cap_cmim`'s own real process-corner sensitivity | 16 (lock-detector targets), 11 (power, `lock_detector` domain) | **Phase 1 (#81, pre-resize): extraction and stand-up only, no `RECORD-NNN`** — `rc_extract.csv`: `R` = 11.8–28.6 kΩ, `C` = 22.2–27.1 fF (`XDW.XC1`) and 49.5–60.4 fF (`XCW`) across `cap_cmim`'s own real `cap_typ`/`cap_bcs`/`cap_wcs` corner × temperature (a real corner axis this device has and SG13CMOS5L's `cap_cmomi` does not — see the slug's README). The window/ladder/schmitt/tstep CSVs from that run show the same pre-resize signature the SG13CMOS5L sibling's `RECORD-001` found (`R·C` = 0.65–1.57 ns, 0.0023–0.038× `T_ref`; chatter at 36/36; window 0.219–0.393 ns).<br><br>**`RECORD-001` (#82, post-re-derivation): `XRPU` `l=6u`→`l=500u`, `XCW` `w=6u l=6u`→`w=45u l=45u`, `XDW.XC1` `w=4u l=4u`→`w=45u l=45u`, `XMPD` `w=2u l=0.5u`→`w=0.25u l=12u` — ALL THREE of row 16's measurable criteria PASS.** Assert window **3.732–10.249 ns at 37/37** points (worst case 1.493× the ≥2.5 ns floor, at an explicit worst-case axis stack #81's grid did not contain); **`steady` at 21/21** ladder corners at a **20×**-window static phase error; hysteresis **25–800% of window, 0 of 21 corners below the ≥25% criterion**, and the single 25.0% corner — which is the ladder's own 0.25×-window quantum — resolves to **43.0% (1.72×)** on a 0.05×-window sweep interpolated against that corner's own measured Schmitt trip points (`hysteresis_diag.csv`). `R·C` = **2.65–7.88 µs = 9.26–27.59×** the slowest reference period, against 0.0023–0.038× before. **Every one of the four numbers is derived on THIS PDK, and none equals the SG13CMOS5L sibling's** (`rc_sizing.csv`/`rc_pairing.csv`, `window_sizing.csv`, `xmpd_sizing.csv` are the sizing evidence) — `cap_cmim` is ≈1.5 fF/µm² against `cap_cmomi`'s ≈1.06, so SG13G2 reaches the same window delay from 2025 µm² of MIM instead of 2 × 1600 µm² of MoM, and can afford a lower-impedance 0.97–2.36 MΩ integrating node. **Two findings recorded beyond the pass**: (a) the settled-`VWIN` characteristic has a *narrow-pulse knee* that makes row 16's hysteresis criterion **non-monotonic in `XMPD`'s length** (`l=8u` measures 13.0%, worse than the stronger `l=6u`'s 20.3%), so a bisecting sizing pass would converge to the wrong answer; (b) the admissible `XMPD` band is narrow (~1.6× in `L`, ~1.03× if de-assert must stay inside half a reference period) because row 16's hysteresis and the de-assert threshold's reach pull against each other across row 2's 7× `f_ref` span — structural, not fixable with the four devices in scope. Row 11's `lock_detector` domain bounded at **2.44–100.5 µA** (20×-window out-of-lock probe, not comparable with #81's 10× probe). The record also documents a **measurement error it made and corrected**: a 16 µs settling cap left `settle_frac` = 0.893 at the `res_wcs`/−40 °C corner, and an under-settled two-start-state ladder **manufactures hysteresis** — the committed data runs at 32 µs, `settle_frac` ≥ 0.9817 everywhere<br><br>**`RECORD-003` (#302, Part of #296): 50 MHz re-size and trip-band measurement.** `XDW.XC1` 45u → 37u, `XMPD` `l=12u` → `8u`, `XRPU` `l=500u` → `700u`, `schmitt_hv` feedback 1:1 → 2:1. On the original consumer grid, the positive-phase model puts both trips within 10 ns at 39/45 corners, passes reach and hysteresis at 35/45, and meets the provisional band at 18/45. Current balance brackets both trips at 22 of 23 measured consumer corners. The delay screen excludes all eight swept capacitor sizes from full-grid band compliance. At 24.4 MHz three modeled releases exceed half a period and have no settled confirmation. Evidence and reproduction commands are in RECORD-003. |
| [`sg13g2-vco-kvco-table`](sg13g2-vco-kvco-table/) | Open-loop SG13G2 `vco` frequency vs. `VCTRL` vs. 2-bit band code, real transient sweep (`XCDECAP`/`cap_cmim` kept, not stripped — see that record's `corners/matrix.md`) | 1 (output band), 4/5 (Kvco bound / band-selection rule) | **`RECORD-001` (#97): output band and Kvco-vs-band-code table bounded by a real PVT-cornered open-loop sweep (3 corner bundles x 4 band codes x 5 `VCTRL` points, 60/60 valid).** Band **445.26–1561.97 MHz**; Kvco avg **144.2–422.4 MHz/V**, Kvco peak local **162.2–379.9 MHz/V**; band select inert at `VCTRL=0.3V`, up to ~2.8x spread at `VCTRL=2.7V` (same shape as the SG13CMOS5L sibling). **Every one of the 60 measured frequencies is byte-for-byte identical to `sg13cmos5l-vco-kvco-table/records/RECORD-001`'s own table** — expected, since both designs' active devices (`sg13_hv_nmos`/`sg13_hv_pmos`) and corner-model files are literally shared between the two PDK trees, and the one per-instance difference (`XCDECAP`'s `cap_cmim`/`cap_cmomi` decap) is provably invisible to an ideal-voltage-source-driven measurement. **Confirms, rather than contradicts, `spec/decision-records/DR-005-fref-n-vco-band-reconciliation.md`'s own SG13CMOS5L-proxy assumption** — the SG13G2 band does not fall outside what DR-005 cited, so no follow-up decision record is needed. Row 3's top-of-band data point (1561.97 MHz) likewise matches DR-005's own 1562.0 MHz figure |
| [`sg13g2-divider-repair-reverification`](sg13g2-divider-repair-reverification/) | The non-port SG13G2 `divider_chain`, as repaired by #120 (the #112 repair ported verbatim to `design/dff_tg_hv.sch`): latch hold, exact commanded divide ratio, OP convergence, and the chain's own average supply current | 3 (multiplication ratio / retiming margin), 11 (power, `divider_chain` domain) | **`RECORD-001` (#120): the repair is confirmed on the SG13G2 PDK itself — DC OP converges (both ic modes; the broken as-drawn design never did), latch hold 9/9 corners at the rail, and the divide ratio is exact at every freshly simulated point (`N=64.000` at the `mos_tt`/`mos_ss`/`mos_ff` speed bracket; `N` = 65.000/96.000/127.000 structural bracket at nominal), with `idd` −218.6…−237.7 µA inside the port record's own 9-corner range.** The DUT netlist, every model card, and every OSDI object the all-MOS DUT loads are **byte-identical** to the port campaign's already-swept set (three `cmp`/`diff` checks quoted in the record), so the port RECORD-003 numbers for the stages not freshly re-run (remaining PVT points, remaining code words, tolerance arms, `setup`/`retime`) transfer as the same simulation — the same cross-PDK identity pattern `sg13g2-vco-kvco-table` established. Row 3's retiming-margin numeric sub-bound stays open exactly as the port record left it; row 3's functional-`N` half is now closed for the SG13G2 tree too |

Issue #82 (Part of #16 via #78) has since closed that loop: it re-derived
`XRPU`/`XCW`/`XDW.XC1` against `R·C ≫ T_ref` and `XMPD` against a two-sided
hysteresis / de-assert-reach bound using this slug's own `rc_extract.csv`,
and recorded the result as this slug's
`records/RECORD-001-resized-window-hysteresis-chatter.md` — following the
SG13CMOS5L sibling's `RECORD-001`→`RECORD-002`→`RECORD-003` precedent
(issue #38 measures, #52 resizes `XRPU`/`XCW`/`XDW.XC1`, #66 resizes `XMPD`)
but compressed into a single record on this PDK, because `schmitt_hv`'s
feedback wiring was already fixed here by #66 and so the second half of that
sibling sequence had nothing left to repair. **The two PDKs' `lock_detector`
sizings are now both measured and are deliberately not identical** — see
`design/README.md` § "SG13G2 `lock_detector`: re-derived, no longer
provisional" for the device-by-device comparison.

## Provenance of this convention

Per `spec/porting-plan.md` §1.3: this directory structure and its
append-only discipline are carried over from `2AMLogic/gf180-pll`'s own
`sim/README.md` (itself copied from `2AMLogic/gf180-bandgap`) — a
methodology convention, not circuit data, so no SG13G2/SG13CMOS5L
re-derivation applies to the convention itself.
