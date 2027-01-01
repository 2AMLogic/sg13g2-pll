#!/usr/bin/env python3
"""Tests for sim/tools/stage_pinned_pdk.py (issue #544) and the Cold start
pin reader it shares with the item-9 gate, sim/tools/cold_start.py (#686).

Stdlib `unittest`, offline, <1 s: no ngspice, no klt, no host PDK checkout --
every test runs against a synthetic `ihp-sg13cmos5l` fixture built in a
`tempfile.TemporaryDirectory()` (symlinked model seeds, a multi-hop
case-insensitive `.include` closure, fake OSDI objects, and -- for the
git-pin check -- a temporary `git init` fixture whose README carries the
documented `## Cold start` section).  The end-to-end tests
drive three of the four repointed generators exactly as their benches do
(`python3 -I`, one with `PINNED_PDK` instead of `--pinned-pdk`, which the
pre-#544 copy advertised and never implemented) and import the fourth's
`stage_pinned` directly (`gen_rerun319.py render` writes next to its own
source tree, so the shared staging is exercised through its public function
on a temporary decks directory instead).

Run from the repo root: python3 -B sim/tools/test_stage_pinned_pdk.py
"""
import csv
import contextlib
import io
import os
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import mock

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(HERE))
import cold_start as cs  # noqa: E402
import stage_pinned_pdk as spp  # noqa: E402

KVCO = REPO / "sim" / "sg13cmos5l-vco-kvco-table" / "testbench"
CLOSED = REPO / "sim" / "sg13cmos5l-closed-loop-lock" / "testbench"
DIVIDER = REPO / "sim" / "sg13cmos5l-divider-max-frequency" / "testbench"
BWM = REPO / "sim" / "sg13cmos5l-loop-bandwidth-pm" / "testbench"
REAL_DIV = REPO / "sim" / "sg13cmos5l-closed-loop-real-divider" / "testbench"
CPMC = REPO / "sim" / "sg13cmos5l-cp-icp-trim-mc" / "testbench"

#: The MOS closure in BFS order: the two seeds, then each include as
#: discovered -- mixed-case `.INCLUDE`, `.inc` and indented directives all
#: followed (the pre-#544 copies dropped one or more of those three).
MOS_CLOSURE = ["cornerMOShv.lib", "cornerRES.lib", "sg13_hv.lib",
               "resistors_mod.lib", "psp_cards.inc", "svaricap.lib",
               "indented_card.lib"]
OSDI_FOUR = ["psp103", "psp103_nqs", "mosvar", "r3_cmc"]

#: The revision the fixture README pins `ihp-sg13g2` at.  No test stages
#: that tree, so it only has to be a well-formed commit distinct from the
#: `ihp-sg13cmos5l` pin.
SG13G2_PIN = "c" * 40


def cold_start_readme(cmos_pin, *, before="", after=""):
    """A `sim/README.md`-shaped text whose documented `## Cold start` section
    pins `ihp-sg13cmos5l` at `cmos_pin` (a 40-hex commit or `UNKNOWN`; None
    leaves the line out) and `ihp-sg13g2` at `SG13G2_PIN`, laid out as the
    real README writes them.  `before` precedes the heading and `after`
    follows the section's closing `## ` heading: the two places a `PDK-PIN`
    lookalike line must not be read from."""
    line = f"PDK-PIN ihp-sg13cmos5l {cmos_pin}\n" if cmos_pin else ""
    return (f"{before}## Cold start\n\n"
            "How a third party reproduces any recorded result.\n\n"
            "**Pinned PDK revisions.** One line per PDK tree:\n\n"
            f"```\n{line}PDK-PIN ihp-sg13g2 {SG13G2_PIN}\n```\n"
            "\n### Provenance addenda\n\nprose inside the section\n"
            f"\n## Next section\n\n{after}")


def fenced(text, fence="```", info=""):
    """`text` inside a fenced code block -- the `fence` run of backticks or
    tildes with the info string `info`, closed by the same run -- as a
    Markdown example quotes it."""
    return f"{fence}{info}\n{text}{fence}\n"


def quoted_headings(pin):
    """Markdown that quotes the `## Cold start` heading, with a lookalike pin
    at `pin`, in each construct a reader might be expected to skip."""
    example = (f"## Cold start\nPDK-PIN ihp-sg13cmos5l {pin}\n"
               "## End of example\n")
    return {"plain": example,
            "fence": fenced(example),
            "list item": f"- Tasks\n\n  ```markdown\n{example}  ```\n",
            "HTML comment": f"<!--\n{example}-->\n",
            "pre block": f"<pre>\n{example}</pre>\n"}


def make_synthetic_pdk(root):
    """A minimal ihp-sg13cmos5l-shaped tree: corner libraries whose
    `.include` closure mixes `.include`, `.INCLUDE`, `.inc` and indented
    directives, a symlinked seed (the pinned tree tracks cards as symlinks
    into the sibling ihp-sg13g2 tree), and fake OSDI objects."""
    pdk = root / "ihp-sg13cmos5l"
    models = pdk / "libs.tech" / "ngspice" / "models"
    osdi = pdk / "libs.tech" / "ngspice" / "osdi"
    models.mkdir(parents=True)
    osdi.mkdir(parents=True)
    (models / "cornerMOShv.lib").write_text(
        "* synthetic cornerMOShv\n.include sg13_hv.lib\n")
    (models / "sg13_hv.lib").write_text(
        "* synthetic hv cards\n"
        ".INCLUDE psp_cards.inc\n"
        ".inc svaricap.lib\n"
        "  .include indented_card.lib\n")
    (models / "psp_cards.inc").write_text("* synthetic psp cards\n")
    (models / "svaricap.lib").write_text("* synthetic svaricap\n")
    (models / "indented_card.lib").write_text("* synthetic indented card\n")
    sister = root / "ihp-sg13g2" / "libs.tech" / "ngspice" / "models"
    sister.mkdir(parents=True)
    (sister / "resistors_mod.lib").write_text("* synthetic resistors_mod\n")
    (models / "cornerRES.lib").write_text(
        "* synthetic cornerRES\n.include resistors_mod.lib\n")
    # The pinned tree tracks cards as symlinks into the sibling ihp-sg13g2
    # tree; the include still resolves inside the pinned models directory.
    (models / "resistors_mod.lib").symlink_to(sister / "resistors_mod.lib")
    for n in OSDI_FOUR + ["cap_cmomi", "cap_cmomf"]:
        (osdi / f"{n}.osdi").write_bytes(f"synthetic-osdi-{n}\n".encode())
    return pdk


