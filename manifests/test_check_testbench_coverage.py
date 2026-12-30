"""Negative tests for check_testbench_coverage.py, on temporary copies only.

Run from the repo root: python3 manifests/test_check_testbench_coverage.py
The committed sim/ tree is never modified.
"""
import contextlib
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "characterization"))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "sim" / "tools"))
import addendum  # noqa: E402
import check_records as cr  # noqa: E402
import check_testbench_coverage as chk  # noqa: E402
import cold_start as cs  # noqa: E402

PIN = "f7bca32694fe3d58be0cc7d9df4b9f5db7161a14"
OLD = "607e18d4bd9214a52575c194b4181ef449f9252f"
SLUG = "sg13cmos5l-vco-kvco-table"
GOOD = f"- **Tooling**: `ngspice-46`, PDK revision `{PIN}`.\n"
BAD = "- **Tooling**: `ngspice-46`, installed `~/share/pdk/ihp-sg13cmos5l`.\n"


class CovBase(unittest.TestCase):
    """Temporary sim/ tree fixture shared by every test class; defines no tests."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.sim = self.tmp / "sim"
        self.sim.mkdir()
        shutil.copy("sim/README.md", self.sim / "README.md")
        _, index, errors = chk.parse_readme(self.sim)
        self.assertEqual(errors, [])
        for path in index:
            slug = path.split("/", 1)[0]
            (self.sim / slug / "records").mkdir(parents=True, exist_ok=True)
            ep = self.sim / path
            ep.parent.mkdir(parents=True, exist_ok=True)
            ep.write_text("#!/bin/sh\n")
            ep.chmod(0o755)
        self.recs = {}
        for rec in Path("sim").glob("*/records/RECORD-*.md"):
            dst = self.sim / rec.relative_to("sim")
            shutil.copy(rec, dst)
        # Every committed addendum: the fixture starts from a passing tree.
        for add in Path("sim").glob("*/records/ADDENDUM-*.md"):
            shutil.copy(add, self.sim / add.relative_to("sim"))
        # The coverage gate tests presence here. klt hashes the real sources.
        for sources in chk.REPLAY_SOURCES.values():
            for source in sources:
                target = self.sim / source
                target.parent.mkdir(parents=True, exist_ok=True)
                target.touch()
        self.man = self.tmp / "m.json"
        self.man.write_text(json.dumps({"evidence": {}}))
        self.tier = self.tmp / "t.json"
        self.set_tier("unmet")
        self.saved = dict(chk.KNOWN_DEFECTS)

    def tearDown(self):
        chk.KNOWN_DEFECTS.clear()
        chk.KNOWN_DEFECTS.update(self.saved)
        shutil.rmtree(self.tmp)

    def set_tier(self, status):
        self.tier.write_text(json.dumps({"items": [{"id": 9, "status": status}]}))

    def run_main(self):
        rc, _, err = self.run_capture()
        return rc, err

    def run_capture(self):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = chk.main(["--sim", str(self.sim), "--manifest", str(self.man),
                           "--tier-report", str(self.tier)])
        return rc, out.getvalue(), err.getvalue()

    def drop_association(self, rel):
        """Remove the committed recovered/superseded addendum(s) for `rel`."""
        removed = []
        for add in (self.sim / rel).parent.glob("ADDENDUM-*.md"):
            fields = addendum.parse(add.read_text())
            if ("FOR", rel) in fields and (("KIND", "recovered") in fields
                                           or ("KIND", "superseded") in fields):
                add.unlink()
                removed.append(add)
        return removed

    def new_record(self, body, slug=SLUG, name="RECORD-099-new.md"):
        p = self.sim / slug / "records" / name
        p.write_text(body)
        return p


class Cov(CovBase):
    def test_committed_tree(self):
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(chk.main([]), 0)

    def test_pass_on_copy(self):
        self.assertEqual(self.run_main()[0], 0)

    def test_new_record_missing_pdk_revision_fails(self):
        self.new_record(BAD)
        rc, err = self.run_main()
        self.assertEqual(rc, 1)
        self.assertIn("RECORD-099-new.md: no PDK revision", err)

    def test_new_record_with_pinned_revision_passes(self):
        self.new_record(GOOD)
        self.assertEqual(self.run_main()[0], 0)

    def test_new_record_missing_tool_version_fails(self):
        self.new_record(f"PDK revision {PIN}\n")
        rc, err = self.run_main()
        self.assertEqual(rc, 1)
        self.assertIn("no tool version", err)

    def test_discrepant_revision_fails(self):
        self.new_record("ngspice-46, PDK revision `" + "a" * 40 + "`\n")
        rc, err = self.run_main()
        self.assertEqual(rc, 1)
        self.assertIn("DISCREPANCY", err)

    def test_unindexed_bench_fails(self):
        (self.sim / "sg13cmos5l-new-bench" / "records").mkdir(parents=True)
        rc, err = self.run_main()
        self.assertEqual(rc, 1)
        self.assertIn("not in the sim/README.md bench index", err)

    def test_indexed_bench_without_dir_fails(self):
        shutil.rmtree(self.sim / SLUG)
        rc, err = self.run_main()
        self.assertEqual(rc, 1)
        self.assertIn("no sim/" + SLUG, err)

    def test_missing_entry_fails(self):
        (self.sim / SLUG / "testbench" / "run.sh").unlink()
        rc, err = self.run_main()
        self.assertEqual(rc, 1)
        self.assertIn("does not exist", err)

    def test_non_executable_entry_fails(self):
        (self.sim / SLUG / "testbench" / "run.sh").chmod(0o644)
        rc, err = self.run_main()
        self.assertEqual(rc, 1)
        self.assertIn("not executable", err)

    def test_undocumented_invocation_fails(self):
        p = self.sim / "README.md"
        p.write_text(p.read_text().replace(f"sim/{SLUG}/testbench/run.sh", "TODO", 1))
        rc, err = self.run_main()
        self.assertEqual(rc, 1)
        self.assertIn("does not document entry point", err)

    def test_missing_audited_replay_fails_with_primary_bench_still_shipped(self):
        for entry in chk.REPLAY_SOURCES:
            with self.subTest(entry=entry):
                ep = self.sim / entry
                ep.unlink()
                rc, err = self.run_main()
                self.assertEqual(rc, 1)
                self.assertIn(f"{entry}: entry point does not exist", err)
                ep.touch()

    def record002_inventory_entry(self):
        inventory = json.loads(self.write_inventory().read_text())
        return next(bench for bench in inventory["testbenches"]
                    if bench["path"].endswith("/replay_record002.py"))

    def test_record002_inventory_covers_each_archived_unit(self):
        replay = self.record002_inventory_entry()
        rerun = Path(replay["path"]).parent / "rerun"
        sources = set(replay["sources"])
        for request, output in (("probe.request.json", "out-probe"), ("rerun.request.json", "out")):
            out = rerun / output
            decks = json.loads((rerun / request).read_text())["decks"]
            units = json.loads((out / "report.json").read_text())["units"]
            required = {rerun / request, out / "report.json"}
            for deck in decks:
                required.add(out / deck["id"] / (".klt-expanded-" + Path(deck["deck"]).name))
            for unit in units:
                required.update((out / unit["id"] / "unit.json", out / unit["stdout"]))
            self.assertEqual({p.as_posix() for p in required} - sources, set())

    def test_record002_missing_archive_input_fails_coverage(self):
        replay = self.record002_inventory_entry()
        grid = "sg13g2-vco-kvco-table/testbench/rerun/out/typ_b00_v1p5"
        probe = "sg13cmos5l-postlayout-pex-pvt/rerun325/pdk-probe"
        for source in (f"{grid}/stdout.bin", f"{probe}/probe.out"):
            with self.subTest(source=source):
                self.assertIn(f"sim/{source}", replay["sources"])
                target = self.sim / source
                target.unlink()
                rc, err = self.run_main()
                self.assertEqual(rc, 1)
                self.assertIn(f"missing replay source {source}", err)
                target.touch()

    def test_audited_replay_cannot_disappear_from_index(self):
        readme = self.sim / "README.md"
        original = readme.read_text()
        for entry in chk.REPLAY_SOURCES:
            with self.subTest(entry=entry):
                name = entry.rsplit("/", 1)[1]
                readme.write_text("".join(
                    row for row in original.splitlines(keepends=True)
                    if not (row.startswith("|") and name in row)))
                rc, err = self.run_main()
                self.assertEqual(rc, 1)
                self.assertIn(f"{entry}: audited replay missing", err)

    def test_duplicate_path_with_different_invocation_fails(self):
        readme = self.sim / "README.md"
        # The old path-keyed inventory comparison silently dropped this row.
        entry = "sim/sg13cmos5l-lock-detector-window/testbench/run_batch.sh"
        original = next(line for line in readme.read_text().splitlines() if f"`{entry}`" in line)
        nominal = original.replace(f"`{entry}`", f"`NOMINAL_ONLY=1 {entry}`")
        readme.write_text(readme.read_text().replace(original, f"{nominal}\n{original}"))
        rc, err = self.run_main()
        self.assertEqual(rc, 1)
        self.assertIn("run_batch.sh: duplicate bench index entry point", err)

    def test_invalid_shell_invocation_fails(self):
        readme = self.sim / "README.md"
        readme.write_text(readme.read_text().replace(f"sim/{SLUG}/testbench/run.sh`",
                                                     f"sim/{SLUG}/testbench/run.sh &&`"))
        rc, err = self.run_main()
        self.assertEqual(rc, 1)
        self.assertIn("invalid Bash invocation", err)

    def test_missing_cold_start_fails(self):
        p = self.sim / "README.md"
        p.write_text(p.read_text().replace("## Cold start", "## Warm start"))
        rc, err = self.run_main()
        self.assertEqual(rc, 1)
        self.assertIn('has no "## Cold start" section', err)

    def test_duplicate_cold_start_heading_fails(self):
        p = self.sim / "README.md"
        p.write_text("<!--\n## Cold start\n-->\n\n" + p.read_text())
        rc, err = self.run_main()
        self.assertEqual(rc, 1)
        self.assertIn('has 2 "## Cold start" headings, expected exactly one', err)
        self.assertNotIn("has no", err)

    def test_inline_cold_start_mention_preserves_pins_and_bench_index(self):
        p = self.sim / "README.md"
        expected = chk.parse_readme(self.sim)
        p.write_text("See `## Cold start` for pins.\n\n" + p.read_text())
        self.assertEqual(chk.parse_readme(self.sim), expected)

    def test_pins_are_read_by_the_shared_cold_start_reader(self):
        # #686: the gate and the pinned-PDK staging helper read the same
        # Cold start pins through sim/tools/cold_start.py.
        pins, _, errs = chk.parse_readme(self.sim)
        self.assertEqual((errs, pins), ([], cs.read_pins(self.sim / "README.md")))
        self.assertEqual(sorted(pins), ["ihp-sg13cmos5l", "ihp-sg13g2"])

    def test_pin_line_outside_the_cold_start_section_is_not_a_pin(self):
        inside, outside = "c" * 40, "d" * 40
        (self.sim / "README.md").write_text(
            f"PDK-PIN ihp-sg13g2 {outside}\n"
            "\n## Cold start\n"
            f"\nPDK-PIN ihp-sg13g2 {inside}\n"
            "\n## Next section\n"
            f"\nPDK-PIN ihp-sg13g2 {outside}\n")
        self.assertEqual(chk.parse_readme(self.sim), ({"ihp-sg13g2": inside}, {}, []))

    def test_stale_known_defect_fails(self):
        rec = next(iter(chk.KNOWN_DEFECTS))
        (self.sim / rec).write_text(GOOD)
        rc, err = self.run_main()
        self.assertEqual(rc, 1)
        self.assertIn("stale entry", err)

    def test_removed_association_fails_on_the_unresolved_original(self):
        """#218: fail closed with item 9 uncited and the original grandfathered."""
        self.assertEqual(self.run_main()[0], 0)
        rel = next(iter(chk.KNOWN_DEFECTS))
        self.assertEqual(len(self.drop_association(rel)), 1)
        rc, err = self.run_main()
        self.assertEqual(rc, 1)
        problems = [line for line in err.splitlines() if line.startswith("  - ")]
        self.assertEqual(len(problems), 1, err)
        self.assertIn(f"{rel}: unresolved grandfathered record", problems[0])

    def test_met_with_open_defects_fails(self):
        self.drop_association(next(iter(chk.KNOWN_DEFECTS)))
        self.set_tier("met")
        rc, err = self.run_main()
        self.assertEqual(rc, 1)
        self.assertIn("grades item 9 met", err)

    def write_inventory(self):
        (self.tmp / "inventories").mkdir(exist_ok=True)
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(chk.main(["--sim", str(self.sim), "--manifest", str(self.man),
                                       "--write-inventory"]), 0)
        return self.tmp / "inventories" / "item-9.json"

    def test_cited_item9_needs_an_inventory_matching_the_cold_start_section(self):
        self.man.write_text(json.dumps({"evidence": {"9.analog": {"file": "x"}}}))
        rc, err = self.run_main()
        self.assertEqual(rc, 1)
        self.assertIn("inventory", err)

    def test_inventory_drift_fails_even_with_item9_uncited(self):
        inv = self.write_inventory()
        data = json.loads(inv.read_text())
        rc, err = self.run_main()
        self.assertEqual(rc, 0, err)
        for edit, expected in (
                (lambda d: d["testbenches"].pop(), "bench index"),
                (lambda d: d["testbenches"].insert(0, d["testbenches"][0]), "bench index"),
                (lambda d: d["testbenches"][0]["cold_start"].update(documented_argv=["x"]),
                 "bench index"),
                (lambda d: d["pins"]["pdk"].update(revision="x"), "'pins'")):
            bad = json.loads(json.dumps(data))
            edit(bad)
            inv.write_text(json.dumps(bad))
            rc, err = self.run_main()
            self.assertEqual(rc, 1)
            self.assertIn(expected, err)

    def test_documented_offline_replay_is_runnable(self):
        data = json.loads(self.write_inventory().read_text())
        replay = next(bench for bench in data["testbenches"] if bench["path"].endswith("run_tbr.py"))
        argv = replay["cold_start"]["documented_argv"]
        result = subprocess.run(argv, capture_output=True, text=True,
                                env={**os.environ, "TMPDIR": str(self.tmp)})
        self.assertEqual(result.returncode, 0, result.stderr)
        original = Path("sim/sg13g2-lock-detector-ratio/corners/trips_pfd_bounded.csv")
        reduced, = self.tmp.glob("*/bounded.csv")
        self.assertEqual(reduced.read_bytes(), original.read_bytes())

    def test_live_tree_has_nothing_unresolved_or_withheld(self):
        rc, out, err = self.run_capture()
        self.assertEqual(rc, 0, err)
        self.assertIn("37 grandfathered records, 0 unresolved associations, "
                      "0 withheld replacement", out)

    def test_withheld_replacement_blocks_citations_and_met_rows(self):
        patch = mock.patch.dict(chk.WITHHELD_REPLACEMENTS,
                                {next(iter(chk.KNOWN_DEFECTS)): "unaudited evidence"})
        patch.start()
        self.addCleanup(patch.stop)
        self.write_inventory()
        rc, out, err = self.run_capture()
        self.assertEqual(rc, 0, err)
        self.assertIn("1 withheld replacement", out)
        self.assertIn("unaudited evidence", out)
        self.man.write_text(json.dumps({"evidence": {"9.analog": {"file": "x"}}}))
        rc, err = self.run_main()
        self.assertEqual(rc, 1)
        self.assertIn("item 9 must stay uncited and unmet", err)
        self.man.write_text(json.dumps({"evidence": {}}))
        self.set_tier("met")
        rc, err = self.run_main()
        self.assertEqual(rc, 1)
        self.assertIn("item 9 must stay uncited and unmet", err)

    def test_manifest_citing_item9_with_open_defects_fails(self):
        self.drop_association(next(iter(chk.KNOWN_DEFECTS)))
        self.man.write_text(json.dumps({"evidence": {"9.analog": {"file": "x"}}}))
        rc, err = self.run_main()
        self.assertEqual(rc, 1)
        self.assertIn("cites item 9", err)

    def test_unknown_pin_fails_once_nothing_grandfathered(self):
        # The committed README pins every tree (issue #210), so put an
        # UNKNOWN pin into the temporary copy to exercise the check.
        p = self.sim / "README.md"
        text, n = re.subn(r"^PDK-PIN ihp-sg13g2 \S+$", "PDK-PIN ihp-sg13g2 UNKNOWN",
                          p.read_text(), flags=re.M)
        self.assertEqual(n, 1)
        p.write_text(text)
        chk.KNOWN_DEFECTS.clear()
        for rec in self.sim.glob("*/records/RECORD-*.md"):
            rec.write_text(f"ngspice-46\nPDK ihp-sg13cmos5l revision {PIN}\n"
                           f"PDK ihp-sg13g2 revision {PIN_G2}\n")
        for mark in self.sim.glob("*/records/ADDENDUM-*.md"):
            mark.unlink()
        rc, err = self.run_main()
        self.assertEqual(rc, 1)
        self.assertIn("UNKNOWN", err)


