"""Focused tests for the F3 objective."""

from datetime import date

import pytest

from fixora.algorithms.f3_objective import (
    compute_normalizers,
    evaluate_objective,
    static_provider_fit,
)
from fixora.simulator.models import (
    Location,
    Provider,
    ProviderAvailability,
    SimulationInstance,
    Task,
)


def make_provider(provider_id: str = "P001") -> Provider:
    return Provider(
        provider_id=provider_id,
        base_location=Location(19.05, 73.05),
        service_radius_km=20.0,
        max_daily_minutes=480,
        skills={"cleaning": 3},
        availability=[
            ProviderAvailability(2, 540, 1020),
        ],
        rating_sum=45.0,
        rating_count=10,
        approved=True,
    )


def make_task(
    task_id: str = "T001",
    service_minutes: int = 30,
    latitude: float = 19.05,
    longitude: float = 73.05,
) -> Task:
    location = Location(latitude, longitude)
    return Task(
        task_id=task_id,
        customer_id=f"C{task_id}",
        category_id="cleaning",
        entry_location=location,
        exit_location=location,
        service_minutes=service_minutes,
        earliest_start=600,
        deadline=800,
    )


def make_instance(
    providers: list[Provider] | None = None,
    tasks: list[Task] | None = None,
) -> SimulationInstance:
    return SimulationInstance(
        planning_date=date(2026, 11, 10),
        seed=42,
        customers=[],
        providers=providers if providers is not None else [make_provider()],
        tasks=tasks if tasks is not None else [make_task()],
        parameters={
            "circuity_factor": 1.3,
            "speed_kmph": 30.0,
        },
    )


def test_static_fit_uses_only_skill_and_bayesian_rating() -> None:
    provider = make_provider()
    task = make_task()

    expected_rating = ((3.5 * 5) + 45.0) / 15.0
    expected_score = (1.0 + (expected_rating - 1.0) / 4.0) / 2.0

    assert static_provider_fit(provider, task) == pytest.approx(
        expected_score
    )


def test_normalizers_include_structurally_eligible_provider() -> None:
    ineligible_provider = make_provider("P002")
    ineligible_provider.approved = False

    instance = make_instance([
        make_provider("P001"),
        ineligible_provider,
    ])

    normalizers = compute_normalizers(instance)

    assert normalizers.typical_travel_minutes == 1
    assert normalizers.reference_capacity_minutes == 480
    assert normalizers.max_capacity_minutes == 480
    assert normalizers.max_service_minutes == 30
    assert normalizers.eligible_provider_ids == frozenset({"P001"})


def test_unapproved_provider_is_excluded_from_eligible_set() -> None:
    provider = make_provider()
    provider.approved = False

    normalizers = compute_normalizers(make_instance([provider]))

    assert normalizers.eligible_provider_ids == frozenset()
    assert normalizers.reference_capacity_minutes == 0


def test_unassigned_tasks_are_counted() -> None:
    instance = make_instance()
    normalizers = compute_normalizers(instance)

    result = evaluate_objective(instance, {}, normalizers)

    assert result.unassigned_tasks == 1
    assert result.travel_minutes == 0
    assert result.mismatch == 0
    assert result.objective_pair == (1, 0.0)


def test_assigned_task_has_zero_travel_at_provider_base() -> None:
    instance = make_instance()
    normalizers = compute_normalizers(instance)

    result = evaluate_objective(
        instance,
        {"P001": [instance.tasks[0]]},
        normalizers,
    )

    assert result.unassigned_tasks == 0
    assert result.travel_minutes == 0
    assert result.mismatch == pytest.approx(
        1.0 - static_provider_fit(instance.providers[0], instance.tasks[0])
    )
    assert result.objective_pair[0] == 0


def test_workload_imbalance_uses_service_minutes_only() -> None:
    first_provider = make_provider("P001")
    second_provider = make_provider("P002")
    first_task = make_task("T001", 30)
    second_task = make_task("T002", 45)

    instance = make_instance(
        [first_provider, second_provider],
        [first_task, second_task],
    )
    normalizers = compute_normalizers(instance)

    result = evaluate_objective(
        instance,
        {"P001": [first_task, second_task]},
        normalizers,
    )

    assert result.workload_imbalance == 75
    assert result.imbalance_component == pytest.approx(
        0.5 * 75 / 480
    )


def test_lexicographic_objective_prioritizes_served_tasks() -> None:
    instance = make_instance()
    normalizers = compute_normalizers(instance)

    unassigned = evaluate_objective(instance, {}, normalizers)
    assigned = evaluate_objective(
        instance,
        {"P001": [instance.tasks[0]]},
        normalizers,
    )

    assert assigned.objective_pair < unassigned.objective_pair


def test_duplicate_task_assignment_is_rejected() -> None:
    instance = make_instance([
        make_provider("P001"),
        make_provider("P002"),
    ])
    task = instance.tasks[0]
    normalizers = compute_normalizers(instance)

    with pytest.raises(ValueError, match="more than once"):
        evaluate_objective(
            instance,
            {"P001": [task], "P002": [task]},
            normalizers,
        )


def test_unknown_provider_is_rejected() -> None:
    instance = make_instance()
    normalizers = compute_normalizers(instance)

    with pytest.raises(ValueError, match="Unknown provider"):
        evaluate_objective(
            instance,
            {"UNKNOWN": [instance.tasks[0]]},
            normalizers,
        )


def test_custom_mismatch_weight_is_used() -> None:
    instance = make_instance()
    instance.parameters["mismatch_weight"] = 0.8
    normalizers = compute_normalizers(instance)

    result = evaluate_objective(
        instance,
        {"P001": [instance.tasks[0]]},
        normalizers,
    )

    expected = 0.8 * result.mismatch / len(instance.tasks)
    assert result.mismatch_component == pytest.approx(expected)


def test_negative_mismatch_weight_is_rejected() -> None:
    instance = make_instance()
    instance.parameters["mismatch_weight"] = -0.1

    with pytest.raises(ValueError, match="finite non-negative"):
        evaluate_objective(instance, {})

def test_zero_eligible_providers_handles_unassigned_tasks():
    provider = make_provider()
    provider.approved = False

    instance = make_instance(
        providers=[provider],
        tasks=[make_task()],
    )

    normalizers = compute_normalizers(instance)
    result = evaluate_objective(instance, {}, normalizers)

    assert normalizers.eligible_provider_ids == frozenset()
    assert result.unassigned_tasks == 1
    assert result.objective_pair == (1, 0.0)