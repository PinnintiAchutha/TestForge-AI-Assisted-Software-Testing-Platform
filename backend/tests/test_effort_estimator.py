"""Unit tests for QA effort estimator."""

from app.ai.effort_estimator import estimate_suite_effort


def test_estimate_suite_effort():
    est = estimate_suite_effort(
        [
            {"category": "security", "step_count": 4, "is_automated": True},
            {"category": "functional", "step_count": 3, "is_automated": False},
        ]
    )
    assert est["total_cases"] == 2
    assert est["estimated_automated_minutes"] == 1.4
    assert est["estimated_manual_minutes"] == 7.5
