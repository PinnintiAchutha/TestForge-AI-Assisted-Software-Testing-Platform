"""Release Quality Gates, Bug SLA & MTTR Analytics, Bulk Triage, and Team Workload Collaboration."""

from collections import defaultdict
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models.analytics import CoverageReport
from app.models.bug import BugReport, BugStatusHistory
from app.models.execution import TestRun
from app.models.project import Project, ProjectMember
from app.models.test_management import TestCase
from app.models.user import User
from app.services.audit_service import create_notification, record_audit_log

SLA_HOURS_BY_SEVERITY = {
    "blocker": 4.0,
    "critical": 24.0,
    "major": 72.0,
    "minor": 168.0,
    "trivial": 336.0,
}

DEFAULT_GATE_RULES = {
    "min_pass_rate": 85.0,
    "min_line_coverage": 75.0,
    "max_open_blockers": 0,
    "max_open_critical": 2,
    "min_automation_pct": 40.0,
}


def evaluate_project_quality_gate(
    db: Session,
    project_id: int,
    overrides: Optional[Dict[str, float]] = None,
) -> Dict[str, Any]:
    """Evaluate release readiness for a project against configurable quality gate thresholds."""
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    rules = {**DEFAULT_GATE_RULES}
    if isinstance(project.config, dict) and isinstance(project.config.get("quality_gate"), dict):
        rules.update(project.config["quality_gate"])
    if overrides:
        rules.update({k: v for k, v in overrides.items() if v is not None})

    runs = db.query(TestRun).filter(TestRun.project_id == project_id).all()
    total_tests = sum(r.total_tests for r in runs)
    passed_tests = sum(r.passed_tests for r in runs)
    pass_rate = round((passed_tests / total_tests) * 100, 1) if total_tests > 0 else 100.0

    latest_cov = (
        db.query(CoverageReport)
        .filter(CoverageReport.project_id == project_id)
        .order_by(CoverageReport.created_at.desc())
        .first()
    )
    line_cov = latest_cov.line_coverage if latest_cov else 0.0

    cases = db.query(TestCase).filter(TestCase.project_id == project_id).all()
    auto_pct = (
        round((sum(1 for c in cases if c.is_automated) / len(cases)) * 100, 1)
        if cases
        else 0.0
    )

    open_bugs = (
        db.query(BugReport)
        .filter(BugReport.project_id == project_id, BugReport.status.in_(["open", "in_progress"]))
        .all()
    )
    open_blockers = sum(1 for b in open_bugs if b.severity == "blocker")
    open_critical = sum(1 for b in open_bugs if b.severity == "critical")

    checks = [
        {
            "rule": "min_pass_rate",
            "label": "Test Execution Pass Rate (%)",
            "actual": pass_rate,
            "threshold": f">= {rules['min_pass_rate']}%",
            "passed": pass_rate >= rules["min_pass_rate"],
        },
        {
            "rule": "min_line_coverage",
            "label": "Line Code Coverage (%)",
            "actual": line_cov,
            "threshold": f">= {rules['min_line_coverage']}%",
            "passed": line_cov >= rules["min_line_coverage"],
        },
        {
            "rule": "max_open_blockers",
            "label": "Open Blocker Defects",
            "actual": open_blockers,
            "threshold": f"<= {int(rules['max_open_blockers'])}",
            "passed": open_blockers <= rules["max_open_blockers"],
        },
        {
            "rule": "max_open_critical",
            "label": "Open Critical Defects",
            "actual": open_critical,
            "threshold": f"<= {int(rules['max_open_critical'])}",
            "passed": open_critical <= rules["max_open_critical"],
        },
        {
            "rule": "min_automation_pct",
            "label": "Test Automation Ratio (%)",
            "actual": auto_pct,
            "threshold": f">= {rules['min_automation_pct']}%",
            "passed": auto_pct >= rules["min_automation_pct"],
        },
    ]

    passed_count = sum(1 for c in checks if c["passed"])
    if passed_count == len(checks):
        verdict = "PASSED"
    elif open_blockers > rules["max_open_blockers"] or pass_rate < rules["min_pass_rate"] - 15:
        verdict = "FAILED"
    else:
        verdict = "WARN"

    return {
        "project_id": project.id,
        "project_key": project.key,
        "project_name": project.name,
        "verdict": verdict,
        "passed_rules": passed_count,
        "total_rules": len(checks),
        "checks": checks,
        "evaluated_at": datetime.now(timezone.utc).isoformat(),
    }


