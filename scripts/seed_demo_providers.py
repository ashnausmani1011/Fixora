"""Idempotently seed demo providers with curated service specialties."""
from sqlalchemy import select

from fixora.auth.passwords import hash_password
from fixora.database.enums import PreferredLanguage, ProviderVerificationStatus, UserRole
from fixora.database.provider_skills import ProviderSkill
from fixora.database.providers import Provider
from fixora.database.service_categories import ServiceCategory
from fixora.database.session import SessionLocal
from fixora.database.users import User

DEMO_PROVIDERS = [
    ("Anam", "anam@gmail.com", "anam1011"),
    ("Ayesha", "ayesha@gmail.com", "ayesha1011"),
    ("Rahul", "rahul@gmail.com", "rahul1011"),
    ("Sana", "sana@gmail.com", "sana1011"),
    ("Arjun", "arjun@gmail.com", "arjun1011"),
    ("Priya", "priya@gmail.com", "priya1011"),
    ("Zoya", "zoya@gmail.com", "zoya1011"),
]

SPECIALTY_PROVIDERS = {
    "home": ("Anam", "Rahul", "Arjun"),
    "delivery": ("Ayesha", "Rahul", "Zoya"),
    "queue": ("Ayesha", "Rahul", "Priya"),
    "vehicle": ("Rahul", "Arjun", "Zoya"),
    "beauty": ("Sana", "Priya", "Zoya"),
    "education": ("Ayesha", "Priya", "Zoya"),
    "care": ("Ayesha", "Sana", "Priya"),
    "errands": ("Ayesha", "Rahul", "Zoya"),
}

def specialty_for(category_name: str) -> str:
    n = category_name.casefold()

    if any(x in n for x in ("haircut", "facial", "manicure")):
        return "beauty"
    if any(x in n for x in ("tutor", "homework")):
        return "education"
    if any(x in n for x in ("hospital companion", "babysitter", "maid booking", "pet to vet")):
        return "care"
    if any(x in n for x in ("car ", "car/", "fuel", "puc", "pollution", "airport pickup")):
        return "vehicle"
    if any(x in n for x in ("delivery", "parcel", "gift", "medicine", "essentials", "print", "xerox", "courier")):
        return "delivery"
    if "queue" in n or any(x in n for x in ("aadhaar", "passport office", "rto", "ticket counter")):
        return "queue"
    if any(x in n for x in ("electrician", "plumber", "ac service", "carpenter", "painter",
                              "cleaning", "appliance", "pest control", "locksmith",
                              "home issue", "emergency")):
        return "home"
    return "errands"

def main() -> None:
    db = SessionLocal()
    try:
        categories = db.scalars(
            select(ServiceCategory).where(ServiceCategory.active.is_(True))
        ).all()
        if not categories:
            raise RuntimeError("No active service categories found. Start backend once first.")

        demo_user_ids = {}
        created = 0

        for name, email, password in DEMO_PROVIDERS:
            user = db.scalar(select(User).where(User.email == email))
            if user is None:
                user = User(
                    name=name,
                    email=email,
                    password_hash=hash_password(password),
                    role=UserRole.PROVIDER,
                    preferred_language=PreferredLanguage.ENGLISH,
                    is_synthetic=False,
                )
                db.add(user)
                db.flush()
                created += 1
                print(f"CREATED {name}: {email} / {password}")
            elif user.role != UserRole.PROVIDER:
                print(f"SKIP {email}: account belongs to a non-provider.")
                continue
            else:
                user.is_synthetic = False
                print(f"READY {name}: {email} (existing password unchanged)")

            profile = db.get(Provider, user.id)
            if profile is None:
                profile = Provider(
                    user_id=user.id,
                    service_radius_km=35.0,
                    base_lat=19.0760,
                    base_lng=72.8777,
                    max_daily_minutes=480,
                    rating_sum=0.0,
                    rating_count=0,
                    verification_status=ProviderVerificationStatus.APPROVED,
                )
                db.add(profile)
            else:
                profile.verification_status = ProviderVerificationStatus.APPROVED

            db.flush()
            demo_user_ids[name] = user.id

        desired_skills = set()
        for category in categories:
            specialty = specialty_for(category.name)
            for provider_name in SPECIALTY_PROVIDERS[specialty]:
                provider_id = demo_user_ids.get(provider_name)
                if provider_id is None:
                    continue
                desired_skills.add((provider_id, category.id))
                skill = db.get(ProviderSkill, (provider_id, category.id))
                if skill is None:
                    db.add(ProviderSkill(
                        provider_id=provider_id,
                        category_id=category.id,
                        experience_level=2,
                    ))

        # Remove stale broad demo assignments only from these seven demo accounts.
        for provider_id in demo_user_ids.values():
            existing = db.scalars(
                select(ProviderSkill).where(ProviderSkill.provider_id == provider_id)
            ).all()
            for skill in existing:
                if (provider_id, skill.category_id) not in desired_skills:
                    db.delete(skill)

        db.commit()
        print(f"\nDone. Newly created accounts: {created}")
        print(f"Active categories assigned: {len(categories)}")
        print("Each active category has up to 3 curated demo providers.")
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()

if __name__ == "__main__":
    main()
