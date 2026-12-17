"""Local AI Intelligence routes: Test generation, Bug failure analysis, and Test prioritization."""

from collections import defaultdict
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.ai.bug_analyzer import analyze_project_failures
from app.ai.bug_clustering_service import group_similar_bugs
from app.ai.duplicate_scanner import scan_project_duplicates
from app.ai.failure_predictor import (
    analyze_defect_hotspots,
    optimize_regression_suite,
    predict_test_failures,
)
from app.ai.prioritizer import compute_prioritized_tests
from app.ai.requirement_clarity import analyze_requirement_clarity
from app.ai.test_generator import generate_test_cases_from_requirement
from pydantic import BaseModel, Field
from app.core.database import get_db
from app.core.security import get_current_user, require_permission
from app.models.analytics import AIAnalysisResult, CoverageReport
from app.models.bug import BugReport
from app.models.execution import TestResult, TestRun
from app.models.test_management import Requirement, TestCase
from app.models.user import User
from app.schemas.platform import AIGenerateTestsRequest, AIPrioritizationRequest
from app.schemas.test_management import TestCaseCreate, TestStepIn
from app.services import test_case_service

router = APIRouter(prefix="/ai", tags=["AI Intelligence"])


@router.post("/generate-tests")
def generate_tests(
    payload: AIGenerateTestsRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("ai:execute")),
):
    req_obj: Optional[Requirement] = None
    text = payload.requirement_text
    module_name = payload.module_name

    if payload.requirement_id:
        req_obj = db.query(Requirement).filter(Requirement.id == payload.requirement_id).first()
        if not req_obj:
            raise HTTPException(status_code=404, detail="Requirement not found")
        text = text or f"{req_obj.title}. {req_obj.description}"
        module_name = module_name or req_obj.module_name

    if not text or len(text.strip()) < 8:
        raise HTTPException(status_code=400, detail="Provide requirement_id or requirement_text (min 8 chars)")

    existing = db.query(TestCase).filter(TestCase.project_id == payload.project_id).all()
    existing_dicts = [
        {"id": c.id, "code": c.code, "title": c.title, "description": c.description}
        for c in existing
    ]

    result = generate_test_cases_from_requirement(
        requirement_text=text,
        module_name=module_name,
        include_types=payload.include_types,
        existing_cases=existing_dicts,
    )

    saved_cases = []
    if payload.save_to_project:
        for gen in result["generated_test_cases"]:
            if gen.get("is_duplicate_risk") and any(
                d["similarity"] >= 0.88 for d in gen.get("potential_duplicates", [])
            ):
                continue
            tc = test_case_service.create_test_case(
                db,
                TestCaseCreate(
                    project_id=payload.project_id,
                    requirement_id=req_obj.id if req_obj else None,
                    title=gen["title"],
                    description=gen["description"],
                    preconditions=gen["preconditions"],
                    expected_result=gen["expected_result"],
                    category=gen["category"],
                    test_type=gen["test_type"],
                    priority=gen["priority"],
                    severity=gen["severity"],
                    ai_generated=True,
                    tags=gen["tags"],
                    steps=[TestStepIn(**s) for s in gen["steps"]],
                ),
                actor=current_user,
            )
            saved_cases.append({"id": tc.id, "code": tc.code, "title": tc.title, "quality_score": tc.quality_score})

    db.add(
        AIAnalysisResult(
            project_id=payload.project_id,
            analysis_type="test_generation",
            input_summary=text[:400],
            result_payload={"analysis": result["analysis"], "generated_count": len(result["generated_test_cases"])},
            confidence_score=0.88,
            created_by=current_user.id,
        )
    )
    db.commit()

    return {
        **result,
        "saved_test_cases": saved_cases,
    }


