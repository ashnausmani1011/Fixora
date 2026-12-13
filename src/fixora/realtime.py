from uuid import UUID

import os
import socketio

from fixora.auth.tokens import decode_access_token
from fixora.database.session import SessionLocal
from fixora.database.users import User

_configured_origins = os.getenv("FIXORA_SOCKET_ALLOWED_ORIGINS", "").strip()
_demo_mode = os.getenv("FIXORA_LOCAL_DEMO", "").strip().lower() in {"1", "true", "yes"}
_allowed_origins = (
    "*" if _demo_mode and not _configured_origins
    else [item.strip() for item in _configured_origins.split(",") if item.strip()]
    if _configured_origins
    else [
        "http://localhost:5173",
        "http://localhost:5174",
        "http://127.0.0.1:5173",
        "http://127.0.0.1:5174",
    ]
)

sio = socketio.AsyncServer(
    async_mode="asgi",
    cors_allowed_origins=_allowed_origins,
)


@sio.event
async def connect(sid, environ, auth):
    token = (auth or {}).get("token")
    if not isinstance(token, str):
        return False

    payload = decode_access_token(token)
    if not payload or not payload.get("sub"):
        return False

    try:
        user_id = UUID(payload["sub"])
    except (ValueError, TypeError):
        return False

    db = SessionLocal()
    try:
        user = db.get(User, user_id)
        if user is None:
            return False

        role = user.role.value
        await sio.enter_room(sid, f"user:{user.id}")
        await sio.enter_room(sid, f"role:{role}")
        await sio.save_session(
            sid,
            {"user_id": str(user.id), "role": role},
        )
        return True
    finally:
        db.close()


@sio.event
async def disconnect(sid, reason=None):
    return None


async def emit_booking_update(
    event: str,
    payload: dict,
    customer_id: UUID | str | None = None,
    provider_id: UUID | str | None = None,
) -> None:
    """Notify the customer, assigned provider and all admins."""
    recipients = {"role:admin"}

    if customer_id:
        recipients.add(f"user:{customer_id}")

    if provider_id:
        recipients.add(f"user:{provider_id}")

    for room in recipients:
        await sio.emit(event, payload, room=room)


# ---- Authenticated one-to-one audio-call signalling (WebRTC) ----
async def _call_context(sid: str, booking_id: str, target_user_id: str):
    """Validate that the connected user and target are the two parties on a live booking."""
    from uuid import UUID
    from fixora.database.bookings import Booking
    from fixora.database.tasks import Task

    session = await sio.get_session(sid)
    caller_id = UUID(session["user_id"])
    try:
        booking_uuid = UUID(booking_id)
        target_uuid = UUID(target_user_id)
    except (ValueError, TypeError, KeyError):
        return None

    db = SessionLocal()
    try:
        booking = db.get(Booking, booking_uuid)
        if booking is None or booking.status not in {
            "accepted", "on_the_way", "arrived", "in_progress"
        }:
            return None
        task = db.get(Task, booking.task_id)
        if task is None:
            return None
        parties = {booking.provider_id, task.customer_id}
        if caller_id not in parties or target_uuid not in parties or caller_id == target_uuid:
            return None
        return {
            "caller_id": str(caller_id),
            "target_id": str(target_uuid),
            "booking_id": str(booking_uuid),
        }
    finally:
        db.close()


@sio.on("call:invite")
async def call_invite(sid, data):
    data = data or {}
    context = await _call_context(sid, data.get("booking_id"), data.get("to_user_id"))
    if not context:
        return
    session = await sio.get_session(sid)
    db = SessionLocal()
    try:
        user = db.get(User, context["caller_id"])
        caller_name = user.name if user else "Fixora user"
    finally:
        db.close()
    await sio.emit("call:incoming", {
        "booking_id": context["booking_id"],
        "from_user_id": context["caller_id"],
        "from_name": caller_name,
    }, room=f'user:{context["target_id"]}')


@sio.on("call:accept")
async def call_accept(sid, data):
    data = data or {}
    context = await _call_context(sid, data.get("booking_id"), data.get("to_user_id"))
    if context:
        await sio.emit("call:accepted", {
            "booking_id": context["booking_id"],
            "from_user_id": context["caller_id"],
        }, room=f'user:{context["target_id"]}')


@sio.on("call:reject")
async def call_reject(sid, data):
    data = data or {}
    context = await _call_context(sid, data.get("booking_id"), data.get("to_user_id"))
    if context:
        await sio.emit("call:rejected", {
            "booking_id": context["booking_id"],
            "from_user_id": context["caller_id"],
        }, room=f'user:{context["target_id"]}')


@sio.on("call:offer")
async def call_offer(sid, data):
    data = data or {}
    context = await _call_context(sid, data.get("booking_id"), data.get("to_user_id"))
    if context and data.get("description"):
        await sio.emit("call:offer", {
            "booking_id": context["booking_id"],
            "from_user_id": context["caller_id"],
            "description": data["description"],
        }, room=f'user:{context["target_id"]}')


@sio.on("call:answer")
async def call_answer(sid, data):
    data = data or {}
    context = await _call_context(sid, data.get("booking_id"), data.get("to_user_id"))
    if context and data.get("description"):
        await sio.emit("call:answer", {
            "booking_id": context["booking_id"],
            "from_user_id": context["caller_id"],
            "description": data["description"],
        }, room=f'user:{context["target_id"]}')


@sio.on("call:ice")
async def call_ice(sid, data):
    data = data or {}
    context = await _call_context(sid, data.get("booking_id"), data.get("to_user_id"))
    if context and data.get("candidate"):
        await sio.emit("call:ice", {
            "booking_id": context["booking_id"],
            "from_user_id": context["caller_id"],
            "candidate": data["candidate"],
        }, room=f'user:{context["target_id"]}')


@sio.on("call:end")
async def call_end(sid, data):
    data = data or {}
    context = await _call_context(sid, data.get("booking_id"), data.get("to_user_id"))
    if context:
        await sio.emit("call:ended", {
            "booking_id": context["booking_id"],
            "from_user_id": context["caller_id"],
        }, room=f'user:{context["target_id"]}')
