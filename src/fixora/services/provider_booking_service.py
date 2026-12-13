from sqlalchemy import select
from sqlalchemy.orm import Session

from fixora.database.bookings import Booking
from fixora.database.service_categories import ServiceCategory
from fixora.database.tasks import Task
from fixora.database.users import User


def get_provider_bookings(
    db: Session,
    provider_id,
) -> list[dict]:
    statement = (
        select(Booking, Task, ServiceCategory, User.name)
        .join(Task, Task.id == Booking.task_id)
        .join(ServiceCategory, ServiceCategory.id == Task.category_id)
        .join(User, User.id == Task.customer_id)
        .where(
            Booking.provider_id == provider_id,
            Task.special_requirements["fixora_app_version"].as_integer() == 1,
        )
        .order_by(Booking.scheduled_start.desc())
    )

    rows = db.execute(statement).all()

    return [
        {
            "booking_id": booking.id,
            "task_id": task.id,
            "status": booking.status,
            "scheduled_start": booking.scheduled_start,
            "scheduled_end": booking.scheduled_end,
            "match_score": booking.match_score,
            "explanation": booking.explanation or {},
            "customer_id": task.customer_id,
            "customer_name": customer_name,
            "task_description": (
                "Private sealed document delivery"
                if category.name.casefold() == "document delivery"
                else task.raw_text
            ),
            "category_name": category.name,
            "pickup_locality": task.pickup_locality,
            "dropoff_locality": task.dropoff_locality,
            "duration_min": task.duration_min,
            "task_status": task.status,
            "cost_tracking": dict((task.special_requirements or {}).get("cost_tracking") or {}),
        }
        for booking, task, category, customer_name in rows
    ]
