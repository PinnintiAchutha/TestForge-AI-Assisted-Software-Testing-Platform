"""CSV formula injection sanitizer for safe spreadsheet exports."""
from __future__ import annotations

import csv
import io
from typing import Any


FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")


def sanitize_csv_cell(value: Any) -> str:
    """Neutralize spreadsheet formula triggers by prefixing a single quote."""
    if value is None:
        return ""
    text = str(value)
    if text.startswith(FORMULA_PREFIXES):
        return "'" + text
    return text


def render_safe_csv(headers: list[str], rows: list[list[Any]]) -> str:
    """Render headers and rows into a formula-injection-safe CSV string."""
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow([sanitize_csv_cell(h) for h in headers])
    for row in rows:
        writer.writerow([sanitize_csv_cell(cell) for cell in row])
    return buf.getvalue()
