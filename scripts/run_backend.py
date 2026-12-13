"""Start the local Fixora API on the port used by the Vite proxy."""

from __future__ import annotations

import os
import socket
import sys
from pathlib import Path

import uvicorn

ROOT = Path(__file__).resolve().parents[1]
HOST = "0.0.0.0"
PORT = 8000


def ensure_api_port_is_free() -> None:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as candidate:
        try:
            candidate.bind((HOST, PORT))
        except OSError as exc:
            raise RuntimeError(
                f"Fixora API port {PORT} is already in use. Stop the old backend "
                "with Ctrl+C, then start Fixora again."
            ) from exc


if __name__ == "__main__":
    ensure_api_port_is_free()
    print(f"Fixora API is listening on your computer and local network at port {PORT}.")
    local_demo = os.getenv("FIXORA_LOCAL_DEMO", "").strip().lower() in {
        "1",
        "true",
        "yes",
    }
    if local_demo:
        # One persistent local database is shared by every device using this PC's
        # Vite address. It avoids a dependency on Neon DNS during a classroom demo.
        os.environ["DATABASE_URL"] = f"sqlite:///{(ROOT / 'fixora-demo.sqlite3').as_posix()}"
        sys.path.insert(0, str(ROOT / "src"))
        from fixora.database.base import Base
        from fixora.database.session import SessionLocal, engine
        from fixora.main import socket_app
        from fixora.services.category_seed_service import seed_service_categories

        Base.metadata.create_all(bind=engine)
        with SessionLocal() as db:
            seed_service_categories(db)
        print("Local demo database ready (shared by devices connected to this computer).")
        uvicorn.run(socket_app, host=HOST, port=PORT)
    else:
        uvicorn.run(
            "fixora.main:socket_app",
            app_dir=str(ROOT / "src"),
            host=HOST,
            port=PORT,
        )
