"""Test suite statistics and automation coverage analytics helper."""

from collections import Counter
from typing import Any, Dict

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models.test_management import TestSuite


def compute_suite_statistics(db: Session, suite_id: int) -> Dict[str, Any]:
    """Summarize test case distribution, automation coverage, and quality metrics for a TestSuite."""
    suite = db.query(TestSuite).filter(TestSuite.id == suite_id).first()
    if not suite:
        raise HTTPException(status_code=404, detail="Test suite not found")

    cases = [link.test_case for link in suite.case_links if link.test_case is not None]
    total = len(cases)
    automated = sum(1 for c in cases if c.is_automated)
    avg_quality = round(sum(c.quality_score for c in cases) / total, 1) if total else 0.0

    return {
        "suite_id": suite.id,
        "suite_name": suite.name,
        "suite_type": suite.suite_type,
        "total_cases": total,
        "automated_cases": automated,
        "manual_cases": total - automated,
        "automation_percentage": round((automated / total) * 100, 1) if total else 0.0,
        "average_quality_score": avg_quality,
        "priority_breakdown": dict(Counter(c.priority for c in cases)),
        "category_breakdown": dict(Counter(c.category for c in cases)),
    }
