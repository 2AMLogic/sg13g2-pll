#!/usr/bin/env python3
"""Item 11 coverage gate: all five analog blocks' and the divider's `klt erc` supply reports.

manifests/sg13g2-pll.json cites ONE analog block's [erc, lvs] pair for T1 item
11's analog partition. One citation stands for five blocks, so this gate
inspects every block (pfd, cp, loop_filter, vco, lock_detector) and requires,
for each one:

  * erc.supply-spec.pll_<block>.json exists in the ERC record, is a direct
    `klt erc` envelope (not a wrapper, not an error envelope), and names
    pll_<block>.gds as its input (its record path, or the record_store.py
    object that holds its bytes -- the repo-scoped `{path, scope}` form klt
    0.8.0 writes for a deduplicated GDS, #646);
  * its provenance.input.content_hash equals sha256 of the adjacent
    pll_<block>.gds in the LVS record AND the input hash of that record's
    lvs.<block>.json (same-input ERC/LVS pair), and the five hashes are
    distinct (no block evidenced by another block's run);
  * its provenance.spec.content_hash equals sha256 of the committed spec
    layout/sg13cmos5l-pll/erc-supply-spec.pll_<block>.json, whose supply
    nets are exactly the block's DR-004 rails (each `expected_islands: 1`,
    or the native `islands: 1` on a strict build) and whose ties are
    exactly the ones expected below;
  * cp only (issues #195 and #683, DR-010): its PMOS OTA input pair ties its
    bulk to its own source, so pll_cp draws one NWell on `XBUF.PSRC` beside
    six on `VDD`. The one NWell layer then carries two bias classes with no
    marker layer to separate them, so the two NWell ties select their wells
    with literal boxes (`well_excludes_boxes` on the VDD tie, the same boxes
    as `well_requires_boxes` on the PSRC tie: complementary by construction,
    klayout-tools#2540). Such a "drawn_selected" tie must be in
    erc_coverage.checked AND in checked_by_well_assertion (the selection is
    the caller's word), and its non-supply net must be declared with one
    island and connectivity-checked. Any other block's spec may not use a
    well selector at all;
  * coverage: every declared supply's erc.net_connectivity and every tie's
    erc.missing_tie in erc_coverage.checked; nothing skipped or unknown; a
    drawn-NWell tie never presented as an assertion, a well_boxes substrate
    tie always listed in checked_by_well_assertion;
  * run form (provenance): the four MOS blocks were run with --deck
    sg13cmos5l at the pinned deck content hash (cp: at the pinned build
    in BLOCK_BUILD, the klt 0.8.0 release, for the deck hash it bundles),
    and the blocks that draw
    resistors (vco: rppd + rhigh, lock_detector: rhigh) report those bodies
    carved out in provenance.devices with non-zero area -- so a resistor body
    can never count as a wire bridging a split supply island; loop_filter
    (gate-less) was run with NO deck and no gate net (gates[].net, comma-
    joined merged names) contains a declared supply, i.e. the uncarved rppd
    "gate" cannot be what joins VSS's island;
  * loop_filter only: zero ties, an `unexpressible` ties_disclosure, the
    matching inapplicable record, and -- re-verified from the GDS itself --
    no Activ (1/*) and no NWell (31/*) drawn, i.e. no MOS body and no tap
    can exist;
  * the lvs.<block>.json wrapper is ok/returncode 0/status "match", compared
    top pll_<block> against <block>.reference.spice, and its
    net_correspondence pairs every declared supply to a reference-side net;
    the rails are ports of `.subckt <block>` in both that reference and
    design/sg13cmos5l/netlist/<block>.spice.

A block whose report is structurally sound but carries a finding (or a
non-"clean" erc_status) is a DEFECT, not a gate error. The committed tier
report's 11.analog row decides which branch applies:

  * met   -> every block must be clean and KNOWN_DEFECTS must be empty
             (the unconditional all-five-clean requirement);
  * unmet -> every defective block must be listed in KNOWN_DEFECTS with its
             follow-up issue (the documented unmet state), and no block in
             KNOWN_DEFECTS may be clean (stale entry).

Both partitions share one implementation of that contract: `report_defects`
reads every report's findings and status, and `check_defect_policy` holds each
11.<partition> row to the branch above, with KNOWN_DEFECTS scoped to that
partition's own blocks.

The manifest's 11.analog citation, when present, must point at one block's
ERC report in the ERC record plus that block's lvs.<block>.json with pointer
"/response", both pinned to that block's GDS hash.

Digital partition (the full-custom divider_chain, #519). `check_digital`
runs the same discipline on the one digital block, from its own ERC record:
both committed reads (`erc.supply-spec`, the #103 item-11 artifact whose spec
deliberately omits ties[], and `erc.welltie-check`, the probe that grades the
pfet row's NWell tap against VDD_DIV) must be direct envelopes naming the
divider GDS (its record path or its record_store.py object), hash-bound to it
and to the record's lvs.divider_chain.json input, run without --deck at the
pinned build, produced from the two committed specs at their committed hashes
(supplies exactly VDD_DIV/VSS, one island each; the tie drawn on 31/0 and
narrowed by tap_requires), covering both rails and the drawn tie (never as an
assertion) with nothing skipped or unknown, and carrying zero findings. The
11.digital citation must be that [erc, lvs] pair, both parts pinned to the
divider GDS hash, and the 11.digital tier row is held to the same
met/unmet/KNOWN_DEFECTS contract (keyed by `divider_chain`).

Stdlib only. Exit 0 = pass, 1 = fail.

Usage: check_erc_coverage.py [--manifest P] [--tier-report P] [--erc-record D]
                             [--digital-erc-record D] [--lvs-record D] [--specs D]
"""
import argparse
import json
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from _common import (  # noqa: E402
    check_hash_bound,
    envelope_input_hash,
    gds_citations,
    load,
    open_envelope,
    record_from_evidence,
    sha256_file,
)

