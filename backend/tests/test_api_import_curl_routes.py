"""Integration tests for OpenAPI import and cURL export endpoints."""


def test_openapi_import_and_curl_export_routes(client, admin_headers, qa_headers):
    proj = client.post(
        "/api/v1/projects",
        headers=admin_headers,
        json={"name": "OpenAPI Import", "key": "OAIMP"},
    ).json()
    col = client.post(
        "/api/v1/api-testing/collections",
        headers=qa_headers,
        json={"project_id": proj["id"], "name": "Imported Col", "base_url": "http://127.0.0.1:8000"},
    ).json()

    imp = client.post(
        f"/api/v1/api-testing/collections/{col['id']}/import-openapi",
        headers=qa_headers,
        json={
            "openapi": "3.0.0",
            "paths": {"/api/v1/health": {"get": {"summary": "Health", "responses": {"200": {"description": "OK"}}}}},
        },
    )
    assert imp.status_code == 201
    req_id = imp.json()[0]["id"]

    curl = client.get(f"/api/v1/api-testing/requests/{req_id}/curl", headers=qa_headers)
    assert curl.status_code == 200
    assert "curl -X GET" in curl.json()["curl"]
