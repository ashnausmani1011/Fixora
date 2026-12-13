import re
from datetime import timedelta
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from fixora.api.schemas import TaskCreateRequest
from fixora.database.service_categories import ServiceCategory
from fixora.database.tasks import Task
from fixora.services.errand_safety_service import validate_personal_errand

def create_task(
    db: Session,
    customer_id: UUID,
    request: TaskCreateRequest,
    *,
    commit: bool = True,
    private_handoff: bool = False,
) -> Task:
    """Create a task for an authenticated customer."""

    category = db.scalar(
        select(ServiceCategory).where(
            ServiceCategory.id == request.category_id,
            ServiceCategory.active.is_(True),
        )
    )

    if category is None:
        raise ValueError("Selected service category is not available.")

    if category.name.casefold() == "document delivery":
        secure_handoff = (request.special_requirements or {}).get("secure_handoff")
        code_digest = (
            secure_handoff.get("code_sha256") if isinstance(secure_handoff, dict) else None
        )
        if (
            not private_handoff
            or not isinstance(code_digest, str)
            or re.fullmatch(r"[a-f0-9]{64}", code_digest) is None
        ):
            raise ValueError("Private document delivery must use the secure handoff flow.")

    if category.name.casefold() in {
        "personal errands",
        "shopping help",
        "form filling help",
        "airport pickup",
        "courier receive",
        "pet to vet",
        "everyday errand",
    }:
        validate_personal_errand(request.raw_text)

    special_requirements = dict(request.special_requirements or {})
    special_requirements["fixora_app_version"] = 1

    # FIX: window_end khali ho to window_start + duration se banao
    # warna dispatch me overlap check fail hoga
    duration = request.duration_min or 60
    window_start = request.window_start
    window_end = request.window_end
    if window_end is None and window_start is not None:
        window_end = window_start + timedelta(minutes=duration)

    task = Task(
        customer_id=customer_id,
        category_id=request.category_id,
        raw_text=request.raw_text,
        language=request.language.value,
        pickup_locality=request.pickup_locality,
        pickup_lat=request.pickup_lat,
        pickup_lng=request.pickup_lng,
        dropoff_locality=request.dropoff_locality,
        dropoff_lat=request.dropoff_lat,
        dropoff_lng=request.dropoff_lng,
        window_start=window_start,
        window_end=window_end,
        duration_min=duration,
        special_requirements=special_requirements,
        # FIX: hamesha "pending" rakho taaki dispatch usko utha sake
        # review ka flag alag se rakha, status me nahi
        status="pending",
        is_synthetic=False,
    )
    # Review wali category ka flag yaha rakha, status pending hi rahega
    if category.requires_extra_review:
        task.special_requirements = {
            **special_requirements,
            "needs_extra_review": True,
        }

    try:
        db.add(task)

        if commit:
            db.commit()
            db.refresh(task)
        else:
            db.flush()

    except Exception:
        db.rollback()
        raise

    return task