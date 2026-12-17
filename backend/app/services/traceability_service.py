"""Requirement-to-TestCase traceability matrix analytics service."""

from typing import Any, Dict, List

from sqlalchemy.orm import Session

from app.models.test_management import Requirement, TestCase


def compute_traceability_matrix(db: Session, project_id: int) -> Dict[str, Any]:
    """Compute requirement coverage mapping against test cases and automation status."""
    reqs = db.query(Requirement).filter(Requirement.project_id == project_id).all()
    cases = db.query(TestCase).filter(TestCase.project_id == project_id).all()

    by_req: Dict[int, List[TestCase]] = {}
    for tc in cases:
        if tc.requirement_id:
            by_req.setdefault(tc.requirement_id, []).append(tc)

    matrix = []
    covered = 0
    for r in reqs:
        linked = by_req.get(r.id, [])
        if linked:
            covered += 1
        matrix.append(
            {
                "requirement_id": r.id,
                "title": r.title,
                "priority": r.priority,
                "test_case_count": len(linked),
                "automated_count": sum(1 for c in linked if c.is_automated),
                "is_covered": len(linked) > 0,
                "test_case_codes": [c.code for c in linked],
            }
        )

    total = len(reqs)
    cov_pct = round((covered / total) * 100, 1) if total else 0.0
    return {
        "project_id": project_id,
        "total_requirements": total,
        "covered_requirements": covered,
        "uncovered_requirements": total - covered,
        "traceability_percentage": cov_pct,
        "matrix": matrix,
    }
