"""Predefined reproducible experiment scenarios for Fixora."""

from dataclasses import dataclass

from fixora.simulator.generator import GeneratorConfig


@dataclass(frozen=True)
class Scenario:
    """Defines the size and generation settings of an experiment scenario."""

    name: str
    customer_count: int
    provider_count: int
    task_count: int
    config: GeneratorConfig


SMALL_SCENARIO = Scenario(
    name="small",
    customer_count=10,
    provider_count=5,
    task_count=8,
    config=GeneratorConfig(
        window_tightness="moderate",
    ),
)

MEDIUM_SCENARIO = Scenario(
    name="medium",
    customer_count=30,
    provider_count=5,
    task_count=25,
    config=GeneratorConfig(
        window_tightness="moderate",
    ),
)

SCENARIOS = (
    SMALL_SCENARIO,
    MEDIUM_SCENARIO,
)