def read_rows(path):
    with open(path, newline="") as fh:
        return list(csv.reader(fh))


def file_contents(directory):
    return {p: p.read_bytes() for p in directory.rglob("*") if p.is_file()}


class CopyModelClosure(unittest.TestCase):
    def test_multihop_case_insensitive_closure_and_symlinks(self):
        with TemporaryDirectory() as td:
            pdk = make_synthetic_pdk(Path(td))
            dest = Path(td) / "decks" / "models"
            done = spp.copy_model_closure(
                pdk / "libs.tech" / "ngspice" / "models", dest,
                ["cornerMOShv.lib", "cornerRES.lib"])
            self.assertEqual(done, MOS_CLOSURE)
            # Symlinked seeds are copied by content, not as links.
            self.assertFalse((dest / "resistors_mod.lib").is_symlink())
            self.assertEqual((dest / "resistors_mod.lib").read_text(),
                             "* synthetic resistors_mod\n")

    def test_restage_is_idempotent_and_repairs_drifted_bytes(self):
        with TemporaryDirectory() as td:
            pdk = make_synthetic_pdk(Path(td))
            src_models = pdk / "libs.tech" / "ngspice" / "models"
            dest = Path(td) / "decks" / "models"
            spp.copy_model_closure(src_models, dest, ["cornerMOShv.lib"])
            sentinel = 1_000_000
            os.utime(dest / "sg13_hv.lib", (sentinel, sentinel))
            spp.copy_model_closure(src_models, dest, ["cornerMOShv.lib"])
            self.assertEqual(os.stat(dest / "sg13_hv.lib").st_mtime, sentinel,
                             "identical bytes must not be rewritten")
            (dest / "sg13_hv.lib").write_text("tampered\n")
            spp.copy_model_closure(src_models, dest, ["cornerMOShv.lib"])
            self.assertEqual((dest / "sg13_hv.lib").read_text(),
                             (src_models / "sg13_hv.lib").read_text(),
                             "drifted bytes must be restaged")

    def test_missing_seed_fails(self):
        with TemporaryDirectory() as td:
            pdk = make_synthetic_pdk(Path(td))
            with self.assertRaises(SystemExit) as ctx:
                spp.copy_model_closure(
                    pdk / "libs.tech" / "ngspice" / "models",
                    Path(td) / "decks" / "models", ["no_such.lib"])
            self.assertIn("no_such.lib", str(ctx.exception))

    def test_pathlike_and_env_includes_are_rejected(self):
        for directive in (".include sub/dir.lib", ".include $PDK_ROOT/x.lib"):
            with TemporaryDirectory() as td:
                pdk = make_synthetic_pdk(Path(td))
                models = pdk / "libs.tech" / "ngspice" / "models"
                (models / "cornerMOShv.lib").write_text(f"* t\n{directive}\n")
                with self.assertRaises(SystemExit) as ctx:
                    spp.copy_model_closure(
                        models, Path(td) / "decks" / "models",
                        ["cornerMOShv.lib"], label="unit")
                self.assertIn("same-directory relative includes",
                              str(ctx.exception))


class WalkAndPinnedClosure(unittest.TestCase):
    """Read-only helpers added by #556 (walk_model_closure, pinned_closure)."""

    def test_walk_bfs_order_and_resolved_symlinks(self):
        with TemporaryDirectory() as td:
            pdk = make_synthetic_pdk(Path(td))
            models = pdk / "libs.tech" / "ngspice" / "models"
            got = spp.walk_model_closure(models, ["cornerMOShv.lib", "cornerRES.lib"])
            self.assertEqual([n for n, _ in got], MOS_CLOSURE)
            self.assertEqual(dict(got)["resistors_mod.lib"],
                             (Path(td) / "ihp-sg13g2" / "libs.tech" / "ngspice"
                              / "models" / "resistors_mod.lib").resolve())

    def test_walk_failures(self):
        with TemporaryDirectory() as td:
            pdk = make_synthetic_pdk(Path(td))
            models = pdk / "libs.tech" / "ngspice" / "models"
            with self.assertRaises(SystemExit):
                spp.walk_model_closure(models, ["absent.lib"])
            (models / "bad_path.lib").write_text(".include sub/x.lib\n")
            (models / "bad_env.lib").write_text(".include $PDK/x.lib\n")
            for bad in ("bad_path.lib", "bad_env.lib"):
                with self.assertRaises(SystemExit) as cm:
                    spp.walk_model_closure(models, [bad], label="lbl")
                self.assertIn("lbl: ", str(cm.exception))
                self.assertIn("same-directory", str(cm.exception))

    def test_pinned_closure_matches_stage_pinned_pdk_and_writes_nothing(self):
        with TemporaryDirectory() as td:
            pdk = make_synthetic_pdk(Path(td))
            seeds = ["cornerMOShv.lib", "cornerRES.lib"]
            before = sorted(p for p in Path(td).rglob("*"))
            rows = spp.pinned_closure(pdk, seeds, OSDI_FOUR)
            self.assertEqual(before, sorted(p for p in Path(td).rglob("*")))
            staged = spp.stage_pinned_pdk(pdk, Path(td) / "decks", seeds, OSDI_FOUR)
            self.assertEqual(rows, staged)

    def test_pinned_closure_missing_osdi_fails(self):
        with TemporaryDirectory() as td:
            pdk = make_synthetic_pdk(Path(td))
            with self.assertRaises(SystemExit) as cm:
                spp.pinned_closure(pdk, ["cornerMOShv.lib"], ["nope"], label="x")
            self.assertIn("OSDI", str(cm.exception))


