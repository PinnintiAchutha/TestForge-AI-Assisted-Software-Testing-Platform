"""Bug tracking routes: CRUD, lifecycle updates, comments, and secure file attachments."""

from pathlib import Path
from typing import List, Optional

from fastapi import APIRouter, Depends, File, HTTPException, Query, Response, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user, require_permission
from app.models.bug import BugAttachment, BugReport
from app.models.user import User
from app.schemas.platform import (
    BugAttachmentOut,
    BugCommentCreate,
    BugCommentOut,
    BugCreate,
    BugOut,
    BugUpdate,
)
from app.services import bug_export_service, bug_service

router = APIRouter(prefix="/bugs", tags=["Bug Tracking"])


def _serialize_bug(b: BugReport) -> dict:
    return {
        "id": b.id,
        "project_id": b.project_id,
        "test_result_id": b.test_result_id,
        "bug_key": b.bug_key,
        "title": b.title,
        "description": b.description,
        "steps_to_reproduce": b.steps_to_reproduce,
        "environment": b.environment,
        "status": b.status,
        "severity": b.severity,
        "priority": b.priority,
        "category": b.category,
        "root_cause_suggestion": b.root_cause_suggestion,
        "debugging_steps": b.debugging_steps or [],
        "is_flaky_suspected": b.is_flaky_suspected,
        "duplicate_of_id": b.duplicate_of_id,
        "reporter_id": b.reporter_id,
        "assignee_id": b.assignee_id,
        "resolved_at": b.resolved_at,
        "created_at": b.created_at,
        "updated_at": b.updated_at,
        "comments": [
            {
                "id": c.id,
                "bug_id": c.bug_id,
                "author_id": c.author_id,
                "author_name": c.author.full_name if c.author else "System",
                "content": c.content,
                "created_at": c.created_at,
            }
            for c in b.comments
        ],
        "status_history": b.status_history,
        "attachments": b.attachments,
    }


@router.get("", response_model=List[BugOut])
def list_bugs(
    project_id: Optional[int] = Query(default=None),
    status: Optional[str] = Query(default=None),
    severity: Optional[str] = Query(default=None),
    assignee_id: Optional[int] = Query(default=None),
    search: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = db.query(BugReport)
    if project_id:
        q = q.filter(BugReport.project_id == project_id)
    if status:
        q = q.filter(BugReport.status == status)
    if severity:
        q = q.filter(BugReport.severity == severity)
    if assignee_id:
        q = q.filter(BugReport.assignee_id == assignee_id)
    if search:
        like = f"%{search}%"
        q = q.filter((BugReport.title.ilike(like)) | (BugReport.bug_key.ilike(like)))
    bugs = q.order_by(BugReport.created_at.desc()).all()
    return [_serialize_bug(b) for b in bugs]


@router.get("/export/{project_id}")
def export_bugs(
    project_id: int,
    format: str = Query(default="csv", pattern="^(csv|json)$"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    bugs = db.query(BugReport).filter(BugReport.project_id == project_id).order_by(BugReport.created_at.desc()).all()
    if format == "json":
        return Response(
            content=bug_export_service.export_bugs_json(bugs),
            media_type="application/json",
            headers={"Content-Disposition": f"attachment; filename=project_{project_id}_bugs.json"},
        )
    return Response(
        content=bug_export_service.export_bugs_csv(bugs),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=project_{project_id}_bugs.csv"},
    )


@router.post("", response_model=BugOut, status_code=201)
def create_bug(
    payload: BugCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("bugs:write")),
):
    bug = bug_service.create_bug_report(db, payload, current_user)
    return _serialize_bug(bug)


@router.post("/from-result/{result_id}", response_model=BugOut, status_code=201)
def create_bug_from_result(
    result_id: int,
    assignee_id: Optional[int] = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("bugs:write")),
):
    bug = bug_service.create_bug_from_test_result(db, result_id, current_user, assignee_id=assignee_id)
    return _serialize_bug(bug)


@router.get("/{bug_id}", response_model=BugOut)
def get_bug(
    bug_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    bug = db.query(BugReport).filter(BugReport.id == bug_id).first()
    if not bug:
        raise HTTPException(status_code=404, detail="Bug report not found")
    return _serialize_bug(bug)


@router.patch("/{bug_id}", response_model=BugOut)
def update_bug(
    bug_id: int,
    payload: BugUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("bugs:write")),
):
    bug = bug_service.update_bug_report(db, bug_id, payload, current_user)
    return _serialize_bug(bug)


@router.delete("/{bug_id}")
def delete_bug(
    bug_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("bugs:write")),
):
    bug = db.query(BugReport).filter(BugReport.id == bug_id).first()
    if not bug:
        raise HTTPException(status_code=404, detail="Bug report not found")
    db.delete(bug)
    db.commit()
    return {"message": "Bug deleted"}


@router.post("/{bug_id}/comments", response_model=BugCommentOut, status_code=201)
def add_comment(
    bug_id: int,
    payload: BugCommentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("bugs:write")),
):
    c = bug_service.add_bug_comment(db, bug_id, payload.content, current_user)
    return {
        "id": c.id,
        "bug_id": c.bug_id,
        "author_id": c.author_id,
        "author_name": current_user.full_name,
        "content": c.content,
        "created_at": c.created_at,
    }


@router.post("/{bug_id}/attachments", response_model=BugAttachmentOut, status_code=201)
async def upload_attachment(
    bug_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("bugs:write")),
):
    return await bug_service.save_bug_attachment(db, bug_id, file, current_user)


@router.get("/attachments/{attachment_id}/download")
def download_attachment(
    attachment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    att = db.query(BugAttachment).filter(BugAttachment.id == attachment_id).first()
    if not att or not Path(att.stored_path).exists():
        raise HTTPException(status_code=404, detail="Attachment not found")
    return FileResponse(att.stored_path, filename=att.filename, media_type=att.content_type)
