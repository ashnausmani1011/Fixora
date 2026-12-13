
"""Tests for the synthetic instance generator."""

from datetime import date

import pytest

from fixora.simulator.generator import (
    GeneratorConfig,
    generate_instance,
)


def test_generator_creates_correct_entity_counts() -> None:
    instance = generate_instance(
        date(2026, 11, 10),
        seed=42,
        customer_count=10,
        provider_count=5,
        task_count=8,
    )

    assert len(instance.customers) == 10
    assert len(instance.providers) == 5
    assert len(instance.tasks) == 8


def test_same_seed_generates_identical_instances() -> None:
    first = generate_instance(date(2026, 11, 10), seed=42)
    second = generate_instance(date(2026, 11, 10), seed=42)

    assert first == second


def test_different_seeds_generate_different_instances() -> None:
    first = generate_instance(date(2026, 11, 10), seed=42)
    second = generate_instance(date(2026, 11, 10), seed=99)

    assert first != second


def test_generated_ids_are_unique() -> None:
    instance = generate_instance(date(2026, 11, 10), seed=42)

    for objects, attribute in (
        (instance.customers, "customer_id"),
        (instance.providers, "provider_id"),
        (instance.tasks, "task_id"),
    ):
        ids = [getattr(item, attribute) for item in objects]
        assert len(ids) == len(set(ids))


@pytest.mark.parametrize(
    ("customers", "providers", "tasks"),
    [
        (0, 5, 3),
        (5, 0, 3),
        (5, 3, 0),
        (2, 3, 3),
    ],
)
def test_invalid_entity_counts_are_rejected(
    customers: int,
    providers: int,
    tasks: int,
) -> None:
    with pytest.raises(ValueError):
        generate_instance(
            date(2026, 11, 10),
            seed=42,
            customer_count=customers,
            provider_count=providers,
            task_count=tasks,
        )


def test_generated_tasks_have_valid_time_windows() -> None:
    instance = generate_instance(date(2026, 11, 10), seed=42)

    for task in instance.tasks:
        assert task.earliest_start < task.deadline
        assert task.service_minutes > 0
        assert task.deadline <= 1020


def test_custom_category_mix_is_applied() -> None:
    config = GeneratorConfig(
        category_weights=(("plumbing", 1.0),)
    )

    instance = generate_instance(
        date(2026, 11, 10), seed=42, config=config
    )

    assert all(task.category_id == "plumbing" for task in instance.tasks)
    assert all("plumbing" in provider.skills for provider in instance.providers)


@pytest.mark.parametrize("tightness", ["tight", "moderate", "wide"])
def test_configurable_window_tightness(tightness: str) -> None:
    config = GeneratorConfig(window_tightness=tightness)

    instance = generate_instance(
        date(2026, 11, 10), seed=42, config=config
    )

    for task in instance.tasks:
        slack = task.deadline - task.earliest_start - task.service_minutes

        if tightness == "tight":
            assert 0 <= slack <= 30
        elif tightness == "moderate":
            assert 31 <= slack <= 120
        else:
            assert 121 <= slack <= 240


def test_custom_shift_pattern_is_applied() -> None:
    config = GeneratorConfig(
        shift_patterns=((600, 1080),)
    )

    instance = generate_instance(
        date(2026, 11, 10), seed=42, config=config
    )

    for provider in instance.providers:
        shift = provider.availability[0]
        assert shift.start_minute == 600
        assert shift.end_minute == 1080


def test_custom_rating_range_is_applied() -> None:
    config = GeneratorConfig(rating_min=4.0, rating_max=4.5)

    instance = generate_instance(
        date(2026, 11, 10), seed=42, config=config
    )

    for provider in instance.providers:
        average_rating = provider.rating_sum / provider.rating_count
        assert 4.0 <= average_rating <= 4.5


def test_generator_records_configuration_parameters() -> None:
    config = GeneratorConfig(
        window_tightness="wide",
        circuity_factor=1.5,
        speed_kmph=25.0,
    )

    instance = generate_instance(
        date(2026, 11, 10), seed=42, config=config
    )

    assert instance.parameters["window_tightness"] == "wide"
    assert instance.parameters["circuity_factor"] == 1.5
    assert instance.parameters["speed_kmph"] == 25.0


