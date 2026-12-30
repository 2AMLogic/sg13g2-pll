"""Negative tests for check_drc_coverage.py, on temporary copies only.

Run from the repo root: python3 manifests/test_check_drc_coverage.py
The committed record is never modified. In every sibling-fault test the live
item-3 divider citation stays intact (asserted), so the failure is attributable
to the sibling DRC evidence alone.
"""
import contextlib
import io
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import check_drc_coverage as chk  # noqa: E402
from _common import record_from_manifest  # noqa: E402

MANIFEST = Path("manifests/sg13g2-pll.json")
REC = record_from_manifest(MANIFEST)
DIGITAL = chk.DIGITAL_BLOCK
ORIG_STALE = dict(chk.STALE_PENDING)


class Cov(unittest.TestCase):
    def setUp(self):
        self.doCleanups()
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        for b in chk.BLOCKS:
            shutil.copy(REC / f"drc.pll_{b}.json", self.tmp)
            # Store objects are read-only. The fault injection edits its own copy.
            name = f"pll_{b}.gds"
            shutil.copyfile(REC / name, self.tmp / name)

    def edit(self, b, fn):
        p = self.tmp / f"drc.pll_{b}.json"
        d = json.loads(p.read_text())
        fn(d)
        p.write_text(json.dumps(d))

    def fails(self):
        # Divider citation intact against the authoritative record, yet the
        # run on the damaged copy must fail.
        self.assertEqual(chk.check_manifest(str(MANIFEST), REC), [])
        with contextlib.redirect_stderr(io.StringIO()):
            return chk.main(["--record", str(self.tmp)]) == 1

    def test_pass(self):
        self.assertEqual(chk.main(["--record", str(self.tmp)]), 0)

    def test_committed_record(self):
        self.assertEqual(chk.main([]), 0)

    def test_starter_deck_disclosures_allowed(self):
        # Non-empty skipped rules / unruled layers are retained, not failures.
        d = json.loads((self.tmp / "drc.pll_pfd.json").read_text())["response"]["coverage"]
        self.assertTrue(d["rules_skipped"] and d["layers_in_stream_without_rules"])

    def test_each_block_missing(self):
        for b in chk.BLOCKS:
            with self.subTest(b):
                self.setUp()
                (self.tmp / f"drc.pll_{b}.json").unlink()
                self.assertTrue(self.fails())

    def test_malformed(self):
        for b in chk.BLOCKS:
            with self.subTest(b):
                self.setUp()
                (self.tmp / f"drc.pll_{b}.json").write_text("{not json")
                self.assertTrue(self.fails())
        self.setUp()
        (self.tmp / "drc.pll_cp.json").write_text("[]")
        self.assertTrue(self.fails())
        self.setUp()
        self.edit("cp", lambda d: d.pop("response"))
        self.assertTrue(self.fails())

    def test_failed_wrapper(self):
        self.edit("vco", lambda d: d.update(ok=False))
        self.assertTrue(self.fails())
        self.setUp()
        self.edit("vco", lambda d: d.update(returncode=1))
        self.assertTrue(self.fails())

    def test_violating(self):
        for b in chk.BLOCKS:
            with self.subTest(b):
                self.setUp()
                self.edit(b, lambda d: d["response"].update(
                    status="violations", violation_count=3))
                self.assertTrue(self.fails())
        self.setUp()
        self.edit("pfd", lambda d: d["response"].update(violations=[{"rule": "x"}]))
        self.assertTrue(self.fails())

    def test_hash_stale(self):
        for b in chk.BLOCKS:
            with self.subTest(b):
                self.setUp()
                with open(self.tmp / f"pll_{b}.gds", "ab") as f:
                    f.write(b"\0")
                self.assertTrue(self.fails())

    def test_missing_gds_or_hash(self):
        (self.tmp / "pll_loop_filter.gds").unlink()
        self.assertTrue(self.fails())
        self.setUp()
        self.edit("cp", lambda d: d["response"].pop("provenance"))
        self.assertTrue(self.fails())

    def test_toplevel_content_hash_fallback_is_dead(self):
        # Operator ruling 2026-11-23 (issue #410, option a): only
        # provenance.input.content_hash is a valid recorded hash. An envelope
        # carrying just the top-level provenance.content_hash -- even with the
        # correct hash value -- fails instead of binding through the fallback.
        self.edit("cp", lambda d: d["response"]["provenance"].update(
            content_hash=d["response"]["provenance"]["input"].pop("content_hash")))
        self.assertTrue(self.fails())

    def test_coverage_disclosures_required(self):
        self.edit("lock_detector", lambda d: d["response"].pop("coverage"))
        self.assertTrue(self.fails())
        for k in ("rules_skipped", "layers_in_stream_without_rules"):
            self.setUp()
            self.edit("vco", lambda d: d["response"]["coverage"].pop(k))
            self.assertTrue(self.fails())
        self.setUp()
        self.edit("vco", lambda d: d["response"]["coverage"].update(nothing_checked=True))
        self.assertTrue(self.fails())

    def test_divider_citation_binding(self):
        m = json.loads(MANIFEST.read_text())
        good = lambda mm: chk.check_manifest(self._write(mm), REC)  # noqa: E731
        self.assertEqual(good(m), [])
        bad = json.loads(json.dumps(m))
        bad["evidence"]["3.digital"]["content_hash"] = "sha256:" + "0" * 64
        self.assertTrue(good(bad))
        bad = json.loads(json.dumps(m))
        bad["evidence"]["3.digital"]["command"][2] = str(self.tmp / "nope.gds")
        self.assertTrue(good(bad))
        bad = json.loads(json.dumps(m))
        bad["evidence"]["3.digital"]["command"][-1] = "json"
        i = bad["evidence"]["3.digital"]["command"].index("--deck")
        bad["evidence"]["3.digital"]["command"][i + 1] = "other"
        self.assertTrue(good(bad))
        # divider content differing from the record's divider GDS
        other = self.tmp / "pll_divider_chain.gds"
        other.write_bytes(b"x")
        bad = json.loads(json.dumps(m))
        bad["evidence"]["3.digital"]["command"][2] = str(other)
        bad["evidence"]["3.digital"]["content_hash"] = chk.sha256_file(other)
        self.assertTrue(good(bad))

    def test_analog_citation_binding(self):
        m = json.loads(MANIFEST.read_text())
        errs = lambda mm: chk.check_manifest(self._write(mm), REC)  # noqa: E731
        # the divider stream cited for the analog partition (the pre-#756 shape)
        bad = json.loads(json.dumps(m))
        bad["evidence"]["3.analog"] = bad["evidence"]["3.digital"]
        self.assertTrue(errs(bad))
        # another analog block than the stream 2.analog attests
        bad = json.loads(json.dumps(m))
        bad["evidence"]["3.analog"]["command"][2] = f"{REC}/pll_vco.gds"
        bad["evidence"]["3.analog"]["content_hash"] = chk.sha256_file(Path(REC) / "pll_vco.gds")
        self.assertTrue(any("2.analog attests" in e for e in errs(bad)))
        for key in ("3.analog", "3.digital"):
            bad = json.loads(json.dumps(m))
            bad["evidence"].pop(key)
            self.assertTrue(errs(bad), key)
        bad = json.loads(json.dumps(m))
        bad["evidence"]["3"] = bad["evidence"]["3.digital"]
        self.assertTrue(errs(bad))

    def test_sibling_deck_identity_required(self):
        for key, b in (("3.analog", "lock_detector"), ("3.digital", DIGITAL)):
            for name, fn in (("absent", lambda r: r.pop("deck")),
                             ("empty", lambda r: r.update(deck="")),
                             ("null", lambda r: r.update(deck=None)),
                             ("other", lambda r: r.update(deck="other"))):
                with self.subTest(key=key, deck=name):
                    self.setUp()
                    self.edit(b, lambda d: (fn(d["response"]),
                                            d["response"]["provenance"].pop("deck", None)))
                    err = io.StringIO()
                    with contextlib.redirect_stderr(err):
                        rc = chk.main(["--record", str(self.tmp)])
                    self.assertEqual(rc, 1)
                    self.assertIn(f"{key} deck", err.getvalue())

    def test_record_citations_must_resolve_into_the_record(self):
        # 4.digital rejoins 2.analog/2.digital/4.analog since #519: a digital
        # LVS sample left in another record directory fails the DRC gate too.
        # The committed manifest withholds it while the divider is
        # STALE_PENDING, so the citation is restored from the record here.
        m = json.loads(MANIFEST.read_text())
        m["evidence"].setdefault("4.digital", {
            "file": f"{REC}/lvs.divider_chain.json", "pointer": "/response",
            "content_hash": chk.sha256_file(Path(REC) / "pll_divider_chain.gds")})
        orig = dict(chk.STALE_PENDING)
        chk.STALE_PENDING.clear()
        try:
            for key in ("2.analog", "2.digital", "4.analog", "4.digital"):
                with self.subTest(key):
                    bad = json.loads(json.dumps(m))
                    bad["evidence"][key]["file"] = f"layout/sg13cmos5l-pll/reports/other/{Path(bad['evidence'][key]['file']).name}"
                    errs = chk.check_manifest(self._write(bad), REC)
                    self.assertTrue(any(f"{key} does not cite the record" in e for e in errs), errs)
            bad = json.loads(json.dumps(m))
            bad["evidence"].pop("4.digital")
            self.assertTrue(chk.check_manifest(self._write(bad), REC))
        finally:
            chk.STALE_PENDING.clear()
            chk.STALE_PENDING.update(orig)

    def test_stale_pending_divider_excuses_4_digital(self):
        # With the divider STALE_PENDING the manifest withholds 4.digital and
        # the gate must not demand it; a stale entry cannot be an excuse for
        # a 4.digital that is present but resolves into another record.
        m = json.loads(MANIFEST.read_text())
        m["evidence"].pop("4.digital", None)
        chk.STALE_PENDING[DIGITAL] = "#test"
        try:
            self.assertEqual(chk.check_manifest(self._write(m), REC), [])
            bad = json.loads(json.dumps(m))
            bad["evidence"]["4.digital"] = {"file": "layout/sg13cmos5l-pll/reports/other/lvs.divider_chain.json"}
            errs = chk.check_manifest(self._write(bad), REC)
            self.assertTrue(any("4.digital does not cite the record" in e for e in errs), errs)
        finally:
            chk.STALE_PENDING.clear()
            chk.STALE_PENDING.update(ORIG_STALE)

    def _write(self, m):
        p = self.tmp / "m.json"
        p.write_text(json.dumps(m))
        return str(p)


if __name__ == "__main__":
    unittest.main()
