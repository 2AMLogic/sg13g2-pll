#!/usr/bin/env python3
"""Offline self-test for the shared `phase` of the lock-detector batch launchers (issue #739).

    python3 -I test_batch_grid_phase.py

Stdlib `unittest`, offline, no PDK / ngspice / fleet.  run_batch.sh,
run_batch_db36732.sh and run_rerun328.sh source ONE `phase` from
batch_submit.sh and choose at each call what happens to a unit that fails the
first retry: `fatal` for the first two, `retry2` for run_rerun328.sh.  This
file runs each launcher the way its record does, under a PATH that holds only
recording stand-ins for `klt` and for the `python3` the launchers use to call
their driver -- so no real `klt` can be reached and nothing is submitted.

The stand-ins (STUB below) answer synthetically: `klt sim` writes the report a
case asks for and exits with its rc; a driver verb writes the request and
report scaffolding the next step reads, or fails before doing anything.  The
`--dry-run` cases instead run the real phase0 generator, so the decks a dry run
validates are the real ones.  Nothing is simulated and no measurement is
claimed.

The launchers run as copies on a disposable stand (Launcher): `$HERE/..` is the
stand, so `reduce` writes into the stand's `corners/`, never the repo's.  The
drivers, templates and snapshots they read are symlinked to the real ones.

Run from the repo root:
    python3 -B sim/sg13cmos5l-lock-detector-window/testbench/test_batch_grid_phase.py
"""
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = pathlib.Path(__file__).resolve().parent
LAUNCHERS = {"batch": "run_batch.sh", "db36732": "run_batch_db36732.sh", "rerun328": "run_rerun328.sh"}
SHELLS = ("batch_submit.sh",) + tuple(LAUNCHERS.values())
MODULE = {"batch": "batch_grid", "db36732": "batch_grid_db36732", "rerun328": "batch_grid_rerun328"}
PHASES = ("phase0", "phase1", "phase2")
STANDARD = ("batch", "db36732")
DRY_NOTICE = "[batch] --dry-run: later phases depend on phase0/1 results and are generated only after them."

