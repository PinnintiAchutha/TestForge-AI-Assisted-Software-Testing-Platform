"""Unit and integration tests for local ML failure prediction, defect hotspots, and suite optimizer."""

from app.ai.failure_predictor import (
    analyze_defect_hotspots,
    optimize_regression_suite,
    predict_test_failures,
)


def test_ml_failure_predictor_trains_sklearn_ensemble():
    cases = [
        {"id": 1, "code": "T-1", "title": "Auth token validation", "category": "security", "test_type": "negative", "priority": "critical", "severity": "blocker", "is_automated": True, "tags": ["auth"]},
        {"id": 2, "code": "T-2", "title": "Profile display text", "category": "ui", "test_type": "positive", "priority": "low", "severity": "minor", "is_automated": True, "tags": ["ui"]},
        {"id": 3, "code": "T-3", "title": "Payment refund boundary", "category": "api", "test_type": "boundary", "priority": "high", "severity": "critical", "is_automated": True, "tags": ["payment"]},
    ]
    results_by_case = {
        1: [{"status": "failed", "duration_ms": 300}, {"status": "failed", "duration_ms": 280}, {"status": "passed", "duration_ms": 250}],
        2: [{"status": "passed", "duration_ms": 60}, {"status": "passed", "duration_ms": 55}, {"status": "passed", "duration_ms": 65}],
        3: [{"status": "failed", "duration_ms": 210}, {"status": "passed", "duration_ms": 190}, {"status": "passed", "duration_ms": 180}],
    }
    bugs_by_case = {1: 2, 2: 0, 3: 1}

    out = predict_test_failures(cases, results_by_case, bugs_by_case, changed_modules=["auth"])
    assert out["model_used"] == "scikit_learn_rf_lr_ensemble"
    assert out["training_samples"] == 9
    assert len(out["predictions"]) == 3
    assert out["predictions"][0]["test_case_id"] == 1
    assert out["predictions"][0]["failure_probability"] > out["predictions"][-1]["failure_probability"]


def test_defect_hotspots_and_suite_optimizer():
    cases = [
        {"id": 1, "code": "T-1", "title": "Checkout race", "category": "api"},
        {"id": 2, "code": "T-2", "title": "Footer link", "category": "ui"},
    ]
    results_by_case = {
        1: [{"status": "failed", "duration_ms": 200}],
        2: [{"status": "passed", "duration_ms": 500}],
    }
    bugs = [{"id": 10, "category": "api", "status": "open", "severity": "critical"}]

    hs = analyze_defect_hotspots(cases, results_by_case, bugs)
    assert hs["hotspots"][0]["category"] == "api"
    assert hs["hotspots"][0]["hotspot_risk_index"] > hs["hotspots"][1]["hotspot_risk_index"]

    opt = optimize_regression_suite(
        [
            {"test_case_id": 1, "code": "T-1", "failure_probability": 0.85, "estimated_duration_ms": 200},
            {"test_case_id": 2, "code": "T-2", "failure_probability": 0.15, "estimated_duration_ms": 900},
        ],
        max_duration_seconds=0.5,
    )
    assert opt["selected_count"] == 1
    assert opt["selected_tests"][0]["test_case_id"] == 1
    assert opt["risk_coverage_percentage"] > 80.0


def test_ml_prediction_endpoints(client, admin_headers, qa_headers):
    proj = client.post(
        "/api/v1/projects",
        headers=admin_headers,
        json={"name": "ML Risk Project", "key": "MLRISK"},
    ).json()

    client.post(
        "/api/v1/ai/generate-tests",
        headers=qa_headers,
        json={
            "project_id": proj["id"],
            "requirement_text": "Transfers must validate JWT tokens and amounts between 1 and 50000.",
            "module_name": "Transfer",
            "save_to_project": True,
        },
    )

    pred = client.post(
        "/api/v1/ai/predict-failures",
        headers=qa_headers,
        json={"project_id": proj["id"], "changed_modules": ["transfer", "jwt"]},
    )
    assert pred.status_code == 200
    assert len(pred.json()["predictions"]) >= 4

    hs = client.get(f"/api/v1/ai/defect-hotspots/{proj['id']}", headers=qa_headers)
    assert hs.status_code == 200

    opt = client.post(
        f"/api/v1/ai/optimize-suite?project_id={proj['id']}&max_duration_seconds=0.4",
        headers=qa_headers,
    )
    assert opt.status_code == 200
    assert opt.json()["selected_count"] >= 1
