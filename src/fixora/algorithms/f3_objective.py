
"""F3 objective calculations for joint matching and scheduling."""

from dataclasses import dataclass
from math import isfinite
from statistics import median

from fixora.algorithms.f2 import _rating_score, _skill_score
from fixora.algorithms.geo import travel_minutes
from fixora.algorithms.time_utils import shift_for
from fixora.simulator.models import (
    Location,
    Provider,
    SimulationInstance,
    Task,
)

TRAVEL_WEIGHT = 1.0
MISMATCH_WEIGHT = 0.5
IMBALANCE_WEIGHT = 0.5


@dataclass(frozen=True)
class ObjectiveNormalizers:
    """Instance-level constants used to normalize the F3 objective."""

    typical_travel_minutes: float
    max_travel_minutes: int
    max_service_minutes: int
    reference_capacity_minutes: float
    max_capacity_minutes: int
    eligible_provider_ids: frozenset[str]


@dataclass(frozen=True)
class ObjectiveBreakdown:
    """Separate components of the lexicographic F3 objective."""

    unassigned_tasks: int
    travel_minutes: int
    mismatch: float
    workload_imbalance: int
    travel_component: float
    mismatch_component: float
    imbalance_component: float
    j_rest: float

    @property
    def objective_pair(self) -> tuple[int, float]:
        """Return the official lexicographic objective."""
        return (self.unassigned_tasks, self.j_rest)


def static_provider_fit(provider: Provider, task: Task) -> float:
    """Calculate F3 static fit using skill and Bayesian rating only."""
    return (
        0.5 * _skill_score(provider, task)
        + 0.5 * _rating_score(provider)
    )


def _travel(
    origin: Location,
    destination: Location,
    instance: SimulationInstance,
) -> int:
    return travel_minutes(
        origin,
        destination,
        instance.parameters["circuity_factor"],
        instance.parameters["speed_kmph"],
    )


def _eligible_pairs(
    instance: SimulationInstance,
) -> dict[str, set[str]]:
    """Apply structural eligibility and earliest-reach pre-filtering."""
    weekday = instance.planning_date.isoweekday()
    eligible: dict[str, set[str]] = {
        task.task_id: set() for task in instance.tasks
    }

    for provider in instance.providers:
        if not provider.approved:
            continue

        shift = shift_for(provider, weekday)

        if shift is None or shift.capacity_minutes <= 0:
            continue

        for task in instance.tasks:
            if provider.skills.get(task.category_id, 0) < 1:
                continue

            from fixora.algorithms.geo import haversine_distance

            distance = haversine_distance(
                provider.base_location,
                task.entry_location,
            )

            if distance > provider.service_radius_km:
                continue

            latest_start = min(
                task.deadline - task.service_minutes,
                shift.end_minute - task.service_minutes,
            )

            earliest_reachable = max(
                task.earliest_start,
                shift.start_minute
                + _travel(provider.base_location, task.entry_location, instance),
            )

            if earliest_reachable <= latest_start:
                eligible[task.task_id].add(provider.provider_id)

    return eligible


def compute_normalizers(
    instance: SimulationInstance,
) -> ObjectiveNormalizers:
    """Compute all fixed objective normalizers once per instance."""
    tasks = instance.tasks
    providers = instance.providers

    weekday = instance.planning_date.isoweekday()
    
    task_hops = [
        _travel(first.exit_location, second.entry_location, instance)
        for first in tasks
        for second in tasks
        if first.task_id != second.task_id
    ]

    typical_travel = max(1.0, float(median(task_hops))) if task_hops else 1.0
    all_locations = [
        provider.base_location for provider in providers
    ]
    all_locations.extend(task.entry_location for task in tasks)
    all_locations.extend(task.exit_location for task in tasks)

    max_travel = max(
        (
            _travel(origin, destination, instance)
            for origin in all_locations
            for destination in all_locations
        ),
        default=0,
    )

    eligible_pairs = _eligible_pairs(instance)

    eligible_provider_ids = frozenset(
        provider_id
        for provider_ids in eligible_pairs.values()
        for provider_id in provider_ids
    )

    capacities = []

    for provider in providers:
        if provider.provider_id not in eligible_provider_ids:
            continue

        shift = shift_for(provider, weekday)

        if shift is not None and shift.capacity_minutes > 0:
            capacities.append(shift.capacity_minutes)

    return ObjectiveNormalizers(
        typical_travel_minutes=typical_travel,
        max_travel_minutes=max_travel,
        max_service_minutes=max(
            (task.service_minutes for task in tasks),
            default=0,
        ),
        reference_capacity_minutes=(
            sum(capacities) / len(capacities) if capacities else 0.0
        ),
        max_capacity_minutes=max(capacities, default=0),
        eligible_provider_ids=eligible_provider_ids,
    )


