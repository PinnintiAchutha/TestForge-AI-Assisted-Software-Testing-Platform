"""Unit tests for sample ecommerce_api."""

import pytest
from promo import apply_promo_discount, reserve_stock


def test_apply_promo_standard():
    assert apply_promo_discount(200.0, 20.0) == 160.0


def test_apply_promo_vip():
    assert apply_promo_discount(100.0, 40.0, vip_member=True) == 55.0


def test_apply_promo_invalid():
    with pytest.raises(ValueError):
        apply_promo_discount(100.0, 50.0)


def test_reserve_stock():
    assert reserve_stock(10, 4) == 6
    with pytest.raises(ValueError):
        reserve_stock(2, 5)
