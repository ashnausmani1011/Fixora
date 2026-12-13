"""Tests for Fixora simulation metrics."""

import pytest

from fixora.algorithms.feasibility import (
    RouteCheckResult,
    VisitTiming,
)
from fixora.simulator.metrics import calculate_metrics


@pytest.fixture
def feasible_route() -> RouteCheckResult:
    return RouteCheckResult(
        feasible=True,
        visits=(
            VisitTiming("T1", 540, 600, 10),
            VisitTiming("T2", 630, 690, 20),
        ),
        travel_minutes=30,
        service_minutes=120,
        capacity_minutes=240,
    )


def test_metrics_calculate_assignment_rate(
    feasible_route: RouteCheckResult,
) -> None:
    metrics = calculate_metrics(4, [feasible_route])

    assert metrics.total_tasks == 4
    assert metrics.assigned_tasks == 2
    assert metrics.unassigned_tasks == 2
    assert metrics.assignment_rate == 0.5


def test_metrics_calculate_travel_service_and_waiting(
    feasible_route: RouteCheckResult,
) -> None:
    metrics = calculate_metrics(2, [feasible_route])

    assert metrics.total_travel_minutes == 30
    assert metrics.total_service_minutes == 120
    assert metrics.total_waiting_minutes == 30


def test_metrics_calculate_provider_utilization(
    feasible_route: RouteCheckResult,
) -> None:
    metrics = calculate_metrics(2, [feasible_route])

    assert metrics.provider_utilization == pytest.approx(0.625)


def test_infeasible_routes_are_excluded(
    feasible_route: RouteCheckResult,
) -> None:
    infeasible_route = RouteCheckResult(
        feasible=False,
        visits=(),
        travel_minutes=20,
        service_minutes=60,
        capacity_minutes=240,
        reason="Test infeasible route.",
    )

    metrics = calculate_metrics(
        4,
        [feasible_route, infeasible_route],
    )

    assert metrics.assigned_tasks == 2
    assert metrics.total_travel_minutes == 30
    assert metrics.total_service_minutes == 120


def test_empty_simulation_returns_zero_metrics() -> None:
    metrics = calculate_metrics(0, [])

    assert metrics.assignment_rate == 0.0
    assert metrics.provider_utilization == 0.0
    assert metrics.assigned_tasks == 0
    assert metrics.unassigned_tasks == 0


def test_negative_total_tasks_are_rejected() -> None:
    with pytest.raises(ValueError):
        calculate_metrics(-1, [])


def test_routes_with_zero_total_tasks_are_rejected(
    feasible_route: RouteCheckResult,
) -> None:
    with pytest.raises(ValueError):
        calculate_metrics(0, [feasible_route])


def test_duplicate_task_assignments_are_rejected(
    feasible_route: RouteCheckResult,
) -> None:
    with pytest.raises(ValueError, match="more than once"):
        calculate_metrics(2, [feasible_route, feasible_route])


def test_assigned_tasks_cannot_exceed_total_tasks(
    feasible_route: RouteCheckResult,
) -> None:
    with pytest.raises(ValueError, match="exceed"):
        calculate_metrics(1, [feasible_route])