"""Unit tests for log PII & secret masking helper."""

from app.core.pii_masking import redact_sensitive_text


def test_redact_sensitive_text():
    raw = "Authorization: Bearer abc.def.ghi user=qa@testforge.io password=MySecret123"
    redacted = redact_sensitive_text(raw)
    assert "abc.def.ghi" not in redacted
    assert "qa@testforge.io" not in redacted
    assert "MySecret123" not in redacted
    assert "[REDACTED]" in redacted
    assert "[EMAIL_REDACTED]" in redacted
