#!/usr/bin/env python3
"""PEX sibling evidence gate: the six nominal `klt pex` envelopes + their schematic legs.

manifests/sg13g2-pll.json cites the vco PEX envelope for analog T1 item 7.
The divider_chain citation is withheld pending #735. The fresh grade does not
check every sibling envelope, so this gate inspects all six blocks and
requires, per block:

  * reports/pex.<block>.json exists and is a direct `klt pex` envelope with
    status "pass", no pin_count/flat_dut/model mismatch, nothing failed or
    errored, comparison coverage known / nothing skipped / unknown, one corner,
    extraction deck sg13cmos5l;
  * body_bias.status "biased", unbiased_device_count 0, no unbiased nets;
  * block identity: layout.path is pll_<block>.gds in the authoritative layout
    record (the block's layout_record in leg-provenance.json for a single-block
    refresh, otherwise the directory of the manifest's 4.analog citation), or the exact
    object-store target that GDS's record_store.py symlink resolves to
    (`<reports>/objects/<sha256 of the GDS>`, the path klt records for a
    deduplicated record, #646), and provenance.input.content_hash equals sha256
    of that GDS (a stale or foreign-block report fails; the six input hashes
    are distinct);
  * a block-specific layout record must also have clean DRC and matching LVS
    reports with zero violations and errors, respectively, and both must
    bind to the same GDS as PEX;
  * reference_netlist and every testbench schematic_netlist is the committed
    leg dut/pll_<block>.schematic.sp, whose sha256 matches the hashes in the
    envelope and leg-provenance.json, and whose requests exist;
  * cp's two benches carry the DR-010 dump-buffer tracking observation
    (#683): VDUMP, VOUT and VDUMP - VOUT beside the output current. Each
    bench records the SHA-256 of its committed request and of the committed
    bench netlist that request names (#693), and exactly one `pass` delta row
    per required measurement at the nominal corner, with finite values on
    both legs;
  * leg freshness: design export sha256 matches leg-provenance.json AND the
    leg is re-flattened into a temp dir with flatten-schematic.py and compared
    byte for byte. A changed design export therefore marks the evidence stale;
    the fix is to re-flatten, re-run run-klt-pex.sh and re-verify -- editing
    hashes alone cannot pass because the regeneration compare is independent.
  * the manifest's item 7 citations (when present) point at gated reports and
    pin their GDS hashes. The analog row requires one of the five analog
    reports and the digital row requires the divider report. Each row uses
    its partition-specific citation first, then falls back to item 7.

The only top-level JSON files allowed in reports/ are those six
pex.<block>.json names; subdirectories (archives) are not scanned.

lock_detector joined the gated blocks (#157): its envelope was produced against
the same authoritative record as the other five (issue #152 withheld it because
its committed PEX snapshot predated the #136 substrate-split re-route).

STALE_PENDING names a block whose design export has deliberately moved ahead
of its layout/PEX evidence, with the open follow-up that refreshes it (the
same documented-unmet pattern as check_erc_coverage.py's KNOWN_DEFECTS). For
such a block every report check and the leg-integrity check (committed leg ==
the leg the PEX run used) still apply; the export and a fresh re-flatten must
genuinely DIFFER from the provenance (the staleness is real), and once the
follow-up refreshes the leg the gate fails until the entry is removed. The
manifest's item 7 citations may not name a STALE_PENDING block. While the
digital block (divider_chain) is stale, both 7.digital and the unqualified
item 7 fallback must be absent, since either can supply the grader's digital
evidence.

SCOPE: this proves nominal evidence integrity (the envelopes are real, pass,
body-biased, bound to the right GDS and fresh legs). It is NOT a PVT or spec
pass: the requests declare no limits and run one corner.

Stdlib only. Exit 0 = pass, 1 = fail.
Usage: check_pex_coverage.py [--root DIR] [--manifest P]
"""
import argparse
import math
import posixpath
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from _common import (  # noqa: E402
    STALE_PENDING,
    check_hash_bound,
    envelope_input_hash,
    gds_citations,
    load,
    open_envelope,
    record_from_evidence,
    sha256_file,
)
from check_drc_coverage import check_block as check_drc_block  # noqa: E402
from check_lvs_coverage import check_block as check_lvs_block  # noqa: E402

