
"""Tests for reproducible experiment result exports."""

import json
from datetime import date

import pytest

from fixora.simulator.experiment import ExperimentRun
from fixora.simulator.metrics import SimulationMetrics
from fixora.simulator.results import save_scenario_results
from fixora.simulator.scenarios import SCENARIOS


def test_scenario_results_are_saved_as_json(tmp_path) -> None:
    metrics = SimulationMetrics(
        total_tasks=8,
        assigned_tasks=5,
        unassigned_tasks=3,
        assignment_rate=0.625,
        total_travel_minutes=60,
        total_service_minutes=180,
        total_waiting_minutes=20,
        provider_utilization=0.5,
    )

    results = {
        "small": [
            ExperimentRun(seed=42, metrics=metrics),
        ],
    }

    output_path = tmp_path / "results.json"
    planning_date = date(2026, 11, 10)

    save_scenario_results(
        results=results,
        scenarios=SCENARIOS,
        output_path=output_path,
        seeds=[42],
        planning_date=planning_date,
    )

    assert output_path.exists()

    data = json.loads(output_path.read_text(encoding="utf-8"))

    assert data["planning_date"] == "2026-11-10"
    assert data["seeds"] == [42]
    assert data["scenarios"]["small"]["configuration"]["task_count"] == 8
    assert data["scenarios"]["small"]["runs"][0]["seed"] == 42
    assert data["scenarios"]["small"]["runs"][0]["metrics"]["assigned_tasks"] == 5


def test_results_export_creates_output_directory(tmp_path) -> None:
    output_path = tmp_path / "nested" / "results.json"

    save_scenario_results(
        results={},
        scenarios=SCENARIOS,
        output_path=output_path,
        seeds=[42],
        planning_date=date(2026, 11, 10),
    )

    assert output_path.exists()


def test_unknown_scenario_is_rejected(tmp_path) -> None:
    with pytest.raises(ValueError, match="Unknown scenario"):
        save_scenario_results(
            results={"unknown": []},
            scenarios=SCENARIOS,
            output_path=tmp_path / "results.json",
            seeds=[42],
            planning_date=date(2026, 11, 10),
        )
