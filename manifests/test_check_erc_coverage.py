"""Negative tests for check_erc_coverage.py, on temporary copies only.

Run from the repo root: python3 manifests/test_check_erc_coverage.py
The temporary tree mirrors the committed GDS object store. The tests edit
only the copied evidence.
"""
import json
import shutil
import sys
import tempfile
import unittest
from contextlib import chdir
from functools import partial
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import check_erc_coverage as chk  # noqa: E402
from _common import record_from_evidence, sha256_file  # noqa: E402

MANIFEST = Path("manifests/sg13g2-pll.json")
TIER = Path("manifests/sg13g2-pll.tier-report.json")
EV = json.loads(MANIFEST.read_text())["evidence"]
ERC_REC = Path(EV["11.analog"][0]["file"]).parent
DIGITAL = chk.DIGITAL_BLOCK
DIGITAL_ERC_REC = Path(EV["11.digital"][0]["file"]).parent
LVS_REC = record_from_evidence(EV)
SPECS = Path(chk.DEFAULT_SPECS)
BLOCKS = chk.ANALOG_BLOCKS
ORIG_KNOWN = dict(chk.KNOWN_DEFECTS)
ORIG_ALLOWED = dict(chk.DISCLOSURE_ALLOWED)


def restore_module():
    chk.KNOWN_DEFECTS.clear()
    chk.KNOWN_DEFECTS.update(ORIG_KNOWN)
    chk.DISCLOSURE_ALLOWED.clear()
    chk.DISCLOSURE_ALLOWED.update(ORIG_ALLOWED)


