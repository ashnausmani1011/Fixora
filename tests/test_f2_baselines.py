
"""Tests for F2 comparison baselines."""

from datetime import date

from fixora.algorithms.f2_baselines import (
    evaluate_highest_rated_provider,
    evaluate_nearest_provider,
    evaluate_random_provider,
)
from fixora.simulator.generator import generate_instance


def create_instance(seed: int = 42):
    return generate_instance(
        planning_date=date(2026, 11, 10),
        seed=seed,
        customer_count=10,
        provider_count=5,
        task_count=8,
    )


def route_signature(results):
    return [
        (
            result.feasible,
            tuple(visit.task_id for visit in result.visits),
        )
        for result in results
    ]


def test_random_provider_baseline_is_reproducible():
    instance = create_instance(seed=42)

    first = evaluate_random_provider(instance)
    second = evaluate_random_provider(instance)

    assert route_signature(first) == route_signature(second)


def test_nearest_provider_baseline_returns_feasible_routes():
    results = evaluate_nearest_provider(create_instance())

    assert results
    assert all(result.feasible for result in results)


def test_highest_rated_provider_baseline_returns_feasible_routes():
    results = evaluate_highest_rated_provider(create_instance())

    assert results
    assert all(result.feasible for result in results)


def test_all_f2_baselines_assign_each_task_at_most_once():
    instance = create_instance()

    evaluators = (
        evaluate_random_provider,
        evaluate_nearest_provider,
        evaluate_highest_rated_provider,
    )

    for evaluator in evaluators:
        results = evaluator(instance)

        assigned_ids = [
            visit.task_id
            for result in results
            for visit in result.visits
        ]

        assert len(assigned_ids) == len(set(assigned_ids))
        assert set(assigned_ids).issubset(
            {task.task_id for task in instance.tasks}
        )


def test_f2_baselines_do_not_modify_original_instance():
    instance = create_instance()
    original_tasks = list(instance.tasks)

    evaluate_random_provider(instance)
    evaluate_nearest_provider(instance)
    evaluate_highest_rated_provider(instance)

    assert instance.tasks == original_tasks
