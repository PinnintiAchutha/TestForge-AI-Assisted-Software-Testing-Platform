"""Business-day scheduler sample project avoiding weekends and holidays."""
from __future__ import annotations

from datetime import date, timedelta


def add_business_days(start: date, business_days: int, holidays: set[date] | None = None) -> date:
    """Advance forward or backward by N business days, skipping weekends and holiday dates."""
    if business_days == 0:
        return start
    holiday_set = holidays or set()
    step = 1 if business_days > 0 else -1
    remaining = abs(business_days)
    current = start

    while remaining > 0:
        current = current + timedelta(days=step)
        if current.weekday() < 5 and current not in holiday_set:
            remaining -= 1
    return current


def count_business_days(start: date, end: date, holidays: set[date] | None = None) -> int:
    """Count inclusive business days between start and end dates."""
    if end < start:
        raise ValueError("End date must be on or after start date")
    holiday_set = holidays or set()
    total = 0
    cur = start
    while cur <= end:
        if cur.weekday() < 5 and cur not in holiday_set:
            total += 1
        cur += timedelta(days=1)
    return total
