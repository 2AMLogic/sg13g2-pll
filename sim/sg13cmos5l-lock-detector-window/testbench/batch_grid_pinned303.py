#!/usr/bin/env python3
"""sg13g2-pll :: sim/sg13cmos5l-lock-detector-window (issue #303, Part of #296)

Pinned-model rerun of the committed SG13CMOS5L `lock_detector` bench: the
RECORD-011 grid (issue #139, `run_batch.sh`) with every model card and OSDI
object STAGED from the pinned trees beside the decks, so nothing in a deck
resolves on the runner's own PDK image.

Thin profile over `batch_grid.py` (issue #322): the same phase0/1/2 deck-list
machinery, templates, DUT snapshot (`netlist-snapshots/lock_detector_bodyfix.spice`)
and reducers.  Two substitutions:

  * models  `$PDK_ROOT/ihp-sg13cmos5l/libs.tech/ngspice/{models,osdi}/...` in
            every rendered deck becomes the relative `models/...` / `osdi/...`
            and `sim/tools/stage_pinned_pdk.py` (#318 transport contract, #544)
            copies the pinned closure to `<phase>/decks/{models,osdi}/`.  klt
            stages a deck's relative `.lib` / `.include` / `pre_osdi` targets
            from the submitting host at that path, so the bytes that run are
            the bytes hashed in `<phase>/staged_pdk.sha256.csv`.
  * width   `options.max_workers` 2 -> 16 (the units are short; the whole-job
            ceiling is what bound RECORD-011's phase2, not the solver).

`PINNED_PDK` is an `ihp-sg13cmos5l`
tree at RECORD-012's historical revision `607e18d4`, whose `cornerMOShv.lib` / `cornerRES.lib`
/ OSDI symlinks resolve into a sibling `ihp-sg13g2` tree at ITS pin.  Output
suffix `pinned303` (never run.sh's, never RECORD-011's `bodyfix_batch`).

The staged fleet files must match RECORD-012's committed manifest.
Subcommands are batch_grid.py's: gen / retry / reduce.
"""
import json
import os
import pathlib
import sys
from tempfile import TemporaryDirectory

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))                      # driver runs under `python3 -I`
sys.path.insert(0, str(HERE.parents[1] / "tools"))
import batch_grid as bg  # noqa: E402
from batch_grid import write_request as write_base_request  # noqa: E402
from stage_pinned_pdk import (  # noqa: E402
    resolve_pinned_pdk, sha256, stage_pinned_pdk, verify_staged_manifest, write_staged_manifest,
)

GRID_MANIFEST = HERE.parent / "corners" / "staged_pdk_pinned303.sha256.csv"
MAX_WORKERS = 16
SEEDS = ["cornerMOShv.lib", "cornerRES.lib", "cap_cmomi.lib"]
OSDI = ["psp103", "psp103_nqs", "mosvar", "r3_cmc", "cap_cmomi"]


def pinned_root():
    return resolve_pinned_pdk(os.environ.get("PINNED_PDK"), prog="batch_grid_pinned303.py")


def pin_deck(text):
    """Rewrite every PDK model / OSDI reference of a rendered deck to the staged relative path."""
    text = text.replace(bg.PDK_REF + "/libs.tech/ngspice/models/", "models/")
    text = text.replace(bg.OSDI_DIR + "/", "osdi/")
    live = [ln for ln in text.splitlines() if not ln.startswith("*") and ("$PDK_ROOT" in ln or bg.PDK_REF in ln)]
    if live:
        raise SystemExit("batch_grid_pinned303: a deck still names the runner's PDK tree: %s" % live)
    return text


def input_hashes(directory):
    """Identify the request and everything klt can stage beside its decks."""
    files = [directory / "request.json", directory / "units.json"]
    files.extend(p for p in (directory / "decks").rglob("*") if p.is_file())
    return {str(p.relative_to(directory)): sha256(p) for p in files}


