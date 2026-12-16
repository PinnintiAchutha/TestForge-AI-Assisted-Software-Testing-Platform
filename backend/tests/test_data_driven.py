"""Tests for synthetic data generation, CSV/JSON/Excel import-export, validation, and parameterized execution."""


def test_synthetic_generator_export_import_and_parameterized_run(client, admin_headers, qa_headers):
    proj = client.post(
        "/api/v1/projects",
        headers=admin_headers,
        json={"name": "DDT Suite", "key": "DDT"},
    ).json()
    pid = proj["id"]

    # 1. Generate synthetic dataset (nominal + boundary + invalid_edge)
    gen = client.post(
        "/api/v1/data-driven/datasets/generate-synthetic",
        headers=qa_headers,
        json={
            "project_id": pid,
            "name": "Amount Matrix",
            "fields": [
                {"name": "amount", "field_type": "integer", "required": True, "min_value": 1, "max_value": 100},
                {"name": "email", "field_type": "email", "required": True},
            ],
            "nominal_count": 3,
            "include_boundary": True,
            "include_invalid_edge": True,
            "save_dataset": True,
        },
    )
    assert gen.status_code == 200
    ds_id = gen.json()["dataset_id"]
    assert gen.json()["row_count"] >= 10
    assert gen.json()["validation_summary"]["invalid_rows"] > 0  # invalid/edge rows caught by validator

    # 2. Export CSV & Excel, re-import Excel
    for fmt in ["csv", "json", "xlsx"]:
        exp = client.get(f"/api/v1/data-driven/datasets/{ds_id}/export?format={fmt}", headers=qa_headers)
        assert exp.status_code == 200
        assert len(exp.content) > 20

    xlsx_bytes = client.get(f"/api/v1/data-driven/datasets/{ds_id}/export?format=xlsx", headers=qa_headers).content
    imp = client.post(
        f"/api/v1/data-driven/datasets/import/{pid}?name=ReimportedXlsx&format=xlsx",
        headers=qa_headers,
        files={"file": ("matrix.xlsx", xlsx_bytes, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
    )
    assert imp.status_code == 201
    assert imp.json()["row_count"] == gen.json()["row_count"]

    # 3. Parameterized run reading TESTFORGE_ROW_JSON
    script = client.post(
        "/api/v1/execution/scripts",
        headers=qa_headers,
        json={
            "project_id": pid,
            "name": "test_amount_param",
            "framework": "pytest",
            "script_content": (
                "import json, os\n"
                "def test_row_valid_amount():\n"
                "    row = json.loads(os.environ['TESTFORGE_ROW_JSON'])\n"
                "    amt = row['amount']\n"
                "    assert isinstance(amt, int) and 1 <= amt <= 100\n"
            ),
        },
    ).json()

    prun = client.post(
        "/api/v1/data-driven/parameterized-runs/execute",
        headers=qa_headers,
        json={
            "project_id": pid,
            "dataset_id": ds_id,
            "test_script_id": script["id"],
            "name": "Amount Validation Matrix",
            "max_rows": 6,
        },
    )
    assert prun.status_code == 201
    data = prun.json()
    assert data["total_rows"] == 6
    assert data["passed_rows"] >= 3
    assert data["failed_rows"] >= 1
