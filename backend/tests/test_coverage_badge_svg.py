from app.services.coverage_badge_svg import (
    render_coverage_badge,
    render_quality_gate_badge,
    render_status_badge_svg,
)


def test_coverage_badge_colors_and_clamping():
    high = render_coverage_badge(92.4)
    med = render_coverage_badge(68.0)
    low = render_coverage_badge(40.2)
    over = render_coverage_badge(140.0)

    assert "#10b981" in high
    assert "92.4%" in high
    assert "#f59e0b" in med
    assert "#ef4444" in low
    assert "100.0%" in over


def test_quality_gate_badge_and_xss_escaping():
    ok_svg = render_quality_gate_badge(True)
    fail_svg = render_quality_gate_badge(False)
    assert "PASSED" in ok_svg and "#10b981" in ok_svg
    assert "FAILED" in fail_svg and "#ef4444" in fail_svg

    escaped = render_status_badge_svg("<script>", '10"&')
    assert "<script>" not in escaped
    assert "&lt;script&gt;" in escaped
