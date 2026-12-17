"""Unit tests for coverage diff & regression detector."""

from app.models.analytics import CoverageReport
from app.services.coverage_diff_service import compute_coverage_diff


def test_compute_coverage_diff():
    prev = CoverageReport(
        project_id=1,
        target_path="src",
        line_coverage=90.0,
        branch_coverage=85.0,
        module_breakdown=[{"module": "calc.py", "line_coverage": 95.0}],
    )
    curr = CoverageReport(
        project_id=1,
        target_path="src",
        line_coverage=84.0,
        branch_coverage=80.0,
        module_breakdown=[{"module": "calc.py", "line_coverage": 82.0}],
    )
    diff = compute_coverage_diff(curr, prev)
    assert diff["line_coverage_delta"] == -6.0
    assert diff["has_regression"] is True
    assert "calc.py" in diff["regressed_modules"]