SG = "sg13g2-vco-kvco-table"
REV2 = "b" * 40


class AddendaBase(CovBase):
    """Addendum/rerun helpers for Addenda and NoteAddenda; defines no tests."""

    def orig(self, slug=SLUG):
        p = sorted((self.sim / slug / "records").glob("RECORD-*.md"))[0]  # the grandfathered original, not a later rerun
        rel = p.relative_to(self.sim).as_posix()
        self.drop_association(rel)  # the test supplies its own
        return p, rel

    def addendum(self, rel, kind="recovered", name="ADDENDUM-001-x.md", **kw):
        p = self.sim / rel
        f = {"FOR": rel, "KIND": kind, "SHA256": hashlib.sha256(p.read_bytes()).hexdigest(),
             "EVIDENCE": "host checkout log"}
        if kind == "recovered":
            f.update({"TOOL": "ngspice-46"})
        f.update(kw)
        lines = [f"ADDENDUM-{k}: {v}" for k, v in f.items() if v is not None]
        if kind == "recovered" and "PDK" not in kw:
            lines.append(f"ADDENDUM-PDK: {tree_for(rel)} {PIN}")
        if "PDK" in kw:
            lines = [l for l in lines if not l.startswith("ADDENDUM-PDK: None")]
        (self.sim / rel).parent.joinpath(name).write_text("\n".join(lines) + "\n")

    def rerun(self, rel, body=None, name="RECORD-098-rerun.md"):
        body = body or f"Supersedes {Path(rel).name}.\n{GOOD}"
        return self.new_record(body, name=name).relative_to(self.sim).as_posix()

    def citing(self, *cites, slug=SLUG):
        """Rewrite the temporary original to cite the PDK revisions `cites`
        and no tool version, so it still needs a recovered addendum."""
        p, rel = self.orig(slug)
        p.write_text("".join(f"{c}\n" for c in cites))
        return p, rel

    def recovered(self, rel, *pdk):
        """A recovered addendum for `rel`, one ADDENDUM-PDK line per (tree, revision) pair."""
        self.addendum(rel, PDK=None)
        a = (self.sim / rel).parent / "ADDENDUM-001-x.md"
        a.write_text(a.read_text() + "".join(f"ADDENDUM-PDK: {t} {r}\n" for t, r in pdk))


