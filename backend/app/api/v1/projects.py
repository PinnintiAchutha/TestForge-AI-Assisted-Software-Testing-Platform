"""Project management, team member assignment, activity timeline, and testing history routes."""

from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user, require_permission
from app.models.execution import TestRun
from app.models.project import Project
from app.models.user import User
from app.schemas.platform import TestRunOut
from app.schemas.project import (
    ProjectActivityOut,
    ProjectCreate,
    ProjectMemberAdd,
    ProjectMemberOut,
    ProjectOut,
    ProjectUpdate,
)
from app.services import project_service, traceability_service

router = APIRouter(prefix="/projects", tags=["Projects"])


@router.get("", response_model=List[ProjectOut])
def list_projects(
    status: Optional[str] = Query(default=None),
    search: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = db.query(Project)
    if status:
        q = q.filter(Project.status == status)
    if search:
        like = f"%{search}%"
        q = q.filter((Project.name.ilike(like)) | (Project.key.ilike(like)))
    projects = q.order_by(Project.updated_at.desc()).all()
    return [project_service.enrich_project_dict(db, p) for p in projects]


@router.post("", response_model=ProjectOut, status_code=201)
def create_project(
    payload: ProjectCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("projects:write")),
):
    project = project_service.create_project(db, payload, current_user)
    return project_service.enrich_project_dict(db, project)


@router.get("/{project_id}", response_model=ProjectOut)
def get_project(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project = project_service.get_project_or_404(db, project_id)
    return project_service.enrich_project_dict(db, project)


@router.patch("/{project_id}", response_model=ProjectOut)
def update_project(
    project_id: int,
    payload: ProjectUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("projects:write")),
):
    project = project_service.update_project(db, project_id, payload, current_user)
    return project_service.enrich_project_dict(db, project)


@router.delete("/{project_id}")
def delete_project(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("projects:write")),
):
    project_service.delete_project(db, project_id, current_user)
    return {"message": "Project deleted"}


@router.get("/{project_id}/members", response_model=List[ProjectMemberOut])
def get_members(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return project_service.list_project_members(db, project_id)


@router.post("/{project_id}/members", response_model=ProjectMemberOut, status_code=201)
def add_member(
    project_id: int,
    payload: ProjectMemberAdd,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("projects:write")),
):
    m = project_service.add_project_member(db, project_id, payload, current_user)
    u = m.user
    return {
        "id": m.id,
        "project_id": m.project_id,
        "user_id": m.user_id,
        "project_role": m.project_role,
        "assigned_at": m.assigned_at,
        "username": u.username if u else None,
        "full_name": u.full_name if u else None,
        "email": u.email if u else None,
        "role_name": u.role.name if u and u.role else None,
    }


@router.delete("/{project_id}/members/{user_id}")
def remove_member(
    project_id: int,
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("projects:write")),
):
    project_service.remove_project_member(db, project_id, user_id, current_user)
    return {"message": "Member removed"}


@router.get("/{project_id}/activities", response_model=List[ProjectActivityOut])
def get_activities(
    project_id: int,
    limit: int = Query(default=50, le=200),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return project_service.list_project_activities(db, project_id, limit=limit)


@router.get("/{project_id}/history", response_model=List[TestRunOut])
def get_testing_history(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project_service.get_project_or_404(db, project_id)
    return (
        db.query(TestRun)
        .filter(TestRun.project_id == project_id)
        .order_by(TestRun.created_at.desc())
        .limit(50)
        .all()
    )


@router.get("/{project_id}/traceability")
def get_project_traceability(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project_service.get_project_or_404(db, project_id)
    return traceability_service.compute_traceability_matrix(db, project_id)
