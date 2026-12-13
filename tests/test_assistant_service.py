import json
from types import SimpleNamespace

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from fixora.api.assistant_schemas import (
    AssistantExtractRequest,
    ExtractedTaskDetails,
)
from fixora.database.base import Base
from fixora.database.users import User
from fixora.database.tasks import Task
from fixora.database.enums import AssistantIntent
from fixora.database.service_categories import ServiceCategory
from fixora.services import assistant_service


@pytest.fixture
def db_session():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)

    with Session(engine, expire_on_commit=False) as db:
        yield db

    Base.metadata.drop_all(engine)
    engine.dispose()


@pytest.fixture
def active_category(db_session):
    category = ServiceCategory(
        name="Electrician",
        default_duration_min=60,
        active=True,
    )
    db_session.add(category)
    db_session.commit()
    return category


def mock_completion(content):
    return SimpleNamespace(
        choices=[
            SimpleNamespace(
                message=SimpleNamespace(content=content)
            )
        ]
    )


def mock_groq(monkeypatch, content):
    client = SimpleNamespace(
        chat=SimpleNamespace(
            completions=SimpleNamespace(
                create=lambda **kwargs: mock_completion(content)
            )
        )
    )

    monkeypatch.setattr(
        assistant_service,
        "get_groq_client",
        lambda: client,
    )
    monkeypatch.setattr(
        assistant_service,
        "get_groq_model",
        lambda: "test-model",
    )


def valid_payload():
    return {
        "intent": "create_task",
        "category_name": "Electrician",
        "pickup_locality": "Churchgate",
        "dropoff_locality": None,
        "requested_date": "2026-11-16",
        "window_start_time": "10:00",
        "window_end_time": "12:00",
        "duration_min": 60,
        "special_requirements": {},
    }


def test_extract_task_details_success(
    db_session, active_category, monkeypatch
):
    mock_groq(monkeypatch, json.dumps(valid_payload()))

    request = AssistantExtractRequest(
        message=(
            "I need an electrician in Churchgate on "
            "16 November from 10 AM to 12 PM"
        ),
        language="en",
    )

    response = assistant_service.extract_task_details(db_session, request)

    assert response.intent == AssistantIntent.CREATE_TASK
    assert response.category_id == active_category.id
    assert response.extracted_details.category_name == "Electrician"
    assert response.extracted_details.pickup_locality == "Churchgate"
    assert response.missing_fields == []
    assert response.ready_for_task_creation is True
    assert response.used_fallback is False


def test_extract_task_details_identifies_missing_fields(
    db_session, active_category, monkeypatch
):
    payload = {
        "intent": "create_task",
        "category_name": "Electrician",
        "pickup_locality": None,
        "dropoff_locality": None,
        "requested_date": None,
        "window_start_time": None,
        "window_end_time": None,
        "duration_min": None,
        "special_requirements": {},
    }
    mock_groq(monkeypatch, json.dumps(payload))

    request = AssistantExtractRequest(
        message="I need an electrician",
        language="en",
    )

    response = assistant_service.extract_task_details(db_session, request)

    assert response.intent == AssistantIntent.CREATE_TASK
    assert response.category_id == active_category.id
    assert "pickup_locality" in response.missing_fields
    assert "requested_date" in response.missing_fields
    assert response.ready_for_task_creation is False
    assert response.clarification_question is not None


def test_extract_task_details_uses_fallback_after_invalid_json(
    db_session, monkeypatch
):
    mock_groq(monkeypatch, "invalid json")

    request = AssistantExtractRequest(
        message="I need an electrician tomorrow",
        language="en",
    )

    response = assistant_service.extract_task_details(db_session, request)

    assert response.intent == AssistantIntent.UNKNOWN
    assert response.used_fallback is True
    assert response.ready_for_task_creation is False
    assert len(response.missing_fields) == 5

def test_extract_task_details_retries_after_invalid_json(
    db_session, active_category, monkeypatch
):
    responses = iter(
        [
            "invalid json",
            json.dumps(valid_payload()),
        ]
    )
    attempts = {"count": 0}

    def mock_create(**kwargs):
        attempts["count"] += 1
        return mock_completion(next(responses))

    client = SimpleNamespace(
        chat=SimpleNamespace(
            completions=SimpleNamespace(create=mock_create)
        )
    )

    monkeypatch.setattr(
        assistant_service,
        "get_groq_client",
        lambda: client,
    )
    monkeypatch.setattr(
        assistant_service,
        "get_groq_model",
        lambda: "test-model",
    )

    request = AssistantExtractRequest(
        message="I need an electrician in Churchgate tomorrow.",
        language="en",
    )

    response = assistant_service.extract_task_details(
        db_session,
        request,
    )

    assert attempts["count"] == 2
    assert response.intent == AssistantIntent.CREATE_TASK
    assert response.category_id == active_category.id
    assert response.used_fallback is False
    assert response.ready_for_task_creation is True


