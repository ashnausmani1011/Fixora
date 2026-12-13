"""B3 fixed-assignment 2-opt route improvement for Fixora."""


from fixora.algorithms.b2 import assign_b2
from fixora.algorithms.feasibility import (
    RouteCheckResult,
    check_route_feasibility,
)
from fixora.simulator.models import SimulationInstance, Task


def improve_route_2opt(
    provider,
    route: list[Task],
    weekday: int,
    circuity_factor: float,
    speed_kmph: float,
) -> list[Task]:
    """Improve one feasible route using strictly improving 2-opt reversals."""
    current = list(route)

    current_check = check_route_feasibility(
        provider,
        current,
        weekday,
        circuity_factor,
        speed_kmph,
    )

    if not current_check.feasible:
        raise ValueError("B3 requires a feasible initial route.")

    while len(current) >= 2:
        best_route = None
        best_travel = current_check.travel_minutes

        for start in range(len(current) - 1):
            for end in range(start + 1, len(current)):
                candidate = (
                    current[:start]
                    + list(reversed(current[start : end + 1]))
                    + current[end + 1 :]
                )

                result = check_route_feasibility(
                    provider,
                    candidate,
                    weekday,
                    circuity_factor,
                    speed_kmph,
                )

                if result.feasible and result.travel_minutes < best_travel:
                    best_route = candidate
                    best_travel = result.travel_minutes

        if best_route is None:
            break

        current = best_route
        current_check = check_route_feasibility(
            provider,
            current,
            weekday,
            circuity_factor,
            speed_kmph,
        )

    return current


def assign_b3(instance: SimulationInstance) -> dict[str, list[Task]]:
    """Apply 2-opt to B2 routes without changing provider assignments."""
    routes = assign_b2(instance)

    weekday = instance.planning_date.isoweekday()
    circuity = instance.parameters["circuity_factor"]
    speed = instance.parameters["speed_kmph"]

    providers = {
        provider.provider_id: provider
        for provider in instance.providers
    }

    return {
        provider_id: (
            improve_route_2opt(
                providers[provider_id],
                route,
                weekday,
                circuity,
                speed,
            )
            if route
            else []
        )
        for provider_id, route in routes.items()
    }


def evaluate_b3(
    instance: SimulationInstance,
) -> list[RouteCheckResult]:
    """Return independently checked, non-empty B3 provider routes."""
    routes = assign_b3(instance)
    weekday = instance.planning_date.isoweekday()

    return [
        check_route_feasibility(
            provider=provider,
            route=routes[provider.provider_id],
            weekday=weekday,
            circuity_factor=instance.parameters["circuity_factor"],
            speed_kmph=instance.parameters["speed_kmph"],
        )
        for provider in instance.providers
        if routes[provider.provider_id]
    ]