DEFAULT_ERC_RECORD = "layout/sg13cmos5l-pll/reports/20261008-230856-cd95c87"
# The last verified divider ERC pair is also available when a citation is withheld.
DEFAULT_DIGITAL_ERC_RECORD = "layout/sg13cmos5l-pll/reports/20261230-184536-558d9e4a-erc"
DEFAULT_SPECS = "layout/sg13cmos5l-pll"
DEFAULT_NETLISTS = "design/sg13cmos5l/netlist"

# DR-004 rail table / design/sg13cmos5l/netlist/<block>.spice top-level ports.
# ties: name -> (kind, net); kind "drawn" = drawn NWell (31/0), "asserted" =
# well_layer null + well_boxes (native substrate, the weaker claim).
EXPECT = {
    "pfd": {"supplies": ("VDD", "VSS"),
            "ties": {"nwell_tap": ("drawn", "VDD"), "substrate_tap": ("asserted", "VSS")}},
    # cp (DR-010, #195 and #683): six VDD wells plus the PMOS input pair's
    # own source-tied well on XBUF.PSRC, selected by literal box (see docstring).
    "cp": {"supplies": ("VDD", "VSS"), "signals": ("XBUF.PSRC",),
           "ties": {"nwell_tap": ("drawn_selected", "VDD"),
                    "psrc_nwell_tap": ("drawn_selected", "XBUF.PSRC"),
                    "substrate_tap": ("asserted", "VSS")}},
    "loop_filter": {"supplies": ("VSS",), "ties": {}},
    "vco": {"supplies": ("VDD_VCO", "GND_VCO"),
            "ties": {"nwell_tap": ("drawn", "VDD_VCO"), "substrate_tap": ("asserted", "GND_VCO")}},
    "lock_detector": {"supplies": ("VDD", "VSS"),
                      "ties": {"nwell_tap": ("drawn", "VDD"), "substrate_tap": ("asserted", "VSS")}},
}
ANALOG_BLOCKS = tuple(EXPECT)
# Run form. MOS blocks: the curated deck, pinned to the content hash every
# committed report records (klt 0.6.0+ge6284fbe62e2's bundled sg13cmos5l).
MOS_DECK = {"name": "sg13cmos5l",
            "content_hash": "sha256:1912f17486e78de5259aab5d68533488ebbd239a05018f096217aa62ddee2909"}
# Per-block build pin, overriding MOS_DECK. cp's well ties need
# well_requires_boxes / well_excludes_boxes (klayout-tools#2540), which the
# grading build (e6284fbe62e2) predates -- and silently ignores as unknown
# keys. #195 ran cp at klayout-tools 1eb3e4bfd0f5 for that reason; since #683
# (the DR-010 Amendment 1 redraw) cp runs at the then-pinned klt 0.8.0
# release, which carries the box selectors and is the build behind the item-7
# klt pex envelopes and the divider's ERC reads. Pinned by version AND
# bundled-deck hash.
BLOCK_BUILD = {
    "cp": {"klt_version": "0.8.0",
           "deck": {"name": "sg13cmos5l",
                    "content_hash": "sha256:5a43b8eb0e1a4c228169cd33d820bf75ca5640812587f68c07f24f4aa2a1738f"}},
}
WELL_SELECTORS = ("well_requires", "well_excludes", "well_requires_boxes", "well_excludes_boxes")
# Blocks drawing resistor bodies on GatPoly: device -> must be carved out.
CARVED_DEVICES = {"vco": ("rppd", "rhigh"), "lock_detector": ("rhigh",)}
# Gate-less blocks run without --deck (klayout-tools#2896).
NO_DECK = ("loop_filter",)

# A gate-less passive block may disclose its ties instead of declaring them,
# but only when the GDS really draws none of these layers (Activ, NWell).
DISCLOSURE_ALLOWED = {"loop_filter": (1, 31)}

# Block -> follow-up issue for a recorded layout defect, for either partition
# (an analog block, or DIGITAL_BLOCK). A partition's entries must be empty
# while the tier report claims its item 11 row met.
KNOWN_DEFECTS = {}


def report_defects(doc, label):
    """Defects one structurally sound ERC report carries: a message list.

    The one reading of `erc_finding_count`, `erc_findings` and `erc_status`
    for every report of both partitions. A count other than 0 (a missing
    count included) or any listed finding is a finding defect; failing that,
    a status other than "clean" is one. Empty means clean. `label` names the
    report, so each message says which report it came from.
    """
    if doc.get("erc_finding_count") != 0 or doc.get("erc_findings"):
        rules = sorted({f.get("rule") for f in doc.get("erc_findings") or [] if isinstance(f, dict)})
        return [f"{label}: {doc.get('erc_finding_count')} ERC finding(s) {rules}"]
    if doc.get("erc_status") != "clean":
        return [f"{label}: erc_status {doc.get('erc_status')!r}"]
    return []


