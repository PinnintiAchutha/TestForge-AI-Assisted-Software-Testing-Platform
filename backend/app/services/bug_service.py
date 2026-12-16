"""Bug tracking lifecycle, secure attachment uploads, comments, and AI enrichment."""

import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from fastapi import HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.ai.bug_analyzer import classify_failure, detect_duplicate_bugs
from app.core.config import get_settings
from app.models.bug import BugAttachment, BugComment, BugReport, BugStatusHistory
from app.models.execution import TestResult
from app.models.project import Project
from app.models.user import User
from app.schemas.platform import BugCreate, BugUpdate
from app.services.audit_service import (
    create_notification,
    record_audit_log,
    record_project_activity,
)

settings = get_settings()

ALLOWED_ATTACHMENT_EXTS = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".txt", ".log", ".json", ".xml", ".csv", ".pdf"}


def _next_bug_key(db: Session, project: Project) -> str:
    count = db.query(BugReport).count()
    candidate = f"{project.key}-BUG-{count + 1:04d}"
    while db.query(BugReport).filter(BugReport.bug_key == candidate).first():
        count += 1
        candidate = f"{project.key}-BUG-{count + 1:04d}"
    return candidate


def create_bug_report(db: Session, data: BugCreate, actor: User) -> BugReport:
    project = db.query(Project).filter(Project.id == data.project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    existing = db.query(BugReport).filter(BugReport.project_id == data.project_id).all()
    existing_dicts = [
        {"id": b.id, "bug_key": b.bug_key, "title": b.title, "description": b.description, "status": b.status}
        for b in existing
    ]
    dups = detect_duplicate_bugs(data.title, data.description, existing_dicts, threshold=0.72)
    ai_info = classify_failure(data.title, data.description)

    bug = BugReport(
        project_id=data.project_id,
        test_result_id=data.test_result_id,
        bug_key=_next_bug_key(db, project),
        title=data.title,
        description=data.description,
        steps_to_reproduce=data.steps_to_reproduce,
        environment=data.environment or "local",
        status="open",
        severity=data.severity or ai_info["severity"],
        priority=data.priority,
        category=data.category or ai_info["category"],
        root_cause_suggestion=ai_info["root_cause_suggestion"],
        debugging_steps=ai_info["debugging_steps"],
        duplicate_of_id=dups[0]["bug_id"] if dups else None,
        reporter_id=actor.id,
        assignee_id=data.assignee_id,
    )
    db.add(bug)
    db.flush()

    db.add(
        BugStatusHistory(
            bug_id=bug.id,
            old_status=None,
            new_status="open",
            changed_by=actor.id,
            note="Bug report created",
        )
    )
    record_project_activity(
        db,
        project_id=project.id,
        actor_id=actor.id,
        action="bug.created",
        entity_type="bug_report",
        entity_id=bug.id,
        summary=f"{actor.full_name} reported {bug.bug_key}: {bug.title}",
    )

    if data.assignee_id:
        create_notification(
            db,
            user_id=data.assignee_id,
            category="bug_assigned",
            title=f"Bug Assigned: {bug.bug_key}",
            message=f"{actor.full_name} assigned you to {bug.title} ({bug.severity}).",
            link=f"/bugs?bugId={bug.id}",
        )

    db.commit()
    db.refresh(bug)
    return bug


def create_bug_from_test_result(db: Session, test_result_id: int, actor: User, assignee_id: Optional[int] = None) -> BugReport:
    result = db.query(TestResult).filter(TestResult.id == test_result_id).first()
    if not result:
        raise HTTPException(status_code=404, detail="TestResult not found")

    run = result.test_run
    ai_info = classify_failure(result.error_message or result.test_name, result.stack_trace)
    data = BugCreate(
        project_id=run.project_id,
        test_result_id=result.id,
        title=f"Test failure in {result.test_name}",
        description=(
            f"Automated test '{result.test_name}' failed during run '{run.name}'.\n\n"
            f"Error: {result.error_message or 'N/A'}\n\n"
            f"Stack Trace:\n{(result.stack_trace or '')[:2000]}"
        ),
        steps_to_reproduce=f"Execute test run #{run.id} ({run.framework}) and inspect {result.test_name}.",
        environment=run.framework,
        severity=ai_info["severity"],
        priority="high" if ai_info["severity"] in {"blocker", "critical"} else "medium",
        category=ai_info["category"],
        assignee_id=assignee_id,
    )
    return create_bug_report(db, data, actor)


def update_bug_report(db: Session, bug_id: int, data: BugUpdate, actor: User) -> BugReport:
    bug = db.query(BugReport).filter(BugReport.id == bug_id).first()
    if not bug:
        raise HTTPException(status_code=404, detail="Bug report not found")

    old_status = bug.status
    old_assignee = bug.assignee_id

    for field in ["title", "description", "steps_to_reproduce", "environment", "severity", "priority", "category", "assignee_id"]:
        val = getattr(data, field)
        if val is not None:
            setattr(bug, field, val)

    if data.status is not None and data.status != old_status:
        bug.status = data.status
        if data.status in {"resolved", "closed"}:
            bug.resolved_at = datetime.now(timezone.utc)
        db.add(
            BugStatusHistory(
                bug_id=bug.id,
                old_status=old_status,
                new_status=data.status,
                changed_by=actor.id,
                note=data.status_note or f"Status changed from {old_status} to {data.status}",
            )
        )

    if data.assignee_id is not None and data.assignee_id != old_assignee:
        create_notification(
            db,
            user_id=data.assignee_id,
            category="bug_assigned",
            title=f"Bug Assigned: {bug.bug_key}",
            message=f"{actor.full_name} assigned you to {bug.title}.",
            link=f"/bugs?bugId={bug.id}",
        )

    record_audit_log(
        db,
        user_id=actor.id,
        username=actor.username,
        action="bug.update",
        resource_type="bug_report",
        resource_id=str(bug.id),
        details=data.model_dump(exclude_none=True),
    )
    db.commit()
    db.refresh(bug)
    return bug


def add_bug_comment(db: Session, bug_id: int, content: str, actor: User) -> BugComment:
    bug = db.query(BugReport).filter(BugReport.id == bug_id).first()
    if not bug:
        raise HTTPException(status_code=404, detail="Bug report not found")
    comment = BugComment(bug_id=bug.id, author_id=actor.id, content=content)
    db.add(comment)
    db.commit()
    db.refresh(comment)
    return comment


async def save_bug_attachment(db: Session, bug_id: int, file: UploadFile, actor: User) -> BugAttachment:
    bug = db.query(BugReport).filter(BugReport.id == bug_id).first()
    if not bug:
        raise HTTPException(status_code=404, detail="Bug report not found")

    original_name = Path(file.filename or "attachment.txt").name
    ext = Path(original_name).suffix.lower()
    if ext not in ALLOWED_ATTACHMENT_EXTS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file extension '{ext}'. Allowed: {', '.join(sorted(ALLOWED_ATTACHMENT_EXTS))}",
        )

    content = await file.read()
    max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    if len(content) > max_bytes:
        raise HTTPException(status_code=400, detail=f"File exceeds {settings.MAX_UPLOAD_SIZE_MB} MB limit")

    upload_root = Path(settings.UPLOAD_DIR) / f"bug_{bug.id}"
    upload_root.mkdir(parents=True, exist_ok=True)
    stored_name = f"{uuid.uuid4().hex}_{original_name}"
    target_path = (upload_root / stored_name).resolve()
    if upload_root.resolve() not in target_path.parents:
        raise HTTPException(status_code=400, detail="Invalid file path")

    target_path.write_bytes(content)

    attachment = BugAttachment(
        bug_id=bug.id,
        filename=original_name,
        stored_path=str(target_path),
        content_type=file.content_type or "application/octet-stream",
        file_size=len(content),
        uploaded_by=actor.id,
    )
    db.add(attachment)
    db.commit()
    db.refresh(attachment)
    return attachment
