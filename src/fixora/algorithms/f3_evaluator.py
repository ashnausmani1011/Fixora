
"""Experiment-compatible evaluator for the Fixora F3 solver."""

from fixora.algorithms.f3_solver import solve_f3
from fixora.algorithms.feasibility import (
    RouteCheckResult,
    check_route_feasibility,
)
from fixora.algorithms.time_utils import shift_for
from fixora.simulator.models import SimulationInstance


def evaluate_f3(
    instance: SimulationInstance,
) -> list[RouteCheckResult]:
    """Solve using F3 and independently validate every eligible provider route."""

    result = solve_f3(instance)
    weekday = instance.planning_date.isoweekday()

    route_results = []

    for provider in instance.providers:
        if not provider.approved:
            continue

        shift = shift_for(provider, weekday)

        if shift is None or shift.capacity_minutes <= 0:
            continue

        route = result.routes[provider.provider_id]

        checked = check_route_feasibility(
            provider=provider,
            route=route,
            weekday=weekday,
            circuity_factor=instance.parameters["circuity_factor"],
            speed_kmph=instance.parameters["speed_kmph"],
        )

        if not checked.feasible:
            raise RuntimeError(
                f"F3 route failed independent validation for "
                f"{provider.provider_id}."
            )

        route_results.append(checked)

    return route_results
