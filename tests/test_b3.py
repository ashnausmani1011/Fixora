"""Tests for the B3 fixed-assignment 2-opt improvement."""

from datetime import date

from fixora.algorithms.b2 import assign_b2
from fixora.algorithms.b3 import (
    assign_b3,
    evaluate_b3,
    improve_route_2opt,
)
from fixora.algorithms.feasibility import check_route_feasibility
from fixora.simulator.models import (
    Location,
    Provider,
    ProviderAvailability,
    SimulationInstance,
    Task,
)


def make_provider(pid="P001", capacity=480):
    return Provider(
        provider_id=pid,
        base_location=Location(19.05, 73.05),
        service_radius_km=20.0,
        max_daily_minutes=capacity,
        skills={"cleaning": 3},
        availability=[ProviderAvailability(2, 540, 1020)],
        rating_sum=45.0,
        rating_count=10,
        approved=True,
    )


def make_task(tid, longitude, *, earliest=540, deadline=1000, service=30):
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


def route_travel(provider, route):
    return check_route_feasibility(
        provider,
        route,
        2,
        1.3,
        30.0,
    ).travel_minutes


def test_two_opt_reduces_travel_for_crossing_route():
    provider = make_provider()
    route = [
        make_task("T001", 73.02),
        make_task("T002", 73.08),
        make_task("T003", 73.03),
    ]

    original_travel = route_travel(provider, route)

    improved = improve_route_2opt(
        provider, route, 2, 1.3, 30.0
    )

    assert route_travel(provider, improved) < original_travel
    assert {task.task_id for task in improved} == {
        task.task_id for task in route
    }


def test_two_opt_preserves_task_membership():
    provider = make_provider()
    route = [
        make_task("T001", 73.02),
        make_task("T002", 73.08),
        make_task("T003", 73.03),
    ]

    improved = improve_route_2opt(
        provider, route, 2, 1.3, 30.0
    )

    assert sorted(task.task_id for task in improved) == sorted(
        task.task_id for task in route
    )


def test_two_opt_rejects_infeasible_initial_route():
    provider = make_provider(capacity=30)
    route = [
        make_task("T001", 73.02, service=60),
        make_task("T002", 73.08, service=60),
    ]

    try:
        improve_route_2opt(provider, route, 2, 1.3, 30.0)
    except ValueError as error:
        assert "feasible initial route" in str(error)
    else:
        raise AssertionError("Expected infeasible route to be rejected.")


def test_two_opt_does_not_mutate_original_route():
    provider = make_provider()
    route = [
        make_task("T001", 73.02),
        make_task("T002", 73.08),
        make_task("T003", 73.03),
    ]
    original_ids = [task.task_id for task in route]

    improve_route_2opt(provider, route, 2, 1.3, 30.0)

    assert [task.task_id for task in route] == original_ids


def test_b3_keeps_b2_provider_assignments_fixed():
    data = make_instance(
        [make_provider("P001"), make_provider("P002")],
        [
            make_task("T001", 73.02),
            make_task("T002", 73.08),
            make_task("T003", 73.03),
        ],
    )

    b2_routes = assign_b2(data)
    b3_routes = assign_b3(data)

    b2_assignments = {
        pid: sorted(task.task_id for task in route)
        for pid, route in b2_routes.items()
    }
    b3_assignments = {
        pid: sorted(task.task_id for task in route)
        for pid, route in b3_routes.items()
    }

    assert b3_assignments == b2_assignments


def test_b3_travel_is_never_worse_than_b2():
    data = make_instance(
        [make_provider("P001"), make_provider("P002")],
        [
            make_task("T001", 73.02),
            make_task("T002", 73.08),
            make_task("T003", 73.03),
            make_task("T004", 73.07),
        ],
    )

    b2_routes = assign_b2(data)
    b3_routes = assign_b3(data)

    providers = {
        provider.provider_id: provider
        for provider in data.providers
    }

    b2_travel = sum(
        route_travel(providers[pid], route)
        for pid, route in b2_routes.items()
        if route
    )
    b3_travel = sum(
        route_travel(providers[pid], route)
        for pid, route in b3_routes.items()
        if route
    )

    assert b3_travel <= b2_travel


def test_evaluator_returns_only_feasible_routes():
    data = make_instance(
        [make_provider("P001"), make_provider("P002")],
        [
            make_task("T001", 73.02),
            make_task("T002", 73.08),
            make_task("T003", 73.03),
        ],
    )

    results = evaluate_b3(data)

    assert all(result.feasible for result in results)


def test_two_opt_keeps_already_optimal_route():
    provider = make_provider()
    route = [
        make_task("T001", 73.04),
        make_task("T002", 73.03),
        make_task("T003", 73.02),
    ]

    improved = improve_route_2opt(
        provider, route, 2, 1.3, 30.0
    )

    assert [task.task_id for task in improved] == [
        task.task_id for task in route
    ]