class StagePinnedPdk(unittest.TestCase):
    def test_manifest_guard_reports_missing_extra_and_changed_symlink_target(self):
        with TemporaryDirectory() as td:
            pdk = make_synthetic_pdk(Path(td))
            decks = Path(td) / "decks"
            seeds = ["cornerRES.lib"]
            reference = Path(td) / "record.csv"
            rows = spp.stage_pinned_pdk(pdk, decks, seeds, ["psp103"])
            spp.write_staged_manifest(reference, rows)
            card = pdk / "libs.tech/ngspice/models/resistors_mod.lib"
            original = card.read_bytes()
            card.resolve().write_bytes(b"* different model\n")

            with self.assertRaises(SystemExit) as cm:
                spp.stage_pinned_pdk(pdk, decks, seeds, ["mosvar"],
                                     expected_manifests=[reference])
            for diagnostic in ("missing osdi/psp103.osdi", "unexpected osdi/mosvar.osdi",
                               "sha256 differs for models/resistors_mod.lib"):
                self.assertIn(diagnostic, str(cm.exception))
            self.assertEqual((decks / "models/resistors_mod.lib").read_bytes(), original)
            self.assertFalse((decks / "osdi/mosvar.osdi").exists())

    def test_rows_are_bfs_models_then_caller_osdi(self):
        with TemporaryDirectory() as td:
            pdk = make_synthetic_pdk(Path(td))
            decks = Path(td) / "decks"
            decks.mkdir()
            rows = spp.stage_pinned_pdk(pdk, decks,
                                        ["cornerMOShv.lib", "cornerRES.lib"],
                                        ["mosvar", "psp103"])
            names = [r[0] for r in rows]
            self.assertEqual(names,
                             [f"models/{n}" for n in MOS_CLOSURE]
                             + ["osdi/mosvar.osdi", "osdi/psp103.osdi"])
            for staged, src, digest in rows:
                self.assertEqual(
                    (decks / staged).read_bytes(),
                    (pdk / "libs.tech" / "ngspice" / staged).read_bytes())
                self.assertTrue(Path(src).is_file())
                self.assertEqual(digest, spp.sha256(decks / staged))

    def test_missing_osdi_fails(self):
        with TemporaryDirectory() as td:
            pdk = make_synthetic_pdk(Path(td))
            decks = Path(td) / "decks"
            decks.mkdir()
            with self.assertRaises(SystemExit) as ctx:
                spp.stage_pinned_pdk(pdk, decks, ["cornerMOShv.lib"],
                                     ["not_an_osdi"])
            self.assertIn("not_an_osdi.osdi", str(ctx.exception))


class WriteStagedManifest(unittest.TestCase):
    ROWS = [("osdi/b.osdi", "/src/b", "bb"),
            ("models/a.lib", "/src/a", "aa"),
            ("models/c.lib", "/src/c", "cc")]

    def test_default_preserves_order_and_header(self):
        with TemporaryDirectory() as td:
            path = Path(td) / "staged_pdk.sha256.csv"
            spp.write_staged_manifest(path, self.ROWS)
            self.assertEqual(path.read_bytes().count(b"\r\n"), len(self.ROWS) + 1)
            self.assertEqual(read_rows(path),
                             [["staged_name", "source_path", "sha256"]]
                             + [list(r) for r in self.ROWS])

    def test_lf_round_trips_quoted_source_path(self):
        with TemporaryDirectory() as td:
            path = Path(td) / "pinned-closure.csv"
            row = ("models/a.lib", '/src/pdk,"pinned"/a.lib', "aa")
            spp.write_staged_manifest(path, [row], lineterminator="\n")
            self.assertEqual(path.read_bytes(),
                             b'staged_name,source_path,sha256\n'
                             b'models/a.lib,"/src/pdk,""pinned""/a.lib",aa\n')
            self.assertEqual(read_rows(path)[1:], [list(row)])

    def test_sort_rows_sorts_the_whole_tuple(self):
        with TemporaryDirectory() as td:
            path = Path(td) / "staged_pdk.sha256.csv"
            spp.write_staged_manifest(path, self.ROWS, sort_rows=True)
            self.assertEqual(read_rows(path)[1:],
                             sorted([list(r) for r in self.ROWS]))


