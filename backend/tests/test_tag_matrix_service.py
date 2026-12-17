"""Unit tests for tag matrix summary service."""

from app.models.test_management import TestCase
from app.services.tag_matrix_service import summarize_cases_by_tag


def test_summarize_cases_by_tag():
    c1 = TestCase(id=1, project_id=1, code="A-1", title="T1", expected_result="OK", is_automated=True, quality_score=90.0, tags=["auth", "smoke"])
    c2 = TestCase(id=2, project_id=1, code="A-2", title="T2", expected_result="OK", is_automated=False, quality_score=80.0, tags=["auth"])
    summary = summarize_cases_by_tag([c1, c2])
    assert summary[0]["tag"] == "auth"
    assert summary[0]["total_cases"] == 2
    assert summary[0]["automation_percentage"] == 50.0
    assert summary[0]["average_quality_score"] == 85.0
