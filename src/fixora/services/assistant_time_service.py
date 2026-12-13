
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo
from datetime import timedelta

INDIA_TZ = ZoneInfo("Asia/Kolkata")


def build_task_window(
    requested_date: str | None,
    start_time: str | None,
    end_time: str | None,
    duration_min: int = 60,
) -> tuple[datetime, datetime]:
    """Build a task window, using its service duration when no end is known."""

    if not requested_date or not start_time:
        raise ValueError("Task date and start time are required.")
    if duration_min <= 0:
        raise ValueError("Task duration must be greater than zero.")

    try:
        task_date = date.fromisoformat(requested_date)
        start_clock = time.fromisoformat(start_time)
        end_clock = time.fromisoformat(end_time) if end_time else None
    except ValueError as exc:
        raise ValueError("Invalid task date or time format.") from exc

    start = datetime.combine(task_date, start_clock, tzinfo=INDIA_TZ)

    if end_clock is not None:
        end = datetime.combine(task_date, end_clock, tzinfo=INDIA_TZ)
        if end <= start:
            raise ValueError("Task end time must be after start time.")
    else:
        end = start + timedelta(minutes=duration_min)

    return start, end