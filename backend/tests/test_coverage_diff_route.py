"""Integration test for /coverage/diff/{project_id} route."""


def test_coverage_diff_route(client, db_session, admin_headers, qa_headers):
    from app.models.analytics import CoverageReport

    proj = client.post(
        "/api/v1/projects",
        headers=admin_headers,
        json={"name": "Cov Diff", "key": "CDIF"},
    ).json()
    pid = proj["id"]

    db_session.add(CoverageReport(project_id=pid, target_path="m", line_coverage=90.0, branch_coverage=85.0, module_breakdown=[{"module": "a.py", "line_coverage": 90.0}]))
    db_session.commit()
    db_session.add(CoverageReport(project_id=pid, target_path="m", line_coverage=85.0, branch_coverage=80.0, module_breakdown=[{"module": "a.py", "line_coverage": 85.0}]))
    db_session.commit()

    resp = client.get(f"/api/v1/coverage/diff/{pid}", headers=qa_headers)
    assert resp.status_code == 200
    assert resp.json()["line_coverage_delta"] == -5.0
    assert resp.json()["has_regression"] is True
