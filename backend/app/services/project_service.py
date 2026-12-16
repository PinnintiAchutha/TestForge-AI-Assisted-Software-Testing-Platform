"""Project management, team assignment, activity timeline, and history services."""

from typing import Dict, List, Optional

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.bug import BugReport
from app.models.execution import TestRun
from app.models.project import Project, ProjectActivity, ProjectMember
from app.models.test_management import TestCase
from app.models.user import User
from app.schemas.project import ProjectCreate, ProjectMemberAdd, ProjectUpdate
from app.services.audit_service import (
    create_notification,
    record_audit_log,
    record_project_activity,
)


def enrich_project_dict(db: Session, project: Project) -> Dict:
    """Compute summary metrics for a project."""
    member_count = db.query(ProjectMember).filter(ProjectMember.project_id == project.id).count()
    tc_count = db.query(TestCase).filter(TestCase.project_id == project.id).count()
    open_bugs = (
        db.query(BugReport)
        .filter(BugReport.project_id == project.id, BugReport.status.in_(["open", "in_progress"]))
        .count()
    )
    runs = db.query(TestRun).filter(TestRun.project_id == project.id, TestRun.status == "completed").all()
    total_tests = sum(r.total_tests for r in runs)
    passed_tests = sum(r.passed_tests for r in runs)
    pass_rate = round((passed_tests / total_tests) * 100, 1) if total_tests > 0 else 0.0

    return {
        "id": project.id,
        "name": project.name,
        "key": project.key,
        "description": project.description,
        "status": project.status,
        "repository_path": project.repository_path,
        "base_url": project.base_url,
        "config": project.config or {},
        "owner_id": project.owner_id,
        "created_at": project.created_at,
        "updated_at": project.updated_at,
        "member_count": member_count,
        "test_case_count": tc_count,
        "open_bug_count": open_bugs,
        "pass_rate": pass_rate,
    }


def create_project(db: Session, data: ProjectCreate, actor: User) -> Project:
    """Create a project, assign owner as lead member, and log activity."""
    key_upper = data.key.upper()
    if db.query(Project).filter(Project.key == key_upper).first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=f"Project key '{key_upper}' already exists")

    project = Project(
        name=data.name,
        key=key_upper,
        description=data.description,
        status=data.status,
        repository_path=data.repository_path,
        base_url=data.base_url,
        config=data.config,
        owner_id=actor.id,
    )
    db.add(project)
    db.flush()

    db.add(ProjectMember(project_id=project.id, user_id=actor.id, project_role="lead"))
    record_project_activity(
        db,
        project_id=project.id,
        actor_id=actor.id,
        action="project.created",
        entity_type="project",
        entity_id=project.id,
        summary=f"{actor.full_name} created project {project.name} ({project.key})",
    )
    record_audit_log(
        db,
        user_id=actor.id,
        username=actor.username,
        action="project.create",
        resource_type="project",
        resource_id=str(project.id),
        details={"key": project.key, "name": project.name},
    )
    db.commit()
    db.refresh(project)
    return project


def get_project_or_404(db: Session, project_id: int) -> Project:
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


def update_project(db: Session, project_id: int, data: ProjectUpdate, actor: User) -> Project:
    project = get_project_or_404(db, project_id)
    changes = data.model_dump(exclude_none=True)
    for k, v in changes.items():
        setattr(project, k, v)

    record_project_activity(
        db,
        project_id=project.id,
        actor_id=actor.id,
        action="project.updated",
        entity_type="project",
        entity_id=project.id,
        summary=f"{actor.full_name} updated project settings",
        details=changes,
    )
    record_audit_log(
        db,
        user_id=actor.id,
        username=actor.username,
        action="project.update",
        resource_type="project",
        resource_id=str(project.id),
        details=changes,
    )
    db.commit()
    db.refresh(project)
    return project


def delete_project(db: Session, project_id: int, actor: User) -> None:
    project = get_project_or_404(db, project_id)
    record_audit_log(
        db,
        user_id=actor.id,
        username=actor.username,
        action="project.delete",
        resource_type="project",
        resource_id=str(project.id),
        details={"name": project.name, "key": project.key},
    )
    db.delete(project)
    db.commit()


def add_project_member(db: Session, project_id: int, data: ProjectMemberAdd, actor: User) -> ProjectMember:
    project = get_project_or_404(db, project_id)
    target_user = db.query(User).filter(User.id == data.user_id).first()
    if not target_user:
        raise HTTPException(status_code=404, detail="User not found")

    existing = (
        db.query(ProjectMember)
        .filter(ProjectMember.project_id == project_id, ProjectMember.user_id == data.user_id)
        .first()
    )
    if existing:
        existing.project_role = data.project_role
        member = existing
    else:
        member = ProjectMember(
            project_id=project_id,
            user_id=data.user_id,
            project_role=data.project_role,
        )
        db.add(member)

    record_project_activity(
        db,
        project_id=project.id,
        actor_id=actor.id,
        action="member.assigned",
        entity_type="user",
        entity_id=target_user.id,
        summary=f"{actor.full_name} assigned {target_user.full_name} as {data.project_role}",
    )
    create_notification(
        db,
        user_id=target_user.id,
        category="project_activity",
        title=f"Added to project {project.name}",
        message=f"You have been assigned to {project.name} ({project.key}) as {data.project_role}.",
        link=f"/projects/{project.id}",
    )
    db.commit()
    db.refresh(member)
    return member


def remove_project_member(db: Session, project_id: int, user_id: int, actor: User) -> None:
    project = get_project_or_404(db, project_id)
    member = (
        db.query(ProjectMember)
        .filter(ProjectMember.project_id == project_id, ProjectMember.user_id == user_id)
        .first()
    )
    if not member:
        raise HTTPException(status_code=404, detail="Project member not found")
    db.delete(member)
    record_project_activity(
        db,
        project_id=project.id,
        actor_id=actor.id,
        action="member.removed",
        entity_type="user",
        entity_id=user_id,
        summary=f"{actor.full_name} removed member #{user_id} from project",
    )
    db.commit()


def list_project_members(db: Session, project_id: int) -> List[Dict]:
    get_project_or_404(db, project_id)
    members = db.query(ProjectMember).filter(ProjectMember.project_id == project_id).all()
    results = []
    for m in members:
        u = m.user
        results.append(
            {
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
        )
    return results


def list_project_activities(db: Session, project_id: int, limit: int = 50) -> List[Dict]:
    get_project_or_404(db, project_id)
    rows = (
        db.query(ProjectActivity)
        .filter(ProjectActivity.project_id == project_id)
        .order_by(ProjectActivity.created_at.desc())
        .limit(limit)
        .all()
    )
    return [
        {
            "id": a.id,
            "project_id": a.project_id,
            "actor_id": a.actor_id,
            "actor_name": a.actor.full_name if a.actor else "System",
            "action": a.action,
            "entity_type": a.entity_type,
            "entity_id": a.entity_id,
            "summary": a.summary,
            "details": a.details or {},
            "created_at": a.created_at,
        }
        for a in rows
    ]
