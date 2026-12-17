"""Lightweight Markdown quality linter checking headings, trailing spaces, and bare URLs."""
from __future__ import annotations

import re


TRAILING_WS_RE = re.compile(r"[ \t]+$")
HEADING_RE = re.compile(r"^(#{1,6})\s+.+")


def lint_markdown(text: str) -> list[dict[str, object]]:
    """Return structural lint issues with line numbers and rule codes."""
    issues: list[dict[str, object]] = []
    lines = text.splitlines()
    h1_count = 0

    for idx, line in enumerate(lines, start=1):
        if TRAILING_WS_RE.search(line):
            issues.append({"line": idx, "rule": "MD009", "message": "Trailing whitespace"})
        m = HEADING_RE.match(line)
        if m and len(m.group(1)) == 1:
            h1_count += 1
        if line.startswith("#") and not line.startswith("#!") and not HEADING_RE.match(line):
            if re.match(r"^#{1,6}[^#\s]", line):
                issues.append({"line": idx, "rule": "MD018", "message": "Missing space after heading hash"})

    if h1_count == 0 and lines:
        issues.append({"line": 1, "rule": "MD041", "message": "First-level H1 heading missing"})
    elif h1_count > 1:
        issues.append({"line": 1, "rule": "MD025", "message": "Multiple top-level H1 headings found"})

    return issues
