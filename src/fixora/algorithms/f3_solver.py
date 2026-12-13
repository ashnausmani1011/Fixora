"""Regret-2 joint assignment and scheduling solver for Fixora F3."""

from __future__ import annotations

from dataclasses import dataclass
from math import inf
from time import monotonic

from fixora.algorithms.f3 import build_route_state, check_insertion, insert_task
from fixora.algorithms.f3_objective import (
    ObjectiveBreakdown,
    ObjectiveNormalizers,
    _eligible_pairs,
    compute_normalizers,
    evaluate_objective,
    static_provider_fit,
)
from fixora.algorithms.feasibility import check_route_feasibility
from fixora.algorithms.geo import haversine_distance, travel_minutes
from fixora.algorithms.time_utils import shift_for
from fixora.simulator.models import SimulationInstance, Task


@dataclass(frozen=True)
class TaskAssignmentExplanation:
    task_id: str
    provider_id: str
    scheduled_start_minute: int
    static_fit: float
    inbound_travel_minutes: int
    service_minutes: int


@dataclass(frozen=True)
class F3Result:
    routes: dict[str, list[Task]]
    objective: ObjectiveBreakdown
    normalizers: ObjectiveNormalizers
    unassigned_task_ids: tuple[str, ...]
    explanations: tuple[TaskAssignmentExplanation, ...]
    local_search_iterations: int


@dataclass(frozen=True)
class _Option:
    provider_id: str
    index: int
    route: list[Task]
    delta_j: float


def _state(instance, provider, route):
    shift = shift_for(provider, instance.planning_date.isoweekday())
    if shift is None:
        return None
    return build_route_state(
        provider,
        route,
        shift,
        instance.parameters["circuity_factor"],
        instance.parameters["speed_kmph"],
    )


def _options(instance, task, routes, states, providers, eligible, normalizers, current_j):
    found = []
    for provider_id in sorted(eligible.get(task.task_id, set())):
        provider = providers[provider_id]
        shift = shift_for(provider, instance.planning_date.isoweekday())
        if shift is None or provider_id not in states:
            continue
        route = routes[provider_id]
        state = states[provider_id]
        for index in range(len(route) + 1):
            check = check_insertion(
                provider,
                route,
                state,
                task,
                shift,
                index,
                instance.parameters["circuity_factor"],
                instance.parameters["speed_kmph"],
            )
            if not check.feasible:
                continue
            candidate_routes = dict(routes)
            candidate_routes[provider_id] = insert_task(route, task, index)
            objective = evaluate_objective(instance, candidate_routes, normalizers)
            found.append(
                _Option(
                    provider_id,
                    index,
                    candidate_routes[provider_id],
                    objective.j_rest - current_j,
                )
            )
    return sorted(found, key=lambda x: (x.delta_j, x.provider_id, x.index))


def _valid_routes(instance, routes, providers):
    weekday = instance.planning_date.isoweekday()
    circuity = instance.parameters["circuity_factor"]
    speed = instance.parameters["speed_kmph"]
    for provider_id, route in routes.items():
        if not route:
            continue
        provider = providers[provider_id]
        if not provider.approved:
            return False
        checked = check_route_feasibility(provider, route, weekday, circuity, speed)
        if not checked.feasible:
            return False
        for task in route:
            if provider.skills.get(task.category_id, 0) < 1:
                return False
            if (
                haversine_distance(provider.base_location, task.entry_location)
                > provider.service_radius_km
            ):
                return False
    return True


