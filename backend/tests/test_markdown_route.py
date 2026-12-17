"""Integration test for Markdown QA summary route."""


def test_markdown_summary_endpoint(client, admin_headers, qa_headers):
    proj = client.post(
        "/api/v1/projects",
        headers=admin_headers,
        json={"name": "MD Summary", "key": "MDSM"},
    ).json()
    resp = client.get(f"/api/v1/reports/markdown-summary?project_id={proj['id']}", headers=qa_headers)
    assert resp.status_code == 200
    assert "TestForge Quality Summary" in resp.text
    assert "MDSM" in resp.text
