
"""Shared planning-time and provider-availability utilities."""

from dataclasses import dataclass

from fixora.simulator.models import Provider, ProviderAvailability


@dataclass(frozen=True)
class ProviderShift:
    """Provider's availability and capacity for one planning day."""

    start_minute: int
    end_minute: int
    capacity_minutes: int


def shift_for(
    provider: Provider,
    weekday: int,
) -> ProviderShift | None:
    """Return the provider's shift for an ISO weekday.

    A missing availability record means the provider is unavailable.
    """
    if not 1 <= weekday <= 7:
        raise ValueError("Weekday must be between 1 and 7.")

    availability: ProviderAvailability | None = next(
        (
            item
            for item in provider.availability
            if item.weekday == weekday
        ),
        None,
    )

    if availability is None:
        return None

    capacity = min(
        provider.max_daily_minutes,
        availability.end_minute - availability.start_minute,
    )

    return ProviderShift(
        start_minute=availability.start_minute,
        end_minute=availability.end_minute,
        capacity_minutes=capacity,
    )
