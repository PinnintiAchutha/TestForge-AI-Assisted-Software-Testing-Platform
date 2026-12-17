"""Unit tests for sample inventory_service."""

import pytest
from inventory import compute_reorder_quantity, validate_sku


def test_validate_sku():
    assert validate_sku("FIN-10293") is True
    assert validate_sku("bad_sku") is False


def test_compute_reorder_quantity():
    assert compute_reorder_quantity(5, 10, 50) == 45
    assert compute_reorder_quantity(15, 10, 50) == 0
    with pytest.raises(ValueError):
        compute_reorder_quantity(-1, 10, 50)
