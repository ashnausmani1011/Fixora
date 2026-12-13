from __future__ import annotations

import json
from dataclasses import asdict
from datetime import date
from pathlib import Path
from statistics import mean
from time import perf_counter

from fixora.algorithms.b1 import assign_b1
from fixora.algorithms.b2 import assign_b2
from fixora.algorithms.b3 import assign_b3
from fixora.algorithms.f3_objective import (
    evaluate_objective,
    static_provider_fit,
)
from fixora.algorithms.f3_solver import solve_f3
from fixora.algorithms.feasibility import check_route_feasibility
from fixora.algorithms.geo import haversine_distance
from fixora.algorithms.tier_a import solve_tier_a
from fixora.algorithms.time_utils import shift_for
from fixora.simulator.generator import generate_instance
from fixora.simulator.metrics import calculate_metrics
from fixora.simulator.scenarios import MEDIUM_SCENARIO, SMALL_SCENARIO

METHODS = {
    "b1": assign_b1,
    "b2": assign_b2,
    "b3": assign_b3,
}

DEFAULT_MISMATCH_WEIGHT = 0.5
HIGH_MISMATCH_WEIGHT = 1.0
LOCAL_SEARCH_SECONDS = 2.0


def _gini(values: list[float]) -> float:
    if not values or sum(values) == 0:
        return 0.0

    ordered = sorted(values)
    count = len(ordered)
    total = sum(ordered)
    weighted_sum = sum(
        (index + 1) * value
        for index, value in enumerate(ordered)
    )

    return 2 * weighted_sum / (count * total) - (count + 1) / count


def _score_routes(instance, routes: dict) -> dict:
    """Independently validate every eligible provider, including idle ones."""

    weekday = instance.planning_date.isoweekday()
    circuity = instance.parameters["circuity_factor"]
    speed = instance.parameters["speed_kmph"]

    eligible_providers = [
        provider
        for provider in instance.providers
        if provider.approved
        and (shift := shift_for(provider, weekday)) is not None
        and shift.capacity_minutes > 0
    ]

    route_results = []
    provider_workloads = []
    fit_values = []
    total_distance_km = 0.0
    on_time_count = 0
    assigned_count = 0

    task_by_id = {
        task.task_id: task
        for task in instance.tasks
    }

    for provider in eligible_providers:
        route = routes.get(provider.provider_id, [])

        result = check_route_feasibility(
            provider=provider,
            route=route,
            weekday=weekday,
            circuity_factor=circuity,
            speed_kmph=speed,
        )

        if not result.feasible:
            raise ValueError(
                f"Infeasible route for {provider.provider_id}: {result.reason}"
            )

        route_results.append(result)
        provider_workloads.append(result.service_minutes)

        current_location = provider.base_location

        for task in route:
            total_distance_km += (
                haversine_distance(
                    current_location,
                    task.entry_location,
                )
                * circuity
            )

            fit_values.append(static_provider_fit(provider, task))
            current_location = task.exit_location

        for visit in result.visits:
            task = task_by_id[visit.task_id]
            assigned_count += 1

            if visit.finish_minute <= task.deadline:
                on_time_count += 1

    metrics = calculate_metrics(
        total_tasks=len(instance.tasks),
        route_results=route_results,
    )

    objective = evaluate_objective(instance, routes)

    return {
        "metrics": asdict(metrics),
        "objective": {
            **asdict(objective),
            "objective_pair": list(objective.objective_pair),
        },
        "additional_metrics": {
            "average_travel_distance_km_per_assigned_task": (
                total_distance_km / assigned_count
                if assigned_count else 0.0
            ),
            "on_time_completion_rate": (
                on_time_count / assigned_count
                if assigned_count else 0.0
            ),
            "provider_workload_gini": _gini(provider_workloads),
            "mean_provider_fit": (
                mean(fit_values) if fit_values else 0.0
            ),
        },
    }


def _run_method(instance, method_name: str, evaluator) -> dict:
    started = perf_counter()
    routes = evaluator(instance)
    elapsed = perf_counter() - started

    result = _score_routes(instance, routes)
    result["solve_seconds"] = elapsed
    return result


