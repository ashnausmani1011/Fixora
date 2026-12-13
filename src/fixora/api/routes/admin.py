from datetime import datetime
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from fixora.auth.dependencies import require_roles
from fixora.database.algorithm_runs import AlgorithmRun
from fixora.database.bookings import Booking
from fixora.database.enums import (
    DataSource,
    ProviderVerificationStatus,
    UserRole,
)
from fixora.database.providers import Provider
from fixora.database.service_categories import ServiceCategory
from fixora.database.session import get_db
from fixora.database.tasks import Task
from fixora.database.users import User
from fixora.services.dispatch_service import dispatch_task_offers
from fixora.services.identity_document_service import (
    get_identity_document,
    review_identity_document,
)
from fixora.services.provider_approval_service import review_provider

router = APIRouter(prefix="/admin", tags=["Admin"])


def _task_requirements_without_handoff_digest(task: Task) -> dict:
    requirements = dict(task.special_requirements or {})
    handoff = requirements.get("secure_handoff")
    if isinstance(handoff, dict):
        handoff = dict(handoff)
        handoff.pop("code_sha256", None)
        requirements["secure_handoff"] = handoff
    return requirements


class ProviderReviewRequest(BaseModel):
    decision: Literal["approved", "rejected"]
    review_notes: str | None = Field(default=None, max_length=1000)


class ProviderReviewResponse(BaseModel):
    provider_id: UUID
    verification_status: str
    reviewed_by: UUID
    reviewed_at: datetime
    review_notes: str | None


@router.get("/dashboard")
def admin_dashboard(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.ADMIN)),
):
    """Return real platform statistics for administrators."""

    active_category_ids = select(ServiceCategory.id).where(ServiceCategory.active.is_(True))
    live_users = db.query(User).filter(User.is_synthetic.is_(False))
    total_users = live_users.count()

    total_customers = (
        db.query(User).filter(User.role == UserRole.CUSTOMER, User.is_synthetic.is_(False)).count()
    )

    total_providers = (
        db.query(Provider)
        .join(User, User.id == Provider.user_id)
        .filter(User.is_synthetic.is_(False))
        .count()
    )

    provider_status_counts = {
        verification_status.value: (
            db.query(Provider)
            .join(User, User.id == Provider.user_id)
            .filter(
                Provider.verification_status == verification_status,
                User.is_synthetic.is_(False),
            )
            .count()
        )
        for verification_status in ProviderVerificationStatus
    }

    task_statuses = [
        "pending_review",
        "pending",
        "matched",
        "completed",
        "rejected",
    ]

    task_status_counts = {
        task_status: (
            db.query(Task)
            .filter(
                Task.status == task_status,
                Task.is_synthetic.is_(False),
                Task.category_id.in_(active_category_ids),
                Task.special_requirements["fixora_app_version"].as_integer() == 1,
            )
            .count()
        )
        for task_status in task_statuses
    }

    total_bookings = (
        db.query(Booking)
        .join(Task, Task.id == Booking.task_id)
        .filter(
            Task.is_synthetic.is_(False),
            Task.category_id.in_(active_category_ids),
            Task.special_requirements["fixora_app_version"].as_integer() == 1,
        )
        .count()
    )

    return {
        "message": "Admin dashboard statistics retrieved successfully.",
        "role": current_user.role.value,
        "admin": {
            "user_id": str(current_user.id),
            "name": current_user.name,
        },
        "users": {
            "total": total_users,
            "customers": total_customers,
            "providers": total_providers,
        },
        "providers": {
            "total": total_providers,
            "verification": provider_status_counts,
        },
        "tasks": {
            "total": sum(task_status_counts.values()),
            "status": task_status_counts,
        },
        "bookings": {
            "total": total_bookings,
        },
    }


