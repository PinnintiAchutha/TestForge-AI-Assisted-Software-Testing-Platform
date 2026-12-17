"""Unit tests for OpenAPI 3.x specification importer."""

from app.services.openapi_import_service import parse_openapi_to_requests


def test_parse_openapi_to_requests():
    spec = {
        "openapi": "3.0.0",
        "paths": {
            "/api/v1/health": {"get": {"summary": "Health Check", "responses": {"200": {"description": "OK"}}}},
            "/api/v1/projects": {"post": {"operationId": "create_project", "responses": {"201": {"description": "Created"}}}},
        },
    }
    reqs = parse_openapi_to_requests(spec, collection_id=5)
    assert len(reqs) == 2
    assert reqs[0]["method"] == "GET"
    assert reqs[0]["expected_status"] == 200
    assert reqs[1]["method"] == "POST"
    assert reqs[1]["expected_status"] == 201
