#!/usr/bin/env python3
"""Item 9 coverage gate: testbench shipped, cold-start documented, PDK pinned.

T1 item 9 ("Testbenches shipped") needs every claimed measurement's testbench
committed, a cold-start invocation a third party can run, and a pinned PDK
revision. Nothing in klt can grade that, so this gate checks it directly.

sim/README.md carries a "Cold start" section with (a) a pin block, one line
per PDK tree, ``PDK-PIN <tree> <40-hex commit | UNKNOWN>``, and (b) a bench
index table, one row per entry point: ``| `slug` | `entry` | `invocation` |``.
The pin block is read through ``sim/tools/cold_start.py``, the one reader of
that section, shared with the pinned-PDK staging helper
(``stage_pinned_pdk.resolve_pinned_pdk``), whose opt-in checkout check used to
take the first concrete pin line anywhere in the README instead (#686); the
bench index table and the pin rules below stay this gate's own.

For every sim/<slug>/ that has a records/ directory the gate requires:
  * the slug is in the index, and every indexed slug exists (both ways);
  * each indexed entry point is shipped inside the bench, with execute
    permission for shell scripts;
  * each invocation is a Bash command that names the indexed entry point;
  * every records/RECORD-*.md cites a PDK revision (a paragraph naming the PDK
    ``revision``/``commit`` or a tree checkout with a >=12-hex SHA) and a
    tool version (ngspice-NN or klt X.Y). A cited revision that disagrees with the pin for
    the cited PDK tree (the bench's for an unqualified citation) is a
    DISCREPANCY and always fails, unless an ``old-revision`` addendum marks
    that tree and revision for that record (below).
  * the pin for the bench's PDK tree is a 40-hex commit (not UNKNOWN).

Records are append-only, so records written before this gate cannot be
edited to add a revision. Those are grandfathered in KNOWN_DEFECTS (path ->
follow-up issue); a record not listed there must pass, and a listed record
that now passes is a stale entry. A listed record must also be resolved by an
addendum (below): the list records why it is defective, it does not excuse it.
An unresolved association or an UNKNOWN pin fails the gate whether or not
item 9 is cited (issue #218). A separately withheld replacement has a valid
association but lacks audited evidence needed to cite or grade item 9.

The item-9 attestation inventory (``manifests/inventories/item-9.json``) must
agree with the Cold start section whenever it exists or the manifest cites
item 9: one testbench per index row, the invocation as a runnable
``documented_argv``, the offline entry-point syntax check as ``argv``, and
both PDK pins. The reviewed #231, #320 and #237 replays must stay indexed with
their replacement records and the repository inputs to the #237 replay.
``--write-inventory`` regenerates the inventory.

Provenance addenda (append-only migration of a grandfathered record). A
committed record is never edited. Instead a new file
``sim/<slug>/records/ADDENDUM-*.md`` associates itself with ONE original in
the same bench through ``KEY: value`` lines (format: sim/README.md,
"Provenance addenda"):
  * ``ADDENDUM-FOR``  bench-relative path of the original record;
  * ``ADDENDUM-KIND`` ``recovered`` (historical provenance was recovered from
    evidence), ``superseded`` (a new rerun replaces the evidence claim) or
    ``note`` (a non-provenance annotation; it resolves nothing);
  * ``ADDENDUM-SHA256`` sha256 of the original's bytes (pins "unmodified");
  * ``ADDENDUM-EVIDENCE`` what was recovered / rerun (non-empty);
  * recovered: one or more ``ADDENDUM-PDK: <tree> <40-hex>`` lines (several
    trees = a mixed-PDK record; the slug is never trusted) and
    ``ADDENDUM-TOOL`` (ngspice-NN / klt X.Y);
  * superseded: ``ADDENDUM-RERUN`` = same-bench RECORD-*.md that cites the
    original by file name and itself passes (or is itself resolved); PDK
    lines are forbidden, since a new run does not prove the old environment.
  * note: an append-only annotation that asserts no provenance at all (e.g.
    "a committed scratch dir is superseded and not evidence"); it may target
    a defect-free record, never resolves a defect, and must not carry
    ``ADDENDUM-PDK``/``ADDENDUM-TOOL``/``ADDENDUM-RERUN``.
  * ``old-revision`` (issue #731): the record cites a former pin, a PDK
    revision that was the pin and no longer is. Records are never edited, so
    the record stays as written and this mark names the cited former pin. It
    asserts a citation only, never which tree the run read (a record may cite
    the pin and say it ran elsewhere, or could not tell). It carries one or
    more ``ADDENDUM-PDK: <tree> <40-hex>`` lines and must not carry
    ``ADDENDUM-TOOL`` or ``ADDENDUM-RERUN``. A mark is sound only when every
    revision it names is listed for that tree in ``FORMER_PINS``, is off that
    tree's pin, and is one the record itself cites (prefix rule, read by
    ``cited_revisions``); an unsound mark fails and marks nothing.
The ``ADDENDUM-<KEY>: <value>`` line grammar, the four keys every kind
carries, the supported kinds and the same-bench record target of ``FOR`` and
``RERUN`` are read once for this gate and the records gate
(characterization/addendum.py, #645); the kind-specific payloads, the hash
binding and the resolution rules are this gate's own.
A valid association resolves the original's defect (the KNOWN_DEFECTS entry
stays until a human removes it; it is then reported as resolved). Missing,
contradictory, dangling, cyclic, cross-bench, duplicate or hash-mismatched
associations fail closed. A recovered addendum contradicts its original
when a revision the original cites is not a prefix of a recovered revision:
any of them for an unqualified citation, the one for the tree a
tree-qualified citation names (both read by ``cited_revisions``, the one
citation grammar, as in ``check_record``). Historical revisions that differ
from today's pin are kept as-is and reported, never rewritten. Item 9 stays
unmet/uncited while any defect is unresolved or any pin is UNKNOWN.

An old-revision mark resolves exactly one thing: the pin mismatch of the
revisions it names. ``check_record`` reports each such cited revision as
old-revision instead of as a DISCREPANCY, and still fails every other cited
revision against the pin. It does not touch the record's other defects: a
marked record that cites no revision or no tool version still fails, and a
mark never takes the place of a ``recovered``/``superseded`` addendum. Like
a note, it does not take over the record's provenance association, so all
three can name one record.

Stdlib only. Exit 0 = pass, 1 = fail.

Usage: check_testbench_coverage.py [--sim DIR] [--manifest P] [--tier-report P]
                                   [--write-inventory]
"""
import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "characterization"))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "sim" / "tools"))
import addendum  # noqa: E402
import cold_start  # noqa: E402

