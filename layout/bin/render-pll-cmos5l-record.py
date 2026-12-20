#!/usr/bin/env python3
"""Render `record.md` for a layout/sg13cmos5l-pll/reports/<record-id>/ dir.

The SG13CMOS5L sibling of `render-pll-record.py`. Reads `plan.json` +
`build.json` (already written by `pll_cmos5l_layout.py`) plus the resolved PDK
and deck identity, and writes the human-readable verdict a reader should open
first: per-block drawn / DRC / matched / composed / LVS table, and the exact
captured reason for every device this run did **not** draw.

Every number below is read out of `build.json`, which is itself derived from
`klt`'s own JSON responses -- nothing here is hand-asserted alongside the
evidence.

`render()` below is the whole document as a pure function of `plan.json` +
`build.json` + the resolved PDK/deck identity -- no subprocess, no PDK and
no file write -- so a committed record can be re-rendered and compared
byte-for-byte in a unit test. `main()` keeps argv parsing, the file reads,
the three `klt` calls and the write.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path


def _run_json(cmd: list[str]) -> dict:
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True)
        return json.loads(proc.stdout or "{}")
    except (json.JSONDecodeError, OSError):
        return {}


def _header_lines(
    record_name: str,
    klt_version: str,
    pdk: str,
    deck: str,
    pdk_info: dict,
    deck_info: dict,
) -> list[str]:
    """Title plus the klt / PDK / deck identity block."""
    lines: list[str] = [f"# PLL SG13CMOS5L layout record — `{record_name}`\n"]
    lines.append(f"- **klt**: `{klt_version or 'unknown'}`")
    lines.append(f"- **PDK variant requested**: `{pdk}`")
    if pdk_info.get("root"):
        lines.append(
            f"- **PDK resolved**: `{pdk_info.get('variant')}` at "
            f"`{pdk_info.get('root')}` (via {pdk_info.get('resolved_via')})"
        )
    else:
        lines.append("- **PDK resolved**: not resolved (plan-only run)")
    if deck_info:
        lines.append(
            f"- **Deck**: `{deck_info.get('deck', deck)}` "
            f"(`{deck_info.get('content_hash', 'unknown')}`), device classes: "
            f"{', '.join(deck_info.get('device_classes', []) or ['unknown'])}"
        )
    else:
        lines.append(f"- **Deck**: `{deck}`")
    lines.append("")
    return lines


def _plan_only_lines(plan: dict) -> list[str]:
    """The whole body of a plan-only run: no `build.json` was written."""
    total_devices = sum(b["device_count"] for b in plan["blocks"])
    lines: list[str] = []
    lines.append("## Verdict: PLAN ONLY — nothing drawn this run\n")
    lines.append(
        f"`plan.json` derives **{total_devices}** device(s) across "
        f"{len(plan['blocks'])} blocks."
    )
    return lines


def _verdict_lines(plan: dict, build: dict, pdk: str, deck: str) -> list[str]:
    """The headline verdict and the `klt gen`/`gen-compose` family clause."""
    total_devices = sum(b["device_count"] for b in plan["blocks"])
    lines: list[str] = []
    drawn = sum(b["devices_drawn"] for b in build["blocks"])
    drc_clean = sum(b["devices_drc_clean"] for b in build["blocks"])
    matched = sum(b["devices_matched"] for b in build["blocks"])
    composed = sum(1 for b in build["blocks"] if b["composed"])
    blocks_drc_clean = sum(1 for b in build["blocks"] if b["block_drc_clean"])
    blocks_matched = sum(
        1 for b in build["blocks"] if (b["block_match"] or {}).get("matched")
    )

    routed_nets = sum(b.get("routed_nets", 0) for b in build["blocks"])
    lvs_match = sum(
        1
        for b in build["blocks"]
        if (b.get("block_lvs") or {}).get("status") == "match"
    )

    lines.append(
        f"## Verdict: **{drawn} / {total_devices} devices drawn**, "
        f"**{drc_clean} / {total_devices} DRC-clean**, "
        f"**{matched} / {total_devices} re-extracted matching the schematic**; "
        f"{composed} / {len(build['blocks'])} blocks composed and routed "
        f"({routed_nets} nets), {blocks_drc_clean} DRC-clean, "
        f"{blocks_matched} device-count-matched, "
        f"**{lvs_match} / {len(build['blocks'])} LVS `match`**\n"
    )
    probe_routing_ok = bool(
        (build.get("gen_compose_probe") or {}).get("routing", {}).get("ok")
    )
    block_probe = build.get("gen_compose_block_probe") or {}
    block_routing = (block_probe.get("attempts") or {}).get("block-routing") or {}
    if probe_routing_ok and block_probe.get("ran"):
        family_clause = (
            "at an earlier pin, every `klt gen` generator and `klt "
            "gen-compose`'s router rejected the `ihp-sg13cmos5l` PDK family "
            "(klayout-tools#1462); **this run's own re-probe (below) shows "
            "that gap fixed at the current pin**, and this run *also* "
            "re-measured `klt gen-compose`'s router against a real "
            f"multi-net block (`{block_probe.get('block')}`, "
            f"{block_probe.get('nets_declared')} multi-pin nets), where it "
            f"routes **{block_routing.get('routed_net_count')} of "
            f"{block_routing.get('net_count')}** nets — "
            "klayout-tools#1962, still open at this pin: the layer/track "
            "assignment across many mutually-crossing nets that the "
            "closed klayout-tools#1467 channel-track fix (PR #1840, "
            "present at this pin) does not resolve, and the reason this "
            "flow keeps drawing and routing via this repo's own "
            "`cmos5l_devices.py`/`cmos5l_route.py`"
        )
    elif probe_routing_ok:
        family_clause = (
            "at an earlier pin, every `klt gen` generator and `klt "
            "gen-compose`'s router rejected the `ihp-sg13cmos5l` PDK family "
            "(klayout-tools#1462); **this run's own re-probe (below) shows "
            "that gap fixed at the current pin**, but `klt gen-compose`'s "
            "own router was separately measured routing only 1 of 13 nets "
            "on this design's smallest block past that fix -- the unsolved "
            "layer/track assignment across nets that is tracked open as "
            "klayout-tools#1962, the gap the closed klayout-tools#1467 "
            "channel-track fix hands off to -- that measurement predates "
            "this pin and has not been repeated against it this run, so "
            "this flow continues to draw and route via this repo's own "
            "`cmos5l_devices.py`/`cmos5l_route.py` rather than switching to "
            "`klt gen-compose`'s router on the strength of an unconfirmed "
            "fix"
        )
    else:
        family_clause = (
            "at this repo's pin every `klt gen` generator, and `klt "
            "gen-compose`'s router, rejects the `ihp-sg13cmos5l` PDK family "
            "(the gap klayout-tools#1462 tracked, **closed upstream "
            "2026-08-30, after this pin**; re-probed below), and past that "
            "fix `gen-compose` still routes 1 of 13 nets on this design's "
            "smallest block — the layer/track-assignment gap across nets "
            "tracked open as klayout-tools#1962, which the closed "
            "klayout-tools#1467 channel-track fix hands off to"
        )
    lines.append(
        "Drawn *and routed* by this repo's own `cmos5l_devices.py` / "
        f"`cmos5l_route.py` — {family_clause}. **Verified entirely by "
        f"`klt`**: `klt drc --deck {deck}`, "
        f"`klt extract --deck {deck} --pdk {pdk}` and `klt lvs`. Every "
        "device not drawn is a recorded, tracked upstream gap — see "
        "`layout/sg13cmos5l-pll/README.md`'s friction log, never a silent "
        "drop.\n"
    )
    return lines


def _per_block_lines(build: dict) -> list[str]:
    """### Per-block -- one row per block, every cell read out of `build.json`."""
    lines: list[str] = []
    lines.append("### Per-block\n")
    lines.append(
        "| Block | Groups drawn | Devices drawn | Devices | Group DRC clean | "
        "Group re-extract matches | Composed | Nets routed | Block DRC | "
        "Block re-extract matches schematic | Block LVS |"
    )
    lines.append("| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |")
    for block in build["blocks"]:
        lvs = block.get("block_lvs") or {}
        if not lvs:
            lvs_cell = "—"
        elif lvs.get("ran"):
            counts = lvs.get("counts") or {}
            devices = counts.get("devices", {})
            nets = counts.get("nets", {})
            lvs_cell = (
                f"**{lvs.get('status')}** "
                f"(devices {devices.get('matched')}/{devices.get('reference')}, "
                f"nets {nets.get('matched')}/{nets.get('reference')})"
            )
        else:
            lvs_cell = "not converted"
        routed = block.get("routed_nets", 0)
        incomplete = block.get("incomplete_nets", 0)
        routed_cell = f"{routed}" + (f" ({incomplete} incomplete)" if incomplete else "")
        lines.append(
            f"| `{block['name']}` | {block['groups_drawn']}/"
            f"{block['group_count']} | {block['devices_drawn']} | "
            f"{block['device_count']} | {block['devices_drc_clean']} | "
            f"{block['devices_matched']} | "
            f"{'yes' if block['composed'] else 'no'} | {routed_cell} | "
            f"{'clean' if block['block_drc_clean'] else block['block_drc_violations']} | "
            f"{'yes' if (block['block_match'] or {}).get('matched') else 'no'} | "
            f"{lvs_cell} |"
        )
    lines.append("")
    return lines


