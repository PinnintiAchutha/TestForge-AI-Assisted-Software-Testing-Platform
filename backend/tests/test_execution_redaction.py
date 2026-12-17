"""Integration test verifying secret/PII redaction in automated execution logs."""


def test_execution_log_redacts_secrets(client, admin_headers, qa_headers):
    proj = client.post(
        "/api/v1/projects",
        headers=admin_headers,
        json={"name": "Redaction App", "key": "RDCT"},
    ).json()
    script = client.post(
        "/api/v1/execution/scripts",
        headers=qa_headers,
        json={
            "project_id": proj["id"],
            "name": "test_redacted_log",
            "script_content": "def test_print_token():\n    print('Bearer secret-jwt-token-xyz qa@testforge.io')\n    assert True\n",
        },
    ).json()
    run = client.post(
        "/api/v1/execution/runs",
        headers=qa_headers,
        json={"project_id": proj["id"], "name": "Redact Run", "script_ids": [script["id"]]},
    )
    assert run.status_code == 201
    log_text = run.json()["execution_log"] or ""
    assert "secret-jwt-token-xyz" not in log_text
    assert "qa@testforge.io" not in log_text
