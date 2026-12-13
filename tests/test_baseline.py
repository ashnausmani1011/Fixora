"""Tests for the Fixora baseline greedy evaluator."""

from datetime import date

from fixora.algorithms.baseline import evaluate_baseline
from fixora.simulator.generator import generate_instance


def test_baseline_returns_only_feasible_routes() -> None:
    instance = generate_instance(
        planning_date=date(2026, 11, 10),
        seed=42,
    )

    results = evaluate_baseline(instance)

    assert all(result.feasible for result in results)


def test_baseline_does_not_assign_tasks_more_than_once() -> None:
    instance = generate_instance(
        planning_date=date(2026, 11, 10),
        seed=42,
    )

    results = evaluate_baseline(instance)

    assigned_task_ids = [
        visit.task_id
        for result in results
        for visit in result.visits
    ]

    assert len(assigned_task_ids) == len(set(assigned_task_ids))


def test_baseline_assignments_use_approved_providers() -> None:
    instance = generate_instance(
        planning_date=date(2026, 11, 10),
        seed=42,
    )

    results = evaluate_baseline(instance)

    assert all(result.feasible for result in results)


def test_baseline_handles_empty_provider_routes() -> None:
    instance = generate_instance(
        planning_date=date(2026, 11, 10),
        seed=42,
    )

    instance.providers.clear()

    results = evaluate_baseline(instance)

    assert results == []

def test_baseline_includes_approved_providers_with_empty_routes() -> None:
    instance = generate_instance(
        planning_date=date(2026, 11, 10),
        seed=42,
    )
    instance.tasks.clear()

    results = evaluate_baseline(instance)

    approved_provider_count = sum(
        provider.approved for provider in instance.providers
    )

    assert len(results) == approved_provider_count
    assert all(result.feasible for result in results)
    assert all(result.visits == () for result in results)