def _floorplan_lines(build: dict) -> list[str]:
    """### Floorplan -- only for blocks composed through the locality pass."""
    lines: list[str] = []
    # Floorplan section (issue #101): named blocks are composed through the
    # locality pass; report the wire-length arithmetic from the compose JSON
    # rather than re-deriving it here.
    locality_blocks = [
        (b["name"], (b.get("compose") or {}).get("floorplan"))
        for b in build["blocks"]
        if (b.get("compose") or {}).get("strategy") == "locality"
    ]
    if locality_blocks:
        lines.append("### Floorplan\n")
        for name, floorplan in locality_blocks:
            if not floorplan:
                continue
            lines.append(
                f"- `{name}` is composed through the locality floorplan pass "
                f"(issue #101): total routed wire "
                f"**{floorplan['wire_length_um']} um** vs "
                f"**{floorplan['baseline_wire_length_um']} um** for the same "
                "groups in the pre-#101 single-row order with by-name "
                f"tracks (of which the track axis alone is worth "
                f"`{floorplan['single_row_optimal_tracks_wire_length_um']} um`). "
                "Per-net lengths, the chosen group order, the member->slot "
                "assignment and the track order are in "
                f"`compose.{name}.json` -> `floorplan`."
            )
        lines.append("")
    return lines


