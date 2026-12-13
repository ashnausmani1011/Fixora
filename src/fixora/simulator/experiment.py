
"""Reproducible experiment runner for Fixora."""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import date

from fixora.algorithms.baseline import evaluate_baseline
from fixora.algorithms.feasibility import RouteCheckResult
from fixora.simulator.generator import GeneratorConfig, generate_instance
from fixora.simulator.metrics import (
    SimulationMetrics,
    calculate_metrics,
)
from fixora.simulator.models import SimulationInstance
from fixora.simulator.scenarios import SCENARIOS, Scenario


@dataclass(frozen=True)
class ExperimentRun:
    """Results of one reproducible experiment run."""

    seed: int
    metrics: SimulationMetrics


Evaluator = Callable[
    [SimulationInstance],
    list[RouteCheckResult],
]


def run_experiment(
    planning_date: date,
    seeds: list[int],
    evaluator: Evaluator | None = None,
    customer_count: int = 10,
    provider_count: int = 5,
    task_count: int = 8,
    config: GeneratorConfig | None = None,
) -> list[ExperimentRun]:
    """Generate, evaluate and measure multiple simulation instances."""

    if not seeds:
        raise ValueError("At least one seed is required.")

    if len(seeds) != len(set(seeds)):
        raise ValueError("Experiment seeds must be unique.")

    if any(seed < 0 for seed in seeds):
        raise ValueError("Seeds cannot be negative.")

    selected_evaluator = evaluator or evaluate_baseline

    results = []

    for seed in seeds:
        instance = generate_instance(
            planning_date=planning_date,
            seed=seed,
            customer_count=customer_count,
            provider_count=provider_count,
            task_count=task_count,
            config=config,
        )

        route_results = selected_evaluator(instance)

        metrics = calculate_metrics(
            total_tasks=len(instance.tasks),
            route_results=route_results,
        )

        results.append(
            ExperimentRun(
                seed=seed,
                metrics=metrics,
            )
        )

    return results


def run_scenario_grid(
    planning_date: date,
    seeds: list[int],
    evaluator: Evaluator | None = None,
    scenarios: tuple[Scenario, ...] = SCENARIOS,
) -> dict[str, list[ExperimentRun]]:
    """Run every scenario using the same reproducible seed set."""

    if not scenarios:
        raise ValueError("At least one scenario is required.")

    scenario_names = [scenario.name for scenario in scenarios]

    if len(scenario_names) != len(set(scenario_names)):
        raise ValueError("Scenario names must be unique.")

    results = {}

    for scenario in scenarios:
        results[scenario.name] = run_experiment(
            planning_date=planning_date,
            seeds=seeds,
            evaluator=evaluator,
            customer_count=scenario.customer_count,
            provider_count=scenario.provider_count,
            task_count=scenario.task_count,
            config=scenario.config,
        )

    return results
