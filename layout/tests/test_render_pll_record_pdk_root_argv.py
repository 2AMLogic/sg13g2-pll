"""Unit tests for the `klt pdk find` command and provenance in both record
renderers (issues #124 and #813).

`--pdk-root` used to be spliced at index 2 -- before the `find`
subcommand -- producing `klt pdk --pdk-root <root> find ...`, which
argparse rejects and the renderers silently swallow into `{}` (rendering
"not resolved (plan-only run)" for a full run). These tests capture the
argv actually handed to `subprocess.run` (no `klt` install and no PDK
needed) and assert `--pdk-root` lands after `find`, and that the
no-`pdk-root` branch leaves the command untouched.
"""

from __future__ import annotations

import importlib.util
import json
import subprocess
from pathlib import Path

import pytest

BIN_DIR = Path(__file__).resolve().parents[1] / "bin"


def _load_renderer(filename: str):
    spec = importlib.util.spec_from_file_location(
        filename.replace("-", "_"), BIN_DIR / filename
    )
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture
def captured_cmds(monkeypatch):
    cmds: list[list[str]] = []

    def fake_run(cmd, *args, **kwargs):
        cmds.append(list(cmd))
        return subprocess.CompletedProcess(cmd, 0, stdout="{}", stderr="")

    monkeypatch.setattr(subprocess, "run", fake_run)
    return cmds


def _pdk_find_cmd(cmds) -> list[str]:
    """The `klt pdk find` invocation among the captured commands.

    Matches by the `find` token so it still locates the (malformed)
    command the pre-fix code builds -- the full-equality assertions
    below then fail on that shape for exactly the right reason.
    """
    (found,) = [c for c in cmds if "find" in c]
    return found


def _write_plan(tmp_path: Path, plan: dict) -> Path:
    record = tmp_path / "rec"
    record.mkdir()
    (record / "plan.json").write_text(json.dumps(plan))
    return record


@pytest.mark.parametrize(
    "script,pdk,deck_args",
    [
        ("render-pll-record.py", "ihp-sg13g2", []),
        ("render-pll-cmos5l-record.py", "ihp-sg13cmos5l", ["sg13cmos5l"]),
    ],
)
@pytest.mark.parametrize(
    "reply,resolution",
    [
        (
            '{"variant":"chosen","root":"/pdk/root","resolved_via":"environment"}',
            "`chosen` at `/pdk/root` (via environment)",
        ),
        ("{}", "not resolved (plan-only run)"),
        ("invalid JSON", "not resolved (plan-only run)"),
    ],
    ids=["resolved", "unresolved", "malformed"],
)
def test_record_provenance(
    monkeypatch, tmp_path, script, pdk, deck_args, reply, resolution
):
    def fake_run(cmd, **kwargs):
        stdout = {"pdk": reply, "deck": "{}", "--version": "klt 0.8.0\n"}[cmd[1]]
        return subprocess.CompletedProcess(cmd, 0, stdout=stdout)

    monkeypatch.setattr(subprocess, "run", fake_run)
    record = _write_plan(tmp_path, {"blocks": [], "device_flavor": "x"})
    # layout-flow.sh passes an empty final argument when PDK_ROOT is unset.
    argv = [script, str(record), "klt", pdk, *deck_args, ""]
    assert _load_renderer(script).main(argv) == 0
    assert (record / "record.md").read_text().splitlines()[2:5] == [
        "- **klt**: `klt 0.8.0`",
        f"- **PDK variant requested**: `{pdk}`",
        f"- **PDK resolved**: {resolution}",
    ]


def test_only_cmos5l_treats_pdk_oserror_as_unresolved(monkeypatch, tmp_path):
    def fake_run(cmd, **kwargs):
        if cmd[1:3] == ["pdk", "find"]:
            raise OSError("PDK lookup failed")
        return subprocess.CompletedProcess(cmd, 0, stdout="")

    monkeypatch.setattr(subprocess, "run", fake_run)
    record = _write_plan(tmp_path, {"blocks": [], "device_flavor": "x"})
    g2 = "render-pll-record.py"
    with pytest.raises(OSError, match="PDK lookup failed"):
        _load_renderer(g2).main([g2, str(record), "klt", "ihp-sg13g2"])

    cmos = "render-pll-cmos5l-record.py"
    argv = [cmos, str(record), "klt", "ihp-sg13cmos5l", "sg13cmos5l"]
    assert _load_renderer(cmos).main(argv) == 0
    text = (record / "record.md").read_text()
    assert "- **PDK resolved**: not resolved (plan-only run)" in text


# --- render-pll-cmos5l-record.py ---------------------------------------------


def test_cmos5l_pdk_root_spliced_after_find(captured_cmds, tmp_path):
    mod = _load_renderer("render-pll-cmos5l-record.py")
    record = _write_plan(tmp_path, {"blocks": [{"device_count": 0}]})
    rc = mod.main(
        [
            "render-pll-cmos5l-record.py",
            str(record),
            "klt",
            "ihp-sg13cmos5l",
            "sg13cmos5l",
            "/pdk/root",
        ]
    )
    assert rc == 0
    assert _pdk_find_cmd(captured_cmds) == [
        "klt",
        "pdk",
        "find",
        "--pdk-root",
        "/pdk/root",
        "--pdk",
        "ihp-sg13cmos5l",
        "--format",
        "json",
    ]


def test_cmos5l_without_pdk_root_command_unchanged(captured_cmds, tmp_path):
    mod = _load_renderer("render-pll-cmos5l-record.py")
    record = _write_plan(tmp_path, {"blocks": [{"device_count": 0}]})
    rc = mod.main(
        [
            "render-pll-cmos5l-record.py",
            str(record),
            "klt",
            "ihp-sg13cmos5l",
            "sg13cmos5l",
        ]
    )
    assert rc == 0
    assert _pdk_find_cmd(captured_cmds) == [
        "klt",
        "pdk",
        "find",
        "--pdk",
        "ihp-sg13cmos5l",
        "--format",
        "json",
    ]


# --- render-pll-record.py ----------------------------------------------------


def test_pll_pdk_root_spliced_after_find(captured_cmds, tmp_path):
    mod = _load_renderer("render-pll-record.py")
    record = _write_plan(tmp_path, {"blocks": [{"groups": []}], "device_flavor": "x"})
    rc = mod.main(
        ["render-pll-record.py", str(record), "klt", "ihp-sg13g2", "/pdk/root"]
    )
    assert rc == 0
    assert _pdk_find_cmd(captured_cmds) == [
        "klt",
        "pdk",
        "find",
        "--pdk-root",
        "/pdk/root",
        "--pdk",
        "ihp-sg13g2",
        "--format",
        "json",
    ]


def test_pll_without_pdk_root_command_unchanged(captured_cmds, tmp_path):
    mod = _load_renderer("render-pll-record.py")
    record = _write_plan(tmp_path, {"blocks": [{"groups": []}], "device_flavor": "x"})
    rc = mod.main(["render-pll-record.py", str(record), "klt", "ihp-sg13g2"])
    assert rc == 0
    assert _pdk_find_cmd(captured_cmds) == [
        "klt",
        "pdk",
        "find",
        "--pdk",
        "ihp-sg13g2",
        "--format",
        "json",
    ]
