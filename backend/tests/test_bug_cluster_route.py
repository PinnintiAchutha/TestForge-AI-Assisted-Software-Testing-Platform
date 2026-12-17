"""Integration test for /ai/bug-clusters/{project_id} route."""


def test_bug_cluster_route(client, admin_headers, qa_headers):
    proj = client.post(
        "/api/v1/projects",
        headers=admin_headers,
        json={"name": "Cluster App", "key": "CLST"},
    ).json()
    for title in ["Timeout on payment webhook call", "Payment webhook call timeout error"]:
        client.post(
            "/api/v1/bugs",
            headers=qa_headers,
            json={"project_id": proj["id"], "title": title, "description": "Webhook request timed out after 5s"},
        )
    resp = client.get(f"/api/v1/ai/bug-clusters/{proj['id']}", headers=qa_headers)
    assert resp.status_code == 200
    assert resp.json()["cluster_count"] == 1