def _gen_compose_probe_lines(build: dict) -> list[str]:
    """This run's two-pad `klt gen-compose` re-probe (klayout-tools#1462)."""
    lines: list[str] = []
    probe = build.get("gen_compose_probe") or {}
    if probe:
        placement = probe.get("placement", {})
        routing = probe.get("routing", {})
        lines.append(
            "`klt gen-compose` was re-probed this run against a throwaway "
            "two-pad cell on this same PDK, once placement-only and once with "
            "`routing` — the raw responses are `gen-compose.probe.*.json`:\n"
        )
        lines.append(
            f"- placement-only: exit {placement.get('returncode')} "
            f"({'accepted' if placement.get('ok') else 'rejected'})"
        )
        lines.append(
            f"- with `routing`: exit {routing.get('returncode')} "
            f"({'accepted' if routing.get('ok') else 'rejected'})"
            + (f" — `{routing.get('error')}`" if routing.get("error") else "")
        )
        lines.append("")
        if routing.get("ok"):
            lines.append(
                "**Both probes above are now accepted.** That rejection was "
                "the gap **klayout-tools#1462** tracked, and it **closed "
                "upstream on 2026-08-30T04:31Z**; the current pin (see "
                "`layout/requirements.txt`) is on or after that fix, so "
                "`klt gen-compose`'s router no longer rejects the "
                "`ihp-sg13cmos5l` PDK family outright on this throwaway "
                "two-pad probe cell. That is **not**, by itself, "
                "confirmation that `gen-compose`'s router handles a real "
                "multi-net block — which is what the next probe measures.\n"
            )
        else:
            lines.append(
                "That rejection is the gap **klayout-tools#1462** tracked, "
                "and it **closed upstream on 2026-08-30T04:31Z** — after "
                "this repo's `layout/requirements.txt` pin, which is why "
                "the probe above still rejects. Measured separately at "
                "that fix's own merge commit (`b10fa3c`), `klt gen "
                "mos_array --pdk ihp-sg13cmos5l` does now draw and "
                "`gen-compose` does accept a `routing` block — but on "
                "`cp`, the smallest block here, it routes **1 of 13 "
                "nets**, rejecting the rest with `crosses already-routed "
                "net`, because it has no track or layer assignment "
                "between nets. That no-assignment-between-nets behavior "
                "is the still-open **klayout-tools#1962** — the gap the "
                "closed **klayout-tools#1467** (filed from this very "
                "measurement, since fixed upstream by its channel-track "
                "PR #1840) hands off to. A pin bump therefore does not "
                "retire this flow's own router; see "
                "`layout/sg13cmos5l-pll/README.md`'s friction "
                "log.\n"
            )
    return lines


