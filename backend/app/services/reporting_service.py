"""Enterprise Dashboard Analytics and Downloadable PDF/CSV/Excel Reporting Service."""

import csv
import json
import uuid
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from openpyxl import Workbook
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.analytics import CoverageReport, Report
from app.models.bug import BugReport
from app.models.execution import TestResult, TestRun
from app.models.project import Project
from app.models.test_management import TestCase
from app.models.user import User

settings = get_settings()


def compute_dashboard_metrics(db: Session, project_id: Optional[int] = None) -> Dict[str, Any]:
    """Aggregate real-time platform KPIs and chart series."""
    proj_q = db.query(Project)
    tc_q = db.query(TestCase)
    run_q = db.query(TestRun)
    bug_q = db.query(BugReport)
    cov_q = db.query(CoverageReport)

    if project_id is not None:
        proj_q = proj_q.filter(Project.id == project_id)
        tc_q = tc_q.filter(TestCase.project_id == project_id)
        run_q = run_q.filter(TestRun.project_id == project_id)
        bug_q = bug_q.filter(BugReport.project_id == project_id)
        cov_q = cov_q.filter(CoverageReport.project_id == project_id)

    total_projects = proj_q.count()
    cases = tc_q.all()
    total_test_cases = len(cases)
    automated_cases = sum(1 for c in cases if c.is_automated)
    automation_pct = round((automated_cases / total_test_cases) * 100, 1) if total_test_cases else 0.0

    runs = run_q.order_by(TestRun.created_at.desc()).all()
    total_executions = len(runs)
    passed_tests = sum(r.passed_tests for r in runs)
    failed_tests = sum(r.failed_tests for r in runs)
    skipped_tests = sum(r.skipped_tests for r in runs)
    total_cases_run = passed_tests + failed_tests + skipped_tests
    success_pct = round((passed_tests / total_cases_run) * 100, 1) if total_cases_run else 0.0

    bugs = bug_q.all()
    open_bugs = sum(1 for b in bugs if b.status in {"open", "in_progress"})
    bug_severity_dist = dict(Counter(b.severity for b in bugs))
    bug_status_dist = dict(Counter(b.status for b in bugs))

    latest_covs = cov_q.order_by(CoverageReport.created_at.desc()).limit(10).all()
    avg_cov = (
        round(sum(c.line_coverage for c in latest_covs) / len(latest_covs), 1)
        if latest_covs
        else 0.0
    )

    recent_executions = [
        {
            "id": r.id,
            "project_id": r.project_id,
            "name": r.name,
            "framework": r.framework,
            "status": r.status,
            "total_tests": r.total_tests,
            "passed_tests": r.passed_tests,
            "failed_tests": r.failed_tests,
            "skipped_tests": r.skipped_tests,
            "duration_seconds": r.duration_seconds,
            "created_at": r.created_at.isoformat() if r.created_at else None,
        }
        for r in runs[:10]
    ]

    execution_trend = [
        {
            "name": r.name[:18],
            "passed": r.passed_tests,
            "failed": r.failed_tests,
            "skipped": r.skipped_tests,
            "pass_rate": round((r.passed_tests / r.total_tests) * 100, 1) if r.total_tests else 0.0,
        }
        for r in reversed(runs[:12])
    ]

    test_type_dist = dict(Counter(c.test_type for c in cases))

    return {
        "kpis": {
            "total_projects": total_projects,
            "total_test_cases": total_test_cases,
            "total_executions": total_executions,
            "passed_tests": passed_tests,
            "failed_tests": failed_tests,
            "skipped_tests": skipped_tests,
            "test_success_percentage": success_pct,
            "automation_percentage": automation_pct,
            "test_coverage_percentage": avg_cov,
            "open_bugs": open_bugs,
            "total_bugs": len(bugs),
        },
        "recent_executions": recent_executions,
        "execution_trend": execution_trend,
        "bug_severity_distribution": [
            {"name": k, "value": v} for k, v in bug_severity_dist.items()
        ],
        "bug_status_distribution": [
            {"name": k, "value": v} for k, v in bug_status_dist.items()
        ],
        "test_type_distribution": [
            {"name": k, "value": v} for k, v in test_type_dist.items()
        ],
        "coverage_trend": [
            {
                "label": c.created_at.strftime("%m-%d %H:%M") if c.created_at else f"#{c.id}",
                "line_coverage": c.line_coverage,
                "branch_coverage": c.branch_coverage,
            }
            for c in reversed(latest_covs)
        ],
    }


