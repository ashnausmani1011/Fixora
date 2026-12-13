
"""D24 weighted intelligent task-assignment evaluator for Fixora."""

from fixora.algorithms.feasibility import (
    RouteCheckResult,
    check_route_feasibility,
)
from fixora.algorithms.geo import haversine_distance
from fixora.algorithms.time_utils import shift_for
from fixora.simulator.models import (
    Location,
    Provider,
    SimulationInstance,
    Task,
)

# Approved Architecture D24 weights. Do not tune without approval.
SKILL_WEIGHT = 0.20
PROXIMITY_WEIGHT = 0.20
AVAILABILITY_WEIGHT = 0.25
RATING_WEIGHT = 0.20
WORKLOAD_WEIGHT = 0.15

RATING_PRIOR_MEAN = 3.5
RATING_PRIOR_COUNT = 5


def _skill_score(provider: Provider, task: Task) -> float:
    """Normalize provider skill level to a score between 0 and 1."""
    return provider.skills.get(task.category_id, 0) / 3.0


def _proximity_score(
    reference_location: Location,
    task: Task,
    service_radius_km: float,
) -> float:
    """Calculate straight-line proximity from the reference location."""
    distance = haversine_distance(
        reference_location,
        task.entry_location,
    )
    return 1.0 - min(1.0, distance / service_radius_km)


def _availability_score(
    task: Task,
    earliest_feasible_start: int,
    shift_end: int,
) -> float:
    """Calculate availability fit using the D24 formula."""
    latest_start = min(
        task.deadline - task.service_minutes,
        shift_end - task.service_minutes,
    )

    denominator = max(
        1,
        latest_start - task.earliest_start,
    )

    score = (
        latest_start - earliest_feasible_start
    ) / denominator

    return min(1.0, max(0.0, score))


def _rating_score(provider: Provider) -> float:
    """Calculate the Bayesian-adjusted rating score."""
    adjusted_rating = (
        RATING_PRIOR_MEAN * RATING_PRIOR_COUNT
        + provider.rating_sum
    ) / (
        RATING_PRIOR_COUNT + provider.rating_count
    )

    return min(
        1.0,
        max(0.0, (adjusted_rating - 1.0) / 4.0),
    )


def _workload_score(
    committed_service_minutes: int,
    capacity_minutes: int,
) -> float:
    """Calculate workload score using committed service minutes only."""
    if capacity_minutes <= 0:
        return 0.0

    utilization = min(
        1.0,
        committed_service_minutes / capacity_minutes,
    )

    return 1.0 - utilization


def _calculate_score(
    provider: Provider,
    task: Task,
    reference_location: Location,
    earliest_feasible_start: int,
    shift_end: int,
    committed_service_minutes: int,
    capacity_minutes: int,
) -> float:
    """Calculate the approved D24 weighted provider score."""
    return (
        SKILL_WEIGHT * _skill_score(provider, task)
        + PROXIMITY_WEIGHT
        * _proximity_score(
            reference_location,
            task,
            provider.service_radius_km,
        )
        + AVAILABILITY_WEIGHT
        * _availability_score(
            task,
            earliest_feasible_start,
            shift_end,
        )
        + RATING_WEIGHT * _rating_score(provider)
        + WORKLOAD_WEIGHT
        * _workload_score(
            committed_service_minutes,
            capacity_minutes,
        )
    )


def evaluate_f2(
    instance: SimulationInstance,
) -> list[RouteCheckResult]:
    """Assign tasks using D24 scores and feasible route insertion."""

    routes: dict[str, list[Task]] = {
        provider.provider_id: []
        for provider in instance.providers
    }

    committed_service: dict[str, int] = {
        provider.provider_id: 0
        for provider in instance.providers
    }

    weekday = instance.planning_date.isoweekday()
    circuity_factor = instance.parameters["circuity_factor"]
    speed_kmph = instance.parameters["speed_kmph"]

    for task in sorted(
        instance.tasks,
        key=lambda item: (item.deadline, item.earliest_start),
    ):
        best_candidate = None

        for provider_index, provider in enumerate(instance.providers):
            # Hard filter 1: provider approval.
            if not provider.approved:
                continue

            # Hard filter 2: required skill.
            if provider.skills.get(task.category_id, 0) < 1:
                continue

            # Hard filter 3: service radius from provider base.
            base_distance = haversine_distance(
                provider.base_location,
                task.entry_location,
            )

            if base_distance > provider.service_radius_km:
                continue

            # Hard filter 4: provider availability.
            shift = shift_for(provider, weekday)

            if shift is None or shift.capacity_minutes <= 0:
                continue

            feasible_positions = []
            current_route = routes[provider.provider_id]

            # Test every possible insertion position.
            for insertion_index in range(len(current_route) + 1):
                candidate_route = [
                    *current_route[:insertion_index],
                    task,
                    *current_route[insertion_index:],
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

                earliest_start = (
                    feasibility.visits[insertion_index].start_minute
                )

                reference_location = (
                    provider.base_location
                    if insertion_index == 0
                    else current_route[insertion_index - 1].exit_location
                )

                feasible_positions.append(
                    (
                        earliest_start,
                        insertion_index,
                        reference_location,
                        candidate_route,
                    )
                )

            if not feasible_positions:
                continue

            # D24 reference slot: earliest feasible start.
            # Ties are resolved by earliest insertion position.
            (
                earliest_start,
                insertion_index,
                reference_location,
                selected_route,
            ) = min(
                feasible_positions,
                key=lambda item: (item[0], item[1]),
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

            candidate = (
                score,
                -provider_index,
                provider,
                selected_route,
            )

            # Higher score wins. Equal scores retain provider input order.
            if best_candidate is None or candidate[:2] > best_candidate[:2]:
                best_candidate = candidate

        if best_candidate is not None:
            _, _, selected_provider, selected_route = best_candidate

            routes[selected_provider.provider_id] = selected_route

            committed_service[selected_provider.provider_id] += (
                task.service_minutes
            )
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
