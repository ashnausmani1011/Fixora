
"""Explainable D24 provider recommendations for Fixora."""

from dataclasses import dataclass

from fixora.algorithms.f2 import (
    AVAILABILITY_WEIGHT,
    PROXIMITY_WEIGHT,
    RATING_WEIGHT,
    SKILL_WEIGHT,
    WORKLOAD_WEIGHT,
    _availability_score,
    _proximity_score,
    _rating_score,
    _skill_score,
    _workload_score,
)
from fixora.algorithms.feasibility import check_route_feasibility
from fixora.algorithms.geo import haversine_distance
from fixora.algorithms.time_utils import shift_for
from fixora.simulator.models import (
    Location,
    SimulationInstance,
    Task,
)


@dataclass(frozen=True)
class ScoreComponent:
    """One explainable component of a D24 provider score."""

    name: str
    raw_score: float
    weight: float
    weighted_score: float


@dataclass(frozen=True)
class ProviderRecommendation:
    """A ranked, feasible provider recommendation for one task."""

    provider_id: str
    score: float
    score_breakdown: tuple[ScoreComponent, ...]
    earliest_start: int
    insertion_index: int
    reference_location: Location
    explanation: tuple[str, ...]


def recommend_providers(
    instance: SimulationInstance,
    task: Task,
    top_k: int = 3,
    routes: dict[str, list[Task]] | None = None,
    committed_service_minutes: dict[str, int] | None = None,
) -> list[ProviderRecommendation]:
    """Return the top feasible providers ranked by the approved D24 score.

    Existing routes and committed service minutes may be supplied to
    evaluate recommendations against the current planning state.
    When omitted, every provider is evaluated with an empty route.
    This function ranks providers but does not assign the task.
    """

    if top_k < 1:
        raise ValueError("top_k must be at least 1.")

    current_routes = routes or {}
    committed_minutes = committed_service_minutes or {}

    weekday = instance.planning_date.isoweekday()
    circuity_factor = instance.parameters["circuity_factor"]
    speed_kmph = instance.parameters["speed_kmph"]

    ranked: list[tuple[float, int, ProviderRecommendation]] = []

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

        current_route = current_routes.get(provider.provider_id, [])
        feasible_positions = []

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

            earliest_start = feasibility.visits[
                insertion_index
            ].start_minute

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
                )
            )

        if not feasible_positions:
            continue

        earliest_start, insertion_index, reference_location = min(
            feasible_positions,
            key=lambda item: (item[0], item[1]),
        )

        skill = _skill_score(provider, task)
        proximity = _proximity_score(
            reference_location,
            task,
            provider.service_radius_km,
        )
        availability = _availability_score(
            task,
            earliest_start,
            shift.end_minute,
        )
        rating = _rating_score(provider)
        workload = _workload_score(
            committed_minutes.get(provider.provider_id, 0),
            shift.capacity_minutes,
        )

        components = (
            ScoreComponent(
                "Skill fit",
                skill,
                SKILL_WEIGHT,
                skill * SKILL_WEIGHT,
            ),
            ScoreComponent(
                "Proximity",
                proximity,
                PROXIMITY_WEIGHT,
                proximity * PROXIMITY_WEIGHT,
            ),
            ScoreComponent(
                "Availability",
                availability,
                AVAILABILITY_WEIGHT,
                availability * AVAILABILITY_WEIGHT,
            ),
            ScoreComponent(
                "Bayesian rating",
                rating,
                RATING_WEIGHT,
                rating * RATING_WEIGHT,
            ),
            ScoreComponent(
                "Workload balance",
                workload,
                WORKLOAD_WEIGHT,
                workload * WORKLOAD_WEIGHT,
            ),
        )

        total_score = sum(
            component.weighted_score for component in components
        )

        explanation = tuple(
            (
                f"{component.name}: "
                f"{component.raw_score * 100:.1f}% "
                f"(weight {component.weight * 100:.0f}%)."
            )
            for component in components
        )

        recommendation = ProviderRecommendation(
            provider_id=provider.provider_id,
            score=total_score,
            score_breakdown=components,
            earliest_start=earliest_start,
            insertion_index=insertion_index,
            reference_location=reference_location,
            explanation=explanation,
        )

        ranked.append((total_score, provider_index, recommendation))

    ranked.sort(key=lambda item: (-item[0], item[1]))

    return [
        recommendation
        for _, _, recommendation in ranked[:top_k]
    ]