def test_extract_task_details_supports_hindi(
    db_session, active_category, monkeypatch
):
    mock_groq(monkeypatch, json.dumps(valid_payload()))

    request = AssistantExtractRequest(
        message="मुझे चर्चगेट में इलेक्ट्रीशियन चाहिए",
        language="hi",
    )

    response = assistant_service.extract_task_details(db_session, request)

    assert response.language.value == "hi"
    assert response.intent == AssistantIntent.CREATE_TASK
    assert response.category_id == active_category.id
    assert response.extracted_details.category_name == "Electrician"
    assert response.ready_for_task_creation is True
    assert response.clarification_question is None


def test_unknown_category_requires_clarification(
    db_session, monkeypatch
):
    payload = valid_payload()
    payload["category_name"] = "Unknown Service"
    mock_groq(monkeypatch, json.dumps(payload))

    request = AssistantExtractRequest(
        message="I need an unknown service in Churchgate",
        language="en",
    )

    response = assistant_service.extract_task_details(db_session, request)

    assert response.intent == AssistantIntent.CREATE_TASK
    assert response.category_id is None
    assert "category_name" in response.missing_fields
    assert response.ready_for_task_creation is False


def test_inactive_category_is_not_resolved(db_session, monkeypatch):
    category = ServiceCategory(
        name="Electrician",
        default_duration_min=60,
        active=False,
    )
    db_session.add(category)
    db_session.commit()

    mock_groq(monkeypatch, json.dumps(valid_payload()))

    request = AssistantExtractRequest(
        message="I need an electrician in Churchgate",
        language="en",
    )

    response = assistant_service.extract_task_details(db_session, request)

    assert response.intent == AssistantIntent.CREATE_TASK
    assert response.category_id is None
    assert "category_name" in response.missing_fields
    assert response.ready_for_task_creation is False


@pytest.mark.parametrize(
    "intent",
    [
        AssistantIntent.ASK_SERVICES,
        AssistantIntent.ASK_HOW_IT_WORKS,
        AssistantIntent.CANCEL_OR_MODIFY_BOOKING,
        AssistantIntent.GENERAL_CONVERSATION,
    ],
)
def test_non_task_intents_do_not_extract_task_details(
    db_session, monkeypatch, intent
):
    payload = valid_payload()
    payload["intent"] = intent.value

    mock_groq(monkeypatch, json.dumps(payload))

    request = AssistantExtractRequest(
        message="What services do you offer?",
        language="en",
    )

    response = assistant_service.extract_task_details(db_session, request)

    assert response.intent == intent
    assert response.category_id is None
    assert response.extracted_details.category_name is None
    assert response.missing_fields == []
    assert response.clarification_question is None
    assert response.ready_for_task_creation is False


def test_unknown_intent_does_not_create_task(
    db_session, monkeypatch
):
    payload = valid_payload()
    payload["intent"] = "unknown"

    mock_groq(monkeypatch, json.dumps(payload))

    request = AssistantExtractRequest(
        message="Something unclear",
        language="en",
    )

    response = assistant_service.extract_task_details(db_session, request)

    assert response.intent == AssistantIntent.UNKNOWN
    assert response.category_id is None
    assert response.ready_for_task_creation is False


def test_invalid_intent_uses_fallback(
    db_session, monkeypatch
):
    payload = valid_payload()
    payload["intent"] = "invalid_intent"

    mock_groq(monkeypatch, json.dumps(payload))

    request = AssistantExtractRequest(
        message="I need an electrician",
        language="en",
    )

    response = assistant_service.extract_task_details(db_session, request)

    assert response.intent == AssistantIntent.UNKNOWN
    assert response.used_fallback is True
    assert response.ready_for_task_creation is False


@pytest.mark.parametrize(
    "message",
    [
        "Mujhe kal electrician chahiye.",
        "Mujhe AC repair karwana hai tomorrow.",
        "Parso plumber bhejna.",
        "Churchgate mein subah 10 baje electrician bhejna.",
    ],
)
def test_prompt_supports_hinglish_messages(message):
    request = AssistantExtractRequest(message=message)

    prompt = assistant_service._build_prompt(
        request,
        ["Electrician", "Plumber"],
    )

    assert message in prompt
    assert "Hinglish" in prompt
    assert "Roman Hindi" in prompt