def evaluate_objective(
    instance: SimulationInstance,
    routes: dict[str, list[Task]],
    normalizers: ObjectiveNormalizers | None = None,
) -> ObjectiveBreakdown:
    """Evaluate the official lexicographic F3 objective."""
    if normalizers is None:
        normalizers = compute_normalizers(instance)

    mismatch_weight = instance.parameters.get(
        "mismatch_weight",
        MISMATCH_WEIGHT,
    )
    if (
        isinstance(mismatch_weight, bool)
        or not isinstance(mismatch_weight, (int, float))
        or not isfinite(mismatch_weight)
        or mismatch_weight < 0
    ):
        raise ValueError("Mismatch weight must be a finite non-negative number.")

    task_by_id = {
        task.task_id: task for task in instance.tasks
    }
    provider_by_id = {
        provider.provider_id: provider for provider in instance.providers
    }

    assigned_ids: list[str] = []

    for provider_id, route in routes.items():
        if provider_id not in provider_by_id:
            raise ValueError(f"Unknown provider: {provider_id}")

        for task in route:
            if task.task_id not in task_by_id:
                raise ValueError(f"Unknown task: {task.task_id}")

            assigned_ids.append(task.task_id)

    if len(assigned_ids) != len(set(assigned_ids)):
        raise ValueError("A task cannot be assigned more than once.")

    unassigned = len(instance.tasks) - len(assigned_ids)

    total_travel = 0
    total_mismatch = 0.0
    service_loads = {
        provider_id: 0
        for provider_id in normalizers.eligible_provider_ids
    }

    for provider_id, route in routes.items():
        if not route:
            continue

        provider = provider_by_id[provider_id]
        current_location = provider.base_location

        for task in route:
            total_travel += _travel(
                current_location,
                task.entry_location,
                instance,
            )

            total_mismatch += 1.0 - static_provider_fit(
                provider,
                task,
            )

            if provider_id in service_loads:
                service_loads[provider_id] += task.service_minutes

            current_location = task.exit_location

    if len(service_loads) <= 1:
        imbalance = 0
    else:
        imbalance = max(service_loads.values()) - min(
            service_loads.values()
        )

    task_count = len(instance.tasks)

    travel_component = (
        TRAVEL_WEIGHT * total_travel
        / (task_count * normalizers.typical_travel_minutes)
        if task_count
        else 0.0
    )

    mismatch_component = (
        mismatch_weight * total_mismatch / task_count
        if task_count
        else 0.0
    )

    imbalance_component = (
        IMBALANCE_WEIGHT * imbalance
        / normalizers.reference_capacity_minutes
        if normalizers.reference_capacity_minutes > 0
        else 0.0
    )

    j_rest = (
        travel_component
        + mismatch_component
        + imbalance_component
    )

    return ObjectiveBreakdown(
        unassigned_tasks=unassigned,
        travel_minutes=total_travel,
        mismatch=total_mismatch,
        workload_imbalance=imbalance,
        travel_component=travel_component,
        mismatch_component=mismatch_component,
        imbalance_component=imbalance_component,
        j_rest=j_rest,
    )
