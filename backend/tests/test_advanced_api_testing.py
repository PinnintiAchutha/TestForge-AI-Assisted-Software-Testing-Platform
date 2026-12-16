"""Unit and API tests for variable substitution, multi-assertions, contract drift, and benchmark."""

import json

from app.services.advanced_api_service import (
    detect_contract_drift,
    evaluate_assertions,
    substitute_variables,
)


def test_variable_substitution_and_assertions():
    raw = {
        "url": "{{base_url}}/users/{{user_id}}",
        "headers": {"X-Request-Id": "{{random_uuid}}", "X-Env": "{{env}}"},
    }
    resolved = substitute_variables(raw, {"base_url": "http://localhost:8000", "user_id": "42", "env": "staging"})
    assert resolved["url"] == "http://localhost:8000/users/42"
    assert resolved["headers"]["X-Env"] == "staging"
    assert len(resolved["headers"]["X-Request-Id"]) == 36

    body = json.dumps({"status": "ok", "items": [{"id": 1}, {"id": 2}], "meta": {"version": 2}})
    outcomes = evaluate_assertions(
        status_code=200,
        latency_ms=42.5,
        headers={"Content-Type": "application/json"},
        body_text=body,
        assertions=[
            {"target": "status_code", "operator": "eq", "expected": 200},
            {"target": "latency_ms", "operator": "lte", "expected": 100},
            {"target": "header.content-type", "operator": "contains", "expected": "application/json"},
            {"target": "body.status", "operator": "eq", "expected": "ok"},
            {"target": "body.items.length", "operator": "gte", "expected": 2},
            {"target": "body.meta.version", "operator": "exists"},
        ],
    )
    assert all(o["passed"] for o in outcomes)


def test_contract_drift_detection_unit_and_api(client, qa_headers):
    baseline = {"id": 1, "name": "Order", "nested": {"amount": 100.0, "currency": "USD"}}
    candidate = {"id": "1", "name": "Order", "nested": {"amount": 100.0}, "extra": True}

    drift = detect_contract_drift(baseline, candidate)
    assert drift["has_breaking_drift"] is True
    assert "nested.currency" in drift["missing_fields"]
    assert "extra" in drift["new_fields"]
    assert drift["type_mismatches"][0]["field"] == "id"

    resp = client.post(
        "/api/v1/api-testing/contract-drift",
        headers=qa_headers,
        json={"baseline": baseline, "candidate": candidate},
    )
    assert resp.status_code == 200
    assert resp.json()["has_breaking_drift"] is True
