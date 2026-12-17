from datetime import date
import pytest

from scheduler import add_business_days, count_business_days


def test_add_business_days_skips_weekend_and_holiday():
    friday = date(2026, 12, 18)
    monday_holiday = {date(2026, 12, 21)}
    assert add_business_days(friday, 1, monday_holiday) == date(2026, 12, 22)
    assert add_business_days(date(2026, 12, 21), -1) == friday


def test_count_business_days_and_validation():
    assert count_business_days(date(2026, 12, 14), date(2026, 12, 20)) == 5
    with pytest.raises(ValueError):
        count_business_days(date(2026, 12, 20), date(2026, 12, 14))
