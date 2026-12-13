
from uuid import UUID

from sqlalchemy.orm import Session

from fixora.api.assistant_schemas import AssistantExtractResponse
from fixora.api.schemas import TaskCreateRequest
from fixora.database.service_categories import ServiceCategory
from fixora.database.tasks import Task
from fixora.services.assistant_time_service import build_task_window
from fixora.services.task_service import create_task


def create_task_from_assistant(
    db: Session,
    customer_id: UUID,
    extraction: AssistantExtractResponse,
    raw_text: str,
    pickup_lat: float | None = None,
    pickup_lng: float | None = None,
    dropoff_lat: float | None = None,
    dropoff_lng: float | None = None,
    *,
    commit: bool = True,
) -> Task:
    """Convert validated assistant extraction into a normal task."""

    if not extraction.ready_for_task_creation:
        raise ValueError(
            "Assistant extraction is incomplete. "
            "Please provide the missing information."
        )

    if extraction.category_id is None:
        raise ValueError("A valid active service category is required.")

    if pickup_lat is None or pickup_lng is None:
        raise ValueError(
            "Verified pickup coordinates are required before task creation."
        )

    category = db.get(ServiceCategory, extraction.category_id)

    if category is None or not category.active:
        raise ValueError("The selected service category is unavailable.")

    details = extraction.extracted_details
    duration_min = details.duration_min or category.default_duration_min

    window_start, window_end = build_task_window(
        details.requested_date,
        details.window_start_time,
        details.window_end_time,
        duration_min,
    )

    is_private_document_delivery = category.name.casefold() == "document delivery"
    request = TaskCreateRequest(
        category_id=extraction.category_id,
        raw_text=(
            "Private sealed document delivery"
            if is_private_document_delivery
            else raw_text
        ),
        language=extraction.language,
        pickup_locality=details.pickup_locality,
        pickup_lat=pickup_lat,
        pickup_lng=pickup_lng,
        dropoff_locality=details.dropoff_locality,
        dropoff_lat=dropoff_lat,
        dropoff_lng=dropoff_lng,
        window_start=window_start,
        window_end=window_end,
        duration_min=(
            duration_min
        ),
        special_requirements=(
            extraction.extracted_details.special_requirements
            if is_private_document_delivery
            else details.special_requirements
        ),
    )

    return create_task(
        db,
        customer_id,
        request,
        commit=commit,
        private_handoff=is_private_document_delivery,
    )
