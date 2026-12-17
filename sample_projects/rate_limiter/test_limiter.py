"""Unit tests for sample TokenBucket rate limiter."""

import pytest
from limiter import TokenBucket


def test_token_bucket_consume_and_refill():
    tb = TokenBucket(capacity=2, refill_per_second=1.0)
    assert tb.allow(10.0) is True
    assert tb.allow(10.0) is True
    assert tb.allow(10.0) is False
    assert tb.allow(11.5) is True

    with pytest.raises(ValueError):
        TokenBucket(0, 1.0)