def _generate(scenario, planning_date: date, seed: int):
    return generate_instance(
        planning_date=planning_date,
        seed=seed,
        customer_count=scenario.customer_count,
        provider_count=scenario.provider_count,
        task_count=scenario.task_count,
        config=scenario.config,
    )


def _summarize(runs: list[dict]) -> dict:
    metric_groups = (
        "metrics",
        "objective",
        "additional_metrics",
    )

    summary = {}

    for group in metric_groups:
        keys = [
            key
            for key, value in runs[0][group].items()
            if isinstance(value, (int, float))
            and not isinstance(value, bool)
        ]

        summary[group] = {
            key: mean(run[group][key] for run in runs)
            for key in keys
        }

    summary["solve_seconds"] = mean(
        run["solve_seconds"] for run in runs
    )
    return summary


def _paired_delta(
    first_runs: list[dict],
    second_runs: list[dict],
    group: str,
    metric: str,
) -> float:
    second_by_seed = {
        run["seed"]: run
        for run in second_runs
    }

    differences = [
        first[group][metric] - second_by_seed[first["seed"]][group][metric]
        for first in first_runs
    ]

    return mean(differences)


def _hypothesis_comparison(
    f3_runs: list[dict],
    b3_runs: list[dict],
    load_name: str,
) -> dict:
    b3_by_seed = {
        run["seed"]: run
        for run in b3_runs
    }

    wins = 0
    ties = 0
    losses = 0

    for f3_run in f3_runs:
        b3_run = b3_by_seed[f3_run["seed"]]

        f3_pair = f3_run["objective"]["objective_pair"]
        b3_pair = b3_run["objective"]["objective_pair"]

        if f3_pair[0] < b3_pair[0] or (
            f3_pair[0] == b3_pair[0]
            and f3_pair[1] < b3_pair[1] - 1e-9
        ):
            wins += 1
        elif (
            f3_pair[0] == b3_pair[0]
            and abs(f3_pair[1] - b3_pair[1]) <= 1e-9
        ):
            ties += 1
        else:
            losses += 1

    return {
        "load": load_name,
        "paired_seed_count": len(f3_runs),
        "f3_lexicographic_wins": wins,
        "exact_objective_ties": ties,
        "f3_lexicographic_losses": losses,
        "mean_f3_minus_b3_unassigned_tasks": _paired_delta(
            f3_runs, b3_runs, "objective", "unassigned_tasks"
        ),
        "mean_f3_minus_b3_j_rest": _paired_delta(
            f3_runs, b3_runs, "objective", "j_rest"
        ),
        "mean_f3_minus_b3_travel_minutes": _paired_delta(
            f3_runs, b3_runs, "objective", "travel_minutes"
        ),
    }


