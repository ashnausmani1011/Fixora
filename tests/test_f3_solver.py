"""Tests for the F3 Regret-2 solver."""

from datetime import date

from fixora.algorithms.f3_solver import solve_f3
from fixora.simulator.models import (
    Location,
    Provider,
    ProviderAvailability,
    SimulationInstance,
    Task,
)


def make_provider(pid, *, approved=True, capacity=240, longitude=73.05, skills=None):
    return Provider(
        provider_id=pid,
        base_location=Location(19.05, longitude),
        service_radius_km=20.0,
        max_daily_minutes=capacity,
        skills={"cleaning": 3} if skills is None else skills,
        availability=[ProviderAvailability(2, 540, 1020)],
        rating_sum=45.0,
        rating_count=10,
        approved=approved,
    )


def make_task(tid, *, earliest=540, deadline=900, service=45, longitude=73.05):
    loc = Location(19.05, longitude)
    return Task(tid, f"C-{tid}", "cleaning", loc, loc, service, earliest, deadline)


def make_instance(providers, tasks):
    return SimulationInstance(
        planning_date=date(2026, 11, 10),
        seed=7,
        customers=[],
        providers=providers,
        tasks=tasks,
        parameters={"circuity_factor": 1.3, "speed_kmph": 30.0},
    )


def test_assigns_feasible_tasks_and_returns_explanations():
    data = make_instance(
        [make_provider("P001"), make_provider("P002", longitude=73.06)],
        [make_task("T001"), make_task("T002", earliest=600), make_task("T003", earliest=660)],
    )
    result = solve_f3(data, local_search_seconds=0)
    assigned = [task.task_id for route in result.routes.values() for task in route]
    assert sorted(assigned) == ["T001", "T002", "T003"]
    assert result.unassigned_task_ids == ()
    assert len(result.explanations) == 3
    assert all(0 <= item.static_fit <= 1 for item in result.explanations)


def test_never_assigns_to_unapproved_or_unskilled_provider():
    data = make_instance(
        [make_provider("P001", approved=False), make_provider("P002", skills={})],
        [make_task("T001")],
    )
    result = solve_f3(data, local_search_seconds=0)
    assert result.unassigned_task_ids == ("T001",)
    assert all(not route for route in result.routes.values())


def test_leaves_task_unassigned_when_no_provider_is_eligible():
    data = make_instance([make_provider("P001", approved=False)], [make_task("T001")])
    result = solve_f3(data, local_search_seconds=0)
    assert result.unassigned_task_ids == ("T001",)
    assert result.objective.unassigned_tasks == 1


def test_respects_provider_capacity():
    data = make_instance(
        [make_provider("P001", capacity=60)],
        [make_task("T001", service=40), make_task("T002", service=40)],
    )
    result = solve_f3(data, local_search_seconds=0)
    assert sum(map(len, result.routes.values())) == 1
    assert len(result.unassigned_task_ids) == 1


def test_is_deterministic_without_local_search():
    data = make_instance(
        [make_provider("P001"), make_provider("P002", longitude=73.06)],
        [make_task("T001"), make_task("T002", earliest=600), make_task("T003", earliest=660)],
    )
    first = solve_f3(data, local_search_seconds=0)
    second = solve_f3(data, local_search_seconds=0)

    def ids(result):
        return {pid: [t.task_id for t in route] for pid, route in result.routes.items()}

    assert ids(first) == ids(second)
    assert first.objective.objective_pair == second.objective.objective_pair


def test_rejects_negative_local_search_limit():
    data = make_instance([make_provider("P001")], [make_task("T001")])
    try:
        solve_f3(data, local_search_seconds=-1)
    except ValueError as error:
        assert "cannot be negative" in str(error)
    else:
        raise AssertionError("Expected ValueError")

def test_leaves_task_unassigned_when_provider_has_no_availability():
    provider = make_provider("P001")
    provider.availability = []

    data = make_instance([provider], [make_task("T001")])

    result = solve_f3(data, local_search_seconds=0)

    assert result.unassigned_task_ids == ("T001",)
    assert all(not route for route in result.routes.values())


def test_leaves_task_unassigned_when_outside_provider_shift():
    data = make_instance(
        [make_provider("P001")],
        [make_task("T001", earliest=1020, deadline=1140, service=30)],
    )

    result = solve_f3(data, local_search_seconds=0)

    assert result.unassigned_task_ids == ("T001",)
    assert all(not route for route in result.routes.values())