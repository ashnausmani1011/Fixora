
"""Tests for explainable D24 provider recommendations."""

from datetime import date

import pytest

from fixora.algorithms.recommendations import recommend_providers
from fixora.simulator.models import (
    Location,
    Provider,
    ProviderAvailability,
    SimulationInstance,
    Task,
)


def create_provider(
    provider_id: str = "P001",
    rating_sum: float = 45.0,
    rating_count: int = 10,
    approved: bool = True,
    radius: float = 20.0,
) -> Provider:
    """Create a deterministic provider for recommendation tests."""
    return Provider(
        provider_id=provider_id,
        base_location=Location(19.05, 73.05),
        service_radius_km=radius,
        max_daily_minutes=480,
        skills={"cleaning": 3},
        availability=[
            ProviderAvailability(
                weekday=2,
                start_minute=540,
                end_minute=1020,
            )
        ],
        rating_sum=rating_sum,
        rating_count=rating_count,
        approved=approved,
    )


def create_task(
    task_id: str = "T001",
    earliest_start: int = 600,
    deadline: int = 720,
    service_minutes: int = 30,
) -> Task:
    """Create a task at the provider's base location."""
    location = Location(19.05, 73.05)

    return Task(
        task_id=task_id,
        customer_id=f"C{task_id}",
        category_id="cleaning",
        entry_location=location,
        exit_location=location,
        service_minutes=service_minutes,
        earliest_start=earliest_start,
        deadline=deadline,
    )


def create_instance(
    providers: list[Provider],
    tasks: list[Task] | None = None,
) -> SimulationInstance:
    """Create a reproducible recommendation test instance."""
    return SimulationInstance(
        planning_date=date(2026, 11, 10),
        seed=42,
        customers=[],
        providers=providers,
        tasks=tasks or [],
        parameters={
            "circuity_factor": 1.3,
            "speed_kmph": 30.0,
        },
    )


def test_recommendations_return_top_k_in_score_order() -> None:
    providers = [
        create_provider("P001", rating_sum=30.0),
        create_provider("P002", rating_sum=50.0),
        create_provider("P003", rating_sum=40.0),
        create_provider("P004", rating_sum=45.0),
    ]
    instance = create_instance(providers)

    recommendations = recommend_providers(
        instance,
        create_task(),
        top_k=3,
    )

    assert len(recommendations) == 3
    assert recommendations[0].provider_id == "P002"
    assert [
        item.score for item in recommendations
    ] == sorted(
        [item.score for item in recommendations],
        reverse=True,
    )


def test_recommendation_contains_all_five_score_components() -> None:
    instance = create_instance([create_provider()])

    recommendations = recommend_providers(
        instance,
        create_task(),
    )

    recommendation = recommendations[0]

    assert [item.name for item in recommendation.score_breakdown] == [
        "Skill fit",
        "Proximity",
        "Availability",
        "Bayesian rating",
        "Workload balance",
    ]

    assert recommendation.score == pytest.approx(
        sum(
            item.weighted_score
            for item in recommendation.score_breakdown
        )
    )


def test_recommendation_explanation_matches_score_components() -> None:
    instance = create_instance([create_provider()])

    recommendations = recommend_providers(
        instance,
        create_task(),
    )

    recommendation = recommendations[0]

    expected_explanations = tuple(
        (
            f"{component.name}: "
            f"{component.raw_score * 100:.1f}% "
            f"(weight {component.weight * 100:.0f}%)."
        )
        for component in recommendation.score_breakdown
    )

    assert recommendation.explanation == expected_explanations

    assert recommendation.score == pytest.approx(
        sum(
            component.weighted_score
            for component in recommendation.score_breakdown
        )
    )


def test_recommendations_exclude_unapproved_providers() -> None:
    providers = [
        create_provider("P001", approved=False),
        create_provider("P002", approved=True),
    ]
    instance = create_instance(providers)

    recommendations = recommend_providers(
        instance,
        create_task(),
    )

    assert [item.provider_id for item in recommendations] == ["P002"]


def test_recommendations_exclude_providers_outside_service_radius() -> None:
    provider = create_provider(radius=1.0)
    task_location = Location(19.10, 73.05)

    task = Task(
        task_id="T001",
        customer_id="C001",
        category_id="cleaning",
        entry_location=task_location,
        exit_location=task_location,
        service_minutes=30,
        earliest_start=600,
        deadline=720,
    )

    instance = create_instance([provider])

    assert recommend_providers(instance, task) == []


def test_recommendation_uses_feasible_route_insertion() -> None:
    provider = create_provider()

    existing_task = create_task(
        task_id="T001",
        earliest_start=600,
        deadline=700,
    )
    new_task = create_task(
        task_id="T002",
        earliest_start=540,
        deadline=750,
    )

    instance = create_instance([provider])

    recommendations = recommend_providers(
        instance,
        new_task,
        routes={"P001": [existing_task]},
        committed_service_minutes={"P001": 30},
    )

    assert len(recommendations) == 1
    assert recommendations[0].insertion_index == 0
    assert recommendations[0].earliest_start == 540


def test_recommendations_reject_invalid_top_k() -> None:
    instance = create_instance([create_provider()])

    with pytest.raises(ValueError, match="top_k must be at least 1"):
        recommend_providers(
            instance,
            create_task(),
            top_k=0,
        )


def test_recommendations_do_not_assign_or_modify_instance_tasks() -> None:
    task = create_task()
    instance = create_instance([create_provider()], tasks=[task])

    original_tasks = list(instance.tasks)

    recommendations = recommend_providers(instance, task)

    assert recommendations
    assert instance.tasks == original_tasks