@pytest.mark.parametrize(
    "kwargs",
    [
        {"window_tightness": "invalid"},
        {"category_weights": ()},
        {"rating_min": 0.5},
        {"rating_max": 5.5},
        {"shift_patterns": ()},
        {"shift_patterns": ((900, 600),)},
        {"circuity_factor": 0.5},
        {"speed_kmph": 0},
        {"skill_level_weights": (0, 0, 0)},
    ],
)
def test_invalid_generator_config_is_rejected(
    kwargs: dict,
) -> None:
    with pytest.raises(ValueError):
        GeneratorConfig(**kwargs)


def test_default_area_configuration_is_preserved() -> None:
    instance = generate_instance(date(2026, 11, 10), seed=42)

    assert instance.parameters["area"] == "Panvel and Navi Mumbai"
    assert instance.parameters["center_latitude"] == 19.05
    assert instance.parameters["center_longitude"] == 73.05
    assert instance.parameters["location_spread_degrees"] == 0.08


def test_custom_area_configuration_is_applied() -> None:
    config = GeneratorConfig(
        area_name="Mumbai",
        center_latitude=19.0760,
        center_longitude=72.8777,
        location_spread_degrees=0.02,
    )

    instance = generate_instance(
        date(2026, 11, 10), seed=42, config=config
    )

    assert instance.parameters["area"] == "Mumbai"
    assert instance.parameters["center_latitude"] == 19.0760
    assert instance.parameters["center_longitude"] == 72.8777
    assert instance.parameters["location_spread_degrees"] == 0.02

    for customer in instance.customers:
        assert 19.0560 <= customer.location.latitude <= 19.0960
        assert 72.8577 <= customer.location.longitude <= 72.8977


@pytest.mark.parametrize(
    "kwargs",
    [
        {"area_name": ""},
        {"center_latitude": 91.0},
        {"center_latitude": -91.0},
        {"center_longitude": 181.0},
        {"center_longitude": -181.0},
        {"location_spread_degrees": 0},
        {"location_spread_degrees": -0.1},
        {"center_latitude": 89.99, "location_spread_degrees": 1.0},
    ],
)
def test_invalid_geographic_configuration_is_rejected(
    kwargs: dict,
) -> None:
    with pytest.raises(ValueError):
        GeneratorConfig(**kwargs)


def test_custom_area_generation_is_reproducible() -> None:
    config = GeneratorConfig(
        area_name="Mumbai",
        center_latitude=19.0760,
        center_longitude=72.8777,
        location_spread_degrees=0.02,
    )

    first = generate_instance(date(2026, 11, 10), seed=42, config=config)
    second = generate_instance(date(2026, 11, 10), seed=42, config=config)

    assert first == second
def test_custom_skill_level_distribution_is_applied() -> None:
    config = GeneratorConfig(
        skill_level_weights=(0.0, 0.0, 1.0),
    )

    instance = generate_instance(
        date(2026, 11, 10),
        seed=42,
        config=config,
    )

    for provider in instance.providers:
        assert all(level == 3 for level in provider.skills.values())

def test_all_generated_locations_respect_geographic_bounds() -> None:
    config = GeneratorConfig(
        area_name="Test Area",
        center_latitude=40.0,
        center_longitude=-73.0,
        location_spread_degrees=0.05,
    )

    instance = generate_instance(
        planning_date=date(2026, 11, 10),
        seed=42,
        customer_count=20,
        provider_count=10,
        task_count=15,
        config=config,
    )

    min_lat = config.center_latitude - config.location_spread_degrees
    max_lat = config.center_latitude + config.location_spread_degrees
    min_lon = config.center_longitude - config.location_spread_degrees
    max_lon = config.center_longitude + config.location_spread_degrees

    locations = [
        customer.location for customer in instance.customers
    ] + [
        provider.base_location for provider in instance.providers
    ]

    for location in locations:
        assert min_lat <= location.latitude <= max_lat
        assert min_lon <= location.longitude <= max_lon

    customers = {
        customer.customer_id: customer
        for customer in instance.customers
    }

    for task in instance.tasks:
        customer = customers[task.customer_id]

        assert task.entry_location == customer.location
        assert abs(
            task.exit_location.latitude - task.entry_location.latitude
        ) <= 0.002
        assert abs(
            task.exit_location.longitude - task.entry_location.longitude
        ) <= 0.002

        assert -90 <= task.exit_location.latitude <= 90
        assert -180 <= task.exit_location.longitude <= 180