FOLLOWUP = 182  # backfill of PDK revision for pre-gate records

# Pre-gate records with missing or incomplete PDK provenance. Paths relative to sim/.
_GRANDFATHERED = (
    "sg13cmos5l-closed-loop-lock/records/RECORD-001-closed-loop-lock-spur-power.md",
    "sg13cmos5l-closed-loop-lock/records/RECORD-002-pfd-reset-parity-root-cause.md",
    "sg13cmos5l-closed-loop-lock/records/RECORD-003-pfd-reset-fix-closed-loop-rerun.md",
    "sg13cmos5l-closed-loop-lock/records/RECORD-004-icp-mismatch-phase-error-diagnostic.md",
    "sg13cmos5l-closed-loop-lock/records/RECORD-005-cascbias-real-cp-static-phase-error-rerun.md",
    "sg13cmos5l-closed-loop-lock/records/RECORD-006-cp-dynamic-charge-term-diagnostic.md",
    "sg13cmos5l-closed-loop-real-divider/records/RECORD-001-repaired-divider-in-loop-nominal.md",
    "sg13cmos5l-cp-icp-trim/records/RECORD-001-icp-trim-and-mismatch.md",
    "sg13cmos5l-cp-icp-trim/records/RECORD-002-cascode-bias-mismatch-remeasure.md",
    "sg13cmos5l-cp-icp-trim/records/RECORD-003-issue83-finetrim-icp.md",
    "sg13cmos5l-cp-icp-trim/records/RECORD-004-issue79-finetrim-icp.md",
    "sg13cmos5l-divider-nrange-retiming/records/RECORD-001-nrange-retiming-margin.md",
    "sg13cmos5l-divider-nrange-retiming/records/RECORD-002-pdk-root-token-fix-reverification.md",
    "sg13cmos5l-divider-nrange-retiming/records/RECORD-003-divider-repair-reverification.md",
    "sg13cmos5l-klt-pex-signoff/records/RECORD-001-klt-pex-nominal-envelopes.md",
    "sg13cmos5l-lock-detector-window/records/RECORD-001-window-hysteresis-chatter.md",
    "sg13cmos5l-lock-detector-window/records/RECORD-002-resized-window-hysteresis-chatter.md",
    "sg13cmos5l-lock-detector-window/records/RECORD-003-hysteresis-fix.md",
    "sg13cmos5l-lock-detector-window/records/RECORD-004-crowbar-current-mitigation.md",
    "sg13cmos5l-lock-detector-window/records/RECORD-005-rpu-body-on-vss.md",
    "sg13cmos5l-loop-bandwidth-pm/records/RECORD-001-loop-bandwidth-phase-margin.md",
    "sg13cmos5l-loop-bandwidth-pm/records/RECORD-002-icp-input-refresh.md",
    "sg13cmos5l-loop-bandwidth-pm/records/RECORD-002-r1-resize-full-fref-range.md",
    "sg13cmos5l-loop-bandwidth-pm/records/RECORD-003-issue83-close-band00-mid-fref4p5-pm-gap.md",
    "sg13cmos5l-loop-bandwidth-pm/records/RECORD-004-issue79-close-band00-low-fref4p5-pm-gap.md",
    "sg13cmos5l-loop-filter-momcap/records/RECORD-001-rc-corner-momcap-sensitivity.md",
    "sg13cmos5l-loop-filter-momcap/records/RECORD-002-r1-resize-momcap.md",
    "sg13cmos5l-postlayout-pex-pvt/records/RECORD-001-postlayout-pex-pvt-vco-and-cp.md",
    "sg13cmos5l-postlayout-pex-pvt/records/RECORD-002-floorplan-aware-vco-route.md",
    "sg13cmos5l-postlayout-pex-pvt/records/RECORD-003-postlayout-pex-pvt-pfd-and-lock-detector.md",
    "sg13cmos5l-postlayout-pex-pvt/records/RECORD-004-postlayout-pex-pvt-loop-filter-and-divider-chain.md",
    "sg13cmos5l-vco-decap-momcap/records/RECORD-001-decap-momcap-sensitivity.md",
    "sg13cmos5l-vco-duty-cycle/records/RECORD-001-duty-cycle-and-vco-current.md",
    "sg13cmos5l-vco-kvco-table/records/RECORD-001-kvco-band-code-table.md",
    "sg13g2-divider-repair-reverification/records/RECORD-001-divider-repair-reverification.md",
    "sg13g2-lock-detector-window/records/RECORD-001-resized-window-hysteresis-chatter.md",
    "sg13g2-vco-kvco-table/records/RECORD-001-kvco-band-code-table.md",
)
KNOWN_DEFECTS = {p: FOLLOWUP for p in _GRANDFATHERED}