def _block_probe_lines(build: dict) -> list[str]:
    """#### Re-measured against a real block (klayout-tools#1962)."""
    lines: list[str] = []
    block_probe = build.get("gen_compose_block_probe") or {}
    if block_probe.get("ran"):
        attempts = block_probe.get("attempts") or {}
        declare = attempts.get("block-declare") or {}
        routed = attempts.get("block-routing") or {}
        two_layer = attempts.get("block-routing-two-layer") or {}
        # Both the bullets and the closing paragraph below read these; an
        # attempt the run never recorded reads as 0, never as a missing key.
        single_routed = routed.get("routed_net_count") or 0
        single_total = routed.get("net_count") or 0
        two_layer_routed = two_layer.get("routed_net_count") or 0
        two_layer_total = two_layer.get("net_count") or 0
        two_layer_error = two_layer.get("error")
        lines.append(
            "#### Re-measured against a real block (klayout-tools#1962)\n"
        )
        lines.append(
            "The two-pad probe above is far too small to exercise the finding "
            "that actually decides whether this flow's own router can be "
            "retired. So `klt gen-compose` is *also* re-probed every run "
            f"against **`{block_probe.get('block')}`**, this design's smallest "
            f"composed block — {block_probe.get('group_count')} already-drawn "
            f"group cells, {block_probe.get('device_count')} devices, "
            f"{block_probe.get('port_count')} declared ports and "
            f"{block_probe.get('nets_declared')} multi-pin `connectivity[]` "
            "nets, all taken straight from this run's own `plan.json` "
            "port→net map and drawn group geometry (never a synthetic case). "
            "Raw requests and responses are "
            "`gen-compose.probe.block-*.json`:\n"
        )
        lines.append(
            f"- declare-only (no `routing`): exit {declare.get('returncode')}, "
            f"{declare.get('net_count')} nets validated"
            + (f" — `{declare.get('error')}`" if declare.get("error") else "")
        )
        lines.append(
            f"- with `routing` (`layer_role: \"metal\"`): exit "
            f"{routed.get('returncode')} — **"
            f"{routed.get('routed_net_count')} of {routed.get('net_count')} "
            "nets routed**"
            + (f" — `{routed.get('error')}`" if routed.get("error") else "")
        )
        lines.append(
            "- with a second routing plane "
            "(`routing.cross_block_layer_role`): exit "
            f"{two_layer.get('returncode')}"
            # A rejected attempt reports 0 of 0 nets; say nothing rather
            # than print a count the attempt never got far enough to have.
            + (
                f" — **{two_layer_routed} of {two_layer_total} nets routed**"
                if two_layer_total > 0
                else ""
            )
            + (f" — `{two_layer_error}`" if two_layer_error else "")
        )
        lines.append("")
        reasons = routed.get("leg_rejection_reasons") or {}
        if reasons:
            lines.append(
                "Per-leg rejection reasons on the routed attempt, most "
                "frequent first (the full strings are in the committed "
                "response):\n"
            )
            for reason, count in list(reasons.items())[:6]:
                lines.append(f"- {count} × `{reason}`")
            lines.append("")
        if single_routed < single_total:
            # What this run's own two-layer attempt recorded decides the
            # clause about the second plane. Asserting a rejection the
            # attempt did not report would contradict the bullet above it.
            if two_layer_error:
                second_plane = (
                    "the second routing plane that "
                    "would let a rejected net move out of the way cannot be "
                    "selected on this PDK family at all — the error above lists "
                    "the roles that family *does* expose, and `metal` is the only "
                    "routing metal among them. That is why a pin bump past "
                    "klayout-tools#1462 does not retire `cmos5l_route.py`."
                )
            elif two_layer_total <= 0:
                second_plane = (
                    "the attempt that adds a second routing plane recorded "
                    "neither an error nor a net count of its own, so this run "
                    "measured nothing about that plane. `cmos5l_route.py` is "
                    "still required on the routing side."
                )
            elif two_layer_routed < two_layer_total:
                second_plane = (
                    "the second routing plane that lets a rejected net move "
                    "out of the way **was** accepted on this run: adding "
                    "`routing.cross_block_layer_role` returned exit "
                    f"{two_layer.get('returncode')} with no error and routed "
                    f"**{two_layer_routed} of {two_layer_total} nets**, against "
                    f"{single_routed} of {single_total} on the single plane. "
                    "Declared nets are still left unrouted with it, so "
                    "`cmos5l_route.py` is still required on the routing side."
                )
            else:
                second_plane = (
                    "the second routing plane that lets a rejected net move "
                    "out of the way **was** accepted on this run, and with it "
                    "**every declared net routed** "
                    f"({two_layer_routed} of {two_layer_total}, against "
                    f"{single_routed} of {single_total} on the single plane). "
                    "What is left on the routing side is the single-plane "
                    "case; see `layout/sg13cmos5l-pll/README.md`'s friction "
                    "log."
                )
            lines.append(
                "**klayout-tools#1962 reproduces at this pin** — the "
                "layer/track-assignment gap the closed klayout-tools#1467 "
                "(its channel-track fix present at this pin) hands off "
                "to. The first net "
                "accepted rejects the rest, and " + second_plane + "\n"
            )
        else:
            lines.append(
                "**klayout-tools#1962 no longer reproduces at this pin.** "
                "Every declared net routed. This flow's own router is no "
                "longer required on the routing side; see "
                "`layout/sg13cmos5l-pll/README.md`'s friction log.\n"
            )
    return lines