@router.get("/users")
def list_users(
    search: str | None = Query(default=None, max_length=100),
    role: UserRole | None = Query(default=None),
    include_synthetic: bool = Query(default=False),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.ADMIN)),
):
    """Return a searchable and paginated list of platform users."""

    query = db.query(User)

    if not include_synthetic:
        query = query.filter(User.is_synthetic.is_(False))

    if role is not None:
        query = query.filter(User.role == role)

    if search and search.strip():
        search_term = f"%{search.strip()}%"
        query = query.filter(User.name.ilike(search_term) | User.email.ilike(search_term))

    total = query.count()

    users = query.order_by(User.created_at.desc()).offset(offset).limit(limit).all()

    return {
        "total": total,
        "limit": limit,
        "offset": offset,
        "users": [
            {
                "id": str(user.id),
                "name": user.name,
                "email": user.email,
                "role": user.role.value,
                "preferred_language": user.preferred_language.value,
                "locality": user.default_locality,
                "is_synthetic": user.is_synthetic,
                "created_at": user.created_at,
            }
            for user in users
        ],
    }


@router.get("/providers")
def list_providers(
    search: str | None = Query(default=None, max_length=100),
    include_synthetic: bool = Query(default=False),
    verification_status: ProviderVerificationStatus | None = Query(default=None),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.ADMIN)),
):
    """Return searchable provider profiles for administrators."""

    query = db.query(Provider, User).join(User, User.id == Provider.user_id)

    if not include_synthetic:
        query = query.filter(User.is_synthetic.is_(False))

    if verification_status is not None:
        query = query.filter(Provider.verification_status == verification_status)

    if search and search.strip():
        search_term = f"%{search.strip()}%"
        query = query.filter(User.name.ilike(search_term) | User.email.ilike(search_term))

    total = query.count()

    providers = query.order_by(User.created_at.desc()).offset(offset).limit(limit).all()

    return {
        "total": total,
        "limit": limit,
        "offset": offset,
        "providers": [
            {
                "provider_id": str(provider.user_id),
                "name": user.name,
                "email": user.email,
                "locality": user.default_locality,
                "preferred_language": user.preferred_language.value,
                "verification_status": provider.verification_status.value,
                "service_radius_km": provider.service_radius_km,
                "max_daily_minutes": provider.max_daily_minutes,
                "average_rating": (
                    round(
                        provider.rating_sum / provider.rating_count,
                        2,
                    )
                    if provider.rating_count > 0
                    else None
                ),
                "rating_count": provider.rating_count,
                "reviewed_by": (str(provider.reviewed_by) if provider.reviewed_by else None),
                "reviewed_at": provider.reviewed_at,
                "review_notes": provider.review_notes,
                "created_at": user.created_at,
            }
            for provider, user in providers
        ],
    }


@router.get("/tasks")
def list_tasks(
    search: str | None = Query(default=None, max_length=100),
    task_status: str | None = Query(
        default=None,
        alias="status",
        max_length=30,
    ),
    include_synthetic: bool = Query(default=False),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.ADMIN)),
):
    """Return searchable and filterable platform tasks for administrators."""

    query = (
        db.query(Task, User, ServiceCategory)
        .join(User, Task.customer_id == User.id)
        .join(
            ServiceCategory,
            Task.category_id == ServiceCategory.id,
        )
    )

    query = query.filter(ServiceCategory.active.is_(True))
    if not include_synthetic:
        query = query.filter(
            Task.is_synthetic.is_(False),
            Task.special_requirements["fixora_app_version"].as_integer() == 1,
        )

    if task_status:
        query = query.filter(Task.status == task_status)

    if search and search.strip():
        search_term = f"%{search.strip()}%"
        query = query.filter(
            User.name.ilike(search_term)
            | User.email.ilike(search_term)
            | Task.raw_text.ilike(search_term)
            | ServiceCategory.name.ilike(search_term)
        )

    total = query.count()

    tasks = query.order_by(Task.created_at.desc()).offset(offset).limit(limit).all()

    return {
        "total": total,
        "limit": limit,
        "offset": offset,
        "tasks": [
            {
                "task_id": str(task.id),
                "customer": {
                    "user_id": str(user.id),
                    "name": user.name,
                    "email": user.email,
                },
                "category": {
                    "category_id": str(category.id),
                    "name": category.name,
                    "requires_extra_review": category.requires_extra_review,
                },
                "description": task.raw_text,
                "language": task.language,
                "pickup_locality": task.pickup_locality,
                "dropoff_locality": task.dropoff_locality,
                "window_start": task.window_start,
                "window_end": task.window_end,
                "duration_min": task.duration_min,
                "special_requirements": _task_requirements_without_handoff_digest(task),
                "status": task.status,
                "is_synthetic": task.is_synthetic,
                "provider_assignments": [
                    {
                        "booking_id": str(booking.id),
                        "provider_id": str(booking.provider_id),
                        "provider_name": provider_user.name,
                        "status": booking.status,
                        "match_score": booking.match_score,
                        "distance_km": (booking.explanation or {}).get("distance_km"),
                    }
                    for booking, provider_user in db.execute(
                        db.query(Booking, User)
                        .join(User, User.id == Booking.provider_id)
                        .filter(Booking.task_id == task.id)
                        .order_by(Booking.scheduled_start.asc())
                        .statement
                    ).all()
                ],
                "created_at": task.created_at,
            }
            for task, user, category in tasks
        ],
    }


