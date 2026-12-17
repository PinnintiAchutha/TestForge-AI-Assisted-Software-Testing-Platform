"""Unit tests for cURL export generator."""

from app.services.curl_export_service import build_curl_command


def test_build_curl_command():
    cmd = build_curl_command(
        method="POST",
        url="http://127.0.0.1:8000/api/v1/auth/login",
        headers={"Accept": "application/json"},
        query_params={"verbose": "1"},
        body_json={"email": "qa@testforge.io"},
    )
    assert "curl -X POST" in cmd
    assert "verbose=1" in cmd
    assert "Accept: application/json" in cmd
    assert "qa@testforge.io" in cmd
