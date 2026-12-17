"""PII and secret redaction utilities for test execution console logs and exported reports."""

import re


def redact_sensitive_text(raw: str) -> str:
    """Mask emails, bearer JWTs, and API secret patterns from log output."""
    if not raw:
        return raw
    masked = re.sub(r"Bearer\s+[A-Za-z0-9\-._~+/]+=*", "Bearer [REDACTED]", raw, flags=re.IGNORECASE)
    masked = re.sub(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", "[EMAIL_REDACTED]", masked)
    masked = re.sub(r"(?i)(password|secret|api_key|token)\s*[:=]\s*['\"]?[^\s'\"]+", r"\1=[REDACTED]", masked)
    return masked
