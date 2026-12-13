"""Tests for the independent Tier A exact solver."""

from datetime import date

from fixora.algorithms.f3_objective import evaluate_objective
from fixora.algorithms.feasibility import check_route_feasibility
from fixora.algorithms.tier_a import solve_tier_a
from fixora.simulator.models import (
    Location,
    Provider,
    ProviderAvailability,
    SimulationInstance,
    Task,
)


def make_provider(
    pid: str,
    *,
    approved: bool = True,
    capacity: int = 240,
    longitude: float = 73.05,
) -> Provider:
    return Provider(
        provider_id=pid,
        base_location=Location(19.05, longitude),
        service_radius_km=20.0,
        max_daily_minutes=capacity,
        skills={"cleaning": 3},
        availability=[ProviderAvailability(2, 540, 1020)],
        rating_sum=45.0,
        rating_count=10,
        approved=approved,
    )


def make_task(
    tid: str,
    *,
    earliest: int = 540,
    deadline: int = 900,
    service: int = 45,
    longitude: float = 73.05,
) -> Task:
    location = Location(19.05, longitude)
    return Task(
        tid,
        f"C-{tid}",
        "cleaning",
        location,
        location,
        service,
        earliest,
        deadline,
    )


def make_instance(
    providers: list[Provider],
    tasks: list[Task],
) -> SimulationInstance:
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


def test_assigns_all_feasible_tasks() -> None:
    instance = make_instance(
        [make_provider("P001"), make_provider("P002", longitude=73.06)],
        [
            make_task("T001"),
            make_task("T002", earliest=600),
            make_task("T003", earliest=660),
        ],
    )

    result = solve_tier_a(instance)

    assigned = [
        task.task_id
        for route in result.routes.values()
        for task in route
    ]

    assert sorted(assigned) == ["T001", "T002", "T003"]
    assert result.unassigned_task_ids == ()
    assert result.objective.objective_pair[0] == 0


def test_never_assigns_to_unapproved_provider() -> None:
    instance = make_instance(
        [make_provider("P001", approved=False)],
        [make_task("T001")],
    )

    result = solve_tier_a(instance)

    assert result.unassigned_task_ids == ("T001",)
    assert result.routes == {"P001": []}


def test_respects_provider_capacity() -> None:
    instance = make_instance(
        [make_provider("P001", capacity=60)],
        [
            make_task("T001", service=40),
            make_task("T002", service=40),
        ],
    )

    result = solve_tier_a(instance)

    assert sum(len(route) for route in result.routes.values()) == 1
    assert len(result.unassigned_task_ids) == 1


def test_is_deterministic() -> None:
    instance = make_instance(
        [make_provider("P001"), make_provider("P002", longitude=73.06)],
        [make_task("T001"), make_task("T002", earliest=600)],
    )

    first = solve_tier_a(instance)
    second = solve_tier_a(instance)

    first_ids = {
        pid: [task.task_id for task in route]
        for pid, route in first.routes.items()
    }
    second_ids = {
        pid: [task.task_id for task in route]
        for pid, route in second.routes.items()
    }

    assert first_ids == second_ids
    assert first.objective.objective_pair == second.objective.objective_pair


def test_objective_matches_independent_evaluation() -> None:
    instance = make_instance(
        [make_provider("P001"), make_provider("P002", longitude=73.06)],
        [make_task("T001"), make_task("T002", earliest=600)],
    )

    result = solve_tier_a(instance)
    independently_evaluated = evaluate_objective(
        instance,
        result.routes,
        result.normalizers,
    )

    assert result.objective == independently_evaluated


def test_every_returned_route_passes_independent_checker() -> None:
    instance = make_instance(
        [make_provider("P001"), make_provider("P002", longitude=73.06)],
        [make_task("T001"), make_task("T002", earliest=600)],
    )

    result = solve_tier_a(instance)

    for provider in instance.providers:
        check = check_route_feasibility(
            provider,
            result.routes[provider.provider_id],
            instance.planning_date.isoweekday(),
            instance.parameters["circuity_factor"],
            instance.parameters["speed_kmph"],
        )
        assert check.feasible


def test_reports_search_counts() -> None:
    instance = make_instance(
        [make_provider("P001")],
        [make_task("T001")],
    )

    result = solve_tier_a(instance)

    assert result.assignments_evaluated == 2
    assert result.route_subsets_evaluated >= 2