QUALIFIED = (f"PDK ihp-sg13cmos5l revision {PIN}", f"ihp-sg13cmos5l {PIN}")


class Addenda(AddendaBase):
    def test_recovered_resolves_and_original_untouched(self):
        p, rel = self.orig()
        before = p.read_bytes()
        self.addendum(rel)
        rc, err = self.run_main()
        self.assertEqual(rc, 0, err)
        self.assertEqual(p.read_bytes(), before)

    def test_recovered_differing_from_pin_is_retained(self):
        p, rel = self.orig()
        self.addendum(rel, PDK=None)
        a = p.parent / "ADDENDUM-001-x.md"
        a.write_text(a.read_text() + f"ADDENDUM-PDK: ihp-sg13cmos5l {REV2}\n")
        a.write_text("\n".join(l for l in a.read_text().splitlines()
                               if PIN not in l) + "\n")
        self.assertEqual(self.run_main()[0], 0)

    def test_mixed_pdk_ok_and_contradiction_fails(self):
        p, rel = self.orig()
        self.addendum(rel)
        a = p.parent / "ADDENDUM-001-x.md"
        base = a.read_text()
        a.write_text(base + f"ADDENDUM-PDK: ihp-sg13g2 {REV2}\n")
        self.assertEqual(self.run_main()[0], 0)
        a.write_text(base + f"ADDENDUM-PDK: ihp-sg13cmos5l {REV2}\n")
        rc, err = self.run_main()
        self.assertEqual(rc, 1)
        self.assertIn("contradictory", err)

    def test_wrong_tree_and_short_revision_fail(self):
        p, rel = self.orig()
        self.addendum(rel, PDK=None)
        a = p.parent / "ADDENDUM-001-x.md"
        a.write_text(a.read_text() + f"ADDENDUM-PDK: ihp-sg13zz {PIN}\n")
        rc, err = self.run_main()
        self.assertIn("unknown PDK tree", err)
        a.write_text(a.read_text().replace(f"ihp-sg13zz {PIN}", "ihp-sg13g2 abc123"))
        rc, err = self.run_main()
        self.assertEqual(rc, 1)
        self.assertIn("40-hex", err)

    def test_missing_tool_fails(self):
        p, rel = self.orig()
        self.addendum(rel, TOOL="")
        rc, err = self.run_main()
        self.assertEqual(rc, 1)
        self.assertIn("no tool version", err)

    def test_missing_evidence_fails(self):
        p, rel = self.orig()
        self.addendum(rel, EVIDENCE="")
        rc, err = self.run_main()
        self.assertEqual(rc, 1)
        self.assertIn("missing ADDENDUM-EVIDENCE", err)

    def test_hash_mismatch_fails(self):
        p, rel = self.orig()
        self.addendum(rel, SHA256="0" * 64)
        rc, err = self.run_main()
        self.assertEqual(rc, 1)
        self.assertIn("SHA256", err)

    def test_dangling_and_cross_bench_for_fail(self):
        p, rel = self.orig()
        self.addendum(rel, FOR=f"{SLUG}/records/RECORD-777-none.md")
        rc, err = self.run_main()
        self.assertIn("dangling ADDENDUM-FOR", err)
        _, other = self.orig(SG)
        self.addendum(rel, FOR=other)
        rc, err = self.run_main()
        self.assertEqual(rc, 1)
        self.assertIn("not a record in the same bench", err)

    def test_unresolved_original_stays_open_and_item9_stays_unmet(self):
        p, rel = self.orig()
        self.addendum(rel, TOOL="")
        self.set_tier("met")
        self.assertEqual(self.run_main()[0], 1)

    def test_premature_item9_evidence_with_partial_resolution_fails(self):
        p, rel = self.orig()
        self.addendum(rel)
        self.drop_association(list(chk.KNOWN_DEFECTS)[-1])
        self.man.write_text(json.dumps({"evidence": {"9.analog": {"file": "x"}}}))
        rc, err = self.run_main()
        self.assertEqual(rc, 1)
        self.assertIn("cites item 9", err)

    def test_addendum_for_passing_record_fails(self):
        p, rel = self.orig()
        new = self.new_record(GOOD)
        self.addendum(new.relative_to(self.sim).as_posix())
        rc, err = self.run_main()
        self.assertEqual(rc, 1)
        self.assertIn("no provenance defect", err)

    def test_duplicate_addenda_fail(self):
        p, rel = self.orig()
        self.addendum(rel)
        self.addendum(rel, name="ADDENDUM-002-y.md")
        rc, err = self.run_main()
        self.assertEqual(rc, 1)
        self.assertIn("more than one addendum", err)

    def test_superseding_rerun_resolves(self):
        p, rel = self.orig()
        rr = self.rerun(rel)
        self.addendum(rel, "superseded", RERUN=rr)
        rc, err = self.run_main()
        self.assertEqual(rc, 0, err)

    def test_non_markdown_rerun_fails_markdown_rerun_resolves(self):
        p, rel = self.orig()
        body = f"Supersedes {Path(rel).name}.\n{GOOD}"
        rr = self.rerun(rel, body=body, name="RECORD-098-rerun.txt")
        self.addendum(rel, "superseded", RERUN=rr)
        rc, err = self.run_main()
        self.assertEqual(rc, 1)
        self.assertIn("dangling ADDENDUM-RERUN", err)
        rr = self.rerun(rel, body=body)
        self.addendum(rel, "superseded", RERUN=rr)
        rc, err = self.run_main()
        self.assertEqual(rc, 0, err)

    def test_superseded_must_not_assert_old_environment(self):
        p, rel = self.orig()
        rr = self.rerun(rel)
        self.addendum(rel, "superseded", RERUN=rr, TOOL="ngspice-46")
        rc, err = self.run_main()
        self.assertEqual(rc, 1)
        self.assertIn("does not prove the old environment", err)

    def test_unrelated_rerun_fails(self):
        p, rel = self.orig()
        rr = self.rerun(rel, body=GOOD)
        self.addendum(rel, "superseded", RERUN=rr)
        rc, err = self.run_main()
        self.assertEqual(rc, 1)
        self.assertIn("unrelated", err)

    def test_rerun_dangling_cross_bench_self_fail(self):
        p, rel = self.orig()
        self.addendum(rel, "superseded", RERUN=f"{SLUG}/records/RECORD-777-x.md")
        self.assertIn("dangling ADDENDUM-RERUN", self.run_main()[1])
        _, other = self.orig(SG)
        self.addendum(rel, "superseded", RERUN=other)
        self.assertIn("same bench", self.run_main()[1])
        self.addendum(rel, "superseded", RERUN=rel)
        self.assertIn("supersede itself", self.run_main()[1])

    def test_rerun_with_bad_provenance_fails(self):
        p, rel = self.orig()
        rr = self.rerun(rel, body=f"Supersedes {Path(rel).name}.\n{BAD}")
        self.addendum(rel, "superseded", RERUN=rr)
        rc, err = self.run_main()
        self.assertEqual(rc, 1)
        self.assertIn("is itself unresolved", err)

    def test_cyclic_supersession_fails(self):
        p, rel = self.orig()
        a = self.new_record(f"x {Path(rel).name}\n{BAD}", name="RECORD-097-a.md")
        ra = a.relative_to(self.sim).as_posix()
        with p.open("a") as f:  # temp copy only: make the back-reference resolvable
            f.write("\nsee RECORD-097-a.md\n")
        # original -> a -> original
        self.addendum(rel, "superseded", RERUN=ra)
        self.addendum(ra, "superseded", RERUN=rel, name="ADDENDUM-002-y.md")
        rc, err = self.run_main()
        self.assertEqual(rc, 1)
        self.assertIn("cyclic", err)

    def test_sg13g2_tree_recovery(self):
        p, rel = self.orig(SG)
        self.addendum(rel, PDK=None)
        a = p.parent / "ADDENDUM-001-x.md"
        a.write_text(a.read_text() + f"ADDENDUM-PDK: ihp-sg13g2 {REV2}\n")
        self.assertEqual(self.run_main()[0], 0)

    def test_recovered_contradicting_qualified_citation_fails_in_both_forms(self):
        for cite in QUALIFIED:
            with self.subTest(citation=cite):
                _, rel = self.citing(cite)
                self.recovered(rel, ("ihp-sg13cmos5l", REV2))
                rc, err = self.run_main()
                self.assertEqual(rc, 1)
                self.assertIn(f"contradicts revision(s) ['{PIN} (ihp-sg13cmos5l)'] cited by {rel}", err)

    def test_recovered_matching_qualified_citation_passes_in_both_forms(self):
        for cite in QUALIFIED:
            with self.subTest(citation=cite):
                _, rel = self.citing(cite)
                self.recovered(rel, ("ihp-sg13cmos5l", PIN))
                rc, err = self.run_main()
                self.assertEqual(rc, 0, err)

    def test_qualified_citation_is_answered_only_by_its_own_tree(self):
        for cite in QUALIFIED:
            with self.subTest(citation=cite):
                _, rel = self.citing(cite)
                self.recovered(rel, ("ihp-sg13g2", PIN))
                rc, err = self.run_main()
                self.assertEqual(rc, 1)
                self.assertIn(f"contradicts revision(s) ['{PIN} (ihp-sg13cmos5l)'] cited by {rel}", err)
                self.recovered(rel, ("ihp-sg13cmos5l", PIN))
                self.assertEqual(self.run_main()[0], 0)

    def test_mixed_tree_citations_are_checked_per_tree(self):
        _, rel = self.citing(f"PDK ihp-sg13cmos5l revision {PIN}", f"ihp-sg13g2 {PIN_G2}")
        self.recovered(rel, ("ihp-sg13cmos5l", PIN), ("ihp-sg13g2", PIN_G2))
        rc, err = self.run_main()
        self.assertEqual(rc, 0, err)
        self.recovered(rel, ("ihp-sg13cmos5l", REV2), ("ihp-sg13g2", PIN_G2))
        rc, err = self.run_main()
        self.assertEqual(rc, 1)
        self.assertIn(f"contradicts revision(s) ['{PIN} (ihp-sg13cmos5l)'] cited by {rel}", err)

    def test_qualified_citation_follows_the_prefix_rule(self):
        _, rel = self.citing(f"ihp-sg13cmos5l {PIN[:12]}")
        self.recovered(rel, ("ihp-sg13cmos5l", PIN))
        self.assertEqual(self.run_main()[0], 0)
        _, rel = self.citing(f"PDK ihp-sg13cmos5l revision {REV2[:12]}")
        self.recovered(rel, ("ihp-sg13cmos5l", PIN))
        rc, err = self.run_main()
        self.assertEqual(rc, 1)
        self.assertIn(f"contradicts revision(s) ['{REV2[:12]} (ihp-sg13cmos5l)'] cited by {rel}", err)

    def test_unqualified_citation_is_checked_against_all_recovered_revisions(self):
        _, rel = self.citing(f"PDK revision {PIN}")
        self.recovered(rel, ("ihp-sg13cmos5l", REV2), ("ihp-sg13g2", PIN))
        rc, err = self.run_main()
        self.assertEqual(rc, 0, err)
        self.recovered(rel, ("ihp-sg13cmos5l", REV2))
        rc, err = self.run_main()
        self.assertEqual(rc, 1)
        self.assertIn(f"contradicts revision(s) ['{PIN}'] cited by {rel}", err)


