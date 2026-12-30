"""Negative tests for check_pex_coverage.py, on temporary copies only.

Run from the repo root: python3 manifests/test_check_pex_coverage.py
The committed evidence is never modified: a minimal repo tree is rebuilt in a
temp dir (GDS symlinked read-only, everything else copied and edited there).
"""
import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import check_pex_coverage as chk  # noqa: E402
from _common import record_from_manifest  # noqa: E402

REPO = Path.cwd().resolve()
MANIFEST = "manifests/sg13g2-pll.json"
S = chk.SIGNOFF
REC = record_from_manifest(REPO / MANIFEST)
ORIG_STALE = dict(chk.STALE_PENDING)


class Pex(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp()).resolve()
        shutil.copytree(REPO / S, self.root / S)
        (self.root / "manifests").mkdir()
        shutil.copy(REPO / MANIFEST, self.root / MANIFEST)
        shutil.copytree(REPO / "design/sg13cmos5l/netlist", self.root / "design/sg13cmos5l/netlist")
        # The fixture is the FRESH pre-#514 state the divider's leg-provenance
        # describes: the export the leg was flattened from (the DR-017/DR-018
        # chain, frozen byte-identical as this snapshot) and the manifest's
        # 7.digital citation. Since #514's landing the committed tree is the
        # STALE_PENDING state (the tspc_mstg_xd2 export, no 7.digital, #735),
        # which main() checks on the real tree; these tests exercise the gate's
        # own logic on the fresh state and inject staleness themselves.
        shutil.copyfile(
            REPO / "sim/sg13cmos5l-divider-max-frequency/netlist-snapshots/divider_chain_swallow_sized.spice",
            self.root / "design/sg13cmos5l/netlist/divider_chain.spice")
        chk.STALE_PENDING.clear()
        mf = self.root / MANIFEST
        m = json.loads(mf.read_text())
        if "7.digital" not in m["evidence"]:
            pex = json.loads((REPO / S / "reports" / "pex.divider_chain.json").read_text())
            m["evidence"]["7.digital"] = {
                "file": f"{S}/reports/pex.divider_chain.json",
                "content_hash": pex["provenance"]["input"]["content_hash"]}
            mf.write_text(json.dumps(m))
        rec = self.root / REC
        rec.mkdir(parents=True)
        # Mirror the record tree as record_store.py deduplicates it (#646): the
        # GDS are symlinks into the sibling reports/objects/<sha256> store, the
        # path klt then records. The objects are hard links to the committed
        # GDS bytes (a copy across filesystems), never edited here.
        store = rec.parent / "objects"
        store.mkdir()
        prov = json.loads((REPO / S / "leg-provenance.json").read_text())
        self.records = {b: chk.pex_record(REC, b, prov) for b in chk.BLOCKS}
        for b, record in self.records.items():
            (self.root / record).mkdir(exist_ok=True)
            src = (REPO / record / f"pll_{b}.gds").resolve()
            obj = store / hashlib.sha256(src.read_bytes()).hexdigest()
            try:
                os.link(src, obj)
            except OSError:
                shutil.copyfile(src, obj)
            gds = self.root / record / f"pll_{b}.gds"
            gds.symlink_to(os.path.relpath(obj, gds.parent))
            if record != REC:
                for name in (f"drc.pll_{b}.json", f"lvs.{b}.json"):
                    shutil.copyfile(REPO / record / name, self.root / record / name)
        (rec / "lvs.lock_detector.json").write_text("{}")

    def tearDown(self):
        chk.STALE_PENDING.clear()
        chk.STALE_PENDING.update(ORIG_STALE)
        shutil.rmtree(self.root)

    def run_chk(self):
        err = io.StringIO()
        with redirect_stderr(err):
            rc = chk.main(["--root", str(self.root)])
        return rc, err.getvalue()

    def rep(self, b):
        return self.root / S / "reports" / f"pex.{b}.json"

    def edit(self, path, fn):
        d = json.loads(path.read_text())
        fn(d)
        path.write_text(json.dumps(d))

    def fails(self, *needles):
        rc, err = self.run_chk()
        self.assertEqual(rc, 1, err)
        for n in needles:
            self.assertIn(n, err)

    def test_baseline_passes(self):
        rc, err = self.run_chk()
        self.assertEqual(rc, 0, err)

    def test_previous_vco_report_and_matching_manifest_pin_are_stale(self):
        historical = self.root / S / "reports/refresh356/pex.vco.json"
        shutil.copyfile(historical, self.rep("vco"))
        old_hash = chk.envelope_input_hash(json.loads(historical.read_text()))
        self.edit(self.root / MANIFEST, lambda d: d["evidence"]["7.analog"].update(content_hash=old_hash))
        self.fails("vco: layout.path", "vco: provenance input hash")

    def test_block_record_requires_both_verification_reports(self):
        record = self.records["vco"]
        for kind, name in (("DRC", "drc.pll_vco.json"), ("LVS", "lvs.vco.json")):
            with self.subTest(kind=kind):
                path = self.root / record / name
                path.unlink()
                self.fails(f"{kind} vco: missing report", name)
                shutil.copyfile(REPO / record / name, path)

    def test_block_record_rejects_failing_verification(self):
        record = self.records["vco"]
        for kind, name, field, value in (
            ("DRC", "drc.pll_vco.json", "status", "violations"),
            ("DRC", "drc.pll_vco.json", "violation_count", 1),
            ("DRC", "drc.pll_vco.json", "violation_count", False),
            ("LVS", "lvs.vco.json", "status", "mismatch"),
            ("LVS", "lvs.vco.json", "error_count", 1),
            ("LVS", "lvs.vco.json", "error_count", False),
        ):
            with self.subTest(kind=kind, field=field, value=value):
                path = self.root / record / name
                self.edit(path, lambda d: d["response"].update({field: value}))
                self.fails(f"{kind} vco:", f"{field} is")
                shutil.copyfile(REPO / record / name, path)

    def test_block_record_rejects_verification_from_previous_layout(self):
        record = self.records["vco"]
        for kind, name in (("DRC", "drc.pll_vco.json"), ("LVS", "lvs.vco.json")):
            with self.subTest(kind=kind):
                path = self.root / record / name
                shutil.copyfile(REPO / REC / name, path)
                self.fails(f"{kind} vco: stale evidence")
                shutil.copyfile(REPO / record / name, path)

    def test_failed_rerun_preserves_published_envelope(self):
        for name in ("_common.py", "check_pex_coverage.py",
                     "check_drc_coverage.py", "check_lvs_coverage.py"):
            shutil.copy(REPO / "manifests" / name, self.root / "manifests")
        report = self.rep("vco")
        before = report.read_bytes()
        klt = self.root / "failing-klt"
        klt.write_text("#!/bin/sh\nexit 42\n")
        klt.chmod(0o755)
        result = subprocess.run(
            ["bash", self.root / S / "run-klt-pex.sh", "vco"], cwd=self.root,
            env=dict(os.environ, KLT=str(klt), PDK_ROOT="."),
            capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, 42, result.stderr)
        self.assertEqual(report.read_bytes(), before)

    def test_removed_report_each_block(self):
        for b in chk.BLOCKS:
            with self.subTest(b):
                self.rep(b).unlink()
                self.fails(f"{b}: missing PEX report")
                shutil.copy(REPO / S / "reports" / f"pex.{b}.json", self.rep(b))

    def test_unexpected_top_level_report_fails(self):
        for name in ("pex.example.json", "example.json"):
            with self.subTest(name):
                stray = self.root / S / "reports" / name
                stray.write_text("{}")
                self.fails(f"unexpected report {name} not covered by the gate")
                stray.unlink()

    def test_failed_status(self):
        self.edit(self.rep("pfd"), lambda d: d.update(status="fail", failed=1))
        self.fails("pfd: status 'fail'")

    def test_unbiased_body(self):
        self.edit(self.rep("cp"), lambda d: d["body_bias"].update(status="unbiased", unbiased_device_count=3))
        self.fails("cp: body_bias not clean")

    def test_stale_uncited_report_hash(self):
        self.edit(self.rep("loop_filter"), lambda d: d["provenance"]["input"].update(content_hash="sha256:" + "0" * 64))
        self.fails("loop_filter: provenance input hash")

    def test_foreign_block_identity(self):
        shutil.copy(self.rep("pfd"), self.rep("cp"))
        self.fails("cp: layout.path", "cp: provenance input hash")

    def test_altered_leg(self):
        leg = self.root / S / "dut/pll_pfd.schematic.sp"
        leg.write_text(leg.read_text() + "* tampered\n")
        self.fails("pfd: schematic leg sha256", "pfd: committed schematic leg differs")

    # STALE_PENDING is empty: #195 and #683 retired cp's entries (the DR-010
    # buffer, then its Amendment 1 re-sizing) and #519 retired divider_chain's.
    # These tests inject blocks to keep the mechanism's negative coverage
    # (tearDown restores the module state).
    def stale(self, b="cp", issue="#999"):
        chk.STALE_PENDING[b] = issue
        return b

    def make_export_stale(self, b):
        src = self.root / f"design/sg13cmos5l/netlist/{b}.spice"
        txt = src.read_text()
        self.assertIn("w=2u", txt)
        src.write_text(txt.replace("w=2u", "w=3u", 1))

    def test_stale_pending_state(self):
        # #514 landed the tspc_mstg_xd2 front end ahead of pll_divider_chain.gds
        # (the DR-017/DR-018 sized chain), so divider_chain is STALE_PENDING
        # under #735 until its redraw, LVS, ERC and PEX refresh. The entry is
        # real: the committed export must differ from the one the leg was
        # flattened from, or the gate fails on the real tree as a stale entry.
        # #683 retired cp's entry (#671's re-sizing) as #519 and #195 retired
        # theirs; every other block is held to the freshness checks.
        self.assertEqual(ORIG_STALE, {"divider_chain": "#735"})
        committed = (REPO / "design/sg13cmos5l/netlist/divider_chain.spice").read_bytes()
        frozen = (REPO / "sim/sg13cmos5l-divider-max-frequency/netlist-snapshots"
                  / "divider_chain_swallow_sized.spice").read_bytes()
        self.assertNotEqual(hashlib.sha256(committed).hexdigest(),
                            hashlib.sha256(frozen).hexdigest())
        self.assertIn("XSW MODIN P MODOUT Q dq VDD VSS swallow_aoi31", committed.decode())
        self.assertIn("w=96u l=2u", (REPO / "design/sg13cmos5l/netlist/cp.spice").read_text())

    def test_fresh_block_not_listed(self):
        # A block whose export, leg and report are fresh must not be excused.
        for b in chk.BLOCKS:
            if b not in ORIG_STALE:
                self.assertNotIn(b, chk.STALE_PENDING)

    def test_altered_leg_of_stale_pending_block(self):
        # A STALE_PENDING block keeps its leg-integrity check.
        b = self.stale()
        self.make_export_stale(b)
        leg = self.root / S / f"dut/pll_{b}.schematic.sp"
        leg.write_text(leg.read_text() + "* tampered\n")
        self.fails(f"{b}: schematic leg sha256")

    def test_genuinely_stale_pending_block_passes(self):
        # The documented-unmet state still works when the staleness is real.
        b = self.stale()
        self.make_export_stale(b)
        rc, err = self.run_chk()
        self.assertEqual(rc, 0, err)

    def test_stale_pending_entry_must_be_removed_once_fresh(self):
        # pfd's export, leg and report are fresh: listing it must fail.
        b = self.stale("pfd")
        self.fails(f"{b}: listed in STALE_PENDING", "stale entry")

    def test_stale_pending_block_cannot_be_cited(self):
        b = self.stale()
        self.make_export_stale(b)
        mp = self.root / MANIFEST
        self.edit(mp, lambda d: d["evidence"]["7.analog"].update(file=f"{S}/reports/pex.{b}.json"))
        self.fails(f"manifest: 7.analog cites {b}")

    def test_stale_divider_cannot_be_cited_by_fallback(self):
        # The state #515..#519 held: a stale divider blocks the unqualified item.
        issue = "#999"
        self.stale("divider_chain", issue)
        self.make_export_stale("divider_chain")
        mp = self.root / MANIFEST
        report = json.loads(self.rep("divider_chain").read_text())
        citation = {"file": f"{S}/reports/pex.divider_chain.json",
                    "content_hash": chk.envelope_input_hash(report)}
        self.edit(mp, lambda d: d["evidence"].pop("7.digital"))
        self.edit(mp, lambda d: d["evidence"].update({"7": citation}))
        self.fails("manifest: 7 claims digital PEX", issue)

    def test_analog_report_cannot_supply_stale_digital_pex(self):
        issue = "#999"
        self.stale("divider_chain", issue)
        self.make_export_stale("divider_chain")
        mp = self.root / MANIFEST
        self.edit(mp, lambda d: d["evidence"].pop("7.digital"))
        for key in ("7.digital", "7"):
            with self.subTest(key=key):
                self.edit(mp, lambda d: d["evidence"].update({key: d["evidence"]["7.analog"]}))
                self.fails(f"manifest: {key} claims digital PEX", issue)
                self.edit(mp, lambda d: d["evidence"].pop(key))

    def test_digital_pex_citation_requires_divider_hash(self):
        mp = self.root / MANIFEST
        self.edit(mp, lambda d: d["evidence"]["7.digital"].update(content_hash="sha256:" + "3" * 64))
        self.fails("manifest: 7.digital pinned to", "divider_chain GDS is")

    def test_digital_pex_citation_rejects_valid_vco_citation(self):
        mp = self.root / MANIFEST
        self.edit(mp, lambda d: d["evidence"].update({"7.digital": d["evidence"]["7.analog"]}))
        self.fails("manifest: 7.digital cites vco", "expected divider_chain")

    def test_digital_pex_fallback_honors_partition_precedence(self):
        mp = self.root / MANIFEST
        self.edit(mp, lambda d: d["evidence"].update({"7": d["evidence"]["7.analog"]}))
        rc, err = self.run_chk()
        self.assertEqual(rc, 0, err)
        self.edit(mp, lambda d: d["evidence"].pop("7.digital"))
        self.fails("manifest: 7 cites vco", "expected divider_chain")
        self.edit(mp, lambda d: d["evidence"].update({"7.digital": None}))
        self.fails("manifest: 7 cites vco", "expected divider_chain")

    def test_digital_pex_fallback_accepts_divider_and_checks_hash(self):
        mp = self.root / MANIFEST
        self.edit(mp, lambda d: d["evidence"].update({"7": d["evidence"].pop("7.digital")}))
        rc, err = self.run_chk()
        self.assertEqual(rc, 0, err)
        self.edit(mp, lambda d: d["evidence"]["7"].update(content_hash=d["evidence"]["7.analog"]["content_hash"]))
        self.fails("manifest: 7 pinned to", "divider_chain GDS is")

    def test_analog_pex_citation_rejects_valid_divider_citation(self):
        mp = self.root / MANIFEST
        self.edit(mp, lambda d: d["evidence"].update({"7.analog": d["evidence"]["7.digital"]}))
        self.fails("manifest: 7.analog cites divider_chain", "expected an analog block")

    def test_divider_pex_fallback_cannot_supply_both_partitions(self):
        mp = self.root / MANIFEST
        self.edit(mp, lambda d: d["evidence"].pop("7.analog"))
        self.edit(mp, lambda d: d["evidence"].update({"7": d["evidence"].pop("7.digital")}))
        self.fails("manifest: 7 cites divider_chain", "expected an analog block")
        self.edit(mp, lambda d: d["evidence"].update({"7.analog": None}))
        self.fails("manifest: 7 cites divider_chain", "expected an analog block")

    def test_analog_pex_fallback_accepts_vco_and_checks_hash(self):
        mp = self.root / MANIFEST
        self.edit(mp, lambda d: d["evidence"].update({"7": d["evidence"].pop("7.analog")}))
        rc, err = self.run_chk()
        self.assertEqual(rc, 0, err)
        self.edit(mp, lambda d: d["evidence"]["7"].update(content_hash=d["evidence"]["7.digital"]["content_hash"]))
        self.fails("manifest: 7 pinned to", "vco GDS is")

    def test_pre_promotion_divider_report_has_stale_leg_hashes(self):
        candidate = self.root / S / "reports/refresh519/candidate-20261221-034901-49a4c45a"
        shutil.copyfile(candidate / "pex.divider_chain.json", self.rep("divider_chain"))
        self.fails("divider_chain: reference_netlist_sha256", "divider_chain: testbench schematic_netlist_sha256")

    def test_cp_export_change_is_stale(self):
        # cp is held to the freshness checks again (#683 retired its entry,
        # as #195 did): a moved cp export fails closed, by hash and by the
        # independent re-flatten compare.
        self.assertNotIn("cp", chk.STALE_PENDING)
        self.make_export_stale("cp")
        self.fails("cp: design export cp.spice sha256", "PEX evidence is stale",
                   "cp: committed schematic leg differs")

    # cp's benches observe the DR-010 dump buffer's tracking (#683): the dump
    # node VDUMP, the held VOUT and their offset beside the output current.
    def drop_row(self, req, name):
        self.edit(self.rep("cp"), lambda d: d.update(
            delta=[r for r in d["delta"] if r["spec_row"] != f"{req}.request.{name}"]))

    def test_cp_tracking_rows_are_required(self):
        report = self.rep("cp")
        original = report.read_bytes()
        for req, names in chk.CP_TRACKING.items():
            for name in names:
                with self.subTest(f"{req}.{name}"):
                    self.drop_row(req, name)
                    self.fails(f"cp: no delta row for {req}.{name}")
                report.write_bytes(original)

    def test_cp_tracking_rejects_conflicting_duplicate_rows(self):
        def duplicate_row(d):
            row = next(r for r in d["delta"] if r["spec_row"] == "cp_up.request.vdump_up_v")
            d["delta"].insert(0, dict(row, extracted_status="fail", extracted_value=None))

        self.edit(self.rep("cp"), duplicate_row)
        self.fails("cp: cp_up.vdump_up_v has 2 delta rows")

    def test_cp_tracking_requires_the_nominal_corner(self):
        self.edit(self.rep("cp"), lambda d: next(
            r for r in d["delta"] if r["spec_row"] == "cp_dn.request.vout_dn_v"
        ).update(corner_id="mos_ss/novdd/125C"))
        self.fails("cp: cp_dn.vout_dn_v corner_id", "mos_tt/novdd/27C")

    def test_cp_tracking_rows_must_be_finite_on_both_legs(self):
        def set_value(req_name, side, value):
            self.edit(self.rep("cp"), lambda d: next(
                r for r in d["delta"] if r["spec_row"] == req_name).update({side: value}))
        report = self.rep("cp")
        original = report.read_bytes()
        for side in ("schematic_value", "extracted_value"):
            for bad in (float("nan"), float("inf"), None, "1.65"):
                with self.subTest(side=side, bad=bad):
                    set_value("cp_up.request.vdump_up_v", side, bad)
                    self.fails("cp: cp_up.vdump_up_v", "not a finite number")
                report.write_bytes(original)

    def test_cp_tracking_rows_must_pass(self):
        self.edit(self.rep("cp"), lambda d: next(
            r for r in d["delta"] if r["spec_row"] == "cp_dn.request.vtrack_dn_v").update(extracted_status="fail"))
        self.fails("cp: cp_dn.vtrack_dn_v status")

    def test_cp_request_must_declare_the_observation(self):
        req = self.root / S / "requests/cp_up.request.json"
        self.edit(req, lambda d: d.update(measurements=[m for m in d["measurements"] if m["name"] == "icp_up_a"]))
        self.fails("cp: request cp_up.request.json measures")

    def test_cp_probe_expression_change_is_stale(self):
        req = self.root / S / "requests/cp_up.request.json"
        self.edit(req, lambda d: next(
            m for m in d["measurements"] if m["name"] == "vdump_up_v"
        ).update(expr="v(vout)"))
        self.fails("cp: cp_up.request.json request_sha256")

    def test_cp_report_must_record_both_request_hashes(self):
        self.edit(self.rep("cp"), lambda d: d["testbenches"][1].pop("request_sha256"))
        self.fails("cp: cp_dn.request.json request_sha256")

    # cp's envelope is bound to the committed bench netlists too (#693): the
    # request hash binds the request and the leg hash the schematic, but an
    # envelope measured on an older tb_cp_up.sp / tb_cp_dn.sp (another VOUT,
    # another bias) used to stay accepted. Each bench is exercised alone with
    # its request and the envelope intact; the untouched copy is the
    # committed evidence, which test_baseline_passes holds to the same check.
    def move_bench_vout(self, req):
        bench = self.root / S / "dut" / f"tb_{req}.sp"
        text = bench.read_text()
        self.assertIn("Vout VOUT 0 dc 1.65", text)
        bench.write_text(text.replace("Vout VOUT 0 dc 1.65", "Vout VOUT 0 dc 1.20", 1))
        return bench

    def test_cp_bench_change_is_stale(self):
        for req in ("cp_up", "cp_dn"):
            with self.subTest(req):
                bench = self.move_bench_vout(req)
                self.fails(f"cp: {req} netlist_sha256", f"tb_{req}.sp", "stale")
                shutil.copy(REPO / S / "dut" / f"tb_{req}.sp", bench)
                rc, err = self.run_chk()
                self.assertEqual(rc, 0, err)

    def test_cp_report_must_record_both_bench_digests(self):
        report = self.rep("cp")
        original = report.read_bytes()
        for i, req in enumerate(("cp_up", "cp_dn")):
            with self.subTest(req):
                self.edit(report, lambda d: d["testbenches"][i].pop("netlist_sha256"))
                self.fails(f"cp: {req} netlist_sha256 missing")
                report.write_bytes(original)

    def test_cp_bench_path_must_be_the_one_its_request_names(self):
        # Another bench under this request's name is not bound evidence,
        # whatever digest travels with it.
        self.edit(self.rep("cp"), lambda d: d["testbenches"][0]["netlist"].update(path=f"{S}/dut/tb_cp_dn.sp"))
        self.fails("cp: cp_up testbench netlist", f"expected the bench its request names ({S}/dut/tb_cp_up.sp)")
        shutil.copy(REPO / S / "reports" / "pex.cp.json", self.rep("cp"))
        self.edit(self.rep("cp"), lambda d: d["testbenches"][1]["netlist"].update(path=f"{S}/dut/elsewhere.sp"))
        self.fails("cp: cp_dn testbench netlist", f"({S}/dut/tb_cp_dn.sp)")

    def test_cp_bench_citation_requires_repo_scope(self):
        report = self.rep("cp")
        original = report.read_bytes()
        for i, req in enumerate(("cp_up", "cp_dn")):
            path = f"{S}/dut/tb_{req}.sp"
            for citation in ({"path": path, "scope": "external"}, {"path": path}, path):
                with self.subTest(req=req, citation=citation):
                    self.edit(report, lambda d: d["testbenches"][i].update(netlist=citation))
                    self.fails(f"cp: {req} testbench netlist", "scope 'repo'")
                report.write_bytes(original)

    def test_cp_bench_target_must_be_inside_repo(self):
        bench = self.root / S / "dut/tb_cp_up.sp"
        with tempfile.TemporaryDirectory() as outside:
            target = Path(outside) / bench.name
            shutil.move(bench, target)
            bench.symlink_to(target)
            self.fails(f"cp: cp_up testbench netlist {S}/dut/tb_cp_up.sp", "resolves outside the repository")

    def test_cp_bench_request_and_citation_must_resolve_to_the_same_file(self):
        signoff = self.root / S
        alternate = self.root / "alternate"
        alternate.mkdir()
        shutil.copytree(signoff / "dut", alternate / "dut")
        shutil.move(signoff / "requests", alternate / "requests")
        (signoff / "requests").symlink_to(alternate / "requests", target_is_directory=True)
        self.fails(f"cp: cp_up testbench netlist {S}/dut/tb_cp_up.sp",
                   "resolves to a different file than its request names")

    def test_cp_bench_digest_of_the_other_bench_is_stale(self):
        report = self.rep("cp")
        dn = json.loads(report.read_text())["testbenches"][1]["netlist_sha256"]
        self.edit(report, lambda d: d["testbenches"][0].update(netlist_sha256=dn))
        self.fails("cp: cp_up netlist_sha256", "tb_cp_up.sp", "stale")

    def test_cp_missing_bench_is_stale(self):
        (self.root / S / "dut/tb_cp_up.sp").unlink()
        self.fails("cp: missing testbench", f"{S}/dut/tb_cp_up.sp")

    def test_cp_request_must_name_its_bench(self):
        req = self.root / S / "requests/cp_dn.request.json"
        self.edit(req, lambda d: d.update(netlist=None))
        self.fails("cp: request cp_dn.request.json names netlist")

    def test_tracking_rows_do_not_extend_to_siblings(self):
        self.edit(self.rep("pfd"), lambda d: d.update(
            delta=[r for r in d["delta"] if r["spec_row"] != "pfd.request.up_avg"]))
        rc, err = self.run_chk()
        self.assertNotIn("dump-buffer tracking observation", err)

    def test_cp_report_on_pre_dr010_gds(self):
        # The pre-#195 envelope's input hash (the source-follower pll_cp).
        self.edit(self.rep("cp"), lambda d: d["provenance"]["input"].update(
            content_hash="sha256:95c64289aabffba79a0eee418c5f2012ef4c04f710bf325124e65fd8b640872c"))
        self.fails("cp: provenance input hash")

    def test_changed_source_export(self):
        src = self.root / "design/sg13cmos5l/netlist/vco.spice"
        src.write_text(src.read_text() + "\n* design edit\n")
        self.fails("vco: design export vco.spice sha256", "PEX evidence is stale")

    def test_hash_only_edit_is_not_enough(self):
        # Change the design for real (alters the flattened output), then "fix" the
        # provenance hash only: the regeneration compare must still fail.
        src = self.root / "design/sg13cmos5l/netlist/pfd.spice"
        txt = src.read_text()
        self.assertIn("w=5u", txt)
        src.write_text(txt.replace("w=5u", "w=6u", 1))
        pp = self.root / S / "leg-provenance.json"
        self.edit(pp, lambda d: d["blocks"]["pfd"].update(source_sha256=chk.sha256_file(src)))
        self.fails("pfd: committed schematic leg differs")

    def test_model_set_mismatch_fails(self):
        # A different device family on one side invalidates the comparison.
        self.edit(self.rep("vco"), lambda d: d.update(model_mismatch={
            "kind": "model_set", "reference_only": ["some_other_fet"], "extracted_only": [],
            "counts": {}, "detail": "x"}))
        self.fails("vco: model_mismatch")

    def test_count_only_with_family_lists_fails(self):
        # Even count_only is only benign when both family lists are empty;
        # a same-name-different-count split that also names families is not
        # finger decomposition.
        self.edit(self.rep("vco"), lambda d: d.update(model_mismatch={
            "kind": "count_only", "reference_only": [], "extracted_only": ["cap_cmomi"],
            "counts": {}, "detail": "x"}))
        self.fails("vco: model_mismatch")

    def test_count_only_finger_split_passes(self):
        # The benign shape lock_detector's envelope carries (issue #157): the
        # m=2 XDW.XC1 cap drawn as two cells; klt lvs reconciles the same
        # split, and the delta rows stay a parasitic comparison.
        self.edit(self.rep("vco"), lambda d: d.update(model_mismatch={
            "kind": "count_only", "reference_only": [], "extracted_only": [],
            "counts": {"reference": {"cap_cmomi": 2}, "extracted": {"cap_cmomi": 3}},
            "detail": "finger/multiplier decomposition"}))
        rc, err = self.run_chk()
        self.assertEqual(rc, 0, err)

    def test_lock_detector_is_gated(self):
        # Promoted from WITHHELD in #157: it is a full BLOCKS member now, so
        # removing its report (or its leg entry) fails like any other block.
        self.rep("lock_detector").unlink()
        self.fails("lock_detector: missing PEX report")
        shutil.copy(REPO / S / "reports" / "pex.lock_detector.json", self.rep("lock_detector"))
        pp = self.root / S / "leg-provenance.json"
        self.edit(pp, lambda d: d["blocks"].pop("lock_detector"))
        self.fails("lock_detector: no entry in leg-provenance.json")

    def test_manifest_citation_hash(self):
        mp = self.root / MANIFEST
        self.edit(mp, lambda d: d["evidence"]["7.analog"].update(content_hash="sha256:" + "1" * 64))
        self.fails("manifest: 7.analog pinned to")

    # record_store.py deduplicates a record by symlinking pll_<block>.gds to
    # ../objects/<sha256 of its bytes> (setUp builds that store); klt then
    # records the resolved path as layout.path (#646). The gate accepts the
    # record's own path or exactly that verified store object -- nothing else.
    def object_path(self, b="divider_chain"):
        return (self.root / self.records[b] / f"pll_{b}.gds").resolve().relative_to(self.root).as_posix()

    def test_object_store_path_passes(self):
        obj = self.object_path()
        self.edit(self.rep("divider_chain"), lambda d: d["layout"].update(path=obj))
        rc, err = self.run_chk()
        self.assertEqual(rc, 0, err)

    def test_own_gds_path_passes_alongside_store_symlink(self):
        for b in chk.BLOCKS:
            self.edit(self.rep(b), lambda d: d["layout"].update(
                path=f"{self.records[b]}/pll_{b}.gds"))
        rc, err = self.run_chk()
        self.assertEqual(rc, 0, err)

    def test_other_block_object_path_fails(self):
        p = self.object_path("pfd")
        self.edit(self.rep("divider_chain"), lambda d: d["layout"].update(path=p))
        self.fails("divider_chain: layout.path", "expected one of")

    def test_arbitrary_object_name_fails(self):
        p = self.object_path()
        self.edit(self.rep("divider_chain"), lambda d: d["layout"].update(
            path=p[:-1] + ("0" if p[-1] != "0" else "1")))
        self.fails("divider_chain: layout.path")

    def test_arbitrary_path_fails(self):
        p = f"{REC.parent}/elsewhere/pll_divider_chain.gds"
        self.edit(self.rep("divider_chain"), lambda d: d["layout"].update(path=p))
        self.fails("divider_chain: layout.path")

    def test_store_outside_record_tree_fails(self):
        # All GDS links still resolve to the correct bytes through the store alias.
        store = self.root / REC.parent / "objects"
        foreign = self.root / "layout/other-pll/reports/objects"
        foreign.parent.mkdir(parents=True)
        store.rename(foreign)
        store.symlink_to(foreign, target_is_directory=True)
        p = self.object_path()
        self.assertEqual((self.root / p).parent, foreign)
        self.assertTrue((self.root / p).is_file())
        self.edit(self.rep("divider_chain"), lambda d: d["layout"].update(path=p))
        self.fails("divider_chain: layout.path")

    def test_object_store_path_keeps_hash_check(self):
        # A verified path does not excuse a stale recorded hash.
        p = self.object_path()
        self.edit(self.rep("divider_chain"), lambda d: (d["layout"].update(path=p),
                                                        d["provenance"]["input"].update(
                                                            content_hash="sha256:" + "2" * 64)))
        self.fails("divider_chain: provenance input hash")


if __name__ == "__main__":
    unittest.main()
