"""Tests for the Fixora experiment runner."""

from datetime import date

import pytest

from fixora.algorithms.f3_evaluator import evaluate_f3
from fixora.algorithms.feasibility import RouteCheckResult
from fixora.algorithms.time_utils import shift_for
from fixora.simulator.experiment import run_experiment, run_scenario_grid
from fixora.simulator.generator import GeneratorConfig, generate_instance
from fixora.simulator.models import SimulationInstance


def empty_evaluator(
    instance: SimulationInstance,
) -> list[RouteCheckResult]:
    """Return no assigned routes for testing."""
    return []


def test_experiment_runs_for_multiple_seeds() -> None:
    results = run_experiment(
        date(2026, 11, 10),
        seeds=[42, 43, 44],
        evaluator=empty_evaluator,
    )

    assert len(results) == 3
    assert [result.seed for result in results] == [42, 43, 44]


def test_experiment_uses_reproducible_seeds() -> None:
    first = run_experiment(
        date(2026, 11, 10),
        [42, 43],
        empty_evaluator,
    )
    second = run_experiment(
        date(2026, 11, 10),
        [42, 43],
        empty_evaluator,
    )

    assert first == second


def test_experiment_calculates_metrics() -> None:
    results = run_experiment(
        date(2026, 11, 10),
        [42],
        empty_evaluator,
        task_count=5,
    )

    metrics = results[0].metrics

    assert metrics.total_tasks == 5
    assert metrics.assigned_tasks == 0
    assert metrics.unassigned_tasks == 5
    assert metrics.assignment_rate == 0.0


def test_empty_seed_list_is_rejected() -> None:
    with pytest.raises(ValueError, match="At least one seed"):
        run_experiment(
            date(2026, 11, 10),
            [],
            empty_evaluator,
        )


def test_duplicate_seeds_are_rejected() -> None:
    with pytest.raises(ValueError, match="unique"):
        run_experiment(
            date(2026, 11, 10),
            [42, 42],
            empty_evaluator,
        )


def test_negative_seeds_are_rejected() -> None:
    with pytest.raises(ValueError, match="negative"):
        run_experiment(
            date(2026, 11, 10),
            [-1],
            empty_evaluator,
        )


def test_custom_instance_sizes_are_supported() -> None:
    results = run_experiment(
        date(2026, 11, 10),
        [42],
        empty_evaluator,
        customer_count=12,
        provider_count=6,
        task_count=10,
    )

    assert results[0].metrics.total_tasks == 10


def test_experiment_uses_custom_generator_config() -> None:
    config = GeneratorConfig(
        window_tightness="wide",
        rating_min=4.0,
        rating_max=5.0,
    )

    results = run_experiment(
        date(2026, 11, 10),
        [42],
        empty_evaluator,
        config=config,
    )

    assert len(results) == 1
    assert results[0].seed == 42
    assert results[0].metrics.total_tasks == 8

def test_scenario_grid_runs_all_scenarios_for_30_seeds() -> None:
    seeds = list(range(30))

    results = run_scenario_grid(
        date(2026, 11, 10),
        seeds,
        empty_evaluator,
    )

    assert set(results) == {"small", "medium"}

    for scenario_results in results.values():
        assert len(scenario_results) == 30
        assert [run.seed for run in scenario_results] == seeds

    assert results["small"][0].metrics.total_tasks == 8
    assert results["medium"][0].metrics.total_tasks == 25

def test_f3_evaluator_includes_idle_available_providers() -> None:
    instance = generate_instance(
        planning_date=date(2026, 11, 10),
        seed=42,
    )
    instance.tasks.clear()

    unavailable_provider = instance.providers[0]
    unavailable_provider.availability.clear()

    results = evaluate_f3(instance)

    expected_count = sum(
        provider.approved
        and (
            (shift := shift_for(
                provider,
                instance.planning_date.isoweekday(),
            )) is not None
            and shift.capacity_minutes > 0
        )
        for provider in instance.providers
    )

    assert len(results) == expected_count
    assert all(result.feasible for result in results)
    assert all(result.visits == () for result in results)