def _build_report_payload(db: Session, report_type: str, project_id: Optional[int]) -> Dict[str, Any]:
    metrics = compute_dashboard_metrics(db, project_id=project_id)
    now = datetime.now(timezone.utc)

    if report_type in {"weekly", "monthly"}:
        days = 7 if report_type == "weekly" else 30
        since = now - timedelta(days=days)
        run_q = db.query(TestRun).filter(TestRun.created_at >= since)
        bug_q = db.query(BugReport).filter(BugReport.created_at >= since)
        if project_id:
            run_q = run_q.filter(TestRun.project_id == project_id)
            bug_q = bug_q.filter(BugReport.project_id == project_id)
        period_runs = run_q.all()
        period_bugs = bug_q.all()
        metrics["period_summary"] = {
            "window_days": days,
            "runs_in_period": len(period_runs),
            "bugs_reported_in_period": len(period_bugs),
            "bugs_resolved_in_period": sum(1 for b in period_bugs if b.status in {"resolved", "closed"}),
        }

    kpis = metrics["kpis"]
    # Quality Scorecard 0-100
    quality_score = round(
        (kpis["test_success_percentage"] * 0.40)
        + (kpis["test_coverage_percentage"] * 0.30)
        + (kpis["automation_percentage"] * 0.20)
        + (max(0.0, 100.0 - kpis["open_bugs"] * 5.0) * 0.10),
        1,
    )
    metrics["quality_scorecard"] = {
        "overall_quality_score": quality_score,
        "grade": "A" if quality_score >= 85 else ("B" if quality_score >= 70 else ("C" if quality_score >= 55 else "D")),
        "generated_at": now.isoformat(),
    }
    return metrics


def generate_and_export_report(
    db: Session,
    *,
    title: str,
    report_type: str,
    report_format: str,
    project_id: Optional[int],
    actor: User,
) -> Report:
    """Build report payload and optionally render downloadable PDF, CSV, or Excel file."""
    payload = _build_report_payload(db, report_type, project_id)
    reports_dir = Path(settings.REPORTS_DIR)
    reports_dir.mkdir(parents=True, exist_ok=True)

    file_path: Optional[str] = None
    fmt = report_format.lower()
    uid = uuid.uuid4().hex[:8]

    if fmt == "csv":
        out_file = reports_dir / f"report_{uid}.csv"
        with open(out_file, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["Metric", "Value"])
            for k, v in payload["kpis"].items():
                writer.writerow([k, v])
            writer.writerow(["quality_score", payload["quality_scorecard"]["overall_quality_score"]])
            writer.writerow(["quality_grade", payload["quality_scorecard"]["grade"]])
        file_path = str(out_file)

    elif fmt == "xlsx":
        out_file = reports_dir / f"report_{uid}.xlsx"
        wb = Workbook()
        ws = wb.active
        ws.title = "Quality Summary"
        ws.append(["TestForge Enterprise Report", title])
        ws.append(["Generated At", payload["quality_scorecard"]["generated_at"]])
        ws.append([])
        ws.append(["KPI Metric", "Value"])
        for k, v in payload["kpis"].items():
            ws.append([k, v])
        ws.append(["Overall Quality Score", payload["quality_scorecard"]["overall_quality_score"]])
        ws.append(["Quality Grade", payload["quality_scorecard"]["grade"]])

        ws_runs = wb.create_sheet("Recent Executions")
        ws_runs.append(["Run ID", "Name", "Framework", "Status", "Total", "Passed", "Failed", "Duration (s)"])
        for r in payload["recent_executions"]:
            ws_runs.append(
                [r["id"], r["name"], r["framework"], r["status"], r["total_tests"], r["passed_tests"], r["failed_tests"], r["duration_seconds"]]
            )
        wb.save(out_file)
        file_path = str(out_file)

    elif fmt == "pdf":
        out_file = reports_dir / f"report_{uid}.pdf"
        doc = SimpleDocTemplate(str(out_file), pagesize=letter)
        styles = getSampleStyleSheet()
        elements = [
            Paragraph(f"TestForge Enterprise Report: {title}", styles["Title"]),
            Paragraph(
                f"Type: {report_type} | Quality Score: {payload['quality_scorecard']['overall_quality_score']} (Grade {payload['quality_scorecard']['grade']})",
                styles["Normal"],
            ),
            Spacer(1, 14),
        ]
        kpi_rows = [["KPI Metric", "Value"]] + [[k.replace("_", " ").title(), str(v)] for k, v in payload["kpis"].items()]
        table = Table(kpi_rows, colWidths=[260, 140])
        table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e293b")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.whitesmoke, colors.white]),
                    ("PADDING", (0, 0), (-1, -1), 6),
                ]
            )
        )
        elements.append(table)
        doc.build(elements)
        file_path = str(out_file)

    elif fmt == "json":
        out_file = reports_dir / f"report_{uid}.json"
        out_file.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        file_path = str(out_file)

    report = Report(
        project_id=project_id,
        title=title,
        report_type=report_type,
        report_format=fmt,
        file_path=file_path,
        summary_data=payload,
        generated_by=actor.id,
    )
    db.add(report)
    db.commit()
    db.refresh(report)
    return report
