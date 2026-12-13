"""Tests for the independent route feasibility checker."""


import pytest

from fixora.algorithms.feasibility import check_route_feasibility
from fixora.simulator.models import (
    Location,
    Provider,
    ProviderAvailability,
    Task,
)


@pytest.fixture
def provider() -> Provider:
    return Provider(
        provider_id="P1",
        base_location=Location(19.0000, 73.0000),
        service_radius_km=20,
        max_daily_minutes=480,
        availability=[
            ProviderAvailability(
                weekday=1,
                start_minute=540,
                end_minute=1020,
            )
        ],
    )


@pytest.fixture
def task() -> Task:
    return Task(
        task_id="T1",
        customer_id="C1",
        category_id="cleaning",
        entry_location=Location(19.0000, 73.0000),
        exit_location=Location(19.0000, 73.0000),
        service_minutes=60,
        earliest_start=540,
        deadline=720,
    )


def test_feasible_single_task(provider: Provider, task: Task) -> None:
    result = check_route_feasibility(
        provider, [task], 1, 1.3, 30
    )

    assert result.feasible is True
    assert len(result.visits) == 1
    assert result.visits[0].start_minute == 540
    assert result.visits[0].finish_minute == 600
    assert result.service_minutes == 60


def test_multiple_tasks_with_travel(provider: Provider) -> None:
    tasks = [
        Task(
            "T1", "C1", "cleaning",
            Location(19.0000, 73.0000),
            Location(19.0100, 73.0000),
            30, 540, 720,
        ),
        Task(
            "T2", "C2", "cleaning",
            Location(19.0200, 73.0000),
            Location(19.0200, 73.0000),
            30, 540, 720,
        ),
    ]

    result = check_route_feasibility(
        provider, tasks, 1, 1.3, 30
    )

    assert result.feasible is True
    assert len(result.visits) == 2
    assert result.travel_minutes > 0
    assert result.service_minutes == 60


def test_waiting_time_is_calculated(
    provider: Provider, task: Task
) -> None:
    delayed_task = Task(
        task.task_id,
        task.customer_id,
        task.category_id,
        task.entry_location,
        task.exit_location,
        task.service_minutes,
        600,
        720,
    )

    result = check_route_feasibility(
        provider, [delayed_task], 1, 1.3, 30
    )

    assert result.feasible is True
    assert result.visits[0].waiting_minutes == 60


def test_task_deadline_violation(provider: Provider) -> None:
    late_task = Task(
        "T1", "C1", "cleaning",
        provider.base_location,
        provider.base_location,
        60, 540, 570,
    )

    result = check_route_feasibility(
        provider, [late_task], 1, 1.3, 30
    )

    assert result.feasible is False
    assert "time window" in result.reason


def test_provider_unavailable(task: Task) -> None:
    unavailable_provider = Provider(
        "P2",
        Location(19.0, 73.0),
        20,
        480,
    )

    result = check_route_feasibility(
        unavailable_provider, [task], 1, 1.3, 30
    )

    assert result.feasible is False
    assert result.reason == "Provider is unavailable."


def test_daily_capacity_exceeded(provider: Provider) -> None:
    limited_provider = Provider(
        "P3",
        provider.base_location,
        20,
        30,
        availability=provider.availability,
    )

    long_task = Task(
        "T1", "C1", "cleaning",
        provider.base_location,
        provider.base_location,
        60, 540, 720,
    )

    result = check_route_feasibility(
        limited_provider, [long_task], 1, 1.3, 30
    )

    assert result.feasible is False
    assert result.reason == "Provider's daily capacity is exceeded."


def test_provider_shift_boundary(provider: Provider) -> None:
    boundary_task = Task(
        "T1", "C1", "cleaning",
        provider.base_location,
        provider.base_location,
        60, 990, 1020,
    )

    result = check_route_feasibility(
        provider, [boundary_task], 1, 1.3, 30
    )

    assert result.feasible is False
    assert "time window" in result.reason


def test_duplicate_task_in_route_is_rejected(
    provider: Provider, task: Task
) -> None:
    result = check_route_feasibility(
        provider, [task, task], 1, 1.3, 30
    )

    assert result.feasible is False
    assert result.reason == "Duplicate tasks are not allowed in a route."
    assert result.visits == ()
def test_task_finishing_exactly_at_deadline_and_shift_end(
    provider: Provider,
) -> None:
    boundary_task = Task(
        "T2", "C2", "cleaning",
        provider.base_location,
        provider.base_location,
        60, 960, 1020,
    )

    result = check_route_feasibility(
        provider, [boundary_task], 1, 1.3, 30
    )

    assert result.feasible is True
    assert result.visits[0].finish_minute == 1020

def test_empty_route_is_feasible(provider: Provider) -> None:
    result = check_route_feasibility(
        provider, [], 1, 1.3, 30
    )

    assert result.feasible is True
    assert result.visits == ()
    assert result.travel_minutes == 0
    assert result.service_minutes == 0