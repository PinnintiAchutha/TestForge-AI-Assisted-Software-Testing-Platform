"""Unit tests for AuditLog JSON filter & export helper."""

import json
from datetime import datetime, timezone

from app.models.system import AuditLog
from app.services.audit_export_helper import filter_and_export_audit_logs


def test_filter_and_export_audit_logs():
    logs = [
        AuditLog(id=1, username="admin", action="rbac.role_create", resource_type="role", resource_id="1", created_at=datetime(2026, 12, 17, tzinfo=timezone.utc)),
        AuditLog(id=2, username="qa", action="project.create", resource_type="project", resource_id="2", created_at=datetime(2026, 12, 17, tzinfo=timezone.utc)),
    ]
    out = json.loads(filter_and_export_audit_logs(logs, action_prefix="rbac."))
    assert len(out) == 1
    assert out[0]["username"] == "admin"
