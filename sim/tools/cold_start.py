#!/usr/bin/env python3
"""sg13g2-pll :: sim/tools/cold_start.py (issue #686)

The "Cold start" PDK-pin block of `sim/README.md`, read once for both of its
consumers.

`sim/README.md`'s `## Cold start` section carries one pin line per PDK tree,
`PDK-PIN <tree> <40-hex commit | UNKNOWN>`: the repo's reproducibility
target for that tree.  Two programs read those lines.  The item-9 coverage
gate (`manifests/check_testbench_coverage.py`) compares every record's cited
revision against them.  The pinned-PDK staging helper
(`stage_pinned_pdk.resolve_pinned_pdk`) checks, when a caller opts in with
`verify_pin_readme`, that the staging tree's `HEAD` is at one.  Each used to
parse them with a regex of its own over a different slice of the file: the
gate read the Cold start section only, while the helper took the first
concrete pin line anywhere in the README.  A pin line edited into (or left
behind in) the wrong place therefore passed staging and surfaced only when
the evidence was checked.  Both now read the pins through this module, so
`pins` is the one answer to "what is <tree> pinned at".

What stays with the callers: the gate's bench-index rows (read from the same
section), its UNKNOWN and citation rules; the helper's checkout-HEAD
comparison and its requirement of a concrete revision.

The section is located by its heading line alone (#721): the README must
hold exactly one `## Cold start` line at column 0, and a file with none or
several has no section.  No Markdown structure is parsed, so a quoted copy of
the heading in a fence, list item or HTML comment is refused like any other
second heading, and a `## ` line quoted inside the section ends it.

Stdlib only, side-effect-free on import.  The generators run under
`python3 -I`, which omits the script directory from `sys.path`, so every
caller of the staging helper already prepends this directory
(`<repo>/sim/tools`); the gate prepends it for this module.
"""
import re
from pathlib import Path

#: The section heading, as `sim/README.md` writes it.
HEADING_RE = re.compile(r"^## Cold start[ \t]*\r?$", re.M)

#: What a tree is pinned at when no record establishes its revision.
UNKNOWN = "UNKNOWN"

#: One pin line, anywhere in the Cold start section (inside a fence or not).
PIN_RE = re.compile(r"^PDK-PIN (\S+) ([0-9a-f]{40}|UNKNOWN)\s*$", re.M)


def section(text):
    """The "## Cold start" section of `text`: everything after the heading up
    to the next line starting `## ` (`###` subsections included), or None
    unless `text` has exactly one heading line."""
    headings = list(HEADING_RE.finditer(text))
    if len(headings) != 1:
        return None
    return text[headings[0].end():].partition("\n## ")[0]


def pins(text):
    """`{tree: revision}` for every pin line of `text`'s Cold start section:
    a 40-hex commit or UNKNOWN, a repeated tree keeping its last line.  `{}`
    when `section` finds none -- a pin line anywhere else in the file is not
    a pin."""
    return dict(PIN_RE.findall(section(text) or ""))


def read_pins(path):
    """`pins` for the README file at `path`."""
    return pins(Path(path).read_text(encoding="utf-8", errors="replace"))
