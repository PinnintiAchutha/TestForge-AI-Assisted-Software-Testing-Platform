"""Filter and serialize AuditLog entries to structured JSON."""

import json
from typing import List, Optional

from app.models.system import AuditLog


def filter_and_export_audit_logs(
    logs: List[AuditLog],
    *,
    action_prefix: Optional[str] = None,
    username: Optional[str] = None,
) -> str:
    """Filter AuditLog objects and export JSON array."""
    filtered = []
    for entry in logs:
        if action_prefix and not entry.action.startswith(action_prefix):
            continue
        if username and entry.username != username:
            continue
        filtered.append(
            {
                "id": entry.id,
                "username": entry.username,
                "action": entry.action,
                "resource_type": entry.resource_type,
                "resource_id": entry.resource_id,
                "details": entry.details or {},
                "created_at": entry.created_at.isoformat() if entry.created_at else None,
            }
        )
    return json.dumps(filtered, indent=2)