REV_RE = re.compile(r"PDK[^\n]{0,60}?(?:revision|commit|rev)[^\n]{0,40}?\b([0-9a-f]{12,40})\b", re.I)
TOOL_RE = re.compile(r"ngspice[- ]?\d+|\bklt \d+\.\d+", re.I)
INDEX_HEADER = "| Bench | Entry point | Invocation |\n| --- | --- | --- |"
INDEX_ROW_RE = re.compile(
    r"\|\s*`(sg13[a-z0-9-]+)`[^|]*\|\s*`([\w./-]+\.(?:sh|py))`\s*\|\s*`([^`]+)`\s*\|")
TOOL_PINS = {"klt": "0.10.15"}  # .github/workflows/signoff.yml's grading build
RECORD002_BENCH = "sg13g2-vco-kvco-table"
RECORD002_RERUN = f"{RECORD002_BENCH}/testbench/rerun"
IMAGE_PROBE = "sg13cmos5l-postlayout-pex-pvt/rerun325/pdk-probe"


def record002_unit_sources():
    """Files read for the credited probe and 60-point grid, even if one is lost."""
    grid = (f"{bundle}_b{band}_v{voltage}"
            for bundle in ("typ", "slow", "fast")
            for band in ("00", "10", "01", "11")
            for voltage in ("0p3", "0p9", "1p5", "2p1", "2p7"))
    for output, units in (("out-probe", ("typ_b00_v1p5",)), ("out", grid)):
        for unit in units:
            directory = f"{RECORD002_RERUN}/{output}/{unit}"
            yield f"{directory}/unit.json"
            yield f"{directory}/.klt-expanded-{unit}.sp"
            yield f"{directory}/stdout.bin"


REPLAY_SOURCES = {
    "sg13cmos5l-cp-icp-trim/testbench/gen_finetrim_rerun231.py": (
        "sg13cmos5l-cp-icp-trim/records/RECORD-011-issue83-finetrim-icp-rerun.md",
        "sg13cmos5l-cp-icp-trim/records/RECORD-012-issue79-finetrim-icp-rerun.md",
    ),
    "sg13cmos5l-loop-bandwidth-pm/testbench/gen_rerun320_requests.py": (
        "sg13cmos5l-loop-bandwidth-pm/records/RECORD-014-issue83-close-gap-rerun.md",
        "sg13cmos5l-loop-bandwidth-pm/records/RECORD-015-issue79-close-gap-rerun.md",
    ),
    f"{RECORD002_BENCH}/testbench/replay_record002.py": (
        f"{RECORD002_BENCH}/records/RECORD-002-kvco-band-code-table-rerun.md",
        f"{RECORD002_BENCH}/records/ADDENDUM-002-worker-inputs.md",
        f"{RECORD002_BENCH}/corners/record002-inputs.csv",
        f"{RECORD002_BENCH}/corners/results.csv",
        f"{RECORD002_BENCH}/corners/results-rerun.csv",
        f"{RECORD002_BENCH}/netlist-snapshots/vco.spice",
        f"{RECORD002_BENCH}/testbench/REPLAY-002.md",
        f"{RECORD002_BENCH}/testbench/gen_rerun.py",
        f"{RECORD002_BENCH}/testbench/tb_vco_kvco.sp.tmpl",
        "tools/stage_pinned_pdk.py",
        "tools/cold_start.py",
        f"{IMAGE_PROBE}/report.json",
        f"{IMAGE_PROBE}/probe.out",
        f"{RECORD002_RERUN}/probe.request.json",
        f"{RECORD002_RERUN}/rerun.request.json",
        f"{RECORD002_RERUN}/out-probe/report.json",
        f"{RECORD002_RERUN}/out/report.json",
        *record002_unit_sources(),
    ),
}
# Replacements with a valid association whose evidence is not yet audited:
# original record (relative to sim/) -> reason. Item 9 stays uncited while any
# entry is present.
WITHHELD_REPLACEMENTS = {}

