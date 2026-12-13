
"""Export reproducible experiment results to JSON."""

import json
from dataclasses import asdict
from datetime import date
from pathlib import Path

from fixora.simulator.experiment import ExperimentRun
from fixora.simulator.scenarios import Scenario


def save_scenario_results(
    results: dict[str, list[ExperimentRun]],
    scenarios: tuple[Scenario, ...],
    output_path: Path,
    seeds: list[int],
    planning_date: date,
) -> None:
    """Save experiment date, configurations, seeds and metrics to JSON."""

    scenario_lookup = {
        scenario.name: scenario
        for scenario in scenarios
    }

    output = {
        "planning_date": planning_date.isoformat(),
        "seeds": seeds,
        "scenarios": {},
    }

    for scenario_name, runs in results.items():
        if scenario_name not in scenario_lookup:
            raise ValueError(f"Unknown scenario: {scenario_name}")

        scenario = scenario_lookup[scenario_name]

        output["scenarios"][scenario_name] = {
            "configuration": {
                "customer_count": scenario.customer_count,
                "provider_count": scenario.provider_count,
                "task_count": scenario.task_count,
                "generator": asdict(scenario.config),
            },
            "runs": [
                {
                    "seed": run.seed,
                    "metrics": asdict(run.metrics),
                }
                for run in runs
            ],
        }

    output_path.parent.mkdir(parents=True, exist_ok=True)

    output_path.write_text(
        json.dumps(output, indent=4),
        encoding="utf-8",
    )
