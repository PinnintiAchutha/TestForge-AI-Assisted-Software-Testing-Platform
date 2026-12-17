"""Integration test for test suite analytics and automation breakdown."""


def test_compute_suite_statistics(client, db_session, admin_headers, qa_headers):
    from app.services.suite_analytics_service import compute_suite_statistics

    proj = client.post(
        "/api/v1/projects",
        headers=admin_headers,
        json={"name": "Suite Stats Project", "key": "SSTAT"},
    ).json()

    tc1 = client.post(
        "/api/v1/test-cases",
        headers=qa_headers,
        json={
            "project_id": proj["id"],
            "title": "Automated API check",
            "expected_result": "200 OK",
            "is_automated": True,
            "priority": "critical",
        },
    ).json()
    tc2 = client.post(
        "/api/v1/test-cases",
        headers=qa_headers,
        json={
            "project_id": proj["id"],
            "title": "Manual exploratory check",
            "expected_result": "Layout clean",
            "is_automated": False,
            "priority": "low",
        },
    ).json()

    suite = client.post(
        "/api/v1/test-suites",
        headers=qa_headers,
        json={"project_id": proj["id"], "name": "Mixed Suite", "test_case_ids": [tc1["id"], tc2["id"]]},
    ).json()

    stats = compute_suite_statistics(db_session, suite["id"])
    assert stats["total_cases"] == 2
    assert stats["automated_cases"] == 1
    assert stats["automation_percentage"] == 50.0
    assert stats["priority_breakdown"]["critical"] == 1

    resp = client.get(f"/api/v1/test-suites/{suite['id']}/stats", headers=qa_headers)
    assert resp.status_code == 200
    assert resp.json()["automation_percentage"] == 50.0
