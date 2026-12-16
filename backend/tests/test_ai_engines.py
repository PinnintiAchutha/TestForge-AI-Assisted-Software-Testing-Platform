"""Unit and integration tests for local AI test generation, bug analysis, and prioritization."""

from app.ai.bug_analyzer import analyze_project_failures, detect_flaky_tests
from app.ai.prioritizer import compute_prioritized_tests
from app.ai.test_generator import generate_test_cases_from_requirement


def test_ai_test_generator_unit():
    res = generate_test_cases_from_requirement(
        requirement_text="Users must login with JWT token and password between 8 and 64 characters.",
        module_name="AuthService",
        include_types=["positive", "negative", "boundary", "equivalence", "edge_case"],
    )
    assert res["analysis"]["primary_category"] == "security"
    assert len(res["analysis"]["extracted_keywords"]) >= 3
    assert len(res["generated_test_cases"]) >= 5
    types = {tc["test_type"] for tc in res["generated_test_cases"]}
    assert {"positive", "negative", "boundary", "equivalence", "edge_case"}.issubset(types)


def test_ai_flaky_and_bug_clustering_unit():
    results = [
        {"test_run_id": 1, "test_name": "test_checkout_race", "status": "passed"},
        {"test_run_id": 2, "test_name": "test_checkout_race", "status": "failed", "error_message": "TimeoutError: lock timed out"},
        {"test_run_id": 3, "test_name": "test_checkout_race", "status": "passed"},
        {"test_run_id": 4, "test_name": "test_checkout_race", "status": "failed", "error_message": "TimeoutError: lock timed out"},
    ]
    flaky = detect_flaky_tests(results)
    assert len(flaky) == 1
    assert flaky[0]["test_name"] == "test_checkout_race"

    failed = [r for r in results if r["status"] == "failed"]
    analysis = analyze_project_failures(failed, results, [])
    assert analysis["unique_failure_patterns"] == 1
    assert analysis["recurring_patterns"][0]["category"] == "timeout_or_network"


def test_ai_prioritizer_unit():
    cases = [
        {"id": 1, "code": "T-1", "title": "Auth login token check", "category": "security", "priority": "critical", "severity": "blocker", "tags": ["auth"], "business_impact": 5},
        {"id": 2, "code": "T-2", "title": "Footer copyright year", "category": "ui", "priority": "low", "severity": "minor", "tags": ["ui"], "business_impact": 1},
    ]
    ranked = compute_prioritized_tests(
        cases,
        {1: [{"status": "failed", "duration_ms": 120}], 2: [{"status": "passed", "duration_ms": 50}]},
        {1: ["blocker"]},
        ["auth"],
        ["auth"],
    )
    assert ranked[0]["test_case_id"] == 1
    assert ranked[0]["priority_score"] > ranked[1]["priority_score"]


def test_ai_endpoints_integration(client, admin_headers, qa_headers):
    proj = client.post(
        "/api/v1/projects",
        headers=admin_headers,
        json={"name": "AI Suite Project", "key": "AISUITE"},
    ).json()

    gen = client.post(
        "/api/v1/ai/generate-tests",
        headers=qa_headers,
        json={
            "project_id": proj["id"],
            "requirement_text": "Payment API must accept amounts between 1 and 10000 and reject 401 unauthorized requests.",
            "module_name": "PaymentAPI",
            "save_to_project": True,
        },
    )
    assert gen.status_code == 200
    assert len(gen.json()["saved_test_cases"]) >= 4

    prio = client.post(
        "/api/v1/ai/prioritize-tests",
        headers=qa_headers,
        json={"project_id": proj["id"], "changed_modules": ["payment"]},
    )
    assert prio.status_code == 200
    assert len(prio.json()["prioritized_tests"]) >= 4