def test_prompt_includes_relative_date_instructions():
    request = AssistantExtractRequest(
        message="Mujhe kal electrician chahiye."
    )

    prompt = assistant_service._build_prompt(
        request,
        ["Electrician"],
    )

    assert "YYYY-MM-DD" in prompt
    assert "tomorrow" in prompt
    assert "parso" in prompt
    assert "next Monday" in prompt


def test_prompt_includes_time_ambiguity_instructions():
    request = AssistantExtractRequest(
        message="Shaam ko 7 baje electrician bhejna."
    )

    prompt = assistant_service._build_prompt(
        request,
        ["Electrician"],
    )

    assert "24-hour HH:MM format" in prompt
    assert "return null rather than guessing" in prompt
    assert "subah" in prompt
    assert "shaam" in prompt


@pytest.mark.parametrize(
    "message, expected",
    [
        ("7 baje se 9 baje tak", True),
        ("subah 7 baje se raat 9 baje tak", False),
        ("10 AM to 12 PM", False),
        ("shaam 5 baje se 7 baje tak", True),
    ],
)
def test_detects_ambiguous_time_expression(message, expected):
    assert (
        assistant_service._has_ambiguous_time_expression(message)
        is expected
    )


def test_ambiguous_time_expression_requires_clarification(
    db_session, active_category, monkeypatch
):
    payload = valid_payload()
    payload["window_start_time"] = "07:00"
    payload["window_end_time"] = "09:00"

    mock_groq(monkeypatch, json.dumps(payload))

    request = AssistantExtractRequest(
        message=(
            "Mujhe Churchgate mein electrician chahiye "
            "kal, 7 baje se 9 baje tak."
        ),
        language="en",
    )

    response = assistant_service.extract_task_details(db_session, request)

    assert response.extracted_details.window_start_time == "07:00"
    assert response.extracted_details.window_end_time == "09:00"
    assert "window_start_time" in response.missing_fields
    assert "window_end_time" in response.missing_fields
    assert response.ready_for_task_creation is False
    assert response.clarification_question is not None


def test_ambiguous_followup_preserves_previous_time_window(
    db_session, active_category, monkeypatch
):
    payload = valid_payload()
    mock_groq(monkeypatch, json.dumps(payload))

    previous_details = valid_payload()

    request = AssistantExtractRequest(
        message="7 baje",
        language="en",
    )

    response = assistant_service.extract_task_details(
        db_session,
        request,
        existing_details=previous_details,
    )

    assert response.extracted_details.window_start_time == "10:00"
    assert response.extracted_details.window_end_time == "12:00"
    assert "window_start_time" in response.missing_fields
    assert "window_end_time" in response.missing_fields
    assert response.ready_for_task_creation is False
    assert response.clarification_question is not None


def test_merge_extracted_details_preserves_omitted_fields():
    previous = valid_payload()
    new_payload = {
        "category_name": "Electrician",
        "pickup_locality": None,
        "dropoff_locality": None,
        "requested_date": None,
        "window_start_time": None,
        "window_end_time": None,
        "duration_min": None,
        "special_requirements": {},
    }

    merged = assistant_service._merge_extracted_details(
        ExtractedTaskDetails.model_validate(new_payload),
        previous,
    )

    assert merged.pickup_locality == "Churchgate"
    assert merged.requested_date == "2026-11-16"
    assert merged.window_start_time == "10:00"
    assert merged.window_end_time == "12:00"
    assert merged.duration_min == 60


def test_merge_extracted_details_updates_new_values():
    previous = valid_payload()
    new_payload = {
        **previous,
        "requested_date": "2026-11-17",
        "window_start_time": "14:00",
        "window_end_time": "16:00",
    }

    merged = assistant_service._merge_extracted_details(
        ExtractedTaskDetails.model_validate(new_payload),
        previous,
    )

    assert merged.requested_date == "2026-11-17"
    assert merged.window_start_time == "14:00"
    assert merged.window_end_time == "16:00"


def test_merge_extracted_details_combines_special_requirements():
    previous = {
        **valid_payload(),
        "special_requirements": {"floor": "second"},
    }
    new_payload = {
        **valid_payload(),
        "special_requirements": {"has_lift": True},
    }

    merged = assistant_service._merge_extracted_details(
        ExtractedTaskDetails.model_validate(new_payload),
        previous,
    )

    assert merged.special_requirements == {
        "floor": "second",
        "has_lift": True,
    }