TREES = ("ihp-sg13g2", "ihp-sg13cmos5l")
TREE_NAMES = "|".join(TREES)
TREE_NAME_RE = re.compile(rf"\b({TREE_NAMES})\b", re.I)
LIST_MARKER = r"(?:[-+*]|\d+[.)])[ \t]+"
LIST_ITEM_RE = re.compile(LIST_MARKER)
BLOCK_LINE_RE = re.compile(r"^(?:#{1,6}(?:[ \t]|$)|[>|]|`{3,}|~{3,}|(?:[-*_][ \t]*){3,}$)")
# Explicit fields include more deeply indented continuation lines and list
# items, including a child list item separated by blank lines.
# A general `PDK:` paragraph can also discuss trees installed on other hosts.
INPUT_FIELD_RE = re.compile(
    rf"^(?P<indent>[ \t]*)(?:{LIST_MARKER})?(?:\*\*)?(?:PDK inputs?|model inputs?|OSDI objects?)"
    r"(?:\*\*)?:[^\n]*(?:\n(?P=indent)[ \t]+\S[^\n]*"
    rf"|(?:\n[ \t]*)+\n(?P=indent)[ \t]+{LIST_MARKER}\S[^\n]*)*", re.I | re.M)
# Records also identify the source of a model or object in running prose.
INPUT_SOURCE_RE = re.compile(
    r"\b(?:models?|objects?|inputs?|symlinks?|symlinked|read|loaded|staged|resolved)"
    r"\s+(?:from|into|to)\s+(?:the\s+)?(?:sibling\s+)?"
    rf"`?(?:[^\s`]*/)?({TREE_NAMES})(?![\w-])", re.I)
# Every revision that has been a tree's `PDK-PIN` in sim/README.md and no longer
# is: the only revisions an old-revision mark may name. Moving a pin means
# adding the outgoing revision here.
FORMER_PINS = {
    "ihp-sg13cmos5l": {"607e18d4bd9214a52575c194b4181ef449f9252f"},
}
TREE_SEP = r"[ \t:=@`]*"
TREE_REV_RE = re.compile(
    rf"\b({TREE_NAMES})\b{TREE_SEP}"
    rf"(?:(?:revision|commit|rev|at[ \t]+git)\b{TREE_SEP})?([0-9a-f]{{12,40}})\b", re.I)
SINGLE = ("FOR", "KIND", "SHA256", "EVIDENCE", "TOOL", "RERUN")


