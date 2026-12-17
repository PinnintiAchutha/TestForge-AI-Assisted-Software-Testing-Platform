"""Unit tests for sample password_policy."""

from policy import estimate_entropy_bits, is_breached_password


def test_entropy_and_breached():
    assert estimate_entropy_bits("") == 0.0
    assert estimate_entropy_bits("StrongPass@2026") > 80.0
    assert is_breached_password("Password") is True
    assert is_breached_password("Unique@2026!") is False