def run_f3_evaluation(
    planning_date: date = date(2026, 11, 10),
    seeds: list[int] | None = None,
    output_path: Path = Path("results/f3_evaluation.json"),
    exact_seed_count: int = 10,
) -> dict:
    """Run paired low/high-load F3 experiments and H1-H3 comparisons."""

    selected_seeds = list(range(30)) if seeds is None else list(seeds)

    if not selected_seeds:
        raise ValueError("At least one seed is required.")

    if len(selected_seeds) != len(set(selected_seeds)):
        raise ValueError("Experiment seeds must be unique.")

    if any(seed < 0 for seed in selected_seeds):
        raise ValueError("Seeds cannot be negative.")

    if exact_seed_count < 1:
        raise ValueError("At least one exact comparison seed is required.")

    scenarios = {
        "low": SMALL_SCENARIO,
        "high": MEDIUM_SCENARIO,
    }

    report = {
        "planning_date": planning_date.isoformat(),
        "seeds": selected_seeds,
        "design": {
            "low_load": {
                "tasks": SMALL_SCENARIO.task_count,
                "providers": SMALL_SCENARIO.provider_count,
                "tasks_per_provider": (
                    SMALL_SCENARIO.task_count
                    / SMALL_SCENARIO.provider_count
                ),
            },
            "high_load": {
                "tasks": MEDIUM_SCENARIO.task_count,
                "providers": MEDIUM_SCENARIO.provider_count,
                "tasks_per_provider": (
                    MEDIUM_SCENARIO.task_count
                    / MEDIUM_SCENARIO.provider_count
                ),
            },
            "window_tightness": "moderate",
            "mismatch_weights": [
                DEFAULT_MISMATCH_WEIGHT,
                HIGH_MISMATCH_WEIGHT,
            ],
            "local_search_seconds": LOCAL_SEARCH_SECONDS,
            "note": (
                "Low/high are operational scenario choices based on the "
                "existing SMALL_SCENARIO and MEDIUM_SCENARIO; the architecture "
                "does not prescribe numeric load thresholds."
            ),
        },
        "loads": {},
        "hypotheses": {},
        "h3": {},
        "tier_a_small_exact_comparison": {},
    }

    for load_name, scenario in scenarios.items():
        method_runs = {
            name: [] for name in ("b1", "b2", "b3", "f3")
        }

        for seed in selected_seeds:
            instance = _generate(scenario, planning_date, seed)
            instance.parameters["mismatch_weight"] = (
                DEFAULT_MISMATCH_WEIGHT
            )

            for method_name, evaluator in METHODS.items():
                result = _run_method(instance, method_name, evaluator)
                result["seed"] = seed
                method_runs[method_name].append(result)

            started = perf_counter()
            f3_result = solve_f3(
                instance,
                local_search_seconds=LOCAL_SEARCH_SECONDS,
            )
            elapsed = perf_counter() - started

            result = _score_routes(instance, f3_result.routes)
            result["seed"] = seed
            result["solve_seconds"] = elapsed
            result["local_search_iterations"] = (
                f3_result.local_search_iterations
            )
            method_runs["f3"].append(result)

        report["loads"][load_name] = {
            "scenario": {
                "name": scenario.name,
                "tasks": scenario.task_count,
                "providers": scenario.provider_count,
                "generator": asdict(scenario.config),
            },
            "methods": {
                name: {
                    "runs": runs,
                    "summary": _summarize(runs),
                }
                for name, runs in method_runs.items()
            },
        }

        report["hypotheses"]["H1" if load_name == "high" else "H2"] = (
            _hypothesis_comparison(
                method_runs["f3"],
                method_runs["b3"],
                load_name,
            )
        )

    # H3: compare two mismatch weights on the same high-load instances.
    h3_default_runs = []
    h3_high_runs = []

    for seed in selected_seeds:
        instance = _generate(
            MEDIUM_SCENARIO,
            planning_date,
            seed,
        )

        instance.parameters["mismatch_weight"] = (
            DEFAULT_MISMATCH_WEIGHT
        )
        default_result = _run_method(
            instance,
            "f3_default_weight",
            lambda current: solve_f3(
                current,
                local_search_seconds=LOCAL_SEARCH_SECONDS,
            ).routes,
        )
        default_result["seed"] = seed
        h3_default_runs.append(default_result)

        instance.parameters["mismatch_weight"] = HIGH_MISMATCH_WEIGHT
        high_result = _run_method(
            instance,
            "f3_high_weight",
            lambda current: solve_f3(
                current,
                local_search_seconds=LOCAL_SEARCH_SECONDS,
            ).routes,
        )
        high_result["seed"] = seed
        h3_high_runs.append(high_result)

    report["h3"] = {
        "default_weight": DEFAULT_MISMATCH_WEIGHT,
        "increased_weight": HIGH_MISMATCH_WEIGHT,
        "default_summary": _summarize(h3_default_runs),
        "increased_summary": _summarize(h3_high_runs),
        "paired_mean_deltas_high_minus_default": {
            "travel_minutes": _paired_delta(
                h3_high_runs, h3_default_runs, "objective", "travel_minutes"
            ),
            "mean_provider_fit": _paired_delta(
                h3_high_runs,
                h3_default_runs,
                "additional_metrics",
                "mean_provider_fit",
            ),
            "mismatch": _paired_delta(
                h3_high_runs, h3_default_runs, "objective", "mismatch"
            ),
            "j_rest": _paired_delta(
                h3_high_runs, h3_default_runs, "objective", "j_rest"
            ),
        },
        "runs": {
            "default": h3_default_runs,
            "increased": h3_high_runs,
        },
        "interpretation_note": (
            "H3 is evaluated descriptively using paired seed differences. "
            "A positive fit delta means provider fit improved; a positive "
            "travel delta means travel increased. No statistical significance "
            "claim is made."
        ),
    }

    # Tier A exact comparison on a smaller 7-task, 3-provider subset.
    exact_seeds = selected_seeds[:exact_seed_count]
    exact_runs = []

    for seed in exact_seeds:
        instance = generate_instance(
            planning_date=planning_date,
            seed=seed,
            customer_count=SMALL_SCENARIO.customer_count,
            provider_count=3,
            task_count=7,
            config=SMALL_SCENARIO.config,
        )
        instance.parameters["mismatch_weight"] = DEFAULT_MISMATCH_WEIGHT

        started = perf_counter()
        exact_result = solve_tier_a(instance)
        exact_seconds = perf_counter() - started

        exact_scored = _score_routes(instance, exact_result.routes)

        started = perf_counter()
        heuristic_result = solve_f3(
            instance,
            local_search_seconds=LOCAL_SEARCH_SECONDS,
        )
        heuristic_seconds = perf_counter() - started

        heuristic_scored = _score_routes(
            instance,
            heuristic_result.routes,
        )

        exact_pair = exact_scored["objective"]["objective_pair"]
        heuristic_pair = heuristic_scored["objective"]["objective_pair"]

        exact_runs.append({
            "seed": seed,
            "tier_a": exact_scored,
            "tier_a_solve_seconds": exact_seconds,
            "f3": heuristic_scored,
            "f3_solve_seconds": heuristic_seconds,
            "unassigned_gap_f3_minus_exact": (
                heuristic_pair[0] - exact_pair[0]
            ),
            "j_rest_gap_when_unassigned_equal": (
                heuristic_pair[1] - exact_pair[1]
                if heuristic_pair[0] == exact_pair[0]
                else None
            ),
            "objective_pair_matches": (
                heuristic_pair[0] == exact_pair[0]
                and abs(heuristic_pair[1] - exact_pair[1]) <= 1e-9
            ),
        })

    report["tier_a_small_exact_comparison"] = {
        "tasks": 7,
        "providers": 3,
        "seeds": exact_seeds,
        "runs": exact_runs,
        "objective_match_count": sum(
            run["objective_pair_matches"] for run in exact_runs
        ),
        "note": (
            "Exact Tier A is run on a smaller tractable subset. "
            "J_rest gaps are reported only when unassigned counts match, "
            "because the official objective is lexicographic."
        ),
    }

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(report, indent=4),
        encoding="utf-8",
    )

    return report


if __name__ == "__main__":
    report = run_f3_evaluation()

    print("F3 evaluation completed.")
    print(f"Seeds per load: {len(report['seeds'])}")
    print("Results saved to: results/f3_evaluation.json")

    for hypothesis, data in report["hypotheses"].items():
        print(f"\n{hypothesis} ({data['load']} load):")
        print(
            "  F3 wins / ties / losses:",
            data["f3_lexicographic_wins"],
            data["exact_objective_ties"],
            data["f3_lexicographic_losses"],
        )

    print("\nH3 paired mean deltas (increased minus default weight):")
    for metric, value in report["h3"][
        "paired_mean_deltas_high_minus_default"
    ].items():
        print(f"  {metric}: {value:.4f}")

    exact = report["tier_a_small_exact_comparison"]
    print(
        "\nTier A objective matches:",
        f"{exact['objective_match_count']}/{len(exact['seeds'])}",
    )
