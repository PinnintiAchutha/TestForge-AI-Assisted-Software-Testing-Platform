"""Advanced RBAC, custom roles, project-level ACLs, session revocation, and PDF/CSV security audit exports."""

import csv
import io
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

from fastapi import HTTPException
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from sqlalchemy.orm import Session

from app.models.security_governance import ProjectRoleOverride, SecurityEvent, UserSession
from app.models.system import AuditLog
from app.models.user import Permission, Role, User
from app.services.audit_service import record_audit_log


def record_security_event(
    db: Session,
    *,
    user_id: Optional[int],
    event_type: str,
    severity: str,
    summary: str,
    ip_address: Optional[str] = None,
    metadata: Optional[Dict[str, Any]] = None,
) -> SecurityEvent:
    ev = SecurityEvent(
        user_id=user_id,
        event_type=event_type,
        severity=severity,
        ip_address=ip_address,
        summary=summary,
        metadata_json=metadata or {},
    )
    db.add(ev)
    return ev


def create_custom_role(
    db: Session,
    *,
    name: str,
    display_name: str,
    description: Optional[str],
    permission_codes: List[str],
    actor: User,
) -> Role:
    clean_name = name.strip().lower().replace(" ", "_")
    if db.query(Role).filter(Role.name == clean_name).first():
        raise HTTPException(status_code=409, detail=f"Role '{clean_name}' already exists")

    perms = db.query(Permission).filter(Permission.code.in_(permission_codes)).all()
    role = Role(
        name=clean_name,
        display_name=display_name,
        description=description,
        permissions=perms,
    )
    db.add(role)
    record_security_event(
        db,
        user_id=actor.id,
        event_type="role_created",
        severity="warning",
        summary=f"{actor.username} created custom role '{clean_name}' with {len(perms)} permissions",
        metadata={"permission_codes": [p.code for p in perms]},
    )
    record_audit_log(
        db,
        user_id=actor.id,
        username=actor.username,
        action="rbac.role_create",
        resource_type="role",
        resource_id=clean_name,
        details={"permissions": [p.code for p in perms]},
    )
    db.commit()
    db.refresh(role)
    return role


def update_role_permissions(
    db: Session,
    *,
    role_id: int,
    permission_codes: List[str],
    actor: User,
) -> Role:
    role = db.query(Role).filter(Role.id == role_id).first()
    if not role:
        raise HTTPException(status_code=404, detail="Role not found")
    if role.name == "admin" and "admin:manage" not in permission_codes:
        raise HTTPException(status_code=400, detail="Cannot remove 'admin:manage' from core admin role")

    old_codes = sorted(p.code for p in role.permissions)
    perms = db.query(Permission).filter(Permission.code.in_(permission_codes)).all()
    role.permissions = perms
    new_codes = sorted(p.code for p in perms)

    record_security_event(
        db,
        user_id=actor.id,
        event_type="permission_updated",
        severity="warning",
        summary=f"{actor.username} updated permissions for role '{role.name}'",
        metadata={"old_permissions": old_codes, "new_permissions": new_codes},
    )
    record_audit_log(
        db,
        user_id=actor.id,
        username=actor.username,
        action="rbac.role_permissions_update",
        resource_type="role",
        resource_id=str(role.id),
        details={"old": old_codes, "new": new_codes},
    )
    db.commit()
    db.refresh(role)
    return role


def set_project_acl_override(
    db: Session,
    *,
    project_id: int,
    user_id: int,
    granted_permissions: List[str],
    revoked_permissions: List[str],
    actor: User,
) -> ProjectRoleOverride:
    existing = (
        db.query(ProjectRoleOverride)
        .filter(ProjectRoleOverride.project_id == project_id, ProjectRoleOverride.user_id == user_id)
        .first()
    )
    if existing:
        existing.granted_permissions = granted_permissions
        existing.revoked_permissions = revoked_permissions
        existing.updated_by = actor.id
        ov = existing
    else:
        ov = ProjectRoleOverride(
            project_id=project_id,
            user_id=user_id,
            granted_permissions=granted_permissions,
            revoked_permissions=revoked_permissions,
            updated_by=actor.id,
        )
        db.add(ov)

    record_security_event(
        db,
        user_id=actor.id,
        event_type="acl_override",
        severity="info",
        summary=f"{actor.username} updated project #{project_id} ACL override for user #{user_id}",
        metadata={"granted": granted_permissions, "revoked": revoked_permissions},
    )
    db.commit()
    db.refresh(ov)
    return ov