def compute_bug_sla_metrics(db: Session, project_id: int) -> Dict[str, Any]:
    """Compute SLA compliance, MTTR, and aging buckets for project defects."""
    bugs = db.query(BugReport).filter(BugReport.project_id == project_id).all()
    now = datetime.now(timezone.utc)

    resolution_hours: List[float] = []
    breached_bugs: List[Dict[str, Any]] = []
    at_risk_bugs: List[Dict[str, Any]] = []
    aging_buckets = {"<24h": 0, "1-3d": 0, "3-7d": 0, ">7d": 0}

    for b in bugs:
        created = b.created_at
        if created.tzinfo is None:
            created = created.replace(tzinfo=timezone.utc)

        if b.resolved_at is not None:
            resolved = b.resolved_at
            if resolved.tzinfo is None:
                resolved = resolved.replace(tzinfo=timezone.utc)
            resolution_hours.append(max(0.0, (resolved - created).total_seconds() / 3600.0))

        if b.status in {"open", "in_progress"}:
            age_hours = max(0.0, (now - created).total_seconds() / 3600.0)
            if age_hours < 24:
                aging_buckets["<24h"] += 1
            elif age_hours < 72:
                aging_buckets["1-3d"] += 1
            elif age_hours < 168:
                aging_buckets["3-7d"] += 1
            else:
                aging_buckets[">7d"] += 1

            sla_limit = SLA_HOURS_BY_SEVERITY.get(b.severity, 72.0)
            ratio = age_hours / sla_limit
            entry = {
                "id": b.id,
                "bug_key": b.bug_key,
                "title": b.title,
                "severity": b.severity,
                "status": b.status,
                "age_hours": round(age_hours, 1),
                "sla_hours": sla_limit,
                "sla_utilization_pct": round(ratio * 100, 1),
            }
            if ratio >= 1.0:
                breached_bugs.append(entry)
            elif ratio >= 0.75:
                at_risk_bugs.append(entry)

    mttr_hours = round(sum(resolution_hours) / len(resolution_hours), 2) if resolution_hours else 0.0
    return {
        "project_id": project_id,
        "total_bugs": len(bugs),
        "open_bugs": sum(aging_buckets.values()),
        "resolved_bugs": len(resolution_hours),
        "mttr_hours": mttr_hours,
        "sla_breached_count": len(breached_bugs),
        "sla_at_risk_count": len(at_risk_bugs),
        "breached_bugs": breached_bugs,
        "at_risk_bugs": at_risk_bugs,
        "aging_buckets": aging_buckets,
    }


def bulk_update_bugs(
    db: Session,
    *,
    bug_ids: List[int],
    status: Optional[str],
    severity: Optional[str],
    priority: Optional[str],
    assignee_id: Optional[int],
    note: Optional[str],
    actor: User,
) -> Dict[str, Any]:
    """Bulk triage multiple bug reports with audit history and assignee notifications."""
    bugs = db.query(BugReport).filter(BugReport.id.in_(bug_ids)).all()
    if not bugs:
        raise HTTPException(status_code=404, detail="No matching bug reports found")

    updated_keys: List[str] = []
    for b in bugs:
        old_status = b.status
        if status is not None and status != old_status:
            b.status = status
            if status in {"resolved", "closed"}:
                b.resolved_at = datetime.now(timezone.utc)
            db.add(
                BugStatusHistory(
                    bug_id=b.id,
                    old_status=old_status,
                    new_status=status,
                    changed_by=actor.id,
                    note=note or f"Bulk triage to {status}",
                )
            )
        if severity is not None:
            b.severity = severity
        if priority is not None:
            b.priority = priority
        if assignee_id is not None and assignee_id != b.assignee_id:
            b.assignee_id = assignee_id
            create_notification(
                db,
                user_id=assignee_id,
                category="bug_assigned",
                title=f"Bulk Assigned: {b.bug_key}",
                message=f"{actor.full_name} assigned you to {b.title}.",
                link=f"/bugs?bugId={b.id}",
            )
        updated_keys.append(b.bug_key)

    record_audit_log(
        db,
        user_id=actor.id,
        username=actor.username,
        action="bug.bulk_triage",
        resource_type="bug_report",
        resource_id=",".join(str(x) for x in bug_ids),
        details={"updated_keys": updated_keys, "status": status, "assignee_id": assignee_id},
    )
    db.commit()
    return {"updated_count": len(updated_keys), "updated_keys": updated_keys}


def compute_team_workload(db: Session, project_id: int) -> List[Dict[str, Any]]:
    """Aggregate per-member workload across bugs, test cases, and test runs."""
    members = db.query(ProjectMember).filter(ProjectMember.project_id == project_id).all()
    bugs = db.query(BugReport).filter(BugReport.project_id == project_id).all()
    cases = db.query(TestCase).filter(TestCase.project_id == project_id).all()
    runs = db.query(TestRun).filter(TestRun.project_id == project_id).all()

    open_bug_map: Dict[int, int] = defaultdict(int)
    resolved_bug_map: Dict[int, int] = defaultdict(int)
    for b in bugs:
        if b.assignee_id:
            if b.status in {"open", "in_progress"}:
                open_bug_map[b.assignee_id] += 1
            else:
                resolved_bug_map[b.assignee_id] += 1

    authored_map: Dict[int, int] = defaultdict(int)
    for c in cases:
        if c.created_by:
            authored_map[c.created_by] += 1

    runs_map: Dict[int, int] = defaultdict(int)
    for r in runs:
        if r.triggered_by:
            runs_map[r.triggered_by] += 1

    workload = []
    for m in members:
        u = m.user
        if not u:
            continue
        workload.append(
            {
                "user_id": u.id,
                "full_name": u.full_name,
                "username": u.username,
                "project_role": m.project_role,
                "open_assigned_bugs": open_bug_map[u.id],
                "resolved_bugs": resolved_bug_map[u.id],
                "authored_test_cases": authored_map[u.id],
                "triggered_test_runs": runs_map[u.id],
            }
        )
    return workload
