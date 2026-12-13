
"""Tests for geographic distance and travel-time calculations."""

import pytest

from fixora.algorithms.geo import haversine_distance, travel_minutes
from fixora.simulator.models import Location


def test_same_location_has_zero_distance():
    location = Location(latitude=19.0330, longitude=73.0297)

    assert haversine_distance(location, location) == 0.0


def test_different_locations_have_positive_distance():
    panvel = Location(latitude=18.9894, longitude=73.1175)
    vashi = Location(latitude=19.0771, longitude=72.9986)

    distance = haversine_distance(panvel, vashi)

    assert distance > 0


def test_distance_is_symmetric():
    location_a = Location(latitude=18.9894, longitude=73.1175)
    location_b = Location(latitude=19.0771, longitude=72.9986)

    assert haversine_distance(location_a, location_b) == pytest.approx(
        haversine_distance(location_b, location_a)
    )


def test_travel_time_rounds_up():
    origin = Location(latitude=19.0330, longitude=73.0297)
    destination = Location(latitude=19.0340, longitude=73.0297)

    minutes = travel_minutes(
        origin,
        destination,
        circuity_factor=1.2,
        speed_kmph=30,
    )

    assert isinstance(minutes, int)
    assert minutes >= 1


def test_same_location_has_zero_travel_time():
    location = Location(latitude=19.0330, longitude=73.0297)

    assert travel_minutes(location, location, 1.2, 30) == 0


@pytest.mark.parametrize(
    "circuity_factor, speed_kmph",
    [(0.9, 30), (1.2, 0), (1.2, -10)],
)
def test_invalid_travel_parameters_are_rejected(
    circuity_factor, speed_kmph
):
    location = Location(latitude=19.0330, longitude=73.0297)

    with pytest.raises(ValueError):
        travel_minutes(location, location, circuity_factor, speed_kmph)
