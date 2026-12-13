
"""Reproducible baseline evaluators for F2 provider matching."""

import random

from fixora.algorithms.feasibility import (
    RouteCheckResult,
    check_route_feasibility,
)
from fixora.algorithms.geo import haversine_distance
from fixora.algorithms.time_utils import shift_for
from fixora.simulator.models import Provider, SimulationInstance, Task

RATING_PRIOR_MEAN = 3.5
RATING_PRIOR_COUNT = 5


def _adjusted_rating(provider: Provider) -> float:
    """Calculate Bayesian-adjusted provider rating."""
    return (
        RATING_PRIOR_MEAN * RATING_PRIOR_COUNT
        + provider.rating_sum
    ) / (
        RATING_PRIOR_COUNT + provider.rating_count
    )


def _evaluate_f2_baseline(
    instance: SimulationInstance,
    strategy: str,
) -> list[RouteCheckResult]:
    """Assign tasks using a selected F2 baseline strategy."""

    if strategy not in {"random", "nearest", "highest_rated"}:
        raise ValueError("Unknown F2 baseline strategy.")

    routes: dict[str, list[Task]] = {
        provider.provider_id: []
        for provider in instance.providers
    }

    weekday = instance.planning_date.isoweekday()
    circuity_factor = instance.parameters["circuity_factor"]
    speed_kmph = instance.parameters["speed_kmph"]
    rng = random.Random(instance.seed)

    for task in sorted(
        instance.tasks,
        key=lambda item: (item.deadline, item.earliest_start),
    ):
        candidates = []

        for provider_index, provider in enumerate(instance.providers):
            if not provider.approved:
                continue

            if provider.skills.get(task.category_id, 0) < 1:
                continue

            distance = haversine_distance(
                provider.base_location,
                task.entry_location,
            )

            if distance > provider.service_radius_km:
                continue

            shift = shift_for(provider, weekday)

            if shift is None or shift.capacity_minutes <= 0:
                continue

            candidate_route = [
                *routes[provider.provider_id],
                task,
            ]

            feasibility = check_route_feasibility(
                provider=provider,
                route=candidate_route,
                weekday=weekday,
                circuity_factor=circuity_factor,
                speed_kmph=speed_kmph,
            )

            if not feasibility.feasible:
                continue

            if strategy == "nearest":
                priority = -distance
            elif strategy == "highest_rated":
                priority = _adjusted_rating(provider)
            else:
                priority = 0.0

            candidates.append(
                (priority, provider_index, provider, candidate_route)
            )

        if not candidates:
            continue

        if strategy == "random":
            selected = rng.choice(candidates)
        else:
            selected = max(
                candidates,
                key=lambda item: (item[0], -item[1]),
            )

        _, _, selected_provider, selected_route = selected
        routes[selected_provider.provider_id] = selected_route

    return [
        check_route_feasibility(
            provider=provider,
            route=routes[provider.provider_id],
            weekday=weekday,
            circuity_factor=circuity_factor,
            speed_kmph=speed_kmph,
        )
        for provider in instance.providers
        if provider.approved
        and (
            (shift := shift_for(provider, weekday)) is not None
            and shift.capacity_minutes > 0
        )
    ]


def evaluate_random_provider(
    instance: SimulationInstance,
) -> list[RouteCheckResult]:
    """Evaluate reproducible random feasible-provider assignment."""
    return _evaluate_f2_baseline(instance, "random")


def evaluate_nearest_provider(
    instance: SimulationInstance,
) -> list[RouteCheckResult]:
    """Evaluate nearest feasible provider assignment."""
    return _evaluate_f2_baseline(instance, "nearest")


def evaluate_highest_rated_provider(
    instance: SimulationInstance,
) -> list[RouteCheckResult]:
    """Evaluate highest Bayesian-adjusted rating provider assignment."""
    return _evaluate_f2_baseline(instance, "highest_rated")
