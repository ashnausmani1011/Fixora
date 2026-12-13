"""Independent exhaustive exact solver for small F3 instances."""

from dataclasses import dataclass
from itertools import product

from fixora.algorithms.f3_objective import (
    ObjectiveBreakdown,
    ObjectiveNormalizers,
    _eligible_pairs,
    compute_normalizers,
    evaluate_objective,
)
from fixora.algorithms.feasibility import check_route_feasibility
from fixora.simulator.models import Provider, SimulationInstance, Task

type TaskSet = frozenset[str]


@dataclass(frozen=True)
class TierAResult:
    """Result and search counts from the exhaustive Tier A solver."""

    routes: dict[str, list[Task]]
    objective: ObjectiveBreakdown
    normalizers: ObjectiveNormalizers
    unassigned_task_ids: tuple[str, ...]
    assignments_evaluated: int
    route_subsets_evaluated: int


def _route_table_for_provider(
    instance: SimulationInstance,
    provider: Provider,
    tasks: list[Task],
) -> dict[TaskSet, tuple[list[Task], int]]:
    """Find the minimum-travel feasible route for every feasible subset.

    Depth-first enumeration explores every feasible task ordering. Infeasible
    prefixes are pruned because adding more visits cannot make that prefix
    feasible.
    """
    weekday = instance.planning_date.isoweekday()
    circuity = instance.parameters["circuity_factor"]
    speed = instance.parameters["speed_kmph"]

    best: dict[TaskSet, tuple[list[Task], int]] = {
        frozenset(): ([], 0)
    }

    def visit(route: list[Task], remaining: tuple[Task, ...]) -> None:
        if route:
            check = check_route_feasibility(
                provider,
                route,
                weekday,
                circuity,
                speed,
            )
            if not check.feasible:
                return

            key = frozenset(task.task_id for task in route)
            previous = best.get(key)

            route_ids = tuple(task.task_id for task in route)
            previous_ids = (
                tuple(task.task_id for task in previous[0])
                if previous is not None
                else None
            )

            if (
                previous is None
                or check.travel_minutes < previous[1]
                or (
                    check.travel_minutes == previous[1]
                    and route_ids < previous_ids
                )
            ):
                best[key] = (route.copy(), check.travel_minutes)

        for index, task in enumerate(remaining):
            next_remaining = remaining[:index] + remaining[index + 1 :]
            route.append(task)
            visit(route, next_remaining)
            route.pop()

    visit([], tuple(tasks))
    return best


def solve_tier_a(instance: SimulationInstance) -> TierAResult:
    """Exhaustively find the lexicographically optimal small-instance plan.

    For each provider, feasible routes are enumerated for every eligible
    task subset. The solver then enumerates all assignments of tasks to an
    eligible provider or to the unassigned option.

    This solver is intended for small benchmark instances, not production
    workloads.
    """
    normalizers = compute_normalizers(instance)
    eligible_pairs = _eligible_pairs(instance)

    provider_by_id = {
        provider.provider_id: provider for provider in instance.providers
    }
    provider_ids = [provider.provider_id for provider in instance.providers]

    eligible_tasks_by_provider: dict[str, list[Task]] = {
        provider_id: [] for provider_id in provider_ids
    }

    for task in instance.tasks:
        for provider_id in provider_ids:
            if provider_id in eligible_pairs[task.task_id]:
                eligible_tasks_by_provider[provider_id].append(task)

    route_tables: dict[
        str, dict[TaskSet, tuple[list[Task], int]]
    ] = {}

    route_subsets_evaluated = 0

    for provider_id in provider_ids:
        table = _route_table_for_provider(
            instance,
            provider_by_id[provider_id],
            eligible_tasks_by_provider[provider_id],
        )
        route_tables[provider_id] = table
        route_subsets_evaluated += len(table)

    choices: list[tuple[str | None, ...]] = []

    for task in instance.tasks:
        eligible_provider_ids = tuple(
            provider_id
            for provider_id in provider_ids
            if provider_id in eligible_pairs[task.task_id]
        )
        choices.append((*eligible_provider_ids, None))

    best_routes: dict[str, list[Task]] = {
        provider_id: [] for provider_id in provider_ids
    }
    best_objective: ObjectiveBreakdown | None = None
    assignments_evaluated = 0

    for assignment in product(*choices):
        assignments_evaluated += 1

        assigned_by_provider: dict[str, list[Task]] = {
            provider_id: [] for provider_id in provider_ids
        }

        for task, provider_id in zip(instance.tasks, assignment, strict=True):
            if provider_id is not None:
                assigned_by_provider[provider_id].append(task)

        candidate_routes: dict[str, list[Task]] = {}
        feasible_assignment = True

        for provider_id in provider_ids:
            task_set = frozenset(
                task.task_id for task in assigned_by_provider[provider_id]
            )
            route_entry = route_tables[provider_id].get(task_set)

            if route_entry is None:
                feasible_assignment = False
                break

            candidate_routes[provider_id] = route_entry[0]

        if not feasible_assignment:
            continue

        objective = evaluate_objective(
            instance,
            candidate_routes,
            normalizers,
        )

        if (
            best_objective is None
            or objective.objective_pair < best_objective.objective_pair
        ):
            best_objective = objective
            best_routes = candidate_routes

    if best_objective is None:
        raise RuntimeError("Tier A could not find a feasible assignment.")

    assigned_ids = {
        task.task_id
        for route in best_routes.values()
        for task in route
    }
    unassigned_ids = tuple(
        sorted(
            task.task_id
            for task in instance.tasks
            if task.task_id not in assigned_ids
        )
    )

    return TierAResult(
        routes=best_routes,
        objective=best_objective,
        normalizers=normalizers,
        unassigned_task_ids=unassigned_ids,
        assignments_evaluated=assignments_evaluated,
        route_subsets_evaluated=route_subsets_evaluated,
    )

