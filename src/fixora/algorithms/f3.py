
"""F3 route state and constant-time feasible insertion checks."""

from dataclasses import dataclass

from fixora.algorithms.geo import travel_minutes
from fixora.algorithms.time_utils import ProviderShift
from fixora.simulator.models import Provider, Task


@dataclass(frozen=True)
class ScheduledVisit:
    """Cached schedule information for one route visit."""

    task: Task
    start_minute: int
    finish_minute: int
    waiting_minutes: int
    forward_slack: int


@dataclass(frozen=True)
class RouteState:
    """Forward schedule and capacity state for a provider route."""

    visits: tuple[ScheduledVisit, ...]
    travel_minutes: int
    service_minutes: int
    load_minutes: int
    capacity_minutes: int


@dataclass(frozen=True)
class InsertionCheck:
    """Result of checking one insertion position."""

    feasible: bool
    start_minute: int | None = None
    delta_travel_minutes: int = 0
    delta_load_minutes: int = 0
    reason: str | None = None


def build_route_state(
    provider: Provider,
    route: list[Task],
    shift: ProviderShift,
    circuity_factor: float,
    speed_kmph: float,
) -> RouteState | None:
    """Build route timings and forward slack in O(k) time."""

    if shift.capacity_minutes <= 0:
        return None

    starts: list[int] = []
    finishes: list[int] = []
    waiting: list[int] = []
    travel_legs: list[int] = []

    current_location = provider.base_location
    current_time = shift.start_minute
    total_travel = 0
    total_service = 0

    for task in route:
        travel = travel_minutes(
            current_location,
            task.entry_location,
            circuity_factor,
            speed_kmph,
        )

        arrival = current_time + travel
        start = max(task.earliest_start, arrival)
        finish = start + task.service_minutes

        latest_start = min(
            task.deadline - task.service_minutes,
            shift.end_minute - task.service_minutes,
        )

        if start > latest_start:
            return None

        starts.append(start)
        finishes.append(finish)
        waiting.append(start - arrival)
        travel_legs.append(travel)

        total_travel += travel
        total_service += task.service_minutes

        current_location = task.exit_location
        current_time = finish

    total_load = total_service + total_travel

    if total_load > shift.capacity_minutes:
        return None

    slack = [0] * len(route)

    if route:
        last = len(route) - 1
        last_latest = min(
            route[last].deadline - route[last].service_minutes,
            shift.end_minute - route[last].service_minutes,
        )
        slack[last] = last_latest - starts[last]

        for index in range(last - 1, -1, -1):
            latest = min(
                route[index].deadline - route[index].service_minutes,
                shift.end_minute - route[index].service_minutes,
            )

            slack[index] = min(
                latest - starts[index],
                waiting[index + 1] + slack[index + 1],
            )

    visits = tuple(
        ScheduledVisit(
            task=task,
            start_minute=starts[index],
            finish_minute=finishes[index],
            waiting_minutes=waiting[index],
            forward_slack=slack[index],
        )
        for index, task in enumerate(route)
    )

    return RouteState(
        visits=visits,
        travel_minutes=total_travel,
        service_minutes=total_service,
        load_minutes=total_load,
        capacity_minutes=shift.capacity_minutes,
    )


def check_insertion(
    provider: Provider,
    route: list[Task],
    state: RouteState,
    task: Task,
    shift: ProviderShift,
    insertion_index: int,
    circuity_factor: float,
    speed_kmph: float,
) -> InsertionCheck:
    """Check one insertion position in O(1) time."""

    if not 0 <= insertion_index <= len(route):
        raise ValueError("Insertion index is outside the route.")

    if len(state.visits) != len(route):
        raise ValueError("Route state does not match the supplied route.")

    if state.capacity_minutes != shift.capacity_minutes:
        raise ValueError("Route state capacity does not match the shift.")

    latest_task_start = min(
        task.deadline - task.service_minutes,
        shift.end_minute - task.service_minutes,
    )

    if insertion_index == 0:
        previous_location = provider.base_location
        previous_finish = shift.start_minute
    else:
        previous_visit = state.visits[insertion_index - 1]
        previous_location = previous_visit.task.exit_location
        previous_finish = previous_visit.finish_minute

    travel_to_task = travel_minutes(
        previous_location,
        task.entry_location,
        circuity_factor,
        speed_kmph,
    )

    task_start = max(
        task.earliest_start,
        previous_finish + travel_to_task,
    )

    if task_start > latest_task_start:
        return InsertionCheck(
            False,
            reason="Inserted task misses its time window or shift.",
        )

    task_finish = task_start + task.service_minutes

    if insertion_index < len(route):
        next_visit = state.visits[insertion_index]
        next_task = next_visit.task

        travel_to_next = travel_minutes(
            task.exit_location,
            next_task.entry_location,
            circuity_factor,
            speed_kmph,
        )

        previous_to_next = travel_minutes(
            previous_location,
            next_task.entry_location,
            circuity_factor,
            speed_kmph,
        )

        next_start_after = max(
            next_task.earliest_start,
            task_finish + travel_to_next,
        )

        push = next_start_after - next_visit.start_minute

        if push > next_visit.forward_slack:
            return InsertionCheck(
                False,
                reason="Insertion exceeds the successor's forward slack.",
            )

        delta_travel = (
            travel_to_task
            + travel_to_next
            - previous_to_next
        )
    else:
        delta_travel = travel_to_task

    delta_load = task.service_minutes + delta_travel

    if state.load_minutes + delta_load > state.capacity_minutes:
        return InsertionCheck(
            False,
            reason="Insertion exceeds provider capacity.",
        )

    return InsertionCheck(
        feasible=True,
        start_minute=task_start,
        delta_travel_minutes=delta_travel,
        delta_load_minutes=delta_load,
    )


def insert_task(
    route: list[Task],
    task: Task,
    insertion_index: int,
) -> list[Task]:
    """Return a new route with the task inserted."""

    if not 0 <= insertion_index <= len(route):
        raise ValueError("Insertion index is outside the route.")

    return [
        *route[:insertion_index],
        task,
        *route[insertion_index:],
    ]
