"""B2 F2-ranked provider with earliest-deadline-first insertion."""

from fixora.algorithms.f2 import _calculate_score
from fixora.algorithms.feasibility import (
    RouteCheckResult,
    check_route_feasibility,
)
from fixora.algorithms.geo import haversine_distance
from fixora.algorithms.time_utils import shift_for
from fixora.simulator.models import SimulationInstance, Task


def assign_b2(instance: SimulationInstance) -> dict[str, list[Task]]:
    """Assign tasks in arrival order using F2 ranking and EDF insertion."""
    routes = {
        provider.provider_id: []
        for provider in instance.providers
    }

    committed_service = {
        provider.provider_id: 0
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

            shift = shift_for(provider, weekday)

            if shift is None or shift.capacity_minutes <= 0:
                continue

            current_route = routes[provider.provider_id]

            # EDF insertion: deadline order must remain non-decreasing.
            insertion_index = 0

            while (
                insertion_index < len(current_route)
                and current_route[insertion_index].deadline <= task.deadline
            ):
                insertion_index += 1

            candidate_route = [
                *current_route[:insertion_index],
                task,
                *current_route[insertion_index:],
            ]

            feasibility = check_route_feasibility(
                provider=provider,
                route=candidate_route,
                weekday=weekday,
                circuity_factor=circuity,
                speed_kmph=speed,
            )

            if not feasibility.feasible:
                continue

            earliest_start = (
                feasibility.visits[insertion_index].start_minute
            )

            reference_location = (
                provider.base_location
                if insertion_index == 0
                else current_route[insertion_index - 1].exit_location
            )

            score = _calculate_score(
                provider=provider,
                task=task,
                reference_location=reference_location,
                earliest_feasible_start=earliest_start,
                shift_end=shift.end_minute,
                committed_service_minutes=(
                    committed_service[provider.provider_id]
                ),
                capacity_minutes=shift.capacity_minutes,
            )

            candidates.append(
                (
                    score,
                    -provider_index,
                    provider,
                    candidate_route,
                )
            )

        if candidates:
            # Highest F2 score wins; ties retain provider input order.
            _, _, selected_provider, selected_route = max(
                candidates,
                key=lambda item: (item[0], item[1]),
            )

            routes[selected_provider.provider_id] = selected_route

            committed_service[selected_provider.provider_id] += (
                task.service_minutes
            )

    return routes


def evaluate_b2(
    instance: SimulationInstance,
) -> list[RouteCheckResult]:
    """Return independently checked, non-empty B2 provider routes."""
    routes = assign_b2(instance)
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