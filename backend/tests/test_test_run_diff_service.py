from app.services.test_run_diff_service import compare_test_runs


def test_compare_test_runs_detects_regressions_fixes_and_added():
    baseline = [
        {"test_name": "test_login", "status": "passed", "duration_ms": 120},
        {"test_name": "test_checkout", "status": "failed", "duration_ms": 200},
        {"test_name": "test_legacy", "status": "passed", "duration_ms": 80},
        {"test_name": "test_flaky", "status": "error", "duration_ms": 50},
    ]
    candidate = [
        {"test_name": "test_login", "status": "failed", "duration_ms": 140, "error_message": "AssertionError"},
        {"test_name": "test_checkout", "status": "passed", "duration_ms": 190},
        {"test_name": "test_flaky", "status": "failed", "duration_ms": 60},
        {"test_name": "test_refund", "status": "passed", "duration_ms": 90},
    ]

    diff = compare_test_runs(baseline, candidate)
    assert diff["has_regressions"] is True
    assert len(diff["regressions"]) == 1
    assert diff["regressions"][0]["test_name"] == "test_login"
    assert len(diff["fixed"]) == 1
    assert diff["fixed"][0]["test_name"] == "test_checkout"
    assert diff["persistent_failures"] == ["test_flaky"]
    assert diff["added_tests"] == ["test_refund"]
    assert diff["removed_tests"] == ["test_legacy"]
    assert diff["duration_delta_ms"] == 30.0
