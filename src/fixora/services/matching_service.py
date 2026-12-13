from datetime import UTC, datetime, time, timedelta
from time import perf_counter
from typing import Any
from uuid import UUID
from zoneinfo import ZoneInfo

from sqlalchemy.orm import Session

from fixora.algorithms.f2 import evaluate_f2
from fixora.algorithms.f3_solver import solve_f3
from fixora.algorithms.time_utils import shift_for
from fixora.database.algorithm_runs import AlgorithmRun
from fixora.database.booking_events import BookingEvent
from fixora.database.bookings import Booking
from fixora.database.enums import DataSource
from fixora.database.tasks import Task as DBTask
from fixora.services.firebase_notification_service import send_user_notification
from fixora.services.simulator_adapter import build_simulation_instance
from fixora.simulator.models import SimulationInstance

INDIA_TZ = ZoneInfo("Asia/Kolkata")


def run_f2_matching(instance: SimulationInstance):
    """Run F2 and measure its execution time."""

    start_time = perf_counter()
    results = evaluate_f2(instance)
    runtime_ms = round((perf_counter() - start_time) * 1000)

    return results, runtime_ms


def run_f3_matching(
    instance: SimulationInstance,
    local_search_seconds: float = 2.0,
):
    """Run F3 and measure its execution time."""

    start_time = perf_counter()

    result = solve_f3(
        instance,
        local_search_seconds=local_search_seconds,
    )

    runtime_ms = round((perf_counter() - start_time) * 1000)

    return result, runtime_ms


def save_algorithm_run(
    db: Session,
    algorithm_name: str,
    instance: SimulationInstance,
    runtime_ms: int,
    parameters: dict,
    metrics: dict,
    result: dict,
):
    """Persist matching algorithm execution details."""

    run = AlgorithmRun(
        feature="matching",
        algorithm_name=algorithm_name,
        algorithm_version="current",
        parameters={**parameters, "fixora_app_version": 1},
        input_summary={
            "planning_date": instance.planning_date.isoformat(),
            "total_tasks": len(instance.tasks),
            "total_providers": len(instance.providers),
        },
        metrics=metrics,
        result=result,
        runtime_ms=runtime_ms,
        data_source=DataSource.LIVE,
    )

    db.add(run)
    db.flush()

    return run


def minute_to_utc(planning_date, minute_of_day: int) -> datetime:
    """Convert an India-local planning minute into UTC."""

    local_datetime = datetime.combine(
        planning_date,
        time.min,
        tzinfo=INDIA_TZ,
    ) + timedelta(minutes=minute_of_day)

    return local_datetime.astimezone(UTC)


def get_f2_provider_results(
    instance: SimulationInstance,
    results,
):
    """Map F2 route results to their eligible providers."""

    weekday = instance.planning_date.isoweekday()

    eligible_providers = [
        provider
        for provider in instance.providers
        if provider.approved
        and (shift := shift_for(provider, weekday)) is not None
        and shift.capacity_minutes > 0
    ]

    if len(eligible_providers) != len(results):
        raise RuntimeError("F2 result count does not match eligible provider count.")

    return list(zip(eligible_providers, results, strict=True))


def create_booking_record(
    db: Session,
    task_id: UUID,
    provider_id: UUID,
    scheduled_start: datetime,
    scheduled_end: datetime,
    match_score: float,
    explanation: dict,
    run_id: UUID,
):
    """Create a booking and record its creation event."""

    booking = Booking(
        task_id=task_id,
        provider_id=provider_id,
        scheduled_start=scheduled_start,
        scheduled_end=scheduled_end,
        status="proposed",
        match_score=match_score,
        explanation=explanation,
        run_id=run_id,
    )

    db.add(booking)
    db.flush()

    event = BookingEvent(
        booking_id=booking.id,
        event_type="created",
        actor_user_id=None,
    )

    db.add(event)

    return booking


