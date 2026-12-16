"""Test Coverage Analyzer integrating real coverage.py line and branch metrics."""

import json
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from app.models.analytics import CoverageReport
from app.models.user import User
from app.services.audit_service import record_project_activity
from app.services.execution_engine import resolve_safe_project_path


def run_coverage_analysis(
    db: Session,
    *,
    project_id: int,
    target_path: str,
    test_path: Optional[str] = None,
    actor: Optional[User] = None,
) -> CoverageReport:
    """Execute coverage.py with branch tracking over target_path and store CoverageReport."""
    safe_target = resolve_safe_project_path(target_path)
    safe_tests = resolve_safe_project_path(test_path) if test_path else safe_target

    with tempfile.TemporaryDirectory(prefix="tf_cov_") as tmp_dir:
        tmp_path = Path(tmp_dir)
        data_file = tmp_path / ".coverage"
        json_file = tmp_path / "coverage.json"

        env_cmd = [
            sys.executable,
            "-m",
            "coverage",
            "run",
            f"--data-file={data_file}",
            "--branch",
            f"--source={safe_target}",
            "-m",
            "pytest",
            str(safe_tests),
            "-q",
        ]
        subprocess.run(
            env_cmd,
            cwd=str(safe_target if safe_target.is_dir() else safe_target.parent),
            capture_output=True,
            text=True,
            timeout=90,
        )

        json_cmd = [
            sys.executable,
            "-m",
            "coverage",
            "json",
            f"--data-file={data_file}",
            "-o",
            str(json_file),
        ]
        subprocess.run(
            json_cmd,
            cwd=str(safe_target if safe_target.is_dir() else safe_target.parent),
            capture_output=True,
            text=True,
            timeout=30,
        )

        module_breakdown: List[Dict[str, Any]] = []
        uncovered_modules: List[str] = []
        total_stmts = covered_stmts = missing_stmts = 0
        line_cov = branch_cov = 0.0

        if json_file.exists():
            data = json.loads(json_file.read_text(encoding="utf-8"))
            totals = data.get("totals", {})
            total_stmts = int(totals.get("num_statements", 0))
            covered_stmts = int(totals.get("covered_lines", 0))
            missing_stmts = int(totals.get("missing_lines", 0))
            line_cov = round(float(totals.get("percent_covered", 0.0)), 2)

            num_branches = int(totals.get("num_branches", 0))
            covered_branches = int(totals.get("covered_branches", 0))
            branch_cov = (
                round((covered_branches / num_branches) * 100, 2)
                if num_branches > 0
                else line_cov
            )

            files = data.get("files", {})
            for fpath, fdata in files.items():
                summary = fdata.get("summary", {})
                pct = round(float(summary.get("percent_covered", 0.0)), 2)
                fname = Path(fpath).name
                module_breakdown.append(
                    {
                        "module": fname,
                        "path": fpath,
                        "statements": summary.get("num_statements", 0),
                        "covered_lines": summary.get("covered_lines", 0),
                        "missing_lines": summary.get("missing_lines", 0),
                        "line_coverage": pct,
                        "missing_line_numbers": fdata.get("missing_lines", [])[:25],
                    }
                )
                if pct < 75.0:
                    uncovered_modules.append(fname)

        recommendations = _build_coverage_recommendations(line_cov, branch_cov, uncovered_modules, module_breakdown)

        report = CoverageReport(
            project_id=project_id,
            target_path=str(target_path),
            line_coverage=line_cov,
            branch_coverage=branch_cov,
            total_statements=total_stmts,
            covered_statements=covered_stmts,
            missing_statements=missing_stmts,
            module_breakdown=module_breakdown,
            uncovered_modules=uncovered_modules,
            recommendations=recommendations,
            created_by=actor.id if actor else None,
        )
        db.add(report)
        record_project_activity(
            db,
            project_id=project_id,
            actor_id=actor.id if actor else None,
            action="coverage.analyzed",
            entity_type="coverage_report",
            entity_id=None,
            summary=f"Analyzed coverage for {target_path}: {line_cov}% line, {branch_cov}% branch",
        )
        db.commit()
        db.refresh(report)
        return report


def _build_coverage_recommendations(
    line_cov: float,
    branch_cov: float,
    uncovered_modules: List[str],
    breakdown: List[Dict[str, Any]],
) -> List[str]:
    recs: List[str] = []
    if line_cov < 80.0:
        recs.append(f"Overall line coverage ({line_cov}%) is below the 80% enterprise threshold. Add unit tests for uncovered paths.")
    if branch_cov + 5 < line_cov:
        recs.append(f"Branch coverage ({branch_cov}%) lags behind line coverage ({line_cov}%). Add negative and conditional edge-case tests.")
    for mod in uncovered_modules[:5]:
        recs.append(f"Prioritize adding tests for under-covered module '{mod}'.")
    for item in breakdown:
        if item["missing_lines"] > 0 and item["line_coverage"] < 60.0:
            recs.append(
                f"Module '{item['module']}' has {item['missing_lines']} uncovered lines (e.g., lines {item['missing_line_numbers'][:5]})."
            )
    if not recs:
        recs.append("Coverage meets enterprise quality standards across analyzed modules.")
    return recs[:8]