class ResolvePinnedPdk(unittest.TestCase):
    def _with_env(self, value, fn):
        old = os.environ.get("PINNED_PDK")
        if value is None:
            os.environ.pop("PINNED_PDK", None)
        else:
            os.environ["PINNED_PDK"] = value
        try:
            return fn()
        finally:
            if old is None:
                os.environ.pop("PINNED_PDK", None)
            else:
                os.environ["PINNED_PDK"] = old

    def test_cli_argument_wins_over_env(self):
        with TemporaryDirectory() as td:
            pdk = make_synthetic_pdk(Path(td))
            other = Path(td) / "other"
            other.mkdir()
            self._with_env(str(other),
                           lambda: self.assertEqual(
                               spp.resolve_pinned_pdk(str(pdk), prog="gen.py"),
                               pdk))

    def test_env_fallback_when_cli_absent(self):
        with TemporaryDirectory() as td:
            pdk = make_synthetic_pdk(Path(td))
            self._with_env(str(pdk),
                           lambda: self.assertEqual(
                               spp.resolve_pinned_pdk(None, prog="gen.py"),
                               pdk))

    def test_required_without_env(self):
        def check():
            with self.assertRaises(SystemExit) as ctx:
                spp.resolve_pinned_pdk(None, prog="gen.py", allow_env=False)
            self.assertEqual(str(ctx.exception),
                             "gen.py: --pinned-pdk DIR is required.")
        self._with_env(None, check)

    def test_required_with_env_mentions_the_env_var(self):
        def check():
            with self.assertRaises(SystemExit) as ctx:
                spp.resolve_pinned_pdk(None, prog="gen.py")
            self.assertEqual(
                str(ctx.exception),
                "gen.py: --pinned-pdk DIR (or PINNED_PDK=DIR) is required.")
        self._with_env(None, check)

    def test_allow_env_false_ignores_env(self):
        def check():
            with self.assertRaises(SystemExit):
                spp.resolve_pinned_pdk(None, prog="gen.py", allow_env=False)
        self._with_env("/nonexistent-from-env", check)

    @staticmethod
    def _git_fixture(td):
        """A one-commit `ihp-sg13cmos5l`-shaped checkout, a README whose Cold
        start section pins it at its own HEAD, and that HEAD."""
        tree = Path(td) / "pinned"
        (tree / "libs.tech").mkdir(parents=True)
        (tree / "libs.tech" / "pin.txt").write_text("pinned\n")
        for cmd in (["git", "init", "-q"],
                    ["git", "config", "user.email", "t@example.org"],
                    ["git", "config", "user.name", "t"],
                    ["git", "add", "-A"],
                    ["git", "commit", "-q", "-m", "t"]):
            subprocess.run(cmd, cwd=tree, check=True)
        head = subprocess.check_output(
            ["git", "-C", str(tree), "rev-parse", "HEAD"], text=True).strip()
        readme = Path(td) / "README.md"
        readme.write_text(cold_start_readme(head))
        return tree, readme, head

    def test_verify_pin_readme_match_mismatch_and_missing_line(self):
        with TemporaryDirectory() as td:
            tree, readme, head = self._git_fixture(td)
            with contextlib.redirect_stdout(io.StringIO()):
                got = spp.resolve_pinned_pdk(str(tree), prog="gen.py",
                                             verify_pin_readme=readme)
            self.assertEqual(got, tree)
            readme.write_text(cold_start_readme("0" * 40))
            with self.assertRaises(SystemExit) as ctx:
                spp.resolve_pinned_pdk(str(tree), prog="gen.py",
                                       verify_pin_readme=readme)
            self.assertIn("pins", str(ctx.exception))
            readme.write_text(cold_start_readme(None))
            with self.assertRaises(SystemExit) as ctx:
                spp.resolve_pinned_pdk(str(tree), prog="gen.py",
                                       verify_pin_readme=readme)
            self.assertIn("PDK-PIN", str(ctx.exception))

    def test_verify_pin_ignores_a_lookalike_line_outside_the_cold_start(self):
        # The helper used to take the first concrete pin line anywhere in the
        # file, so a lookalike ahead of the heading passed this checkout
        # while the item-9 gate held the Cold start pin (#686).  Only the
        # section's own pin is compared against.
        with TemporaryDirectory() as td:
            tree, readme, head = self._git_fixture(td)
            lookalike = f"PDK-PIN ihp-sg13cmos5l {head}\n"
            for planted in (cold_start_readme("0" * 40, before=lookalike),
                            cold_start_readme("0" * 40,
                                              before="## Cold start example\n" + lookalike),
                            cold_start_readme("0" * 40, after=lookalike)):
                readme.write_text(planted)
                with self.assertRaises(SystemExit) as ctx:
                    spp.resolve_pinned_pdk(str(tree), prog="gen.py",
                                           verify_pin_readme=readme)
                self.assertIn(f"pins {'0' * 40}", str(ctx.exception))

    def test_verify_pin_refuses_a_second_cold_start_heading(self):
        # #721: a quoted copy of the heading is refused wherever it sits, so
        # its pin never admits a checkout.
        committed = (REPO / "sim" / "README.md").read_text(encoding="utf-8")
        with TemporaryDirectory() as td:
            tree, readme, head = self._git_fixture(td)
            for name, earlier in quoted_headings(head).items():
                for base in (committed, cold_start_readme(head)):
                    with self.subTest(name=name):
                        readme.write_text(earlier + "\n" + base)
                        with self.assertRaises(SystemExit) as ctx:
                            spp.resolve_pinned_pdk(str(tree), prog="gen.py",
                                                   verify_pin_readme=readme)
                        self.assertIn("no 'PDK-PIN ihp-sg13cmos5l <sha>' line",
                                      str(ctx.exception))

    def test_verify_pin_against_the_real_readme_reads_its_cold_start_pin(self):
        # #686's reproduction: the checkout's own HEAD planted as a pin line
        # ahead of the heading in a copy of the committed README.  The helper
        # used to accept that checkout; it reads the Cold start pin instead.
        with TemporaryDirectory() as td:
            tree, readme, head = self._git_fixture(td)
            text = (REPO / "sim" / "README.md").read_text(encoding="utf-8")
            readme.write_text(text.replace(
                "## Cold start",
                f"PDK-PIN ihp-sg13cmos5l {head}\n\n## Cold start", 1))
            with self.assertRaises(SystemExit) as ctx:
                spp.resolve_pinned_pdk(str(tree), prog="gen.py",
                                       verify_pin_readme=readme)
            self.assertIn(f"--pinned-pdk is at {head}", str(ctx.exception))
            self.assertNotEqual(head, cs.read_pins(readme)["ihp-sg13cmos5l"])

    def test_verify_pin_requires_a_concrete_cold_start_pin(self):
        # No section, no line for the tree and an UNKNOWN pin are all "no
        # pin": the opt-in check needs a commit to compare HEAD against.
        with TemporaryDirectory() as td:
            tree, readme, head = self._git_fixture(td)
            for planted in (f"PDK-PIN ihp-sg13cmos5l {head}\n",
                            f"### Cold start\nPDK-PIN ihp-sg13cmos5l {head}\n",
                            cold_start_readme(None),
                            cold_start_readme("UNKNOWN")):
                readme.write_text(planted)
                with self.assertRaises(SystemExit) as ctx:
                    spp.resolve_pinned_pdk(str(tree), prog="gen.py",
                                           verify_pin_readme=readme)
                self.assertIn("no 'PDK-PIN ihp-sg13cmos5l <sha>' line",
                              str(ctx.exception))


