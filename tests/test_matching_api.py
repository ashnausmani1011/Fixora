
from datetime import UTC, date, datetime
from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from fixora.auth.dependencies import get_current_user
from fixora.database.enums import DataSource, UserRole
from fixora.database.session import get_db
from fixora.main import app


@pytest.fixture
def client():
    test_db = Session()
    app.dependency_overrides[get_db] = lambda: test_db

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()
    test_db.close()


def set_user_role(role):
    app.dependency_overrides[get_current_user] = lambda: type(
        "TestUser", (), {"role": role}
    )()


def test_matching_requires_authentication(client):
    response = client.post(
        "/matching/run",
        json={"planning_date": "2026-11-20", "algorithm_name": "F3"},
    )

    assert response.status_code == 401


@pytest.mark.parametrize(
    "role",
    [UserRole.CUSTOMER, UserRole.PROVIDER],
)
def test_non_admin_cannot_run_matching(client, role):
    set_user_role(role)

    response = client.post(
        "/matching/run",
        json={"planning_date": "2026-11-20", "algorithm_name": "F3"},
    )

    assert response.status_code == 403


def test_admin_can_run_matching(client, monkeypatch):
    set_user_role(UserRole.ADMIN)

    run_id = uuid4()
    expected_result = {
        "run_id": str(run_id),
        "algorithm_name": "F3",
        "planning_date": "2026-11-20",
        "runtime_ms": 120,
        "metrics": {"assigned_tasks": 2, "unassigned_tasks": 0},
        "booking_count": 2,
    }

    def mock_execute_matching(**kwargs):
        assert kwargs["algorithm_name"] == "F3"
        assert kwargs["planning_date"] == date(2026, 11, 20)
        return expected_result

    monkeypatch.setattr(
        "fixora.api.routes.matching.execute_matching",
        mock_execute_matching,
    )

    response = client.post(
        "/matching/run",
        json={"planning_date": "2026-11-20", "algorithm_name": "F3"},
    )

    assert response.status_code == 200
    assert response.json()["run_id"] == str(run_id)
    assert response.json()["algorithm_name"] == "F3"
    assert response.json()["booking_count"] == 2


@pytest.mark.parametrize(
    "payload",
    [
        {
            "planning_date": "2026-11-20",
            "algorithm_name": "F4",
        },
        {
            "planning_date": "2026-11-20",
            "algorithm_name": "F3",
            "local_search_seconds": 0,
        },
    ],
)
def test_invalid_matching_request_returns_422(client, payload):
    set_user_role(UserRole.ADMIN)

    response = client.post("/matching/run", json=payload)

    assert response.status_code == 422


def test_matching_value_error_returns_400(client, monkeypatch):
    set_user_role(UserRole.ADMIN)

    def mock_execute_matching(**kwargs):
        raise ValueError("No eligible providers found.")

    monkeypatch.setattr(
        "fixora.api.routes.matching.execute_matching",
        mock_execute_matching,
    )

    response = client.post(
        "/matching/run",
        json={"planning_date": "2026-11-20", "algorithm_name": "F2"},
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "No eligible providers found."


def test_admin_can_retrieve_matching_run(client, monkeypatch):
    set_user_role(UserRole.ADMIN)

    run_id = uuid4()
    run = SimpleNamespace(
        id=run_id,
        feature="matching",
        algorithm_name="F3",
        algorithm_version="current",
        parameters={"seed": 0, "local_search_seconds": 2.0},
        input_summary={
            "planning_date": "2026-11-20",
            "total_tasks": 2,
            "total_providers": 3,
        },
        metrics={"assigned_tasks": 2, "unassigned_tasks": 0},
        result={
            "assignments": [
                {
                    "task_id": str(uuid4()),
                    "provider_id": str(uuid4()),
                    "scheduled_start_minute": 600,
                }
            ],
            "unassigned_task_ids": [],
        },
        runtime_ms=120,
        data_source=DataSource.LIVE,
        created_at=datetime(2026, 11, 14, tzinfo=UTC),
    )

    monkeypatch.setattr(
        Session,
        "scalar",
        lambda self, statement: run,
    )

    response = client.get(f"/matching/runs/{run_id}")

    assert response.status_code == 200
    data = response.json()

    assert data["run_id"] == str(run_id)
    assert data["algorithm_name"] == "F3"
    assert data["result"]["assignments"]
    assert data["result"]["unassigned_task_ids"] == []
    assert data["data_source"] == "live"


def test_matching_run_not_found(client, monkeypatch):
    set_user_role(UserRole.ADMIN)

    monkeypatch.setattr(
        Session,
        "scalar",
        lambda self, statement: None,
    )

    response = client.get(f"/matching/runs/{uuid4()}")

    assert response.status_code == 404
    assert response.json()["detail"] == "Matching run not found."


@pytest.mark.parametrize(
    "role",
    [UserRole.CUSTOMER, UserRole.PROVIDER],
)
def test_non_admin_cannot_retrieve_matching_run(client, role):
    set_user_role(role)

    response = client.get(f"/matching/runs/{uuid4()}")

    assert response.status_code == 403