def check_defect_policy(partition, met, defects, blocks):
    """Errors where one 11.<partition> row and KNOWN_DEFECTS disagree.

    The one met/unmet policy for both partitions. `defects` maps each
    defective block of the partition to its reports' `report_defects`
    messages; `blocks` are the blocks the partition owns, which scope
    KNOWN_DEFECTS to it (another partition's entry is that row's business).

      * met   -> no defect, and no KNOWN_DEFECTS entry for the partition;
      * unmet -> every defective block has a KNOWN_DEFECTS follow-up, and
                 every entry for the partition names a defective block.
    """
    known = sorted(b for b in KNOWN_DEFECTS if b in blocks)
    errs = []
    if met:
        if defects:
            errs.append(f"tier report claims 11.{partition} met but the evidence is not clean: "
                        + "; ".join(m for d in defects.values() for m in d))
        if known:
            errs.append(f"tier report claims 11.{partition} met while KNOWN_DEFECTS lists {known}")
        return errs
    for b, d in defects.items():
        if b not in KNOWN_DEFECTS:
            errs.append(f"11.{partition}: undocumented defect in {b} "
                        f"(add a follow-up to KNOWN_DEFECTS): {'; '.join(d)}")
    for b in known:
        if b not in defects:
            errs.append(f"11.{partition}: KNOWN_DEFECTS lists {b} but its evidence is clean (stale entry)")
    return errs


def gds_layers(path):
    """Set of GDS layer numbers drawn anywhere in the stream (LAYER records).

    Raises ValueError on a malformed or truncated stream (bad record length,
    record running past EOF, or no ENDLIB), so a partial parse can never
    report a layer as absent.
    """
    layers = set()
    data = Path(path).read_bytes()
    i = 0
    while i + 4 <= len(data):
        size, rtype = struct.unpack(">HH", data[i:i + 4])
        if size < 4 or size % 2:
            raise ValueError(f"{path}: malformed GDS record length {size} at offset {i}")
        if i + size > len(data):
            raise ValueError(f"{path}: GDS record at offset {i} runs past end of file")
        if rtype == 0x0D02:  # LAYER, INTEGER_2
            if size != 6:
                raise ValueError(f"{path}: malformed LAYER record at offset {i}")
            layers.add(struct.unpack(">h", data[i + 4:i + 6])[0])
        if rtype == 0x0400:  # ENDLIB
            return layers
        i += size
    raise ValueError(f"{path}: no ENDLIB record (truncated GDS stream)")


def subckt_ports(path, name):
    """Port list of `.subckt <name> ...` in a SPICE file (None if absent)."""
    try:
        lines = Path(path).read_text().splitlines()
    except OSError:
        return None
    for line in lines:
        tok = line.split()
        if len(tok) >= 2 and tok[0].lower() == ".subckt" and tok[1].lower() == name.lower():
            return [t.upper() for t in tok[2:] if "=" not in t]
    return None


def check_lvs(lvs_record, block, supplies, netlists=DEFAULT_NETLISTS):
    """Errors for the block's LVS wrapper; returns (errs, input_hash)."""
    errs = []
    for src in (Path(netlists) / f"{block}.spice", lvs_record / f"{block}.reference.spice"):
        ports = subckt_ports(src, block)
        if ports is None:
            errs.append(f"{block}: no .subckt {block} in {src}")
        elif not set(s.upper() for s in supplies) <= set(ports):
            errs.append(f"{block}: rails {list(supplies)} are not all ports of .subckt {block} in {src}")
    resp, wrapper_errs = open_envelope(lvs_record / f"lvs.{block}.json", f"{block}/lvs",
                                       wrapped=True, noun="LVS report")
    errs += wrapper_errs
    if resp is None:
        return errs, None
    if resp.get("status") != "match":
        errs.append(f"{block}: lvs status {resp.get('status')!r}, expected 'match'")
    if resp.get("top") != f"pll_{block}" or resp.get("reference") != f"{block}.reference.spice":
        errs.append(f"{block}: lvs compared top {resp.get('top')!r} against {resp.get('reference')!r}, "
                    f"expected pll_{block} vs {block}.reference.spice")
    paired = {
        str(r.get("layout")).upper()
        for r in resp.get("net_correspondence") or []
        if isinstance(r, dict) and isinstance(r.get("layout"), str)
        and isinstance(r.get("reference"), str) and r.get("reference")
    }
    for s in supplies:
        if s.upper() not in paired:
            errs.append(f"{block}: lvs net_correspondence does not pair supply {s} to a reference net")
    h = envelope_input_hash(resp)
    if not h:
        errs.append(f"{block}: lvs response has no provenance.input.content_hash")
    return errs, h


