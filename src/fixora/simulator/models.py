
"""Core data models for the Fixora simulator."""

from dataclasses import dataclass, field
from datetime import date


@dataclass(frozen=True)
class Location:
    """A synthetic locality-level geographic position."""

    latitude: float
    longitude: float

    def __post_init__(self) -> None:
        if not -90 <= self.latitude <= 90:
            raise ValueError("Latitude must be between -90 and 90.")

        if not -180 <= self.longitude <= 180:
            raise ValueError("Longitude must be between -180 and 180.")


@dataclass(frozen=True)
class Customer:
    """A synthetic customer."""

    customer_id: str
    location: Location


@dataclass(frozen=True)
class Task:
    """A service request represented in planning-day minutes."""

    task_id: str
    customer_id: str
    category_id: str
    entry_location: Location
    exit_location: Location
    service_minutes: int
    earliest_start: int
    deadline: int

    def __post_init__(self) -> None:
        if self.service_minutes < 1:
            raise ValueError("Service duration must be at least 1 minute.")

        if not 0 <= self.earliest_start < self.deadline <= 1439:
            raise ValueError(
                "Task window must be valid within planning-day minutes."
            )


@dataclass(frozen=True)
class ProviderAvailability:
    """One continuous availability interval for an ISO weekday."""

    weekday: int
    start_minute: int
    end_minute: int

    def __post_init__(self) -> None:
        if not 1 <= self.weekday <= 7:
            raise ValueError("Weekday must be between 1 and 7.")

        if not 0 <= self.start_minute < self.end_minute <= 1439:
            raise ValueError("Invalid provider availability interval.")


@dataclass
class Provider:
    """A synthetic service provider."""

    provider_id: str
    base_location: Location
    service_radius_km: float
    max_daily_minutes: int
    skills: dict[str, int] = field(default_factory=dict)
    availability: list[ProviderAvailability] = field(default_factory=list)
    rating_sum: float = 0.0
    rating_count: int = 0
    approved: bool = True

    def __post_init__(self) -> None:
        if self.service_radius_km <= 0:
            raise ValueError("Service radius must be positive.")

        if self.max_daily_minutes < 0:
            raise ValueError("Daily capacity cannot be negative.")

        if self.rating_sum < 0 or self.rating_count < 0:
            raise ValueError("Rating values cannot be negative.")

        if any(not 1 <= level <= 3 for level in self.skills.values()):
            raise ValueError("Skill levels must be between 1 and 3.")

        weekdays = [item.weekday for item in self.availability]
        if len(weekdays) != len(set(weekdays)):
            raise ValueError("Only one availability interval per weekday.")


@dataclass
class SimulationInstance:
    """A reproducible synthetic simulation instance."""

    planning_date: date
    seed: int
    customers: list[Customer]
    providers: list[Provider]
    tasks: list[Task]
    parameters: dict = field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.seed < 0:
            raise ValueError("Seed cannot be negative.")

        for objects, label, identifier in (
            (self.customers, "customer", "customer_id"),
            (self.providers, "provider", "provider_id"),
            (self.tasks, "task", "task_id"),
        ):
            ids = [getattr(item, identifier) for item in objects]
            if len(ids) != len(set(ids)):
                raise ValueError(f"Duplicate {label} IDs are not allowed.")
