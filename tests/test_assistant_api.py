from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from fixora.api.assistant_schemas import (
    AssistantExtractResponse,
    ExtractedTaskDetails,
)
from fixora.database.assistant_conversations import AssistantConversation
from fixora.database.base import Base
from fixora.database.enums import AssistantIntent, PreferredLanguage
from fixora.database.llm_calls import LLMCall
from fixora.database.service_categories import ServiceCategory
from fixora.database.session import get_db
from fixora.database.tasks import Task
from fixora.database.users import User
from fixora.main import app
from fixora.services.assistant_service import AssistantExtractionResult


@pytest.fixture
def api_context():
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

    with TestClient(app) as client:
        yield client, TestingSessionLocal

    app.dependency_overrides.clear()
    Base.metadata.drop_all(engine)
    engine.dispose()


def register_and_login(client):
    client.post(
        "/auth/register",
        json={
            "name": "Assistant Test Customer",
            "email": "assistant.customer@example.com",
            "password": "Test@12345",
            "role": "customer",
        },
    )

    response = client.post(
        "/auth/login",
        json={
            "email": "assistant.customer@example.com",
            "password": "Test@12345",
        },
    )

    return response.json()["access_token"]


def create_category(session_factory):
    with session_factory() as db:
        category = ServiceCategory(
            name="Electrician",
            default_duration_min=60,
            active=True,
        )
        db.add(category)
        db.commit()
        db.refresh(category)
        return category.id


def create_conversation(session_factory):
    with session_factory() as db:
        customer = db.scalar(
            select(User).where(
                User.email == "assistant.customer@example.com"
            )
        )

        assert customer is not None

        conversation = AssistantConversation(
            customer_id=customer.id,
            language="en",
            messages=[],
            extracted_details={},
            status="active",
        )

        db.add(conversation)
        db.commit()
        db.refresh(conversation)

        return conversation.id


def create_successful_extraction(category_id):
    extraction = AssistantExtractResponse(
        language=PreferredLanguage.ENGLISH,
        intent=AssistantIntent.CREATE_TASK,
        category_id=category_id,
        extracted_details=ExtractedTaskDetails(
            category_name="Electrician",
            pickup_locality="Churchgate",
            requested_date="2026-11-16",
            window_start_time="10:00",
            window_end_time="12:00",
            duration_min=60,
            special_requirements={},
        ),
        ready_for_task_creation=True,
    )

    return AssistantExtractionResult(
        response=extraction,
        model="test-model",
        latency_ms=850,
        tokens_in=100,
        tokens_out=50,
        valid_json=True,
    )


def create_incomplete_extraction():
    extraction = AssistantExtractResponse(
        language=PreferredLanguage.ENGLISH,
        intent=AssistantIntent.CREATE_TASK,
        extracted_details=ExtractedTaskDetails(
            category_name="Electrician",
        ),
        missing_fields=[
            "pickup_locality",
            "requested_date",
            "window_start_time",
            "window_end_time",
        ],
        clarification_question="Please provide the missing details.",
        ready_for_task_creation=False,
    )

    return AssistantExtractionResult(
        response=extraction,
        model="test-model",
        latency_ms=500,
        tokens_in=60,
        tokens_out=30,
        valid_json=True,
    )


def task_request(conversation_id=None):
    payload = {
        "message": (
            "I need an electrician in Churchgate on 16 November 2026, "
            "from 10 AM to 12 PM. It should take 60 minutes."
        ),
        "language": "en",
        "pickup_lat": 18.9322,
        "pickup_lng": 72.8264,
    }

    if conversation_id is not None:
        payload["conversation_id"] = str(conversation_id)

    return payload


