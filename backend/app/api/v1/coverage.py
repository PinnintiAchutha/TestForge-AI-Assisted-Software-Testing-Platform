"""Test Coverage Analyzer routes using coverage.py."""

from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user, require_permission
from app.models.analytics import CoverageReport
from app.models.user import User
from app.schemas.platform import CoverageAnalyzeRequest, CoverageReportOut
from app.services import coverage_diff_service, coverage_service

router = APIRouter(prefix="/coverage", tags=["Test Coverage Analyzer"])


@router.post("/analyze", response_model=CoverageReportOut, status_code=201)
def analyze_coverage(
    payload: CoverageAnalyzeRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("coverage:analyze")),
):
    return coverage_service.run_coverage_analysis(
        db,
        project_id=payload.project_id,
        target_path=payload.target_path,
        test_path=payload.test_path,
        actor=current_user,
    )


@router.get("/project/{project_id}", response_model=List[CoverageReportOut])
def get_project_coverage(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return (
        db.query(CoverageReport)
        .filter(CoverageReport.project_id == project_id)
        .order_by(CoverageReport.created_at.desc())
        .limit(20)
        .all()
    )


@router.get("/diff/{project_id}")
def get_coverage_diff(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    reports = (
        db.query(CoverageReport)
        .filter(CoverageReport.project_id == project_id)
        .order_by(CoverageReport.created_at.desc())
        .limit(2)
        .all()
    )
    if len(reports) < 2:
        return {"project_id": project_id, "message": "At least 2 coverage reports required for diff", "has_regression": False}
    return {"project_id": project_id, **coverage_diff_service.compute_coverage_diff(reports[0], reports[1])}
