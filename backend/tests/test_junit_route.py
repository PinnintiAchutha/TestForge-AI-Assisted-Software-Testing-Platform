"""Integration test for JUnit XML download route."""


def test_junit_export_endpoint(client, admin_headers, qa_headers):
    proj = client.post(
        "/api/v1/projects",
        headers=admin_headers,
        json={"name": "JUnit API", "key": "JUNI"},
    ).json()
    script = client.post(
        "/api/v1/execution/scripts",
        headers=qa_headers,
        json={"project_id": proj["id"], "name": "test_junit_ok", "script_content": "def test_one():\n    assert 1 == 1\n"},
    ).json()
    run = client.post(
        "/api/v1/execution/runs",
        headers=qa_headers,
        json={"project_id": proj["id"], "name": "JUnit Run", "script_ids": [script["id"]]},
    ).json()

    resp = client.get(f"/api/v1/execution/runs/{run['id']}/junit", headers=qa_headers)
    assert resp.status_code == 200
    assert "<testsuite" in resp.text
    assert 'tests="1"' in resp.text
