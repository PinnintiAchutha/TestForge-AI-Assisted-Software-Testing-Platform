"""Advanced RBAC, Custom Roles, Project ACL Overrides, Sessions, Security Events, and Audit Exports."""

from typing import List, Optional

from fastapi import APIRouter, Depends, Query, Request, Response
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user, require_roles
from app.models.security_governance import ProjectRoleOverride, SecurityEvent, UserSession
from app.models.user import Permission, Role, User
from app.schemas.auth import PermissionOut, RoleOut
from app.services import governance_service

router = APIRouter(prefix="/governance", tags=["RBAC & Security Governance"])


class CustomRoleCreate(BaseModel):
    name: str = Field(min_length=2, max_length=50)
    display_name: str = Field(min_length=2, max_length=100)
    description: Optional[str] = None
    permission_codes: List[str] = Field(default_factory=list)


class RolePermissionsUpdate(BaseModel):
    permission_codes: List[str]


class ProjectACLOverridePayload(BaseModel):
    project_id: int
    user_id: int
    granted_permissions: List[str] = Field(default_factory=list)
    revoked_permissions: List[str] = Field(default_factory=list)


@router.get("/permissions", response_model=List[PermissionOut])
def list_permissions(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["admin"])),
):
    return db.query(Permission).order_by(Permission.module, Permission.code).all()


@router.get("/roles", response_model=List[RoleOut])
def list_roles(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["admin"])),
):
    return db.query(Role).order_by(Role.id).all()


@router.post("/roles", response_model=RoleOut, status_code=201)
def create_role(
    payload: CustomRoleCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["admin"])),
):
    return governance_service.create_custom_role(
        db,
        name=payload.name,
        display_name=payload.display_name,
        description=payload.description,
        permission_codes=payload.permission_codes,
        actor=current_user,
    )


@router.patch("/roles/{role_id}/permissions", response_model=RoleOut)
def update_role_perms(
    role_id: int,
    payload: RolePermissionsUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["admin"])),
):
    return governance_service.update_role_permissions(
        db, role_id=role_id, permission_codes=payload.permission_codes, actor=current_user
    )


@router.get("/project-acl/{project_id}")
def list_project_acl_overrides(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["admin", "project_manager"])),
):
    rows = db.query(ProjectRoleOverride).filter(ProjectRoleOverride.project_id == project_id).all()
    return [
        {
            "id": r.id,
            "project_id": r.project_id,
            "user_id": r.user_id,
            "granted_permissions": r.granted_permissions or [],
            "revoked_permissions": r.revoked_permissions or [],
            "updated_at": r.updated_at,
        }
        for r in rows
    ]


@router.post("/project-acl")
def upsert_project_acl(
    payload: ProjectACLOverridePayload,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["admin", "project_manager"])),
):
    ov = governance_service.set_project_acl_override(
        db,
        project_id=payload.project_id,
        user_id=payload.user_id,
        granted_permissions=payload.granted_permissions,
        revoked_permissions=payload.revoked_permissions,
        actor=current_user,
    )
    return {
        "id": ov.id,
        "project_id": ov.project_id,
        "user_id": ov.user_id,
        "granted_permissions": ov.granted_permissions,
        "revoked_permissions": ov.revoked_permissions,
    }


@router.get("/effective-permissions/{project_id}")
def my_effective_permissions(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return governance_service.resolve_user_project_permissions(db, current_user, project_id)


@router.get("/sessions")
def list_sessions(
    user_id: Optional[int] = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["admin"])),
):
    q = db.query(UserSession)
    if user_id:
        q = q.filter(UserSession.user_id == user_id)
    rows = q.order_by(UserSession.created_at.desc()).limit(50).all()
    return [
        {
            "id": s.id,
            "user_id": s.user_id,
            "session_uid": s.session_uid,
            "ip_address": s.ip_address,
            "is_revoked": s.is_revoked,
            "expires_at": s.expires_at,
            "created_at": s.created_at,
        }
        for s in rows
    ]


@router.post("/sessions/register", status_code=201)
def register_session(
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    s = governance_service.register_user_session(
        db,
        user_id=current_user.id,
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
    )
    return {"id": s.id, "session_uid": s.session_uid, "expires_at": s.expires_at}


@router.post("/sessions/{session_id}/revoke")
def revoke_session(
    session_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["admin"])),
):
    s = governance_service.revoke_user_session(db, session_id, current_user)
    return {"id": s.id, "session_uid": s.session_uid, "is_revoked": s.is_revoked}


@router.get("/security-events")
def list_security_events(
    severity: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["admin"])),
):
    q = db.query(SecurityEvent)
    if severity:
        q = q.filter(SecurityEvent.severity == severity)
    rows = q.order_by(SecurityEvent.created_at.desc()).limit(100).all()
    return [
        {
            "id": e.id,
            "user_id": e.user_id,
            "event_type": e.event_type,
            "severity": e.severity,
            "summary": e.summary,
            "metadata_json": e.metadata_json or {},
            "created_at": e.created_at,
        }
        for e in rows
    ]


@router.get("/audit-export")
def export_security_audit(
    format: str = Query(default="pdf", pattern="^(pdf|csv)$"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["admin"])),
):
    if format == "csv":
        data = governance_service.export_security_audit_csv(db)
        return Response(
            content=data,
            media_type="text/csv",
            headers={"Content-Disposition": "attachment; filename=testforge_security_audit.csv"},
        )
    data = governance_service.export_security_audit_pdf(db)
    return Response(
        content=data,
        media_type="application/pdf",
        headers={"Content-Disposition": "attachment; filename=testforge_security_audit.pdf"},
    )
