from datetime import date, datetime, timezone

from backend.services import APP_TIMEZONE, _month_bounds_utc


def test_month_bounds_use_previous_moscow_calendar_month():
    start, end = _month_bounds_utc(date(2026, 12, 13))

    assert start == datetime(2026, 11, 1, 0, 0, tzinfo=APP_TIMEZONE).astimezone(timezone.utc)
    assert end == datetime(2026, 12, 1, 0, 0, tzinfo=APP_TIMEZONE).astimezone(timezone.utc)


def test_month_bounds_handle_january_and_leap_february():
    jan_start, jan_end = _month_bounds_utc(date(2027, 1, 15))
    feb_start, feb_end = _month_bounds_utc(date(2024, 3, 1))

    assert jan_start == datetime(2026, 12, 1, 0, 0, tzinfo=APP_TIMEZONE).astimezone(timezone.utc)
    assert jan_end == datetime(2027, 1, 1, 0, 0, tzinfo=APP_TIMEZONE).astimezone(timezone.utc)
    assert feb_start == datetime(2024, 2, 1, 0, 0, tzinfo=APP_TIMEZONE).astimezone(timezone.utc)
    assert feb_end == datetime(2024, 3, 1, 0, 0, tzinfo=APP_TIMEZONE).astimezone(timezone.utc)
