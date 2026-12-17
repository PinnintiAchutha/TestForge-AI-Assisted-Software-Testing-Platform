"""Bug report CSV and JSON export serialization utilities."""

import csv
import io
import json
from typing import List

from app.models.bug import BugReport


def export_bugs_csv(bugs: List[BugReport]) -> str:
    """Serialize BugReport records into RFC-4180 CSV text."""
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(
        ["bug_key", "title", "status", "severity", "priority", "category", "is_flaky_suspected", "created_at"]
    )
    for b in bugs:
        writer.writerow(
            [
                b.bug_key,
                b.title,
                b.status,
                b.severity,
                b.priority,
                b.category,
                str(b.is_flaky_suspected),
                b.created_at.isoformat() if b.created_at else "",
            ]
        )
    return out.getvalue()


def export_bugs_json(bugs: List[BugReport]) -> str:
    """Serialize BugReport records into structured JSON text."""
    items = [
        {
            "bug_key": b.bug_key,
            "title": b.title,
            "description": b.description,
            "status": b.status,
            "severity": b.severity,
            "priority": b.priority,
            "category": b.category,
            "root_cause_suggestion": b.root_cause_suggestion,
            "is_flaky_suspected": b.is_flaky_suspected,
            "created_at": b.created_at.isoformat() if b.created_at else None,
        }
        for b in bugs
    ]
    return json.dumps(items, indent=2)
