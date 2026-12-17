from app.services.playwright_trace_summary import summarize_browser_steps


def test_summarize_browser_steps_waterfall():
    summary = summarize_browser_steps([
        {"action": "goto", "target": "https://example.test", "duration_ms": 180, "status": "passed"},
        {"action": "fill", "target": "#email", "duration_ms": 25, "status": "passed"},
        {"action": "click", "target": "#submit", "duration_ms": 340, "status": "failed"},
    ])
    assert summary["total_steps"] == 3
    assert summary["passed_steps"] == 2
    assert summary["failed_steps"] == 1
    assert summary["total_duration_ms"] == 545.0
    assert summary["slowest_step"]["action"] == "click"
    assert summary["waterfall"][1]["start_offset_ms"] == 180.0