def parse_addendum(path, sim):
    """Return (assoc dict | None, errors): the field rules this gate adds to
    the shared header checks (addendum.py)."""
    rel = path.relative_to(sim).as_posix()
    errs = []
    fields, pdk = {}, []
    pairs, problems = addendum.check(path, sim)
    for k, v in pairs:
        if k == "PDK":
            m = re.fullmatch(r"(\S+) ([0-9a-f]{40})", v)
            if not m:
                errs.append(f"{rel}: ADDENDUM-PDK needs '<tree> <40-hex revision>', got {v!r}")
            else:
                pdk.append(m.groups())
        elif k in SINGLE:
            if k in fields:
                errs.append(f"{rel}: duplicate ADDENDUM-{k}")
            fields[k] = v
        else:
            errs.append(f"{rel}: unknown field ADDENDUM-{k}")
    for code, detail in problems:
        if code == addendum.MISSING:
            errs.append(f"{rel}: missing ADDENDUM-{detail}")
        elif code == addendum.BAD_KIND:
            errs.append(f"{rel}: ADDENDUM-KIND must be {'|'.join(addendum.KINDS)}, got {detail!r}")
        elif code == addendum.CROSS_BENCH:
            errs.append(f"{rel}: ADDENDUM-FOR {detail} is not a record in the same bench")
        else:
            errs.append(f"{rel}: dangling ADDENDUM-FOR {detail}")
    kind = fields.get("KIND")
    if kind in ("recovered", "old-revision"):
        if not pdk:
            errs.append(f"{rel}: {kind} addendum has no ADDENDUM-PDK line")
        seen = {}
        for tree, rev in pdk:
            if tree not in TREES:
                errs.append(f"{rel}: unknown PDK tree {tree!r}")
            if seen.setdefault(tree, rev) != rev:
                errs.append(f"{rel}: contradictory revisions for tree {tree}")
    if kind == "recovered":
        if not TOOL_RE.search(fields.get("TOOL", "")):
            errs.append(f"{rel}: recovered addendum has no tool version (ADDENDUM-TOOL)")
        if "RERUN" in fields:
            errs.append(f"{rel}: recovered addendum must not name a rerun")
    elif kind == "superseded":
        if not fields.get("RERUN"):
            errs.append(f"{rel}: superseded addendum has no ADDENDUM-RERUN")
        if pdk or "TOOL" in fields:
            errs.append(f"{rel}: superseded addendum must not assert the old PDK/tool "
                        "(a new run does not prove the old environment)")
    elif kind == "old-revision":
        if "TOOL" in fields:
            errs.append(f"{rel}: old-revision addendum must not assert a tool version "
                        "(ADDENDUM-TOOL)")
        if "RERUN" in fields:
            errs.append(f"{rel}: old-revision addendum must not name a rerun (ADDENDUM-RERUN)")
    elif kind == "note":
        if pdk:
            errs.append(f"{rel}: note addendum must not assert PDK provenance (ADDENDUM-PDK)")
        if "TOOL" in fields:
            errs.append(f"{rel}: note addendum must not assert a tool version (ADDENDUM-TOOL)")
        if "RERUN" in fields:
            errs.append(f"{rel}: note addendum must not name a rerun (ADDENDUM-RERUN)")
    if errs:
        return None, errs
    return dict(fields, pdk=dict(pdk), addendum=rel), []


def load_associations(sim, on_disk):
    """`(assocs, marks, errors)`: original rel path -> provenance association
    (recovered/superseded), original rel path -> old-revision mark, and errors."""
    assocs, marks, errs = {}, {}, []
    for s in on_disk:
        for add in sorted((sim / s / "records").glob("ADDENDUM-*.md")):
            a, e = parse_addendum(add, sim)
            errs += e
            if a is None:
                continue
            tgt = a["FOR"]
            if hashlib.sha256((sim / tgt).read_bytes()).hexdigest() != a["SHA256"].lower():
                errs.append(f"{a['addendum']}: ADDENDUM-SHA256 does not match the bytes of {tgt}")
                continue
            if a["KIND"] == "note":
                # Annotation only: it may target a defect-free record, never
                # resolves a defect, and does not take over assocs[tgt] (so
                # it coexists with a recovered/superseded addendum).
                continue
            if a["KIND"] == "old-revision":
                if tgt in marks:
                    errs.append(f"{tgt}: more than one old-revision addendum "
                                f"({marks[tgt]['addendum']}, {a['addendum']})")
                else:
                    a["bench"] = s
                    marks[tgt] = a
                continue
            if tgt in assocs:
                errs.append(f"{tgt}: more than one addendum ({assocs[tgt]['addendum']}, "
                            f"{a['addendum']})")
                continue
            a["bench"] = s
            assocs[tgt] = a
    return assocs, marks, errs


def resolve(rel, defects, assocs, sim, pins, state, errs, notes):
    """True if record `rel` is defect-free or resolved by a valid association."""
    if rel not in defects:
        return True
    if rel in state:  # memo: True/False, or None while in progress (cycle)
        if state[rel] is None:
            errs.append(f"{rel}: cyclic addendum/rerun chain")
            state[rel] = False
        return state[rel]
    state[rel] = None
    a = assocs.get(rel)
    ok = False
    if a is None:
        pass
    elif a["KIND"] == "recovered":
        text = (sim / rel).read_text(errors="replace")
        citations = cited_revisions(text)
        rec = a["pdk"]
        missing = input_trees(text) - rec.keys()
        bad = []
        for tree, rev in citations:
            recovered = (rec.get(tree, ""),) if tree else rec.values()
            if not any(r.startswith(rev) for r in recovered):
                bad.append(f"{rev} ({tree})" if tree else rev)
        if bad:
            errs.append(f"{a['addendum']}: contradicts revision(s) {sorted(bad)} cited by {rel}")
        elif missing:
            errs.append(f"{a['addendum']}: missing recovered revision for {', '.join(sorted(missing))}")
        else:
            ok = True
            for tree, rev in sorted(a["pdk"].items()):
                pin = pins.get(tree)
                if pin and re.fullmatch(r"[0-9a-f]{40}", pin) and pin != rev:
                    notes.append(f"recovered {rel}: historical {tree} revision {rev} "
                                 f"differs from today's pin {pin} (retained)")
            if len(a["pdk"]) > 1:
                notes.append(f"recovered {rel}: mixed-PDK record {sorted(a['pdk'])}")
    else:
        rr = a["RERUN"]
        rp = sim / rr
        problem = addendum.target_problem(rr, sim, a["bench"])
        if problem and problem[0] == addendum.CROSS_BENCH:
            errs.append(f"{a['addendum']}: ADDENDUM-RERUN {rr} is not a record in the same bench")
        elif rr == rel:
            errs.append(f"{a['addendum']}: record cannot supersede itself")
        elif problem:
            errs.append(f"{a['addendum']}: dangling ADDENDUM-RERUN {rr}")
        elif Path(rel).name not in rp.read_text(errors="replace"):
            errs.append(f"{a['addendum']}: rerun {rr} does not cite {Path(rel).name} (unrelated)")
        elif not resolve(rr, defects, assocs, sim, pins, state, errs, notes):
            errs.append(f"{a['addendum']}: rerun {rr} is itself unresolved")
        else:
            ok = True
            notes.append(f"superseded {rel} by rerun {rr} (old environment still unproven)")
    state[rel] = ok
    return ok


