"""Unit tests for password strength and core input validators."""

from app.core.validators import validate_password_strength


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
