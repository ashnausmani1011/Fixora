import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool
from fixora.database.users import User
from fixora.database.tasks import Task
from fixora.database.base import Base
from fixora.database.service_categories import ServiceCategory
from fixora.services.category_seed_service import seed_service_categories
from fixora.services.errand_safety_service import validate_personal_errand


@pytest.fixture
def db():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        yield session
    Base.metadata.drop_all(engine)
    engine.dispose()


def test_category_seed_is_idempotent(db):
    first = seed_service_categories(db)
    second = seed_service_categories(db)
    assert first == 46
    assert second == 0
    assert db.query(ServiceCategory).count() == 46

@pytest.mark.parametrize(
    "description",
    [
        "Please pick up my grocery order",
        "Collect a parcel from the courier office",
        "Buy stationery and deliver it to my home",
    ],
)
def test_personal_errand_allows_ordinary_requests(description):
    validate_personal_errand(description)


@pytest.mark.parametrize(
    "description",
    [
        "Deliver an illegal firearm",
        "Pick up a package containing explosives",
        "Collect bank OTPs from someone",
        "Deliver my passport to another person",
    ],
)
def test_personal_errand_blocks_restricted_requests(description):
    with pytest.raises(ValueError):
        validate_personal_errand(description)
