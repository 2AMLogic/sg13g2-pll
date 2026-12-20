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

`PINNED_PDK` (or `--pinned-pdk`, via the environment) is an `ihp-sg13cmos5l`
tree at `sim/README.md`'s `PDK-PIN`, whose `cornerMOShv.lib` / `cornerRES.lib`
/ OSDI symlinks resolve into a sibling `ihp-sg13g2` tree at ITS pin.  Output
suffix `pinned303` (never run.sh's, never RECORD-011's `bodyfix_batch`).

Subcommands are batch_grid.py's: gen / retry / reduce.
"""
import json
import os
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))                      # driver runs under `python3 -I`
sys.path.insert(0, str(HERE.parents[1] / "tools"))
import batch_grid as bg  # noqa: E402
from stage_pinned_pdk import resolve_pinned_pdk, stage_pinned_pdk, write_staged_manifest  # noqa: E402

MAX_WORKERS = 16
SEEDS = ["cornerMOShv.lib", "cornerRES.lib", "cap_cmomi.lib"]
OSDI = ["psp103", "psp103_nqs", "mosvar", "r3_cmc", "cap_cmomi"]

bg.SUFFIX = "pinned303"
_orig_write_request = bg.write_request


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


def write_request(phase_dir, units, timeout_s=3600):
    # The base driver's per-unit timeout (54,000 s for the extraction phases)
    # makes klt's conservative serial bound exceed the fleet's 3,600 s whole-job
    # ceiling; every unit of this bench finishes in seconds, so cap the unit.
    pinned = [(uid, pin_deck(text), inputs) for uid, text, inputs in units]
    _orig_write_request(phase_dir, pinned, min(timeout_s, 1800))
    rows = stage_pinned_pdk(pinned_root(), pathlib.Path(phase_dir) / "decks", SEEDS, OSDI,
                            label="batch_grid_pinned303")
    write_staged_manifest(pathlib.Path(phase_dir) / "staged_pdk.sha256.csv", rows)
    req_path = pathlib.Path(phase_dir) / "request.json"
    req = json.loads(req_path.read_text())
    req["options"]["max_workers"] = MAX_WORKERS
    req_path.write_text(json.dumps(req, indent=2) + "\n")
    print("staged %d pinned files -> %s" % (len(rows), phase_dir / "staged_pdk.sha256.csv"))


bg.write_request = write_request

if __name__ == "__main__":
    bg.main()
