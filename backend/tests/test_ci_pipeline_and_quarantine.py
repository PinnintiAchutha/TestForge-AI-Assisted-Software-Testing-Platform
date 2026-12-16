"""Tests for HMAC webhook ingestion, GitHub Actions YAML, retry CI triggers, and flaky quarantine."""

import json

from app.services.ci_pipeline_service import compute_hmac_signature


def test_webhook_hmac_pipeline_and_quarantine(client, admin_headers, qa_headers):
    proj = client.post(
        "/api/v1/projects",
        headers=admin_headers,
        json={"name": "CI Pipeline App", "key": "CIAPP"},
    ).json()
    pid = proj["id"]

    # Add passing script
    client.post(
        "/api/v1/execution/scripts",
        headers=qa_headers,
        json={
            "project_id": pid,
            "name": "test_ci_smoke",
            "framework": "pytest",
            "script_content": "def test_health():\n    assert True\n",
        },
    )

    # GitHub Actions YAML template
    gh = client.get(f"/api/v1/ci/github-actions/{pid}", headers=qa_headers)
    assert gh.status_code == 200
    assert "actions/checkout@v4" in gh.json()["yaml"]

    # Register webhook with explicit secret
    wh = client.post(
        "/api/v1/ci/webhooks",
        headers=admin_headers,
        json={
            "project_id": pid,
            "name": "GitHub Main Hook",
            "provider": "github",
            "target_url": "http://127.0.0.1:8000/api/v1/health",
            "secret_token": "super-secret-hmac-key",
        },
    )
    assert wh.status_code == 201
    wh_id = wh.json()["id"]

    # Reject bad HMAC signature
    bad_sig = client.post(
        f"/api/v1/ci/webhooks/ingest/{wh_id}",
        json={"ref": "refs/heads/main", "after": "abc12345"},
        headers={"X-Hub-Signature-256": "sha256=invalid"},
    )
    assert bad_sig.status_code == 401

    # Valid HMAC signature triggers CI build
    payload_bytes = json.dumps({"ref": "refs/heads/main", "after": "deadbeef"}).encode("utf-8")
    sig = compute_hmac_signature("super-secret-hmac-key", payload_bytes)
    good_hook = client.post(
        f"/api/v1/ci/webhooks/ingest/{wh_id}",
        content=payload_bytes,
        headers={"Content-Type": "application/json", "X-Hub-Signature-256": sig},
    )
    assert good_hook.status_code == 200
    assert good_hook.json()["status"] == "passed"

    # Quarantine CRUD
    q = client.post(
        "/api/v1/ci/quarantine",
        headers=qa_headers,
        json={"project_id": pid, "test_name": "test_flaky_clock", "retry_limit": 2, "status": "quarantined"},
    )
    assert q.status_code == 201
    upd = client.patch(
        f"/api/v1/ci/quarantine/{q.json()['id']}",
        headers=qa_headers,
        json={"status": "resolved"},
    )
    assert upd.status_code == 200
    assert upd.json()["status"] == "resolved"
