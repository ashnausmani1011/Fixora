# Fixora live-demo update

This package is based on the uploaded `Fixora_Latest(2).zip` project. It preserves the existing FastAPI + SQLAlchemy + React + TypeScript + Vite architecture.

## Changes included in this update

- Backend startup now serves the Socket.IO ASGI application rather than only the plain FastAPI application. This is required for browser realtime events.
- Local demo mode permits Socket.IO connections from the classroom LAN when `FIXORA_LOCAL_DEMO=1` is set. For a deployed environment, configure `FIXORA_SOCKET_ALLOWED_ORIGINS` with an explicit comma-separated origin list.
- Customer task creation emits `booking:assigned` to the customer, assigned provider, and admins when provider offers are created; otherwise it emits `booking:created` to the customer and admins.
- Customer provider selection and provider accept/decline actions emit `booking:status` realtime updates.
- The frontend realtime client now listens for `booking:created`.

## Windows classroom demo

Terminal 1 (from the Fixora project root):

```powershell
$env:FIXORA_LOCAL_DEMO = "1"
uv sync
uv run python scripts/run_backend.py
```

Terminal 2 (from the `frontend` folder):

```powershell
npm ci
npm run dev -- --host 0.0.0.0
```

Open the Vite Network URL printed in the terminal on the customer and provider phones, and open the same URL on the admin laptop/browser. Keep all devices on the same Wi-Fi/hotspot. The local SQLite database is shared by all devices through the one backend process on this computer.

## Important demo limitations

- Local demo mode uses a persistent SQLite database named `fixora-demo.sqlite3`. It is intended for a classroom demo, not production hosting.
- Socket.IO realtime updates are live; some screens may still refresh their data through their existing API polling/refetch behavior.
- OTP, calls, payment settlement, wallet/escrow, and SMS/voice provider integrations must be treated as simulations unless real external credentials and providers have been configured. Do not present simulated payments or calls as real transactions.
- The uploaded project already contains substantial Phase 0-7 foundations, including auth/roles, provider onboarding/availability, matching, booking lifecycle, assistant, admin, tracking, pricing, and frontend flows. This update does not certify every item in the original master plan as complete.

## Verification

The modified Python files passed Python bytecode compilation and AST parsing in the packaging environment. A full pytest run and frontend production build were not run in this packaging environment; run them locally with:

```powershell
uv run pytest
cd frontend
npm ci
npm run build
```
