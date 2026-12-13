
"""Reproducible formal evaluation runner for F2."""

import json
from dataclasses import asdict
from datetime import date
from pathlib import Path
from statistics import mean

from fixora.algorithms.f2 import evaluate_f2
from fixora.algorithms.f2_baselines import (
    evaluate_highest_rated_provider,
    evaluate_nearest_provider,
    evaluate_random_provider,
)
from fixora.algorithms.feasibility import RouteCheckResult
from fixora.algorithms.geo import haversine_distance
from fixora.algorithms.time_utils import shift_for
from fixora.simulator.generator import generate_instance
from fixora.simulator.metrics import calculate_metrics
from fixora.simulator.scenarios import MEDIUM_SCENARIO

EVALUATORS = {
    "f2": evaluate_f2,
    "random": evaluate_random_provider,
    "nearest": evaluate_nearest_provider,
    "highest_rated": evaluate_highest_rated_provider,
}


def _gini(values: list[float]) -> float:
    """Calculate Gini coefficient, including providers with zero workload."""
    if not values or sum(values) == 0:
        return 0.0

    ordered = sorted(values)
    count = len(ordered)
    total = sum(ordered)

    weighted_sum = sum(
        (index + 1) * value
        for index, value in enumerate(ordered)
    )

    return (
        2 * weighted_sum / (count * total)
        - (count + 1) / count
    )


def _additional_metrics(
    instance,
    route_results: list[RouteCheckResult],
) -> dict:
    """Calculate distance, on-time completion and workload fairness."""

    weekday = instance.planning_date.isoweekday()

    eligible_providers = [
        provider
        for provider in instance.providers
        if provider.approved
        and (
            (shift := shift_for(provider, weekday)) is not None
            and shift.capacity_minutes > 0
        )
    ]

    if len(eligible_providers) != len(route_results):
        raise ValueError("Provider and route result counts do not match.")

    tasks = {
        task.task_id: task
        for task in instance.tasks
    }

    total_distance_km = 0.0
    provider_workloads = []
    on_time_count = 0
    assigned_count = 0

    circuity_factor = instance.parameters["circuity_factor"]

    for provider, result in zip(
        eligible_providers,
        route_results,
        strict=True,
    ):
        if not result.feasible:
            raise ValueError("An infeasible route was returned.")

        provider_workloads.append(result.service_minutes)

        current_location = provider.base_location

        for visit in result.visits:
            task = tasks[visit.task_id]

            total_distance_km += (
                haversine_distance(
                    current_location,
                    task.entry_location,
                )
                * circuity_factor
            )

            assigned_count += 1

            if visit.finish_minute <= task.deadline:
                on_time_count += 1

            current_location = task.exit_location

    return {
        "average_travel_distance_km_per_assigned_task": (
            total_distance_km / assigned_count
            if assigned_count
            else 0.0
        ),
        "on_time_completion_rate": (
            on_time_count / assigned_count
            if assigned_count
            else 0.0
        ),
        "provider_workload_gini": _gini(provider_workloads),
        "acceptance_rate": None,
        "acceptance_rate_note": (
            "Not measured: provider acceptance behaviour is not "
            "modelled in the current simulator."
        ),
    }


def run_f2_evaluation(
    planning_date: date = date(2026, 11, 10),
    seeds: list[int] | None = None,
    output_path: Path = Path("results/f2_evaluation.json"),
) -> dict:
    """Run F2 and its three baselines on identical instances."""

    selected_seeds = list(range(30)) if seeds is None else list(seeds)

    if not selected_seeds:
        raise ValueError("At least one seed is required.")

    if len(selected_seeds) != len(set(selected_seeds)):
        raise ValueError("Experiment seeds must be unique.")

    if any(seed < 0 for seed in selected_seeds):
        raise ValueError("Seeds cannot be negative.")

    report = {
        "planning_date": planning_date.isoformat(),
        "seeds": selected_seeds,
        "scenario": {
            "name": MEDIUM_SCENARIO.name,
            "customer_count": MEDIUM_SCENARIO.customer_count,
            "provider_count": MEDIUM_SCENARIO.provider_count,
            "task_count": MEDIUM_SCENARIO.task_count,
            "tasks_per_provider": (
                MEDIUM_SCENARIO.task_count
                / MEDIUM_SCENARIO.provider_count
            ),
            "generator": asdict(MEDIUM_SCENARIO.config),
        },
        "methods": {},
    }

    for method_name in EVALUATORS:
        report["methods"][method_name] = {
            "runs": [],
        }

    for seed in selected_seeds:
        instance = generate_instance(
            planning_date=planning_date,
            seed=seed,
            customer_count=MEDIUM_SCENARIO.customer_count,
            provider_count=MEDIUM_SCENARIO.provider_count,
            task_count=MEDIUM_SCENARIO.task_count,
            config=MEDIUM_SCENARIO.config,
        )

        for method_name, evaluator in EVALUATORS.items():
            route_results = evaluator(instance)

            metrics = calculate_metrics(
                total_tasks=len(instance.tasks),
                route_results=route_results,
            )

            additional = _additional_metrics(
                instance,
                route_results,
            )

            report["methods"][method_name]["runs"].append({
                "seed": seed,
                "metrics": asdict(metrics),
                "additional_metrics": additional,
            })

    for method_name, method_data in report["methods"].items():
        runs = method_data["runs"]

        metric_keys = (
            "assignment_rate",
            "total_travel_minutes",
            "total_waiting_minutes",
            "provider_utilization",
        )

        additional_keys = (
            "average_travel_distance_km_per_assigned_task",
            "on_time_completion_rate",
            "provider_workload_gini",
        )

        method_data["summary"] = {
            key: mean(
                run["metrics"][key]
                for run in runs
            )
            for key in metric_keys
        }

        method_data["summary"].update({
            key: mean(
                run["additional_metrics"][key]
                for run in runs
            )
            for key in additional_keys
        })

    output_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    output_path.write_text(
        json.dumps(report, indent=4),
        encoding="utf-8",
    )

    return report


if __name__ == "__main__":
    report = run_f2_evaluation()

    print("F2 evaluation completed.")
    print(f"Seeds: {len(report['seeds'])}")
    print("Results saved to: results/f2_evaluation.json")

    for method, data in report["methods"].items():
        print(f"\n{method}:")
        for metric, value in data["summary"].items():
            print(f"  {metric}: {value:.4f}")
