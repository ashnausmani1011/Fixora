"""Tests for the B2 F2-ranked provider with EDF insertion."""

from datetime import date

from fixora.algorithms.b2 import assign_b2, evaluate_b2
from fixora.simulator.models import (
    Location,
    Provider,
    ProviderAvailability,
    SimulationInstance,
    Task,
)


def make_provider(
    pid,
    *,
    approved=True,
    capacity=240,
    longitude=73.05,
    radius=20.0,
    skills=None,
    rating=4.5,
):
    return Provider(
        provider_id=pid,
        base_location=Location(19.05, longitude),
        service_radius_km=radius,
        max_daily_minutes=capacity,
        skills={"cleaning": 3} if skills is None else skills,
        availability=[ProviderAvailability(2, 540, 1020)],
        rating_sum=rating * 10,
        rating_count=10,
        approved=approved,
    )


def make_task(
    tid,
    *,
    earliest=540,
    deadline=900,
    service=45,
    longitude=73.05,
):
    loc = Location(19.05, longitude)
    return Task(
        tid,
        f"C-{tid}",
        "cleaning",
        loc,
        loc,
        service,
        earliest,
        deadline,
    )


def make_instance(providers, tasks):
    return SimulationInstance(
        planning_date=date(2026, 11, 10),
        seed=7,
        customers=[],
        providers=providers,
        tasks=tasks,
        parameters={
            "circuity_factor": 1.3,
            "speed_kmph": 30.0,
        },
    )


def test_assigns_task_to_highest_scoring_provider():
    data = make_instance(
        [
            make_provider("P001", longitude=73.05, rating=3.5),
            make_provider("P002", longitude=73.06, rating=5.0),
        ],
        [make_task("T001")],
    )

    routes = assign_b2(data)

    assert routes["P001"] == []
    assert [task.task_id for task in routes["P002"]] == ["T001"]


def test_preserves_original_task_arrival_order():
    data = make_instance(
        [make_provider("P001")],
        [
            make_task("T003", deadline=900),
            make_task("T001", deadline=700),
            make_task("T002", deadline=800),
        ],
    )

    routes = assign_b2(data)

    assert [task.task_id for task in routes["P001"]] == [
        "T001",
        "T002",
        "T003",
    ]


def test_inserts_tasks_in_earliest_deadline_first_order():
    data = make_instance(
        [make_provider("P001")],
        [
            make_task("T001", deadline=900),
            make_task("T002", deadline=700),
            make_task("T003", deadline=800),
        ],
    )

    routes = assign_b2(data)

    assert [task.deadline for task in routes["P001"]] == [
        700,
        800,
        900,
    ]


def test_skips_unapproved_and_unskilled_providers():
    data = make_instance(
        [
            make_provider("P001", approved=False),
            make_provider("P002", skills={}),
        ],
        [make_task("T001")],
    )

    routes = assign_b2(data)

    assert all(not route for route in routes.values())


def test_respects_provider_service_radius():
    data = make_instance(
        [
            make_provider("P001", radius=0.1),
            make_provider("P002", longitude=73.06),
        ],
        [make_task("T001", longitude=73.052)],
    )

    routes = assign_b2(data)

    assert routes["P001"] == []
    assert [task.task_id for task in routes["P002"]] == ["T001"]


def test_tries_next_ranked_provider_when_first_is_infeasible():
    data = make_instance(
        [
            make_provider("P001", capacity=45, rating=5.0),
            make_provider("P002", capacity=240, rating=3.5),
        ],
        [
            make_task("T001", deadline=700),
            make_task("T002", earliest=600, deadline=800),
        ],
    )

    routes = assign_b2(data)

    assert [task.task_id for task in routes["P001"]] == ["T001"]
    assert [task.task_id for task in routes["P002"]] == ["T002"]


def test_evaluator_returns_only_feasible_non_empty_routes():
    data = make_instance(
        [
            make_provider("P001"),
            make_provider("P002", longitude=73.06),
        ],
        [
            make_task("T001"),
            make_task("T002", earliest=600),
        ],
    )

    results = evaluate_b2(data)

    assert results
    assert all(result.feasible for result in results)

    assigned_ids = [
        visit.task_id
        for result in results
        for visit in result.visits
    ]

    assert len(assigned_ids) == len(set(assigned_ids))


def test_handles_no_providers():
    data = make_instance([], [make_task("T001")])

    assert evaluate_b2(data) == []