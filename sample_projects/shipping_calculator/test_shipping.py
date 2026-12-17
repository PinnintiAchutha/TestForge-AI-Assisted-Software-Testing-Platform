"""Unit tests for sample shipping_calculator."""

import pytest
from shipping import compute_shipping_cost


def test_compute_shipping_cost():
    assert compute_shipping_cost(1.5) == 5.0
    assert compute_shipping_cost(5.0, express=True) == 21.6
    assert compute_shipping_cost(12.0) == 15.0
    with pytest.raises(ValueError):
        compute_shipping_cost(0)
