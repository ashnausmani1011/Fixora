
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from fixora.database.base import Base
from fixora.database.enums import PreferredLanguage, UserRole
from fixora.database.users import User
from fixora.services.assistant_conversation_service import (
    append_conversation_message,
    complete_conversation,
    create_conversation,
    get_conversation,
    update_conversation_details,
)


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
def customer(db_session):
    user = User(
        name="Test Customer",
        email="conversation@example.com",
        password_hash="test-hash",
        role=UserRole.CUSTOMER,
        preferred_language=PreferredLanguage.ENGLISH,
    )
    db_session.add(user)
    db_session.commit()
    return user


@pytest.fixture
def another_customer(db_session):
    user = User(
        name="Another Customer",
        email="another@example.com",
        password_hash="test-hash",
        role=UserRole.CUSTOMER,
        preferred_language=PreferredLanguage.ENGLISH,
    )
    db_session.add(user)
    db_session.commit()
    return user


def test_creates_conversation(db_session, customer):
    conversation = create_conversation(
        db_session, customer.id, "en"
    )

    assert conversation.id is not None
    assert conversation.customer_id == customer.id
    assert conversation.language == "en"
    assert conversation.messages == []
    assert conversation.extracted_details == {}
    assert conversation.status == "active"


def test_retrieves_customer_conversation(db_session, customer):
    conversation = create_conversation(
        db_session, customer.id, "en"
    )

    result = get_conversation(
        db_session, conversation.id, customer.id
    )

    assert result is not None
    assert result.id == conversation.id


def test_prevents_access_to_another_customers_conversation(
    db_session, customer, another_customer
):
    conversation = create_conversation(
        db_session, customer.id, "en"
    )

    result = get_conversation(
        db_session, conversation.id, another_customer.id
    )

    assert result is None


def test_appends_user_and_assistant_messages(db_session, customer):
    conversation = create_conversation(
        db_session, customer.id, "en"
    )

    append_conversation_message(
        db_session, conversation, "user", "I need an electrician."
    )
    append_conversation_message(
        db_session, conversation, "assistant", "Which locality?"
    )

    assert len(conversation.messages) == 2
    assert conversation.messages[0]["role"] == "user"
    assert conversation.messages[1]["role"] == "assistant"


def test_rejects_invalid_message_role(db_session, customer):
    conversation = create_conversation(
        db_session, customer.id, "en"
    )

    with pytest.raises(ValueError, match="Invalid"):
        append_conversation_message(
            db_session, conversation, "system", "Invalid message"
        )


def test_updates_extracted_details(db_session, customer):
    conversation = create_conversation(
        db_session, customer.id, "en"
    )

    details = {
        "category_name": "Electrician",
        "pickup_locality": "Churchgate",
    }

    update_conversation_details(
        db_session, conversation, details
    )

    assert conversation.extracted_details == details


def test_completes_conversation(db_session, customer):
    conversation = create_conversation(
        db_session, customer.id, "en"
    )

    complete_conversation(db_session, conversation)

    assert conversation.status == "completed"

    result = get_conversation(
        db_session, conversation.id, customer.id
    )

    assert result is None
