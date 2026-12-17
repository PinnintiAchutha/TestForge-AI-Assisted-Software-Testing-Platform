from decimal import Decimal
import pytest

from converter import convert_currency


def test_convert_usd_to_eur_and_jpy():
    assert convert_currency(108, "USD", "EUR") == Decimal("100.00")
    assert convert_currency(10, "USD", "JPY") == Decimal("1538")


def test_convert_with_fee_and_errors():
    assert convert_currency("100.00", "USD", "USD", fee_percent=2.5) == Decimal("97.50")
    with pytest.raises(ValueError):
        convert_currency(-5, "USD", "EUR")
    with pytest.raises(ValueError):
        convert_currency(10, "USD", "XYZ")