def check_spec(spec_path, block, exp):
    spec, err = load(spec_path)
    if err:
        return [f"{block}: {err}"]
    errs = []
    nets = spec.get("nets") or []
    sup = [n for n in nets if n.get("kind") == "supply"]
    if sorted(n.get("name") for n in sup) != sorted(exp["supplies"]):
        errs.append(f"{block}: spec supplies {[n.get('name') for n in sup]} != DR-004 rails {list(exp['supplies'])}")
    def one_island(n):
        # `expected_islands` is this repo's annotation (ignored by builds that
        # ignore unknown keys); `islands` is the native, graded field (#2400).
        keys = [k for k in ("expected_islands", "islands") if k in n]
        return bool(keys) and all(n[k] == 1 for k in keys)
    for n in sup:
        if not one_island(n):
            errs.append(f"{block}: spec supply {n.get('name')} islands is "
                        f"{n.get('islands', n.get('expected_islands'))!r}, expected 1")
    for name in exp.get("signals", ()):
        n = next((n for n in nets if n.get("name") == name), None)
        if n is None or n.get("kind", "signal") != "signal" or not one_island(n):
            errs.append(f"{block}: spec must declare signal net {name} with exactly one island")
    ties = {t.get("name"): t for t in spec.get("ties") or []}
    if set(ties) != set(exp["ties"]):
        errs.append(f"{block}: spec ties {sorted(ties)} != expected {sorted(exp['ties'])}")
    for name, (kind, net) in exp["ties"].items():
        t = ties.get(name)
        if not t:
            continue
        if t.get("net") != net:
            errs.append(f"{block}: tie {name} net {t.get('net')!r}, expected {net!r}")
        if kind in ("drawn", "drawn_selected") and t.get("well_layer") != "31/0":
            errs.append(f"{block}: tie {name} must be on the drawn NWell 31/0")
        if kind in ("drawn", "asserted") and any(t.get(k) for k in WELL_SELECTORS):
            errs.append(f"{block}: tie {name} uses a well selector; only a declared drawn_selected tie may")
        if kind == "drawn_selected":
            if t.get("well_boxes") or t.get("well_requires") or t.get("well_excludes"):
                errs.append(f"{block}: tie {name} must select by literal box only (no well_boxes/marker selectors)")
            if bool(t.get("well_requires_boxes")) == bool(t.get("well_excludes_boxes")):
                errs.append(f"{block}: tie {name} must carry exactly one of well_requires_boxes/well_excludes_boxes")
        if kind == "asserted" and (t.get("well_layer") is not None or not t.get("well_boxes")):
            errs.append(f"{block}: tie {name} must be a well_layer null + well_boxes assertion")
        if not t.get("tap_requires"):
            errs.append(f"{block}: tie {name} has no tap_requires narrowing")
    sel = [ties[n] for n, (k, _) in exp["ties"].items() if k == "drawn_selected" and n in ties]
    if sel:
        def boxes(key):
            return sorted(tuple(b) for t in sel for b in (t.get(key) or []))
        req, exc = boxes("well_requires_boxes"), boxes("well_excludes_boxes")
        if not req or req != exc:
            errs.append(f"{block}: box-selected NWell ties are not complementary "
                        f"(requires {req} != excludes {exc}); some well would be graded twice or never")
    if not exp["ties"]:
        disc = spec.get("ties_disclosure") or {}
        if disc.get("kind") != "unexpressible" or not str(disc.get("reason", "")).strip():
            errs.append(f"{block}: zero ties without an 'unexpressible' ties_disclosure")
    elif spec.get("ties_disclosure"):
        errs.append(f"{block}: a block with expected ties must not carry a ties_disclosure")
    return errs


def check_run_form(doc, block, exp):
    """Errors if the report was not produced in the form its evidence relies on."""
    errs = []
    prov = doc.get("provenance") or {}
    deck = prov.get("deck")
    devices = prov.get("devices")
    if not isinstance(devices, list):
        return [f"{block}: provenance.devices missing (cannot verify the run form)"]
    if block in NO_DECK:
        if deck is not None:
            errs.append(f"{block}: gate-less block must be run without --deck, provenance.deck is {deck!r}")
        if devices:
            errs.append(f"{block}: expected no carved devices in the no-deck form, got {devices}")
        gates = doc.get("gates")
        if not isinstance(gates, list) or not gates:
            errs.append(f"{block}: no gates[] in report (cannot verify the uncarved 'gate' net)")
        else:
            sup = {s.upper() for s in exp["supplies"]}
            for g in gates:
                net = g.get("net") if isinstance(g, dict) else None
                if not isinstance(net, str):
                    errs.append(f"{block}: gate entry without a net name: {g!r}")
                    continue
                hit = sup & {n.strip().upper() for n in net.split(",")}
                if hit:
                    errs.append(f"{block}: gate net {net!r} contains declared supply {sorted(hit)} "
                                f"(the uncarved resistor body would join that supply's island)")
        return errs
    build = BLOCK_BUILD.get(block)
    want_deck = build["deck"] if build else MOS_DECK
    if build and prov.get("klt_version") != build["klt_version"]:
        errs.append(f"{block}: run with klt {prov.get('klt_version')!r}, pinned {build['klt_version']!r}")
    if not isinstance(deck, dict) or deck.get("name") != want_deck["name"]:
        errs.append(f"{block}: must be run with --deck {want_deck['name']}, provenance.deck is {deck!r}")
    elif deck.get("content_hash") != want_deck["content_hash"]:
        errs.append(f"{block}: deck content_hash {deck.get('content_hash')} != pinned {want_deck['content_hash']}")
    carved = {d.get("name"): d for d in devices if isinstance(d, dict)}
    for name in CARVED_DEVICES.get(block, ()):
        d = carved.get(name)
        area = d.get("body_area_um2") if d else None
        if not d or not isinstance(area, (int, float)) or area <= 0:
            errs.append(f"{block}: {name} resistor bodies not carved out (provenance.devices: {devices})")
        elif d.get("source") != "deck":
            errs.append(f"{block}: {name} carve-out source {d.get('source')!r}, expected 'deck'")
    return errs


