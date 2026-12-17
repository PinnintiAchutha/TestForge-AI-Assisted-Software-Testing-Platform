"""Unit tests for password strength and core input validators."""

from app.core.validators import (
    normalize_project_key,
    sanitize_safe_filename,
    validate_password_strength,
)


def test_password_strength_policy():
    ok, issues = validate_password_strength("StrongPass@2026")
    assert ok is True
    assert issues == []

    weak_ok, weak_issues = validate_password_strength("abc")
    assert weak_ok is False
    assert len(weak_issues) >= 3

    no_special_ok, no_special_issues = validate_password_strength("AllAlpha123")
    assert no_special_ok is False
    assert any("special character" in msg for msg in no_special_issues)


def test_key_and_filename_sanitizers():
    assert normalize_project_key(" fin-core 01! ") == "FIN-CORE01"
    assert sanitize_safe_filename("../../etc/passwd\x00.txt") == "passwd.txt"
    assert sanitize_safe_filename("..") == "attachment.bin"