# Recording stand-in for `klt` and for `python3` as the launchers call their
# driver; argv[0] selects.  Every invocation is appended as one JSON line to
# $BATCH_TEST_REC/<name>.jsonl.  `python3 -c` and anything that is not a
# driver's `-I <batch_grid*.py> <verb>` run for real; a driver verb runs for
# real too when $BATCH_TEST_PY_REAL is set, fails before doing anything when
# $BATCH_TEST_PY_FAIL names it (`verb[:phase][=rc]`), and is answered
# synthetically otherwise.  `klt sim` follows $BATCH_TEST_KLT_SCRIPT, a JSON
# object per request directory (default key `*`): rc, report status and the
# unit ids reported as errored.
STUB = r'''
import json
import os
import pathlib
import shutil
import sys

name = pathlib.Path(sys.argv[0]).name
args = sys.argv[1:]
env = os.environ
with open(os.path.join(env["BATCH_TEST_REC"], name + ".jsonl"), "a") as f:
    f.write(json.dumps({"argv": args, "cwd": os.getcwd()}) + "\n")
REAL = env["BATCH_TEST_REAL_PYTHON"]


def real():
    os.execv(REAL, [REAL] + args)


def units_of(d):
    p = d / "units.json"
    return json.loads(p.read_text()) if p.exists() else []


def write_request(d, uids):
    for uid in uids:
        (d / "decks").mkdir(parents=True, exist_ok=True)
        (d / "decks" / (uid + ".sp")).write_text("* synthetic deck %s\n" % uid)
    (d / "request.json").write_text(json.dumps(
        {"synthetic": True, "decks": [{"id": u, "deck": "decks/%s.sp" % u} for u in uids]}, indent=2) + "\n")
    (d / "units.json").write_text(json.dumps(uids, indent=2) + "\n")
    print("wrote %s (%d decks)" % (d / "request.json", len(uids)))


if name == "klt":
    opts, pos = {}, []
    i = 0
    while i < len(args):
        a = args[i]
        if a in ("-o", "--report-out", "--backend", "--format", "--wait-for-capacity"):
            opts[a] = args[i + 1]
            i += 2
            continue
        if a.startswith("-"):
            opts[a] = True
        else:
            pos.append(a)
        i += 1
    assert pos[0] == "sim", args
    d = pathlib.Path(pos[1]).parent
    if "--dry-run" in opts:
        print(json.dumps({"dry_run": True, "units": len(units_of(d))}))
        sys.exit(int(env.get("BATCH_TEST_KLT_DRY_RC", "0")))
    script = json.loads(env.get("BATCH_TEST_KLT_SCRIPT", "{}"))
    plan = script.get(d.name, script.get("*", {"rc": 0, "status": "pass", "bad": []}))
    rc, status = plan["rc"], plan["status"]
    job = "klt-sim-synth-%s" % d.name
    (d / "stdout.json").write_text(json.dumps({"job_id": job}) + "\n")
    (d / "stderr.log").write_text("".join(
        "synthetic klt sim line %d: %s rc=%d status=%s\n" % (k, d.name, rc, status) for k in range(1, 8)))
    if rc in (0, 4):
        pathlib.Path(opts["--report-out"]).write_text(json.dumps({"status": status, "job_id": job, "units": [
            {"id": u, "status": "error" if u in plan["bad"] else "pass"} for u in units_of(d)]}, indent=1) + "\n")
    sys.exit(rc)

if args[:1] != ["-I"] or len(args) < 3 or not pathlib.Path(args[1]).name.startswith("batch_grid"):
    real()
stem, verb, rest = pathlib.Path(args[1]).stem, args[2], args[3:]
phase = rest[1] if verb in ("gen", "retry", "retry2") and len(rest) > 1 else None
for spec in env.get("BATCH_TEST_PY_FAIL", "").split():
    head, _, rc = spec.partition("=")
    want_verb, _, want_phase = head.partition(":")
    if verb == want_verb and want_phase in ("", phase):
        print("synthetic failure: %s.py %s" % (stem, " ".join(rest)), file=sys.stderr)
        sys.exit(int(rc or 3))
if env.get("BATCH_TEST_PY_REAL"):
    real()
work = pathlib.Path(rest[0])
if verb == "src":
    (work / "src").mkdir(parents=True, exist_ok=True)
    (work / "src" / "synthetic.txt").write_text(stem + "\n")
    print("materialised synthetic sources from %s into %s" % (stem, work / "src"))
elif verb == "gen":
    write_request(work / rest[1], ["%s_u%d" % (rest[1], k) for k in range(1, 5)])
elif verb in ("retry", "retry2"):
    previous = work / (rest[1] + ("_retry" if verb == "retry2" else ""))
    if not (previous / "report.json").exists():
        raise SystemExit("synthetic %s: %s/report.json missing" % (verb, previous))
    bad = [u["id"] for u in json.loads((previous / "report.json").read_text())["units"]
           if u.get("status") != "pass"]
    for tier in ("_retry", "_retry2"):
        shutil.rmtree(work / (rest[1] + tier), ignore_errors=True)
    if verb == "retry" and not bad:
        print("no errored units in %s" % rest[1])
    else:
        write_request(work / (rest[1] + "_" + verb), bad)
        for uid in bad:
            print("[solver-%s] %s" % (verb, uid), file=sys.stderr)
elif verb == "reduce":
    corners = pathlib.Path(rest[1])
    corners.mkdir(parents=True, exist_ok=True)
    (corners / ("synthetic_%s%s.txt" % (stem, "_nominal" if "--nominal" in rest else ""))).write_text(
        stem + " " + " ".join(rest[2:]) + "\n")
    print("synthetic reduce of %s" % work, file=sys.stderr)
else:
    real()
'''


def plan(rc=0, status="pass", bad=()):
    """One request directory's klt outcome: exit code, report status, errored unit ids."""
    return {"rc": rc, "status": status, "bad": list(bad)}


def unit(phase, k=1):
    return "%s_u%d" % (phase, k)


