
from datetime import UTC, date, datetime
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.orm import Session

from fixora.database.enums import ProviderVerificationStatus
from fixora.database.provider_availability import (
    ProviderAvailability as DBProviderAvailability,
)
from fixora.database.provider_skills import ProviderSkill
from fixora.database.providers import Provider as DBProvider
from fixora.database.tasks import Task as DBTask
from fixora.database.users import User
from fixora.simulator.models import (
    Customer,
    Location,
    SimulationInstance,
    Task,
)
from fixora.simulator.models import (
    Provider as SimulatorProvider,
)
from fixora.simulator.models import (
    ProviderAvailability as SimulatorAvailability,
)

INDIA_TZ = ZoneInfo("Asia/Kolkata")


def _as_utc(value: datetime) -> datetime:
    """Ensure a database datetime is interpreted as UTC."""
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


def _minute_of_day(value: datetime) -> int:
    """Convert a datetime to Asia/Kolkata planning-day minutes."""
    local_time = _as_utc(value).astimezone(INDIA_TZ)
    return local_time.hour * 60 + local_time.minute


def convert_tasks(
    db: Session,
    planning_date: date,
) -> tuple[list[Customer], list[Task]]:
    """Convert pending live database tasks into simulator objects."""

    tasks = db.scalars(
        select(DBTask).where(
            DBTask.status == "pending",
            DBTask.is_synthetic.is_(False),
        )
    ).all()

    customers_by_id = {}
    simulator_tasks = []

    for task in tasks:
        start_local = _as_utc(task.window_start).astimezone(INDIA_TZ)
        end_local = _as_utc(task.window_end).astimezone(INDIA_TZ)

        if start_local.date() != planning_date:
            continue

        if end_local.date() != planning_date:
            continue

        pickup = Location(task.pickup_lat, task.pickup_lng)

        dropoff = (
            Location(task.dropoff_lat, task.dropoff_lng)
            if task.dropoff_lat is not None
            and task.dropoff_lng is not None
            else pickup
        )

        customer_id = str(task.customer_id)

        customers_by_id.setdefault(
            customer_id,
            Customer(customer_id, pickup),
        )

        simulator_tasks.append(
            Task(
                task_id=str(task.id),
                customer_id=customer_id,
                category_id=str(task.category_id),
                entry_location=pickup,
                exit_location=dropoff,
                service_minutes=task.duration_min,
                earliest_start=_minute_of_day(task.window_start),
                deadline=_minute_of_day(task.window_end),
            )
        )

    return list(customers_by_id.values()), simulator_tasks

def convert_providers(db: Session) -> list[SimulatorProvider]:
    """Convert approved live database providers into simulator objects."""

    providers = db.scalars(
        select(DBProvider)
        .join(User, User.id == DBProvider.user_id)
        .where(
            DBProvider.verification_status
            == ProviderVerificationStatus.APPROVED,
            User.is_synthetic.is_(False),
        )
    ).all()

    simulator_providers = []

    for provider in providers:
        skills = db.scalars(
            select(ProviderSkill).where(
                ProviderSkill.provider_id == provider.user_id
            )
        ).all()

        availability_records = db.scalars(
            select(DBProviderAvailability).where(
                DBProviderAvailability.provider_id == provider.user_id
            )
        ).all()

        simulator_availability = [
            SimulatorAvailability(
                weekday=item.weekday,
                start_minute=item.start_time.hour * 60
                + item.start_time.minute,
                end_minute=item.end_time.hour * 60
                + item.end_time.minute,
            )
            for item in availability_records
        ]

        simulator_providers.append(
            SimulatorProvider(
                provider_id=str(provider.user_id),
                base_location=Location(
                    provider.base_lat,
                    provider.base_lng,
                ),
                service_radius_km=provider.service_radius_km,
                max_daily_minutes=provider.max_daily_minutes,
                skills={
                    str(skill.category_id): skill.experience_level
                    for skill in skills
                },
                availability=simulator_availability,
                rating_sum=provider.rating_sum,
                rating_count=provider.rating_count,
                approved=True,
            )
        )

    return simulator_providers

def build_simulation_instance(
    db: Session,
    planning_date: date,
    seed: int = 0,
) -> SimulationInstance:
    """Build a simulator instance using live database records."""

    customers, tasks = convert_tasks(db, planning_date)
    providers = convert_providers(db)

    return SimulationInstance(
        planning_date=planning_date,
        seed=seed,
        customers=customers,
        providers=providers,
        tasks=tasks,
        parameters={
            "circuity_factor": 1.3,
            "speed_kmph": 30.0,
        },
    )