def test_assistant_task_creation_saves_llm_call(
    api_context,
    monkeypatch,
):
    client, session_factory = api_context

    token = register_and_login(client)
    category_id = create_category(session_factory)
    result = create_successful_extraction(category_id)

    monkeypatch.setattr(
        "fixora.api.routes.assistant.extract_task_details_with_metadata",
        lambda db, request: result,
    )

    response = client.post(
        "/assistant/tasks",
        headers={"Authorization": f"Bearer {token}"},
        json=task_request(),
    )

    assert response.status_code == 200

    data = response.json()
    assert data["task"] is not None
    assert data["task"]["raw_text"].startswith(
        "I need an electrician"
    )
    assert data["task"]["status"] == "pending"
    assert data["extraction"]["intent"] == "create_task"
    assert data["extraction"]["ready_for_task_creation"] is True

    with session_factory() as db:
        tasks = db.scalars(select(Task)).all()
        llm_calls = db.scalars(select(LLMCall)).all()

        assert len(tasks) == 1
        assert len(llm_calls) == 1

        assert llm_calls[0].task_id == tasks[0].id
        assert llm_calls[0].model == "test-model"
        assert llm_calls[0].latency_ms == 850
        assert llm_calls[0].tokens_in == 100
        assert llm_calls[0].tokens_out == 50
        assert llm_calls[0].valid_json is True

def test_assistant_task_creation_returns_503_on_runtime_error(
    api_context,
    monkeypatch,
):
    client, session_factory = api_context

    token = register_and_login(client)

    def raise_runtime_error(db, request):
        raise RuntimeError("Groq service unavailable")

    monkeypatch.setattr(
        "fixora.api.routes.assistant.extract_task_details_with_metadata",
        raise_runtime_error,
    )

    response = client.post(
        "/assistant/tasks",
        headers={"Authorization": f"Bearer {token}"},
        json=task_request(),
    )

    assert response.status_code == 503
    assert response.json()["detail"] == (
       "Assistant service is currently unavailable."
    )

    with session_factory() as db:
        assert db.scalars(select(Task)).all() == []
        assert db.scalars(select(LLMCall)).all() == []


def test_incomplete_extraction_does_not_create_task(
    api_context,
    monkeypatch,
):
    client, session_factory = api_context

    token = register_and_login(client)
    create_category(session_factory)

    result = create_incomplete_extraction()

    monkeypatch.setattr(
        "fixora.api.routes.assistant.extract_task_details_with_metadata",
        lambda db, request: result,
    )

    response = client.post(
        "/assistant/tasks",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "message": "I need an electrician.",
            "language": "en",
            "pickup_lat": 18.9322,
            "pickup_lng": 72.8264,
        },
    )

    assert response.status_code == 200
    assert response.json()["task"] is None
    assert response.json()["extraction"]["ready_for_task_creation"] is False
    assert response.json()["extraction"]["clarification_question"]

    with session_factory() as db:
        assert db.scalars(select(Task)).all() == []
        assert db.scalars(select(LLMCall)).all() == []


def test_assistant_task_creation_requires_authentication(api_context):
    client, _ = api_context

    response = client.post(
        "/assistant/tasks",
        json=task_request(),
    )

    assert response.status_code == 401


def test_non_task_intent_does_not_create_task(
    api_context,
    monkeypatch,
):
    client, session_factory = api_context

    token = register_and_login(client)

    extraction = AssistantExtractResponse(
        language=PreferredLanguage.ENGLISH,
        intent=AssistantIntent.ASK_SERVICES,
        extracted_details=ExtractedTaskDetails(),
        ready_for_task_creation=False,
    )

    result = AssistantExtractionResult(
        response=extraction,
        model="test-model",
        latency_ms=300,
        tokens_in=40,
        tokens_out=20,
        valid_json=True,
    )

    monkeypatch.setattr(
        "fixora.api.routes.assistant.extract_task_details_with_metadata",
        lambda db, request: result,
    )

    response = client.post(
        "/assistant/tasks",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "message": "What services do you offer?",
            "language": "en",
            "pickup_lat": 18.9322,
            "pickup_lng": 72.8264,
        },
    )

    assert response.status_code == 200

    data = response.json()
    assert data["task"] is None
    assert data["extraction"]["intent"] == "ask_services"
    assert data["extraction"]["ready_for_task_creation"] is False

    with session_factory() as db:
        assert db.scalars(select(Task)).all() == []
        assert db.scalars(select(LLMCall)).all() == []


