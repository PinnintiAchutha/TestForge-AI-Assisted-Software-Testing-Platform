"""Tests for AST script validation, pytest execution, coverage.py, bug lifecycle, and PDF/CSV/Excel reports."""

from app.services.execution_engine import validate_script_safety


def test_ast_script_safety_blocks_dangerous_code():
    safe, _ = validate_script_safety("def test_ok():\n    assert 1 + 1 == 2\n")
    assert safe is True

    unsafe_sub, note_sub = validate_script_safety("import subprocess\nsubprocess.run(['ls'])\n")
    assert unsafe_sub is False
    assert "Blocked import" in note_sub

    unsafe_eval, note_eval = validate_script_safety("def test_bad():\n    eval('1+1')\n")
    assert unsafe_eval is False
    assert "eval" in note_eval


def test_execution_coverage_bugs_and_reports_flow(client, admin_headers, qa_headers):
    proj = client.post(
        "/api/v1/projects",
        headers=admin_headers,
        json={
            "name": "Sample Calc QA",
            "key": "CALC",
            "repository_path": "sample_projects/calculator_service",
        },
    ).json()
    pid = proj["id"]

    # Create safe script & failing script
    s_ok = client.post(
        "/api/v1/execution/scripts",
        headers=qa_headers,
        json={
            "project_id": pid,
            "name": "test_math_pass",
            "framework": "pytest",
            "script_content": "def test_add():\n    assert 3 + 4 == 7\n",
        },
    )
    assert s_ok.status_code == 201
    assert s_ok.json()["is_validated"] is True

    # Run script
    run = client.post(
        "/api/v1/execution/runs",
        headers=qa_headers,
        json={"project_id": pid, "name": "Script Run", "script_ids": [s_ok.json()["id"]]},
    )
    assert run.status_code == 201
    assert run.json()["status"] == "completed"
    assert run.json()["passed_tests"] == 1

    # Run real coverage.py on sample_projects/calculator_service
    cov = client.post(
        "/api/v1/coverage/analyze",
        headers=qa_headers,
        json={"project_id": pid, "target_path": "sample_projects/calculator_service"},
    )
    assert cov.status_code == 201
    assert cov.json()["line_coverage"] > 50.0
    assert cov.json()["total_statements"] > 0

    # Bug report + attachment validation
    bug = client.post(
        "/api/v1/bugs",
        headers=qa_headers,
        json={
            "project_id": pid,
            "title": "Sample bug report",
            "description": "AssertionError in compute_tax when region is invalid",
            "severity": "major",
        },
    )
    assert bug.status_code == 201
    bug_id = bug.json()["id"]

    bad_att = client.post(
        f"/api/v1/bugs/{bug_id}/attachments",
        headers=qa_headers,
        files={"file": ("malware.exe", b"MZ...", "application/octet-stream")},
    )
    assert bad_att.status_code == 400

    good_att = client.post(
        f"/api/v1/bugs/{bug_id}/attachments",
        headers=qa_headers,
        files={"file": ("trace.log", b"AssertionError: mismatch", "text/plain")},
    )
    assert good_att.status_code == 201

    # Generate PDF, CSV, Excel reports
    for fmt in ["pdf", "csv", "xlsx"]:
        rep = client.post(
            "/api/v1/reports/generate",
            headers=qa_headers,
            json={
                "project_id": pid,
                "title": f"Calc {fmt.upper()} Report",
                "report_type": "quality_scorecard",
                "report_format": fmt,
            },
        )
        assert rep.status_code == 201
        dl = client.get(f"/api/v1/reports/{rep.json()['id']}/download", headers=qa_headers)
        assert dl.status_code == 200
        assert len(dl.content) > 50

    # Admin health & stats
    health = client.get("/api/v1/admin/health", headers=admin_headers)
    assert health.status_code == 200
    assert health.json()["status"] == "healthy"
