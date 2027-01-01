#!/usr/bin/env python3
"""sg13g2-pll :: sim/tools/stage_pinned_pdk.py (issue #544)

Shared pinned-PDK staging for `klt sim` deck-list request generators: copy a
pinned `ihp-sg13cmos5l` tree's ngspice model closure and OSDI objects beside
rendered decks, manifest every staged byte, and resolve the `--pinned-pdk`
argument.  Consolidated from the four per-bench copies of the #318 staging
mechanism -- `sim/sg13cmos5l-vco-kvco-table/testbench/gen_rerun318.py` (the
original), `sim/sg13cmos5l-closed-loop-lock/testbench/gen_125c_acquisition_requests.py`,
`sim/sg13cmos5l-divider-max-frequency/testbench/gen_maxfreq_requests.py` and
`sim/sg13cmos5l-loop-bandwidth-pm/testbench/gen_rerun319.py` -- which had
already drifted apart silently: an include regex that progressively dropped
`re.I`, `.inc` and leading whitespace, a `PINNED_PDK` env fallback whose own
help text advertised a code path that always aborted
(gen_125c_acquisition_requests.py), and divergent idempotence and manifest
row-order rules.  Every caller keeps its local deck templates, corner
matrices, DUT derivations and request writers; only the transport staging
lives here.

Why staging exists (the #318 transport contract): a deck writing
`$PDK_ROOT/...` is resolved on the worker, i.e. on whatever
`/opt/pdk/ihp-sg13cmos5l` the fleet image carries, not on
`sim/README.md`'s `PDK-PIN ihp-sg13cmos5l <sha>` revision (the image was a
newer install than the `607e18d4` pin the #318 records were made on; #731
moved the pin to `f7bca326` without rerunning them, so those records still
need a `607e18d4` tree to reproduce).  A
deck-list unit's `.include` / `.lib <file> <section>` / `pre_osdi` targets
written as paths relative to the deck are staged from the submitting host at
that same relative path, so copying the pinned tree's corner-library closure
and OSDI objects into `<decks>/models/` and `<decks>/osdi/` and referencing
them relatively ships the pinned bytes with the job (`klt sim --dry-run`
reports `host_resolved: []`) and leaves nothing for the runner's own PDK
tree to resolve.

Stdlib only, offline, no klt.  The generators run under `python3 -I`, which
omits the script directory from `sys.path`, so each caller prepends this
directory (`<repo>/sim/tools`) before importing this module; `resolve_pinned_pdk`'s
opt-in pin check reads `sim/README.md` through the sibling `cold_start` module,
the one reader of its "Cold start" section (#686), which the item-9 gate shares.

Output contracts pinned by the committed `staged_pdk*.sha256.csv` manifests
(the reason `sort_rows` and `verify_pin_readme` are options, not defaults):
manifest rows are `(staged_name, resolved_source_path, sha256)` in
BFS-staged-models-then-caller-OSDI order; `sort_rows=True` reproduces the
divider campaign's sorted manifest; `resolve_pinned_pdk`'s git-pin check is
opt-in so non-git tarball and test-fixture trees keep working.
"""
import csv
import hashlib
import os
import re
import shutil
import subprocess
from collections.abc import Sequence
from pathlib import Path
from tempfile import TemporaryDirectory

import cold_start

#: The canonical include-closure pattern: case-insensitive `.include`/`.inc`,
#: optional leading whitespace, one same-directory token.  This is the union
#: of the four copies' regexes (the widest of them, gen_rerun318.py's).
INCLUDE_RE = re.compile(r"^\s*\.(?:include|inc)\s+(\S+)\s*$", re.I | re.M)


