"""Unit tests for TF-IDF bug clustering service."""

from app.ai.bug_clustering_service import group_similar_bugs


def test_group_similar_bugs():
    bugs = [
        {"id": 1, "title": "JWT token signature failure", "description": "Invalid JWT signature on refresh"},
        {"id": 2, "title": "JWT signature error on refresh", "description": "Token refresh raises invalid signature"},
        {"id": 3, "title": "CSV export missing header", "description": "Export file omits column titles"},
    ]
    clusters = group_similar_bugs(bugs, threshold=0.4)
    assert len(clusters) == 2
    assert clusters[0]["bug_count"] == 2