def build_tree(testbench, dest):
    """Copy the launchers' shell files of `testbench` under dest and symlink everything else.

    `$HERE/..` is then `dest`, so a launcher's reduce writes into dest/corners
    and never into the repo's; the drivers the launchers hand to python3 are
    symlinks, and a driver's own `Path(__file__).resolve()` finds its real
    templates and snapshots.
    """
    tb = dest / "sim" / "sg13cmos5l-lock-detector-window" / "testbench"
    tb.mkdir(parents=True)
    (tb.parent / "corners").mkdir()
    for p in testbench.iterdir():
        if p.name in SHELLS:
            shutil.copy2(p, tb / p.name)
        else:
            os.symlink(p, tb / p.name)
    return tb


def write_stubs(dest):
    dest.mkdir(parents=True, exist_ok=True)
    (dest / "stub.py").write_text("#!%s\n%s" % (sys.executable, STUB))
    (dest / "stub.py").chmod(0o755)
    for name in ("klt", "python3"):
        os.symlink("stub.py", dest / name)
    return dest


def _records(path):
    return [json.loads(line) for line in path.read_text().splitlines()] if path.exists() else []


class Run:
    """One launcher run: exit status, streams, and what the stand-ins were asked."""

    def __init__(self, proc, work, rec):
        self.rc, self.out, self.err, self.work = proc.returncode, proc.stdout, proc.stderr, work
        self.klt = _records(rec / "klt.jsonl")
        calls = [c["argv"] for c in _records(rec / "python3.jsonl") if c["argv"][:1] == ["-I"]]
        self.py = [(pathlib.Path(a[1]).stem, a[2], a[3:]) for a in calls]  # driver calls, not the `-c` status reads

    def submits(self):
        """Request directories in submission order, as `klt sim` was asked for them."""
        return [pathlib.Path(a).parent.name for c in self.klt for a in c["argv"] if a.endswith("/request.json")]

    def driver(self, verb, phase=None):
        """The driver's arguments after `verb [phase]`, for each such call."""
        return [rest for _, v, rest in self.py if v == verb and (phase is None or rest[1:2] == [phase])]


class Launcher:
    """A disposable stand for the three launchers of `testbench` and the stand-ins they run under."""

    def __init__(self, testbench=HERE, dest=None):
        self._tmp = None if dest else tempfile.TemporaryDirectory(prefix="lockdet-batch-tree.")
        self.root = pathlib.Path(dest or self._tmp.name)
        self.testbench = build_tree(testbench, self.root)
        self.tmpdir = self.root / "tmp"
        self.tmpdir.mkdir()
        self.corners = self.testbench.parent / "corners"
        self.bin = write_stubs(self.root / "bin")
        self._runs = 0

    def close(self):
        if self._tmp:
            self._tmp.cleanup()

    def launch(self, case, *argv, script=None, fail="", real=False, env=None, seed=None, default_workdir=False):
        """Run LAUNCHERS[case] with `argv` under the stand-ins; returns a Run.

        `seed(work)` prepares WORKDIR before the launcher sees it.  With
        default_workdir the launcher makes its own directory in the stand's
        TMPDIR and the Run reports the path printed by the launcher.
        """
        self._runs += 1
        d = self.root / "runs" / str(self._runs)
        work, rec = d / "work", d / "rec"
        work.mkdir(parents=True)
        rec.mkdir()
        e = {"PATH": os.pathsep.join([str(self.bin), "/usr/bin", "/bin"]),
             "HOME": os.environ.get("HOME", "/nonexistent"),
             "BATCH_TEST_REC": str(rec), "BATCH_TEST_REAL_PYTHON": sys.executable,
             "BATCH_TEST_KLT_SCRIPT": json.dumps(script or {}), "BATCH_TEST_PY_FAIL": fail}
        if real:
            e["BATCH_TEST_PY_REAL"] = "1"
        if default_workdir:
            e["TMPDIR"] = str(self.tmpdir)
        else:
            e["WORKDIR"] = str(work)
        e.update(env or {})
        if seed:
            seed(work)
        proc = subprocess.run([str(self.testbench / LAUNCHERS[case])] + list(argv), cwd=self.root, env=e,
                              capture_output=True, text=True)
        if default_workdir:
            work = pathlib.Path(re.search(r"^\[batch\] WORKDIR=(.+)$", proc.stderr, re.M).group(1))
        return Run(proc, work, rec)


