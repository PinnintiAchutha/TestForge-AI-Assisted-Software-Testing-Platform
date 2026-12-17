"""Unit tests for pass-rate trend analytics service."""

from app.services.trend_analytics_service import compute_pass_rate_trend


def test_compute_pass_rate_trend():
    up = compute_pass_rate_trend([70.0, 80.0, 90.0, 95.0])
    assert up["trend"] == "improving"
    assert up["slope"] > 0
    assert len(up["moving_average"]) == 4

    down = compute_pass_rate_trend([95.0, 85.0, 72.0])
    assert down["trend"] == "degrading"
    assert down["slope"] < 0
