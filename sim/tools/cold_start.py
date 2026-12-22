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

Stdlib only, side-effect-free on import.  The generators run under
`python3 -I`, which omits the script directory from `sys.path`, so every
caller of the staging helper already prepends this directory
(`<repo>/sim/tools`); the gate prepends it for this module.
"""
import re
from pathlib import Path

#: The section heading, as `sim/README.md` writes it.
HEADING_RE = re.compile(r"^## Cold start[ \t]*\r?$", re.M)

#: A fenced code block's fence line (CommonMark §4.5): three or more backticks
#: or tildes indented at most three spaces, then the rest of the line -- the
#: info string of an opening fence (no backtick in a backtick fence's), or
#: nothing but whitespace for a closing one.
FENCE_RE = re.compile(r"^ {0,3}(`{3,}|~{3,})([^\r\n]*)\r?$")

#: What a tree is pinned at when no record establishes its revision.
UNKNOWN = "UNKNOWN"

#: One pin line, anywhere in the Cold start section (inside a fence or not).
PIN_RE = re.compile(r"^PDK-PIN (\S+) ([0-9a-f]{40}|UNKNOWN)\s*$", re.M)


def _outside_fences(text):
    """`text` with every line of its fenced code blocks (the fence lines
    included) replaced by blanks of the same length: what remains is the text
    a Markdown heading can sit in, at the offsets it has in `text`.  A fence
    closes with the same character, at least as long, alone on its line, and
    left open runs to the end of `text`.  Fences are all of Markdown this
    reads: one behind a blockquote or list marker (`> ````) is not seen, and
    an HTML block does not hide one."""
    lines, fence = [], None
    for line in text.split("\n"):
        m = FENCE_RE.match(line)
        if fence is not None:
            lines.append(" " * len(line))
            if (m and m[1][0] == fence[0] and len(m[1]) >= len(fence)
                    and not m[2].strip()):
                fence = None
        elif m and not (m[1][0] == "`" and "`" in m[2]):
            fence = m[1]
            lines.append(" " * len(line))
        else:
            lines.append(line)
    return "\n".join(lines)


def section(text):
    """The "## Cold start" section of `text`: everything after the heading up
    to the next level-two heading (`###` subsections included), or None when
    `text` has no such heading.  Either heading is a line outside a fenced
    code block: a `## Cold start` quoted in an earlier example is not the
    heading, and one quoted inside the section does not end it."""
    unfenced = _outside_fences(text)
    heading = HEADING_RE.search(unfenced)
    if heading is None:
        return None
    before = unfenced[heading.end():].partition("\n## ")[0]
    return text[heading.end():heading.end() + len(before)]


def pins(text):
    """`{tree: revision}` for every pin line of `text`'s Cold start section:
    a 40-hex commit or UNKNOWN, a repeated tree keeping its last line.  `{}`
    when there is no Cold start section -- a pin line anywhere else in the
    file is not a pin."""
    return dict(PIN_RE.findall(section(text) or ""))


def read_pins(path):
    """`pins` for the README file at `path`."""
    return pins(Path(path).read_text(encoding="utf-8", errors="replace"))