def check_input_path(file_entry, gds, label):
    """Validate the exact repo-scoped citation or a legacy GDS name."""
    if isinstance(file_entry, str) and Path(file_entry).name == gds.name:
        # Older klt reports name the original record, which may predate this LVS pair.
        # check_hash_bound verifies the GDS bytes independently of that spelling.
        return []
    path = file_entry.get("path") if isinstance(file_entry, dict) else file_entry
    scope = file_entry.get("scope") if isinstance(file_entry, dict) else "repo"
    root = Path.cwd()
    gds = root / gds
    if scope == "repo" and isinstance(path, str) and gds.is_relative_to(root):
        if path in gds_citations(root, gds):
            return []
    return [f"{label}: ERC report input {file_entry!r} must name {gds.name} "
            "or its verified repo-scoped object-store target"]


def check_coverage(cov, label, nets, ties):
    """Check the `erc_coverage` contract of one ERC report: `(errors, known)`.

    One check for both partitions: the analog blocks and the divider's two
    reads build their ids from the same klt rule names, so klt's coverage is
    read here once. `nets` are the nets whose `erc.net_connectivity` must be
    in `checked`; `ties` maps each declared tie to its EXPECT kind (`drawn`,
    `asserted`, `drawn_selected`), and its `erc.missing_tie` must be in
    `checked` too. A `drawn` tie may sit in neither assertion list, an
    `asserted` tie must be listed in `checked_by_well_assertion`, and a
    `drawn_selected` tie there and only there; `skipped` and `unknown` must
    be empty. `known` is False when there is no coverage to read (missing,
    not `known`, or `nothing_checked`): its one error says so, and the caller
    decides how much of that report can still be graded.
    """
    if not isinstance(cov, dict) or cov.get("known") is not True or cov.get("nothing_checked"):
        return [f"{label}: erc_coverage missing, unknown or nothing_checked"], False
    errs = []
    checked = set(cov.get("checked") or [])
    for wid in [f'erc.net_connectivity:["{s}"]' for s in nets] + [f'erc.missing_tie:["{t}"]' for t in ties]:
        if wid not in checked:
            errs.append(f"{label}: {wid} not in erc_coverage.checked")
    well_asserted = set(cov.get("checked_by_well_assertion") or [])
    tap_asserted = set(cov.get("checked_by_assertion") or [])
    for name, kind in ties.items():
        wid = f'erc.missing_tie:["{name}"]'
        if kind == "drawn" and (wid in well_asserted or wid in tap_asserted):
            errs.append(f"{label}: drawn-well tie {name} reported as an assertion")
        if kind == "asserted" and wid not in well_asserted:
            errs.append(f"{label}: substrate tie {name} not listed in checked_by_well_assertion")
        if kind == "drawn_selected" and (wid not in well_asserted or wid in tap_asserted):
            errs.append(f"{label}: box-selected well tie {name} must be listed in checked_by_well_assertion "
                        "(and only there)")
    for key in ("skipped", "unknown"):
        if cov.get(key):
            errs.append(f"{label}: erc_coverage.{key} is not empty: {cov.get(key)}")
    return errs, True


def check_erc(erc_record, lvs_record, specs_dir, block):
    """Return (errors, defects, input_hash) for one block."""
    exp = EXPECT[block]
    rep = erc_record / f"erc.supply-spec.pll_{block}.json"
    doc, errs = open_envelope(rep, block, wrapped=False, noun="ERC report")
    if doc is None:
        return errs, [], None
    gds = lvs_record / f"pll_{block}.gds"
    errs += check_input_path(doc.get("file"), gds, block)
    h = envelope_input_hash(doc)
    errs += check_hash_bound(doc, gds, block, "ERC input hash {h} != sha256 of {gds}")
    errs += check_run_form(doc, block, exp)
    lvs_errs, lvs_h = check_lvs(lvs_record, block, exp["supplies"])
    errs += lvs_errs
    if lvs_h and h != lvs_h:
        errs.append(f"{block}: ERC input {h} != LVS input {lvs_h} (not a same-input pair)")

    spec_path = Path(specs_dir) / f"erc-supply-spec.pll_{block}.json"
    if Path(str(doc.get("spec", ""))).name != spec_path.name:
        errs.append(f"{block}: ERC report spec is {doc.get('spec')!r}, expected {spec_path.name}")
    if not spec_path.is_file():
        errs.append(f"{block}: missing spec {spec_path}")
    else:
        if ((doc.get("provenance") or {}).get("spec") or {}).get("content_hash") != sha256_file(spec_path):
            errs.append(f"{block}: ERC spec hash != sha256 of committed {spec_path}")
        errs += check_spec(spec_path, block, exp)

    cov = doc.get("erc_coverage")
    cov_errs, known = check_coverage(cov, block, exp["supplies"] + exp.get("signals", ()),
                                     {name: kind for name, (kind, _net) in exp["ties"].items()})
    errs += cov_errs
    if not known:
        return errs, [], h
    inapp = cov.get("inapplicable") or []
    if exp["ties"]:
        if inapp:
            errs.append(f"{block}: unexpected erc_coverage.inapplicable {inapp}")
    else:
        want = [{"id": "erc.missing_tie:[]", "reason": "ties_disclosed_unexpressible"}]
        if [{"id": r.get("id"), "reason": r.get("reason")} for r in inapp] != want:
            errs.append(f"{block}: inapplicable {inapp} is not the disclosed-unexpressible record")
        absent = DISCLOSURE_ALLOWED.get(block)
        if absent is None:
            errs.append(f"{block}: no geometric justification for a tie disclosure")
        elif gds.is_file():
            try:
                drawn = gds_layers(gds) & set(absent)
            except (OSError, ValueError) as e:
                errs.append(f"{block}: tie disclosure unverifiable, cannot read GDS layers: {e}")
            else:
                if drawn:
                    errs.append(f"{block}: tie disclosure unjustified, GDS draws layer(s) {sorted(drawn)}")

    return errs, report_defects(doc, block), h