def write_request(phase_dir, units, timeout_s=3600, *, manifest=None):
    # Render away from any saved run, including the DUT and all model bytes.
    # An input mismatch must leave the evidence and its manifest together.
    phase_dir = pathlib.Path(phase_dir)
    phase_dir.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=phase_dir.parent) as tmp:
        candidate = pathlib.Path(tmp) / "phase"
        candidate.mkdir()
        pinned = [(uid, pin_deck(text), inputs) for uid, text, inputs in units]
        # The fleet's whole-job ceiling is 3600 s; every unit takes seconds.
        write_base_request(candidate, pinned, min(timeout_s, 1800), max_workers=MAX_WORKERS)
        rows = stage_pinned_pdk(pinned_root(), candidate / "decks", SEEDS, OSDI,
                                label="batch_grid_pinned303", expected_manifests=[manifest or GRID_MANIFEST])
        write_staged_manifest(candidate / "staged_pdk.sha256.csv", rows)
        hashes = input_hashes(candidate)
        receipt = "input_hashes.json"
        (candidate / receipt).write_text(json.dumps(hashes, indent=2, sort_keys=True) + "\n")

        # phase2 creates its directory for temporary ladder-point renders.
        if phase_dir.is_dir() and any(phase_dir.iterdir()):
            saved = phase_dir / receipt
            if input_hashes(phase_dir) != hashes or (saved.is_file() and json.loads(saved.read_text()) != hashes):
                raise SystemExit(f"{phase_dir}: request or staged inputs changed; use a fresh WORKDIR")
            verify_staged_manifest(phase_dir / "staged_pdk.sha256.csv", rows)
            if not saved.exists():
                # Older campaigns have no driver receipt. klt's per-unit
                # records can still bind their outputs to the staged bytes.
                if (phase_dir / "report.json").exists() or (phase_dir / "out").exists():
                    verify_unit_records(phase_dir, json.loads((candidate / "request.json").read_text()), hashes)
                (candidate / receipt).replace(saved)
            print(f"verified existing inputs in {phase_dir}")
        else:
            candidate.replace(phase_dir)
            print(f"staged {len(rows)} pinned files in {phase_dir}")


def verify_unit_records(directory, request, hashes):
    """Recover the input identity of a completed run made before input_hashes.json."""
    for deck in request["decks"]:
        record = directory / "out" / deck["id"] / "unit.json"
        if not record.is_file():
            raise SystemExit(f"{record}: no saved input identity; preserve this run and use a fresh WORKDIR")
        unit = json.loads(record.read_text())
        key = unit["key"]
        if (unit["result"]["id"] != deck["id"] or key["deck_sha256"] != hashes[deck["deck"]]
                or key["timeout_s"] != request["options"]["timeout_s"] or not key.get("includes")
                or any(hashes.get("decks/" + name) != digest for name, digest in key["includes"].items())):
            raise SystemExit(f"{record}: unit inputs differ from the saved request; use a fresh WORKDIR")


def submission_state(directory):
    """A complete unit report (including failed units) resumes at the retry tier."""
    report = directory / "report.json"
    if not report.is_file():
        return "submit"
    result = json.loads(report.read_text())
    units = result.get("units", [])
    if not units and result.get("status") != "pass":
        return "submit"  # e.g. a refusal before launch
    request = json.loads((directory / "request.json").read_text())
    expected = {d["id"]: d["deck"] for d in request["decks"]}
    if sorted(u["id"] for u in units) != sorted(expected):
        raise SystemExit(f"{report}: unit IDs differ from the saved request; use a fresh WORKDIR")
    hashes = json.loads((directory / "input_hashes.json").read_text())
    for unit in units:
        if unit.get("deck_sha256") != hashes[expected[unit["id"]]]:
            raise SystemExit(f"{report}: deck hash differs for {unit['id']}; use a fresh WORKDIR")
        if unit["status"] == "pass" and not (directory / "out" / unit["id"] / "stdout.bin").is_file():
            raise SystemExit(f"{report}: missing stdout for {unit['id']}; collect the saved job first")
    return "complete"


if __name__ == "__main__":
    bg.SUFFIX = "pinned303"
    bg.write_request = write_request
    if sys.argv[1:2] == ["submission-state"] and len(sys.argv) == 3:
        print(submission_state(pathlib.Path(sys.argv[2])))
    else:
        bg.main(reuse_inputs=True)