def tree_of(slug):
    return "ihp-sg13g2" if slug.startswith("sg13g2-") else "ihp-sg13cmos5l"


def benches(sim):
    return sorted(p.name for p in sim.iterdir() if (p / "records").is_dir())


def parse_readme(sim):
    """The Cold start pins (``cold_start.pins``) and the bench index rows of
    ``sim/README.md``; ``(None, None, errors)`` unless the file has exactly one
    such section."""
    text = (sim / "README.md").read_text()
    sect = cold_start.section(text)
    if sect is None:
        n = len(cold_start.HEADING_RE.findall(text))
        problem = (f'has {n} "## Cold start" headings, expected exactly one'
                   if n else 'has no "## Cold start" section')
        return None, None, [f"sim/README.md {problem}"]
    _, _, table = sect.partition(INDEX_HEADER)
    index, errs = {}, []
    for line in table.lstrip("\n").splitlines():
        if not line.startswith("|"):
            break
        match = INDEX_ROW_RE.fullmatch(line)
        if not match:
            errs.append(f"sim/README.md: invalid bench index row: {line}")
            continue
        slug, entry, command = match.groups()
        path = f"{slug}/{entry}"
        if any(part in ("", ".", "..") for part in entry.split("/")):
            errs.append(f"{path}: entry point must be relative to its bench")
        elif path in index:
            errs.append(f"{path}: duplicate bench index entry point")
        else:
            index[path] = command
    return cold_start.pins(text), index, errs


def check_index(sim, index, on_disk):
    errs = []
    indexed = {path.split("/", 1)[0] for path in index}
    for slug in sorted(on_disk - indexed):
        errs.append(f"{slug}: bench has records/ but is not in the sim/README.md bench index")
    for slug in sorted(indexed - on_disk):
        errs.append(f"{slug}: listed in the sim/README.md bench index but no sim/{slug}/records/")
    for path in sorted(REPLAY_SOURCES.keys() - index.keys()):
        errs.append(f"{path}: audited replay missing from the sim/README.md bench index")
    for path, command in index.items():
        entry = sim / path
        bench = sim / path.split("/", 1)[0]
        for source in REPLAY_SOURCES.get(path, ()):
            if not (sim / source).is_file():
                errs.append(f"{path}: missing replay source {source}")
        if not entry.is_file() or not entry.resolve().is_relative_to(bench.resolve()):
            errs.append(f"{path}: entry point does not exist inside its bench")
        elif entry.suffix == ".sh" and not os.access(entry, os.X_OK):
            errs.append(f"{path}: entry point is not executable")
        if not re.search(rf"(?<![\w.-])sim/{re.escape(path)}(?![\w./-])", command):
            errs.append(f"{path}: invocation does not document entry point")
        result = subprocess.run(["bash", "-n", "-c", command], capture_output=True, text=True)
        if result.returncode:
            errs.append(f"{path}: invalid Bash invocation: {result.stderr.strip()}")
    return errs


def syntax_check(path):
    """The offline cold-start validation of one entry point: parse, never run."""
    if path.endswith(".py"):
        return ["python3", "-B", "-c",
                "import ast,sys; ast.parse(open(sys.argv[1]).read())", path]
    return ["bash", "-n", path]