class Cov(unittest.TestCase):
    tmp = None

    def setUp(self):
        """Fresh temporary tree; also called again inside subtests to reset."""
        self.tearDown()
        self.tmp = Path(tempfile.mkdtemp())
        self.erc, self.lvs, self.specs = (self.tmp / d for d in ("erc", LVS_REC, "specs"))
        for d in (self.erc, self.lvs, self.specs):
            d.mkdir(parents=True)
        (self.lvs.parent / "objects").mkdir()
        (self.tmp / "design").symlink_to(Path("design").resolve(), target_is_directory=True)
        for b in BLOCKS:
            shutil.copy(ERC_REC / f"erc.supply-spec.pll_{b}.json", self.erc)
            shutil.copy(LVS_REC / f"lvs.{b}.json", self.lvs)
            shutil.copy(LVS_REC / f"{b}.reference.spice", self.lvs)
            shutil.copy(SPECS / f"erc-supply-spec.pll_{b}.json", self.specs)
        # The divider's pair: both ERC reads, its LVS wrapper, reference and GDS.
        for stem, spec_name, _ in chk.DIGITAL_READS:
            shutil.copy(DIGITAL_ERC_REC / f"{stem}.pll_{DIGITAL}.json", self.erc)
            shutil.copy(SPECS / spec_name, self.specs)
        shutil.copy(LVS_REC / f"lvs.{DIGITAL}.json", self.lvs)
        shutil.copy(LVS_REC / f"{DIGITAL}.reference.spice", self.lvs)
        # Mirror the repo-relative GDS paths and their record-store targets.
        for b in (*BLOCKS, DIGITAL):
            gds = LVS_REC / f"pll_{b}.gds"
            if gds.is_symlink():
                target = gds.readlink()
                shutil.copyfile(gds, self.lvs / target)
                (self.lvs / gds.name).symlink_to(target)
            else:
                shutil.copyfile(gds, self.lvs / gds.name)
        m = json.loads(MANIFEST.read_text())
        ev = m["evidence"]
        ev["4.analog"]["file"] = (self.lvs / "lvs.lock_detector.json").as_posix()
        ev["11.analog"][0]["file"] = (self.erc / "erc.supply-spec.pll_lock_detector.json").as_posix()
        ev["11.analog"][1]["file"] = (self.lvs / "lvs.lock_detector.json").as_posix()
        ev["11.digital"][0]["file"] = (self.erc / f"{chk.DIGITAL_CITED_READ}.pll_{DIGITAL}.json").as_posix()
        ev["11.digital"][1]["file"] = (self.lvs / f"lvs.{DIGITAL}.json").as_posix()
        self.manifest = self.tmp / "manifest.json"
        self.manifest.write_text(json.dumps(m))
        self.tier = self.tmp / "tier.json"
        shutil.copy(TIER, self.tier)

    def tearDown(self):
        restore_module()
        if self.tmp is not None:
            shutil.rmtree(self.tmp)
            self.tmp = None

    def edit(self, path, fn):
        d = json.loads(path.read_text())
        fn(d)
        path.write_text(json.dumps(d))

    def rep(self, b):
        return self.erc / f"erc.supply-spec.pll_{b}.json"

    def set_tier(self, status, partition="analog"):
        def f(d):
            for it in d["items"]:
                if it.get("id") == 11 and it.get("partition") == partition:
                    it["status"] = status
        self.edit(self.tier, f)

    def run_main(self):
        with chdir(self.tmp):
            return chk.main(["--manifest", str(self.manifest), "--tier-report", str(self.tier),
                             "--erc-record", str(self.erc), "--digital-erc-record", str(self.erc),
                             "--lvs-record", str(self.lvs), "--specs", str(self.specs)])

    def test_committed_state(self):
        self.assertEqual(chk.main([]), 0)

    def test_copy_passes(self):
        self.assertEqual(self.run_main(), 0)

    def test_missing_report(self):
        for b in BLOCKS:
            with self.subTest(b):
                self.setUp()
                self.rep(b).unlink()
                self.assertEqual(self.run_main(), 1)

    def test_duplicate_block_identity(self):
        shutil.copy(self.rep("cp"), self.rep("pfd"))
        self.assertEqual(self.run_main(), 1)

    def test_wrapper_or_error_envelope(self):
        self.edit(self.rep("vco"), lambda d: (d.clear(), d.update(error={"message": "x"})))
        self.assertEqual(self.run_main(), 1)

    def test_corrupted_input_hash(self):
        self.edit(self.rep("vco"), lambda d: d["provenance"]["input"].update(content_hash="sha256:" + "0" * 64))
        self.assertEqual(self.run_main(), 1)

    def test_lvs_input_mismatch(self):
        self.edit(self.lvs / "lvs.cp.json",
                  lambda d: d["response"]["provenance"]["input"].update(content_hash="sha256:" + "1" * 64))
        self.assertEqual(self.run_main(), 1)

    def test_input_file_form(self):
        # klt 0.8.0 names the record_store.py object holding the GDS bytes
        # (#646). Another block's object, the right object under another
        # directory, an unknown object and a foreign GDS are all refused;
        # the plain record path still passes.
        sha = sha256_file(self.lvs / "pll_cp.gds").removeprefix("sha256:")
        other = sha256_file(self.lvs / "pll_vco.gds").removeprefix("sha256:")
        object_path = f"{LVS_REC.parent}/objects/{sha}"
        cases = {
            "another block's object": {"path": f"layout/sg13cmos5l-pll/reports/objects/{other}", "scope": "repo"},
            "object under another directory": {"path": f"layout/sg13cmos5l-pll/reports/{sha}", "scope": "repo"},
            "right digest under unrelated store": {"path": f"unrelated/objects/{sha}", "scope": "repo"},
            "wrong scope": {"path": object_path, "scope": "external"},
            "unknown object": {"path": "layout/sg13cmos5l-pll/reports/objects/" + "0" * 64, "scope": "repo"},
            "foreign gds": "layout/sg13cmos5l-pll/reports/x/pll_vco.gds",
        }
        for label, value in cases.items():
            with self.subTest(label):
                self.setUp()
                self.edit(self.rep("cp"), lambda d: d.update(file=value))
                self.assertEqual(self.run_main(), 1)
        self.setUp()
        self.edit(self.rep("cp"), lambda d: d.update(
            file="layout/sg13cmos5l-pll/reports/20261222-020503-1db2f293/pll_cp.gds"))
        self.assertEqual(self.run_main(), 0)

    def test_missing_supply_mapping(self):
        for b, net in (("vco", "VDD_VCO"), ("loop_filter", "VSS"), ("pfd", "VSS")):
            with self.subTest(b):
                self.setUp()
                self.edit(self.lvs / f"lvs.{b}.json", lambda d: d["response"].update(
                    net_correspondence=[r for r in d["response"]["net_correspondence"] if r["layout"] != net]))
                self.assertEqual(self.run_main(), 1)

    def test_lvs_non_object_wrapper(self):
        for text in ("[]", "null"):
            with self.subTest(text):
                self.setUp()
                (self.lvs / "lvs.cp.json").write_text(text)
                errs, h = chk.check_lvs(self.lvs, "cp", chk.EXPECT["cp"]["supplies"])
                self.assertEqual(errs, ["cp/lvs: report is not a JSON object"])
                self.assertIsNone(h)
                self.assertEqual(self.run_main(), 1)

    def test_lvs_failing_wrapper_with_response(self):
        for key, value in (("ok", False), ("returncode", 1)):
            with self.subTest(key):
                self.setUp()
                self.edit(self.lvs / "lvs.cp.json", lambda d: d.update({key: value}))
                errs, h = chk.check_lvs(self.lvs, "cp", chk.EXPECT["cp"]["supplies"])
                self.assertEqual(len(errs), 1, errs)
                self.assertIn(f"cp/lvs: wrapper {key}", errs[0])
                self.assertIsNotNone(h, "a usable response is still graded")
                self.assertEqual(self.run_main(), 1)

    def test_lvs_wrong_pair_or_reference(self):
        self.edit(self.lvs / "lvs.vco.json", lambda d: d["response"].update(top="pll_cp"))
        self.assertEqual(self.run_main(), 1, "lvs of another top cell")
        self.setUp()
        ref = self.lvs / "cp.reference.spice"
        ref.write_text(ref.read_text().replace(" VDD VSS\n", " VDD\n", 1))
        self.assertEqual(self.run_main(), 1, "reference no longer carries the rail as a port")

    def add_finding(self, b):
        def f(d):
            d["erc_findings"] = [{"rule": "erc.unconnected_net", "net": "VSS"}]
            d["erc_finding_count"] = 1
            d["erc_status"] = "violations"
        self.edit(self.rep(b), f)

    def test_finding_rejects_met_claim(self):
        for b in BLOCKS:
            with self.subTest(b):
                self.setUp()
                self.add_finding(b)
                self.assertEqual(self.run_main(), 1)

    def test_unmet_branch(self):
        self.add_finding("cp")
        self.set_tier("unmet")
        self.assertEqual(self.run_main(), 1, "undocumented defect must fail")
        chk.KNOWN_DEFECTS["cp"] = "#999"
        self.assertEqual(self.run_main(), 0, "documented defect under unmet passes")
        self.set_tier("met")
        self.assertEqual(self.run_main(), 1, "met claim with a known defect must fail")

    def test_unmet_branch_rejects_stale_or_cited_defect(self):
        self.set_tier("unmet")
        chk.KNOWN_DEFECTS["pfd"] = "#999"
        self.assertEqual(self.run_main(), 1, "stale KNOWN_DEFECTS entry")
        chk.KNOWN_DEFECTS.clear()
        self.add_finding("lock_detector")
        chk.KNOWN_DEFECTS["lock_detector"] = "#999"
        self.assertEqual(self.run_main(), 1, "cited block is the defective one")

    def test_non_clean_status_without_findings(self):
        self.edit(self.rep("pfd"), lambda d: d.update(erc_status="clean_partial"))
        self.assertEqual(self.run_main(), 1)

    def test_degenerate_tie(self):
        self.edit(self.rep("vco"), lambda d: d["erc_coverage"].update(
            skipped=[{"id": 'erc.missing_tie:["nwell_tap"]', "reason": "degenerate_tap_declaration"}]))
        self.assertEqual(self.run_main(), 1)

    def test_unchecked_tie_or_supply(self):
        for wid in ('erc.missing_tie:["substrate_tap"]', 'erc.net_connectivity:["VDD"]'):
            with self.subTest(wid):
                self.setUp()
                self.edit(self.rep("cp"), lambda d: d["erc_coverage"].update(
                    checked=[c for c in d["erc_coverage"]["checked"] if c != wid]))
                self.assertEqual(self.run_main(), 1)

    def test_unknown_coverage(self):
        self.edit(self.rep("pfd"), lambda d: d["erc_coverage"].update(unknown=["x"]))
        self.assertEqual(self.run_main(), 1)

    def test_assertion_classification(self):
        self.edit(self.rep("pfd"), lambda d: d["erc_coverage"]["checked_by_well_assertion"].append(
            'erc.missing_tie:["nwell_tap"]'))
        self.assertEqual(self.run_main(), 1, "drawn NWell tie presented as an assertion")
        self.setUp()
        self.edit(self.rep("pfd"), lambda d: d["erc_coverage"].update(checked_by_well_assertion=[]))
        self.assertEqual(self.run_main(), 1, "substrate assertion presented as drawn coverage")

    def test_loop_filter_disclosure_must_be_justified(self):
        self.edit(self.rep("loop_filter"), lambda d: d["erc_coverage"].update(
            inapplicable=[{"id": "erc.missing_tie:[]", "reason": "no_ties_declared"}]))
        self.assertEqual(self.run_main(), 1, "undisclosed omission")
        self.setUp()
        chk.DISCLOSURE_ALLOWED["loop_filter"] = (5,)  # GatPoly IS drawn there
        self.assertEqual(self.run_main(), 1, "geometry contradicts the disclosure")
        self.setUp()
        chk.DISCLOSURE_ALLOWED.pop("loop_filter")
        self.assertEqual(self.run_main(), 1, "disclosure with no geometric justification")

    def test_gds_layer_scan(self):
        self.assertFalse(chk.gds_layers(LVS_REC / "pll_loop_filter.gds") & {1, 31})
        self.assertTrue({1, 31} <= chk.gds_layers(LVS_REC / "pll_pfd.gds"))

    def test_gds_layer_scan_rejects_malformed_stream(self):
        data = (LVS_REC / "pll_loop_filter.gds").read_bytes()
        first = int.from_bytes(data[:2], "big")  # HEADER record length
        cases = {
            "truncated (no ENDLIB)": data[: len(data) // 2],
            "zero-length record": data[:first] + b"\x00\x00\x00\x00" + data[first:],
            "record past EOF": data[:-4] + b"\x00\x40\x04\x00",
        }
        for name, blob in cases.items():
            with self.subTest(name):
                bad = self.tmp / "bad.gds"
                bad.write_bytes(blob)
                with self.assertRaises(ValueError):
                    chk.gds_layers(bad)
        # and the gate turns that into a failure, not a "layer absent" pass
        gds = self.lvs / "pll_loop_filter.gds"
        gds.unlink()
        gds.write_bytes(data[: len(data) // 2])
        self.edit(self.rep("loop_filter"), lambda d: d["provenance"]["input"].update(content_hash=sha256_file(gds)))
        self.edit(self.lvs / "lvs.loop_filter.json",
                  lambda d: d["response"]["provenance"]["input"].update(content_hash=sha256_file(gds)))
        self.assertEqual(self.run_main(), 1, "truncated GDS must not justify the disclosure")

    def test_mos_block_without_deck(self):
        """Re-running a MOS block without --deck (resistor bodies as wires) fails."""
        for b in ("pfd", "cp", "vco", "lock_detector"):
            with self.subTest(b):
                self.setUp()
                self.edit(self.rep(b), lambda d: d["provenance"].update(deck=None, devices=[]))
                self.assertEqual(self.run_main(), 1)

    def test_mos_block_wrong_deck(self):
        self.edit(self.rep("cp"), lambda d: d["provenance"]["deck"].update(name="sg13g2"))
        self.assertEqual(self.run_main(), 1, "another deck")
        self.setUp()
        self.edit(self.rep("cp"), lambda d: d["provenance"]["deck"].update(content_hash="sha256:" + "3" * 64))
        self.assertEqual(self.run_main(), 1, "deck content hash drifted from the pin")

    def test_resistor_bodies_not_carved(self):
        for b, name in (("vco", "rppd"), ("vco", "rhigh"), ("lock_detector", "rhigh")):
            with self.subTest(f"{b}/{name} missing"):
                self.setUp()
                self.edit(self.rep(b), lambda d: d["provenance"].update(
                    devices=[x for x in d["provenance"]["devices"] if x["name"] != name]))
                self.assertEqual(self.run_main(), 1)
            with self.subTest(f"{b}/{name} zero area"):
                self.setUp()
                self.edit(self.rep(b), lambda d: [x.update(body_area_um2=0.0)
                                                   for x in d["provenance"]["devices"] if x["name"] == name])
                self.assertEqual(self.run_main(), 1)

    def test_loop_filter_run_form(self):
        self.edit(self.rep("loop_filter"), lambda d: d["provenance"].update(
            deck={"name": "sg13cmos5l", "content_hash": chk.MOS_DECK["content_hash"], "released": True}))
        self.assertEqual(self.run_main(), 1, "gate-less block reported as run with a deck")
        self.setUp()
        self.edit(self.rep("loop_filter"), lambda d: d["gates"][0].update(net="NZ,VCTRL,VSS"))
        self.assertEqual(self.run_main(), 1, "the uncarved 'gate' net touches VSS")
        self.setUp()
        self.edit(self.rep("loop_filter"), lambda d: d["gates"][0].update(net="vss"))
        self.assertEqual(self.run_main(), 1, "supply match is case-insensitive")
        self.setUp()
        self.edit(self.rep("loop_filter"), lambda d: d.update(gates=[]))
        self.assertEqual(self.run_main(), 1, "no gates[] to verify")

    def test_spec_drift(self):
        """A spec edited after the run no longer matches the report's spec hash."""
        self.edit(self.specs / "erc-supply-spec.pll_vco.json", lambda d: d["ties"].pop())
        self.assertEqual(self.run_main(), 1)

    def test_spec_content_rules(self):
        """Spec rules hold even when the report's spec hash is made consistent."""
        cases = {
            "wrong rails": lambda d: d["nets"].pop(),
            "island count": lambda d: d["nets"][0].update(expected_islands=2),
            "tie on wrong net": lambda d: d["ties"][1].update(net="VDD"),
            "no narrowing": lambda d: d["ties"][0].update(tap_requires=[]),
        }
        for name, fn in cases.items():
            with self.subTest(name):
                self.setUp()
                spec = self.specs / "erc-supply-spec.pll_lock_detector.json"
                self.edit(spec, fn)
                self.edit(self.rep("lock_detector"),
                          lambda d: d["provenance"]["spec"].update(content_hash=sha256_file(spec)))
                self.assertEqual(self.run_main(), 1)

    # --- cp (#195, DR-010): the PSRC well selected by literal box ---------
    def cp_spec_case(self, fn):
        spec = self.specs / "erc-supply-spec.pll_cp.json"
        self.edit(spec, fn)
        self.edit(self.rep("cp"), lambda d: d["provenance"]["spec"].update(content_hash=sha256_file(spec)))
        return self.run_main()

    def test_cp_spec_box_selection_rules(self):
        def tie(d, name):
            return next(t for t in d["ties"] if t["name"] == name)
        cases = {
            "psrc tie dropped": lambda d: d.update(ties=[t for t in d["ties"] if t["name"] != "psrc_nwell_tap"]),
            "not complementary": lambda d: tie(d, "nwell_tap").update(
                well_excludes_boxes=[[192.6, 0.34, 208.36, 4.18]]),
            "vdd tie selects nothing out": lambda d: tie(d, "nwell_tap").pop("well_excludes_boxes"),
            "both selectors on one tie": lambda d: tie(d, "psrc_nwell_tap").update(
                well_excludes_boxes=[[0, 0, 1, 1]]),
            "marker selector instead of box": lambda d: tie(d, "psrc_nwell_tap").update(well_requires=["44/0"]),
            "psrc tie on VDD": lambda d: tie(d, "psrc_nwell_tap").update(net="VDD"),
            "psrc net undeclared": lambda d: d.update(nets=[n for n in d["nets"] if n["name"] != "XBUF.PSRC"]),
            "psrc net two islands": lambda d: d["nets"][2].update(islands=2),
            "supply island count": lambda d: d["nets"][0].update(islands=2),
        }
        for name, fn in cases.items():
            with self.subTest(name):
                self.setUp()
                self.assertEqual(self.cp_spec_case(fn), 1)

    def test_sibling_may_not_use_well_selector(self):
        spec = self.specs / "erc-supply-spec.pll_pfd.json"
        self.edit(spec, lambda d: d["ties"][0].update(well_excludes_boxes=[[0, 0, 1, 1]]))
        self.edit(self.rep("pfd"), lambda d: d["provenance"]["spec"].update(content_hash=sha256_file(spec)))
        self.assertEqual(self.run_main(), 1)

    def test_cp_box_selected_ties_coverage(self):
        for wid in ('erc.missing_tie:["psrc_nwell_tap"]', 'erc.missing_tie:["nwell_tap"]'):
            with self.subTest(f"{wid} not presented as assertion"):
                self.setUp()
                self.edit(self.rep("cp"), lambda d: d["erc_coverage"].update(
                    checked_by_well_assertion=[c for c in d["erc_coverage"]["checked_by_well_assertion"] if c != wid]))
                self.assertEqual(self.run_main(), 1)
            with self.subTest(f"{wid} not checked"):
                self.setUp()
                self.edit(self.rep("cp"), lambda d: d["erc_coverage"].update(
                    checked=[c for c in d["erc_coverage"]["checked"] if c != wid]))
                self.assertEqual(self.run_main(), 1)
        self.setUp()
        self.edit(self.rep("cp"), lambda d: d["erc_coverage"].update(
            checked=[c for c in d["erc_coverage"]["checked"] if c != 'erc.net_connectivity:["XBUF.PSRC"]']))
        self.assertEqual(self.run_main(), 1, "PSRC island not connectivity-checked")
        self.setUp()
        self.edit(self.rep("cp"), lambda d: d["erc_coverage"].update(
            skipped=[{"id": 'erc.missing_tie:["psrc_nwell_tap"]', "reason": "degenerate_well_selection"}]))
        self.assertEqual(self.run_main(), 1, "degenerate box selection")

    def test_cp_build_pin(self):
        self.edit(self.rep("cp"), lambda d: d["provenance"].update(klt_version="0.6.0+ge6284fbe62e2"))
        self.assertEqual(self.run_main(), 1, "cp run on a build without the box selectors")
        self.setUp()
        self.edit(self.rep("cp"), lambda d: d["provenance"]["deck"].update(content_hash=chk.MOS_DECK["content_hash"]))
        self.assertEqual(self.run_main(), 1, "cp deck hash is not the pinned build's")
        self.setUp()
        self.edit(self.rep("pfd"), lambda d: d["provenance"]["deck"].update(
            content_hash=chk.BLOCK_BUILD["cp"]["deck"]["content_hash"]))
        self.assertEqual(self.run_main(), 1, "the cp pin does not extend to siblings")

    def test_manifest_citation(self):
        self.edit(self.manifest, lambda d: d["evidence"].pop("11.analog"))
        self.assertEqual(self.run_main(), 1, "met claim with no 11.analog citation")
        self.setUp()
        self.edit(self.manifest, lambda d: d["evidence"]["11.analog"][1].update(
            content_hash="sha256:" + "2" * 64))
        self.assertEqual(self.run_main(), 1, "lvs part pinned to another revision")
        self.setUp()
        self.edit(self.manifest, lambda d: d["evidence"]["11.analog"][1].pop("pointer"))
        self.assertEqual(self.run_main(), 1, "lvs part without /response pointer")

    # --- digital (the divider, #519): the same-input ERC/LVS pair -----------
    def drep(self, stem="erc.supply-spec"):
        return self.erc / f"{stem}.pll_{DIGITAL}.json"

    def test_digital_pair_is_checked(self):
        """The committed 11.digital pair passes on its own; a met row needs it."""
        self.set_tier("met", "digital")
        self.assertEqual(self.run_main(), 0)
        self.edit(self.manifest, lambda d: d["evidence"].pop("11.digital"))
        self.assertEqual(self.run_main(), 1, "met claim with no 11.digital citation")

    def test_digital_missing_or_foreign_report(self):
        for stem, _, _ in chk.DIGITAL_READS:
            with self.subTest(stem):
                self.setUp()
                self.drep(stem).unlink()
                self.assertEqual(self.run_main(), 1, "both reads are required")
        self.setUp()
        shutil.copy(self.rep("lock_detector"), self.drep())
        self.assertEqual(self.run_main(), 1, "an analog report cannot stand in for the divider's")

    def test_digital_input_binding(self):
        self.edit(self.drep(), lambda d: d["provenance"]["input"].update(content_hash="sha256:" + "0" * 64))
        self.assertEqual(self.run_main(), 1, "ERC input hash not the divider GDS")
        self.setUp()
        self.edit(self.drep(), lambda d: d["file"].update(path="layout/sg13cmos5l-pll/reports/x/pll_vco.gds"))
        self.assertEqual(self.run_main(), 1, "report names another block's GDS")
        self.setUp()
        self.edit(self.drep(), lambda d: d["file"].update(
            path="layout/sg13cmos5l-pll/reports/objects/" + "0" * 64))
        self.assertEqual(self.run_main(), 1, "an object-store name that is not this GDS's digest")
        self.setUp()
        self.edit(self.lvs / f"lvs.{DIGITAL}.json",
                  lambda d: d["response"]["provenance"]["input"].update(content_hash="sha256:" + "1" * 64))
        self.assertEqual(self.run_main(), 1, "ERC and LVS inputs differ (not a same-input pair)")

    def test_digital_rejects_foreign_object_store(self):
        report = self.drep()
        digest = Path(json.loads(report.read_text())["file"]["path"]).name
        self.edit(report, lambda d: d["file"].update(path=f"unrelated/objects/{digest}"))
        self.assertEqual(self.run_main(), 1)

    def test_digital_lvs_must_carry_the_rails(self):
        for net in ("VDD_DIV", "VSS"):
            with self.subTest(net):
                self.setUp()
                self.edit(self.lvs / f"lvs.{DIGITAL}.json", lambda d: d["response"].update(
                    net_correspondence=[r for r in d["response"]["net_correspondence"] if r["layout"] != net]))
                self.assertEqual(self.run_main(), 1)
        self.setUp()
        self.edit(self.lvs / f"lvs.{DIGITAL}.json", lambda d: d["response"].update(status="mismatch"))
        self.assertEqual(self.run_main(), 1)

    def test_digital_run_form_and_build(self):
        self.edit(self.drep(), lambda d: d["provenance"].update(klt_version="0.6.0+ge6284fbe62e2"))
        self.assertEqual(self.run_main(), 1, "not the pinned build")
        self.setUp()
        self.edit(self.drep("erc.welltie-check"), lambda d: d["provenance"].update(
            deck={"name": "sg13cmos5l", "content_hash": chk.MOS_DECK["content_hash"], "released": True}))
        self.assertEqual(self.run_main(), 1, "the divider's reads are run without --deck")
        self.setUp()
        self.edit(self.drep(), lambda d: d["provenance"].update(
            devices=[{"name": "rhigh", "body_layer": "5/0", "on": "gatpoly", "body_area_um2": 1.0, "source": "deck"}]))
        self.assertEqual(self.run_main(), 1, "no carved devices in a MOS-only block")
        self.setUp()
        self.edit(self.drep(), lambda d: d.update(gates=[]))
        self.assertEqual(self.run_main(), 1, "no gates[] to verify")

    def test_digital_spec_drift_and_rules(self):
        for stem, spec_name, _ in chk.DIGITAL_READS:
            with self.subTest(f"{stem}: edited after the run"):
                self.setUp()
                spec = self.specs / spec_name
                self.edit(spec, lambda d: d.update(stackup=d["stackup"][:1]))
                self.edit(self.drep(stem), lambda d: d.update(spec=f"elsewhere/{spec_name}"))
                self.assertEqual(self.run_main(), 1)
        cases = {
            "wrong rails": lambda d: d.update(nets=[{"name": "VDD", "kind": "supply"}, {"name": "VSS", "kind": "supply"}]),
            "a tie smuggled into the #103 artifact": lambda d: d.update(ties=[
                {"name": "pfet_row_nwell_tap", "well_layer": "31/0", "tap_layer": "6/0",
                 "tap_requires": ["7/0"], "connect_to": "Metal1", "net": "VDD_DIV"}]),
        }
        for name, fn in cases.items():
            with self.subTest(f"supply spec: {name}"):
                self.setUp()
                spec = self.specs / "erc-supply-spec.json"
                self.edit(spec, fn)
                self.edit(self.drep(), lambda d: d["provenance"]["spec"].update(content_hash=sha256_file(spec)))
                self.assertEqual(self.run_main(), 1)
        tie_cases = {
            "probe without its tie": lambda d: d.update(ties=[]),
            "tie on VSS": lambda d: d["ties"][0].update(net="VSS"),
            "tie not on the drawn NWell": lambda d: d["ties"][0].update(well_layer=None),
            "tie without narrowing": lambda d: d["ties"][0].update(tap_requires=[]),
            "tie by well selector": lambda d: d["ties"][0].update(well_excludes_boxes=[[0, 0, 1, 1]]),
        }
        for name, fn in tie_cases.items():
            with self.subTest(f"well-tie spec: {name}"):
                self.setUp()
                spec = self.specs / "erc-welltie-check-spec.json"
                self.edit(spec, fn)
                self.edit(self.drep("erc.welltie-check"),
                          lambda d: d["provenance"]["spec"].update(content_hash=sha256_file(spec)))
                self.assertEqual(self.run_main(), 1)

    def test_digital_coverage(self):
        for wid in ('erc.net_connectivity:["VDD_DIV"]', 'erc.net_connectivity:["VSS"]'):
            with self.subTest(f"supply read: {wid} not checked"):
                self.setUp()
                self.edit(self.drep(), lambda d: d["erc_coverage"].update(
                    checked=[c for c in d["erc_coverage"]["checked"] if c != wid]))
                self.assertEqual(self.run_main(), 1)
        for wid in ('erc.missing_tie:["pfet_row_nwell_tap"]', 'erc.net_connectivity:["VSS"]'):
            with self.subTest(f"probe: {wid} not checked"):
                self.setUp()
                self.edit(self.drep("erc.welltie-check"), lambda d: d["erc_coverage"].update(
                    checked=[c for c in d["erc_coverage"]["checked"] if c != wid]))
                self.assertEqual(self.run_main(), 1)
        self.setUp()
        self.edit(self.drep("erc.welltie-check"), lambda d: d["erc_coverage"]["checked_by_well_assertion"].append(
            'erc.missing_tie:["pfet_row_nwell_tap"]'))
        self.assertEqual(self.run_main(), 1, "the drawn NWell tie presented as an assertion")
        self.setUp()
        self.edit(self.drep(), lambda d: d["erc_coverage"].update(
            inapplicable=[{"id": "erc.missing_tie:[]", "reason": "ties_disclosed_unexpressible"}]))
        self.assertEqual(self.run_main(), 1, "the #103 artifact's no-ties record is the one accepted disclosure")
        self.setUp()
        self.edit(self.drep("erc.welltie-check"), lambda d: d["erc_coverage"].update(
            inapplicable=[{"id": "erc.missing_tie:[]", "reason": "no_ties_declared"}]))
        self.assertEqual(self.run_main(), 1, "the probe checks its tie; it may not disclose it away")
        self.setUp()
        self.edit(self.drep("erc.welltie-check"), lambda d: d["erc_coverage"].update(
            skipped=[{"id": 'erc.missing_tie:["pfet_row_nwell_tap"]', "reason": "degenerate_tap_declaration"}]))
        self.assertEqual(self.run_main(), 1, "degenerate tap")
        self.setUp()
        self.edit(self.drep(), lambda d: d["nets"][0].update(matched_islands=2))
        self.assertEqual(self.run_main(), 1, "VDD_DIV split into two islands")

    def test_digital_findings_and_tier_row(self):
        def finding(d):
            d["erc_findings"] = [{"rule": "erc.unconnected_net", "net": "VSS"}]
            d["erc_finding_count"] = 1
            d["erc_status"] = "violations"
        self.set_tier("met", "digital")
        self.edit(self.drep("erc.welltie-check"), finding)
        self.assertEqual(self.run_main(), 1, "a finding in the probe fails a met row")
        self.setUp()
        self.set_tier("unmet", "digital")
        self.edit(self.drep(), finding)
        self.assertEqual(self.run_main(), 1, "undocumented digital defect")
        chk.KNOWN_DEFECTS[DIGITAL] = "#999"
        self.assertEqual(self.run_main(), 0, "documented digital defect under unmet passes")
        self.setUp()
        self.set_tier("unmet", "digital")
        chk.KNOWN_DEFECTS[DIGITAL] = "#999"
        self.assertEqual(self.run_main(), 1, "stale digital KNOWN_DEFECTS entry")

    def test_digital_manifest_citation(self):
        self.set_tier("met", "digital")
        self.edit(self.manifest, lambda d: d["evidence"]["11.digital"][0].update(
            file=(self.erc / "erc.supply-spec.pll_divider_chain.json").as_posix()))
        self.assertEqual(self.run_main(), 1,
                         "the erc part is the well-tie probe (its tie is checked); the #103 "
                         "artifact declares no tie and cannot grade met")
        self.setUp()
        self.edit(self.manifest, lambda d: d["evidence"]["11.digital"][1].update(
            file=(self.lvs / "lvs.lock_detector.json").as_posix()))
        self.assertEqual(self.run_main(), 1, "the lvs part is the divider's wrapper")
        self.setUp()
        self.edit(self.manifest, lambda d: d["evidence"]["11.digital"][0].update(
            content_hash="sha256:" + "2" * 64))
        self.assertEqual(self.run_main(), 1, "erc part pinned to another revision")
        self.setUp()
        self.edit(self.manifest, lambda d: d["evidence"].update(
            {"11.digital": d["evidence"]["11.analog"]}))
        self.assertEqual(self.run_main(), 1, "the analog pair cannot supply the digital row")

    def test_coverage_contract_on_every_report(self):
        """A malformed, skipped or unknown erc_coverage fails whichever report carries it.

        The analog loop and the divider's two reads grade coverage through one
        check, so each mutation is rejected through either partition.
        """
        mutations = {
            "coverage object removed": lambda d: d.pop("erc_coverage"),
            "coverage object is not a mapping": lambda d: d.update(erc_coverage=[]),
            "known flag absent": lambda d: d["erc_coverage"].pop("known"),
            "coverage not known": lambda d: d["erc_coverage"].update(known=False),
            "nothing checked": lambda d: d["erc_coverage"].update(nothing_checked=True),
            "skipped entry": lambda d: d["erc_coverage"].update(
                skipped=[{"id": 'erc.missing_tie:["x"]', "reason": "degenerate_tap_declaration"}]),
            "unknown entry": lambda d: d["erc_coverage"].update(unknown=["erc.net_connectivity"]),
        }
        reports = [(b, partial(self.rep, b)) for b in BLOCKS] + \
                  [(f"{DIGITAL}/{stem}", partial(self.drep, stem)) for stem, _, _ in chk.DIGITAL_READS]
        for name, fn in mutations.items():
            for label, path in reports:
                with self.subTest(f"{label}: {name}"):
                    self.setUp()
                    self.edit(path(), fn)
                    self.assertEqual(self.run_main(), 1)

    # --- one defect classifier and one KNOWN_DEFECTS policy (#799) ----------
    def test_report_defects(self):
        """Count, list and status are read one way, whichever report carries them."""
        clean = {"erc_finding_count": 0, "erc_findings": [], "erc_status": "clean"}
        self.assertEqual(chk.report_defects(clean, "block/read"), [])
        cases = {
            "count without a list": dict(clean, erc_finding_count=2),
            "list without a count": dict(clean, erc_findings=[{"rule": "erc.missing_tie"}]),
            "count missing": {k: v for k, v in clean.items() if k != "erc_finding_count"},
            "status not clean": dict(clean, erc_status="clean_partial"),
            "status missing": {k: v for k, v in clean.items() if k != "erc_status"},
            "findings with their status": dict(clean, erc_finding_count=1, erc_status="violations",
                                               erc_findings=[{"rule": "erc.unconnected_net"}]),
        }
        for name, doc in cases.items():
            with self.subTest(name):
                defects = chk.report_defects(doc, "block/read")
                self.assertEqual(len(defects), 1, defects)
                self.assertTrue(defects[0].startswith("block/read: "), "the message names its report")

    def test_defect_policy_is_scoped_to_its_partition(self):
        """Both rows get the same answers; the other partition's entries change none."""
        for partition, blocks, b, foreign in (("analog", BLOCKS, "cp", DIGITAL),
                                              ("digital", (DIGITAL,), DIGITAL, "cp")):
            with self.subTest(partition):
                restore_module()
                policy = partial(chk.check_defect_policy, partition, blocks=blocks)
                found = {b: [f"{b}: 1 ERC finding(s) []"]}
                for known in ({}, {foreign: "#998"}):
                    chk.KNOWN_DEFECTS.clear()
                    chk.KNOWN_DEFECTS.update(known)
                    self.assertEqual(policy(True, {}), [], "met, clean, no entry")
                    self.assertEqual(policy(False, {}), [], "unmet, clean, no entry")
                    self.assertEqual(len(policy(True, found)), 1, "met row with a defect")
                    self.assertEqual(len(policy(False, found)), 1, "defect without its own follow-up")
                chk.KNOWN_DEFECTS[b] = "#999"
                self.assertEqual(policy(False, found), [], "documented defect under unmet")
                self.assertEqual(len(policy(True, found)), 2, "met row: the defect and the entry")
                self.assertEqual(len(policy(True, {})), 1, "met row with an entry")
                self.assertEqual(len(policy(False, {})), 1, "stale entry")
                for err in policy(True, found) + policy(True, {}) + policy(False, {}):
                    self.assertIn(f"11.{partition}", err)
                    self.assertIn(b, err)
                chk.KNOWN_DEFECTS.pop(b)
                for err in policy(False, found):
                    self.assertIn(f"11.{partition}", err)
                    self.assertIn(b, err)

    def test_defect_contract_on_every_report(self):
        """Every report's defects reach its own row, and each row applies one policy.

        A count-only, list-only or status-only defect in any of the seven
        reports fails a met row and an unmet row without a follow-up. With a
        follow-up the unmet row passes, except for the cited analog block,
        which may not be defective at all. A follow-up for a clean block
        fails its row whether that row is met or unmet.
        """
        kinds = {
            "count only": lambda d: d.update(erc_finding_count=1),
            "list only": lambda d: d.update(erc_findings=[{"rule": "erc.unconnected_net", "net": "VSS"}]),
            "status only": lambda d: d.update(erc_status="clean_partial"),
        }
        cited = "lock_detector"  # the block setUp cites for 11.analog
        reports = [(b, "analog", b, self.rep(b)) for b in BLOCKS] + \
                  [(f"{DIGITAL}/{stem}", "digital", DIGITAL, self.drep(stem)) for stem, _, _ in chk.DIGITAL_READS]
        tier = self.tier.read_bytes()

        def reset(path=None, clean=None):
            restore_module()
            self.tier.write_bytes(tier)
            if path is not None:
                path.write_bytes(clean)

        for label, partition, block, path in reports:
            clean = path.read_bytes()
            for kind, fn in kinds.items():
                with self.subTest(f"{label}: {kind}"):
                    reset(path, clean)
                    self.edit(path, fn)
                    self.set_tier("met", partition)
                    self.assertEqual(self.run_main(), 1, "a met row needs clean evidence")
                    self.set_tier("unmet", partition)
                    self.assertEqual(self.run_main(), 1, "an unmet row needs a follow-up for the defect")
                    chk.KNOWN_DEFECTS[block] = "#999"
                    self.assertEqual(self.run_main(), int(block == cited),
                                     "a documented defect passes unless it is in the cited block")
            reset(path, clean)
        for partition, blocks in (("analog", BLOCKS), ("digital", (DIGITAL,))):
            for block in blocks:
                with self.subTest(f"{block}: follow-up without a defect"):
                    reset()
                    self.set_tier("unmet", partition)
                    self.assertEqual(self.run_main(), 0, "an unmet row with clean evidence and no entry")
                    chk.KNOWN_DEFECTS[block] = "#999"
                    self.assertEqual(self.run_main(), 1, "stale entry under an unmet row")
                    self.set_tier("met", partition)
                    self.assertEqual(self.run_main(), 1, "an entry under a met row")


if __name__ == "__main__":
    unittest.main()
