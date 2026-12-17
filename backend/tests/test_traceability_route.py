"""Integration test for project traceability matrix endpoint."""


def test_project_traceability_route(client, admin_headers, qa_headers):
    proj = client.post(
        "/api/v1/projects",
        headers=admin_headers,
        json={"name": "Trace Route", "key": "TRRT"},
    ).json()
    r = client.post(
        "/api/v1/requirements",
        headers=qa_headers,
        json={"project_id": proj["id"], "title": "Req 1", "description": "System must validate email format."},
    ).json()
    client.post(
        "/api/v1/test-cases",
        headers=qa_headers,
        json={"project_id": proj["id"], "requirement_id": r["id"], "title": "Email test", "expected_result": "Valid"},
    )
    resp = client.get(f"/api/v1/projects/{proj['id']}/traceability", headers=qa_headers)
    assert resp.status_code == 200
    assert resp.json()["traceability_percentage"] == 100.0