class ColdStartReader(unittest.TestCase):
    """sim/tools/cold_start.py (#686): the one reader of the Cold start PDK
    pins, shared with the item-9 gate (manifests/check_testbench_coverage.py)."""

    def test_section_runs_from_the_heading_to_the_next_level_two_heading(self):
        text = ("intro\n## Cold start\npins\n### Subsection\nstill inside\n"
                "## Next\noutside\n")
        self.assertEqual(cs.section(text), "\npins\n### Subsection\nstill inside")

    def test_no_section_means_no_pins(self):
        lookalike = "PDK-PIN ihp-sg13cmos5l " + "a" * 40 + "\n"
        self.assertIsNone(cs.section(lookalike))
        self.assertEqual(cs.pins(lookalike), {})

    def test_pins_come_from_the_cold_start_section_only(self):
        lookalike = "PDK-PIN ihp-sg13cmos5l " + "b" * 40 + "\n"
        text = cold_start_readme("a" * 40, before=lookalike, after=lookalike)
        self.assertEqual(cs.pins(text),
                         {"ihp-sg13cmos5l": "a" * 40, "ihp-sg13g2": SG13G2_PIN})

    def test_a_second_heading_line_means_no_section_and_no_pins(self):
        # #721: exactly one `## Cold start` line, or nothing is read.
        a, b = "a" * 40, "b" * 40
        real = cold_start_readme(b)
        cases = {name: earlier + "\n" + real
                 for name, earlier in quoted_headings(a).items()}
        cases["after the section"] = real + "\n## Cold start\n"
        cases["inside the section"] = real.replace(
            "**Pinned PDK revisions.**",
            fenced("## Cold start\n") + "\n**Pinned PDK revisions.**", 1)
        for name, text in cases.items():
            for variant in (text, text.replace("\n", "\r\n")):
                with self.subTest(name=name, crlf=variant != text):
                    self.assertIsNone(cs.section(variant))
                    self.assertEqual(cs.pins(variant), {})

    def test_the_rule_reads_heading_lines_not_markdown(self):
        # The two other consequences of #721: a lone heading is the section
        # even inside a fence, and any later `## ` line ends it.
        pin = "PDK-PIN ihp-sg13cmos5l " + "a" * 40 + "\n"
        self.assertEqual(cs.pins(fenced("## Cold start\n" + pin)),
                         {"ihp-sg13cmos5l": "a" * 40})
        self.assertEqual(cs.pins("## Cold start\n" + fenced("## Quoted\n") + pin),
                         {})

    def test_list_fences_leave_the_following_section_visible(self):
        readme = cold_start_readme("b" * 40)
        for prefix in ("- ```sh\n  echo ready\n  ```\n\n",
                       "1) ~~~sh\n   echo ready\n   ~~~~\n\n",
                       "10. First item\n2. ```sh\n   echo ready\n   ```\n",
                       "- Run this command\n\n    ```sh\n    echo ready\n  ```\n\n",
                       "- Run this command\nas follows\n\n    ~~~sh\n  ~~~\n",
                       "-\n  ```sh\n  echo ready\n  ```\n\n",
                       "1.\n   ~~~sh\n   echo ready\n   ~~~\n\n",
                       "- ```sh\n  echo ready\n"):
            with self.subTest(prefix=prefix):
                self.assertEqual(cs.section(prefix + readme), cs.section(readme))

    def test_unindented_prose_continues_a_nested_list_paragraph(self):
        readme = cold_start_readme("b" * 40)
        prefix = "- Tasks\n  1. Setup\ncontinued here\n\n  ```sh\n"
        self.assertEqual(cs.section(prefix + readme), cs.section(readme))

    def test_unknown_pin_is_read_and_a_repeated_tree_keeps_its_last_line(self):
        text = cold_start_readme("UNKNOWN")
        self.assertEqual(cs.pins(text)["ihp-sg13cmos5l"], cs.UNKNOWN)
        twice = text.replace("PDK-PIN ihp-sg13cmos5l UNKNOWN\n",
                             f"PDK-PIN ihp-sg13cmos5l UNKNOWN\n"
                             f"PDK-PIN ihp-sg13cmos5l {'a' * 40}\n")
        self.assertEqual(cs.pins(twice)["ihp-sg13cmos5l"], "a" * 40)

    def test_read_pins_reads_the_file(self):
        with TemporaryDirectory() as td:
            readme = Path(td) / "README.md"
            readme.write_text(cold_start_readme("a" * 40))
            self.assertEqual(cs.read_pins(readme),
                             {"ihp-sg13cmos5l": "a" * 40, "ihp-sg13g2": SG13G2_PIN})

    def test_committed_readme_pins_both_trees_at_concrete_commits(self):
        pins = cs.read_pins(REPO / "sim" / "README.md")
        self.assertEqual(sorted(pins), ["ihp-sg13cmos5l", "ihp-sg13g2"])
        for tree, rev in pins.items():
            self.assertRegex(rev, r"^[0-9a-f]{40}$", tree)