def _local_search(instance, routes, providers, eligible, normalizers, seconds):
    if seconds <= 0:
        return routes, 0
    stop_at = monotonic() + seconds
    current = {pid: list(route) for pid, route in routes.items()}
    current_obj = evaluate_objective(instance, current, normalizers)
    iterations = 0
    provider_ids = sorted(providers)

    while monotonic() < stop_at:
        best_routes = None
        best_obj = current_obj
        assigned = {t.task_id for route in current.values() for t in route}
        unassigned = [t for t in instance.tasks if t.task_id not in assigned]

        # Insert any still-unassigned task.
        states = {pid: _state(instance, providers[pid], current[pid]) for pid in provider_ids}
        for task in unassigned:
            for pid in sorted(eligible.get(task.task_id, set())):
                state = states.get(pid)
                if state is None:
                    continue
                provider = providers[pid]
                shift = shift_for(provider, instance.planning_date.isoweekday())
                if shift is None:
                    continue
                route = current[pid]
                for index in range(len(route) + 1):
                    check = check_insertion(
                        provider,
                        route,
                        state,
                        task,
                        shift,
                        index,
                        instance.parameters["circuity_factor"],
                        instance.parameters["speed_kmph"],
                    )
                    if not check.feasible:
                        continue
                    candidate = {key: list(value) for key, value in current.items()}
                    candidate[pid] = insert_task(route, task, index)
                    obj = evaluate_objective(instance, candidate, normalizers)
                    if obj.objective_pair < best_obj.objective_pair:
                        best_routes, best_obj = candidate, obj

        # Relocate one task to another position/provider.
        for source_id in provider_ids:
            source_route = current[source_id]
            for source_index, task in enumerate(source_route):
                reduced = source_route[:source_index] + source_route[source_index + 1 :]
                for dest_id in provider_ids:
                    if dest_id not in eligible.get(task.task_id, set()):
                        continue
                    dest_route = reduced if dest_id == source_id else current[dest_id]
                    dest_provider = providers[dest_id]
                    state = _state(instance, dest_provider, dest_route)
                    shift = shift_for(dest_provider, instance.planning_date.isoweekday())
                    if state is None or shift is None:
                        continue
                    for index in range(len(dest_route) + 1):
                        if dest_id == source_id and index == source_index:
                            continue
                        check = check_insertion(
                            dest_provider,
                            dest_route,
                            state,
                            task,
                            shift,
                            index,
                            instance.parameters["circuity_factor"],
                            instance.parameters["speed_kmph"],
                        )
                        if not check.feasible:
                            continue
                        candidate = {key: list(value) for key, value in current.items()}
                        if dest_id == source_id:
                            candidate[source_id] = insert_task(reduced, task, index)
                        else:
                            candidate[source_id] = reduced
                            candidate[dest_id] = insert_task(dest_route, task, index)
                        if not _valid_routes(instance, candidate, providers):
                            continue
                        obj = evaluate_objective(instance, candidate, normalizers)
                        if obj.objective_pair < best_obj.objective_pair:
                            best_routes, best_obj = candidate, obj

        # Swap tasks between different provider routes.
        for a, first_id in enumerate(provider_ids):
            for second_id in provider_ids[a + 1 :]:
                first_route, second_route = current[first_id], current[second_id]
                for i, first_task in enumerate(first_route):
                    if second_id not in eligible.get(first_task.task_id, set()):
                        continue
                    for j, second_task in enumerate(second_route):
                        if first_id not in eligible.get(second_task.task_id, set()):
                            continue
                        candidate = {key: list(value) for key, value in current.items()}
                        candidate[first_id] = first_route[:i] + [second_task] + first_route[i + 1 :]
                        candidate[second_id] = (
                            second_route[:j] + [first_task] + second_route[j + 1 :]
                        )
                        if not _valid_routes(instance, candidate, providers):
                            continue
                        obj = evaluate_objective(instance, candidate, normalizers)
                        if obj.objective_pair < best_obj.objective_pair:
                            best_routes, best_obj = candidate, obj

        if best_routes is None:
            break
        current, current_obj = best_routes, best_obj
        iterations += 1
    return current, iterations


def _explanations(instance, routes, providers):
    output = []
    weekday = instance.planning_date.isoweekday()
    circuity = instance.parameters["circuity_factor"]
    speed = instance.parameters["speed_kmph"]
    for pid in sorted(routes):
        route = routes[pid]
        if not route:
            continue
        provider = providers[pid]
        shift = shift_for(provider, weekday)
        if shift is None:
            continue
        state = build_route_state(provider, route, shift, circuity, speed)
        if state is None:
            continue
        previous = provider.base_location
        for visit in state.visits:
            leg = travel_minutes(previous, visit.task.entry_location, circuity, speed)
            output.append(
                TaskAssignmentExplanation(
                    visit.task.task_id,
                    pid,
                    visit.start_minute,
                    static_provider_fit(provider, visit.task),
                    leg,
                    visit.task.service_minutes,
                )
            )
            previous = visit.task.exit_location
    return tuple(sorted(output, key=lambda x: x.task_id))


def solve_f3(instance: SimulationInstance, *, local_search_seconds: float = 2.0) -> F3Result:
    """Build a feasible plan using Regret-2, then strict-improvement local search."""
    if local_search_seconds < 0:
        raise ValueError("Local-search time limit cannot be negative.")
    missing = {"circuity_factor", "speed_kmph"} - set(instance.parameters)
    if missing:
        raise ValueError(f"Missing simulation parameters: {', '.join(sorted(missing))}")

    providers = {p.provider_id: p for p in instance.providers}
    routes = {pid: [] for pid in sorted(providers)}
    normalizers = compute_normalizers(instance)
    eligible = _eligible_pairs(instance)
    states = {pid: _state(instance, providers[pid], []) for pid in routes}
    states = {pid: state for pid, state in states.items() if state is not None}
    remaining = {task.task_id: task for task in instance.tasks}

    # Recompute alternatives after every assignment; one-option tasks have infinite regret.
    while remaining:
        current = evaluate_objective(instance, routes, normalizers)
        ranked = []
        for task in remaining.values():
            options = _options(
                instance,
                task,
                routes,
                states,
                providers,
                eligible,
                normalizers,
                current.j_rest,
            )
            if not options:
                continue
            regret = inf if len(options) == 1 else options[1].delta_j - options[0].delta_j
            ranked.append(
                ((-regret, task.deadline, task.earliest_start, task.task_id), task, options)
            )
        if not ranked:
            break
        _, selected_task, options = min(ranked, key=lambda item: item[0])
        chosen = options[0]
        routes[chosen.provider_id] = chosen.route
        state = _state(instance, providers[chosen.provider_id], chosen.route)
        if state is None:
            raise RuntimeError("Selected insertion produced an infeasible route.")
        states[chosen.provider_id] = state
        del remaining[selected_task.task_id]

    routes, iterations = _local_search(
        instance, routes, providers, eligible, normalizers, local_search_seconds
    )
    if not _valid_routes(instance, routes, providers):
        raise RuntimeError("F3 solver produced a route that failed validation.")

    assigned = {task.task_id for route in routes.values() for task in route}
    unassigned = tuple(sorted(t.task_id for t in instance.tasks if t.task_id not in assigned))
    return F3Result(
        routes=routes,
        objective=evaluate_objective(instance, routes, normalizers),
        normalizers=normalizers,
        unassigned_task_ids=unassigned,
        explanations=_explanations(instance, routes, providers),
        local_search_iterations=iterations,
    )
