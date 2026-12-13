
"""Tests for the D24 weighted intelligent matching evaluator."""

from datetime import date

import pytest

from fixora.algorithms.f2 import (
    _availability_score,
    _proximity_score,
    _rating_score,
    _workload_score,
    evaluate_f2,
)
from fixora.simulator.generator import generate_instance
from fixora.simulator.models import (
    Location,
    Provider,
    ProviderAvailability,
    SimulationInstance,
    Task,
)


def create_test_instance():
    """Create a reproducible instance with a fixed seed."""
    return generate_instance(
        planning_date=date(2026, 11, 10),
        seed=42,
    )


def create_provider() -> Provider:
    """Create a provider for deterministic D24 tests."""
    return Provider(
        provider_id="P001",
        base_location=Location(19.05, 73.05),
        service_radius_km=20.0,
        max_daily_minutes=480,
        skills={"cleaning": 3},
        availability=[
            ProviderAvailability(
                weekday=2,
                start_minute=540,
                end_minute=1020,
            )
        ],
        rating_sum=45.0,
        rating_count=10,
        approved=True,
    )


def create_task(
    task_id: str,
    earliest_start: int,
    deadline: int,
    service_minutes: int,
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


def test_f2_returns_only_feasible_routes() -> None:
    instance = create_test_instance()

    results = evaluate_f2(instance)

    assert all(result.feasible for result in results)


def test_f2_does_not_assign_tasks_more_than_once() -> None:
    instance = create_test_instance()

    results = evaluate_f2(instance)

    assigned_task_ids = [
        visit.task_id
        for result in results
        for visit in result.visits
    ]

    assert len(assigned_task_ids) == len(set(assigned_task_ids))


def test_f2_rejects_unapproved_providers() -> None:
    instance = create_test_instance()

    for provider in instance.providers:
        provider.approved = False

    assert evaluate_f2(instance) == []


def test_f2_handles_no_providers() -> None:
    instance = create_test_instance()
    instance.providers.clear()

    assert evaluate_f2(instance) == []


def test_f2_is_reproducible() -> None:
    first_instance = create_test_instance()
    second_instance = create_test_instance()

    assert evaluate_f2(first_instance) == evaluate_f2(second_instance)


def test_f2_returns_empty_routes_without_required_skills() -> None:
    instance = create_test_instance()

    for provider in instance.providers:
        provider.skills.clear()

    results = evaluate_f2(instance)

    assert len(results) == sum(
        provider.approved
        and (
            (shift := __import__(
                "fixora.algorithms.time_utils",
                fromlist=["shift_for"],
            ).shift_for(provider, instance.planning_date.isoweekday()))
            is not None
            and shift.capacity_minutes > 0
        )
        for provider in instance.providers
    )
    assert all(result.feasible and not result.visits for result in results)


def test_d24_bayesian_rating_score() -> None:
    provider = create_provider()

    # Adjusted rating = (3.5 * 5 + 45) / (5 + 10) = 4.1667
    # Normalized score = (4.1667 - 1) / 4 = 0.791667
    assert _rating_score(provider) == pytest.approx(0.791667, abs=0.00001)


def test_d24_new_provider_receives_prior_rating_score() -> None:
    provider = create_provider()
    provider.rating_sum = 0.0
    provider.rating_count = 0

    # Prior mean 3.5 gives normalized score (3.5 - 1) / 4.
    assert _rating_score(provider) == pytest.approx(0.625)


def test_d24_workload_score_uses_service_minutes() -> None:
    assert _workload_score(120, 480) == pytest.approx(0.75)


def test_d24_workload_score_is_zero_at_full_capacity() -> None:
    assert _workload_score(480, 480) == pytest.approx(0.0)


def test_d24_workload_score_handles_zero_capacity() -> None:
    assert _workload_score(0, 0) == pytest.approx(0.0)


def test_d24_availability_score() -> None:
    task = create_task(
        task_id="T001",
        earliest_start=600,
        deadline=720,
        service_minutes=30,
    )

    # Latest start = 690; score = (690 - 645) / (690 - 600).
    assert _availability_score(
        task,
        earliest_feasible_start=645,
        shift_end=1020,
    ) == pytest.approx(0.5)


def test_d24_availability_score_is_clipped() -> None:
    task = create_task(
        task_id="T001",
        earliest_start=600,
        deadline=720,
        service_minutes=30,
    )

    assert _availability_score(
        task,
        earliest_feasible_start=600,
        shift_end=1020,
    ) == pytest.approx(1.0)


def test_d24_proximity_score_at_same_location() -> None:
    location = Location(19.05, 73.05)
    task = create_task("T001", 600, 720, 30)

    assert _proximity_score(
        location,
        task,
        service_radius_km=20.0,
    ) == pytest.approx(1.0)


def test_f2_checks_all_insertion_positions() -> None:
    provider = create_provider()

    first_task = create_task(
        task_id="T001",
        earliest_start=600,
        deadline=700,
        service_minutes=60,
    )

    earlier_task = create_task(
        task_id="T002",
        earliest_start=540,
        deadline=750,
        service_minutes=30,
    )

    instance = SimulationInstance(
        planning_date=date(2026, 11, 10),
        seed=42,
        customers=[],
        providers=[provider],
        tasks=[first_task, earlier_task],
        parameters={
            "circuity_factor": 1.3,
            "speed_kmph": 30.0,
        },
    )

    results = evaluate_f2(instance)

    assert len(results) == 1
    assert [visit.task_id for visit in results[0].visits] == [
        "T002",
        "T001",
    ]
    assert results[0].feasible


def test_f2_rejects_provider_outside_service_radius() -> None:
    provider = create_provider()
    provider.service_radius_km = 1.0

    far_location = Location(19.10, 73.05)

    task = Task(
        task_id="T001",
        customer_id="CT001",
        category_id="cleaning",
        entry_location=far_location,
        exit_location=far_location,
        service_minutes=30,
        earliest_start=600,
        deadline=720,
    )

    instance = SimulationInstance(
        planning_date=date(2026, 11, 10),
        seed=42,
        customers=[],
        providers=[provider],
        tasks=[task],
        parameters={
            "circuity_factor": 1.3,
            "speed_kmph": 30.0,
        },
    )

    results = evaluate_f2(instance)

    assert len(results) == 1
    assert results[0].feasible is True
    assert results[0].visits == ()


def test_f2_rejects_provider_without_shift() -> None:
    provider = create_provider()
    provider.availability.clear()

    instance = SimulationInstance(
        planning_date=date(2026, 11, 10),
        seed=42,
        customers=[],
        providers=[provider],
        tasks=[
            create_task("T001", 600, 720, 30),
        ],
        parameters={
            "circuity_factor": 1.3,
            "speed_kmph": 30.0,
        },
    )

    assert evaluate_f2(instance) == []
