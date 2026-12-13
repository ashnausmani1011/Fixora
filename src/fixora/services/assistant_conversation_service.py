
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from fixora.database.assistant_conversations import AssistantConversation


def create_conversation(
    db: Session,
    customer_id: UUID,
    language: str,
) -> AssistantConversation:
    """Create a new assistant conversation."""

    conversation = AssistantConversation(
        customer_id=customer_id,
        language=language,
        messages=[],
        extracted_details={},
        status="active",
    )

    db.add(conversation)
    db.flush()
    db.refresh(conversation)

    return conversation


def get_conversation(
    db: Session,
    conversation_id: UUID,
    customer_id: UUID,
) -> AssistantConversation | None:
    """Retrieve a conversation belonging to the specified customer."""

    return db.scalar(
        select(AssistantConversation).where(
            AssistantConversation.id == conversation_id,
            AssistantConversation.customer_id == customer_id,
            AssistantConversation.status == "active",
        )
    )


def append_conversation_message(
    db: Session,
    conversation: AssistantConversation,
    role: str,
    content: str,
) -> None:
    """Append a message to conversation history."""

    if role not in {"user", "assistant"}:
        raise ValueError("Invalid conversation message role.")

    messages = list(conversation.messages or [])
    messages.append({
        "role": role,
        "content": content,
    })

    conversation.messages = messages
    db.flush()


def update_conversation_details(
    db: Session,
    conversation: AssistantConversation,
    extracted_details: dict,
) -> None:
    """Replace the accumulated extracted task details."""

    conversation.extracted_details = dict(extracted_details)
    db.flush()


def complete_conversation(
    db: Session,
    conversation: AssistantConversation,
) -> None:
    """Mark a conversation as completed."""

    conversation.status = "completed"
    db.flush()
