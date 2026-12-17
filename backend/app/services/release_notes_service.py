"""Structured Markdown release-readiness summary builder from quality gates, bugs, and test runs."""
from __future__ import annotations

from typing import Any


def build_release_readiness_notes(
    project_name: str,
    version_tag: str,
    gate_verdict: str,
    checks: list[dict[str, Any]],
    resolved_bugs: list[dict[str, Any]],
    open_blockers: list[dict[str, Any]],
    pass_rate: float,
    coverage_percent: float,
) -> str:
    """Generate structured Markdown release notes summarizing quality readiness and defects."""
    lines = [
        f"# Release Readiness Notes — {project_name} ({version_tag})",
        "",
        f"- **Quality Gate Verdict:** `{gate_verdict}`",
        f"- **Test Pass Rate:** `{round(float(pass_rate), 2)}%`",
        f"- **Code Coverage:** `{round(float(coverage_percent), 2)}%`",
        "",
        "## Quality Gate Checks",
    ]
    if checks:
        lines.append("| Check | Actual | Threshold | Status |")
        lines.append("|---|---:|---:|---|")
        for c in checks:
            status = "PASS" if c.get("passed") else "FAIL"
            lines.append(
                f"| {c.get('label', c.get('rule', 'Rule'))} | {c.get('actual', '-')} | {c.get('threshold', '-')} | {status} |"
            )
    else:
        lines.append("_No quality gate checks recorded._")

    lines.extend(["", f"## Resolved Defects ({len(resolved_bugs)})"])
    if resolved_bugs:
        for b in resolved_bugs:
            lines.append(f"- `{b.get('bug_key', 'BUG')}` [{b.get('severity', 'medium')}]: {b.get('title', 'Untitled')}")
    else:
        lines.append("- None")

    lines.extend(["", f"## Open Blockers ({len(open_blockers)})"])
    if open_blockers:
        for b in open_blockers:
            lines.append(f"- `{b.get('bug_key', 'BUG')}` [{b.get('severity', 'high')}]: {b.get('title', 'Untitled')}")
    else:
        lines.append("- None — ready for deployment")

    return "\n".join(lines) + "\n"
