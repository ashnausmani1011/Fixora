"""Exactness comparison tests for Tier A against the F3 heuristic."""

from datetime import date

from fixora.algorithms.f3_solver import solve_f3
from fixora.algorithms.tier_a import solve_tier_a
from fixora.simulator.models import (
    Location,
    Provider,
    ProviderAvailability,
    SimulationInstance,
    Task,
)


def make_provider(pid, longitude=73.05):
    return Provider(
        provider_id=pid,
        base_location=Location(19.05, longitude),
        service_radius_km=20.0,
        max_daily_minutes=240,
        skills={"cleaning": 3},
        availability=[ProviderAvailability(2, 540, 1020)],
        rating_sum=45.0,
        rating_count=10,
        approved=True,
    )


def make_task(tid, earliest=540, deadline=900, service=45):
    location = Location(19.05, 73.05)
    return Task(
        tid, f"C-{tid}", "cleaning", location, location,
        service, earliest, deadline,
    )


def test_tier_a_objective_is_no_worse_than_f3():
    instance = SimulationInstance(
        planning_date=date(2026, 11, 10),
        seed=7,
        customers=[],
        providers=[
            make_provider("P001"),
            make_provider("P002", longitude=73.06),
        ],
        tasks=[
            make_task("T001"),
            make_task("T002", earliest=600),
            make_task("T003", earliest=660),
        ],
        parameters={
            "circuity_factor": 1.3,
            "speed_kmph": 30.0,
        },
    )

    exact_result = solve_tier_a(instance)
    heuristic_result = solve_f3(instance, local_search_seconds=0)

    assert (
        exact_result.objective.objective_pair
        <= heuristic_result.objective.objective_pair
    )
