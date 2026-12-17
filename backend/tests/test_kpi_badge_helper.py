"""Unit tests for KPI grading and trend delta helpers."""

from app.services.kpi_badge_helper import compute_metric_delta, compute_quality_grade


def test_quality_grade_and_delta():
    assert compute_quality_grade(94.5) == "A+"
    assert compute_quality_grade(85.0) == "A"
    assert compute_quality_grade(72.0) == "B"
    assert compute_quality_grade(40.0) == "D"

    d = compute_metric_delta(88.5, 81.0)
    assert d["delta"] == 7.5
    assert d["direction"] == "up"
