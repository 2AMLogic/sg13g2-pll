#!/usr/bin/env python3
"""Items 1/2/4 coverage gate: every analog block's LVS envelope in the cited record.

manifests/sg13g2-pll.json cites ONE analog LVS envelope (lock_detector) for
T1 item 4's analog partition. That sample must not conceal a missing or stale
sibling, so this gate inspects the exact record directory the manifest cites
and requires, for each of the five analog blocks (pfd, cp, loop_filter, vco,
lock_detector):

  * lvs.<block>.json exists and parses (wrapper: ok/returncode/response);
  * wrapper ok is true and returncode is 0;
  * response.status == "match" and error_count == 0;
  * response.provenance.input.content_hash == "sha256:" + sha256 of the
    adjacent pll_<block>.gds (which must exist).

It checks the cited LVS and extract envelopes resolve into that record with
pointer "/response": 2.analog, 2.digital, 4.analog and, since #519 promoted the
sized divider's record (20261221-034901-49a4c45a), 4.digital. While a block is
listed in STALE_PENDING its archived match cannot support digital LVS or the
ERC/LVS pair (items 4 and 11), and every digital key is refused. Stdlib only. Exit 0 = pass, 1 = fail.

Usage: check_lvs_coverage.py [--manifest PATH] [--record DIR]
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from _common import STALE_PENDING, check_hash_bound, open_envelope, record_from_evidence  # noqa: E402

ANALOG_BLOCKS = ("pfd", "cp", "loop_filter", "vco", "lock_detector")
DIGITAL_BLOCK = "divider_chain"


def check_block(record, block, kind="lvs"):
    """Return a list of error strings for one block (empty = pass).

    kind "lvs" (T1 item 4 and item 1) expects status "match" in
    lvs.<block>.json; kind "extract" (T1 item 2) expects status "extracted"
    in extract.pll_<block>.json. Both are bound to the adjacent GDS hash.
    """
    rep = record / (f"lvs.{block}.json" if kind == "lvs" else f"extract.pll_{block}.json")
    want_status = "match" if kind == "lvs" else "extracted"
    gds = record / f"pll_{block}.gds"
    resp, errs = open_envelope(rep, block, wrapped=True)
    if resp is None:
        return errs
    if resp.get("status") != want_status:
        errs.append(f"{block}: response.status is {resp.get('status')!r}, expected {want_status!r}")
    count = resp.get("error_count")
    if kind == "lvs" and (type(count) is not int or count != 0):
        errs.append(f"{block}: error_count is {count!r}, expected 0")
    errs += check_hash_bound(resp, gds, block,
                             "stale evidence, envelope hash {h} != {sha} ({name})")
    return errs


def check_manifest(ev, record):
    errs = []
    # Items 1.* are not listed: since #267 they cite the item-1 attestation
    # envelope, not this record.
    cites = [
        ("2.analog", "extract", "lock_detector"), ("2.digital", "extract", DIGITAL_BLOCK),
        ("4.analog", "lvs", "lock_detector"),
    ]
    if DIGITAL_BLOCK in STALE_PENDING:
        # The grader uses the unqualified item as a fallback for either partition.
        for key in ("4.digital", "4", "11.digital", "11"):
            if key in ev:
                errs.append(f"manifest: {key} claims digital LVS while {DIGITAL_BLOCK} "
                            f"awaits {STALE_PENDING[DIGITAL_BLOCK]}")
    else:
        cites.append(("4.digital", "lvs", DIGITAL_BLOCK))
    for key, kind, block in cites:
        c = ev.get(key)
        if not isinstance(c, dict):
            errs.append(f"manifest: {key} citation missing")
            continue
        name = f"lvs.{block}.json" if kind == "lvs" else f"extract.pll_{block}.json"
        want = (record / name).as_posix()
        if c.get("file") != want:
            errs.append(f"manifest: {key} cites {c.get('file')!r}, expected {want!r}")
        if c.get("pointer") != "/response":
            errs.append(f"manifest: {key} pointer is {c.get('pointer')!r}, expected '/response'")
    return errs


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--manifest", default="manifests/sg13g2-pll.json")
    ap.add_argument("--record", help="record dir (default: the one 4.analog cites)")
    a = ap.parse_args(argv)
    if a.record:
        record = Path(a.record)
        ev = None
    else:
        ev = json.loads(Path(a.manifest).read_text()).get("evidence", {})
        record = record_from_evidence(ev)
    errs = []
    for kind in ("lvs", "extract"):
        for b in ANALOG_BLOCKS + (DIGITAL_BLOCK,):
            errs += check_block(record, b, kind)
    if ev is not None:
        errs += check_manifest(ev, record)
    if errs:
        print(f"FAIL: LVS coverage of {record}", file=sys.stderr)
        for e in errs:
            print("  " + e, file=sys.stderr)
        return 1
    print(f"OK: {record}: {len(ANALOG_BLOCKS)} analog + {DIGITAL_BLOCK} LVS and extract envelopes match their adjacent GDS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
