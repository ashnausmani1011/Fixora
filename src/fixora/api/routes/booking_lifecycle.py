from datetime import datetime, timezone

from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from sqlalchemy.orm.attributes import flag_modified

from fixora.auth.dependencies import require_roles
from fixora.database.enums import UserRole
from fixora.database.session import get_db
from fixora.database.tasks import Task
from fixora.database.users import User
from fixora.services.booking_lifecycle_service import advance_booking_status
from fixora.services.firebase_notification_service import send_user_notification
from fixora.realtime import emit_booking_update

router = APIRouter(prefix="/bookings", tags=["Booking Lifecycle"])


class LifecycleRequest(BaseModel):
    status: Literal["on_the_way", "arrived", "in_progress", "completed"]
    start_code: str | None = Field(default=None, pattern=r"^\d{4}$")
    handoff_code: str | None = Field(default=None, pattern=r"^\d{8}$")
    actual_cost: float | None = Field(default=None, ge=0, le=1000000)


@router.post("/{booking_id}/lifecycle")
async def update_lifecycle(
    booking_id: UUID,
    request: LifecycleRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.PROVIDER)),
):
    try:
        booking = advance_booking_status(
            db,
            booking_id,
            current_user.id,
            request.status,
            request.handoff_code,
            request.start_code,
            request.actual_cost,
        )
    except LookupError as exc:
        raise HTTPException(404, str(exc)) from exc
    except PermissionError as exc:
        raise HTTPException(403, str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(409, str(exc)) from exc

    task = db.get(Task, booking.task_id)
    if task is not None and request.status == "completed":
        # FIXORA_FINAL_AMOUNT_PERSIST_VERIFY
        if request.actual_cost is None:
            raise HTTPException(409, "Final amount is required to complete this booking.")

        requirements = dict(task.special_requirements or {})
        cost_tracking = dict(requirements.get("cost_tracking") or {})
        cost_tracking["currency"] = cost_tracking.get("currency") or "INR"
        cost_tracking["actual_total"] = round(float(request.actual_cost), 2)
        cost_tracking["status"] = "final_amount_recorded"
        cost_tracking["recorded_at"] = datetime.now(timezone.utc).isoformat()
        requirements["cost_tracking"] = cost_tracking
        task.special_requirements = requirements
        flag_modified(task, "special_requirements")

        try:
            db.commit()
            db.refresh(task)
        except Exception:
            db.rollback()
            raise HTTPException(500, "Final amount could not be saved. Please retry.")

        saved_cost = (task.special_requirements or {}).get("cost_tracking") or {}
        if float(saved_cost.get("actual_total") or -1) != round(float(request.actual_cost), 2):
            raise HTTPException(500, "Final amount verification failed. Booking amount was not confirmed.")

    if task is not None:
        title, body = {
            "on_the_way": ("Provider is on the way", "Your service provider is on the way."),
            "arrived": ("Provider has arrived", "Your service provider has arrived."),
            "in_progress": ("Work has started", "Your provider verified the start code and began the work."),
            "completed": ("Service completed", "Your Fixora booking has been completed."),
        }[request.status]
        send_user_notification(db, task.customer_id, title, body)
    await emit_booking_update(
        "booking:status",
        {"booking_id": str(booking.id), "status": booking.status},
        customer_id=task.customer_id if task is not None else None,
        provider_id=current_user.id,
    )
    return {"booking_id": str(booking.id), "status": booking.status}
