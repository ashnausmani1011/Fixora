
"""Run Fixora experiments and demonstrate explainable recommendations."""

from datetime import date
from pathlib import Path

from fixora.algorithms.baseline import evaluate_baseline
from fixora.algorithms.f2 import evaluate_f2
from fixora.algorithms.recommendations import recommend_providers
from fixora.simulator.experiment import run_scenario_grid
from fixora.simulator.generator import generate_instance
from fixora.simulator.results import save_scenario_results
from fixora.simulator.scenarios import SCENARIOS, SMALL_SCENARIO


def print_comparison(name, baseline_runs, f2_runs) -> None:
    """Print average performance metrics for both algorithms."""

    baseline_rate = sum(
        run.metrics.assignment_rate for run in baseline_runs
    ) / len(baseline_runs)

    f2_rate = sum(
        run.metrics.assignment_rate for run in f2_runs
    ) / len(f2_runs)

    baseline_travel = sum(
        run.metrics.total_travel_minutes for run in baseline_runs
    ) / len(baseline_runs)

    f2_travel = sum(
        run.metrics.total_travel_minutes for run in f2_runs
    ) / len(f2_runs)

    baseline_waiting = sum(
        run.metrics.total_waiting_minutes for run in baseline_runs
    ) / len(baseline_runs)

    f2_waiting = sum(
        run.metrics.total_waiting_minutes for run in f2_runs
    ) / len(f2_runs)

    baseline_utilization = sum(
        run.metrics.provider_utilization for run in baseline_runs
    ) / len(baseline_runs)

    f2_utilization = sum(
        run.metrics.provider_utilization for run in f2_runs
    ) / len(f2_runs)

    print(f"\nScenario: {name}")
    print("-" * 45)
    print(f"{'Metric':<25}{'Baseline':>10}{'F2':>10}")
    print("-" * 45)
    print(
        f"{'Assignment rate (%)':<25}"
        f"{baseline_rate * 100:>9.2f}"
        f"{f2_rate * 100:>10.2f}"
    )
    print(
        f"{'Travel minutes':<25}"
        f"{baseline_travel:>10.2f}"
        f"{f2_travel:>10.2f}"
    )
    print(
        f"{'Waiting minutes':<25}"
        f"{baseline_waiting:>10.2f}"
        f"{f2_waiting:>10.2f}"
    )
    print(
        f"{'Provider utilization':<25}"
        f"{baseline_utilization * 100:>9.2f}"
        f"{f2_utilization * 100:>10.2f}"
    )


def print_recommendation_demo() -> None:
    """Demonstrate ranked providers and their D24 score explanations."""

    scenario = SMALL_SCENARIO

    instance = generate_instance(
        planning_date=date(2026, 11, 10),
        seed=42,
        customer_count=scenario.customer_count,
        provider_count=scenario.provider_count,
        task_count=scenario.task_count,
        config=scenario.config,
    )

    print("\nFixora: Explainable Provider Recommendations")
    print("=" * 55)

    for task in instance.tasks:
        recommendations = recommend_providers(
            instance=instance,
            task=task,
            top_k=3,
        )

        if not recommendations:
            continue

        print(f"\nTask: {task.task_id}")
        print(f"Category: {task.category_id}")
        print(
            f"Service window: {task.earliest_start}"
            f" - {task.deadline}"
        )
        print("-" * 55)

        for rank, recommendation in enumerate(
            recommendations,
            start=1,
        ):
            print(
                f"\nRank {rank}: {recommendation.provider_id}"
                f" | D24 Score: {recommendation.score:.4f}"
                f" ({recommendation.score * 100:.2f}%)"
            )
            print(
                f"Earliest feasible start: "
                f"{recommendation.earliest_start}"
            )

            print("Score breakdown:")

            for component in recommendation.score_breakdown:
                print(
                    f"  {component.name:<20}"
                    f" Raw: {component.raw_score:.3f}"
                    f" | Weight: {component.weight:.2f}"
                    f" | Contribution: "
                    f"{component.weighted_score:.3f}"
                )

            print("Explanation:")
            for explanation in recommendation.explanation:
                print(f"  - {explanation}")

        return

    print("No feasible provider recommendations for this instance.")


def main() -> None:
    """Run reproducible experiments and the recommendation demo."""

    planning_date = date(2026, 11, 10)
    seeds = list(range(30))

    algorithms = {
        "baseline": evaluate_baseline,
        "f2": evaluate_f2,
    }

    all_results = {}

    for algorithm_name, evaluator in algorithms.items():
        all_results[algorithm_name] = run_scenario_grid(
            planning_date=planning_date,
            seeds=seeds,
            evaluator=evaluator,
        )

        output_path = Path(
            f"results/{algorithm_name}_results.json"
        )

        save_scenario_results(
            results=all_results[algorithm_name],
            scenarios=SCENARIOS,
            output_path=output_path,
            seeds=seeds,
            planning_date=planning_date,
        )

        print(f"{algorithm_name.title()} results saved: {output_path}")

    print("\nFixora: Baseline vs F2 Comparison")
    print("=" * 45)

    for scenario in SCENARIOS:
        name = scenario.name

        print_comparison(
            name,
            all_results["baseline"][name],
            all_results["f2"][name],
        )

    print_recommendation_demo()


if __name__ == "__main__":
    main()
