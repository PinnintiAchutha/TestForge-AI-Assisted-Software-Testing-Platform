"""Dashboard metrics and downloadable PDF/CSV/Excel/JSON report routes."""

from pathlib import Path
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user, require_permission
from app.models.analytics import Report
from app.models.project import Project
from app.models.user import User
from app.schemas.platform import ReportGenerateRequest, ReportOut
from app.services import markdown_report_service, reporting_service

router = APIRouter(tags=["Dashboard & Reports"])


@router.get("/dashboard")
def get_dashboard(
    project_id: Optional[int] = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return reporting_service.compute_dashboard_metrics(db, project_id=project_id)


@router.get("/reports/markdown-summary")
def get_markdown_summary(
    project_id: Optional[int] = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    metrics = reporting_service.compute_dashboard_metrics(db, project_id=project_id)
    label = "All Projects"
    if project_id:
        proj = db.query(Project).filter(Project.id == project_id).first()
        if proj:
            label = f"{proj.key} — {proj.name}"
    md = markdown_report_service.render_release_markdown_summary(label, metrics)
    return Response(content=md, media_type="text/markdown")


@router.get("/reports", response_model=List[ReportOut])
def list_reports(
    project_id: Optional[int] = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = db.query(Report)
    if project_id:
        q = q.filter(Report.project_id == project_id)
    return q.order_by(Report.created_at.desc()).limit(50).all()


@router.post("/reports/generate", response_model=ReportOut, status_code=201)
def generate_report(
    payload: ReportGenerateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("reports:generate")),
):
    return reporting_service.generate_and_export_report(
        db,
        title=payload.title,
        report_type=payload.report_type,
        report_format=payload.report_format,
        project_id=payload.project_id,
        actor=current_user,
    )


@router.get("/reports/{report_id}/download")
def download_report(
    report_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    report = db.query(Report).filter(Report.id == report_id).first()
    if not report or not report.file_path or not Path(report.file_path).exists():
        raise HTTPException(status_code=404, detail="Report file not found")

    ext_media = {
        "pdf": "application/pdf",
        "csv": "text/csv",
        "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        "json": "application/json",
    }
    media = ext_media.get(report.report_format, "application/octet-stream")
    filename = Path(report.file_path).name
    return FileResponse(report.file_path, filename=filename, media_type=media)
