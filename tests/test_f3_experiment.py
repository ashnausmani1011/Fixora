from datetime import date
from pathlib import Path

import pytest

from fixora.simulator import f3_experiment
from fixora.simulator.f3_experiment import run_f3_evaluation


def test_f3_evaluation_runs_all_methods_and_hypotheses(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(f3_experiment, "LOCAL_SEARCH_SECONDS", 0.0)

    output_path = tmp_path / "f3_results.json"

    report = run_f3_evaluation(
        planning_date=date(2026, 11, 10),
        seeds=[42],
        output_path=output_path,
        exact_seed_count=1,
    )

    assert set(report["loads"]) == {"low", "high"}

    for load_data in report["loads"].values():
        assert set(load_data["methods"]) == {"b1", "b2", "b3", "f3"}

        for method_data in load_data["methods"].values():
            assert len(method_data["runs"]) == 1
            assert method_data["runs"][0]["seed"] == 42
            assert "assignment_rate" in method_data["summary"]["metrics"]

    assert set(report["hypotheses"]) == {"H1", "H2"}
    assert len(report["h3"]["runs"]["default"]) == 1
    assert len(report["h3"]["runs"]["increased"]) == 1
    assert output_path.exists()


def test_f3_evaluation_saves_valid_json(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(f3_experiment, "LOCAL_SEARCH_SECONDS", 0.0)

    output_path = tmp_path / "f3_results.json"

    run_f3_evaluation(
        seeds=[42],
        output_path=output_path,
        exact_seed_count=1,
    )

    import json

    saved_report = json.loads(
        output_path.read_text(encoding="utf-8")
    )

    assert saved_report["seeds"] == [42]
    assert saved_report["design"]["low_load"]["tasks"] == 8
    assert saved_report["design"]["high_load"]["tasks"] == 25
    assert saved_report["tier_a_small_exact_comparison"]["seeds"] == [42]


def test_empty_seed_list_is_rejected(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="At least one seed"):
        run_f3_evaluation(
            seeds=[],
            output_path=tmp_path / "empty.json",
        )


def test_duplicate_seeds_are_rejected(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="unique"):
        run_f3_evaluation(
            seeds=[42, 42],
            output_path=tmp_path / "duplicate.json",
        )


def test_negative_seeds_are_rejected(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="negative"):
        run_f3_evaluation(
            seeds=[-1],
            output_path=tmp_path / "negative.json",
        )


def test_zero_exact_seed_count_is_rejected(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="exact comparison seed"):
        run_f3_evaluation(
            seeds=[42],
            output_path=tmp_path / "zero_exact.json",
            exact_seed_count=0,
        )