def build_inventory(index, pins):
    """The item-9 attestation inventory the Cold start section implies."""
    benches_ = []
    for entry, invocation in index.items():
        path = f"sim/{entry}"
        bench = {"path": path, "cold_start": {
            "argv": syntax_check(path), "documented_argv": ["bash", "-ec", invocation]}}
        if entry in REPLAY_SOURCES:
            bench["sources"] = [f"sim/{source}" for source in REPLAY_SOURCES[entry]]
        benches_.append(bench)
    return {
        "schema_version": 1,
        "kind": "t1-attestation-inventory",
        "t1_item": 9,
        "description": (
            "T1 item 9 (testbenches shipped) for sg13g2-pll (#218). Generated from "
            "sim/README.md's Cold start section by manifests/check_testbench_coverage.py "
            "--write-inventory. Re-attestation hashes each entry point and its listed "
            "sources. Each argv checks entry-point syntax. The documented_argv gives "
            "the full cold-start command."),
        "testbenches": benches_,
        "pins": {
            "pdk": {"name": "IHP-Open-PDK (two trees)",
                    "revision": " ".join(f"{t}={pins[t]}" for t in sorted(pins))},
            "tools": TOOL_PINS,
        },
    }


def inventory_problems(path, index, pins):
    """Why the committed item-9 inventory does not match the Cold start section."""
    if not path.is_file():
        return [f"item-9 inventory {path} is missing"]
    have, want = json.loads(path.read_text()), build_inventory(index, pins)
    return [f"{path}: '{key}' differs from the generated bench index and pins "
            "(--write-inventory, then re-attest)"
            for key in want if have.get(key) != want[key]]


def join_citation_lines(text):
    """Treat soft wraps as spaces and keep Markdown block boundaries."""
    parts = []
    previous_prose = False
    for raw in text.splitlines():
        line = raw.strip()
        prose = bool(line) and not BLOCK_LINE_RE.match(line)
        soft_wrap = previous_prose and prose and not LIST_ITEM_RE.match(line)
        parts.extend((" " if soft_wrap else "\n", line))
        previous_prose = prose
    return "".join(parts)


def cited_revisions(text, bench_tree=None):
    """Return distinct (tree, revision) pairs, lowercased.

    A qualified citation names its tree explicitly. The same occurrence can
    match both regexes, so exclude it from unqualified citations by its hash
    span. A separate unqualified occurrence of the same hash still belongs
    to the bench tree (None when checking recovered provenance).
    """
    text = join_citation_lines(text)
    qualified = {m.span(2): (m.group(1).lower(), m.group(2).lower())
                 for m in TREE_REV_RE.finditer(text)}
    unqualified = {(bench_tree, m.group(1).lower())
                   for m in REV_RE.finditer(text) if m.span(1) not in qualified}
    return set(qualified.values()) | unqualified


def input_trees(text):
    """Trees explicitly identified as inputs, independently of any revision or mark."""
    trees = INPUT_SOURCE_RE.findall(text)
    for field in INPUT_FIELD_RE.finditer(text):
        trees.extend(TREE_NAME_RE.findall(field.group()))
    return {tree.lower() for tree in trees}


def check_record(path, bench_tree, pins, old=None):
    """Return (errors, discrepancies, old-revision citations) for one record.

    Every citation is compared with the pin for its tree. `old` maps trees
    to full former-pin revisions from a sound old-revision mark. Only a
    mismatch against that tree's pin whose cited SHA is a prefix of its
    marked former pin is reported as old-revision. All other mismatches and
    missing provenance fields still fail, including a missing citation for
    an explicit input tree.
    """
    text = path.read_text(errors="replace")
    errs, disc, olds = [], [], []
    citations = cited_revisions(text, bench_tree)
    old = old or {}
    if not citations:
        errs.append("no PDK revision (commit hash) cited")
    missing = input_trees(text) - {tree for tree, _ in citations}
    if missing:
        errs.append(f"no PDK revision cited for {', '.join(sorted(missing))}")
    for tree, rev in sorted(citations):
        pin = pins.get(tree)
        if pin and re.fullmatch(r"[0-9a-f]{40}", pin) and not pin.startswith(rev):
            cites = f"cites PDK revision {rev}, pin is {pin} ({tree})"
            if old.get(tree, "").startswith(rev):
                olds.append(cites)
            else:
                disc.append(cites)
    if not TOOL_RE.search(text):
        errs.append("no tool version cited (ngspice-NN / klt X.Y)")
    return errs, disc, olds


