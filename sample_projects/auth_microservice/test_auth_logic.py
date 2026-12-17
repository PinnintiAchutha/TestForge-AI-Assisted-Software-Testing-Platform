"""Unit tests for sample auth_microservice."""

import hashlib
import hmac
import pytest

from auth_logic import hash_api_secret, is_account_locked, verify_hmac_token


def test_hash_api_secret():
    digest = hash_api_secret("SuperSecret@2026")
    assert len(digest) == 64
    with pytest.raises(ValueError):
        hash_api_secret("short")


def test_verify_hmac_token():
    sig = hmac.new(b"k1", b"hello", hashlib.sha256).hexdigest()
    assert verify_hmac_token("k1", "hello", sig) is True
    assert verify_hmac_token("k1", "hello", "bad") is False


def test_account_lockout_window():
    assert is_account_locked(3, 1000.0, 1010.0) is False
    assert is_account_locked(5, 1000.0, 1200.0) is True
    assert is_account_locked(5, 1000.0, 2000.0) is False
