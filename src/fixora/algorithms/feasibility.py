
"""Independent route feasibility checker for the Fixora simulator."""

from dataclasses import dataclass

from fixora.algorithms.geo import travel_minutes
from fixora.algorithms.time_utils import shift_for
from fixora.simulator.models import Provider, Task


@dataclass(frozen=True)
class VisitTiming:
    """Calculated timing for one visit in a provider's route."""

    task_id: str
    start_minute: int
    finish_minute: int
    waiting_minutes: int


@dataclass(frozen=True)
class RouteCheckResult:
    """Result of independently checking a complete provider route."""

    feasible: bool
    visits: tuple[VisitTiming, ...]
    travel_minutes: int
    service_minutes: int
    capacity_minutes: int
    reason: str | None = None


def check_route_feasibility(
    provider: Provider,
    route: list[Task],
    weekday: int,
    circuity_factor: float,
    speed_kmph: float,
) -> RouteCheckResult:
    """Recompute a complete route and independently verify feasibility."""
    task_ids = [task.task_id for task in route]

    if len(task_ids) != len(set(task_ids)):
        return RouteCheckResult(
            False, (), 0, 0, 0, "Duplicate tasks are not allowed in a route."
        )
    shift = shift_for(provider, weekday)

    if shift is None:
        return RouteCheckResult(
            False, (), 0, 0, 0, "Provider is unavailable."
        )

    current_location = provider.base_location
    current_time = shift.start_minute
    total_travel = 0
    total_service = 0
    timings = []

    for task in route:
        travel = travel_minutes(
            current_location,
            task.entry_location,
            circuity_factor,
            speed_kmph,
        )

        arrival_time = current_time + travel
        start_time = max(task.earliest_start, arrival_time)
        finish_time = start_time + task.service_minutes

        latest_start = min(
            task.deadline - task.service_minutes,
            shift.end_minute - task.service_minutes,
        )

        if start_time > latest_start:
            return RouteCheckResult(
                False,
                tuple(timings),
                total_travel + travel,
                total_service,
                shift.capacity_minutes,
                f"Task {task.task_id} cannot finish within its time window or shift.",
            )

        waiting = start_time - arrival_time

        timings.append(
            VisitTiming(
                task_id=task.task_id,
                start_minute=start_time,
                finish_minute=finish_time,
                waiting_minutes=waiting,
            )
        )

        total_travel += travel
        total_service += task.service_minutes

        if total_service + total_travel > shift.capacity_minutes:
            return RouteCheckResult(
                False,
                tuple(timings),
                total_travel,
                total_service,
                shift.capacity_minutes,
                "Provider's daily capacity is exceeded.",
            )

        current_location = task.exit_location
        current_time = finish_time

    return RouteCheckResult(
        feasible=True,
        visits=tuple(timings),
        travel_minutes=total_travel,
        service_minutes=total_service,
        capacity_minutes=shift.capacity_minutes,
    )
