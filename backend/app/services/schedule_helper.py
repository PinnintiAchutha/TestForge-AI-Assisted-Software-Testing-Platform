"""Scheduled test job interval validation and next-execution estimation helpers."""

from datetime import datetime, timedelta, timezone
from typing import List


def compute_upcoming_runs(
    start_time: datetime,
    interval_minutes: int,
    count: int = 5,
) -> List[datetime]:
    """Return the next N scheduled timestamps for a recurring interval job."""
    if interval_minutes < 1:
        raise ValueError("Interval must be at least 1 minute")
    if count < 1 or count > 50:
        raise ValueError("Count must be between 1 and 50")
    base = start_time if start_time.tzinfo else start_time.replace(tzinfo=timezone.utc)
    return [base + timedelta(minutes=interval_minutes * (i + 1)) for i in range(count)]


def format_interval_human(interval_minutes: int) -> str:
    if interval_minutes < 60:
        return f"Every {interval_minutes} min"
    if interval_minutes % 1440 == 0:
        days = interval_minutes // 1440
        return f"Every {days} day(s)"
    if interval_minutes % 60 == 0:
        hrs = interval_minutes // 60
        return f"Every {hrs} hour(s)"
    return f"Every {interval_minutes} min"
