"""Integration test for /notifications/digest endpoint."""


def test_notifications_digest_route(client, qa_headers):
    resp = client.get("/api/v1/notifications/digest", headers=qa_headers)
    assert resp.status_code == 200
    assert "unread_count" in resp.json()
    assert "unread_by_category" in resp.json()
