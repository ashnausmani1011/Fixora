"""B1 nearest-provider, append-only baseline for Fixora."""

from fixora.algorithms.feasibility import (
    RouteCheckResult,
    check_route_feasibility,
)
from fixora.algorithms.geo import haversine_distance
from fixora.simulator.models import SimulationInstance, Task


def assign_b1(instance: SimulationInstance) -> dict[str, list[Task]]:
    """Assign tasks in arrival order to the nearest feasible provider."""
    missing = {"circuity_factor", "speed_kmph"} - set(instance.parameters)
    if missing:
        raise ValueError(
            f"Missing simulation parameters: {', '.join(sorted(missing))}"
        )

    routes = {
        provider.provider_id: []
        for provider in instance.providers
    }

    weekday = instance.planning_date.isoweekday()
    circuity = instance.parameters["circuity_factor"]
    speed = instance.parameters["speed_kmph"]

    for task in instance.tasks:
        candidates = []

        for provider_index, provider in enumerate(instance.providers):
            if not provider.approved:
                continue

            if provider.skills.get(task.category_id, 0) < 1:
                continue

            base_distance = haversine_distance(
                provider.base_location,
                task.entry_location,
            )

            if base_distance > provider.service_radius_km:
                continue

            current_route = routes[provider.provider_id]
            current_location = (
                current_route[-1].exit_location
                if current_route
                else provider.base_location
            )

            distance = haversine_distance(
                current_location,
                task.entry_location,
            )

            candidates.append((distance, provider_index, provider))

        candidates.sort(key=lambda item: (item[0], item[1]))

        for _, _, provider in candidates:
            candidate_route = [
                *routes[provider.provider_id],
                task,
            ]

            result = check_route_feasibility(
                provider=provider,
                route=candidate_route,
                weekday=weekday,
                circuity_factor=circuity,
                speed_kmph=speed,
            )

            if result.feasible:
                routes[provider.provider_id] = candidate_route
                break

    return routes


def evaluate_b1(
    instance: SimulationInstance,
) -> list[RouteCheckResult]:
    """Return independently checked, non-empty B1 provider routes."""
    routes = assign_b1(instance)
    weekday = instance.planning_date.isoweekday()

    return [
        check_route_feasibility(
            provider=provider,
            route=routes[provider.provider_id],
            weekday=weekday,
            circuity_factor=instance.parameters["circuity_factor"],
            speed_kmph=instance.parameters["speed_kmph"],
        )
        for provider in instance.providers
        if routes[provider.provider_id]
    ]
