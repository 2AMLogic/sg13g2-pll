"""Negative tests for check_lvs_coverage.py, on temporary copies only.

Run from the repo root: python3 manifests/test_check_lvs_coverage.py
The committed record is never modified.
"""
import json
import shutil
import sys
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).parent))
import check_lvs_coverage as chk  # noqa: E402
from _common import record_from_evidence  # noqa: E402

MANIFEST = Path("manifests/sg13g2-pll.json")
EV = json.loads(MANIFEST.read_text())["evidence"]
REC = record_from_evidence(EV)
BLOCKS = chk.ANALOG_BLOCKS + (chk.DIGITAL_BLOCK,)


class Cov(unittest.TestCase):
    def setUp(self):
        self.doCleanups()
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        for b in BLOCKS:
            shutil.copy(REC / f"lvs.{b}.json", self.tmp)
            shutil.copy(REC / f"extract.pll_{b}.json", self.tmp)
            shutil.copy(REC / f"pll_{b}.gds", self.tmp)

    def edit(self, b, fn):
        p = self.tmp / f"lvs.{b}.json"
        d = json.loads(p.read_text())
        fn(d)
        p.write_text(json.dumps(d))

    def run_main(self):
        return chk.main(["--record", str(self.tmp)])

    def test_pass(self):
        self.assertEqual(self.run_main(), 0)

    def test_explicit_record_needs_no_manifest(self):
        missing = self.tmp / "missing.json"
        self.assertEqual(chk.main(["--record", str(self.tmp), "--manifest", str(missing)]), 0)

    def test_committed_record_reads_manifest_once(self):
        with mock.patch.object(Path, "read_text", autospec=True, side_effect=Path.read_text) as read:
            self.assertEqual(chk.main([]), 0)
        self.assertEqual(read.call_args_list.count(mock.call(MANIFEST)), 1)

    def test_digital_lvs_citation_required_and_bound(self):
        self.assertEqual(EV["4.digital"]["file"], (REC / f"lvs.{chk.DIGITAL_BLOCK}.json").as_posix())
        for key, mutate in (("missing", lambda e: e.pop("4.digital")),
                            ("foreign record", lambda e: e["4.digital"].update(
                                file=f"layout/sg13cmos5l-pll/reports/other/lvs.{chk.DIGITAL_BLOCK}.json")),
                            ("no pointer", lambda e: e["4.digital"].pop("pointer"))):
            with self.subTest(key):
                ev = deepcopy(EV)
                mutate(ev)
                errs = chk.check_manifest(ev, REC)
                self.assertTrue(any(err.startswith("manifest: 4.digital") for err in errs), errs)

    def test_stale_divider_lvs_citations(self):
        # The divider is not stale-pending; the mechanism keeps its negative
        # coverage by injecting it (the patch restores the real entries).
        patcher = mock.patch.dict(chk.STALE_PENDING, {chk.DIGITAL_BLOCK: "#999"})
        patcher.start()
        self.addCleanup(patcher.stop)
        for key in ("4.digital", "4", "11.digital", "11"):
            with self.subTest(key=key):
                ev = EV.copy()
                ev[key] = ev[key.split(".")[0] + ".analog"]
                self.assertTrue(any(f"{key} claims digital LVS" in err
                                    for err in chk.check_manifest(ev, REC)))

    def test_each_mismatch(self):
        for b in BLOCKS:
            with self.subTest(b):
                self.setUp()
                self.edit(b, lambda d: d["response"].__setitem__("status", "mismatch"))
                self.assertEqual(self.run_main(), 1)

    def test_extract_envelope_faults(self):
        p = self.tmp / "extract.pll_vco.json"
        d = json.loads(p.read_text())
        d["response"]["status"] = "failed"
        p.write_text(json.dumps(d))
        self.assertEqual(self.run_main(), 1)
        self.setUp()
        (self.tmp / "extract.pll_cp.json").unlink()
        self.assertEqual(self.run_main(), 1)

    def test_missing_report(self):
        (self.tmp / "lvs.vco.json").unlink()
        self.assertEqual(self.run_main(), 1)

    def test_failed_wrapper(self):
        self.edit("cp", lambda d: d.update(ok=False))
        self.assertEqual(self.run_main(), 1)
        self.setUp()
        self.edit("cp", lambda d: d.update(returncode=1))
        self.assertEqual(self.run_main(), 1)

    def test_missing_status(self):
        self.edit("pfd", lambda d: d["response"].pop("status"))
        self.assertEqual(self.run_main(), 1)

    def test_missing_gds(self):
        (self.tmp / "pll_loop_filter.gds").unlink()
        self.assertEqual(self.run_main(), 1)

    def test_changed_gds(self):
        with open(self.tmp / "pll_lock_detector.gds", "ab") as f:
            f.write(b"\0")
        self.assertEqual(self.run_main(), 1)


if __name__ == "__main__":
    unittest.main()