def test_successful_task_creation_completes_conversation(
    api_context,
    monkeypatch,
):
    client, session_factory = api_context

    token = register_and_login(client)
    category_id = create_category(session_factory)
    conversation_id = create_conversation(session_factory)

    result = create_successful_extraction(category_id)

    monkeypatch.setattr(
        "fixora.api.routes.assistant.extract_task_details_with_metadata",
        lambda db, request, **kwargs: result,
    )

    response = client.post(
        "/assistant/tasks",
        headers={"Authorization": f"Bearer {token}"},
        json=task_request(conversation_id),
    )

    assert response.status_code == 200
    assert response.json()["task"] is not None

    with session_factory() as db:
        conversation = db.get(
            AssistantConversation,
            conversation_id,
        )

        assert conversation is not None
        assert conversation.status == "completed"

        assert any(
            message["role"] == "user"
            for message in conversation.messages
        )

        assert any(
            message["role"] == "assistant"
            for message in conversation.messages
        )

        assert len(db.scalars(select(Task)).all()) == 1


def test_incomplete_task_keeps_conversation_active(
    api_context,
    monkeypatch,
):
    client, session_factory = api_context

    token = register_and_login(client)
    create_category(session_factory)
    conversation_id = create_conversation(session_factory)

    result = create_incomplete_extraction()

    monkeypatch.setattr(
        "fixora.api.routes.assistant.extract_task_details_with_metadata",
        lambda db, request, **kwargs: result,
    )

    response = client.post(
        "/assistant/tasks",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "message": "I need an electrician.",
            "language": "en",
            "conversation_id": str(conversation_id),
            "pickup_lat": 18.9322,
            "pickup_lng": 72.8264,
        },
    )

    assert response.status_code == 200
    assert response.json()["task"] is None
    assert response.json()["extraction"]["ready_for_task_creation"] is False

    with session_factory() as db:
        conversation = db.get(
            AssistantConversation,
            conversation_id,
        )

        assert conversation is not None
        assert conversation.status == "active"
        assert len(db.scalars(select(Task)).all()) == 0


def test_completed_conversation_cannot_be_reused(
    api_context,
    monkeypatch,
):
    client, session_factory = api_context

    token = register_and_login(client)
    category_id = create_category(session_factory)
    conversation_id = create_conversation(session_factory)

    result = create_successful_extraction(category_id)

    monkeypatch.setattr(
        "fixora.api.routes.assistant.extract_task_details_with_metadata",
        lambda db, request, **kwargs: result,
    )

    headers = {"Authorization": f"Bearer {token}"}

    first_response = client.post(
        "/assistant/tasks",
        headers=headers,
        json=task_request(conversation_id),
    )

    assert first_response.status_code == 200
    assert first_response.json()["task"] is not None

    second_response = client.post(
        "/assistant/tasks",
        headers=headers,
        json=task_request(conversation_id),
    )

    assert second_response.status_code == 404

    with session_factory() as db:
        assert len(db.scalars(select(Task)).all()) == 1

        conversation = db.get(
            AssistantConversation,
            conversation_id,
        )

        assert conversation.status == "completed"


def test_conversation_language_cannot_be_changed(
    api_context,
):
    client, session_factory = api_context

    token = register_and_login(client)
    conversation_id = create_conversation(session_factory)

    response = client.post(
        "/assistant/tasks",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "message": "I need an electrician.",
            "language": "hi",
            "conversation_id": str(conversation_id),
            "pickup_lat": 18.9322,
            "pickup_lng": 72.8264,
        },
    )

    assert response.status_code == 400
    assert response.json()["detail"] == (
        "Conversation language cannot be changed."
    )

    with session_factory() as db:
        conversation = db.get(
            AssistantConversation,
            conversation_id,
        )

        assert conversation is not None
        assert conversation.language == "en"
        assert conversation.status == "active"
        assert conversation.messages == []
        assert db.scalars(select(Task)).all() == []


def test_customer_cannot_access_another_customers_conversation(
    api_context,
):
    client, session_factory = api_context

    register_and_login(client)
    conversation_id = create_conversation(session_factory)

    registration = client.post(
        "/auth/register",
        json={
            "name": "Another Customer",
            "email": "another.customer@example.com",
            "password": "Test@12345",
            "role": "customer",
        },
    )
    assert registration.status_code in (200, 201)

    login = client.post(
        "/auth/login",
        json={
            "email": "another.customer@example.com",
            "password": "Test@12345",
        },
    )
    assert login.status_code == 200

    another_token = login.json()["access_token"]

    response = client.post(
        "/assistant/tasks",
        headers={"Authorization": f"Bearer {another_token}"},
        json=task_request(conversation_id),
    )

    assert response.status_code == 404
    assert response.json()["detail"] == (
        "Conversation not found or no longer active."
    )

    with session_factory() as db:
        conversation = db.get(
            AssistantConversation,
            conversation_id,
        )

        assert conversation is not None
        assert conversation.status == "active"
        assert conversation.messages == []
        assert db.scalars(select(Task)).all() == []


