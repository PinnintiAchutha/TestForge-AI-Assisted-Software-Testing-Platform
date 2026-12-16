"""Project management, test case versioning, CSV/JSON import-export, and suite tests."""


def test_project_and_test_case_lifecycle(client, admin_headers, qa_headers):
    proj_resp = client.post(
        "/api/v1/projects",
        headers=admin_headers,
        json={
            "name": "Alpha Billing",
            "key": "ALPHA",
            "description": "Billing core tests",
            "repository_path": "sample_projects/calculator_service",
        },
    )
    assert proj_resp.status_code == 201
    proj_id = proj_resp.json()["id"]

    # Create test case
    tc_resp = client.post(
        "/api/v1/test-cases",
        headers=qa_headers,
        json={
            "project_id": proj_id,
            "title": "Verify invoice tax calculation accuracy",
            "description": "Validates tax amounts across regional codes",
            "preconditions": "Invoice engine active",
            "expected_result": "Computed tax matches regional specification",
            "category": "functional",
            "test_type": "positive",
            "priority": "high",
            "severity": "critical",
            "is_automated": True,
            "steps": [
                {
                    "step_number": 1,
                    "action": "Call compute_tax(100, 'US')",
                    "test_data": "amount=100, region='US'",
                    "expected_result": "Returns 8.0",
                }
            ],
        },
    )
    assert tc_resp.status_code == 201
    tc = tc_resp.json()
    assert tc["code"] == "ALPHA-TC-001"
    assert tc["quality_score"] >= 75

    # Update creates version 2
    upd = client.patch(
        f"/api/v1/test-cases/{tc['id']}",
        headers=qa_headers,
        json={"title": "Verify invoice tax calculation accuracy v2", "change_note": "Clarified title"},
    )
    assert upd.status_code == 200
    assert upd.json()["version"] == 2

    versions = client.get(f"/api/v1/test-cases/{tc['id']}/versions", headers=qa_headers)
    assert versions.status_code == 200
    assert len(versions.json()) == 2

    # Export JSON & CSV
    exp_json = client.get(f"/api/v1/test-cases/export/{proj_id}?format=json", headers=qa_headers)
    assert exp_json.status_code == 200
    assert "ALPHA-TC-001" in exp_json.text

    exp_csv = client.get(f"/api/v1/test-cases/export/{proj_id}?format=csv", headers=qa_headers)
    assert exp_csv.status_code == 200
    assert "ALPHA-TC-001" in exp_csv.text

    # Import JSON back
    imp = client.post(
        f"/api/v1/test-cases/import/{proj_id}?format=json",
        headers=qa_headers,
        files={"file": ("cases.json", exp_json.content, "application/json")},
    )
    assert imp.status_code == 200
    assert len(imp.json()) == 1

    # Create suite
    suite = client.post(
        "/api/v1/test-suites",
        headers=qa_headers,
        json={
            "project_id": proj_id,
            "name": "Alpha Smoke Suite",
            "suite_type": "smoke",
            "test_case_ids": [tc["id"]],
        },
    )
    assert suite.status_code == 201
    assert suite.json()["test_case_count"] == 1
