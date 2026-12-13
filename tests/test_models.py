
"""Tests for Fixora simulator data models."""

from datetime import date

import pytest

from fixora.simulator.models import (
    Customer,
    Location,
    Provider,
    ProviderAvailability,
    SimulationInstance,
    Task,
)


@pytest.fixture
def sample_location():
    return Location(latitude=19.0330, longitude=73.0297)


def test_location_accepts_valid_coordinates(sample_location):
    assert sample_location.latitude == 19.0330
    assert sample_location.longitude == 73.0297


@pytest.mark.parametrize(
    "latitude, longitude",
    [(91, 73), (-91, 73), (19, 181), (19, -181)],
)
def test_location_rejects_invalid_coordinates(latitude, longitude):
    with pytest.raises(ValueError):
        Location(latitude=latitude, longitude=longitude)


def test_customer_creation(sample_location):
    customer = Customer(customer_id="C001", location=sample_location)
    assert customer.customer_id == "C001"


def test_task_creation(sample_location):
    task = Task(
        task_id="T001",
        customer_id="C001",
        category_id="cleaning",
        entry_location=sample_location,
        exit_location=sample_location,
        service_minutes=60,
        earliest_start=600,
        deadline=840,
    )

    assert task.service_minutes == 60
    assert task.earliest_start == 600
    assert task.deadline == 840


@pytest.mark.parametrize(
    "service_minutes, earliest_start, deadline",
    [(0, 600, 840), (60, 840, 840), (60, 900, 600), (60, -1, 840)],
)
def test_task_rejects_invalid_values(
    sample_location, service_minutes, earliest_start, deadline
):
    with pytest.raises(ValueError):
        Task(
            task_id="T001",
            customer_id="C001",
            category_id="cleaning",
            entry_location=sample_location,
            exit_location=sample_location,
            service_minutes=service_minutes,
            earliest_start=earliest_start,
            deadline=deadline,
        )


def test_provider_availability(sample_location):
    availability = ProviderAvailability(
        weekday=1,
        start_minute=540,
        end_minute=1020,
    )

    provider = Provider(
        provider_id="P001",
        base_location=sample_location,
        service_radius_km=10,
        max_daily_minutes=480,
        availability=[availability],
    )

    assert provider.availability[0].weekday == 1


def test_provider_rejects_duplicate_weekdays(sample_location):
    availability = [
        ProviderAvailability(weekday=1, start_minute=540, end_minute=1020),
        ProviderAvailability(weekday=1, start_minute=600, end_minute=1080),
    ]

    with pytest.raises(ValueError):
        Provider(
            provider_id="P001",
            base_location=sample_location,
            service_radius_km=10,
            max_daily_minutes=480,
            availability=availability,
        )


def test_simulation_instance_rejects_duplicate_task_ids(sample_location):
    customer = Customer("C001", sample_location)

    task = Task(
        task_id="T001",
        customer_id="C001",
        category_id="cleaning",
        entry_location=sample_location,
        exit_location=sample_location,
        service_minutes=60,
        earliest_start=600,
        deadline=840,
    )

    with pytest.raises(ValueError):
        SimulationInstance(
            planning_date=date(2026, 11, 10),
            seed=42,
            customers=[customer],
            providers=[],
            tasks=[task, task],
        )
