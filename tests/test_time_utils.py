
"""Tests for shared time and availability utilities."""

import pytest

from fixora.algorithms.time_utils import shift_for
from fixora.simulator.models import (
    Location,
    Provider,
    ProviderAvailability,
)


@pytest.fixture
def sample_location():
    return Location(latitude=19.0330, longitude=73.0297)


def test_shift_for_returns_correct_shift(sample_location):
    provider = Provider(
        provider_id="P001",
        base_location=sample_location,
        service_radius_km=10,
        max_daily_minutes=480,
        availability=[
            ProviderAvailability(weekday=1, start_minute=540, end_minute=1020)
        ],
    )

    shift = shift_for(provider, 1)

    assert shift is not None
    assert shift.start_minute == 540
    assert shift.end_minute == 1020
    assert shift.capacity_minutes == 480


def test_shift_for_caps_capacity_at_shift_duration(sample_location):
    provider = Provider(
        provider_id="P001",
        base_location=sample_location,
        service_radius_km=10,
        max_daily_minutes=600,
        availability=[
            ProviderAvailability(weekday=1, start_minute=540, end_minute=1020)
        ],
    )

    shift = shift_for(provider, 1)

    assert shift is not None
    assert shift.capacity_minutes == 480


def test_shift_for_returns_none_when_unavailable(sample_location):
    provider = Provider(
        provider_id="P001",
        base_location=sample_location,
        service_radius_km=10,
        max_daily_minutes=480,
        availability=[],
    )

    assert shift_for(provider, 1) is None


@pytest.mark.parametrize("weekday", [0, 8, -1])
def test_shift_for_rejects_invalid_weekday(sample_location, weekday):
    provider = Provider(
        provider_id="P001",
        base_location=sample_location,
        service_radius_km=10,
        max_daily_minutes=480,
    )

    with pytest.raises(ValueError):
        shift_for(provider, weekday)
