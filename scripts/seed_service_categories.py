
from fixora.database.session import SessionLocal
from fixora.services.category_seed_service import seed_service_categories


def main() -> None:
    with SessionLocal() as db:
        added = seed_service_categories(db)
    print(f"Added {added} services and synced the 46 active Fixora services.")


if __name__ == "__main__":
    main()