class GeneratorsEndToEnd(unittest.TestCase):
    """The four repointed generators, driven against the synthetic PDK."""

    def test_gen_rerun318_probe(self):
        with TemporaryDirectory() as td:
            pdk = make_synthetic_pdk(Path(td))
            out = Path(td) / "out"
            subprocess.run([sys.executable, "-I", str(KVCO / "gen_rerun318.py"),
                            str(out), "--pinned-pdk", str(pdk), "--probe"],
                           check=True)
            names = [r[0] for r in read_rows(out / "staged_pdk.sha256.csv")[1:]]
            self.assertEqual(names,
                             [f"models/{n}" for n in MOS_CLOSURE]
                             + [f"osdi/{n}.osdi" for n in OSDI_FOUR])
            self.assertTrue((out / "probe.request.json").exists())
            self.assertTrue((out / "decks" / "vco_open.spice").exists())
            self.assertTrue(list((out / "decks").glob("*.sp")))

    def test_gen_rerun318_cap_probe_stages_cornerCAP(self):
        with TemporaryDirectory() as td:
            pdk = make_synthetic_pdk(Path(td))
            models = pdk / "libs.tech" / "ngspice" / "models"
            (models / "cornerCAP.lib").write_text("* synthetic cap corner\n")
            osdi = pdk / "libs.tech" / "ngspice" / "osdi"
            for n in ("cap_cmomi", "cap_cmomf"):
                (osdi / f"{n}.osdi").write_bytes(f"synthetic-osdi-{n}\n".encode())
            out = Path(td) / "out"
            subprocess.run([sys.executable, "-I", str(KVCO / "gen_rerun318.py"),
                            str(out), "--pinned-pdk", str(pdk), "--cap-probe"],
                           check=True)
            names = [r[0] for r in read_rows(out / "staged_pdk.sha256.csv")[1:]]
            self.assertEqual(names,
                             ["models/cornerCAP.lib",
                              "osdi/psp103.osdi", "osdi/psp103_nqs.osdi",
                              "osdi/mosvar.osdi", "osdi/r3_cmc.osdi",
                              "osdi/cap_cmomi.osdi", "osdi/cap_cmomf.osdi"])

    def test_gen_125c_via_PINNED_PDK_env(self):
        with TemporaryDirectory() as td:
            pdk = make_synthetic_pdk(Path(td))
            out = Path(td) / "out"
            env = dict(os.environ, PINNED_PDK=str(pdk))
            subprocess.run([sys.executable, "-I",
                            str(CLOSED / "gen_125c_acquisition_requests.py"),
                            str(out)], check=True, env=env)
            names = [r[0] for r in read_rows(out / "vco" / "staged_pdk.sha256.csv")[1:]]
            self.assertEqual(names,
                             [f"models/{n}" for n in MOS_CLOSURE]
                             + [f"osdi/{n}.osdi" for n in OSDI_FOUR])
            self.assertTrue((out / "vco" / "request.json").exists())
            self.assertTrue((out / "loop_nominal" / "request.json").exists())

    def test_gen_maxfreq_anchors_manifest_is_sorted(self):
        with TemporaryDirectory() as td:
            pdk = make_synthetic_pdk(Path(td))
            out = Path(td) / "out"
            subprocess.run([sys.executable, "-I",
                            str(DIVIDER / "gen_maxfreq_requests.py"),
                            "--pinned-pdk", str(pdk),
                            "--outdir", str(out), "anchors"], check=True)
            rows = read_rows(out / "staged_pdk.sha256.csv")
            self.assertEqual(rows[0], ["staged_name", "source_path", "sha256"])
            names = [r[0] for r in rows[1:]]
            self.assertEqual(names, sorted(names))
            # maxfreq seeds cornerMOShv.lib only, and stages three OSDI
            # objects (no r3_cmc: the divider DUT has no resistors).
            mos_only = [n for n in MOS_CLOSURE if n != "cornerRES.lib"
                        and n != "resistors_mod.lib"]
            self.assertEqual(names,
                             sorted([f"models/{n}" for n in mos_only]
                                    + ["osdi/psp103.osdi", "osdi/psp103_nqs.osdi",
                                       "osdi/mosvar.osdi"]))
            # The DUT snapshot is staged beside the decks (not manifested).
            self.assertTrue((out / "decks" / "divider_chain.spice").exists())
            self.assertTrue((out / "anchors.request.json").exists())

    def test_gen_maxfreq_keeps_an_existing_campaign_on_one_pdk(self):
        with TemporaryDirectory() as td:
            root = Path(td)
            pdk = make_synthetic_pdk(root / "worker")
            out = root / "campaign"
            cmd = [sys.executable, "-I", str(DIVIDER / "gen_maxfreq_requests.py"),
                   "anchors", "--pinned-pdk", str(pdk)]
            subprocess.run(cmd + ["--outdir", str(out)], check=True)
            before = file_contents(out)
            obj = pdk / "libs.tech/ngspice/osdi/mosvar.osdi"
            obj.write_bytes(b"different build")

            other = root / "other"
            subprocess.run(cmd + ["--outdir", str(other)], check=True)
            for args in ([], ["--expected-manifest", str(other / "staged_pdk.sha256.csv")]):
                with self.subTest(args=args):
                    result = subprocess.run(cmd + ["--outdir", str(out)] + args,
                                            capture_output=True, text=True)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn("osdi/mosvar.osdi", result.stderr)
                    self.assertEqual(file_contents(out), before)

    def test_gen_maxfreq_replays_a_relocated_manifest_and_rejects_drift(self):
        with TemporaryDirectory() as td:
            root = Path(td)
            recorded = make_synthetic_pdk(root / "archive")
            worker = make_synthetic_pdk(root / "worker")
            rows = spp.pinned_closure(recorded, ["cornerMOShv.lib"],
                                      ["psp103", "psp103_nqs", "mosvar"])
            reference = root / "record.csv"
            spp.write_staged_manifest(reference, reversed(rows))
            cmd = [sys.executable, "-I", str(DIVIDER / "gen_maxfreq_requests.py"), "anchors",
                   "--pinned-pdk", str(worker), "--expected-manifest", str(reference)]
            out = root / "replay"
            subprocess.run(cmd + ["--outdir", str(out)], check=True)
            self.assertTrue((out / "anchors.request.json").exists())
            staged = read_rows(out / "staged_pdk.sha256.csv")[1:]
            self.assertEqual([(n, h) for n, _, h in staged], sorted((n, h) for n, _, h in rows))
            self.assertTrue(all(Path(src).is_relative_to(worker) for _, src, _ in staged))
            before = file_contents(out)

            (worker / "libs.tech/ngspice/osdi/mosvar.osdi").write_bytes(b"different build")
            fresh = root / "fresh"
            for dest in (fresh, out):
                result = subprocess.run(cmd + ["--outdir", str(dest)], capture_output=True, text=True)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("osdi/mosvar.osdi", result.stderr)
            self.assertFalse(fresh.exists())
            self.assertEqual(file_contents(out), before)

    def test_gen_maxfreq_rejects_switching_dut_in_existing_campaign(self):
        with TemporaryDirectory() as td:
            pdk = make_synthetic_pdk(Path(td))
            out = Path(td) / "out"
            cmd = [sys.executable, "-I", str(DIVIDER / "gen_maxfreq_requests.py"),
                   "--pinned-pdk", str(pdk), "--outdir", str(out)]
            snapshot = (DIVIDER.parent / "netlist-snapshots"
                        / "divider_chain_repaired.spice").relative_to(REPO)
            repaired = ["--dut-snapshot", str(snapshot)]
            subprocess.run(cmd + repaired + ["repair"], check=True)
            coarse = ["coarse", "--units", "n64_mos_tt_27c_3v3_f0640"]
            subprocess.run(cmd + repaired + coarse, check=True)
            before = file_contents(out)

            result = subprocess.run(cmd + coarse, capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("different DUT", result.stderr)
            self.assertEqual(file_contents(out), before)

            # Older campaigns have staged DUT bytes but no hash record.
            stamp = out / "staged_dut.sha256"
            dut = out / "decks" / "divider_chain.spice"
            stamp.unlink()
            result = subprocess.run(cmd + coarse, capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("different DUT", result.stderr)
            self.assertFalse(stamp.exists())
            self.assertEqual(dut.read_bytes(), before[dut])
            subprocess.run(cmd + repaired + coarse, check=True)

            # The recorded hash still pins a campaign if its DUT needs restaging.
            dut.unlink()
            result = subprocess.run(cmd + coarse, capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("different DUT", result.stderr)
            self.assertFalse(dut.exists())
            subprocess.run(cmd + repaired + coarse, check=True)
            self.assertEqual(dut.read_bytes(), before[dut])

    def test_gen_pvt_probe_only_cli_and_env(self):
        with TemporaryDirectory() as td:
            pdk = make_synthetic_pdk(Path(td))
            for tag, args, env in (
                    ("cli", ["--pinned-pdk", str(pdk)], dict(os.environ)),
                    ("env", [], dict(os.environ, PINNED_PDK=str(pdk)))):
                out = Path(td) / tag
                subprocess.run([sys.executable, "-I",
                                str(REAL_DIV / "gen_pvt_requests.py"),
                                str(out), "--probe-only"] + args,
                               check=True, env=env)
                names = [r[0] for r in read_rows(out / "pinned-closure.csv")[1:]]
                self.assertEqual(names,
                                 [f"models/{n}" for n in MOS_CLOSURE]
                                 + [f"osdi/{n}.osdi" for n in OSDI_FOUR])
                self.assertEqual(read_rows(out / "pinned-closure.csv")[0],
                                 ["staged_name", "source_path", "sha256"])
                self.assertTrue((out / "probe" / "request.json").exists())

    def test_gen_mismatch_gain_via_PINNED_PDK_env(self):
        with TemporaryDirectory() as td:
            pdk = make_synthetic_pdk(Path(td))
            out = Path(td) / "out"
            subprocess.run([sys.executable, "-I",
                            str(CLOSED / "gen_mismatch_gain_requests.py"),
                            str(out)], check=True,
                           env=dict(os.environ, PINNED_PDK=str(pdk)))
            self.assertTrue((out / "points.json").exists())
            self.assertTrue(list((out / "dc").glob("*/request.json")))
            self.assertTrue(list((out / "loop").glob("*/request.json")))

    def test_gen_requests_checks_sibling_mismatch_defaults(self):
        sys.path.insert(0, str(CPMC))
        try:
            import gen_requests  # guarded by __main__: no writes on import
        finally:
            sys.path.remove(str(CPMC))
        with TemporaryDirectory() as td:
            pdk = make_synthetic_pdk(Path(td))
            models = pdk / "libs.tech" / "ngspice" / "models"
            sibling = pdk.parent / "ihp-sg13g2" / "libs.tech" / "ngspice" / "models"
            nominal = sibling / "sg13g2_moshv_mod.lib"
            mismatch = sibling / "sg13g2_moshv_mod_mismatch.lib"
            for library in (nominal, mismatch):
                (models / library.name).symlink_to(library)
            (models / "cornerMOShv.lib").write_text(
                f".lib mos_tt\n.include {nominal.name}\n.endl mos_tt\n"
                + "".join(f".lib {corner}\n.include {mismatch.name}\n.endl {corner}\n"
                          for corner in gen_requests.MISMATCH_CORNERS))

            enabled = (".subckt sg13_hv_nmos d g s b\n+ mm_ok=1\n.ends\n"
                       ".subckt sg13_hv_pmos d g s b\n+ mm_ok=1\n.ends\n")
            disabled = enabled.replace("mm_ok=1", "mm_ok=0")

            nominal.write_text(enabled)
            mismatch.write_text(disabled)
            with self.assertRaises(SystemExit) as cm:
                gen_requests.check_mismatch_enabled(models)
            self.assertIn("mm_ok guard", str(cm.exception))
            self.assertIn(f"mos_tt_mismatch: sg13_hv_nmos has mm_ok=0 in {mismatch}", str(cm.exception))
            self.assertIn(f"mos_fs_mismatch: sg13_hv_pmos has mm_ok=0 in {mismatch}", str(cm.exception))
            self.assertNotIn(str(nominal), str(cm.exception))

            for marker in (";", "$", "//"):
                with self.subTest(comment=marker):
                    # ngspice ends the comment on the physical line. The
                    # active default is on the following continuation.
                    mismatch.write_text(disabled.replace(
                        "d g s b\n", f"d g s b {marker} previous default mm_ok=1\n"))
                    with self.assertRaises(SystemExit) as cm:
                        gen_requests.check_mismatch_enabled(models)
                    for device in gen_requests.HV_DEVICES:
                        self.assertIn(f"{device} has mm_ok=0 in {mismatch}", str(cm.exception))

            nominal.write_text(disabled)
            mismatch.write_text(enabled.replace("d g s b\n", "d g s b ; previous mm_ok=0\n"))
            self.assertEqual(gen_requests.check_mismatch_enabled(models), [str(mismatch)])

            # All requested corners must pass, even if one uses different inputs.
            corner_lib = models / "cornerMOShv.lib"
            corner_lib.write_text(corner_lib.read_text().replace(
                f".lib mos_ff_mismatch\n.include {mismatch.name}",
                f".lib mos_ff_mismatch\n.include {nominal.name}"))
            with self.assertRaises(SystemExit) as cm:
                gen_requests.check_mismatch_enabled(models)
            self.assertIn(f"mos_ff_mismatch: sg13_hv_pmos has mm_ok=0 in {nominal}", str(cm.exception))

    def test_gen_otabuf_mc_reports_the_proof_after_writing_requests(self):
        sys.path.insert(0, str(CPMC))
        try:
            import gen_otabuf_mc
            import gen_otabuf_pvt_pinned
            from gen_requests import MISMATCH_CORNERS
        finally:
            sys.path.remove(str(CPMC))
        with TemporaryDirectory() as td:
            work = Path(td)
            pdk = make_synthetic_pdk(work)
            tech = pdk / "libs.tech" / "ngspice"
            corner_lib = tech / "models" / gen_otabuf_mc.SEED
            mismatch = tech / "models" / "sg13g2_moshv_mod_mismatch.lib"
            corner_lib.write_text("".join(
                f".lib {corner}\n.include {mismatch.name}\n.endl {corner}\n"
                for corner in MISMATCH_CORNERS))
            mismatch.write_text(".subckt sg13_hv_nmos d g s b\n+ mm_ok=1\n.ends\n"
                                ".subckt sg13_hv_pmos d g s b\n+ mm_ok=1\n.ends\n")
            fixture_inputs = [corner_lib, mismatch]
            fixture_inputs.extend(tech / "osdi" / f"{name}.osdi" for name in gen_otabuf_mc.OSDI)
            digests = {file.relative_to(tech).as_posix(): spp.sha256(file) for file in fixture_inputs}
            out = io.StringIO()
            with (mock.patch.object(gen_otabuf_pvt_pinned, "PINNED", digests),
                  mock.patch.object(gen_otabuf_mc, "HERE", work),
                  mock.patch.object(sys, "argv", [gen_otabuf_mc.PROG, "--pinned-pdk", str(pdk)]),
                  contextlib.redirect_stdout(out)):
                gen_otabuf_mc.main()

            self.assertEqual({p.name for p in work.glob("*.request.json")}, {
                "otabuf_mc.request.json", "otabuf_mc_negative_control.request.json",
                "otabuf_mc_positive_probe.request.json",
            })
            self.assertIn(f"(proof read from {mismatch})", out.getvalue().splitlines()[-1])


    def test_gen_rerun319_stage_pinned_imported(self):
        sys.path.insert(0, str(BWM))
        try:
            import gen_rerun319
        finally:
            sys.path.remove(str(BWM))
        with TemporaryDirectory() as td:
            pdk = make_synthetic_pdk(Path(td))
            decks = Path(td) / "decks"
            decks.mkdir()
            (decks / "arm.sp").write_text(
                ".lib models/cornerMOShv.lib mos_tt\n"
                ".lib models/cornerRES.lib res_typ\n")
            rows = gen_rerun319.stage_pinned(pdk, decks, "fixture-arm")
            self.assertEqual([r[0] for r in rows],
                             [f"models/{n}" for n in MOS_CLOSURE]
                             + [f"osdi/{n}.osdi"
                                for n in gen_rerun319.OSDI_NAMES])
            with self.assertRaises(SystemExit):
                gen_rerun319.stage_pinned(pdk, decks / "empty", "empty-arm")

    def test_gen_rerun319_verifies_both_pins_and_resolved_model_bytes(self):
        sys.path.insert(0, str(BWM))
        try:
            import gen_rerun319
        finally:
            sys.path.remove(str(BWM))
        with TemporaryDirectory() as td:
            root = Path(td)
            pdk = make_synthetic_pdk(root)
            sibling = root / "ihp-sg13g2"
            revisions = []
            for tree in (pdk, sibling):
                for args in (("init", "-q"), ("add", "."),
                             ("-c", "user.name=Test", "-c", "user.email=t@example.org",
                              "commit", "-qm", "Pin fixture")):
                    subprocess.run(["git", "-C", str(tree), *args], check=True)
                revisions.append(subprocess.check_output(
                    ["git", "-C", str(tree), "rev-parse", "HEAD"], text=True).strip())
            cmos5l_pin, sg13g2_pin = revisions
            readme = root / "README.md"
            readme.write_text(cold_start_readme(cmos5l_pin))
            with self.assertRaisesRegex(SystemExit, f"at {sg13g2_pin}.*pins {SG13G2_PIN}"):
                gen_rerun319.resolve_render_pdk(str(pdk), readme)

            readme.write_text(cold_start_readme(cmos5l_pin).replace(SG13G2_PIN, sg13g2_pin))
            resolved, pins = gen_rerun319.resolve_render_pdk(str(pdk), readme)
            self.assertEqual(resolved, pdk)
            self.assertEqual(pins, {pdk: cmos5l_pin, sibling: sg13g2_pin})
            decks = root / "decks"
            decks.mkdir()
            (decks / "arm.sp").write_text(".lib models/cornerRES.lib res_typ\n")
            rows = gen_rerun319.stage_pinned(pdk, decks, "fixture-arm")
            gen_rerun319.verify_staged_models(rows, pins)

            card = sibling / "libs.tech/ngspice/models/resistors_mod.lib"
            card.write_text("* wrong resistor data at the pinned HEAD\n")
            rows = gen_rerun319.stage_pinned(pdk, decks, "fixture-arm")
            with self.assertRaisesRegex(SystemExit, "resistors_mod.lib: staged bytes.*differ"):
                gen_rerun319.verify_staged_models(rows, pins)


if __name__ == "__main__":
    unittest.main()
