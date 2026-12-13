"""F3 close-out supplementary experiments. Run: uv run python -m fixora.simulator.f3_closeout"""

from __future__ import annotations

import json
import random
from datetime import date
from pathlib import Path
from statistics import mean, median
from time import perf_counter

from scipy.stats import wilcoxon

from fixora.algorithms.b3 import assign_b3
from fixora.algorithms.f3_objective import static_provider_fit
from fixora.algorithms.f3_solver import solve_f3
from fixora.algorithms.geo import haversine_distance
from fixora.simulator.f3_experiment import (
    DEFAULT_MISMATCH_WEIGHT,
    LOCAL_SEARCH_SECONDS,
    _generate,
    _score_routes,
)
from fixora.simulator.scenarios import MEDIUM_SCENARIO

SEEDS = list(range(30))
BOOTSTRAP_N = 5000


def fit_stats(instance, routes):
    providers = {p.provider_id: p for p in instance.providers}
    values = [
        static_provider_fit(providers[pid], t) for pid, route in routes.items() for t in route
    ]
    return {
        "mean": mean(values) if values else 0.0,
        "median": median(values) if values else 0.0,
        "minimum": min(values) if values else 0.0,
        "share_below_0_5": sum(x < 0.5 for x in values) / len(values) if values else 0.0,
        "assigned_count": len(values),
    }


def extra_tasks(instance, b3_routes, f3_routes):
    providers = {p.provider_id: p for p in instance.providers}
    b3_ids = {t.task_id for route in b3_routes.values() for t in route}
    rows = []
    factor = instance.parameters["circuity_factor"]
    for pid, route in f3_routes.items():
        for task in route:
            if task.task_id not in b3_ids:
                rows.append(
                    {
                        "task_id": task.task_id,
                        "provider_id": pid,
                        "fit": static_provider_fit(providers[pid], task),
                        "base_to_task_distance_km": haversine_distance(
                            providers[pid].base_location, task.entry_location
                        )
                        * factor,
                    }
                )
    return {
        "count": len(rows),
        "mean_fit": mean(x["fit"] for x in rows) if rows else None,
        "mean_base_to_task_distance_km": mean(x["base_to_task_distance_km"] for x in rows)
        if rows
        else None,
        "tasks": rows,
        "distance_definition": (
            "Provider-base to task-entry straight-line distance multiplied by circuity; "
            "not full route travel."
        ),
    }


def paired_stats(left, right, metric, seed):
    right_map = {x["seed"]: x for x in right}
    diffs = [x[metric] - right_map[x["seed"]][metric] for x in left]
    avg = mean(diffs)
    sd = (sum((x - avg) ** 2 for x in diffs) / (len(diffs) - 1)) ** 0.5 if len(diffs) > 1 else 0.0
    rng = random.Random(seed)
    boot = sorted(mean(diffs[rng.randrange(len(diffs))] for _ in diffs) for _ in range(BOOTSTRAP_N))
    nonzero = [x for x in diffs if abs(x) > 1e-12]
    test = wilcoxon(nonzero) if nonzero else None
    return {
        "n": len(diffs),
        "mean_difference": avg,
        "bootstrap_95_ci": [boot[int(0.025 * BOOTSTRAP_N)], boot[int(0.975 * BOOTSTRAP_N) - 1]],
        "bootstrap_replicates": BOOTSTRAP_N,
        "cohens_dz": avg / sd if sd else None,
        "wilcoxon_two_sided": {
            "statistic": float(test.statistic) if test else 0.0,
            "p_value": float(test.pvalue) if test else 1.0,
            "nonzero_pairs": len(nonzero),
        },
        "paired_differences": diffs,
    }


def run_closeout(output=Path("results/f3_closeout.json")):
    methods = {k: [] for k in ("default", "no_local_search", "zero_mismatch", "b3")}
    extras = []
    for seed in SEEDS:
        instance = _generate(MEDIUM_SCENARIO, date(2026, 11, 10), seed)
        instance.parameters["mismatch_weight"] = DEFAULT_MISMATCH_WEIGHT
        b3 = assign_b3(instance)
        b3_score = _score_routes(instance, b3)
        b3_score["seed"] = seed
        methods["b3"].append(b3_score)
        variants = (
            ("default", LOCAL_SEARCH_SECONDS, DEFAULT_MISMATCH_WEIGHT),
            ("no_local_search", 0.0, DEFAULT_MISMATCH_WEIGHT),
            ("zero_mismatch", LOCAL_SEARCH_SECONDS, 0.0),
        )
        for name, seconds, weight in variants:
            instance.parameters["mismatch_weight"] = weight
            start = perf_counter()
            solved = solve_f3(instance, local_search_seconds=seconds)
            elapsed = perf_counter() - start
            score = _score_routes(instance, solved.routes)
            score.update(
                seed=seed,
                solve_seconds=elapsed,
                local_search_iterations=solved.local_search_iterations,
                fit_distribution=fit_stats(instance, solved.routes),
            )
            methods[name].append(score)
            if name == "default":
                extras.append({"seed": seed, **extra_tasks(instance, b3, solved.routes)})
    comparisons = {}
    for variant in ("default", "no_local_search", "zero_mismatch"):
        comparisons[variant] = {}
        for i, metric in enumerate(("unassigned_tasks", "travel_minutes", "j_rest")):
            left = [{"seed": r["seed"], metric: r["objective"][metric]} for r in methods[variant]]
            right = [
                {"seed": r["seed"], metric: r["objective"][metric]}
                for r in methods["b3" if variant == "default" else "default"]
            ]
            comparisons[variant][metric] = paired_stats(left, right, metric, 20261112 + i)
    report = {
        "planning_date": "2026-11-10",
        "seeds": SEEDS,
        "scenario": {
            "name": MEDIUM_SCENARIO.name,
            "tasks": MEDIUM_SCENARIO.task_count,
            "providers": MEDIUM_SCENARIO.provider_count,
        },
        "fit_distribution_mean_across_seeds": {
            name: {
                key: mean(r["fit_distribution"][key] for r in runs)
                for key in ("mean", "median", "minimum", "share_below_0_5")
            }
            for name, runs in methods.items()
            if name != "b3"
        },
        "additional_tasks_f3_vs_b3": extras,
        "paired_statistics": comparisons,
        "ablations": {
            "no_local_search": methods["no_local_search"],
            "mismatch_weight_zero": methods["zero_mismatch"],
        },
        "notes": [
            "Same 30 high-load seeds for all variants.",
            "Cohen's dz uses paired differences.",
            "Wilcoxon signed-rank is two-sided; zero differences excluded.",
            "Additional-task distance is provider-base to task-entry distance times circuity, "
            "not complete route distance.",
        ],
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


if __name__ == "__main__":
    report = run_closeout()
    print("F3 close-out saved to results/f3_closeout.json")
    print("Seeds:", len(report["seeds"]))
