"""Unit tests for sample url_shortener."""

import pytest
from shortener import encode_base62, is_safe_redirect_url


def test_encode_base62_and_url_check():
    assert encode_base62(0) == "0"
    assert encode_base62(62) == "10"
    assert is_safe_redirect_url("https://testforge.io") is True
    assert is_safe_redirect_url("javascript:alert(1)") is False
    with pytest.raises(ValueError):
        encode_base62(-1)