def sha256(path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def walk_model_closure(src_models: Path, seeds,
                       *, label: str | None = None) -> list[tuple[str, Path]]:
    """Read-only closure walk: `seeds` and, recursively, every file their
    `.include`/`.inc` directives name.  Returns `(name, resolved_source_path)`
    in FIFO BFS discovery order, dereferencing symlinks.  Aborts on an
    unreadable file or a non-same-directory include (`/` or `$` in the
    target)."""
    pfx = f"{label}: " if label else "model closure: "
    queue, done, out = list(seeds), set(), []
    while queue:
        name = queue.pop(0)
        if name in done:
            continue
        src = Path(src_models) / name
        if not src.is_file():
            raise SystemExit(f"{pfx}{src} is not a readable file")
        done.add(name)
        out.append((name, src.resolve()))
        for target in INCLUDE_RE.findall(src.read_text(errors="replace")):
            if "/" in target or target.startswith("$"):
                raise SystemExit(
                    f"{pfx}{src} includes {target!r}; this helper only "
                    "follows same-directory relative includes")
            queue.append(target)
    return out


def copy_model_closure(src_models: Path, dest_models: Path, seeds,
                       *, label: str | None = None) -> list[str]:
    """Copy `seeds` and, recursively, every file their `.include` directives
    name, dereferencing symlinks (the pinned tree tracks most model cards as
    symlinks into the sibling ihp-sg13g2 tree).  Returns the copied names in
    BFS discovery order.  Idempotent: a destination file whose bytes already
    match the source is left alone, so re-staging over a shared decks
    directory rewrites only genuinely changed bytes."""
    dest_models = Path(dest_models)
    dest_models.mkdir(parents=True, exist_ok=True)
    done = []
    for name, src in walk_model_closure(src_models, seeds, label=label):
        dst = dest_models / name
        if not (dst.is_file() and sha256(dst) == sha256(src)):
            shutil.copyfile(src, dst)  # follows symlinks
        done.append(name)
    return done


def pinned_closure(pdk_root: Path, seeds, osdi_names, *,
                   models_rel: str = "models", osdi_rel: str = "osdi",
                   label: str | None = None) -> list[tuple[str, str, str]]:
    """Read-only counterpart of `stage_pinned_pdk` for `klt sim`'s
    `options.stage_model_inputs`: nothing is copied.  Returns the same
    manifest rows `(staged_name, resolved_source_path, sha256)` -- BFS models
    first, then the caller's OSDI names in order."""
    ng = Path(pdk_root) / "libs.tech" / "ngspice"
    pfx = f"{label}: " if label else ""
    rows = [(f"{models_rel}/{name}", str(src), sha256(src))
            for name, src in walk_model_closure(ng / "models", seeds,
                                                label=label)]
    for name in osdi_names:
        src = ng / "osdi" / f"{name}.osdi"
        if not src.is_file():
            raise SystemExit(f"{pfx}OSDI: {src} is not a readable file")
        rows.append((f"{osdi_rel}/{name}.osdi", str(src.resolve()),
                     sha256(src)))
    return rows


def _stage_files(pdk_root: Path, decks_dir: Path, seeds, osdi_names,
                 models_rel: str, osdi_rel: str, label: str | None):
    ng = Path(pdk_root) / "libs.tech" / "ngspice"
    pfx = f"{label}: " if label else ""
    rows = []
    for name in copy_model_closure(ng / "models", decks_dir / models_rel,
                                   seeds, label=label):
        rows.append((f"{models_rel}/{name}",
                     str((ng / "models" / name).resolve()),
                     sha256(decks_dir / models_rel / name)))
    osdi_dir = decks_dir / osdi_rel
    osdi_dir.mkdir(exist_ok=True)
    for name in osdi_names:
        src = ng / "osdi" / f"{name}.osdi"
        if not src.is_file():
            raise SystemExit(f"{pfx}OSDI: {src} is not a readable file")
        dst = osdi_dir / f"{name}.osdi"
        if not (dst.is_file() and sha256(dst) == sha256(src)):
            shutil.copyfile(src, dst)  # follows symlinks
        rows.append((f"{osdi_rel}/{name}.osdi", str(src.resolve()), sha256(dst)))
    return rows


def read_staged_manifest(csv_path: Path) -> dict[str, str]:
    """Read the file names and digests, independent of the staging host's paths."""
    expected = {}
    try:
        manifest = open(csv_path, newline="")
    except OSError as exc:
        raise SystemExit(f"cannot read reference PDK manifest: {exc}") from exc
    with manifest as fh:
        reader = csv.DictReader(fh)
        if not {"staged_name", "sha256"}.issubset(reader.fieldnames or []):
            raise SystemExit(f"{csv_path}: expected staged_name and sha256 columns")
        for row in reader:
            name, digest = row["staged_name"], row["sha256"]
            if not name or not re.fullmatch(r"[0-9a-fA-F]{64}", digest or ""):
                raise SystemExit(f"{csv_path}:{reader.line_num}: "
                                 f"invalid staged name or sha256 for {name!r}")
            if name in expected:
                raise SystemExit(f"{csv_path}:{reader.line_num}: duplicate staged name {name}")
            expected[name] = digest.lower()
    return expected


def verify_staged_manifest(csv_path: Path, rows) -> None:
    """Compare staged names and digests. Source paths are local provenance."""
    expected = read_staged_manifest(csv_path)
    actual = {name: digest for name, _, digest in rows}
    errors = [f"missing {name}" for name in sorted(expected.keys() - actual.keys())]
    errors.extend(f"unexpected {name}" for name in sorted(actual.keys() - expected.keys()))
    for name in sorted(actual.keys() & expected.keys()):
        if actual[name] != expected[name]:
            errors.append(f"sha256 differs for {name}: "
                          f"expected {expected[name]}, got {actual[name]}")
    if errors:
        raise SystemExit(f"PDK closure differs from {csv_path}:\n" + "\n".join(errors))


def stage_pinned_pdk(pdk_root: Path, decks_dir: Path, seeds, osdi_names, *,
                     models_rel: str = "models", osdi_rel: str = "osdi",
                     label: str | None = None,
                     expected_manifests: Sequence[Path] = ()) -> list[tuple[str, str, str]]:
    """Return (staged name, resolved source, sha256) in BFS-models-then-OSDI order.

    When reproducing a record or extending a campaign, verify the complete
    copy against each reference before installing any file beside the decks.
    """
    decks_dir = Path(decks_dir)
    if not expected_manifests:
        return _stage_files(pdk_root, decks_dir, seeds, osdi_names, models_rel, osdi_rel, label)

    # Keep the copy on the destination filesystem for rename, even on the
    # first render when the campaign directory does not exist yet.
    parent = next(p for p in (decks_dir, *decks_dir.parents) if p.is_dir())
    with TemporaryDirectory(dir=parent) as directory:
        stage = Path(directory)
        rows = _stage_files(pdk_root, stage, seeds, osdi_names, models_rel, osdi_rel, label)
        for reference in expected_manifests:
            verify_staged_manifest(reference, rows)
        for name, _, digest in rows:
            dst = decks_dir / name
            if dst.is_file() and sha256(dst) == digest:
                continue
            dst.parent.mkdir(parents=True, exist_ok=True)
            (stage / name).replace(dst)
    return rows


def write_staged_manifest(csv_path: Path, rows,
                          *, sort_rows: bool = False,
                          lineterminator: str = "\r\n") -> None:
    """Write the `["staged_name", "source_path", "sha256"]` closure CSV.
    The default CRLF matches `staged_pdk*.sha256.csv`. DR-010 callers
    select LF to reproduce their archived manifests byte for byte.
    The default preserves staging order (BFS models + caller OSDI);
    `sort_rows=True` reproduces the divider campaign's row-sorted manifest.
    Both orders stage the same file set with the same hashes."""
    out = sorted(rows) if sort_rows else list(rows)
    with open(csv_path, "w", newline="") as fh:
        w = csv.writer(fh, lineterminator=lineterminator)
        w.writerow(["staged_name", "source_path", "sha256"])
        w.writerows(out)


def resolve_pinned_pdk(cli_arg: str | None, *, prog: str,
                       allow_env: bool = True,
                       verify_pin_readme: Path | None = None,
                       pdk_name: str = "ihp-sg13cmos5l") -> Path:
    """Resolve `--pinned-pdk DIR` to an absolute pinned-tree path.

    `allow_env=True` honours `PINNED_PDK=DIR` when the CLI argument is absent
    (the fallback gen_125c_acquisition_requests.py's help text always
    advertised and, before #544, never implemented).  `verify_pin_readme`
    (this repo's `sim/README.md`) additionally requires the tree's
    `git rev-parse HEAD` to equal the revision the README's "Cold start"
    section pins for `pdk_name` -- read through `cold_start`, the reader the
    item-9 gate shares, never a pin line elsewhere in the file -- and that
    pin must be a concrete commit, not UNKNOWN; the check `gen_rerun319.py`
    renders behind.  Leave it None for non-git tarball or test-fixture trees.
    """
    value = cli_arg
    if not value and allow_env:
        value = os.environ.get("PINNED_PDK")
    if not value:
        env = " (or PINNED_PDK=DIR)" if allow_env else ""
        raise SystemExit(f"{prog}: --pinned-pdk DIR{env} is required.")
    pdk = Path(value).expanduser().resolve()
    if verify_pin_readme is not None:
        head = subprocess.check_output(
            ["git", "-C", str(pdk), "rev-parse", "HEAD"], text=True).strip()
        pin = cold_start.read_pins(verify_pin_readme).get(pdk_name)
        if pin is None or pin == cold_start.UNKNOWN:
            raise SystemExit(f"{prog}: no 'PDK-PIN {pdk_name} <sha>' line in "
                             f"the Cold start section of {verify_pin_readme}")
        if head != pin:
            raise SystemExit(f"{prog}: --pinned-pdk is at {head}, "
                             f"{verify_pin_readme} pins {pin}")
        print(f"pinned PDK: {pdk} @ {head} (== PDK-PIN)")
    return pdk
