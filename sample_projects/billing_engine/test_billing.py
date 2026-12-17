"""Unit tests for sample billing_engine."""

import pytest
from billing import compute_late_fee, compute_prorated_upgrade


def test_prorated_upgrade():
    assert compute_prorated_upgrade(20.0, 50.0, 15, 30) == 15.0
    assert compute_prorated_upgrade(50.0, 20.0, 10, 30) == 0.0
    with pytest.raises(ValueError):
        compute_prorated_upgrade(10.0, 20.0, 40, 30)


def test_late_fee():
    assert compute_late_fee(100.0, 5) == 2.0
    assert compute_late_fee(100.0, 20) == 5.0
    assert compute_late_fee(100.0, 0) == 0.0
