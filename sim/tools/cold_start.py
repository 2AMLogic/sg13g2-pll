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
from bisect import bisect_right
from pathlib import Path

#: The section heading, as `sim/README.md` writes it.
HEADING_RE = re.compile(r"^## Cold start[ \t]*\r?$", re.M)

#: A fenced code block's fence line (CommonMark §4.5): three or more backticks
#: or tildes indented at most three spaces, then the rest of the line -- the
#: info string of an opening fence (no backtick in a backtick fence's), or
#: only ASCII spaces or tabs for a closing one.
FENCE_RE = re.compile(r"^ {0,3}(`{3,}|~{3,})([^\r\n]*)\r?$")
LIST_MARKER_RE = re.compile(r"^ {0,3}(?:[-+*]|([0-9]{1,9})[.)])( +|$)")
THEMATIC_BREAK_RE = re.compile(r" {0,3}(?:(?:- *){3,}|(?:\* *){3,}|(?:_ *){3,})$")
HEADING_LINE_RE = re.compile(r"^ {0,3}(?:#{1,6}(?: |$)|(?:=+|-+) *$)")

#: What a tree is pinned at when no record establishes its revision.
UNKNOWN = "UNKNOWN"

#: One pin line, anywhere in the Cold start section (inside a fence or not).
PIN_RE = re.compile(r"^PDK-PIN (\S+) ([0-9a-f]{40}|UNKNOWN)\s*$", re.M)


def _list_content_indent(line, in_paragraph):
    """Continuation column of a list item on a tab-expanded line, or zero."""
    marker = LIST_MARKER_RE.match(line)
    if marker is None or THEMATIC_BREAK_RE.fullmatch(line):
        return 0  # A thematic break takes precedence over a list marker.
    number, spaces = marker.groups()
    empty = marker.end() == len(line)
    if in_paragraph and (empty or (number and int(number) != 1)):
        return 0  # Only a nonempty item starting with a bullet or 1 interrupts prose.
    padding = len(spaces)
    # Empty items and items starting with indented code use one padding space.
    if empty or padding > 4:
        padding = 1
    return marker.start(2) + padding


def _opens_fence(match):
    return match and not (match[1][0] == "`" and "`" in match[2])


def _paragraph_text(line):
    return (bool(line.strip(" ")) and not HEADING_LINE_RE.match(line)
            and not THEMATIC_BREAK_RE.fullmatch(line)
            and not line.lstrip(" ").startswith(">"))


def _outside_fences(text):
    """Mask fenced lines with spaces, preserving the original heading offsets.

    A document-level fence can run to EOF. A fence inside a list item ends
    at the latest when the item ends. HTML blocks and block quotes are
    outside the scope of this README scanner."""
    lines, fence = [], None
    item_columns = [0]  # Document margin, then the content column of each item.
    empty_item = False
    in_paragraph = False
    for line in text.split("\n"):
        block_line = line.removesuffix("\r").expandtabs(4)
        stripped = block_line.lstrip(" ")
        if not stripped:
            if empty_item:
                item_columns.pop()
                empty_item = False
            in_paragraph = False
            lines.append(" " * len(line) if fence else line)
            continue

        # Strip the indentation of the deepest item that contains this line.
        depth = bisect_right(item_columns, len(block_line) - len(stripped))
        content = block_line[item_columns[depth - 1]:]
        if depth < len(item_columns):
            # Only paragraph text may continue an item without indentation.
            if (in_paragraph and _paragraph_text(content)
                    and not _opens_fence(FENCE_RE.match(content))
                    and not LIST_MARKER_RE.match(content)):
                lines.append(line)
                continue
            del item_columns[depth:]
            fence, in_paragraph = None, False

        empty_item = False
        if fence is None:
            # An item can itself start with another marker. Classify the
            # innermost block before deciding whether later prose continues it.
            while indent := _list_content_indent(content, in_paragraph):
                item_columns.append(item_columns[-1] + indent)
                content = content[indent:]
                in_paragraph = False
                empty_item = not content.strip(" ")
        m = FENCE_RE.match(content)
        if fence is not None:
            lines.append(" " * len(line))
            if (m and m[1][0] == fence[0] and len(m[1]) >= len(fence)
                    and not m[2].strip(" \t")):
                fence = None
        elif _opens_fence(m):
            fence = m[1]
            in_paragraph = False
            lines.append(" " * len(line))
        else:
            in_paragraph = (_paragraph_text(content)
                            and (in_paragraph or not content.startswith("    ")))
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