SIGNOFF = "sim/sg13cmos5l-klt-pex-signoff"
BLOCKS = ("pfd", "cp", "loop_filter", "vco", "divider_chain", "lock_detector")
REQUESTS = {"pfd": ["pfd"], "cp": ["cp_up", "cp_dn"], "loop_filter": ["loop_filter"],
            "vco": ["vco"], "divider_chain": ["divider_chain"],
            "lock_detector": ["lock_detector"]}
# cp's two benches observe the DR-010 dump buffer's tracking (#683, the
# observation #672's PVT campaign builds on): beside the output current, the
# dump node VDUMP, the held VOUT and their offset VDUMP - VOUT, each read on
# both legs. VDUMP is an internal node of the 9-pin DUT on both legs, probed
# hierarchically (v(xdut.vdump)), so the DUT pin contract is unchanged. One
# nominal point per bench: these are measured facts, not graded ones.
CP_TRACKING = {"cp_up": ("icp_up_a", "vdump_up_v", "vout_up_v", "vtrack_up_v"),
               "cp_dn": ("icp_dn_a", "vdump_dn_v", "vout_dn_v", "vtrack_dn_v")}
CP_NOMINAL_CORNER = "mos_tt/novdd/27C"


def check_leg(root, block, prov):
    errs = []
    ent = (prov.get("blocks") or {}).get(block)
    if not isinstance(ent, dict):
        return [f"{block}: no entry in leg-provenance.json"]
    leg = root / f"{SIGNOFF}/dut/pll_{block}.schematic.sp"
    src = root / f"design/sg13cmos5l/netlist/{block}.spice"
    if ent.get("leg") != f"{SIGNOFF}/dut/pll_{block}.schematic.sp" or ent.get("source") != f"design/sg13cmos5l/netlist/{block}.spice":
        errs.append(f"{block}: leg-provenance paths do not name the expected leg/source")
    if not leg.is_file() or not src.is_file():
        return errs + [f"{block}: missing leg {leg} or design export {src}"]
    if sha256_file(leg) != ent.get("leg_sha256"):
        errs.append(f"{block}: schematic leg sha256 {sha256_file(leg)} != leg-provenance {ent.get('leg_sha256')} "
                    "(leg altered after its PEX run; regenerate and re-run klt pex)")
    pending = STALE_PENDING.get(block)
    src_fresh = sha256_file(src) == ent.get("source_sha256")
    if pending is None and not src_fresh:
        errs.append(f"{block}: design export {src.name} sha256 {sha256_file(src)} != leg-provenance "
                    f"{ent.get('source_sha256')} (source changed since the leg was flattened; PEX evidence is stale)")
    flat = root / SIGNOFF / "flatten-schematic.py"
    if sha256_file(flat) != prov.get("flattener_sha256"):
        errs.append(f"{block}: flatten-schematic.py changed since leg-provenance was written")
    # Regenerate into a temp dir and compare bytes (run from the signoff dir so the
    # recorded relative source path in the header matches).
    r = subprocess.run([sys.executable, "-I", str(flat), f"../../design/sg13cmos5l/netlist/{block}.spice",
                        str(ent.get("top")), str(ent.get("new_name")), str(ent.get("pins"))],
                       cwd=root / SIGNOFF, capture_output=True, text=True)
    if r.returncode != 0:
        errs.append(f"{block}: re-flatten failed: {r.stderr.strip()[-200:]}")
    else:
        with tempfile.TemporaryDirectory() as t:
            out = Path(t) / "regen.sp"
            out.write_text(r.stdout)
            leg_fresh = out.read_bytes() == leg.read_bytes()
            if pending is None and not leg_fresh:
                errs.append(f"{block}: committed schematic leg differs from a fresh re-flatten of {src.name} "
                            "(stale or edited leg; re-flatten, re-run run-klt-pex.sh, re-verify)")
            if pending is not None and (src_fresh or leg_fresh):
                errs.append(f"{block}: listed in STALE_PENDING ({pending}) but its export/leg is fresh; "
                            "remove the entry (stale entry)")
    pins = str(ent.get("pins"))
    run = (root / SIGNOFF / "run-klt-pex.sh")
    if run.is_file() and f"pins={pins} " not in run.read_text() and f"pins={pins};" not in run.read_text():
        errs.append(f"{block}: pins {pins} not found in run-klt-pex.sh")
    return errs


