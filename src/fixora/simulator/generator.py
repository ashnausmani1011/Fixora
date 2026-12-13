
"""Reproducible synthetic instance generator for Fixora."""

import random
from dataclasses import dataclass
from datetime import date
from math import isfinite

from fixora.simulator.models import (
    Customer,
    Location,
    Provider,
    ProviderAvailability,
    SimulationInstance,
    Task,
)


@dataclass(frozen=True)
class GeneratorConfig:
    """Configurable assumptions for synthetic instance generation."""

    category_weights: tuple[tuple[str, float], ...] = (
        ("cleaning", 1.0),
        ("plumbing", 1.0),
        ("electrical", 1.0),
    )
    window_tightness: str = "moderate"
    skill_level_weights: tuple[float, float, float] = (1.0, 1.0, 1.0)
    rating_min: float = 3.5
    rating_max: float = 5.0
    shift_patterns: tuple[tuple[int, int], ...] = ((540, 1020),)
    circuity_factor: float = 1.3
    speed_kmph: float = 30.0
    area_name: str = "Panvel and Navi Mumbai"
    center_latitude: float = 19.05
    center_longitude: float = 73.05
    location_spread_degrees: float = 0.08

    def __post_init__(self) -> None:
        if not self.category_weights:
            raise ValueError("At least one category is required.")

        if any(
            not category or not isfinite(weight) or weight <= 0
            for category, weight in self.category_weights
        ):
            raise ValueError("Category weights must be positive.")

        if len({category for category, _ in self.category_weights}) != len(
            self.category_weights
        ):
            raise ValueError("Category names must be unique.")

        if self.window_tightness not in {"tight", "moderate", "wide"}:
            raise ValueError("Invalid window tightness.")

        if (
            len(self.skill_level_weights) != 3
            or any(
                not isfinite(weight) or weight < 0
                for weight in self.skill_level_weights
            )
            or sum(self.skill_level_weights) <= 0
        ):
            raise ValueError("Invalid skill-level weights.")

        if (
            not isfinite(self.rating_min)
            or not isfinite(self.rating_max)
            or not 1 <= self.rating_min <= self.rating_max <= 5
        ):
            raise ValueError("Rating range must be within 1 to 5.")

        if not self.shift_patterns:
            raise ValueError("At least one shift pattern is required.")

        for start, end in self.shift_patterns:
            if not 0 <= start < end <= 1439:
                raise ValueError("Invalid shift pattern.")

        if (
            not isfinite(self.circuity_factor)
            or self.circuity_factor < 1
        ):
            raise ValueError("Circuity factor must be at least 1.")

        if not isfinite(self.speed_kmph) or self.speed_kmph <= 0:
            raise ValueError("Speed must be positive.")

        if not isinstance(self.area_name, str) or not self.area_name.strip():
            raise ValueError("Area name cannot be empty.")

        if (
            not isfinite(self.center_latitude)
            or not -90 <= self.center_latitude <= 90
        ):
            raise ValueError("Center latitude must be between -90 and 90.")

        if (
            not isfinite(self.center_longitude)
            or not -180 <= self.center_longitude <= 180
        ):
            raise ValueError("Center longitude must be between -180 and 180.")

        if (
            not isfinite(self.location_spread_degrees)
            or self.location_spread_degrees <= 0
        ):
            raise ValueError("Location spread must be positive.")

        if (
            self.center_latitude - self.location_spread_degrees < -90
            or self.center_latitude + self.location_spread_degrees > 90
            or self.center_longitude - self.location_spread_degrees < -180
            or self.center_longitude + self.location_spread_degrees > 180
        ):
            raise ValueError("Location spread exceeds geographic boundaries.")


