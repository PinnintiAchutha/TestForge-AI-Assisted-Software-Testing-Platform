"""Release Quality Gates, Bug SLA Analytics, Bulk Triage, and Team Workload routes."""

from typing import List, Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user, require_permission
from app.models.user import User
from app.services import quality_gate_service

router = APIRouter(prefix="/quality-gates", tags=["Quality Gates & Governance"])


class GateOverridePayload(BaseModel):
    min_pass_rate: Optional[float] = None
    min_line_coverage: Optional[float] = None
    max_open_blockers: Optional[int] = None
    max_open_critical: Optional[int] = None
    min_automation_pct: Optional[float] = None


class BulkTriagePayload(BaseModel):
    bug_ids: List[int] = Field(min_length=1)
    status: Optional[str] = None
    severity: Optional[str] = None
    priority: Optional[str] = None
    assignee_id: Optional[int] = None
    note: Optional[str] = None


@router.post("/evaluate/{project_id}")
def evaluate_gate(
    project_id: int,
    payload: Optional[GateOverridePayload] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    overrides = payload.model_dump(exclude_none=True) if payload else None
    return quality_gate_service.evaluate_project_quality_gate(db, project_id, overrides)


@router.get("/bug-sla/{project_id}")
def get_bug_sla(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return quality_gate_service.compute_bug_sla_metrics(db, project_id)


@router.post("/bugs/bulk-triage")
def bulk_triage(
    payload: BulkTriagePayload,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("bugs:write")),
):
    return quality_gate_service.bulk_update_bugs(
        db,
        bug_ids=payload.bug_ids,
        status=payload.status,
        severity=payload.severity,
        priority=payload.priority,
        assignee_id=payload.assignee_id,
        note=payload.note,
        actor=current_user,
    )


@router.get("/team-workload/{project_id}")
def team_workload(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return quality_gate_service.compute_team_workload(db, project_id)