def test_assistant_extract_creates_conversation(
    api_context,
    monkeypatch,
):
    client, session_factory = api_context

    token = register_and_login(client)
    
    result = create_incomplete_extraction()

    monkeypatch.setattr(
        "fixora.api.routes.assistant.extract_task_details_with_metadata",
        lambda db, request, **kwargs: result,
    )

    response = client.post(
        "/assistant/extract",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "message": "I need an electrician.",
            "language": "en",
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["conversation_id"] is not None
    assert data["intent"] == "create_task"
    assert data["ready_for_task_creation"] is False
    assert data["clarification_question"]

    with session_factory() as db:
        conversation = db.get(
             AssistantConversation,
             UUID(data["conversation_id"]),
    )

        assert conversation is not None
        assert conversation.status == "active"
        assert conversation.language == "en"

        assert len(conversation.messages) == 2
        assert conversation.messages[0]["role"] == "user"
        assert conversation.messages[0]["content"] == (
            "I need an electrician."
        )
        assert conversation.messages[1]["role"] == "assistant"

        assert conversation.extracted_details["category_name"] == (
            "Electrician"
        )

        assert db.scalars(select(Task)).all() == []

def test_assistant_extract_returns_503_on_runtime_error(
    api_context,
    monkeypatch,
):
    client, session_factory = api_context

    token = register_and_login(client)

    def mock_extraction(db, request, **kwargs):
        raise RuntimeError("Groq service unavailable")

    monkeypatch.setattr(
        "fixora.api.routes.assistant.extract_task_details_with_metadata",
        mock_extraction,
    )

    response = client.post(
        "/assistant/extract",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "message": "I need an electrician.",
            "language": "en",
        },
    )

    assert response.status_code == 503
    assert response.json()["detail"] == (
        "Assistant service is currently unavailable."
    )

    with session_factory() as db:
        assert db.scalars(
            select(AssistantConversation)
        ).all() == []


def test_assistant_extract_reuses_conversation_context(
    api_context,
    monkeypatch,
):
    client, session_factory = api_context

    token = register_and_login(client)
    conversation_id = create_conversation(session_factory)

    result = create_incomplete_extraction()
    captured = {}

    def mock_extraction(
        db,
        request,
        conversation_history,
        existing_details,
    ):
        captured["history"] = conversation_history
        captured["details"] = existing_details
        return result

    monkeypatch.setattr(
        "fixora.api.routes.assistant.extract_task_details_with_metadata",
        mock_extraction,
    )

    headers = {"Authorization": f"Bearer {token}"}

    first_message = "I need an electrician."

    with session_factory() as db:
        conversation = db.get(
            AssistantConversation,
            conversation_id,
        )
        conversation.messages = [
            {"role": "user", "content": first_message},
            {
                "role": "assistant",
                "content": "Which area?",
            },
        ]
        conversation.extracted_details = {
            "category_name": "Electrician",
        }
        db.commit()

    response = client.post(
        "/assistant/extract",
        headers=headers,
        json={
            "message": "In Churchgate.",
            "language": "en",
            "conversation_id": str(conversation_id),
        },
    )

    assert response.status_code == 200
    assert response.json()["conversation_id"] == str(conversation_id)

    assert len(captured["history"]) == 2
    assert captured["history"][0]["content"] == first_message
    assert captured["details"]["category_name"] == "Electrician"

    with session_factory() as db:
        conversation = db.get(
            AssistantConversation,
            conversation_id,
        )

        assert conversation.status == "active"
        assert len(conversation.messages) == 4
        assert conversation.messages[2]["content"] == "In Churchgate."
        assert conversation.messages[3]["role"] == "assistant"


def test_assistant_extract_requires_authentication(api_context):
    client, _ = api_context

    response = client.post(
        "/assistant/extract",
        json={
            "message": "I need an electrician.",
            "language": "en",
        },
    )

    assert response.status_code == 401