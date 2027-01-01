"""Shared klt and PDK provenance for both PLL layout records."""

from __future__ import annotations


def pdk_find_command(klt: str, pdk: str, pdk_root: str | None) -> list[str]:
    """Build the lookup argv. The optional root belongs to `find` (#124)."""
    cmd = [klt, "pdk", "find"]
    if pdk_root:
        cmd.extend(["--pdk-root", pdk_root])
    cmd.extend(["--pdk", pdk, "--format", "json"])
    return cmd


def provenance_lines(klt_version: str, pdk: str, pdk_info: dict) -> list[str]:
    """Render the three lines common to both record headers."""
    lines = [
        f"- **klt**: `{klt_version or 'unknown'}`",
        f"- **PDK variant requested**: `{pdk}`",
    ]
    if pdk_info.get("root"):
        lines.append(
            f"- **PDK resolved**: `{pdk_info.get('variant')}` at "
            f"`{pdk_info.get('root')}` (via {pdk_info.get('resolved_via')})"
        )
    else:
        lines.append("- **PDK resolved**: not resolved (plan-only run)")
    return lines
