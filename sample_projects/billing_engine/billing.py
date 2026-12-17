"""Sample subscription billing engine for TestForge execution & coverage."""


def compute_prorated_upgrade(old_price: float, new_price: float, days_remaining: int, cycle_days: int = 30) -> float:
    if old_price < 0 or new_price < 0 or cycle_days <= 0:
        raise ValueError("Invalid billing inputs")
    if days_remaining < 0 or days_remaining > cycle_days:
        raise ValueError("days_remaining out of billing cycle")
    delta = new_price - old_price
    if delta <= 0:
        return 0.0
    return round(delta * (days_remaining / cycle_days), 2)


def compute_late_fee(balance: float, days_overdue: int) -> float:
    if balance <= 0 or days_overdue <= 0:
        return 0.0
    rate = 0.02 if days_overdue <= 15 else 0.05
    return round(balance * rate, 2)
