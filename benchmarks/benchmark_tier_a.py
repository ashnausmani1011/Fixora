"""Formal runtime benchmark for the Tier A exact solver."""

import csv
import multiprocessing
import statistics
from datetime import date
from pathlib import Path
from time import perf_counter

from fixora.simulator.generator import generate_instance

SEEDS = list(range(42, 62))
TIMEOUT_SECONDS = 600

CONFIGURATIONS = (
    (8, 2),
    (8, 3),
    (9, 3),
    (10, 3),
)

OUTPUT = Path("results/tier_a_benchmark.csv")


def run_solver(task_count: int, provider_count: int, seed: int, queue) -> None:
    """Run one exact-solver instance in an isolated process."""
    from fixora.algorithms.tier_a import solve_tier_a

    instance = generate_instance(
        planning_date=date(2026, 11, 10),
        seed=seed,
        customer_count=max(task_count + 2, 12),
        provider_count=provider_count,
        task_count=task_count,
    )

    start = perf_counter()
    result = solve_tier_a(instance)

    queue.put({
        "runtime_seconds": round(perf_counter() - start, 6),
        "assignments_evaluated": result.assignments_evaluated,
        "route_subsets_evaluated": result.route_subsets_evaluated,
        "unassigned_tasks": len(result.unassigned_task_ids),
        "status": "COMPLETED",
    })


def main() -> None:
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)

    fields = [
        "tasks",
        "providers",
        "seed",
        "runtime_seconds",
        "assignments_evaluated",
        "route_subsets_evaluated",
        "unassigned_tasks",
        "status",
    ]

    context = multiprocessing.get_context("spawn")

    with OUTPUT.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()

        for task_count, provider_count in CONFIGURATIONS:
            runtimes = []

            print(
                f"\nConfiguration: {task_count} tasks, "
                f"{provider_count} providers",
                flush=True,
            )

            for seed in SEEDS:
                queue = context.Queue()
                process = context.Process(
                    target=run_solver,
                    args=(task_count, provider_count, seed, queue),
                )

                process.start()
                process.join(TIMEOUT_SECONDS)

                if process.is_alive():
                    process.terminate()
                    process.join()
                    row = {
                        "tasks": task_count,
                        "providers": provider_count,
                        "seed": seed,
                        "runtime_seconds": TIMEOUT_SECONDS,
                        "assignments_evaluated": "",
                        "route_subsets_evaluated": "",
                        "unassigned_tasks": "",
                        "status": "TIMEOUT_600_SECONDS",
                    }
                    print(f"Seed {seed}: TIMEOUT", flush=True)
                elif not queue.empty():
                    result = queue.get()
                    row = {
                        "tasks": task_count,
                        "providers": provider_count,
                        "seed": seed,
                        **result,
                    }
                    runtimes.append(result["runtime_seconds"])
                    print(
                        f"Seed {seed}: {result['runtime_seconds']:.3f}s",
                        flush=True,
                    )
                else:
                    row = {
                        "tasks": task_count,
                        "providers": provider_count,
                        "seed": seed,
                        "runtime_seconds": "",
                        "assignments_evaluated": "",
                        "route_subsets_evaluated": "",
                        "unassigned_tasks": "",
                        "status": f"PROCESS_ERROR_{process.exitcode}",
                    }
                    print(f"Seed {seed}: PROCESS ERROR", flush=True)

                writer.writerow(row)
                file.flush()

                if row["status"] == "TIMEOUT_600_SECONDS":
                    print("Stopping this configuration after timeout.", flush=True)
                    break

            if runtimes:
                print(f"Completed runs: {len(runtimes)}")
                print(f"Median runtime: {statistics.median(runtimes):.3f}s")
                print(f"Worst runtime: {max(runtimes):.3f}s")

    print(f"\nBenchmark results saved to: {OUTPUT}")


if __name__ == "__main__":
    multiprocessing.freeze_support()
    main()