# --- Digital partition: the full-custom divider_chain (issue #519) ---------
DIGITAL_BLOCK = "divider_chain"
# The DR-004 rails of design/sg13cmos5l/netlist/divider_chain.spice's top ports.
DIGITAL_SUPPLIES = ("VDD_DIV", "VSS")
# The divider's two ERC reads each share one committed spec (there is one
# digital block, so no per-block spec file): the #103 item-11 artifact
# deliberately omits ties[] (the klayout-tools#2169 ruling), so
# erc.missing_tie is disclosed not-computed there; the well-tie probe grades
# the pfet row's NWell tap against VDD_DIV, the physically checked half of
# the tie evidence. Both reads are required, on the same input as the LVS.
DIGITAL_READS = (("erc.supply-spec", "erc-supply-spec.json", ()),
                 ("erc.welltie-check", "erc-welltie-check-spec.json", ("pfet_row_nwell_tap",)))
DIGITAL_TIE_NET = {"pfet_row_nwell_tap": "VDD_DIV"}
DIGITAL_BUILD = "0.8.0"
NO_TIES_RECORD = [{"id": "erc.missing_tie:[]", "reason": "no_ties_declared"}]


def check_digital(erc_record, lvs_record, specs_dir):
    """Return (errors, defects, input_hash) for the divider's ERC/LVS pair.

    The digital counterpart of the five-block loop in main(): both ERC reads
    are direct envelopes naming the divider GDS (its record path or the
    record_store.py object that holds its bytes, the spelling klt 0.8.0
    records for a deduplicated record, #646), hash-bound to it and to each
    other, run without --deck at the pinned build, produced from the two
    committed specs at their committed hashes, covering both rails and --
    in the probe -- the pfet-row NWell tie as drawn (never as an assertion),
    with nothing skipped, unknown or found. The LVS half is the same
    same-input check the analog blocks get: the record's lvs.divider_chain
    wrapper matches pll_divider_chain against divider_chain.reference.spice
    and pairs both rails to reference-side nets.
    """
    b = DIGITAL_BLOCK
    gds = lvs_record / f"pll_{b}.gds"
    lvs_errs, lvs_h = check_lvs(lvs_record, b, DIGITAL_SUPPLIES)
    errs, defects, h = list(lvs_errs), [], None
    for stem, spec_name, ties in DIGITAL_READS:
        rep = erc_record / f"{stem}.pll_{b}.json"
        doc, e = open_envelope(rep, b, wrapped=False, noun="ERC report")
        if doc is None:
            errs += e
            continue
        label = f"{b}/{stem}"
        errs += check_input_path(doc.get("file"), gds, label)
        h_i = envelope_input_hash(doc)
        errs += check_hash_bound(doc, gds, label, "ERC input hash {h} != sha256 of {gds}")
        if h_i and lvs_h and h_i != lvs_h:
            errs.append(f"{label}: ERC input {h_i} != LVS input {lvs_h} (not a same-input pair)")
        h = h_i or h
        prov = doc.get("provenance") or {}
        if prov.get("klt_version") != DIGITAL_BUILD:
            errs.append(f"{label}: run with klt {prov.get('klt_version')!r}, pinned {DIGITAL_BUILD!r}")
        if prov.get("deck") is not None or prov.get("devices") != []:
            errs.append(f"{label}: the divider's ERC run form is no --deck and no carved devices; "
                        f"provenance carries deck {prov.get('deck')!r}, devices {prov.get('devices')!r}")
        if not isinstance(doc.get("gates"), list) or not doc["gates"]:
            errs.append(f"{label}: no gates[] in report")
        spec_path = Path(specs_dir) / spec_name
        if doc.get("spec") != spec_path.name and Path(str(doc.get("spec", ""))).name != spec_path.name:
            errs.append(f"{label}: ERC report spec is {doc.get('spec')!r}, expected {spec_path.name}")
        if not spec_path.is_file():
            errs.append(f"{label}: missing spec {spec_path}")
        else:
            if (prov.get("spec") or {}).get("content_hash") != sha256_file(spec_path):
                errs.append(f"{label}: ERC spec hash != sha256 of committed {spec_path}")
            spec, err = load(spec_path)
            if err:
                errs.append(f"{label}: {err}")
            else:
                sup = [n for n in spec.get("nets") or [] if n.get("kind") == "supply"]
                if sorted(n.get("name") for n in sup) != sorted(DIGITAL_SUPPLIES):
                    errs.append(f"{label}: spec supplies {[n.get('name') for n in sup]} != {list(DIGITAL_SUPPLIES)}")
                # The #103 spec predates the analog specs' `expected_islands`
                # annotation; its one-island contract is read from the report's
                # own nets[] below rather than from a field it never carried.
                sties = {t.get("name"): t for t in spec.get("ties") or []}
                if sorted(sties) != sorted(ties):
                    errs.append(f"{label}: spec ties {sorted(sties)} != expected {sorted(ties)}")
                for tname in ties:
                    t = sties.get(tname) or {}
                    if t.get("net") != DIGITAL_TIE_NET[tname]:
                        errs.append(f"{label}: tie {tname} net {t.get('net')!r}, expected {DIGITAL_TIE_NET[tname]!r}")
                    if t.get("well_layer") != "31/0":
                        errs.append(f"{label}: tie {tname} must be on the drawn NWell 31/0")
                    if any(t.get(k) for k in WELL_SELECTORS):
                        errs.append(f"{label}: tie {tname} uses a well selector; the divider's tie is drawn")
                    if not t.get("tap_requires"):
                        errs.append(f"{label}: tie {tname} has no tap_requires narrowing")
        nets = {n.get("name"): n for n in doc.get("nets") or [] if isinstance(n, dict)}
        for s in DIGITAL_SUPPLIES:
            n = nets.get(s) or {}
            if n.get("matched_islands") != 1 or n.get("expected_islands") != 1:
                errs.append(f"{label}: supply {s} islands matched/expected "
                            f"{n.get('matched_islands')!r}/{n.get('expected_islands')!r}, expected 1/1")
        cov = doc.get("erc_coverage")
        cov_errs, known = check_coverage(cov, label, DIGITAL_SUPPLIES, {t: "drawn" for t in ties})
        errs += cov_errs
        if not known:
            continue
        inapp = [{"id": r.get("id"), "reason": r.get("reason")} for r in cov.get("inapplicable") or []]
        if ties and inapp:
            errs.append(f"{label}: unexpected erc_coverage.inapplicable {inapp}")
        if not ties and inapp != NO_TIES_RECORD:
            errs.append(f"{label}: inapplicable {inapp} is not the #103 no-ties-declared record")
        defects += report_defects(doc, label)
    return errs, defects, h


