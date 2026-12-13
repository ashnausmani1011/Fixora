
"""Geographic distance and travel-time calculations."""

from math import asin, ceil, cos, radians, sin, sqrt

from fixora.simulator.models import Location

EARTH_RADIUS_KM = 6371.0


def haversine_distance(origin: Location, destination: Location) -> float:
    """Calculate straight-line distance between two locations in kilometres."""
    lat1 = radians(origin.latitude)
    lat2 = radians(destination.latitude)

    delta_lat = lat2 - lat1
    delta_lon = radians(destination.longitude - origin.longitude)

    a = (
        sin(delta_lat / 2) ** 2
        + cos(lat1) * cos(lat2) * sin(delta_lon / 2) ** 2
    )

    return 2 * EARTH_RADIUS_KM * asin(sqrt(a))


def travel_minutes(
    origin: Location,
    destination: Location,
    circuity_factor: float,
    speed_kmph: float,
) -> int:
    """Calculate directional travel time, rounded up to whole minutes."""
    if circuity_factor < 1:
        raise ValueError("Circuity factor must be at least 1.")

    if speed_kmph <= 0:
        raise ValueError("Speed must be positive.")

    distance = haversine_distance(origin, destination)
    road_distance = distance * circuity_factor

    return ceil(road_distance / speed_kmph * 60)
