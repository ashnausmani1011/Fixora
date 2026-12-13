from datetime import datetime
from uuid import uuid4

import pytest
from pydantic import ValidationError

from fixora.api.schemas import TaskCreateRequest


def valid_task_payload():
    return {
        "category_id": uuid4(),
        "raw_text": "Need a plumber",
        "language": "en",
        "pickup_locality": "Churchgate",
        "pickup_lat": 18.9322,
        "pickup_lng": 72.8264,
        "window_start": datetime.fromisoformat("2026-11-16T10:00:00+05:30"),
        "window_end": datetime.fromisoformat("2026-11-16T12:00:00+05:30"),
        "duration_min": 60,
    }


def test_valid_task_request_is_accepted():
    task = TaskCreateRequest(**valid_task_payload())

    assert task.raw_text == "Need a plumber"
    assert task.duration_min == 60


def test_invalid_pickup_coordinates_are_rejected():
    payload = valid_task_payload()
    payload["pickup_lat"] = 95

    with pytest.raises(ValidationError):
        TaskCreateRequest(**payload)


def test_timezone_naive_window_is_rejected():
    payload = valid_task_payload()
    payload["window_start"] = datetime(2026, 11, 16, 10, 0)

    with pytest.raises(ValidationError, match="timezone"):
        TaskCreateRequest(**payload)


def test_cross_midnight_task_is_rejected():
    payload = valid_task_payload()
    payload["window_start"] = datetime.fromisoformat(
        "2026-11-16T23:00:00+05:30"
    )
    payload["window_end"] = datetime.fromisoformat(
        "2026-11-17T01:00:00+05:30"
    )

    with pytest.raises(ValidationError, match="cross midnight"):
        TaskCreateRequest(**payload)


def test_partial_dropoff_coordinates_are_rejected():
    payload = valid_task_payload()
    payload["dropoff_locality"] = "Marine Drive"
    payload["dropoff_lat"] = 18.943
    payload["dropoff_lng"] = None

    with pytest.raises(ValidationError, match="Both drop-off"):
        TaskCreateRequest(**payload)
