"""Unit tests for rolling flakiness index service."""

from app.services.flaky_trend_service import compute_flakiness_index


def test_compute_flakiness_index():
    rows = [
        {"test_name": "t_stable", "status": "passed"},
        {"test_name": "t_stable", "status": "passed"},
        {"test_name": "t_flaky", "status": "passed"},
        {"test_name": "t_flaky", "status": "failed"},
        {"test_name": "t_flaky", "status": "passed"},
    ]
    res = compute_flakiness_index(rows)
    assert res["distinct_tests"] == 2
    assert res["unstable_tests"] == 1
    assert res["stability_percentage"] == 50.0