def pex_record(full_record, block, prov):
    """Select the published record independently of the PEX envelope or item-7 citation."""
    entry = (prov.get("blocks") or {}).get(block)
    if not isinstance(entry, dict):
        raise ValueError(f"{block}: no entry in leg-provenance.json")
    if "layout_record" not in entry:
        return full_record
    record_id = entry["layout_record"]
    if (not isinstance(record_id, str) or Path(record_id).name != record_id
            or not record_id.endswith(f"-{block}")):
        raise ValueError(f"{block}: invalid block-specific layout_record {record_id!r}")
    return full_record.parent / record_id


def check_report(root, record, block):
    """Return (errors, input_hash)."""
    rep = root / f"{SIGNOFF}/reports/pex.{block}.json"
    d, errs = open_envelope(rep, block, wrapped=False, noun="PEX report")
    if d is None:
        return errs, None
    if d.get("status") != "pass":
        errs.append(f"{block}: status {d.get('status')!r}, expected 'pass'")
    if d.get("failed") != 0 or d.get("errored") != 0 or not isinstance(d.get("passed"), int) or d["passed"] < 1:
        errs.append(f"{block}: passed/failed/errored = {d.get('passed')}/{d.get('failed')}/{d.get('errored')}")
    for k in ("pin_count_mismatch", "flat_dut_mismatch"):
        if d.get(k) is not None:
            errs.append(f"{block}: {k} is {d.get(k)!r}")
    # model_mismatch: a *different device family* on one side invalidates the
    # comparison and still fails. The one accepted shape is klt pex's own
    # benign `count_only` with both family lists empty (docs/cli/pex.md:
    # finger/multiplier decomposition -- lock_detector's XDW.XC1 is drawn as
    # two cap_cmomi cells in the layout while the schematic carries one m=2
    # instance; klt lvs reconciles the same split) -- the multiset is the same
    # silicon, so the delta rows stay a parasitic comparison.
    mm = d.get("model_mismatch")
    if mm is not None and not (isinstance(mm, dict) and mm.get("kind") == "count_only"
                               and not mm.get("reference_only") and not mm.get("extracted_only")):
        errs.append(f"{block}: model_mismatch {mm!r}")
    bb = d.get("body_bias") or {}
    if bb.get("status") != "biased" or bb.get("unbiased_device_count") != 0 \
            or bb.get("unbiased_nets") or bb.get("unbiased_pmos_body_nets"):
        errs.append(f"{block}: body_bias not clean: {bb}")
    if d.get("corner_count") != 1:
        errs.append(f"{block}: corner_count {d.get('corner_count')!r}, nominal-only evidence expects 1")
    if (d.get("extraction") or {}).get("deck") != "sg13cmos5l":
        errs.append(f"{block}: extraction deck {(d.get('extraction') or {}).get('deck')!r}")
    cov = d.get("coverage") or {}
    if cov.get("known") is not True or cov.get("nothing_checked") or cov.get("skipped") or cov.get("unknown") \
            or not cov.get("checked"):
        errs.append(f"{block}: comparison coverage not clean (known/nothing_checked/skipped/unknown)")
    gds = record / f"pll_{block}.gds"
    paths = gds_citations(root, gds)
    if (d.get("layout") or {}).get("path") not in paths:
        errs.append(f"{block}: layout.path {(d.get('layout') or {}).get('path')!r}, "
                    f"expected one of {sorted(paths)}")
    h = envelope_input_hash(d)
    errs += check_hash_bound(d, gds, block,
                             "provenance input hash {h} != sha256 of {name} {sha} "
                             "(report is stale or for another layout; re-run run-klt-pex.sh)")
    if block == "divider_chain":
        raw = root / SIGNOFF / "reports/refresh735/pll_divider_chain.pex.spice"
        extracted = (d.get("extraction") or {}).get("netlist_sha256")
        if not raw.is_file() or sha256_file(raw) != f"sha256:{extracted}":
            errs.append(f"{block}: committed extracted DUT differs from extraction.netlist_sha256")
    legp = f"{SIGNOFF}/dut/pll_{block}.schematic.sp"
    leg = root / legp
    leg_hash = sha256_file(leg) if leg.is_file() else None
    if (d.get("reference_netlist") or {}).get("path") != legp:
        errs.append(f"{block}: reference_netlist {(d.get('reference_netlist') or {}).get('path')!r}, expected {legp}")
    if leg_hash is not None and d.get("reference_netlist_sha256") != leg_hash:
        errs.append(f"{block}: reference_netlist_sha256 {d.get('reference_netlist_sha256')!r} "
                    f"!= committed schematic leg {leg_hash}")
    tbs = d.get("testbenches") or []
    want = [f"{SIGNOFF}/requests/{r}.request.json" for r in REQUESTS[block]]
    request_paths = [(t.get("request") or {}).get("path") for t in tbs]
    if request_paths != want:
        errs.append(f"{block}: testbench requests {request_paths} != {want}")
    for t, request_path in zip(tbs, request_paths):
        if (t.get("schematic_netlist") or {}).get("path") != legp:
            errs.append(f"{block}: testbench schematic_netlist is not {legp}")
        if leg_hash is not None and t.get("schematic_netlist_sha256") != leg_hash:
            errs.append(f"{block}: testbench schematic_netlist_sha256 {t.get('schematic_netlist_sha256')!r} "
                        f"!= committed schematic leg {leg_hash}")
        if block == "cp" and request_path in want:
            request = root / request_path
            if request.is_file():
                expected_hash = sha256_file(request)
                if t.get("request_sha256") != expected_hash:
                    errs.append(f"cp: {request.name} request_sha256 {t.get('request_sha256')!r} "
                                f"!= committed request {expected_hash} (re-run run-klt-pex.sh cp)")
    for w in want:
        if not (root / w).is_file():
            errs.append(f"{block}: missing request {w}")
    if block == "cp":
        errs += check_cp_bench(root, d)
        errs += check_cp_tracking(root, d)
    return errs, h


