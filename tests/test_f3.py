
"""Tests for F3 route state and constant-time insertion checks."""

import random

import pytest

from fixora.algorithms.f3 import (
    build_route_state,
    check_insertion,
    insert_task,
)
from fixora.algorithms.feasibility import check_route_feasibility
from fixora.algorithms.time_utils import shift_for
from fixora.simulator.models import (
    Location,
    Provider,
    ProviderAvailability,
    Task,
)

CIRCUITY_FACTOR = 1.3
SPEED_KMPH = 30.0
WEEKDAY = 1  # Tuesday


def create_provider() -> Provider:
    return Provider(
        provider_id="P001",
        base_location=Location(19.05, 73.05),
        service_radius_km=20.0,
        max_daily_minutes=480,
        skills={"cleaning": 3},
        availability=[
            ProviderAvailability(
                weekday=WEEKDAY,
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
    earliest_start: int = 540,
    deadline: int = 1020,
    service_minutes: int = 30,
    latitude: float = 19.05,
    longitude: float = 73.05,
) -> Task:
    location = Location(latitude, longitude)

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


def test_build_empty_route_state() -> None:
    provider = create_provider()
    shift = shift_for(provider, WEEKDAY)

    assert shift is not None

    state = build_route_state(
        provider,
        [],
        shift,
        CIRCUITY_FACTOR,
        SPEED_KMPH,
    )

    assert state is not None
    assert state.visits == ()
    assert state.travel_minutes == 0
    assert state.service_minutes == 0
    assert state.load_minutes == 0


def test_build_route_state_calculates_service_and_load() -> None:
    provider = create_provider()
    shift = shift_for(provider, WEEKDAY)

    assert shift is not None

    route = [
        create_task("T001", service_minutes=30),
        create_task("T002", service_minutes=45),
    ]

    state = build_route_state(
        provider,
        route,
        shift,
        CIRCUITY_FACTOR,
        SPEED_KMPH,
    )

    assert state is not None
    assert state.service_minutes == 75
    assert state.load_minutes == (
        state.service_minutes + state.travel_minutes
    )
    assert len(state.visits) == 2


def test_build_route_state_rejects_infeasible_route() -> None:
    provider = create_provider()
    shift = shift_for(provider, WEEKDAY)

    assert shift is not None

    route = [
        create_task(
            "T001",
            earliest_start=540,
            deadline=550,
            service_minutes=30,
        )
    ]

    state = build_route_state(
        provider,
        route,
        shift,
        CIRCUITY_FACTOR,
        SPEED_KMPH,
    )

    assert state is None


def test_insertion_at_front_middle_and_end() -> None:
    provider = create_provider()
    shift = shift_for(provider, WEEKDAY)

    assert shift is not None

    route = [
        create_task("T001", service_minutes=30),
        create_task("T002", service_minutes=30),
    ]

    state = build_route_state(
        provider,
        route,
        shift,
        CIRCUITY_FACTOR,
        SPEED_KMPH,
    )

    assert state is not None

    for index in range(len(route) + 1):
        task = create_task(f"NEW{index}", service_minutes=20)

        result = check_insertion(
            provider,
            route,
            state,
            task,
            shift,
            index,
            CIRCUITY_FACTOR,
            SPEED_KMPH,
        )

        assert result.feasible

        updated_route = insert_task(route, task, index)

        full_check = check_route_feasibility(
            provider,
            updated_route,
            WEEKDAY,
            CIRCUITY_FACTOR,
            SPEED_KMPH,
        )

        assert full_check.feasible


def test_insertion_rejects_time_window_violation() -> None:
    provider = create_provider()
    shift = shift_for(provider, WEEKDAY)

    assert shift is not None

    route = [
        create_task(
            "T001",
            earliest_start=540,
            deadline=570,
            service_minutes=30,
        )
    ]

    state = build_route_state(
        provider,
        route,
        shift,
        CIRCUITY_FACTOR,
        SPEED_KMPH,
    )

    assert state is not None

    task = create_task(
        "T002",
        earliest_start=540,
        deadline=550,
        service_minutes=30,
    )

    result = check_insertion(
        provider,
        route,
        state,
        task,
        shift,
        0,
        CIRCUITY_FACTOR,
        SPEED_KMPH,
    )

    assert not result.feasible


def test_insertion_rejects_successor_slack_violation() -> None:
    provider = create_provider()
    shift = shift_for(provider, WEEKDAY)

    assert shift is not None

    route = [
        create_task(
            "T001",
            earliest_start=540,
            deadline=570,
            service_minutes=30,
        )
    ]

    state = build_route_state(
        provider,
        route,
        shift,
        CIRCUITY_FACTOR,
        SPEED_KMPH,
    )

    assert state is not None

    task = create_task(
        "T002",
        earliest_start=570,
        deadline=630,
        service_minutes=30,
    )

    result = check_insertion(
        provider,
        route,
        state,
        task,
        shift,
        0,
        CIRCUITY_FACTOR,
        SPEED_KMPH,
    )

    assert not result.feasible
    assert "slack" in result.reason.lower()


def test_insertion_rejects_capacity_violation() -> None:
    provider = create_provider()
    provider.max_daily_minutes = 60
    shift = shift_for(provider, WEEKDAY)

    assert shift is not None

    route = [
        create_task("T001", service_minutes=40),
    ]

    state = build_route_state(
        provider,
        route,
        shift,
        CIRCUITY_FACTOR,
        SPEED_KMPH,
    )

    assert state is not None

    task = create_task("T002", service_minutes=30)

    result = check_insertion(
        provider,
        route,
        state,
        task,
        shift,
        1,
        CIRCUITY_FACTOR,
        SPEED_KMPH,
    )

    assert not result.feasible
    assert "capacity" in result.reason.lower()


def test_insert_task_does_not_mutate_original_route() -> None:
    route = [
        create_task("T001"),
        create_task("T002"),
    ]

    original_route = route.copy()
    updated_route = insert_task(
        route,
        create_task("T003"),
        1,
    )

    assert route == original_route
    assert [task.task_id for task in updated_route] == [
        "T001",
        "T003",
        "T002",
    ]


def test_insertion_rejects_invalid_index() -> None:
    provider = create_provider()
    shift = shift_for(provider, WEEKDAY)

    assert shift is not None

    route = [create_task("T001")]

    state = build_route_state(
        provider,
        route,
        shift,
        CIRCUITY_FACTOR,
        SPEED_KMPH,
    )

    assert state is not None

    with pytest.raises(ValueError):
        check_insertion(
            provider,
            route,
            state,
            create_task("T002"),
            shift,
            3,
            CIRCUITY_FACTOR,
            SPEED_KMPH,
        )

    with pytest.raises(ValueError):
        insert_task(route, create_task("T002"), 3)


def test_insertion_check_matches_independent_checker_randomized() -> None:
    """Compare fast insertion decisions against full route validation."""
    rng = random.Random(42)

    provider = create_provider()
    shift = shift_for(provider, WEEKDAY)

    assert shift is not None

    for case in range(100):
        route: list[Task] = []

        # Build a feasible route by appending tasks only when the
        # independent checker confirms feasibility.
        for index in range(rng.randint(1, 5)):
            candidate = create_task(
                task_id=f"R{case}_{index}",
                earliest_start=540,
                deadline=1020,
                service_minutes=rng.randint(15, 45),
                latitude=19.05 + rng.uniform(-0.005, 0.005),
                longitude=73.05 + rng.uniform(-0.005, 0.005),
            )

            proposed_route = [*route, candidate]

            if check_route_feasibility(
                provider,
                proposed_route,
                WEEKDAY,
                CIRCUITY_FACTOR,
                SPEED_KMPH,
            ).feasible:
                route.append(candidate)

        state = build_route_state(
            provider,
            route,
            shift,
            CIRCUITY_FACTOR,
            SPEED_KMPH,
        )

        assert state is not None

        new_earliest = rng.randint(540, 900)
        new_deadline = rng.randint(new_earliest + 1, 1020)

        new_task = create_task(
            task_id=f"NEW{case}",
            earliest_start=new_earliest,
            deadline=new_deadline,
            service_minutes=rng.randint(15, 60),
            latitude=19.05 + rng.uniform(-0.005, 0.005),
            longitude=73.05 + rng.uniform(-0.005, 0.005),
        )

        for insertion_index in range(len(route) + 1):
            fast_result = check_insertion(
                provider,
                route,
                state,
                new_task,
                shift,
                insertion_index,
                CIRCUITY_FACTOR,
                SPEED_KMPH,
            )

            candidate_route = insert_task(
                route,
                new_task,
                insertion_index,
            )

            full_result = check_route_feasibility(
                provider,
                candidate_route,
                WEEKDAY,
                CIRCUITY_FACTOR,
                SPEED_KMPH,
            )

            assert fast_result.feasible == full_result.feasible, (
                f"Mismatch in case {case}, "
                f"insertion index {insertion_index}"
            )

def test_accepts_task_finishing_exactly_at_deadline() -> None:
    provider = create_provider()
    shift = shift_for(provider, WEEKDAY)

    assert shift is not None

    task = create_task(
        "T001",
        earliest_start=600,
        deadline=630,
        service_minutes=30,
    )

    result = check_route_feasibility(
        provider,
        [task],
        WEEKDAY,
        CIRCUITY_FACTOR,
        SPEED_KMPH,
    )

    assert result.feasible
    assert result.visits[0].start_minute == 600
    assert result.visits[0].finish_minute == 630