@router.get("/matching-runs")
def list_matching_runs(
    algorithm_name: str | None = Query(
        default=None,
        pattern="^(F2|F3)$",
    ),
    data_source: str | None = Query(
        default=None,
        pattern="^(live|synthetic)$",
    ),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.ADMIN)),
):
    """Return matching execution history for administrators."""

    query = db.query(AlgorithmRun).filter(
        AlgorithmRun.feature == "matching",
        AlgorithmRun.parameters["fixora_app_version"].as_integer() == 1,
    )

    if algorithm_name:
        query = query.filter(AlgorithmRun.algorithm_name == algorithm_name)

    if data_source:
        query = query.filter(AlgorithmRun.data_source == data_source)
    else:
        query = query.filter(AlgorithmRun.data_source == DataSource.LIVE)

    total = query.count()

    runs = query.order_by(AlgorithmRun.created_at.desc()).offset(offset).limit(limit).all()

    return {
        "total": total,
        "limit": limit,
        "offset": offset,
        "runs": [
            {
                "run_id": str(run.id),
                "algorithm_name": run.algorithm_name,
                "algorithm_version": run.algorithm_version,
                "planning_date": run.input_summary.get("planning_date"),
                "total_tasks": run.metrics.get("total_tasks"),
                "assigned_tasks": run.metrics.get("assigned_tasks"),
                "unassigned_tasks": run.metrics.get("unassigned_tasks"),
                "assignment_rate": run.metrics.get("assignment_rate"),
                "runtime_ms": run.runtime_ms,
                "metrics": run.metrics,
                "data_source": run.data_source.value,
                "created_at": run.created_at,
            }
            for run in runs
        ],
    }


@router.get("/analytics")
def get_admin_analytics(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.ADMIN)),
):
    """Return analytics calculated from saved matching executions."""

    runs = (
        db.query(AlgorithmRun)
        .filter(
            AlgorithmRun.feature == "matching",
            AlgorithmRun.data_source == DataSource.LIVE,
            AlgorithmRun.parameters["fixora_app_version"].as_integer() == 1,
        )
        .all()
    )

    algorithm_breakdown = {}

    total_tasks = 0
    assigned_tasks = 0
    unassigned_tasks = 0
    total_runtime_ms = 0
    total_travel_minutes = 0
    non_empty_runs = 0
    empty_runs = 0

    for run in runs:
        metrics = run.metrics or {}

        run_tasks = metrics.get("total_tasks", 0)
        run_assigned = metrics.get("assigned_tasks", 0)
        run_unassigned = metrics.get("unassigned_tasks", 0)

        total_tasks += run_tasks
        assigned_tasks += run_assigned
        unassigned_tasks += run_unassigned
        total_runtime_ms += run.runtime_ms

        if run_tasks > 0:
            non_empty_runs += 1
            total_travel_minutes += metrics.get(
                "total_travel_minutes",
                0,
            )
        else:
            empty_runs += 1

        algorithm = run.algorithm_name

        if algorithm not in algorithm_breakdown:
            algorithm_breakdown[algorithm] = {
                "runs": 0,
                "total_tasks": 0,
                "assigned_tasks": 0,
                "unassigned_tasks": 0,
            }

        algorithm_breakdown[algorithm]["runs"] += 1
        algorithm_breakdown[algorithm]["total_tasks"] += run_tasks
        algorithm_breakdown[algorithm]["assigned_tasks"] += run_assigned
        algorithm_breakdown[algorithm]["unassigned_tasks"] += run_unassigned

    for summary in algorithm_breakdown.values():
        summary["assignment_rate"] = (
            summary["assigned_tasks"] / summary["total_tasks"] if summary["total_tasks"] else 0.0
        )

    return {
        "matching": {
            "total_runs": len(runs),
            "non_empty_runs": non_empty_runs,
            "empty_runs": empty_runs,
            "total_tasks_evaluated": total_tasks,
            "assigned_tasks": assigned_tasks,
            "unassigned_tasks": unassigned_tasks,
            "overall_assignment_rate": (assigned_tasks / total_tasks if total_tasks else 0.0),
            "average_runtime_ms": (round(total_runtime_ms / len(runs), 2) if runs else 0.0),
            "average_travel_minutes_per_non_empty_run": (
                round(total_travel_minutes / non_empty_runs, 2) if non_empty_runs else 0.0
            ),
            "algorithm_breakdown": algorithm_breakdown,
        },
    }