def _generator_footprint_lines(build: dict) -> list[str]:
    """#### Generator-drawn footprints, re-measured."""
    lines: list[str] = []
    footprints = build.get("generator_footprint_probe") or []
    if footprints:
        lines.append("#### Generator-drawn footprints, re-measured\n")
        lines.append(
            "klayout-tools#1462 — the gap that made this flow draw its own "
            "footprints — is closed, and `klt gen mos_array`/`res_array` do "
            "now draw on `ihp-sg13cmos5l`. Drawing is not the bar, though: a "
            "generator-drawn footprint has to carry the **ratified "
            "thick-oxide flavour** (DR-002 Decision 0), put a **biased, "
            "schematic-named body** under every PMOS, and report **terminal "
            "columns at least "
            f"{footprints[0].get('required_column_pitch_um')} µm apart** so "
            "`cmos5l_route.py`'s riser scheme can escape them. Each is "
            "measured below on this design's own group parameters, with the "
            "raw responses in `gen.probe.*.json` / `drc.genprobe_*.json` / "
            "`extract.genprobe_*.json`:\n"
        )
        lines.append(
            "| Generator probe | Source group | Draws | DRC | Extracts as | "
            "Riser column pitch | Body port | Unbiased PMOS bodies |"
        )
        lines.append("| --- | --- | --- | --- | --- | --- | --- | --- |")
        for entry in footprints:
            if not entry.get("drew"):
                lines.append(
                    f"| `{entry['generator']}` (`{entry['key']}`) | "
                    f"`{entry['source_group']}` | no — `{entry.get('error')}` "
                    "| — | — | — | — | — |"
                )
                continue
            models = entry.get("pdk_models") or []
            counts = entry.get("device_counts") or {}
            pitch = entry.get("min_port_column_pitch_um")
            lines.append(
                f"| `{entry['generator']}` (`{entry['key']}`) | "
                f"`{entry['source_group']}` | yes | "
                f"{'clean' if entry.get('drc_clean') else entry.get('drc_violation_count')} | "
                f"{', '.join(f'`{k}`×{v}' for k, v in counts.items()) or '—'}"
                + (f" → {', '.join('`' + m + '`' for m in models)}" if models else "")
                + " | "
                + (
                    f"{pitch} µm "
                    + ("✅" if entry.get("column_pitch_ok") else "❌ under "
                       f"{entry.get('required_column_pitch_um')} µm")
                    if pitch is not None
                    else "—"
                )
                + " | "
                + ("yes" if entry.get("body_port_declared") else "**no**")
                + f" | {entry.get('unbiased_pmos_body_nets')} |"
            )
        lines.append("")
        notes = [
            note
            for entry in footprints
            for note in entry.get("drc_hint_notes") or []
        ]
        if notes:
            lines.append(
                "`drc_hints.notes[]` the generator itself reported on these "
                "requests:\n"
            )
            for note in sorted(set(notes)):
                lines.append(f"- `{note}`")
            lines.append("")
    return lines