def generate_instance(
    planning_date: date,
    seed: int,
    customer_count: int = 10,
    provider_count: int = 5,
    task_count: int = 8,
    config: GeneratorConfig | None = None,
) -> SimulationInstance:
    """Generate a reproducible simulation instance."""

    if min(customer_count, provider_count, task_count) < 1:
        raise ValueError("All entity counts must be at least 1.")

    if task_count > customer_count:
        raise ValueError("Task count cannot exceed customer count.")

    if seed < 0:
        raise ValueError("Seed cannot be negative.")

    config = config or GeneratorConfig()
    rng = random.Random(seed)

    center_latitude = config.center_latitude
    center_longitude = config.center_longitude
    spread = config.location_spread_degrees

    def random_location() -> Location:
        return Location(
            latitude=rng.uniform(
                center_latitude - spread,
                center_latitude + spread,
            ),
            longitude=rng.uniform(
                center_longitude - spread,
                center_longitude + spread,
            ),
        )

    customers = [
        Customer(
            customer_id=f"C{i + 1:03d}",
            location=random_location(),
        )
        for i in range(customer_count)
    ]

    providers = []

    for i in range(provider_count):
        start, end = rng.choice(config.shift_patterns)

        rating_count = rng.randint(5, 50)
        average_rating = round(
            rng.uniform(config.rating_min, config.rating_max),
            2,
        )

        providers.append(
            Provider(
                provider_id=f"P{i + 1:03d}",
                base_location=random_location(),
                service_radius_km=20.0,
                max_daily_minutes=480,
                skills={
                    category: rng.choices(
                        [1, 2, 3],
                        weights=config.skill_level_weights,
                        k=1,
                    )[0]
                    for category, _ in config.category_weights
                },
                availability=[
                    ProviderAvailability(
                        weekday=planning_date.isoweekday(),
                        start_minute=start,
                        end_minute=end,
                    )
                ],
                rating_sum=average_rating * rating_count,
                rating_count=rating_count,
                approved=True,
            )
        )

    selected_customers = rng.sample(customers, task_count)
    categories = [item[0] for item in config.category_weights]
    category_weights = [item[1] for item in config.category_weights]

    slack_ranges = {
        "tight": (0, 30),
        "moderate": (31, 120),
        "wide": (121, 240),
    }

    minimum_slack, maximum_slack = slack_ranges[config.window_tightness]

    tasks = []

    for i, customer in enumerate(selected_customers):
        entry_location = customer.location

        exit_location = Location(
            latitude=entry_location.latitude
            + rng.uniform(-0.002, 0.002),
            longitude=entry_location.longitude
            + rng.uniform(-0.002, 0.002),
        )

        service_minutes = rng.choice((30, 45, 60, 90))

        earliest_start = rng.randint(
            540,
            1020 - service_minutes - minimum_slack,
        )

        available_slack = min(
            maximum_slack,
            1020 - earliest_start - service_minutes,
        )

        slack = rng.randint(minimum_slack, available_slack)

        tasks.append(
            Task(
                task_id=f"T{i + 1:03d}",
                customer_id=customer.customer_id,
                category_id=rng.choices(
                    categories,
                    weights=category_weights,
                    k=1,
                )[0],
                entry_location=entry_location,
                exit_location=exit_location,
                service_minutes=service_minutes,
                earliest_start=earliest_start,
                deadline=earliest_start + service_minutes + slack,
            )
        )

    parameters = {
        "customer_count": customer_count,
        "provider_count": provider_count,
        "task_count": task_count,
        "area": config.area_name,
        "center_latitude": config.center_latitude,
        "center_longitude": config.center_longitude,
        "location_spread_degrees": config.location_spread_degrees,
        "category_weights": dict(config.category_weights),
        "window_tightness": config.window_tightness,
        "skill_level_weights": config.skill_level_weights,
        "rating_min": config.rating_min,
        "rating_max": config.rating_max,
        "shift_patterns": config.shift_patterns,
        "circuity_factor": config.circuity_factor,
        "speed_kmph": config.speed_kmph,
    }

    return SimulationInstance(
        planning_date=planning_date,
        seed=seed,
        customers=customers,
        providers=providers,
        tasks=tasks,
        parameters=parameters,
    )
