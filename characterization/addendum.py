#!/usr/bin/env python3
"""The provenance-addendum header grammar, read once for both evidence gates.

A ``sim/<slug>/records/ADDENDUM-NNN-<topic>.md`` file associates itself with
one record of its own bench through ``ADDENDUM-<KEY>: <value>`` lines
(sim/README.md, "Provenance addenda"). The records gate
(characterization/check_records.py) and the item-9 gate
(manifests/check_testbench_coverage.py) each used to parse those lines with
a regex of its own and to restate the base rules, and the two copies
disagreed: the records gate wanted at least two value characters and exactly
one blank after the colon, and accepted a target the item-9 gate rejected (a
nested path, a ``..`` path, or a file that is not a record), while the item-9
gate accepted a one-character value the records gate reported missing
(#645). Both now call this module through their own entry points
(``check_records.check_addendum``, ``check_testbench_coverage.parse_addendum``),
so the grammar below is the one both enforce:

  * a field is a line that starts ``ADDENDUM-<KEY>:``; its value is the rest
    of the line without the blanks around it, and any nonempty value is a
    value, however short; any other line is prose;
  * ``FOR``, ``KIND``, ``SHA256`` and ``EVIDENCE`` are present and nonempty;
  * ``KIND`` is one of ``recovered``, ``superseded``, ``note``,
    ``old-revision``;
  * ``FOR`` names an existing ``RECORD-*.md`` directly inside the addendum's
    own ``<bench>/records/``.

What stays with the callers: the records gate's numbering and append-only
checks; the item-9 gate's duplicate and unknown field rejection, the
kind-specific payload rules, the SHA256 binding to the target's bytes, PDK
pins, rerun chains and citation gating.

``check`` reports its findings as ``(code, detail)`` pairs so each gate keeps
its own wording: ``("missing", KEY)``, ``("kind", <value>)``,
``("cross-bench", <target>)`` and ``("dangling", <target>)``.

Stdlib only, and side-effect-free on import.
"""
import re
from pathlib import Path

LINE_RE = re.compile(r"^ADDENDUM-([A-Z0-9]+):[ \t]*(.*?)[ \t]*$", re.MULTILINE)
REQUIRED = ("FOR", "KIND", "SHA256", "EVIDENCE")
KINDS = ("recovered", "superseded", "note", "old-revision")

MISSING = "missing"
BAD_KIND = "kind"
CROSS_BENCH = "cross-bench"
DANGLING = "dangling"


def parse(text):
    """Every ``ADDENDUM-<KEY>: <value>`` line of ``text`` as ``(KEY, value)``
    pairs, in file order."""
    return LINE_RE.findall(text)


def check(path, sim):
    """Read the addendum at `path`, a file under `sim`, and run the shared checks.

    Returns ``(pairs, problems)``: the parsed ``(KEY, value)`` pairs, for a
    caller's stricter field rules, and the ``(code, detail)`` findings in the
    order the file is read. A repeated key counts once, by its first line.
    """
    pairs = parse(Path(path).read_text(encoding="utf-8", errors="replace"))
    fields = {}
    for k, v in pairs:
        fields.setdefault(k, v)
    problems = [(MISSING, k) for k in REQUIRED if not fields.get(k)]
    kind = fields.get("KIND")
    if kind and kind not in KINDS:
        problems.append((BAD_KIND, kind))
    target = fields.get("FOR")
    if target:
        problem = target_problem(target, sim, Path(path).parent.parent.name)
        if problem:
            problems.append(problem)
    return pairs, problems


def target_problem(target, sim, bench):
    """The shared finding on a record-target value (``ADDENDUM-FOR``, and the
    item-9 gate's ``ADDENDUM-RERUN``), or None when it names a record of
    `bench`: an existing ``RECORD-*.md`` directly under ``<bench>/records/``."""
    prefix = bench + "/records/"
    name = target[len(prefix):] if target.startswith(prefix) else None
    if name is None or "/" in name or ".." in target:
        return CROSS_BENCH, target
    record = Path(sim) / target
    if not record.match("RECORD-*.md") or not record.is_file():
        return DANGLING, target
    return None
