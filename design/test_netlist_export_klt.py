#!/usr/bin/env python3
"""Tests for `netlist.sh --klt`, the klt-routed export mode of
design/lib/netlist-export.sh (issue #685).

Run: python3 design/test_netlist_export_klt.py

Offline and tool-free: a temporary copy of design/ is netlisted through each
wrapper with a stub `xschem` and a stub `klt` on PATH. Each stub records every
invocation and writes the same canned xschem export, so these tests pin what
the exporter itself controls -- `--klt` never runs `xschem` (not even for the
banner's version probe), both modes turn one xschem export into one byte
sequence (banner included), `--check` holds across modes, and a failed klt run
fails the export. That the real `klt netlist` and a raw xschem write the same
bytes is a property of the tools, not of this repo: it is checked live with
`netlist.sh --klt --check` against the committed exports, which the CI
regeneration gate keeps equal to the default path's output.
"""

import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from typing import NamedTuple

HERE = Path(__file__).resolve().parent
TOP = "loop_filter"

EMIT = r"""#!/usr/bin/env bash
set -euo pipefail
sch="$1"
out="$2"
d="$(cd "$(dirname "$sch")" && pwd)"
t="$(basename "$sch" .sch)"
cat >"$out" <<RAW
** sch_path: $d/$t.sch
**.subckt $t A B
*.ipin A
*.iopin B
XI1 A B B inv_hv
R1 A B 1k
C1 B 0 1f
**.ends

* expanding   symbol:  inv_hv.sym # of pins=3

** sym_path: $d/inv_hv.sym
** sch_path: $d/inv_hv.sch
.subckt inv_hv A Y VDD
XM1 Y A Y VDD sg13_hv_nmos w=1u l=0.13u
.ends
.end
RAW
"""

XSCHEM = r"""#!/usr/bin/env bash
set -euo pipefail
printf '%s\0' "$#" "$@" >>"$STUB_CALLS/xschem.calls"
case " $* " in
  *" --version "*)
    cat <<'VERSION'
XSCHEM V9.9.9
Copyright (C) stub
VERSION
    exit 0 ;;
esac
out=""
sch=""
while [ $# -gt 0 ]; do
  case "$1" in
    -o) out="$2"; shift 2 ;;
    --rcfile) shift 2 ;;
    -*) shift ;;
    *) sch="$1"; shift ;;
  esac
done
"$STUB_EMIT" "$sch" "$out/$(basename "$sch" .sch).spice"
exit 10
"""

KLT = r"""#!/usr/bin/env bash
set -euo pipefail
printf '%s\0' "$#" "$@" >>"$STUB_CALLS/klt.calls"
[ "${1:-}" = netlist ] || { echo "stub klt: expected 'netlist'" >&2; exit 2; }
shift
out=""
sch=""
while [ $# -gt 0 ]; do
  case "$1" in
    -o) out="$2"; shift 2 ;;
    --rcfile|--xschem-binary|--timeout-s|--backend|--format) shift 2 ;;
    -*) shift ;;
    *) sch="$1"; shift ;;
  esac
done
"$STUB_EMIT" "$sch" "$out"
report='{"schema_version": 1, "status": "generated", "xschem": {"binary": "stub", "version": "9.9.9"}}'
printf '%s\n' "${STUB_KLT_REPORT-${report}}"
if [ -n "${STUB_KLT_FAIL:-}" ]; then
  printf '%s\n' '{"schema_version": 1, "error": {"command": "netlist", "message": "stub klt: xschem did not complete within 120.0s and was stopped", "code": "timeout"}}' >&2
  exit 120
fi
"""


class Wrapper(NamedTuple):
    script: str
    design_rel: str
    generated_by: str
    banner_suffix: str


WRAPPERS = (
    Wrapper("netlist.sh", "design/", "design/netlist.sh", ""),
    Wrapper(
        "sg13cmos5l/netlist.sh",
        "design/sg13cmos5l/",
        "design/sg13cmos5l/netlist.sh",
        " (SG13CMOS5L)",
    ),
)


def calls(path):
    if not path.exists():
        return []
    # Each call writes argc followed by its arguments, all NUL-terminated.
    fields = iter(path.read_bytes().split(b"\0")[:-1])
    records = []
    for argc in fields:
        records.append([os.fsdecode(next(fields)) for _ in range(int(argc))])
    return records