def passed_phase0(work):
    """What a completed, passing phase0 leaves in a reused WORKDIR."""
    (work / "phase0").mkdir()
    (work / "phase0" / "report.json").write_text(json.dumps({"status": "pass", "units": []}))


class SharedPhase(unittest.TestCase):
    """One stand for the repo's launchers; every launch starts with an empty stand `corners/`."""

    @classmethod
    def setUpClass(cls):
        cls.stand = Launcher()

    @classmethod
    def tearDownClass(cls):
        cls.stand.close()

    def launch(self, *a, **kw):
        """Launch on a fresh WORKDIR (the stand's own) and an empty `corners/`, so `written()` is this run's."""
        for p in self.stand.corners.iterdir():
            p.unlink()
        return self.stand.launch(*a, **kw)

    def decks(self, run, phase):
        return sorted(p.name for p in (run.work / phase / "decks").iterdir())

    def report(self, run, name):
        return json.loads((run.work / name / "report.json").read_text())

    @staticmethod
    def last_line(text):
        return text.strip().splitlines()[-1]

    def written(self):
        return sorted(p.name for p in self.stand.corners.iterdir())

    # ------------------------------------------------------------- dry run
    def test_dry_run_validates_phase0_with_the_real_generator_and_stops(self):
        for case in LAUNCHERS:
            with self.subTest(launcher=case):
                r = self.launch(case, "--dry-run", real=True)
                self.assertEqual(r.rc, 0, r.err)
                self.assertEqual(r.submits(), ["phase0"])
                self.assertEqual(r.klt[0]["argv"], ["sim", "--dry-run", "--backend", "batch",
                                                    "%s/phase0/request.json" % r.work, "-o",
                                                    "%s/phase0/out" % r.work, "--format", "json"])
                self.assertEqual(len(self.decks(r, "phase0")), 15)
                self.assertEqual(json.loads((r.work / "phase0" / "dryrun.json").read_text()),
                                 {"dry_run": True, "units": 15})
                self.assertIn("[batch] dry-run OK: %s/phase0" % r.work, r.err)
                self.assertEqual(self.last_line(r.err), DRY_NOTICE)
                self.assertEqual([v for _, v, _ in r.py if v != "src"], ["gen"])
                self.assertEqual(r.driver("gen", "phase0"), [[str(r.work), "phase0"]])
                self.assertFalse((r.work / "phase0_retry").exists())
                self.assertEqual(self.written(), [])

    def test_nominal_dry_run_validates_the_three_nominal_decks(self):
        r = self.launch("batch", "--dry-run", real=True, env={"NOMINAL_ONLY": "1"})
        self.assertEqual(r.rc, 0, r.err)
        self.assertEqual(self.decks(r, "phase0"), ["C_XCW_27.sp", "C_XDW.XC1_27.sp", "R_res_typ_27.sp"])
        self.assertEqual(r.driver("gen", "phase0"), [[str(r.work), "phase0", "--nominal"]])

    def test_a_failed_dry_run_exits_with_klt_status(self):
        for case in LAUNCHERS:
            with self.subTest(launcher=case):
                r = self.launch(case, "--dry-run", real=True, env={"BATCH_TEST_KLT_DRY_RC": "9"})
                self.assertEqual((r.rc, r.submits()), (9, ["phase0"]))

    def test_without_workdir_the_launcher_keeps_a_mktemp_directory(self):
        r = self.launch("batch", "--dry-run", real=True, default_workdir=True)
        self.assertEqual(r.rc, 0, r.err)
        self.assertEqual(r.work.resolve().parent, self.stand.tmpdir.resolve())
        self.assertTrue(r.work.name.startswith("lockdet-batch."), r.work)
        self.assertTrue((r.work / "phase0" / "dryrun.json").exists())

    # ------------------------------------------------------------ live mode
    def test_passing_grid_submits_each_phase_once_then_reduces(self):
        for case in LAUNCHERS:
            with self.subTest(launcher=case):
                r = self.launch(case)
                self.assertEqual(r.rc, 0, r.err)
                self.assertEqual(r.submits(), list(PHASES))
                self.assertEqual([self.report(r, p)["status"] for p in PHASES], ["pass"] * 3)
                self.assertFalse((r.work / "phase0_retry").exists())
                self.assertEqual(self.last_line(r.err),
                                 "[batch] done; evidence in %s, CSVs in %s" % (r.work, self.stand.corners))
                self.assertIn('[batch] "job_id": "klt-sim-synth-phase0"', r.err)
                self.assertEqual(r.driver("reduce"), [[str(r.work), str(self.stand.corners)]])
                self.assertEqual(self.written(), ["synthetic_%s.txt" % MODULE[case]])

    def test_each_launcher_drives_its_own_module_through_gen_retry_and_reduce(self):
        for case in LAUNCHERS:
            with self.subTest(launcher=case):
                r = self.launch(case)
                self.assertEqual(r.rc, 0, r.err)
                self.assertEqual(sorted(set(stem for stem, _, _ in r.py)), [MODULE[case]])
                self.assertEqual([(v, rest[1:2] if v != "reduce" else []) for _, v, rest in r.py],
                                 ([("src", [])] if case == "db36732" else [])
                                 + [step for p in PHASES for step in (("gen", [p]), ("retry", [p]))]
                                 + [("reduce", [])])
                self.assertEqual(r.driver("reduce"), [[str(r.work), str(self.stand.corners)]])

    def test_flags_and_environment_reach_the_commands(self):
        r = self.launch("batch", script={"phase0": plan(4, "error", [unit("phase0")])},
                        env={"NOMINAL_ONLY": "1", "WAIT_FOR_CAPACITY": "42"})
        self.assertEqual(r.rc, 0, r.err)
        self.assertEqual(r.klt[0]["argv"], ["sim", "--backend", "batch", "--wait-for-capacity", "42",
                                           "%s/phase0/request.json" % r.work, "-o", "%s/phase0/out" % r.work,
                                           "--format", "json", "--report-out", "%s/phase0/report.json" % r.work])
        self.assertEqual(r.klt[1]["argv"][5], "%s/phase0_retry/request.json" % r.work)
        self.assertEqual(r.driver("gen", "phase1"), [[str(r.work), "phase1", "--nominal"]])
        self.assertEqual(r.driver("retry", "phase0"), [[str(r.work), "phase0"]])
        self.assertEqual(r.driver("reduce"), [[str(r.work), str(self.stand.corners), "--nominal"]])
        self.assertEqual(self.written(), ["synthetic_batch_grid_nominal.txt"])

    def test_a_passing_phase_is_resumed_not_resubmitted(self):
        for case in LAUNCHERS:
            with self.subTest(launcher=case):
                r = self.launch(case, seed=passed_phase0)
                self.assertEqual(r.rc, 0, r.err)
                self.assertEqual(r.submits(), ["phase1", "phase2"])
                self.assertIn("[batch] %s/phase0 already complete, skipped" % r.work, r.err)
                self.assertEqual(r.driver("gen", "phase0"), [[str(r.work), "phase0"]])
                self.assertEqual(r.driver("retry", "phase0"), [[str(r.work), "phase0"]])

    def test_first_retry_success_continues_the_grid(self):
        script = {p: plan(4, "error", [unit(p)]) for p in PHASES}
        script["phase2_retry"] = plan(4, "pass")
        for case in LAUNCHERS:
            with self.subTest(launcher=case):
                r = self.launch(case, script=script)
                self.assertEqual(r.rc, 0, r.err)
                self.assertEqual(r.submits(), [p + t for p in PHASES for t in ("", "_retry")])
                self.assertEqual(r.driver("retry", "phase1"), [[str(r.work), "phase1"]])
                self.assertNotIn("retry2", [v for _, v, _ in r.py])
                self.assertNotIn("ERROR", r.err)
                self.assertNotIn("WARN", r.err)
                self.assertEqual(self.report(r, "phase0_retry")["status"], "pass")

    def test_standard_launchers_exit_1_whenever_the_first_retry_still_fails(self):
        for case in STANDARD:
            for phase in PHASES:
                for rc, status in ((4, "error"), (0, "error"), (4, "partial"), (4, "pass-with-warning")):
                    with self.subTest(launcher=case, phase=phase, retry=(rc, status)):
                        r = self.launch(case, script={phase: plan(4, "error", [unit(phase)]),
                                                      phase + "_retry": plan(rc, status, [unit(phase)])})
                        self.assertEqual(r.rc, 1)
                        self.assertEqual(r.submits(), list(PHASES[:PHASES.index(phase)]) + [phase, phase + "_retry"])
                        self.assertEqual(self.last_line(r.err), "ERROR: unit(s) failed even with trtol=1 in %s "
                                                                 "-- see %s/%s_retry/report.json" % (phase, r.work, phase))
                        self.assertEqual(r.driver("gen"), [[str(r.work), p] for p in PHASES[:PHASES.index(phase) + 1]])
                        self.assertEqual(r.driver("reduce"), [])
                        self.assertNotIn("retry2", [v for _, v, _ in r.py])
                        self.assertEqual(self.written(), [])

    def test_rerun328_second_tier_passing_continues_without_a_warning(self):
        r = self.launch("rerun328", script={"phase0": plan(4, "error", [unit("phase0"), unit("phase0", 2)]),
                                            "phase0_retry": plan(4, "error", [unit("phase0", 2)])})
        self.assertEqual(r.rc, 0, r.err)
        self.assertEqual(r.submits(), ["phase0", "phase0_retry", "phase0_retry2", "phase1", "phase2"])
        self.assertEqual(r.driver("retry2", "phase0"), [[str(r.work), "phase0"]])
        self.assertEqual([u["id"] for u in self.report(r, "phase0_retry2")["units"]], [unit("phase0", 2)])
        self.assertNotIn("WARN", r.err)
        self.assertNotIn("ERROR", r.err)

    def test_rerun328_unit_failing_every_tier_is_warned_about_and_reduced(self):
        for phase in PHASES:
            with self.subTest(phase=phase):
                r = self.launch("rerun328", script={phase: plan(4, "error", [unit(phase)]),
                                                    phase + "_retry": plan(4, "error", [unit(phase)]),
                                                    phase + "_retry2": plan(4, "error", [unit(phase)])})
                self.assertEqual(r.rc, 0, r.err)
                self.assertEqual(r.submits(), [p + t for p in PHASES
                                               for t in (("", "_retry", "_retry2") if p == phase else ("",))])
                self.assertIn("WARN: unit(s) failed every solver tier in %s -- see %s/%s_retry2/report.json; "
                              "reduce emits NA row(s)" % (phase, r.work, phase), r.err)
                self.assertNotIn("ERROR", r.err)
                self.assertEqual(r.driver("reduce"), [[str(r.work), str(self.stand.corners)]])
                self.assertEqual(self.written(), ["synthetic_batch_grid_rerun328.txt"])
                self.assertLess(r.err.index("WARN: unit(s) failed every solver tier in %s" % phase),
                                r.err.index("[batch] done"))

    def test_a_failed_submit_exits_with_its_status_at_every_tier(self):
        for case in LAUNCHERS:
            for tier, rc in (("phase1", 7), ("phase1_retry", 3), ("phase2", 2)):
                with self.subTest(launcher=case, request=tier, rc=rc):
                    r = self.launch(case, script={"phase0": plan(4, "error", [unit("phase0")]),
                                                  "phase1": plan(4, "error", [unit("phase1")]),
                                                  tier: plan(rc, "error")})
                    self.assertEqual(r.rc, rc)
                    self.assertEqual(r.submits()[-1], tier)
                    self.assertIn("ERROR: klt sim batch submit failed (rc=%d) for %s/%s -- see %s/%s/stderr.log." % (
                        rc, r.work, tier, r.work, tier), r.err)
                    self.assertIn("       Report this error; do NOT fall back to running the grid locally.", r.err)
                    self.assertIn("synthetic klt sim line 3", r.err)  # tail -5 of the 7-line stderr.log
                    self.assertNotIn("synthetic klt sim line 2", r.err)
                    self.assertEqual(r.driver("reduce"), [])
        for tier, rc in (("phase0_retry2", 7), ("phase2_retry2", 9)):
            with self.subTest(launcher="rerun328", request=tier, rc=rc):
                r = self.launch("rerun328", script={"phase0": plan(4, "error", [unit("phase0")]),
                                                    "phase0_retry": plan(4, "error", [unit("phase0")]),
                                                    "phase2": plan(4, "error", [unit("phase2")]),
                                                    "phase2_retry": plan(4, "error", [unit("phase2")]),
                                                    tier: plan(rc, "error")})
                self.assertEqual(r.rc, rc)
                self.assertEqual(r.submits()[-1], tier)
                self.assertNotIn("WARN", r.err)
                self.assertEqual(r.driver("reduce"), [])

    def test_driver_failures_exit_with_their_status(self):
        for case in LAUNCHERS:
            for fail, rc, stopped_at in (("gen:phase1=3", 3, "phase0"), ("retry:phase2=1", 1, "phase2"),
                                         ("reduce=2", 2, "reduce")):
                with self.subTest(launcher=case, fail=fail):
                    r = self.launch(case, fail=fail)
                    self.assertEqual(r.rc, rc)
                    self.assertIn("synthetic failure: %s.py" % MODULE[case], r.err)
                    self.assertNotIn("[batch] done", r.err)
                    if stopped_at == "reduce":
                        self.assertEqual(r.driver("reduce"), [[str(r.work), str(self.stand.corners)]])
                    else:
                        self.assertEqual(r.submits()[-1], stopped_at)
                        self.assertEqual(r.driver("reduce"), [])
        with self.subTest(launcher="db36732", fail="src=4"):
            r = self.launch("db36732", fail="src=4")
            self.assertEqual((r.rc, r.submits()), (4, []))
        with self.subTest(launcher="rerun328", fail="retry2:phase0=5"):
            r = self.launch("rerun328", fail="retry2:phase0=5",
                            script={"phase0": plan(4, "error", [unit("phase0")]),
                                    "phase0_retry": plan(4, "error", [unit("phase0")])})
            self.assertEqual((r.rc, r.submits()), (5, ["phase0", "phase0_retry"]))

    # -------------------------------------------------- the choice itself
    def test_phase_requires_a_known_second_retry_choice_before_generating_anything(self):
        driver = self.stand.root / "driver.sh"
        driver.write_text(
            '#!/usr/bin/env bash\nset -euo pipefail\n'
            'HERE="$1"; WORKDIR="$2"; DRY=1; WAIT_FOR_CAPACITY=600; DRIVER="$HERE/batch_grid.py"\n'
            'gen() { echo "gen $1" >>"$WORKDIR/gen.log"; }\n'
            'source "$HERE/batch_submit.sh"\nphase phase0 "$3"\necho "phase returned"\n')
        work, rec = self.stand.root / "choice-work", self.stand.root / "choice-rec"
        for choice, shown in (("", "<unset>"), ("bogus", "bogus"), ("retry", "retry"), ("FATAL", "FATAL")):
            with self.subTest(choice=choice):
                for d in (work, rec):
                    shutil.rmtree(d, ignore_errors=True)
                    d.mkdir()
                p = subprocess.run(["bash", str(driver), str(self.stand.testbench), str(work), choice],
                                   env={"PATH": os.pathsep.join([str(self.stand.bin), "/usr/bin", "/bin"]),
                                        "BATCH_TEST_REC": str(rec), "BATCH_TEST_REAL_PYTHON": sys.executable},
                                   capture_output=True, text=True)
                self.assertEqual((p.returncode, p.stdout), (2, ""))
                self.assertEqual(p.stderr,
                                 "phase: second-retry choice must be fatal or retry2, got '%s' for phase0\n" % shown)
                self.assertFalse((work / "gen.log").exists())
                self.assertEqual(list(rec.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