def digital_11_row(tier_report):
    for it in tier_report.get("items", []):
        if it.get("id") == 11 and it.get("partition") == "digital":
            return it
    return None


# The erc half of a citable digital pair is the well-tie probe: the grader
# renders `supply_spec_incomplete` for a spec with no ties[] (the #103
# artifact's recorded state), so the read that carries the checked tie is the
# one that can grade met. The supply-spec read is gated above regardless.
DIGITAL_CITED_READ = "erc.welltie-check"


def check_digital_manifest(ev, erc_record, lvs_record, h):
    """The 11.digital [erc, lvs] pair cites the reads checked above."""
    cite = ev.get("11.digital")
    if cite is None:
        return []
    if not isinstance(cite, list) or len(cite) != 2:
        return ["manifest: 11.digital must be an [erc, lvs] list"]
    erc_c, lvs_c = cite
    errs = []
    if erc_c.get("file") != (erc_record / f"{DIGITAL_CITED_READ}.pll_{DIGITAL_BLOCK}.json").as_posix():
        errs.append(f"manifest: 11.digital erc part {erc_c.get('file')!r} is not the "
                    f"{DIGITAL_CITED_READ} report in {erc_record}")
    if lvs_c.get("file") != (lvs_record / f"lvs.{DIGITAL_BLOCK}.json").as_posix() or lvs_c.get("pointer") != "/response":
        errs.append(f"manifest: 11.digital lvs part must be {lvs_record}/lvs.{DIGITAL_BLOCK}.json with pointer /response")
    for c in (erc_c, lvs_c):
        if h is None or c.get("content_hash") != h:
            errs.append(f"manifest: 11.digital part {c.get('file')} pinned to {c.get('content_hash')}, "
                        f"divider GDS is {h}")
    return errs


def check_manifest(ev, erc_record, lvs_record, hashes):
    cite = ev.get("11.analog")
    if cite is None:
        return [], None
    if not isinstance(cite, list) or len(cite) != 2:
        return ["manifest: 11.analog must be an [erc, lvs] list"], None
    erc_c, lvs_c = cite
    block = next((b for b in ANALOG_BLOCKS
                  if erc_c.get("file") == (erc_record / f"erc.supply-spec.pll_{b}.json").as_posix()), None)
    if block is None:
        return [f"manifest: 11.analog erc part {erc_c.get('file')!r} is not a report in {erc_record}"], None
    errs = []
    if lvs_c.get("file") != (lvs_record / f"lvs.{block}.json").as_posix() or lvs_c.get("pointer") != "/response":
        errs.append(f"manifest: 11.analog lvs part must be {lvs_record}/lvs.{block}.json with pointer /response")
    for c in (erc_c, lvs_c):
        if hashes.get(block) is None or c.get("content_hash") != hashes.get(block):
            errs.append(f"manifest: 11.analog part {c.get('file')} pinned to {c.get('content_hash')}, block GDS is {hashes.get(block)}")
    return errs, block


