"""Automated Testing Engine routes: scripts, validation, runs, logs, and scheduled jobs."""

from datetime import datetime, timedelta, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user, require_permission
from app.models.execution import ScheduledJob, TestRun, TestScript
from app.models.user import User
from app.schemas.platform import (
    ScheduledJobCreate,
    ScheduledJobOut,
    TestRunCreate,
    TestRunOut,
    TestScriptCreate,
    TestScriptOut,
    TestScriptUpdate,
)
from app.services import execution_engine, junit_export_service

router = APIRouter(prefix="/execution", tags=["Automated Testing Engine"])


@router.get("/scripts", response_model=List[TestScriptOut])
def list_scripts(
    project_id: Optional[int] = Query(default=None),
    framework: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = db.query(TestScript)
    if project_id:
        q = q.filter(TestScript.project_id == project_id)
    if framework:
        q = q.filter(TestScript.framework == framework)
    return q.order_by(TestScript.created_at.desc()).all()


@router.post("/scripts", response_model=TestScriptOut, status_code=201)
def create_script(
    payload: TestScriptCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("execution:run")),
):
    is_valid, note = execution_engine.validate_script_safety(payload.script_content, payload.framework)
    script = TestScript(
        project_id=payload.project_id,
        test_case_id=payload.test_case_id,
        name=payload.name,
        framework=payload.framework,
        file_path=payload.file_path,
        script_content=payload.script_content,
        timeout_seconds=payload.timeout_seconds,
        is_validated=is_valid,
        validation_notes=note,
        created_by=current_user.id,
    )
    db.add(script)
    db.commit()
    db.refresh(script)
    return script


@router.patch("/scripts/{script_id}", response_model=TestScriptOut)
def update_script(
    script_id: int,
    payload: TestScriptUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("execution:run")),
):
    script = db.query(TestScript).filter(TestScript.id == script_id).first()
    if not script:
        raise HTTPException(status_code=404, detail="Test script not found")
    for k, v in payload.model_dump(exclude_none=True).items():
        setattr(script, k, v)
    is_valid, note = execution_engine.validate_script_safety(script.script_content, script.framework)
    script.is_validated = is_valid
    script.validation_notes = note
    db.commit()
    db.refresh(script)
    return script


@router.post("/scripts/{script_id}/validate")
def validate_script(
    script_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    script = db.query(TestScript).filter(TestScript.id == script_id).first()
    if not script:
        raise HTTPException(status_code=404, detail="Test script not found")
    is_valid, note = execution_engine.validate_script_safety(script.script_content, script.framework)
    script.is_validated = is_valid
    script.validation_notes = note
    db.commit()
    return {"script_id": script.id, "is_validated": is_valid, "validation_notes": note}


@router.delete("/scripts/{script_id}")
def delete_script(
    script_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("execution:run")),
):
    script = db.query(TestScript).filter(TestScript.id == script_id).first()
    if not script:
        raise HTTPException(status_code=404, detail="Test script not found")
    db.delete(script)
    db.commit()
    return {"message": "Script deleted"}


@router.get("/runs", response_model=List[TestRunOut])
def list_runs(
    project_id: Optional[int] = Query(default=None),
    status: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = db.query(TestRun)
    if project_id:
        q = q.filter(TestRun.project_id == project_id)
    if status:
        q = q.filter(TestRun.status == status)
    return q.order_by(TestRun.created_at.desc()).limit(50).all()


@router.post("/runs", response_model=TestRunOut, status_code=201)
def start_test_run(
    payload: TestRunCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("execution:run")),
):
    run = TestRun(
        project_id=payload.project_id,
        test_suite_id=payload.test_suite_id,
        name=payload.name,
        trigger_type="manual",
        framework=payload.framework,
        status="queued",
        parallel_workers=payload.parallel_workers,
        timeout_seconds=payload.timeout_seconds,
        triggered_by=current_user.id,
    )
    db.add(run)
    db.commit()
    db.refresh(run)

    if payload.run_in_background:
        execution_engine.enqueue_background_test_run(db, run.id, payload.script_ids, payload.target_path)
        db.refresh(run)
        return run

    return execution_engine.execute_test_run_sync(db, run.id, payload.script_ids, payload.target_path)


@router.get("/runs/{run_id}", response_model=TestRunOut)
def get_run(
    run_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    run = db.query(TestRun).filter(TestRun.id == run_id).first()
    if not run:
        raise HTTPException(status_code=404, detail="Test run not found")
    return run


@router.get("/runs/{run_id}/junit")
def export_run_junit(
    run_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    run = db.query(TestRun).filter(TestRun.id == run_id).first()
    if not run:
        raise HTTPException(status_code=404, detail="Test run not found")
    xml_body = junit_export_service.export_run_to_junit_xml(run)
    return Response(
        content=xml_body,
        media_type="application/xml",
        headers={"Content-Disposition": f"attachment; filename=test_run_{run_id}_junit.xml"},
    )


@router.get("/scheduled-jobs", response_model=List[ScheduledJobOut])
def list_scheduled_jobs(
    project_id: Optional[int] = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = db.query(ScheduledJob)
    if project_id:
        q = q.filter(ScheduledJob.project_id == project_id)
    return q.order_by(ScheduledJob.created_at.desc()).all()


@router.post("/scheduled-jobs", response_model=ScheduledJobOut, status_code=201)
def create_scheduled_job(
    payload: ScheduledJobCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("execution:run")),
):
    job = ScheduledJob(
        project_id=payload.project_id,
        name=payload.name,
        framework=payload.framework,
        target_path=payload.target_path,
        script_ids=payload.script_ids,
        interval_minutes=payload.interval_minutes,
        is_active=payload.is_active,
        next_run_at=datetime.now(timezone.utc) + timedelta(minutes=payload.interval_minutes),
        created_by=current_user.id,
    )
    db.add(job)
    db.commit()
    db.refresh(job)
    return job


@router.post("/scheduled-jobs/{job_id}/trigger", response_model=TestRunOut)
def trigger_job(
    job_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("execution:run")),
):
    job = db.query(ScheduledJob).filter(ScheduledJob.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Scheduled job not found")
    return execution_engine.trigger_scheduled_job(db, job, current_user)
