"""Deterministic privacy-preserving anonymizer for test data fixtures and exported datasets."""
from __future__ import annotations

import hashlib
import re
from typing import Any


EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
PHONE_RE = re.compile(r"^\+?[\d\s\-\(\)]{7,18}$")
SENSITIVE_KEY_HINTS = ("email", "phone", "mobile", "ssn", "password", "secret", "token", "address", "card")


def _pseudonym(value: str, salt: str = "testforge") -> str:
    return hashlib.sha256(f"{salt}:{value}".encode("utf-8")).hexdigest()[:8]


def anonymize_value(key: str, value: Any, salt: str = "testforge") -> Any:
    """Anonymize PII-like strings deterministically while preserving format shape."""
    if not isinstance(value, str):
        return value

    lower_key = (key or "").lower()
    stripped = value.strip()
    if not stripped:
        return value

    if EMAIL_RE.match(stripped) or "email" in lower_key:
        tag = _pseudonym(stripped, salt)
        return f"user_{tag}@example.test"

    if any(h in lower_key for h in ("password", "secret", "token", "ssn", "card")):
        return f"anon_{_pseudonym(stripped, salt)}"

    if PHONE_RE.match(stripped) and sum(c.isdigit() for c in stripped) >= 7:
        tag = str(int(_pseudonym(stripped, salt), 16) % 10000).zfill(4)
        return f"+1-555-01{tag[:2]}-{tag[2:]}"

    if any(h in lower_key for h in SENSITIVE_KEY_HINTS):
        return f"masked_{_pseudonym(stripped, salt)}"

    return value


def anonymize_records(records: list[dict[str, Any]], salt: str = "testforge") -> list[dict[str, Any]]:
    """Return a deep-anonymized copy of a list of row dictionaries."""
    out: list[dict[str, Any]] = []
    for row in records:
        if not isinstance(row, dict):
            continue
        out.append({k: anonymize_value(k, v, salt=salt) for k, v in row.items()})
    return out
