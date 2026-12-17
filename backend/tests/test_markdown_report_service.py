"""Unit tests for Markdown QA summary renderer."""

from app.services.markdown_report_service import render_release_markdown_summary


def test_render_release_markdown_summary():
    md = render_release_markdown_summary(
        "FinCore Gateway",
        {
            "kpis": {
                "total_test_cases": 18,
                "passed_tests": 17,
                "failed_tests": 1,
                "skipped_tests": 0,
                "test_success_percentage": 94.4,
                "automation_percentage": 83.3,
                "test_coverage_percentage": 88.5,
                "open_bugs": 1,
            }
        },
    )
    assert "## TestForge Quality Summary — FinCore Gateway" in md
    assert "| Success Rate | 94.4% |" in md
    assert "| Code Coverage | 88.5% |" in md
