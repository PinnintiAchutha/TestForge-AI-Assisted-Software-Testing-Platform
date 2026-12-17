"""Deterministic currency conversion sample module with precision rounding and fee support."""
from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP


RATES_TO_USD = {
    "USD": Decimal("1.0"),
    "EUR": Decimal("1.08"),
    "GBP": Decimal("1.27"),
    "INR": Decimal("0.012"),
    "JPY": Decimal("0.0065"),
}


def convert_currency(amount: float | str, source: str, target: str, fee_percent: float = 0.0) -> Decimal:
    """Convert positive amounts between supported currencies using exact Decimal arithmetic."""
    src = source.upper().strip()
    dst = target.upper().strip()
    if src not in RATES_TO_USD or dst not in RATES_TO_USD:
        raise ValueError(f"Unsupported currency pair {src}->{dst}")

    dec_amount = Decimal(str(amount))
    if dec_amount < 0:
        raise ValueError("Amount cannot be negative")
    if fee_percent < 0 or fee_percent > 20:
        raise ValueError("Fee percent must be between 0 and 20")

    usd_value = dec_amount * RATES_TO_USD[src]
    raw_target = usd_value / RATES_TO_USD[dst]
    net_target = raw_target * (Decimal("1") - (Decimal(str(fee_percent)) / Decimal("100")))
    places = Decimal("1") if dst == "JPY" else Decimal("0.01")
    return net_target.quantize(places, rounding=ROUND_HALF_UP)