def mark_problems(rel, a, sim, pins):
    """Why the old-revision mark `a` for record `rel` marks nothing; [] when
    it is sound.

    Sound means each revision it names was once that tree's pin
    (``FORMER_PINS``) and is not today, and is a revision the record itself
    cites under that tree (an unqualified citation is the bench tree's). So a
    record cannot excuse an arbitrary off-pin revision by shipping its own
    mark, nor vouch for one it does not name or one that matches the pin.
    """
    bench_tree = tree_of(rel.split("/")[0])
    citations = cited_revisions((sim / rel).read_text(errors="replace"), bench_tree)
    errs = []
    for tree, rev in sorted(a["pdk"].items()):
        if rev not in FORMER_PINS.get(tree, ()):
            errs.append(f"{a['addendum']}: marks {tree} {rev} in {rel}, "
                        "which is not a former pin of that tree (FORMER_PINS)")
        if pins.get(tree) == rev:
            errs.append(f"{a['addendum']}: marks {tree} {rev} in {rel}, "
                        "which is that tree's pin (nothing off the pin to mark)")
        if not any(t == tree and rev.startswith(r) for t, r in citations):
            errs.append(f"{a['addendum']}: marks {tree} revision {rev}, which {rel} does not cite")
    return errs


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--sim", default="sim")
    ap.add_argument("--manifest", default="manifests/sg13g2-pll.json")
    ap.add_argument("--tier-report", default="manifests/sg13g2-pll.tier-report.json")
    ap.add_argument("--write-inventory", action="store_true",
                    help="regenerate <manifest dir>/inventories/item-9.json and exit")
    a = ap.parse_args(argv)
    sim = Path(a.sim)
    errs, notes = [], []

    pins, index, e = parse_readme(sim)
    if e:
        return fail(e)
    on_disk = benches(sim)
    errs += check_index(sim, index, set(on_disk))
    for tree in TREES:
        if tree not in pins:
            errs.append(f"{tree}: no PDK-PIN line in the Cold start section")
        elif pins[tree] == "UNKNOWN":
            errs.append(f"{tree}: PDK revision pin is UNKNOWN (no record establishes it)")
    inventory = Path(a.manifest).parent / "inventories" / "item-9.json"
    if a.write_inventory:
        if errs:
            return fail(errs)
        inventory.write_text(json.dumps(build_inventory(index, pins), indent=2) + "\n")
        print(f"wrote {inventory}")
        return 0
    assocs, marks, ae = load_associations(sim, on_disk)
    sound = {}
    for rel, mark in sorted(marks.items()):
        problems = mark_problems(rel, mark, sim, pins)
        if problems:
            errs += problems
        else:
            sound[rel] = mark
    defects, old_records = {}, 0
    for s in on_disk:
        for rec in sorted((sim / s / "records").glob("RECORD-*.md")):
            rel = rec.relative_to(sim).as_posix()
            mark = sound.get(rel)
            re_, disc, olds = check_record(rec, tree_of(s), pins, mark["pdk"] if mark else None)
            for d in disc:
                errs.append(f"DISCREPANCY {rel}: {d}")
            for o in olds:
                notes.append(f"old-revision {rel}: {o}; marked by {mark['addendum']}")
            old_records += bool(olds)
            if re_:
                defects[rel] = re_

    errs += ae
    for rel in assocs:
        if rel not in defects:
            errs.append(f"{assocs[rel]['addendum']}: {rel} has no provenance defect to resolve")
    state, unresolved = {}, set()
    for rel, d in sorted(defects.items()):
        if resolve(rel, defects, assocs, sim, pins, state, errs, notes):
            if rel not in WITHHELD_REPLACEMENTS:
                notes.append(f"resolved {rel} via {assocs[rel]['addendum']}")
        else:
            unresolved.add(rel)
            known = (f"unresolved grandfathered record (follow-up #{KNOWN_DEFECTS[rel]}): "
                     if rel in KNOWN_DEFECTS else "")
            errs.append(f"{rel}: {known}{'; '.join(d)}")
    for rel in KNOWN_DEFECTS:
        if rel not in defects:
            errs.append(f"KNOWN_DEFECTS lists {rel} but it passes (stale entry)")
    ev = json.loads(Path(a.manifest).read_text()).get("evidence", {})
    items = json.loads(Path(a.tier_report).read_text()).get("items", [])
    met = [i for i in items if i.get("id") == 9 and i.get("status") == "met"]
    cited = [k for k in ev if k == "9" or k.startswith("9.")]
    if met and unresolved:
        errs.append("tier report grades item 9 met while records still lack a PDK revision")
    if cited and (unresolved or any(v == "UNKNOWN" for v in pins.values())):
        errs.append(f"manifest cites item 9 evidence {cited} while the gate still has open defects")
    for rel, reason in WITHHELD_REPLACEMENTS.items():
        msg = f"withheld replacement for {rel} ({reason})"
        if cited or met:
            errs.append(f"item 9 must stay uncited and unmet: {msg}")
        else:
            notes.append(msg)
    if cited or inventory.is_file():
        errs += inventory_problems(inventory, index, pins)

    if errs:
        return fail(errs, notes)
    print(f"OK: {len(on_disk)} benches indexed; {len(KNOWN_DEFECTS)} grandfathered records, "
          f"{len(unresolved)} unresolved associations, {len(WITHHELD_REPLACEMENTS)} withheld "
          f"replacement; {old_records} on a marked old revision")
    for n in notes:
        print("  " + n)
    return 0


def fail(errs, notes=()):
    print("FAIL: item-9 testbench / PDK-pin coverage", file=sys.stderr)
    for e in errs:
        print("  - " + e, file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
