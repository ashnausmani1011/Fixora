
from datetime import timedelta

import pytest

from fixora.services.assistant_time_service import (
    INDIA_TZ,
    build_task_window,
)


def test_builds_timezone_aware_task_window():
    start, end = build_task_window(
        "2026-11-17",
        "10:00",
        "12:00",
    )

    assert start.hour == 10
    assert end.hour == 12
    assert start.tzinfo == INDIA_TZ
    assert end.tzinfo == INDIA_TZ
    assert start.utcoffset() == timedelta(hours=5, minutes=30)
    assert end > start


@pytest.mark.parametrize(
    ("requested_date", "start_time", "end_time"),
    [
        (None, "10:00", "12:00"),
        ("2026-11-17", None, "12:00"),
    ],
)
def test_rejects_missing_task_window_fields(
    requested_date, start_time, end_time
):
    with pytest.raises(ValueError, match="required"):
        build_task_window(requested_date, start_time, end_time)


def test_rejects_invalid_date():
    with pytest.raises(ValueError, match="Invalid"):
        build_task_window("invalid-date", "10:00", "12:00")


def test_rejects_invalid_start_time():
    with pytest.raises(ValueError, match="Invalid"):
        build_task_window("2026-11-17", "invalid-time", "12:00")


def test_rejects_invalid_end_time():
    with pytest.raises(ValueError, match="Invalid"):
        build_task_window("2026-11-17", "10:00", "invalid-time")


def test_rejects_equal_start_and_end_times():
    with pytest.raises(ValueError, match="after"):
        build_task_window("2026-11-17", "10:00", "10:00")


def test_rejects_end_time_before_start_time():
    with pytest.raises(ValueError, match="after"):
        build_task_window("2026-11-17", "12:00", "10:00")

def test_builds_task_window_without_end_time():
    start, end = build_task_window(
        "2026-11-17",
        "10:00",
        None,
    )

    assert start.hour == 10
    assert end.hour == 11