def _interconnect_lines(build: dict) -> list[str]:
    """How `cmos5l_route.py` drew the interconnect, plus incomplete nets."""
    lines: list[str] = []
    lines.append(
        "Interconnect is therefore drawn by `cmos5l_route.py`: one vertical "
        "`Metal2` riser per device terminal, one horizontal `Metal3` trunk per "
        "net in a channel above the row, `Via1`/`Via2` between them, and the "
        "net name written on `Metal3.pin` (30/2) — the layer this deck's own "
        "`EXTRACTION_DECK.metal_labels` reads. Every net and every terminal's "
        "net membership comes from `plan.json`'s own "
        "`groups[].members[].ports` map, which is derived from the committed "
        "schematic netlist rather than typed in.\n"
    )
    lines.append(
        "| Block | Terminals routed | Nets | Wire length (µm) | Nets the layout cannot complete |"
    )
    lines.append("| --- | --- | --- | --- | --- |")
    for block in build["blocks"]:
        compose = block.get("compose") or {}
        routing = compose.get("routing") or {}
        incomplete = sorted({n["net"] for n in routing.get("incomplete_nets", [])})
        lines.append(
            f"| `{block['name']}` | {compose.get('terminal_count', 0)} | "
            f"{routing.get('net_count', 0)} | "
            f"{routing.get('wire_length_um', 0)} | "
            f"{'`' + '`, `'.join(incomplete) + '`' if incomplete else '—'} |"
        )
    lines.append("")
    incomplete_all = [
        note
        for block in build["blocks"]
        for note in ((block.get("compose") or {}).get("routing") or {}).get(
            "incomplete_nets", []
        )
    ]
    if incomplete_all:
        lines.append(
            "A net listed as incomplete is routed between the terminals that "
            "*do* exist and reported here with the undrawn device's own "
            "blocked reason — never dropped, never counted as fully routed. "
            "Grouped by reason (the full text is in each block's own "
            "`compose.<block>.json` and in `plan.json`'s `blocked_reason`):\n"
        )
        by_reason: dict[str, list[str]] = {}
        seen: set[tuple[str, str]] = set()
        for note in incomplete_all:
            key = (note["net"], note["missing_pin"])
            if key in seen:
                continue
            seen.add(key)
            by_reason.setdefault(note["reason"], []).append(
                f"`{note['net']}` (missing `{note['missing_pin']}`)"
            )
        for reason, entries in by_reason.items():
            lines.append(f"- {', '.join(entries)}")
            lines.append(f"  - reason: {reason}")
        lines.append("")
    return lines


