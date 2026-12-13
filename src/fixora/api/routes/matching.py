
from datetime import date, datetime
from typing import Any, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from fixora.auth.dependencies import require_roles
from fixora.database.algorithm_runs import AlgorithmRun
from fixora.database.enums import UserRole
from fixora.database.session import get_db
from fixora.database.users import User
from fixora.database.bookings import Booking
from fixora.database.tasks import Task
from fixora.realtime import emit_booking_update
from fixora.services.matching_service import execute_matching

router = APIRouter(
    prefix="/matching",
    tags=["Matching"],
)


class MatchingRequest(BaseModel):
    planning_date: date
    algorithm_name: Literal["F2", "F3"] = "F3"
    seed: int = 0
    local_search_seconds: float = Field(default=2.0, gt=0)


class MatchingResponse(BaseModel):
    run_id: UUID
    algorithm_name: Literal["F2", "F3"]
    planning_date: date
    runtime_ms: int
    metrics: dict[str, Any]
    booking_count: int


class MatchingRunDetailResponse(BaseModel):
    run_id: UUID
    feature: str
    algorithm_name: str
    algorithm_version: str
    parameters: dict[str, Any]
    input_summary: dict[str, Any]
    metrics: dict[str, Any]
    result: dict[str, Any]
    runtime_ms: int
    data_source: str
    created_at: datetime


@router.post(
    "/run",
    response_model=MatchingResponse,
    status_code=status.HTTP_200_OK,
)
async def run_matching(
    request: MatchingRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_roles(UserRole.ADMIN)
    ),
):
    """Execute F2 or F3 matching. Admin access only."""

    try:
        result = execute_matching(
            db=db,
            planning_date=request.planning_date,
            algorithm_name=request.algorithm_name,
            seed=request.seed,
            local_search_seconds=request.local_search_seconds,
        )

        if db.bind is not None:
            run_id = UUID(str(result["run_id"]))
            assigned_bookings = db.scalars(
                select(Booking).where(Booking.run_id == run_id)
            ).all()

            for booking in assigned_bookings:
                task = db.get(Task, booking.task_id)
                await emit_booking_update(
                    "booking:assigned",
                    {
                        "booking_id": str(booking.id),
                        "task_id": str(booking.task_id),
                        "status": booking.status,
                    },
                    customer_id=task.customer_id if task is not None else None,
                    provider_id=booking.provider_id,
                )

        return MatchingResponse.model_validate(result)

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc


@router.get(
    "/runs/{run_id}",
    response_model=MatchingRunDetailResponse,
)
def get_matching_run(
    run_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_roles(UserRole.ADMIN)
    ),
):
    """Retrieve a saved matching or dispatch result. Admin access only."""

    run = db.scalar(
        select(AlgorithmRun).where(
            AlgorithmRun.id == run_id,
            AlgorithmRun.feature == "matching",
        )
    )

    if run is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Matching run not found.",
        )

    return MatchingRunDetailResponse(
        run_id=run.id,
        feature=run.feature,
        algorithm_name=run.algorithm_name,
        algorithm_version=run.algorithm_version,
        parameters=run.parameters,
        input_summary=run.input_summary,
        metrics=run.metrics,
        result=run.result,
        runtime_ms=run.runtime_ms,
        data_source=run.data_source.value,
        created_at=run.created_at,
    )