class KltMode(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix="netlist-export-klt-"))
        self.addCleanup(shutil.rmtree, self.root, True)
        self.repo = self.root / "repo"
        shutil.copytree(
            HERE, self.repo / "design", ignore=shutil.ignore_patterns("__pycache__")
        )
        self.calls = self.root / "calls"
        self.calls.mkdir()
        xs_dir = self.root / "xsbin"
        klt_dir = self.root / "kltbin"
        xs_dir.mkdir()
        klt_dir.mkdir()
        self.emit = self.install(xs_dir, "emit-raw", EMIT)
        self.xschem = self.install(xs_dir, "xschem", XSCHEM)
        self.klt = self.install(klt_dir, "klt", KLT)

    @staticmethod
    def install(directory, name, source):
        path = directory / name
        path.write_text(source)
        path.chmod(0o755)
        return path

    def path(self, with_klt):
        entries = [str(self.xschem.parent)]
        if with_klt:
            entries.append(str(self.klt.parent))
        for entry in os.environ.get("PATH", os.defpath).split(os.pathsep):
            if entry and (with_klt or not Path(entry, "klt").exists()):
                entries.append(entry)
        return os.pathsep.join(entries)

    def netlist(self, wrapper, *args, with_klt=True, extra_env=None):
        env = {k: v for k, v in os.environ.items() if k not in ("PDK_ROOT", "PDK")}
        env.update(
            PATH=self.path(with_klt),
            STUB_CALLS=str(self.calls),
            STUB_EMIT=str(self.emit),
        )
        if extra_env:
            env.update(extra_env)
        return subprocess.run(
            ["bash", str(self.repo / "design" / wrapper.script), *args],
            cwd=self.repo,
            env=env,
            capture_output=True,
            text=True,
            timeout=120,
            check=False,
        )

    def export(self, wrapper):
        return self.repo / wrapper.design_rel / "netlist" / f"{TOP}.spice"

    def committed(self, wrapper):
        rel = wrapper.design_rel.removeprefix("design/")
        return HERE / rel / "netlist" / f"{TOP}.spice"

    def restore(self, wrapper):
        shutil.copyfile(self.committed(wrapper), self.export(wrapper))

    def clear_calls(self):
        for log in self.calls.glob("*.calls"):
            log.unlink()

    def assert_ok(self, done):
        self.assertEqual(done.returncode, 0, done.stderr)
        return done

    def test_stub_log_preserves_argument_and_call_boundaries(self):
        expected = [
            ["--version", "with space\tand tab", "line\nbreak", ""],
            ["--version", "", "carriage\rreturn"],
        ]
        for args in expected:
            subprocess.run(
                [self.xschem, *args],
                env={**os.environ, "STUB_CALLS": str(self.calls)},
                capture_output=True,
                check=True,
            )
        self.assertEqual(calls(self.calls / "xschem.calls"), expected)

    def test_klt_mode_never_runs_xschem(self):
        for w in WRAPPERS:
            with self.subTest(wrapper=w.script):
                self.clear_calls()
                self.assert_ok(self.netlist(w, "--klt", "--top", TOP))
                self.assertEqual(calls(self.calls / "xschem.calls"), [])
                klt_calls = calls(self.calls / "klt.calls")
                self.assertEqual(len(klt_calls), 1, klt_calls)
                args = klt_calls[0]
                self.assertEqual(args[0], "netlist")
                self.assertTrue(args[-1].endswith(f"/{TOP}.sch"), args)
                self.assertEqual(
                    args[args.index("--xschem-binary") + 1], str(self.xschem)
                )
                self.assertEqual(
                    args[args.index("--rcfile") + 1],
                    str(self.repo / w.design_rel / "xschemrc"),
                )
                self.assertEqual(args[args.index("--backend") + 1], "local")
                self.assertIn("--no-provenance-header", args)

    def test_default_mode_runs_xschem_twice_and_never_klt(self):
        for w in WRAPPERS:
            with self.subTest(wrapper=w.script):
                self.clear_calls()
                self.assert_ok(self.netlist(w, "--top", TOP, with_klt=False))
                self.assertEqual(calls(self.calls / "klt.calls"), [])
                xschem_calls = calls(self.calls / "xschem.calls")
                self.assertEqual(len(xschem_calls), 2, xschem_calls)
                self.assertIn("--version", xschem_calls[0])
                self.assertNotIn("--version", xschem_calls[1])
                self.assertIn("-n", xschem_calls[1])

    def test_both_modes_write_the_same_bytes(self):
        for w in WRAPPERS:
            with self.subTest(wrapper=w.script):
                default = self.assert_ok(self.netlist(w, "--top", TOP, with_klt=False))
                first = self.export(w).read_bytes()
                self.restore(w)
                through_klt = self.assert_ok(self.netlist(w, "--klt", "--top", TOP))
                self.assertEqual(through_klt.stdout, default.stdout)
                data = self.export(w).read_bytes()
                self.assertEqual(data, first)
                head = (
                    f"* sg13g2-pll :: {TOP}{w.banner_suffix} -- generated by "
                    f"{w.generated_by} from {TOP}.sch\n"
                    "* xschem XSCHEM V9.9.9; do not edit by hand.\n"
                ).encode()
                self.assertTrue(data.startswith(head), data[:300])
                rel = w.design_rel
                self.assertIn(
                    f"** sch_path: {rel}{TOP}.sch\n.subckt {TOP} A B\n".encode(), data
                )
                self.assertIn(f"** sym_path: {rel}inv_hv.sym\n".encode(), data)
                self.assertNotIn(b".end\n", data)
                self.assertNotIn(b"klt-netlist-inputs", data)

    def test_check_holds_across_modes_and_rejects_drift(self):
        for w in WRAPPERS:
            with self.subTest(wrapper=w.script):
                self.assert_ok(self.netlist(w, "--top", TOP, with_klt=False))
                self.clear_calls()
                checked = self.assert_ok(
                    self.netlist(w, "--klt", "--check", "--top", TOP)
                )
                self.assertIn("all 1 netlists match the schematics", checked.stdout)
                self.assertEqual(calls(self.calls / "xschem.calls"), [])
                self.assertEqual(len(calls(self.calls / "klt.calls")), 1)
                self.assert_ok(self.netlist(w, "--klt", "--top", TOP))
                self.assertEqual(calls(self.calls / "xschem.calls"), [])
                self.assert_ok(self.netlist(w, "--check", "--top", TOP, with_klt=False))
                self.assertEqual(len(calls(self.calls / "xschem.calls")), 2)
                stale = self.export(w)
                stale.write_bytes(
                    stale.read_bytes().replace(b"R1 A B 1k", b"R1 A B 2k")
                )
                drifted = self.netlist(w, "--klt", "--check", "--top", TOP)
                self.assertEqual(drifted.returncode, 1)
                self.assertIn(
                    f"STALE: {w.design_rel}netlist/{TOP}.spice differs", drifted.stderr
                )
                self.assertIn("-R1 A B 2k", drifted.stdout)
                self.assertIn("+R1 A B 1k", drifted.stdout)

    def test_failed_klt_run_fails_the_export_and_quotes_klt(self):
        for w in WRAPPERS:
            with self.subTest(wrapper=w.script):
                failed = self.netlist(
                    w, "--klt", "--top", TOP, extra_env={"STUB_KLT_FAIL": "1"}
                )
                self.assertEqual(failed.returncode, 120, failed.stderr)
                self.assertIn(f"klt netlist failed for {TOP}", failed.stderr)
                self.assertIn("xschem did not complete within 120.0s", failed.stderr)
                self.assertEqual(
                    self.export(w).read_bytes(), self.committed(w).read_bytes()
                )

    def test_invalid_klt_report_fails_without_replacing_the_export(self):
        for w in WRAPPERS:
            for report in ("", "{", "{}", '{"xschem": {"version": null}}'):
                with self.subTest(wrapper=w.script, report=report):
                    failed = self.netlist(
                        w, "--klt", "--top", TOP, extra_env={"STUB_KLT_REPORT": report}
                    )
                    self.assertEqual(failed.returncode, 1, failed.stderr)
                    self.assertIn(
                        f"invalid klt netlist report for {TOP}", failed.stderr
                    )
                    self.assertEqual(
                        self.export(w).read_bytes(), self.committed(w).read_bytes()
                    )

    def test_klt_mode_without_klt_on_path_fails_before_netlisting(self):
        for w in WRAPPERS:
            with self.subTest(wrapper=w.script):
                self.clear_calls()
                failed = self.netlist(w, "--klt", "--top", TOP, with_klt=False)
                self.assertEqual(failed.returncode, 1)
                self.assertIn("klt not found on PATH", failed.stderr)
                self.assertEqual(calls(self.calls / "xschem.calls"), [])
                self.assertFalse((self.calls / "klt.calls").exists())

    def test_usage_and_readme_name_the_klt_mode(self):
        readme = (HERE / "README.md").read_text(encoding="utf-8")
        self.assertIn("--klt", readme)
        self.assertIn("klt netlist", readme)
        for w in WRAPPERS:
            with self.subTest(wrapper=w.script):
                helped = self.netlist(w, "-h")
                self.assertEqual(helped.returncode, 0)
                self.assertIn("--klt", helped.stderr)


if __name__ == "__main__":
    unittest.main()