def resolve_user_project_permissions(db: Session, user: User, project_id: int) -> Dict[str, Any]:
    base_codes = {p.code for p in (user.role.permissions if user.role else [])}
    ov = (
        db.query(ProjectRoleOverride)
        .filter(ProjectRoleOverride.project_id == project_id, ProjectRoleOverride.user_id == user.id)
        .first()
    )
    granted = set(ov.granted_permissions) if ov else set()
    revoked = set(ov.revoked_permissions) if ov else set()
    effective = sorted((base_codes | granted) - revoked)
    return {
        "user_id": user.id,
        "project_id": project_id,
        "role": user.role.name if user.role else None,
        "base_permissions": sorted(base_codes),
        "granted_overrides": sorted(granted),
        "revoked_overrides": sorted(revoked),
        "effective_permissions": effective,
    }


def register_user_session(
    db: Session,
    *,
    user_id: int,
    ip_address: Optional[str] = None,
    user_agent: Optional[str] = None,
) -> UserSession:
    sess = UserSession(
        user_id=user_id,
        session_uid=f"sess_{uuid.uuid4().hex}",
        ip_address=ip_address,
        user_agent=user_agent,
        is_revoked=False,
        expires_at=datetime.now(timezone.utc) + timedelta(days=7),
    )
    db.add(sess)
    db.commit()
    db.refresh(sess)
    return sess


def revoke_user_session(db: Session, session_id: int, actor: User) -> UserSession:
    sess = db.query(UserSession).filter(UserSession.id == session_id).first()
    if not sess:
        raise HTTPException(status_code=404, detail="Session not found")
    sess.is_revoked = True
    record_security_event(
        db,
        user_id=actor.id,
        event_type="session_revoked",
        severity="warning",
        summary=f"{actor.username} revoked session {sess.session_uid} for user #{sess.user_id}",
    )
    db.commit()
    db.refresh(sess)
    return sess


def export_security_audit_csv(db: Session) -> bytes:
    events = db.query(SecurityEvent).order_by(SecurityEvent.created_at.desc()).limit(250).all()
    audits = db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(250).all()

    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(["Source", "ID", "Event / Action", "Severity", "User", "Summary / Resource", "Timestamp"])
    for e in events:
        writer.writerow(["security_event", e.id, e.event_type, e.severity, e.user_id or "", e.summary, e.created_at.isoformat()])
    for a in audits:
        writer.writerow(["audit_log", a.id, a.action, "info", a.username or "", f"{a.resource_type}#{a.resource_id}", a.created_at.isoformat()])
    return out.getvalue().encode("utf-8")


def export_security_audit_pdf(db: Session) -> bytes:
    events = db.query(SecurityEvent).order_by(SecurityEvent.created_at.desc()).limit(60).all()
    audits = db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(60).all()

    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=letter)
    styles = getSampleStyleSheet()
    elements = [
        Paragraph("TestForge Security & RBAC Governance Audit Report", styles["Title"]),
        Paragraph(
            f"Generated: {datetime.now(timezone.utc).isoformat()} | Security Events: {len(events)} | Audit Logs: {len(audits)}",
            styles["Normal"],
        ),
        Spacer(1, 12),
    ]
    rows = [["Type", "Severity", "Summary", "Timestamp"]]
    for e in events[:30]:
        rows.append([e.event_type, e.severity, e.summary[:65], e.created_at.strftime("%Y-%m-%d %H:%M")])
    for a in audits[:20]:
        rows.append([a.action, "audit", f"{a.username or 'sys'}: {a.resource_type}", a.created_at.strftime("%Y-%m-%d %H:%M")])

    table = Table(rows, colWidths=[125, 65, 230, 100])
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0f172a")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("PADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    elements.append(table)
    doc.build(elements)
    return buf.getvalue()