@router.get("/analyze-bugs/{project_id}")
def analyze_bugs(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    runs = (
        db.query(TestRun)
        .filter(TestRun.project_id == project_id)
        .order_by(TestRun.created_at.asc())
        .all()
    )
    run_ids = [r.id for r in runs]
    all_results_rows = (
        db.query(TestResult)
        .filter(TestResult.test_run_id.in_(run_ids))
        .order_by(TestResult.created_at.asc())
        .all()
        if run_ids
        else []
    )

    all_results = [
        {
            "id": r.id,
            "test_run_id": r.test_run_id,
            "test_name": r.test_name,
            "status": r.status,
            "error_message": r.error_message,
            "stack_trace": r.stack_trace,
        }
        for r in all_results_rows
    ]
    failed_results = [r for r in all_results if r["status"] in {"failed", "error"}]

    existing_bugs = [
        {
            "id": b.id,
            "bug_key": b.bug_key,
            "title": b.title,
            "description": b.description,
            "status": b.status,
        }
        for b in db.query(BugReport).filter(BugReport.project_id == project_id).all()
    ]

    analysis = analyze_project_failures(failed_results, all_results, existing_bugs)

    db.add(
        AIAnalysisResult(
            project_id=project_id,
            analysis_type="bug_detection",
            input_summary=f"Analyzed {len(all_results)} results ({len(failed_results)} failures)",
            result_payload=analysis,
            confidence_score=0.86,
            created_by=current_user.id,
        )
    )
    db.commit()
    return analysis


@router.post("/prioritize-tests")
def prioritize_tests(
    payload: AIPrioritizationRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("ai:execute")),
):
    cases = db.query(TestCase).filter(TestCase.project_id == payload.project_id).all()
    if not cases:
        return {"project_id": payload.project_id, "prioritized_tests": []}

    req_impact = {r.id: r.business_impact for r in db.query(Requirement).filter(Requirement.project_id == payload.project_id).all()}

    results_by_case: Dict[int, List[Dict[str, Any]]] = defaultdict(list)
    for res in (
        db.query(TestResult)
        .join(TestRun, TestResult.test_run_id == TestRun.id)
        .filter(TestRun.project_id == payload.project_id, TestResult.test_case_id.isnot(None))
        .order_by(TestResult.created_at.desc())
        .all()
    ):
        results_by_case[res.test_case_id].append(
            {"status": res.status, "duration_ms": res.duration_ms}
        )

    open_bugs = (
        db.query(BugReport)
        .filter(BugReport.project_id == payload.project_id, BugReport.status.in_(["open", "in_progress"]))
        .all()
    )
    bugs_by_case: Dict[int, List[str]] = defaultdict(list)
    for b in open_bugs:
        if b.test_result_id:
            tr = db.query(TestResult).filter(TestResult.id == b.test_result_id).first()
            if tr and tr.test_case_id:
                bugs_by_case[tr.test_case_id].append(b.severity)

    latest_cov = (
        db.query(CoverageReport)
        .filter(CoverageReport.project_id == payload.project_id)
        .order_by(CoverageReport.created_at.desc())
        .first()
    )
    uncovered = latest_cov.uncovered_modules if latest_cov else []

    case_dicts = [
        {
            "id": c.id,
            "code": c.code,
            "title": c.title,
            "category": c.category,
            "priority": c.priority,
            "severity": c.severity,
            "tags": c.tags or [],
            "business_impact": req_impact.get(c.requirement_id, 3),
        }
        for c in cases
    ]

    ranked = compute_prioritized_tests(
        case_dicts,
        results_by_case,
        bugs_by_case,
        uncovered,
        payload.changed_modules,
    )

    score_map = {r["test_case_id"]: r["priority_score"] for r in ranked}
    for c in cases:
        if c.id in score_map:
            c.priority_score = score_map[c.id]

    db.add(
        AIAnalysisResult(
            project_id=payload.project_id,
            analysis_type="prioritization",
            input_summary=f"Prioritized {len(ranked)} tests; changed_modules={payload.changed_modules}",
            result_payload={"top_5": ranked[:5]},
            confidence_score=0.90,
            created_by=current_user.id,
        )
    )
    db.commit()

    return {"project_id": payload.project_id, "prioritized_tests": ranked}


def _collect_project_ml_context(db: Session, project_id: int):
    cases = db.query(TestCase).filter(TestCase.project_id == project_id).all()
    results_by_case: Dict[int, List[Dict[str, Any]]] = defaultdict(list)
    for res in (
        db.query(TestResult)
        .join(TestRun, TestResult.test_run_id == TestRun.id)
        .filter(TestRun.project_id == project_id, TestResult.test_case_id.isnot(None))
        .order_by(TestResult.created_at.desc())
        .all()
    ):
        results_by_case[res.test_case_id].append(
            {"status": res.status, "duration_ms": res.duration_ms}
        )

    bugs = db.query(BugReport).filter(BugReport.project_id == project_id).all()
    bugs_by_case: Dict[int, int] = defaultdict(int)
    for b in bugs:
        if b.test_result_id:
            tr = db.query(TestResult).filter(TestResult.id == b.test_result_id).first()
            if tr and tr.test_case_id:
                bugs_by_case[tr.test_case_id] += 1

    case_dicts = [
        {
            "id": c.id,
            "code": c.code,
            "title": c.title,
            "category": c.category,
            "test_type": c.test_type,
            "priority": c.priority,
            "severity": c.severity,
            "is_automated": c.is_automated,
            "tags": c.tags or [],
        }
        for c in cases
    ]
    bug_dicts = [
        {"id": b.id, "category": b.category, "status": b.status, "severity": b.severity}
        for b in bugs
    ]
    return case_dicts, results_by_case, bugs_by_case, bug_dicts


