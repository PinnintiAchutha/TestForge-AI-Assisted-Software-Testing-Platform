"""Unit tests for bug report CSV and JSON export serializers."""

import json
from datetime import datetime, timezone

from app.models.bug import BugReport
from app.services.bug_export_service import export_bugs_csv, export_bugs_json


def test_export_bugs_csv_and_json():
    b = BugReport(
        id=1,
        project_id=1,
        bug_key="FIN-BUG-0001",
        title="Token validation mismatch",
        description="JWT fails on clock skew",
        status="open",
        severity="critical",
        priority="urgent",
        category="auth_or_permission",
        is_flaky_suspected=False,
        created_at=datetime(2026, 12, 17, tzinfo=timezone.utc),
    )
    csv_text = export_bugs_csv([b])
    assert "FIN-BUG-0001" in csv_text
    assert "Token validation mismatch" in csv_text

    parsed = json.loads(export_bugs_json([b]))
    assert len(parsed) == 1
    assert parsed[0]["bug_key"] == "FIN-BUG-0001"
    assert parsed[0]["severity"] == "critical"
