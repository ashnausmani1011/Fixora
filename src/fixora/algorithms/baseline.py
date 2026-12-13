
"""Baseline greedy task-assignment evaluator for Fixora."""

from fixora.algorithms.feasibility import (
    RouteCheckResult,
    check_route_feasibility,
)
from fixora.simulator.models import SimulationInstance


def evaluate_baseline(
    instance: SimulationInstance,
) -> list[RouteCheckResult]:
    """Assign tasks greedily to the first feasible approved provider."""

    routes = {
        provider.provider_id: []
        for provider in instance.providers
    }

    for task in sorted(
        instance.tasks,
        key=lambda item: (item.deadline, item.earliest_start),
    ):
        for provider in instance.providers:
            if not provider.approved:
                continue

            if provider.skills.get(task.category_id, 0) < 1:
                continue

            candidate_route = [
                *routes[provider.provider_id],
                task,
            ]

            result = check_route_feasibility(
                provider=provider,
                route=candidate_route,
                weekday=instance.planning_date.isoweekday(),
                circuity_factor=instance.parameters["circuity_factor"],
                speed_kmph=instance.parameters["speed_kmph"],
            )

            if result.feasible:
                routes[provider.provider_id] = candidate_route
                break

    return [
        check_route_feasibility(
            provider=provider,
            route=routes[provider.provider_id],
            weekday=instance.planning_date.isoweekday(),
            circuity_factor=instance.parameters["circuity_factor"],
            speed_kmph=instance.parameters["speed_kmph"],
        )
        for provider in instance.providers
        if provider.approved
    ]
