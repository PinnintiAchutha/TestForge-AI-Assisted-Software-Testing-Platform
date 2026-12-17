"""Render executive QA quality summaries as GitHub-flavored Markdown."""

from typing import Any, Dict


def render_release_markdown_summary(project_name: str, metrics: Dict[str, Any]) -> str:
    """Format dashboard/report KPIs into a PR-ready Markdown quality summary table."""
    kpis = metrics.get("kpis", {})
    lines = [
        f"## TestForge Quality Summary — {project_name}",
        "",
        "| Metric | Value |",
        "| --- | --- |",
        f"| Total Test Cases | {kpis.get('total_test_cases', 0)} |",
        f"| Passed / Failed / Skipped | {kpis.get('passed_tests', 0)} / {kpis.get('failed_tests', 0)} / {kpis.get('skipped_tests', 0)} |",
        f"| Success Rate | {kpis.get('test_success_percentage', 0)}% |",
        f"| Automation Ratio | {kpis.get('automation_percentage', 0)}% |",
        f"| Code Coverage | {kpis.get('test_coverage_percentage', 0)}% |",
        f"| Open Bugs | {kpis.get('open_bugs', 0)} |",
    ]
    return "\n".join(lines) + "\n"