def mark_task_as_matched(
    db: Session,
    task_id: UUID,
) -> None:
    """Mark an assigned pending task as matched."""

    task = db.get(DBTask, task_id)

    if task is None:
        raise ValueError("Task not found.")

    if task.status != "pending":
        raise ValueError("Only pending tasks can be matched.")

    task.status = "matched"


def persist_f2_bookings(
    db: Session,
    instance: SimulationInstance,
    results,
    run_id: UUID,
):
    """Persist F2 task assignments as bookings."""

    bookings = []

    for provider, route_result in get_f2_provider_results(
        instance,
        results,
    ):
        for visit in route_result.visits:
            task_id = UUID(visit.task_id)
            provider_id = UUID(provider.provider_id)

            booking = create_booking_record(
                db=db,
                task_id=task_id,
                provider_id=provider_id,
                scheduled_start=minute_to_utc(
                    instance.planning_date,
                    visit.start_minute,
                ),
                scheduled_end=minute_to_utc(
                    instance.planning_date,
                    visit.finish_minute,
                ),
                match_score=0.0,
                explanation={
                    "algorithm": "F2",
                    "travel_minutes": route_result.travel_minutes,
                    "service_minutes": (visit.finish_minute - visit.start_minute),
                    "waiting_minutes": visit.waiting_minutes,
                    "score_available": False,
                },
                run_id=run_id,
            )

            mark_task_as_matched(db, task_id)
            bookings.append(booking)

    return bookings


def persist_f3_bookings(
    db: Session,
    result,
    planning_date,
    run_id: UUID,
):
    """Persist F3 task assignments as bookings."""

    bookings = []

    for explanation in result.explanations:
        task_id = UUID(explanation.task_id)
        provider_id = UUID(explanation.provider_id)

        start_minute = explanation.scheduled_start_minute
        end_minute = start_minute + explanation.service_minutes

        booking = create_booking_record(
            db=db,
            task_id=task_id,
            provider_id=provider_id,
            scheduled_start=minute_to_utc(
                planning_date,
                start_minute,
            ),
            scheduled_end=minute_to_utc(
                planning_date,
                end_minute,
            ),
            match_score=explanation.static_fit,
            explanation={
                "algorithm": "F3",
                "static_fit": explanation.static_fit,
                "inbound_travel_minutes": (explanation.inbound_travel_minutes),
                "service_minutes": explanation.service_minutes,
            },
            run_id=run_id,
        )

        mark_task_as_matched(db, task_id)
        bookings.append(booking)

    return bookings


def calculate_f2_metrics(instance, results) -> dict:
    """Calculate summary metrics for F2 results."""

    assigned = sum(len(route_result.visits) for route_result in results)

    total_travel = sum(route_result.travel_minutes for route_result in results)

    total_service = sum(route_result.service_minutes for route_result in results)

    total_waiting = sum(
        visit.waiting_minutes for route_result in results for visit in route_result.visits
    )

    total_tasks = len(instance.tasks)

    return {
        "total_tasks": total_tasks,
        "assigned_tasks": assigned,
        "unassigned_tasks": total_tasks - assigned,
        "assignment_rate": (assigned / total_tasks if total_tasks else 0.0),
        "total_travel_minutes": total_travel,
        "total_service_minutes": total_service,
        "total_waiting_minutes": total_waiting,
    }


def calculate_f3_metrics(instance, result) -> dict:
    """Calculate summary metrics for F3 results."""

    objective = result.objective

    total_tasks = len(instance.tasks)
    assigned = len(result.explanations)

    return {
        "total_tasks": total_tasks,
        "assigned_tasks": assigned,
        "unassigned_tasks": len(result.unassigned_task_ids),
        "assignment_rate": (assigned / total_tasks if total_tasks else 0.0),
        "total_travel_minutes": objective.travel_minutes,
        "total_mismatch": objective.mismatch,
        "workload_imbalance": objective.workload_imbalance,
        "local_search_iterations": result.local_search_iterations,
    }


