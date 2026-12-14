import logging
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from fixora.api.schemas import TaskCreateRequest, TaskResponse
from fixora.auth.dependencies import require_roles
from fixora.database.enums import UserRole
from fixora.database.session import get_db
from fixora.database.tasks import Task
from fixora.database.users import User
from fixora.services.dispatch_service import dispatch_task_offers
from fixora.realtime import emit_booking_update
from fixora.services.task_service import create_task

router = APIRouter(prefix="/tasks", tags=["Tasks"])

logger = logging.getLogger(__name__)

@router.get(
    "/my",
    response_model=list[TaskResponse],
)
def get_my_tasks(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.CUSTOMER)),
):
    """Return all tasks belonging to the logged-in customer."""

    # FIX: version filter hataya - warna purane tasks gayab ho jaate the
    return db.scalars(
        select(Task)
        .where(Task.customer_id == current_user.id)
        .order_by(Task.created_at.desc())
    ).all()

@router.post(
    "",
    response_model=TaskResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_customer_task(
    request: TaskCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.CUSTOMER)),
):
    try:
        # 1. Pehle task pakka save karo
        task = create_task(db, current_user.id, request, commit=True)
        db.refresh(task)

        # 2. Phir dispatch karo - agar provider na mile to bhi task banna chahiye
        # dispatch apne andar commit karta hai
        offers = []
        try:
            offers = dispatch_task_offers(db, task.id)
        except Exception:
            logger.exception("Provider dispatch failed for task_id=%s", task.id)
            db.rollback()
            offers = []

        db.refresh(task)
        if offers:
            for offer in offers:
                await emit_booking_update(
                    "booking:assigned",
                    {
                        "booking_id": str(offer.id),
                        "task_id": str(task.id),
                        "provider_id": str(offer.provider_id),
                        "status": offer.status,
                    },
                    customer_id=current_user.id,
                    provider_id=offer.provider_id,
                )
        else:
            await emit_booking_update(
                "booking:created",
                {"task_id": str(task.id), "status": task.status},
                customer_id=current_user.id,
            )
        return task
    except ValueError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc