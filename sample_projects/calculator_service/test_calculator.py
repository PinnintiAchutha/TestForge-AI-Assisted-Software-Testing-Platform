"""Unit tests for sample calculator_service."""

import pytest
from calculator import calculate_fee, split_payment
from tax_rules import compute_tax


def test_calculate_fee_nominal():
    assert calculate_fee(1000) == 15.0


def test_calculate_fee_boundaries():
    assert calculate_fee(1) == 0.02
    assert calculate_fee(50000) == 750.0


def test_calculate_fee_invalid():
    with pytest.raises(ValueError):
        calculate_fee(0)
    with pytest.raises(ValueError):
        calculate_fee(50001)


def test_split_payment_exact():
    parts = split_payment(100.0, 3)
    assert len(parts) == 3
    assert round(sum(parts), 2) == 100.0


def test_compute_tax_us():
    assert compute_tax(100.0, "US") == 8.0