def build_f2_result_summary(instance, results) -> dict:
    """Build a JSON-compatible summary of F2 assignments."""

    assignments = []

    for provider, route_result in get_f2_provider_results(
        instance,
        results,
    ):
        for visit in route_result.visits:
            assignments.append(
                {
                    "task_id": visit.task_id,
                    "provider_id": provider.provider_id,
                    "start_minute": visit.start_minute,
                    "finish_minute": visit.finish_minute,
                    "waiting_minutes": visit.waiting_minutes,
                }
            )

    return {"assignments": assignments}


def build_f3_result_summary(result) -> dict:
    """Build a JSON-compatible summary of F3 assignments."""

    assignments = [
        {
            "task_id": item.task_id,
            "provider_id": item.provider_id,
            "scheduled_start_minute": item.scheduled_start_minute,
            "static_fit": item.static_fit,
            "inbound_travel_minutes": item.inbound_travel_minutes,
            "service_minutes": item.service_minutes,
        }
        for item in result.explanations
    ]

    return {
        "assignments": assignments,
        "unassigned_task_ids": list(result.unassigned_task_ids),
        "objective": {
            "unassigned_tasks": result.objective.unassigned_tasks,
            "travel_minutes": result.objective.travel_minutes,
            "mismatch": result.objective.mismatch,
            "workload_imbalance": (result.objective.workload_imbalance),
            "travel_component": result.objective.travel_component,
            "mismatch_component": result.objective.mismatch_component,
            "imbalance_component": (result.objective.imbalance_component),
            "j_rest": result.objective.j_rest,
        },
        "local_search_iterations": result.local_search_iterations,
    }


def execute_matching(
    db: Session,
    planning_date,
    algorithm_name: str = "F3",
    seed: int = 0,
    local_search_seconds: float = 2.0,
) -> dict[str, Any]:
    """Execute matching, persist results and commit atomically.

    Supported algorithms: F2 and F3.
    """

    algorithm_name = algorithm_name.upper()

    if algorithm_name not in {"F2", "F3"}:
        raise ValueError("Unsupported algorithm. Choose F2 or F3.")

    if local_search_seconds <= 0:
        raise ValueError("local_search_seconds must be positive.")

    try:
        instance = build_simulation_instance(
            db,
            planning_date,
            seed=seed,
        )

        if algorithm_name == "F2":
            algorithm_result, runtime_ms = run_f2_matching(instance)

            metrics = calculate_f2_metrics(
                instance,
                algorithm_result,
            )

            result_summary = build_f2_result_summary(
                instance,
                algorithm_result,
            )

            parameters = {
                "seed": seed,
            }

        else:
            algorithm_result, runtime_ms = run_f3_matching(
                instance,
                local_search_seconds=local_search_seconds,
            )

            metrics = calculate_f3_metrics(
                instance,
                algorithm_result,
            )

            result_summary = build_f3_result_summary(
                algorithm_result,
            )

            parameters = {
                "seed": seed,
                "local_search_seconds": local_search_seconds,
            }

        run = save_algorithm_run(
            db=db,
            algorithm_name=algorithm_name,
            instance=instance,
            runtime_ms=runtime_ms,
            parameters=parameters,
            metrics=metrics,
            result=result_summary,
        )

        if algorithm_name == "F2":
            bookings = persist_f2_bookings(
                db,
                instance,
                algorithm_result,
                run.id,
            )
        else:
            bookings = persist_f3_bookings(
                db,
                algorithm_result,
                planning_date,
                run.id,
            )

        db.commit()
        for booking in bookings:
            send_user_notification(
                db,
                booking.provider_id,
                "New booking assigned",
                "You have received a new Fixora booking request.",
            )
            task = db.get(DBTask, booking.task_id)
            if task is not None:
                send_user_notification(
                    db,
                    task.customer_id,
                    "Provider assigned",
                    "An Fixora service provider has been assigned to your request.",
                )

        return {
            "run_id": str(run.id),
            "algorithm_name": algorithm_name,
            "planning_date": planning_date.isoformat(),
            "runtime_ms": runtime_ms,
            "metrics": metrics,
            "booking_count": len(bookings),
        }

    except Exception:
        db.rollback()
        raise