def check_cp_bench(root, d):
    """cp's two benches must be the committed netlists their requests name.

    check_report binds each cp entry to its request (request_sha256) and to
    the schematic leg, but not to the bench the measurement ran on (#693): an
    envelope measured on an older tb_cp_up.sp -- another VOUT, another bias --
    stayed accepted after the bench was edited. Each entry is bound to the
    bench its committed request names. The citation must name that path with
    repo scope, its target must stay in the checkout, and netlist_sha256 must
    match the file's bytes.
    """
    errs = []
    requests_dir = f"{SIGNOFF}/requests"
    for req in REQUESTS["cp"]:
        request_path = f"{requests_dir}/{req}.request.json"
        t = next((t for t in d.get("testbenches") or []
                  if (t.get("request") or {}).get("path") == request_path), None)
        if t is None:
            continue  # check_report reports the request-path mismatch itself
        req_doc, err = load(root / request_path)
        if err:
            continue  # missing or unreadable: reported by check_report and check_cp_tracking
        netlist = req_doc.get("netlist")
        bench = posixpath.normpath(posixpath.join(requests_dir, netlist)) \
            if isinstance(netlist, str) and netlist else ""
        if not bench or bench.startswith(("/", "../")):
            errs.append(f"cp: request {req}.request.json names netlist {netlist!r}, not a bench in the repository")
            continue
        citation = t.get("netlist")
        if not isinstance(citation, dict) or citation.get("scope") != "repo" or citation.get("path") != bench:
            errs.append(f"cp: {req} testbench netlist {citation!r}, expected the bench its request names "
                        f"({bench}) with scope 'repo' (re-run run-klt-pex.sh cp)")
            continue
        try:
            # Resolve the original request path too: a symlink before ".."
            # can make it point somewhere other than the normalized citation.
            path = (root / requests_dir / netlist).resolve(strict=True)
            cited_path = (root / bench).resolve(strict=True)
        except FileNotFoundError:
            errs.append(f"cp: missing testbench {bench}")
            continue
        except (OSError, RuntimeError, ValueError):
            errs.append(f"cp: {req} testbench netlist {bench} could not be resolved")
            continue
        if not path.is_relative_to(root) or not cited_path.is_relative_to(root):
            errs.append(f"cp: {req} testbench netlist {bench} resolves outside the repository")
            continue
        if path != cited_path:
            errs.append(f"cp: {req} testbench netlist {bench} resolves to a different file than its request names")
            continue
        if not path.is_file():
            errs.append(f"cp: missing testbench {bench}")
            continue
        recorded = t.get("netlist_sha256")
        if not recorded:
            errs.append(f"cp: {req} netlist_sha256 missing")
            continue
        expected = sha256_file(path)
        if recorded != expected:
            errs.append(f"cp: {req} netlist_sha256 {recorded!r} != committed bench {expected} "
                        f"({bench} changed since the PEX run; the cp evidence is stale: re-run run-klt-pex.sh cp)")
    return errs


