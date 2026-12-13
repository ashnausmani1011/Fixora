
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from fixora.auth.passwords import hash_password
from fixora.database.base import Base
from fixora.database.enums import UserRole
from fixora.database.service_categories import ServiceCategory
from fixora.database.session import get_db
from fixora.database.users import User
from fixora.main import app


@pytest.fixture
def setup_api():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    Base.metadata.create_all(engine)

    TestingSessionLocal = sessionmaker(
        bind=engine,
        autoflush=False,
        expire_on_commit=False,
    )

    def override_get_db():
        with TestingSessionLocal() as db:
            yield db

    app.dependency_overrides[get_db] = override_get_db

    with TestingSessionLocal() as db:
        admin = User(
            name="Test Admin",
            email="admin.task@example.com",
            password_hash=hash_password("Admin@12345"),
            role=UserRole.ADMIN,
        )

        customer = User(
            name="Test Customer",
            email="customer.task@example.com",
            password_hash=hash_password("Customer@12345"),
            role=UserRole.CUSTOMER,
        )

        db.add_all([admin, customer])
        db.flush()

        review_category = ServiceCategory(
            name="Review Test Category",
            default_duration_min=60,
            requires_extra_review=True,
            active=True,
        )

        normal_category = ServiceCategory(
            name="Normal Test Category",
            default_duration_min=60,
            requires_extra_review=False,
            active=True,
        )

        db.add_all([review_category, normal_category])
        db.commit()

        admin_id = admin.id
        review_category_id = review_category.id
        normal_category_id = normal_category.id

    with TestClient(app) as client:
        yield (
            client,
            admin_id,
            review_category_id,
            normal_category_id,
        )

    app.dependency_overrides.clear()
    Base.metadata.drop_all(engine)
    engine.dispose()


def get_token(client, email, password):
    response = client.post(
        "/auth/login",
        json={
            "email": email,
            "password": password,
        },
    )

    assert response.status_code == 200
    return response.json()["access_token"]


def create_task(client, category_id, token):
    response = client.post(
        "/tasks",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "category_id": str(category_id),
            "raw_text": "Need assistance with a test task",
            "language": "en",
            "pickup_locality": "Churchgate",
            "pickup_lat": 18.9322,
            "pickup_lng": 72.8264,
            "window_start": "2026-11-16T10:00:00+05:30",
            "window_end": "2026-11-16T12:00:00+05:30",
            "duration_min": 60,
        },
    )

    assert response.status_code == 201
    return response.json()["id"]


def test_admin_can_approve_task(setup_api):
    client, _, review_category_id, _ = setup_api

    customer_token = get_token(
        client,
        "customer.task@example.com",
        "Customer@12345",
    )

    admin_token = get_token(
        client,
        "admin.task@example.com",
        "Admin@12345",
    )

    task_id = create_task(
        client,
        review_category_id,
        customer_token,
    )

    response = client.post(
        f"/admin/tasks/{task_id}/review",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"decision": "approved"},
    )

    assert response.status_code == 200
    assert response.json()["task_id"] == task_id
    assert response.json()["status"] == "pending"


def test_admin_can_reject_task(setup_api):
    client, _, review_category_id, _ = setup_api

    customer_token = get_token(
        client,
        "customer.task@example.com",
        "Customer@12345",
    )

    admin_token = get_token(
        client,
        "admin.task@example.com",
        "Admin@12345",
    )

    task_id = create_task(
        client,
        review_category_id,
        customer_token,
    )

    response = client.post(
        f"/admin/tasks/{task_id}/review",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"decision": "rejected"},
    )

    assert response.status_code == 200
    assert response.json()["status"] == "rejected"


def test_customer_cannot_review_task(setup_api):
    client, _, review_category_id, _ = setup_api

    customer_token = get_token(
        client,
        "customer.task@example.com",
        "Customer@12345",
    )

    task_id = create_task(
        client,
        review_category_id,
        customer_token,
    )

    response = client.post(
        f"/admin/tasks/{task_id}/review",
        headers={"Authorization": f"Bearer {customer_token}"},
        json={"decision": "approved"},
    )

    assert response.status_code == 403


def test_normal_pending_task_cannot_be_reviewed(setup_api):
    client, _, _, normal_category_id = setup_api

    customer_token = get_token(
        client,
        "customer.task@example.com",
        "Customer@12345",
    )

    admin_token = get_token(
        client,
        "admin.task@example.com",
        "Admin@12345",
    )

    task_id = create_task(
        client,
        normal_category_id,
        customer_token,
    )

    response = client.post(
        f"/admin/tasks/{task_id}/review",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"decision": "approved"},
    )

    assert response.status_code == 409
    assert "awaiting review" in response.json()["detail"]


def test_reviewing_nonexistent_task_returns_404(setup_api):
    client, _, _, _ = setup_api

    admin_token = get_token(
        client,
        "admin.task@example.com",
        "Admin@12345",
    )

    response = client.post(
        f"/admin/tasks/{uuid4()}/review",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"decision": "approved"},
    )

    assert response.status_code == 404


def test_task_review_requires_authentication(setup_api):
    client, _, _, _ = setup_api

    response = client.post(
        f"/admin/tasks/{uuid4()}/review",
        json={"decision": "approved"},
    )

    assert response.status_code == 401
