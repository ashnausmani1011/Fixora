"""Tests for the formal F2 evaluation runner."""

import json
from datetime import date
from pathlib import Path

import pytest

from fixora.algorithms.f2 import evaluate_f2
from fixora.simulator.f2_experiment import (
    _additional_metrics,
    run_f2_evaluation,
)
from fixora.simulator.generator import generate_instance


def test_f2_evaluation_runs_all_four_methods(tmp_path: Path) -> None:
    output_path = tmp_path / "f2_results.json"

    report = run_f2_evaluation(
        planning_date=date(2026, 11, 10),
        seeds=[42],
        output_path=output_path,
    )

    assert set(report["methods"]) == {
        "f2",
        "random",
        "nearest",
        "highest_rated",
    }

    for method_data in report["methods"].values():
        assert len(method_data["runs"]) == 1
        assert method_data["runs"][0]["seed"] == 42
        assert "assignment_rate" in method_data["summary"]

    assert output_path.exists()


def test_f2_evaluation_saves_valid_json(tmp_path: Path) -> None:
    output_path = tmp_path / "f2_results.json"

    run_f2_evaluation(
        seeds=[42],
        output_path=output_path,
    )

    saved_report = json.loads(
        output_path.read_text(encoding="utf-8")
    )

    assert saved_report["seeds"] == [42]
    assert saved_report["scenario"]["task_count"] == 25


def test_f2_evaluation_is_reproducible(tmp_path: Path) -> None:
    first = run_f2_evaluation(
        seeds=[42, 43],
        output_path=tmp_path / "first.json",
    )

    second = run_f2_evaluation(
        seeds=[42, 43],
        output_path=tmp_path / "second.json",
    )

    assert first == second


def test_empty_seed_list_is_rejected(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="At least one seed"):
        run_f2_evaluation(
            seeds=[],
            output_path=tmp_path / "empty.json",
        )


def test_duplicate_seeds_are_rejected(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="unique"):
        run_f2_evaluation(
            seeds=[42, 42],
            output_path=tmp_path / "duplicate.json",
        )


def test_negative_seeds_are_rejected(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="negative"):
        run_f2_evaluation(
            seeds=[-1],
            output_path=tmp_path / "negative.json",
        )


def test_zero_assigned_tasks_have_zero_on_time_rate() -> None:
    instance = generate_instance(
        planning_date=date(2026, 11, 10),
        seed=42,
    )
    instance.tasks.clear()

    route_results = evaluate_f2(instance)
    metrics = _additional_metrics(instance, route_results)

    assert metrics["average_travel_distance_km_per_assigned_task"] == 0.0
    assert metrics["on_time_completion_rate"] == 0.0
    assert metrics["provider_workload_gini"] == 0.0