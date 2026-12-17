"""Unit tests for scheduled job interval utilities."""

from datetime import datetime, timezone
import pytest

from app.services.schedule_helper import compute_upcoming_runs, format_interval_human


def test_compute_upcoming_runs_and_formatting():
    t0 = datetime(2026, 12, 17, 10, 0, tzinfo=timezone.utc)
    upcoming = compute_upcoming_runs(t0, 30, count=3)
    assert len(upcoming) == 3
    assert upcoming[0] == datetime(2026, 12, 17, 10, 30, tzinfo=timezone.utc)
    assert upcoming[2] == datetime(2026, 12, 17, 11, 30, tzinfo=timezone.utc)

    assert format_interval_human(15) == "Every 15 min"
    assert format_interval_human(120) == "Every 2 hour(s)"
    assert format_interval_human(1440) == "Every 1 day(s)"

    with pytest.raises(ValueError):
        compute_upcoming_runs(t0, 0)
