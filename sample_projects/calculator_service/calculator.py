"""Sample financial calculator and tax rules module for TestForge execution & coverage."""

from decimal import Decimal, ROUND_HALF_UP


def calculate_fee(amount: float, rate: float = 0.015) -> float:
    """Calculate transaction fee using exact Decimal rounding."""
    if amount <= 0 or amount > 50000:
        raise ValueError("Transfer amount must be between 0 (exclusive) and 50000")
    if rate < 0 or rate > 0.25:
        raise ValueError("Fee rate must be between 0 and 0.25")
    result = (Decimal(str(amount)) * Decimal(str(rate))).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return float(result)


def split_payment(total: float, parts: int) -> list[float]:
    """Split a payment cleanly across N parts without losing cents."""
    if total <= 0:
        raise ValueError("Total must be positive")
    if parts < 1 or parts > 24:
        raise ValueError("Parts must be between 1 and 24")
    base = round(total / parts, 2)
    allocations = [base] * parts
    diff = round(total - sum(allocations), 2)
    allocations[0] = round(allocations[0] + diff, 2)
    return allocations
