"""Integration tests for AI clarity and duplicate scanner API endpoints."""


def test_ai_clarity_and_duplicate_routes(client, admin_headers, qa_headers):
    clarity = client.post(
        "/api/v1/ai/analyze-clarity",
        headers=qa_headers,
        json={"requirement_text": "The system must return HTTP 403 within 200 ms for unauthorized users."},
    )
    assert clarity.status_code == 200
    assert clarity.json()["clarity_score"] >= 80.0

    proj = client.post(
        "/api/v1/projects",
        headers=admin_headers,
        json={"name": "Dup Scan API", "key": "DUPAPI"},
    ).json()

    for _ in range(2):
        client.post(
            "/api/v1/test-cases",
            headers=qa_headers,
            json={
                "project_id": proj["id"],
                "title": "Verify password reset email token expiration",
                "description": "Expired token must return 400 error",
                "expected_result": "Reset rejected with 400",
            },
        )

    dups = client.get(f"/api/v1/ai/duplicates/{proj['id']}", headers=qa_headers)
    assert dups.status_code == 200
    assert dups.json()["duplicate_pair_count"] == 1