def _routing_lines(build: dict) -> list[str]:
    """### Routing -- the probes, the generator footprints and this flow's own."""
    lines: list[str] = []
    lines.append("### Routing\n")
    lines += _gen_compose_probe_lines(build)
    lines += _block_probe_lines(build)
    lines += _generator_footprint_lines(build)
    lines += _interconnect_lines(build)
    return lines


def _never_drawn_lines(build: dict) -> list[str]:
    """### Devices recorded but never drawn -- the captured reason for each."""
    lines: list[str] = []
    lines.append("### Devices recorded but never drawn\n")
    reasons: dict[str, list[str]] = {}
    for block in build["blocks"]:
        for result in block["results"]:
            if result.get("attempted"):
                continue
            reasons.setdefault(result["reason"], []).append(result["group_id"])
    if reasons:
        for reason, ids in reasons.items():
            lines.append(f"- `{'`, `'.join(sorted(ids))}` — {reason}")
    else:
        lines.append("- none: every planned device was drawn.")
    lines.append("")
    return lines


def _lvs_line(name: str, lvs: dict) -> str:
    counts = lvs.get("counts") or {}
    categories = lvs.get("category_counts") or {}
    return (
        f"{name} — **{lvs.get('status')}**, "
        f"devices {counts.get('devices', {}).get('matched')}/"
        f"{counts.get('devices', {}).get('reference')}, "
        f"nets {counts.get('nets', {}).get('matched')}/"
        f"{counts.get('nets', {}).get('reference')}, "
        f"pins {counts.get('pins', {}).get('matched')}/"
        f"{counts.get('pins', {}).get('reference')}; "
        f"`mismatch_count` {lvs.get('mismatch_count')} "
        f"({', '.join(f'{k}: {v}' for k, v in sorted(categories.items())) or 'none'})"
    )


def _lvs_lines(build: dict) -> list[str]:
    """### LVS status -- per block, read out of `lvs.<block>.json`."""
    lines: list[str] = []
    lines.append("### LVS status\n")
    lines.append(
        "`klt lvs` is run per composed block against that block's own "
        "committed schematic netlist (derived into the plain-element "
        "reference form and committed as "
        "`<block>.reference.spice`, so this evidence is self-contained). "
        "Per-block, read out of `lvs.<block>.json` rather than asserted:\n"
    )
    for block in build["blocks"]:
        lvs = block.get("block_lvs") or {}
        if not lvs.get("ran"):
            lines.append(
                f"- `{block['name']}` — **not converted**: "
                f"{lvs.get('error') or 'no LVS response'}"
            )
            continue
        lines.append("- " + _lvs_line(f"`{block['name']}`", lvs))
    lines.append("")
    lines.append(
        "The reference for every block is the plain-element text this run "
        "itself derived from the committed schematic netlist and committed "
        "as `<block>.reference.spice`: MOS/resistor `X` cards converted by "
        "`klayout_tools.netlist_normalize` (the same conversion "
        "`reference.form: \"subckt-call\"` performs); each `cap_cmomi` card "
        "rewritten into the unit-suffixed `X ... cap_cmomi W=<um>U L=<um>U` "
        "shape `klt lvs`'s custom-device-class reader (klayout-tools#1942/"
        "#1944, carried at this repo's pin) recognises, with `m=` expanded one "
        "card per unit to match the one-marker-per-unit footprint; and each "
        "converted resistor card given the resistance `klt extract` itself "
        "computes for the card's own `L`/`W` "
        "(`klayout_tools.extract.resistor_r_ohm_for_geometry`) plus its "
        "`A`/`P` in the reader's SI units (`A=<um^2>P`, `P=<um>U`, issue "
        "#646). Resistor blocks also carry `options.compare_parameters` "
        "naming every parameter of every drawn-resistor class, so `L`/`W`/"
        "`A`/`P` take part in the compare instead of being disclosed as "
        "`device.geometry_not_compared`. The rewrite is caller-side because "
        "no request shape derives the card itself -- see the README's LVS "
        "section and friction log."
    )
    lines.append("")
    return lines


