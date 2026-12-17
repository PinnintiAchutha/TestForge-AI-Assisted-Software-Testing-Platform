"""Integration test for requirement traceability matrix service."""


def test_traceability_matrix_service(client, db_session, admin_headers, qa_headers):
    from app.services.traceability_service import compute_traceability_matrix

    proj = client.post(
        "/api/v1/projects",
        headers=admin_headers,
        json={"name": "Trace App", "key": "TRACE"},
    ).json()
    pid = proj["id"]

    r1 = client.post(
        "/api/v1/requirements",
        headers=qa_headers,
        json={"project_id": pid, "title": "Auth Req", "description": "Users must login with bcrypt password."},
    ).json()
    client.post(
        "/api/v1/requirements",
        headers=qa_headers,
        json={"project_id": pid, "title": "Uncovered Req", "description": "Export reports as PDF within 5 seconds."},
    )
    client.post(
        "/api/v1/test-cases",
        headers=qa_headers,
        json={"project_id": pid, "requirement_id": r1["id"], "title": "Login pass", "expected_result": "200", "is_automated": True},
    )

    mat = compute_traceability_matrix(db_session, pid)
    assert mat["total_requirements"] == 2
    assert mat["covered_requirements"] == 1
    assert mat["traceability_percentage"] == 50.0
