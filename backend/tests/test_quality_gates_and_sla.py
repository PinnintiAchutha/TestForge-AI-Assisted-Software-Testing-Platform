"""Tests for release quality gates, bug SLA & MTTR analytics, bulk triage, and team workload."""


def test_quality_gate_sla_bulk_triage_and_workload(client, admin_headers, qa_headers):
    proj = client.post(
        "/api/v1/projects",
        headers=admin_headers,
        json={"name": "Release Governance", "key": "GOV"},
    ).json()
    pid = proj["id"]

    # Create two bugs
    b1 = client.post(
        "/api/v1/bugs",
        headers=qa_headers,
        json={
            "project_id": pid,
            "title": "Blocker login crash",
            "description": "Unhandled exception on login",
            "severity": "blocker",
        },
    ).json()
    b2 = client.post(
        "/api/v1/bugs",
        headers=qa_headers,
        json={
            "project_id": pid,
            "title": "Minor typo in label",
            "description": "Typo on settings tab",
            "severity": "minor",
        },
    ).json()

    gate_fail = client.post(f"/api/v1/quality-gates/evaluate/{pid}", headers=qa_headers)
    assert gate_fail.status_code == 200
    assert gate_fail.json()["verdict"] == "FAILED"  # open blocker violates max_open_blockers=0

    # Bulk triage b1 to resolved
    triage = client.post(
        "/api/v1/quality-gates/bugs/bulk-triage",
        headers=qa_headers,
        json={"bug_ids": [b1["id"], b2["id"]], "status": "resolved", "note": "Fixed in hotfix"},
    )
    assert triage.status_code == 200
    assert triage.json()["updated_count"] == 2

    sla = client.get(f"/api/v1/quality-gates/bug-sla/{pid}", headers=qa_headers)
    assert sla.status_code == 200
    assert sla.json()["resolved_bugs"] == 2
    assert sla.json()["open_bugs"] == 0

    workload = client.get(f"/api/v1/quality-gates/team-workload/{pid}", headers=qa_headers)
    assert workload.status_code == 200
    assert len(workload.json()) >= 1
