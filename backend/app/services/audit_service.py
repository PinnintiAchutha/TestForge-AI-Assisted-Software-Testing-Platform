"""Audit logging and notification dispatching services."""

from typing import Any, Dict, Optional

from sqlalchemy.orm import Session

from app.models.project import ProjectActivity
from app.models.system import AuditLog, Notification, NotificationPreference


def record_audit_log(
    db: Session,
    *,
    user_id: Optional[int],
    username: Optional[str],
    action: str,
    resource_type: str,
    resource_id: Optional[str] = None,
    ip_address: Optional[str] = None,
    details: Optional[Dict[str, Any]] = None,
) -> AuditLog:
    """Persist an immutable audit log entry."""
    entry = AuditLog(
        user_id=user_id,
        username=username,
        action=action,
        resource_type=resource_type,
        resource_id=str(resource_id) if resource_id is not None else None,
        ip_address=ip_address,
        details=details or {},
    )
    db.add(entry)
    return entry


def record_project_activity(
    db: Session,
    *,
    project_id: int,
    actor_id: Optional[int],
    action: str,
    entity_type: str,
    entity_id: Optional[int],
    summary: str,
    details: Optional[Dict[str, Any]] = None,
) -> ProjectActivity:
    """Record a project timeline activity event."""
    activity = ProjectActivity(
        project_id=project_id,
        actor_id=actor_id,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        summary=summary,
        details=details or {},
    )
    db.add(activity)
    return activity


def create_notification(
    db: Session,
    *,
    user_id: int,
    category: str,
    title: str,
    message: str,
    link: Optional[str] = None,
) -> Optional[Notification]:
    """Create an in-app notification if user preferences allow this category."""
    pref = db.query(NotificationPreference).filter(NotificationPreference.user_id == user_id).first()
    if pref:
        category_map = {
            "test_run": pref.on_execution_complete,
            "test_failure": pref.on_test_failure,
            "bug_assigned": pref.on_bug_assigned,
            "project_activity": pref.on_project_activity,
        }
        if not category_map.get(category, True):
            return None

    notif = Notification(
        user_id=user_id,
        category=category,
        title=title,
        message=message,
        link=link,
    )
    db.add(notif)
    return notif