class NoteAddenda(AddendaBase):
    """ADDENDUM-KIND: note -- annotation only (issue #398): never resolves a
    defect, may target a defect-free record, never collides with a
    provenance addendum, and fails closed on bad hash / dangling or
    cross-bench target / forbidden PDK/TOOL/RERUN."""

    def test_note_on_clean_record_passes(self):
        new = self.new_record(GOOD)  # defect-free target, like RECORD-007
        self.addendum(new.relative_to(self.sim).as_posix(), "note")
        rc, err = self.run_main()
        self.assertEqual(rc, 0, err)

    def test_note_alongside_provenance_addendum_no_collision(self):
        p, rel = self.orig()
        self.addendum(rel)  # recovered: takes assocs[rel]
        self.addendum(rel, "note", name="ADDENDUM-009-note.md")
        rc, err = self.run_main()
        self.assertEqual(rc, 0, err)

    def test_note_does_not_resolve_grandfathered_defect(self):
        p, rel = self.orig()
        self.addendum(rel, "note")
        self.set_tier("met")  # an unresolved defect must still block item 9
        rc, err = self.run_main()
        self.assertEqual(rc, 1)
        self.assertIn("grades item 9 met", err)

    def test_note_bad_hash_fails(self):
        p, rel = self.orig()
        self.addendum(rel, "note", SHA256="0" * 64)
        rc, err = self.run_main()
        self.assertEqual(rc, 1)
        self.assertIn("SHA256", err)

    def test_note_one_character_evidence_passes(self):
        _, rel = self.orig()
        self.addendum(rel)  # the note alone resolves nothing
        self.addendum(rel, "note", name="ADDENDUM-009-note.md", EVIDENCE="x")
        rc, err = self.run_main()
        self.assertEqual(rc, 0, err)

    def test_note_dangling_and_cross_bench_for_fail(self):
        p, rel = self.orig()
        self.addendum(rel, "note", FOR=f"{SLUG}/records/RECORD-777-none.md")
        self.assertIn("dangling ADDENDUM-FOR", self.run_main()[1])
        _, other = self.orig(SG)
        self.addendum(rel, "note", FOR=other)
        rc, err = self.run_main()
        self.assertEqual(rc, 1)
        self.assertIn("not a record in the same bench", err)

    def test_note_forbidden_pdk_and_tool_fail(self):
        p, rel = self.orig()
        self.addendum(rel, "note", PDK=f"{tree_for(rel)} {PIN}", TOOL="ngspice-46")
        rc, err = self.run_main()
        self.assertEqual(rc, 1)
        self.assertIn("note addendum must not assert PDK provenance", err)
        self.assertIn("note addendum must not assert a tool version", err)

    def test_note_forbidden_rerun_fails(self):
        p, rel = self.orig()
        rr = self.rerun(rel)
        self.addendum(rel, "note", RERUN=rr)
        rc, err = self.run_main()
        self.assertEqual(rc, 1)
        self.assertIn("note addendum must not name a rerun", err)