def check_cp_tracking(root, d):
    """cp's delta rows must carry the dump-buffer tracking observation.

    For each cp bench, the committed request must declare exactly
    CP_TRACKING's measurements in order, and the envelope must carry one
    delta row per measurement at the nominal corner, `pass` with finite
    schematic and extracted values. A request reverted to the output
    current alone, or a row missing a value on either leg, fails.
    """
    errs = []
    rows = {}
    for r in d.get("delta") or []:
        if isinstance(r, dict) and isinstance(r.get("spec_row"), str):
            rows.setdefault(r["spec_row"], []).append(r)
    for req, names in CP_TRACKING.items():
        rp = root / f"{SIGNOFF}/requests/{req}.request.json"
        if not rp.is_file():
            errs.append(f"cp: missing request {rp.relative_to(root) if rp.is_relative_to(root) else rp}")
        else:
            req_doc, err = load(rp)
            if err:
                errs.append(f"cp: {err}")
            else:
                got = [m.get("name") for m in (req_doc.get("measurements") or []) if isinstance(m, dict)]
                if got != list(names):
                    errs.append(f"cp: request {req}.request.json measures {got}, expected {list(names)}")
        for name in names:
            matches = rows.get(f"{req}.request.{name}", [])
            if not matches:
                errs.append(f"cp: no delta row for {req}.{name} (the dump-buffer tracking observation)")
                continue
            if len(matches) != 1:
                errs.append(f"cp: {req}.{name} has {len(matches)} delta rows; expected one")
                continue
            r = matches[0]
            if r.get("corner_id") != CP_NOMINAL_CORNER:
                errs.append(f"cp: {req}.{name} corner_id {r.get('corner_id')!r}, expected {CP_NOMINAL_CORNER}")
            for side in ("schematic", "extracted"):
                v = r.get(f"{side}_value")
                if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
                    errs.append(f"cp: {req}.{name} {side} value {v!r} is not a finite number")
            if (r.get("status"), r.get("schematic_status"), r.get("extracted_status")) != ("pass",) * 3:
                errs.append(f"cp: {req}.{name} status {r.get('status')!r} "
                            f"(schematic {r.get('schematic_status')!r}, extracted {r.get('extracted_status')!r})")
    return errs


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--root", default=".")
    ap.add_argument("--manifest", default="manifests/sg13g2-pll.json")
    ap.add_argument("--print-gds", choices=BLOCKS, metavar="BLOCK",
                    help="print the GDS path for the nominal PEX runner")
    a = ap.parse_args(argv)
    root = Path(a.root).resolve()
    m, err = load(root / a.manifest)
    if err:
        print("FAIL: " + err, file=sys.stderr)
        return 1
    ev = m.get("evidence", {})
    record = root / record_from_evidence(ev)
    prov, perr = load(root / SIGNOFF / "leg-provenance.json")
    if perr:
        print("FAIL: " + perr, file=sys.stderr)
        return 1
    try:
        records = {b: pex_record(record, b, prov) for b in BLOCKS}
    except ValueError as exc:
        print("FAIL: " + str(exc), file=sys.stderr)
        return 1
    if a.print_gds:
        print(records[a.print_gds] / f"pll_{a.print_gds}.gds")
        return 0
    errs = []
    hashes = {}
    for b in BLOCKS:
        block_record = records[b]
        e, h = check_report(root, block_record, b)
        errs += e
        hashes[b] = h
        if block_record != record:
            errs += [f"DRC {error}" for error in check_drc_block(block_record, b)]
            errs += [f"LVS {error}" for error in check_lvs_block(block_record, b)]
        errs += check_leg(root, b, prov)
    seen = [h for h in hashes.values() if h]
    if len(set(seen)) != len(seen):
        errs.append("two PEX reports share one input hash (duplicate block identity)")
    known = {f"pex.{b}.json" for b in BLOCKS}
    for p in sorted((root / SIGNOFF / "reports").glob("*.json")):
        if p.name not in known:
            errs.append(f"unexpected report {p.name} not covered by the gate")
    digital_pending = STALE_PENDING.get("divider_chain")
    # The grader uses the unqualified item as a fallback for either partition.
    analog_key = "7.analog" if ev.get("7.analog") is not None else "7"
    digital_key = "7.digital" if ev.get("7.digital") is not None else "7"
    for key in ("7.analog", "7.digital", "7"):
        if key not in ev:
            continue
        if key != "7.analog" and digital_pending:
            errs.append(f"manifest: {key} claims digital PEX while divider_chain awaits {digital_pending}")
            continue
        c = ev[key]
        if c is None:
            continue
        blk = next((b for b in BLOCKS if c.get("file") == f"{SIGNOFF}/reports/pex.{b}.json"), None)
        if blk is None:
            errs.append(f"manifest: {key} cites {c.get('file')!r}, not one of the gated reports")
        elif key == analog_key and blk == "divider_chain":
            errs.append(f"manifest: {key} cites {blk}, expected an analog block")
        elif key == digital_key and blk != "divider_chain":
            errs.append(f"manifest: {key} cites {blk}, expected divider_chain for digital PEX")
        elif blk in STALE_PENDING:
            errs.append(f"manifest: {key} cites {blk}, whose PEX evidence is STALE_PENDING {STALE_PENDING[blk]}")
        elif c.get("content_hash") != hashes.get(blk):
            errs.append(f"manifest: {key} pinned to {c.get('content_hash')}, {blk} GDS is {hashes.get(blk)}")
    if errs:
        print("FAIL: PEX sibling evidence coverage", file=sys.stderr)
        for e in errs:
            print("  " + e, file=sys.stderr)
        return 1
    stale = ", ".join(f"{b} ({i})" for b, i in STALE_PENDING.items()) or "none"
    print(f"OK: {len(BLOCKS)} nominal PEX envelopes; flattened legs fresh except stale-pending: {stale}. "
          "Nominal evidence integrity only -- not a PVT/spec pass.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