def _device_flavor_lines(plan: dict) -> list[str]:
    """### Device flavor -- the plan's own prose, plus the closing pointer."""
    lines: list[str] = []
    lines.append("### Device flavor\n")
    lines.append(plan["device_flavor"])
    lines.append("")
    lines.append(
        "See `plan.json` for the full derived device plan, `build.json` for "
        "the per-group and per-block results, and `drc.<cell>.json` / "
        "`extract.<cell>.json` / `lvs.<block>.json` for the raw `klt` "
        "responses each claim above was read out of."
    )
    return lines


def render(
    record_name: str,
    plan: dict,
    build: dict | None,
    pdk: str,
    deck: str,
    pdk_info: dict,
    deck_info: dict,
    klt_version: str,
) -> str:
    """Return the full `record.md` text for one record.

    Pure: no subprocess, no PDK, no filesystem. `build` is `None` for a
    plan-only run. The returned text is exactly what `main()` writes.
    """
    lines = _header_lines(record_name, klt_version, pdk, deck, pdk_info, deck_info)
    if build is None:
        lines += _plan_only_lines(plan)
        return "\n".join(lines) + "\n"
    lines += _verdict_lines(plan, build, pdk, deck)
    lines += _per_block_lines(build)
    lines += _floorplan_lines(build)
    lines += _routing_lines(build)
    lines += _never_drawn_lines(build)
    lines += _lvs_lines(build)
    lines += _device_flavor_lines(plan)
    return "\n".join(lines) + "\n"


def main(argv: list[str]) -> int:
    if len(argv) < 5:
        print(
            "usage: render-pll-cmos5l-record.py <record-dir> <klt> <pdk> <deck> "
            "[pdk-root]",
            file=sys.stderr,
        )
        return 2
    record_dir = Path(argv[1])
    klt, pdk, deck = argv[2], argv[3], argv[4]
    pdk_root = argv[5] if len(argv) > 5 and argv[5] else None

    plan = json.loads((record_dir / "plan.json").read_text())
    build_path = record_dir / "build.json"
    build = json.loads(build_path.read_text()) if build_path.is_file() else None

    pdk_cmd = [klt, "pdk", "find", "--pdk", pdk, "--format", "json"]
    if pdk_root:
        pdk_cmd[3:3] = ["--pdk-root", pdk_root]
    pdk_info = _run_json(pdk_cmd)
    # `klt deck info --format json` returns `{"decks": [...]}`, not the flat
    # object `klt pdk find` returns -- unwrap the requested deck's entry.
    deck_info = next(
        (
            entry
            for entry in _run_json(
                [klt, "deck", "info", "--deck", deck, "--format", "json"]
            ).get("decks", [])
            if entry.get("deck") == deck
        ),
        {},
    )
    klt_version = subprocess.run(
        [klt, "--version"], capture_output=True, text=True
    ).stdout.strip()

    (record_dir / "record.md").write_text(
        render(
            record_dir.name,
            plan,
            build,
            pdk,
            deck,
            pdk_info,
            deck_info,
            klt_version,
        )
    )
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main(sys.argv))