@router.post("/predict-failures")
def predict_failures(
    payload: AIPrioritizationRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("ai:execute")),
):
    case_dicts, results_by_case, bugs_by_case, _ = _collect_project_ml_context(db, payload.project_id)
    out = predict_test_failures(case_dicts, results_by_case, bugs_by_case, payload.changed_modules)
    db.add(
        AIAnalysisResult(
            project_id=payload.project_id,
            analysis_type="failure_prediction",
            input_summary=f"Predicted failure probability for {len(case_dicts)} tests ({out['model_used']})",
            result_payload={"model_used": out["model_used"], "top_risk": out["predictions"][:5]},
            confidence_score=0.87,
            created_by=current_user.id,
        )
    )
    db.commit()
    return {"project_id": payload.project_id, **out}


@router.get("/defect-hotspots/{project_id}")
def get_defect_hotspots(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    case_dicts, results_by_case, _, bug_dicts = _collect_project_ml_context(db, project_id)
    return {"project_id": project_id, **analyze_defect_hotspots(case_dicts, results_by_case, bug_dicts)}


@router.post("/optimize-suite")
def optimize_suite(
    project_id: int = Query(...),
    max_duration_seconds: float = Query(default=1.0, ge=0.05, le=3600.0),
    changed_modules: List[str] = Query(default=[]),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("ai:execute")),
):
    case_dicts, results_by_case, bugs_by_case, _ = _collect_project_ml_context(db, project_id)
    pred = predict_test_failures(case_dicts, results_by_case, bugs_by_case, changed_modules)
    opt = optimize_regression_suite(pred["predictions"], max_duration_seconds)
    return {"project_id": project_id, "model_used": pred["model_used"], **opt}


@router.get("/history")
def list_ai_history(
    project_id: Optional[int] = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = db.query(AIAnalysisResult)
    if project_id:
        q = q.filter(AIAnalysisResult.project_id == project_id)
    rows = q.order_by(AIAnalysisResult.created_at.desc()).limit(30).all()
    return [
        {
            "id": r.id,
            "project_id": r.project_id,
            "analysis_type": r.analysis_type,
            "input_summary": r.input_summary,
            "confidence_score": r.confidence_score,
            "result_payload": r.result_payload,
            "created_at": r.created_at,
        }
        for r in rows
    ]


class ClarityAnalyzePayload(BaseModel):
    requirement_text: str = Field(min_length=5)


@router.post("/analyze-clarity")
def analyze_clarity(
    payload: ClarityAnalyzePayload,
    current_user: User = Depends(get_current_user),
):
    return analyze_requirement_clarity(payload.requirement_text)


@router.get("/duplicates/{project_id}")
def scan_duplicates(
    project_id: int,
    threshold: float = Query(default=0.72, ge=0.3, le=0.99),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    cases = db.query(TestCase).filter(TestCase.project_id == project_id).all()
    payload = [
        {"id": c.id, "code": c.code, "title": c.title, "description": c.description, "expected_result": c.expected_result}
        for c in cases
    ]
    return {"project_id": project_id, **scan_project_duplicates(payload, threshold=threshold)}


@router.get("/bug-clusters/{project_id}")
def get_bug_clusters(
    project_id: int,
    threshold: float = Query(default=0.45, ge=0.2, le=0.95),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    bugs = db.query(BugReport).filter(BugReport.project_id == project_id).all()
    payload = [
        {"id": b.id, "bug_key": b.bug_key, "title": b.title, "description": b.description, "severity": b.severity}
        for b in bugs
    ]
    clusters = group_similar_bugs(payload, threshold=threshold)
    return {"project_id": project_id, "cluster_count": len(clusters), "clusters": clusters}
