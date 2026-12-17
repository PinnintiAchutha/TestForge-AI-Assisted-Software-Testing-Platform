"""Tests for SecurityHeadersMiddleware and RequestCorrelationMiddleware."""

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.core.security_headers import RequestCorrelationMiddleware, SecurityHeadersMiddleware


def test_security_headers_and_correlation_id():
    mini = FastAPI()
    mini.add_middleware(SecurityHeadersMiddleware)
    mini.add_middleware(RequestCorrelationMiddleware)

    @mini.get("/ping")
    def ping():
        return {"ok": True}

    with TestClient(mini) as c:
        res = c.get("/ping", headers={"X-Request-ID": "trace-abc-123"})
        assert res.status_code == 200
        assert res.headers["X-Content-Type-Options"] == "nosniff"
        assert res.headers["X-Frame-Options"] == "DENY"
        assert res.headers["Referrer-Policy"] == "strict-origin-when-cross-origin"
        assert res.headers["X-Request-ID"] == "trace-abc-123"
        assert float(res.headers["X-Process-Time-Ms"]) >= 0.0