def analog_11_row(tier_report):
    for it in tier_report.get("items", []):
        if it.get("id") == 11 and it.get("partition") == "analog":
            return it
    return None


def erc_record_for(cite, default):
    """ERC record dir a partition's `[erc, lvs]` citation names, else `default`."""
    if isinstance(cite, list) and cite and isinstance(cite[0], dict) and "file" in cite[0]:
        return Path(cite[0]["file"]).parent
    return Path(default)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--manifest", default="manifests/sg13g2-pll.json")
    ap.add_argument("--tier-report", default="manifests/sg13g2-pll.tier-report.json")
    ap.add_argument("--erc-record", help="analog ERC record dir (default: the one 11.analog cites)")
    ap.add_argument("--digital-erc-record",
                    help="divider ERC record dir (default: the one 11.digital cites)")
    ap.add_argument("--lvs-record", help="LVS/GDS record dir (default: the one 4.analog cites)")
    ap.add_argument("--specs", default=DEFAULT_SPECS)
    a = ap.parse_args(argv)
    ev = json.loads(Path(a.manifest).read_text()).get("evidence", {})
    lvs_record = Path(a.lvs_record) if a.lvs_record else record_from_evidence(ev)
    cite = ev.get("11.analog")
    erc_record = Path(a.erc_record) if a.erc_record else erc_record_for(cite, DEFAULT_ERC_RECORD)

    errs, defects, hashes = [], {}, {}
    for b in ANALOG_BLOCKS:
        e, d, h = check_erc(erc_record, lvs_record, a.specs, b)
        errs += e
        if d:
            defects[b] = d
        hashes[b] = h
    seen = [h for h in hashes.values() if h]
    if len(set(seen)) != len(seen):
        errs.append("two blocks' ERC reports share one input hash (duplicate block identity)")

    m_errs, cited = check_manifest(ev, erc_record, lvs_record, hashes)
    errs += m_errs

    # The digital partition (the divider) keeps its ERC reads in its own
    # record and has its own pair and row; the same three-way logic applies.
    d_cite = ev.get("11.digital")
    d_erc_record = Path(a.digital_erc_record) if a.digital_erc_record else erc_record_for(d_cite, DEFAULT_DIGITAL_ERC_RECORD)
    d_errs, d, d_h = check_digital(d_erc_record, lvs_record, a.specs)
    errs += d_errs
    d_defects = {DIGITAL_BLOCK: d} if d else {}
    if d_h and d_h in seen:
        errs.append("divider_chain ERC input hash equals an analog block's (duplicate block identity)")
    errs += check_digital_manifest(ev, d_erc_record, lvs_record, d_h)

    tier, err = load(a.tier_report)
    if not tier:
        errs.append(f"tier report: {err or 'missing'}")

    # Each committed row decides which branch of check_defect_policy applies
    # to its partition; the citation checks around it stay the partition's own.
    row = analog_11_row(tier) if tier else None
    if row is None:
        if tier:
            errs.append("tier report: no 11.analog row")
    else:
        met = row.get("status") == "met"
        if met and cited is None:
            errs.append("tier report claims 11.analog met but the manifest cites no 11.analog pair")
        errs += check_defect_policy("analog", met, defects, ANALOG_BLOCKS)
        if met:
            pd = (row.get("citation") or {}).get("power_delivery") or {}
            if cited and sorted(pd.get("supply_nets") or []) != sorted(EXPECT[cited]["supplies"]):
                errs.append(f"tier report 11.analog supply_nets {pd.get('supply_nets')} != {cited} rails")
        elif cited in defects:
            errs.append(f"manifest cites defective block {cited} for 11.analog")

    d_row = digital_11_row(tier) if tier else None
    if d_row is None:
        if tier:
            errs.append("tier report: no 11.digital row")
    else:
        met = d_row.get("status") == "met"
        if met and not isinstance(d_cite, list):
            errs.append("tier report claims 11.digital met but the manifest cites no 11.digital pair")
        errs += check_defect_policy("digital", met, d_defects, (DIGITAL_BLOCK,))

    if errs:
        print(f"FAIL: item-11 ERC coverage (analog {erc_record}, digital {d_erc_record}; vs {lvs_record})", file=sys.stderr)
        for e in errs:
            print("  " + e, file=sys.stderr)
        return 1
    state = (analog_11_row(tier) or {}).get("status")
    d_state = (digital_11_row(tier) or {}).get("status")
    print(f"OK: {erc_record}: {len(ANALOG_BLOCKS)} analog ERC supply reports, same-input LVS pairs; "
          f"11.analog {state}, cited block {cited}, defects {sorted(defects) or 'none'}; "
          f"{d_erc_record}: {DIGITAL_BLOCK} supply + well-tie ERC reports, same-input LVS pair; "
          f"11.digital {d_state}, defects {'yes' if d_defects else 'none'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
