#!/usr/bin/env python3
"""Item 3 coverage gate: every composed block's committed DRC wrapper report.

manifests/sg13g2-pll.json grades T1 item 3 from one live `klt drc` command per
partition (3.analog on an analog block, 3.digital on the divider). Each sample must not conceal a missing, failed, violating or
stale sibling, so this gate resolves the authoritative six-block layout record
from the manifest's existing LVS/layout citations (the directory of the 4.analog
citation, cross-checked against the other 1/2/4 citations) and requires, for
each of pfd, cp, loop_filter, vco, lock_detector, divider_chain:

  * drc.pll_<block>.json exists and parses (wrapper: ok/returncode/response);
  * wrapper ok is true and returncode is 0;
  * response.status == "clean", violation_count == 0, no violations listed;
  * response.provenance.input.content_hash equals "sha256:" + sha256 of the
    adjacent pll_<block>.gds (which must exist);
  * a response.coverage object is present and retains its disclosures:
    rules_skipped and layers_in_stream_without_rules are lists (possibly
    non-empty -- the curated starter deck is NOT required to be complete),
    nothing_checked is not true, and some layers/rules were checked.

It also verifies each live item-3 command binds to the record's content: the
command's GDS exists, its sha256 equals the citation's content_hash and the
record's GDS hash for that block (the immutable record path may differ), the
deck matches the deck that sibling report names (required), and 3.analog runs on the stream
2.analog attests. Stdlib only.
Exit 0 = pass, 1 = fail.

Usage: check_drc_coverage.py [--manifest PATH] [--record DIR]
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from _common import (  # noqa: E402
    STALE_PENDING,
    check_hash_bound,
    open_envelope,
    record_from_manifest,
    sha256_file,
)
from check_lvs_coverage import ANALOG_BLOCKS, DIGITAL_BLOCK  # noqa: E402

BLOCKS = ANALOG_BLOCKS + (DIGITAL_BLOCK,)


def check_block(record, block):
    """Return a list of error strings for one block (empty = pass)."""
    rep = record / f"drc.pll_{block}.json"
    gds = record / f"pll_{block}.gds"
    resp, errs = open_envelope(rep, block, wrapped=True)
    if resp is None:
        return errs
    if resp.get("status") != "clean":
        errs.append(f"{block}: response.status is {resp.get('status')!r}, expected 'clean'")
    count = resp.get("violation_count")
    if type(count) is not int or count != 0:
        errs.append(f"{block}: violation_count is {count!r}, expected 0")
    if resp.get("violations"):
        errs.append(f"{block}: response lists {len(resp['violations'])} violation(s)")
    errs += check_hash_bound(resp, gds, block,
                             "stale evidence, envelope hash {h} != {sha} ({name})")
    cov = resp.get("coverage")
    if not isinstance(cov, dict):
        errs.append(f"{block}: response.coverage object missing")
    else:
        for k in ("rules_skipped", "layers_in_stream_without_rules"):
            if not isinstance(cov.get(k), list):
                errs.append(f"{block}: coverage.{k} disclosure missing (expected a list)")
        if cov.get("nothing_checked") is True:
            errs.append(f"{block}: coverage.nothing_checked is true")
        if not cov.get("layers_checked") or not cov.get("rules_checked"):
            errs.append(f"{block}: coverage lists no checked layers/rules")
    return errs


def check_manifest(manifest_path, record, cites=True):
    """Citations resolve into the record; the live item-3 command binds to it."""
    errs = []
    ev = json.loads(Path(manifest_path).read_text()).get("evidence", {})
    # Items 1.* cite the item-1 attestation envelope (#267), not this record.
    # 4.digital is required since #519 promoted the sized divider's record: the
    # digital LVS sample must resolve into the same record as its siblings.
    # While the divider is STALE_PENDING (its layout behind its export) the
    # manifest withholds 4.digital (check_lvs_coverage.py refuses it), so the
    # gate cannot require it; a 4.digital that is present still resolves.
    keys = ["2.analog", "2.digital", "4.analog"]
    if "4.digital" in ev or DIGITAL_BLOCK not in STALE_PENDING:
        keys.append("4.digital")
    for key in (keys if cites else ()):
        c = ev.get(key)
        if not isinstance(c, dict) or Path(c.get("file", "")).parent != record:
            errs.append(f"manifest: {key} does not cite the record {record}")
    if "3" in ev:
        errs.append("manifest: item 3 must be cited per partition (3.analog, 3.digital)")
    errs += check_item3(ev, record, "3.digital", (DIGITAL_BLOCK,))
    errs += check_item3(ev, record, "3.analog", ANALOG_BLOCKS)
    # klt grades item 2 `layout_stream_mismatch` if a physical report ran on
    # another stream than the one item 2 attests.
    a2, a3 = ev.get("2.analog"), ev.get("3.analog")
    if isinstance(a2, dict) and isinstance(a3, dict) \
            and a2.get("content_hash") != a3.get("content_hash"):
        errs.append("manifest: 3.analog content_hash differs from the stream 2.analog attests")
    return errs


def check_item3(ev, record, key, blocks):
    """One live item-3 command, bound to a record GDS of one of `blocks`."""
    errs = []
    c3 = ev.get(key)
    cmd = c3.get("command") if isinstance(c3, dict) else None
    if not (isinstance(cmd, list) and len(cmd) >= 3 and cmd[:2] == ["klt", "drc"]):
        return [f"manifest: {key} is not a 'klt drc <gds>' command citation"]
    gds = Path(cmd[2])
    block = next((b for b in blocks if gds.name == f"pll_{b}.gds"), None)
    if block is None:
        want = " or ".join(f"pll_{b}.gds" for b in blocks)
        return [f"manifest: {key} command targets {gds.name}, expected {want}"]
    if not gds.is_file():
        return [f"manifest: {key} GDS {gds} does not exist"]
    live = sha256_file(gds)
    if live != c3.get("content_hash"):
        errs.append(f"manifest: {key} content_hash {c3.get('content_hash')!r} != sha256 of {gds} ({live})")
    sib = record / f"pll_{block}.gds"
    if not sib.is_file() or sha256_file(sib) != live:
        errs.append(f"manifest: {key} {block} content differs from the record's {sib}")
    deck = cmd[cmd.index("--deck") + 1] if "--deck" in cmd[:-1] else None
    try:
        sib_deck = json.loads((record / f"drc.pll_{block}.json").read_text())["response"]["deck"]
    except (OSError, ValueError, KeyError, TypeError):
        sib_deck = None
    # Fail closed: a sibling report naming no deck cannot vouch for the command.
    if not deck or deck != sib_deck:
        errs.append(f"manifest: {key} deck {deck!r} != sibling {block} report deck {sib_deck!r}")
    return errs


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--manifest", default="manifests/sg13g2-pll.json")
    ap.add_argument("--record", help="record dir (default: the one 4.analog cites)")
    a = ap.parse_args(argv)
    record = Path(a.record) if a.record else record_from_manifest(a.manifest)
    errs = []
    for b in BLOCKS:
        errs += check_block(record, b)
    # With --record (a temporary copy) the item-3 divider binding is still
    # checked, against that copy; only the record-location checks are skipped.
    errs += check_manifest(a.manifest, record, cites=not a.record)
    if errs:
        print(f"FAIL: DRC coverage of {record}", file=sys.stderr)
        for e in errs:
            print("  " + e, file=sys.stderr)
        return 1
    print(f"OK: {record}: {len(BLOCKS)} composed-block DRC reports clean, hash-bound to adjacent GDS; item-3 per-partition citations bound")
    return 0


if __name__ == "__main__":
    sys.exit(main())