@router.post(
    "/providers/{provider_id}/review",
    response_model=ProviderReviewResponse,
)
def review_provider_application(
    provider_id: UUID,
    request: ProviderReviewRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.ADMIN)),
):
    """Allow administrators to approve or reject provider applications."""

    decision = ProviderVerificationStatus(request.decision)

    try:
        provider = review_provider(
            db=db,
            provider_id=provider_id,
            reviewer_id=current_user.id,
            decision=decision,
            review_notes=request.review_notes,
        )
    except ValueError as exc:
        message = str(exc)

        if message == "Provider not found.":
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=message,
            ) from exc

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=message,
        ) from exc

    return ProviderReviewResponse(
        provider_id=provider.user_id,
        verification_status=provider.verification_status.value,
        reviewed_by=provider.reviewed_by,
        reviewed_at=provider.reviewed_at,
        review_notes=provider.review_notes,
    )


@router.get("/providers/{provider_id}/identity-document")
def download_provider_identity_document(
    provider_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.ADMIN)),
):
    """Private document access: administrators only."""
    try:
        document, path = get_identity_document(db, provider_id)
    except LookupError as exc:
        raise HTTPException(404, str(exc)) from exc
    return FileResponse(
        path,
        media_type=document.content_type,
        filename=f"provider-{provider_id}-identity{path.suffix}",
        content_disposition_type="attachment",
    )


@router.post("/providers/{provider_id}/identity-document/review")
def review_provider_identity_document(
    provider_id: UUID,
    request: ProviderReviewRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.ADMIN)),
):
    try:
        document = review_identity_document(
            db,
            provider_id,
            current_user.id,
            request.decision,
            request.review_notes,
        )
    except LookupError as exc:
        raise HTTPException(404, str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(409, str(exc)) from exc
    return {
        "provider_id": str(provider_id),
        "identity_verification_status": document.verification_status,
        "reviewed_by": str(document.reviewed_by),
        "reviewed_at": document.reviewed_at,
        "review_notes": document.review_notes,
    }


class TaskReviewRequest(BaseModel):
    decision: Literal["approved", "rejected"]


@router.post("/tasks/{task_id}/review")
def review_task(
    task_id: UUID,
    request: TaskReviewRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.ADMIN)),
):
    task = db.get(Task, task_id)
    if task is None:
        raise HTTPException(404, "Task not found.")
    requirements = dict(task.special_requirements or {})
    needs_review = requirements.get("needs_extra_review") is True

    if task.status != "pending_review" and not (
        task.status == "pending" and needs_review
    ):
        raise HTTPException(409, "Only tasks awaiting review can be reviewed.")

    decision = request.decision
    requirements["needs_extra_review"] = False
    task.special_requirements = requirements
    task.status = "pending" if decision == "approved" else "rejected"
    if decision == "approved":
        dispatch_task_offers(db, task.id)
    db.commit()
    return {"task_id": str(task.id), "status": task.status}
