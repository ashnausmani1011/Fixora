"""Evaluation metrics for Fixora simulation results."""

from dataclasses import dataclass

from fixora.algorithms.feasibility import RouteCheckResult


@dataclass(frozen=True)
class SimulationMetrics:
    """Aggregate performance metrics for one simulation run."""

    total_tasks: int
    assigned_tasks: int
    unassigned_tasks: int
    assignment_rate: float
    total_travel_minutes: int
    total_service_minutes: int
    total_waiting_minutes: int
    provider_utilization: float


def calculate_metrics(
    total_tasks: int,
    route_results: list[RouteCheckResult],
) -> SimulationMetrics:
    """Calculate aggregate metrics from independently checked routes."""
    if total_tasks < 0:
        raise ValueError("Total tasks cannot be negative.")

    if total_tasks == 0 and route_results:
        raise ValueError("Routes cannot contain tasks when total_tasks is zero.")

    assigned_task_ids: list[str] = []
    total_travel = 0
    total_service = 0
    total_waiting = 0
    total_capacity = 0

    for result in route_results:
        if not result.feasible:
            continue

        assigned_task_ids.extend(
            visit.task_id for visit in result.visits
        )
        total_travel += result.travel_minutes
        total_service += result.service_minutes
        total_waiting += sum(
            visit.waiting_minutes for visit in result.visits
        )
        total_capacity += result.capacity_minutes

    if len(assigned_task_ids) != len(set(assigned_task_ids)):
        raise ValueError("A task cannot be assigned more than once.")

    assigned = len(assigned_task_ids)

    if assigned > total_tasks:
        raise ValueError("Assigned tasks cannot exceed total tasks.")

    unassigned = total_tasks - assigned
    assignment_rate = (
        assigned / total_tasks if total_tasks else 0.0
    )
    utilization = (
        (total_travel + total_service) / total_capacity
        if total_capacity
        else 0.0
    )

    return SimulationMetrics(
        total_tasks=total_tasks,
        assigned_tasks=assigned,
        unassigned_tasks=unassigned,
        assignment_rate=assignment_rate,
        total_travel_minutes=total_travel,
        total_service_minutes=total_service,
        total_waiting_minutes=total_waiting,
        provider_utilization=utilization,
    )