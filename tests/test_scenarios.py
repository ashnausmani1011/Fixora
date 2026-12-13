
"""Tests for predefined Fixora experiment scenarios."""

from fixora.simulator.scenarios import (
    MEDIUM_SCENARIO,
    SCENARIOS,
    SMALL_SCENARIO,
)


def test_small_scenario_configuration() -> None:
    assert SMALL_SCENARIO.name == "small"
    assert SMALL_SCENARIO.customer_count == 10
    assert SMALL_SCENARIO.provider_count == 5
    assert SMALL_SCENARIO.task_count == 8


def test_medium_scenario_configuration() -> None:
    assert MEDIUM_SCENARIO.name == "medium"
    assert MEDIUM_SCENARIO.customer_count == 30
    assert MEDIUM_SCENARIO.provider_count == 5
    assert MEDIUM_SCENARIO.task_count == 25


def test_scenarios_contains_both_scenarios() -> None:
    assert SCENARIOS == (SMALL_SCENARIO, MEDIUM_SCENARIO)


def test_scenario_task_count_does_not_exceed_customer_count() -> None:
    for scenario in SCENARIOS:
        assert scenario.task_count <= scenario.customer_count


def test_load_comparison_uses_same_window_tightness() -> None:
    assert SMALL_SCENARIO.config.window_tightness == "moderate"
    assert MEDIUM_SCENARIO.config.window_tightness == "moderate"


def test_load_comparison_uses_same_provider_count() -> None:
    assert SMALL_SCENARIO.provider_count == MEDIUM_SCENARIO.provider_count
