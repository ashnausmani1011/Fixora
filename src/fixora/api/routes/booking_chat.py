
from datetime import datetime
from threading import Lock
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import (
    Column, DateTime, MetaData, String, Table, Text, insert, select, func
)
from sqlalchemy.orm import Session

from fixora.auth.dependencies import require_roles
from fixora.database.bookings import Booking
from fixora.database.enums import UserRole
from fixora.database.session import engine, get_db
from fixora.database.tasks import Task
from fixora.database.users import User
from fixora.realtime import sio

router = APIRouter(prefix="/bookings", tags=["Booking Chat"])

metadata = MetaData()
messages = Table(
    "booking_chat_messages",
    metadata,
    Column("id", String(36), primary_key=True),
    Column("booking_id", String(36), nullable=False, index=True),
    Column("sender_user_id", String(36), nullable=False),
    Column("sender_role", String(20), nullable=False),
    Column("message", Text, nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False, server_default=func.now()),
)
_table_lock = Lock()
_table_ready = False

def ensure_table():
    global _table_ready
    if _table_ready:
        return
    with _table_lock:
        if not _table_ready:
            messages.create(bind=engine, checkfirst=True)
            _table_ready = True

def booking_party(db: Session, booking_id: UUID, user: User):
    row = db.execute(
        select(Booking, Task)
        .join(Task, Task.id == Booking.task_id)
        .where(Booking.id == booking_id)
    ).first()
    if row is None:
        raise HTTPException(404, "Booking not found.")
    booking, task = row
    is_customer = task.customer_id == user.id and user.role == UserRole.CUSTOMER
    is_provider = booking.provider_id == user.id and user.role == UserRole.PROVIDER
    if not (is_customer or is_provider):
        raise HTTPException(403, "You are not a participant in this booking.")
    return booking, task

class ChatMessageInput(BaseModel):
    message: str = Field(min_length=1, max_length=800)

def serialize(row):
    return {
        "id": row["id"],
        "booking_id": row["booking_id"],
        "sender_user_id": row["sender_user_id"],
        "sender_role": row["sender_role"],
        "message": row["message"],
        "created_at": row["created_at"].isoformat() if row["created_at"] else None,
    }

@router.get("/{booking_id}/chat")
def get_booking_chat(
    booking_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.CUSTOMER, UserRole.PROVIDER)),
):
    ensure_table()
    booking, task = booking_party(db, booking_id, current_user)
    rows = db.execute(
        select(messages)
        .where(messages.c.booking_id == str(booking.id))
        .order_by(messages.c.created_at.asc())
        .limit(200)
    ).mappings().all()
    return [serialize(row) for row in rows]

@router.post("/{booking_id}/chat")
async def send_booking_chat(
    booking_id: UUID,
    payload: ChatMessageInput,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.CUSTOMER, UserRole.PROVIDER)),
):
    ensure_table()
    booking, task = booking_party(db, booking_id, current_user)

    if booking.status not in {"accepted", "on_the_way", "arrived", "in_progress"}:
        raise HTTPException(409, "Chat is available after the provider accepts the booking.")

    message = payload.message.strip()
    if not message:
        raise HTTPException(422, "Message cannot be empty.")
    if (
        __import__("re").search(r"\b\d{12}\b|(?:\d[ -]?){13,19}", message)
        or __import__("re").search(r"\b(?:otp|one[- ]time code)\s*[:#-]?\s*\d{4,8}\b", message, __import__("re").I)
    ):
        raise HTTPException(422, "Sensitive numbers and OTPs cannot be shared in chat.")

    message_id = str(uuid4())
    db.execute(insert(messages).values(
        id=message_id,
        booking_id=str(booking.id),
        sender_user_id=str(current_user.id),
        sender_role=current_user.role.value,
        message=message,
    ))
    db.commit()

    row = db.execute(
        select(messages).where(messages.c.id == message_id)
    ).mappings().one()
    result = serialize(row)

    # Deliver immediately to both participants' authenticated sockets.
    await sio.emit("chat:message", result, room=f"user:{task.customer_id}")
    await sio.emit("chat:message", result, room=f"user:{booking.provider_id}")
    return result