class OldRevision(AddendaBase):
    """ADDENDUM-KIND: old-revision (issue #731): a record that cites a former
    pin (OLD here, the `ihp-sg13cmos5l` pin before #731 moved it to PIN). The
    mark names that cited revision per tree; the gate reports the citation as old-revision instead
    of failing it, and changes nothing else about the record."""

    def old_record(self, body, name="RECORD-099-old.md", slug=SLUG, **kw):
        """A new record and an old-revision mark naming the old cmos5l revision."""
        rel = self.new_record(body, slug=slug, name=name).relative_to(self.sim).as_posix()
        kw.setdefault("name", f"ADDENDUM-099-mark-{Path(name).stem}.md")
        kw.setdefault("PDK", f"ihp-sg13cmos5l {OLD}")
        self.addendum(rel, "old-revision", **kw)
        return rel

    def test_committed_readme_pins_the_new_revision_and_leaves_the_other_tree_alone(self):
        pins, _, errs = chk.parse_readme(Path("sim"))
        self.assertEqual(errs, [])
        self.assertEqual(pins, {"ihp-sg13cmos5l": PIN, "ihp-sg13g2": PIN_G2})

    def assert_mark_inventory(self, sim, text):
        _, marks, errors = chk.load_associations(sim, chk.benches(sim))
        self.assertEqual(errors, [])
        self.assertTrue(marks)
        expected = {(rel, mark["addendum"]) for rel, mark in marks.items()}
        # One record can report several citations, including a full SHA and a prefix.
        reported = set(re.findall(r"^  old-revision (.*?): .*; marked by (.*)$", text, re.M))
        self.assertEqual(reported, expected)
        self.assertIn(f"; {len(marks)} on a marked old revision", text.splitlines()[0])

    def test_committed_marks_are_reported_not_silently_accepted(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(chk.main([]), 0)
        self.assert_mark_inventory(Path("sim"), out.getvalue())

    def test_inventory_counts_one_mark_for_full_and_short_citations(self):
        rec = self.new_record(f"ngspice-47, PDK revision {OLD}\nPDK revision {OLD[:12]}\n")
        rel = rec.relative_to(self.sim).as_posix()
        self.addendum(rel, "old-revision", name="ADDENDUM-099-former-pin.md",
                      PDK=f"ihp-sg13cmos5l {OLD}")
        rc, out, err = self.run_capture()
        self.assertEqual(rc, 0, err)
        self.assertEqual(out.count(f"old-revision {rel}:"), 2)
        self.assert_mark_inventory(self.sim, out)

    def test_wrapped_former_pin_in_real_divider_record(self):
        # The Pins paragraph in sg13cmos5l-closed-loop-real-divider RECORD-003.
        body = ("ngspice-47\n- **Pins** (gate-parsed form, `sim/README.md`): "
                f"PDK-PIN `ihp-sg13cmos5l`\n  `{OLD}`; PDK `ihp-sg13g2` revision\n"
                f"  `{PIN_G2}`.\n")
        for rev in (OLD, REV2):
            with self.subTest(unmarked=rev):
                self.new_record(body.replace(OLD, rev))
                rc, err = self.run_main()
                self.assertEqual(rc, 1)
                self.assertIn(f"cites PDK revision {rev}, pin is {PIN} (ihp-sg13cmos5l)", err)
                self.assertEqual(err.count("DISCREPANCY"), 1)
        rel = self.old_record(body, name="RECORD-099-new.md")
        rc, out, err = self.run_capture()
        self.assertEqual(rc, 0, err)
        self.assertIn(f"old-revision {rel}: cites PDK revision {OLD}", out)

    def test_dual_tree_record_checks_the_abbreviated_checkout_citation(self):
        body = (f"- **PDK:** `~/share/pdk/ihp-sg13cmos5l` at git `{OLD[:12]}…`\n"
                f"  (IHP-GmbH/ihp-sg13cmos5l). PDK `ihp-sg13g2` revision `{PIN_G2}`.\n"
                "- **Simulator:** `ngspice-47`\n")
        rec = self.new_record(body)
        rel = rec.relative_to(self.sim).as_posix()
        rc, err = self.run_main()
        self.assertEqual(rc, 1)
        self.assertIn(f"DISCREPANCY {rel}: cites PDK revision {OLD[:12]}, "
                      f"pin is {PIN} (ihp-sg13cmos5l)", err)
        self.assertEqual(err.count("DISCREPANCY"), 1)

        self.addendum(rel, "old-revision", PDK=f"ihp-sg13cmos5l {OLD}")
        rc, out, err = self.run_capture()
        self.assertEqual(rc, 0, err)
        self.assertIn(f"old-revision {rel}: cites PDK revision {OLD[:12]}", out)

    def test_wrapped_citations_check_the_primary_revision_with_a_valid_sibling(self):
        forms = (
            "- **PDK revision:**\n  `{rev}`\n",
            "- PDK\n  revision\n  `{rev}`\n",
            "- PDK `ihp-sg13cmos5l`\n  revision\n  `{rev}`\n",
            "- `~/share/pdk/ihp-sg13cmos5l` at\n  git\n  `{rev}`\n",
        )
        for form in forms:
            for rev in (OLD, REV2, PIN):
                with self.subTest(form=form, revision=rev):
                    body = ("- **Simulator:** ngspice-47\n" + form.format(rev=rev)
                            + f"- PDK `ihp-sg13g2` revision `{PIN_G2}`\n")
                    self.new_record(body)
                    rc, err = self.run_main()
                    if rev == PIN:
                        self.assertEqual((rc, err), (0, ""))
                    else:
                        self.assertEqual(rc, 1, err)
                        self.assertEqual(err.count("DISCREPANCY"), 1, err)
                        self.assertIn(f"cites PDK revision {rev}, pin is {PIN} (ihp-sg13cmos5l)", err)

    def test_marked_checkout_preserves_partial_supersession(self):
        rel = ("sg13cmos5l-closed-loop-lock/records/"
               "RECORD-006-cp-dynamic-charge-term-diagnostic.md")
        self.assertEqual(len(self.drop_association(rel)), 1)
        rc, err = self.run_main()
        self.assertEqual(rc, 1)
        self.assertIn(f"{rel}: unresolved grandfathered record", err)
        self.assertIn("no PDK revision cited for ihp-sg13g2", err)
        self.assertNotIn("DISCREPANCY", err)

        src = Path("sim/sg13cmos5l-closed-loop-lock/records/"
                   "ADDENDUM-006-record-006-superseded.md")
        shutil.copy(src, self.sim / src.relative_to("sim"))
        rc, out, err = self.run_capture()
        self.assertEqual(rc, 0, err)
        self.assertIn(f"superseded {rel} by rerun ", out)
        self.assertIn(f"old-revision {rel}: cites PDK revision {OLD[:12]}", out)

    def test_mark_cannot_supply_a_sibling_input_revision(self):
        original = Path("sim/sg13cmos5l-closed-loop-lock/records/"
                        "RECORD-006-cp-dynamic-charge-term-diagnostic.md").read_text()
        # Copy the actual multi-line PDK field, including the OSDI source.
        field = original[original.index("- **PDK:**"):original.index("- **Other:**")]
        body = field + "- **Simulator:** ngspice-47\n"
        rel = self.old_record(body)
        rc, err = self.run_main()
        self.assertEqual(rc, 1)
        self.assertIn(f"{rel}: no PDK revision cited for ihp-sg13g2", err)
        self.assertNotIn("DISCREPANCY", err)

        self.recovered(rel, ("ihp-sg13cmos5l", OLD))
        rc, err = self.run_main()
        self.assertEqual(rc, 1)
        self.assertIn("missing recovered revision for ihp-sg13g2", err)
        self.recovered(rel, ("ihp-sg13cmos5l", OLD), ("ihp-sg13g2", PIN_G2))
        self.assertEqual(self.run_main(), (0, ""))

        (self.sim / rel).with_name("ADDENDUM-001-x.md").unlink()
        self.old_record(body + f"PDK ihp-sg13g2 revision {PIN_G2}\n")
        rc, out, err = self.run_capture()
        self.assertEqual(rc, 0, err)
        self.assertIn(f"old-revision {rel}: cites PDK revision {OLD[:12]}", out)

    def test_citations_do_not_cross_markdown_block_boundaries(self):
        for prefix in ("`ihp-sg13cmos5l` at git", "PDK revision"):
            for following in (f"\n  \n  `{OLD}`", f"\n- `{OLD}`", f"\n## Result\n`{OLD}`"):
                with self.subTest(prefix=prefix, following=following):
                    self.assertEqual(chk.cited_revisions(prefix + following), set())

    def test_mark_cannot_supply_a_revision_for_a_bulleted_input(self):
        for field in ("PDK inputs:\n  - `ihp-sg13cmos5l`\n  - `ihp-sg13g2`\n",
                      "- **PDK inputs:**\n\n  1. `ihp-sg13cmos5l`\n\n  2. `ihp-sg13g2`\n"):
            with self.subTest(field=field):
                body = f"- **Simulator:** ngspice-47\n- PDK revision `{OLD}`\n" + field
                rel = self.old_record(body)
                rc, err = self.run_main()
                self.assertEqual(rc, 1, err)
                self.assertIn(f"{rel}: no PDK revision cited for ihp-sg13g2", err)
                self.assertNotIn("DISCREPANCY", err)

                self.old_record(body + f"- PDK `ihp-sg13g2` revision `{PIN_G2}`\n")
                rc, out, err = self.run_capture()
                self.assertEqual(rc, 0, err)
                self.assertIn(f"old-revision {rel}: cites PDK revision {OLD}", out)

    def test_marked_record_passes_and_is_reported_as_old_revision(self):
        forms = {"qualified": f"ngspice-46, PDK ihp-sg13cmos5l revision {OLD}\n",
                 "unqualified": f"ngspice-46, PDK revision {OLD}\n"}
        for form, body in forms.items():
            with self.subTest(citation=form):
                rel = self.old_record(body, name=f"RECORD-098-{form}.md")
                rc, out, err = self.run_capture()
                self.assertEqual(rc, 0, err)
                self.assertIn(f"  old-revision {rel}: cites PDK revision {OLD}, "
                              f"pin is {PIN} (ihp-sg13cmos5l)", out)

    def test_unmarked_record_citing_old_revision_fails(self):
        for cite in (f"PDK ihp-sg13cmos5l revision {OLD}", f"PDK revision {OLD}"):
            with self.subTest(citation=cite):
                p = self.new_record(f"ngspice-46, {cite}\n")
                rc, err = self.run_main()
                self.assertEqual(rc, 1)
                self.assertIn(f"DISCREPANCY {p.relative_to(self.sim).as_posix()}: "
                              f"cites PDK revision {OLD}", err)
                p.unlink()

    def test_marked_record_citing_a_third_revision_fails(self):
        rel = self.old_record(f"ngspice-46, PDK ihp-sg13cmos5l revision {REV2}\n")
        rc, err = self.run_main()
        self.assertEqual(rc, 1)
        self.assertIn(f"DISCREPANCY {rel}: cites PDK revision {REV2}", err)
        self.assertIn(f"which {rel} does not cite", err)

    def test_marked_record_citing_old_and_a_third_revision_fails_on_the_third_only(self):
        rel = self.old_record(f"ngspice-46, PDK ihp-sg13cmos5l revision {OLD}\n"
                              f"PDK ihp-sg13g2 revision {REV2}\n")
        rc, _, err = self.run_capture()
        self.assertEqual(rc, 1)
        self.assertEqual(err.count("DISCREPANCY"), 1)
        self.assertIn(f"DISCREPANCY {rel}: cites PDK revision {REV2}, "
                      f"pin is {PIN_G2} (ihp-sg13g2)", err)

    def test_mark_covers_the_cited_prefix(self):
        rel = self.old_record(f"ngspice-46, ihp-sg13cmos5l {OLD[:12]}\n")
        rc, out, err = self.run_capture()
        self.assertEqual(rc, 0, err)
        self.assertIn(f"old-revision {rel}: cites PDK revision {OLD[:12]}, pin is {PIN} "
                      "(ihp-sg13cmos5l)", out)

    def test_mark_naming_the_pin_is_stale_and_fails(self):
        rel = self.new_record(GOOD).relative_to(self.sim).as_posix()
        self.addendum(rel, "old-revision", PDK=f"ihp-sg13cmos5l {PIN}")
        rc, err = self.run_main()
        self.assertEqual(rc, 1)
        self.assertIn("which is that tree's pin", err)

    def test_self_written_mark_cannot_excuse_an_arbitrary_revision(self):
        rel = self.old_record(f"ngspice-46, PDK ihp-sg13cmos5l revision {REV2}\n",
                              PDK=f"ihp-sg13cmos5l {REV2}")
        rc, out, err = self.run_capture()
        self.assertEqual(rc, 1)
        self.assertIn("which is not a former pin of that tree", err)
        self.assertIn(f"DISCREPANCY {rel}: cites PDK revision {REV2}", err)
        self.assertNotIn(f"old-revision {rel}", out + err)

    def test_former_pin_of_one_tree_is_not_one_of_another(self):
        rel = self.old_record(f"ngspice-46, ihp-sg13g2 {OLD}\n", PDK=f"ihp-sg13g2 {OLD}")
        rc, err = self.run_main()
        self.assertEqual(rc, 1)
        self.assertIn("which is not a former pin of that tree", err)
        self.assertIn(f"DISCREPANCY {rel}: cites PDK revision {OLD}", err)

    def test_mark_naming_an_uncited_revision_fails(self):
        rel = self.new_record(GOOD).relative_to(self.sim).as_posix()
        self.addendum(rel, "old-revision", PDK=f"ihp-sg13cmos5l {OLD}")
        rc, err = self.run_main()
        self.assertEqual(rc, 1)
        self.assertIn(f"which {rel} does not cite", err)

    def test_mark_is_per_tree(self):
        rel = self.old_record(f"ngspice-46, ihp-sg13g2 {OLD}\n")
        rc, err = self.run_main()
        self.assertEqual(rc, 1)
        self.assertIn(f"DISCREPANCY {rel}: cites PDK revision {OLD}, pin is {PIN_G2} (ihp-sg13g2)",
                      err)
        self.assertIn(f"which {rel} does not cite", err)

    def test_mark_only_covers_its_tree_when_both_trees_cite_the_same_revision(self):
        for citation in (f"PDK ihp-sg13cmos5l revision {OLD}", f"PDK revision {OLD}"):
            with self.subTest(citation=citation):
                rel = self.old_record(f"ngspice-46, {citation}\n"
                                      f"PDK ihp-sg13g2 revision {OLD}\n")
                rc, err = self.run_main()
                self.assertEqual(rc, 1)
                self.assertEqual(err.count("DISCREPANCY"), 1, err)
                self.assertIn(f"DISCREPANCY {rel}: cites PDK revision {OLD}, "
                              f"pin is {PIN_G2} (ihp-sg13g2)", err)

    def test_mark_preserves_unqualified_occurrence_of_the_same_revision(self):
        unqualified = f"PDK revision {OLD}"
        qualified = f"PDK ihp-sg13cmos5l revision {OLD}"
        for first, second in ((unqualified, qualified), (qualified, unqualified)):
            with self.subTest(first=first):
                rel = self.old_record(f"ngspice-46, {first}\n{second}\n", slug=SG)
                rc, err = self.run_main()
                self.assertEqual(rc, 1)
                self.assertEqual(err.count("DISCREPANCY"), 1, err)
                self.assertIn(f"DISCREPANCY {rel}: cites PDK revision {OLD}, "
                              f"pin is {PIN_G2} (ihp-sg13g2)", err)

    def test_repeated_citations_of_the_same_revision_on_one_tree_are_reported_once(self):
        rel = self.old_record(f"ngspice-46, PDK revision {OLD}\n"
                              f"PDK ihp-sg13cmos5l revision {OLD}\n")
        rc, out, err = self.run_capture()
        self.assertEqual(rc, 0, err)
        self.assertEqual(out.count(f"old-revision {rel}:"), 1)

    def test_mark_without_pdk_line_fails(self):
        rel = self.old_record(f"ngspice-46, PDK ihp-sg13cmos5l revision {OLD}\n", PDK=None)
        rc, err = self.run_main()
        self.assertEqual(rc, 1)
        self.assertIn("old-revision addendum has no ADDENDUM-PDK line", err)
        self.assertIn("DISCREPANCY", err)

    def test_mark_with_unknown_tree_or_short_revision_fails(self):
        for pdk in (f"ihp-sg13zz {OLD}", f"ihp-sg13cmos5l {OLD[:12]}"):
            with self.subTest(pdk=pdk):
                rel = self.old_record(f"ngspice-46, PDK ihp-sg13cmos5l revision {OLD}\n", PDK=pdk)
                rc, err = self.run_main()
                self.assertEqual(rc, 1)
                self.assertIn("DISCREPANCY", err)

    def test_mark_forbidden_tool_and_rerun_fail(self):
        rel = self.old_record(f"ngspice-46, PDK ihp-sg13cmos5l revision {OLD}\n",
                              TOOL="ngspice-46", RERUN=f"{SLUG}/records/RECORD-777-x.md")
        rc, err = self.run_main()
        self.assertEqual(rc, 1)
        self.assertIn("old-revision addendum must not assert a tool version", err)
        self.assertIn("old-revision addendum must not name a rerun", err)
        self.assertIn(f"DISCREPANCY {rel}", err)

    def test_mark_bad_hash_fails_and_marks_nothing(self):
        rel = self.old_record(f"ngspice-46, PDK ihp-sg13cmos5l revision {OLD}\n", SHA256="0" * 64)
        rc, err = self.run_main()
        self.assertEqual(rc, 1)
        self.assertIn("SHA256", err)
        self.assertIn(f"DISCREPANCY {rel}: cites PDK revision {OLD}", err)

    def test_duplicate_marks_fail(self):
        rel = self.old_record(f"ngspice-46, PDK ihp-sg13cmos5l revision {OLD}\n")
        self.addendum(rel, "old-revision", PDK=f"ihp-sg13cmos5l {OLD}", name="ADDENDUM-003-y.md")
        rc, err = self.run_main()
        self.assertEqual(rc, 1)
        self.assertIn("more than one old-revision addendum", err)

    def test_mark_does_not_resolve_a_missing_tool_version(self):
        rel = self.old_record(f"PDK ihp-sg13cmos5l revision {OLD}\n")
        rc, err = self.run_main()
        self.assertEqual(rc, 1)
        self.assertIn(f"{rel}: no tool version cited", err)
        self.assertNotIn("DISCREPANCY", err)

    def test_mark_does_not_resolve_a_missing_revision(self):
        rel = self.new_record("ngspice-46, and no PDK revision at all\n") \
            .relative_to(self.sim).as_posix()
        self.addendum(rel, "old-revision", PDK=f"ihp-sg13cmos5l {OLD}")
        rc, err = self.run_main()
        self.assertEqual(rc, 1)
        self.assertIn(f"{rel}: no PDK revision", err)
        self.assertIn(f"which {rel} does not cite", err)

    def test_mark_does_not_resolve_a_grandfathered_defect(self):
        p, rel = self.orig()
        p.write_text(f"PDK ihp-sg13cmos5l revision {OLD}\n")
        self.addendum(rel, "old-revision", PDK=f"ihp-sg13cmos5l {OLD}")
        rc, err = self.run_main()
        self.assertEqual(rc, 1)
        self.assertIn(f"{rel}: unresolved grandfathered record (follow-up #{chk.FOLLOWUP}): "
                      "no tool version", err)
        self.set_tier("met")
        rc, err = self.run_main()
        self.assertEqual(rc, 1)
        self.assertIn("grades item 9 met while records still lack a PDK revision", err)

    def test_mark_coexists_with_a_recovered_addendum_and_a_note(self):
        p, rel = self.orig()
        p.write_text(f"PDK ihp-sg13cmos5l revision {OLD}\n")
        self.recovered(rel, ("ihp-sg13cmos5l", OLD))
        self.addendum(rel, "note", name="ADDENDUM-009-note.md")
        self.addendum(rel, "old-revision", PDK=f"ihp-sg13cmos5l {OLD}", name="ADDENDUM-004-mark.md")
        rc, out, err = self.run_capture()
        self.assertEqual(rc, 0, err)
        self.assertIn(f"old-revision {rel}", out)
        self.assertIn(f"resolved {rel} via", out)


class SharedAddendumGrammar(AddendaBase):
    """The header checks both gates take from characterization/addendum.py
    (#645): one addendum file is accepted or rejected by the records gate
    (check_records.check_addendum) and by the item-9 gate
    (load_associations) together, on the value grammar, the four required
    keys, the three kinds and the same-bench record target."""

    def gates(self, text):
        """`(records errors, coverage errors)` of one addendum file."""
        p, _ = self.orig()
        add = p.parent / "ADDENDUM-001-x.md"
        add.write_text(text)
        _, _, errs = chk.load_associations(self.sim, chk.benches(self.sim))
        return cr.check_addendum(self.tmp, add), errs

    def header(self, **fields):
        """A complete note addendum as ``ADDENDUM-<KEY>: <value>`` lines; `None`
        drops a line, other keys add one."""
        p, rel = self.orig()
        f = {"FOR": rel, "KIND": "note", "SHA256": hashlib.sha256(p.read_bytes()).hexdigest(),
             "EVIDENCE": "host checkout log"}
        f.update(fields)
        return "".join(f"ADDENDUM-{k}: {v}\n" for k, v in f.items() if v is not None)

    def test_one_character_values_pass_both_gates(self):
        self.assertEqual(self.gates(self.header(EVIDENCE="x")), ([], []))

    def test_every_kind_passes_both_gates(self):
        _, rel = self.orig()
        bodies = {"recovered": self.header(KIND="recovered", PDK=f"{tree_for(rel)} {PIN}",
                                           TOOL="ngspice-46"),
                  "superseded": self.header(KIND="superseded", RERUN=self.rerun(rel)),
                  "note": self.header(),
                  "old-revision": self.header(KIND="old-revision",
                                              PDK=f"{tree_for(rel)} {OLD}")}
        for kind, text in bodies.items():
            with self.subTest(kind=kind):
                self.assertEqual(self.gates(text), ([], []))

    def test_missing_required_key_fails_both_gates(self):
        for key in ("FOR", "KIND", "SHA256", "EVIDENCE"):
            with self.subTest(missing=key):
                records, coverage = self.gates(self.header(**{key: None}))
                self.assertEqual(len(records), 1, records)
                self.assertEqual(len(coverage), 1, coverage)
                self.assertIn(f"missing ADDENDUM-{key}", records[0])
                self.assertIn(f"missing ADDENDUM-{key}", coverage[0])

    def test_unknown_kind_fails_both_gates(self):
        records, coverage = self.gates(self.header(KIND="bogus"))
        self.assertEqual(len(records), 1, records)
        self.assertEqual(len(coverage), 1, coverage)
        self.assertIn("ADDENDUM-KIND must be", records[0])
        self.assertIn("ADDENDUM-KIND must be recovered|superseded|note|old-revision, got 'bogus'",
                      coverage[0])

    def test_invalid_target_fails_both_gates(self):
        p, _ = self.orig()
        _, other = self.orig(SG)
        nested = f"{SLUG}/records/sub/RECORD-001-nested.md"
        (self.sim / nested).parent.mkdir(parents=True)
        (self.sim / nested).write_text(GOOD)
        (self.sim / SLUG / "records" / "notes.md").write_text("x")
        wrong_suffix = f"{SLUG}/records/RECORD-001-example.txt"
        (self.sim / wrong_suffix).write_text(GOOD)
        for target in (f"{SLUG}/records/RECORD-777-none.md", other, nested,
                       f"{SLUG}/records/../records/{p.name}", f"{SLUG}/records/notes.md",
                       wrong_suffix):
            with self.subTest(target=target):
                path = self.sim / target
                sha = hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else "0" * 64
                records, coverage = self.gates(self.header(FOR=target, SHA256=sha))
                expected = (f"sim/{SLUG}/records/ADDENDUM-001-x.md: ADDENDUM-FOR {target} "
                            "is not an existing record of the same bench")
                self.assertEqual(records, [expected], records)
                self.assertEqual(len(coverage), 1, coverage)
                self.assertIn(f"ADDENDUM-FOR {target}", coverage[0])


def tree_for(rel):
    return chk.tree_of(rel.split("/")[0])


PIN_G2 = "5cccb161f7492697cfa52eb14dc03beb00bdca9e"
TREE_PINS = {"ihp-sg13cmos5l": PIN, "ihp-sg13g2": PIN_G2}


class MultiTreeCitation(CovBase):
    """A record may cite one revision per known tree; each is checked against that tree's pin."""

    def check(self, body):
        p = self.new_record(body)
        return chk.check_record(p, chk.tree_of(SLUG), TREE_PINS)

    def test_two_trees_both_match(self):
        errs, disc, olds = self.check(
            f"`ngspice-46`, PDK ihp-sg13cmos5l revision {PIN}\n"
            f"PDK ihp-sg13g2 revision {PIN_G2} (symlinked models)\n")
        self.assertEqual((errs, disc, olds), ([], [], []))

    def test_explicit_inputs_require_citations_even_at_the_current_pin(self):
        for source in ("- **PDK inputs**: `ihp-sg13cmos5l`,\n  `ihp-sg13g2`",
                       "OSDI models loaded from `~/pdk/ihp-sg13g2/libs.tech/ngspice/osdi`."):
            with self.subTest(source=source):
                self.assertEqual(self.check(GOOD + source),
                                 (["no PDK revision cited for ihp-sg13g2"], [], []))
                self.assertEqual(self.check(GOOD + source + f"\nihp-sg13g2 {PIN_G2}"),
                                 ([], [], []))
        # A tree mentioned for comparison is not an input declaration.
        self.assertEqual(self.check(GOOD + "Compare the earlier `ihp-sg13g2` result."),
                         ([], [], []))

    def test_two_trees_short_form_both_match(self):
        errs, disc, olds = self.check(
            f"`ngspice-46`, PDK revision {PIN}; ihp-sg13g2 {PIN_G2[:12]}\n")
        self.assertEqual((errs, disc, olds), ([], [], []))

    def test_second_tree_mismatch_is_discrepancy(self):
        errs, disc, olds = self.check(
            f"`ngspice-46`, PDK ihp-sg13cmos5l revision {PIN}\n"
            f"PDK ihp-sg13g2 revision {REV2}\n")
        self.assertEqual((errs, olds), ([], []))
        self.assertEqual(len(disc), 1)
        self.assertIn(REV2, disc[0])

    def test_revision_checked_against_its_own_tree_not_bench_tree(self):
        # the g2 hash is wrong for the bench tree but right for its own tree: no discrepancy;
        # swapped trees: both are discrepancies.
        errs, disc, olds = self.check(
            f"`ngspice-46`, PDK ihp-sg13cmos5l revision {PIN_G2}\n"
            f"PDK ihp-sg13g2 revision {PIN}\n")
        self.assertEqual((errs, olds), ([], []))
        self.assertEqual(len(disc), 2)

    def test_single_tree_unchanged(self):
        self.assertEqual(self.check(GOOD), ([], [], []))
        errs, disc, olds = self.check(f"`ngspice-46`, PDK revision {REV2}\n")
        self.assertEqual((errs, olds), ([], []))
        self.assertEqual(len(disc), 1)

    def test_main_gate_flags_second_tree_mismatch(self):
        self.new_record(f"`ngspice-46`, PDK ihp-sg13cmos5l revision {PIN}\n"
                        f"PDK ihp-sg13g2 revision {REV2}\n")
        rc, err = self.run_main()
        self.assertNotEqual(rc, 0)
        self.assertIn(REV2, err)

    def test_main_gate_accepts_two_trees(self):
        self.new_record(f"`ngspice-46`, PDK ihp-sg13cmos5l revision {PIN}\n"
                        f"PDK ihp-sg13g2 revision {PIN_G2}\n")
        rc, err = self.run_main()
        self.assertNotIn(PIN_G2, err)


if __name__ == "__main__":
    unittest.main()
