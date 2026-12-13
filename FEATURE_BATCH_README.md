
# Fixora feature batch

This overlay adds service categories, reviewed Personal Errands, provider ID document
submission/review, booking lifecycle transitions, private location updates, and optional
Firebase Cloud Messaging registration/sending.

## Apply

Copy the files/folders in this archive into the root of the existing Fixora repository,
allowing the listed existing files to be replaced. Do not overwrite unrelated files.

Then run:

```powershell
uv lock
uv sync
uv run alembic upgrade head
uv run python scripts/seed_service_categories.py
```

Set these optional variables in `.env` (never commit credentials):

```dotenv
FIXORA_PRIVATE_UPLOAD_DIR=C:\FixoraPrivate\provider_ids
REQUIRE_PROVIDER_ID_DOCUMENT=true
FIREBASE_CREDENTIALS_PATH=C:\secrets\fixora-firebase-service-account.json
```

If Firebase credentials are absent, notifications are safely skipped; the API remains
available. Never upload the service-account JSON or `.env` to source control.

## New API routes

- `POST /providers/me/identity-document` (provider; multipart field `file`)
- `GET /admin/providers/{provider_id}/identity-document` (admin-only private download)
- `POST /admin/providers/{provider_id}/identity-document/review` (admin)
- `POST /admin/tasks/{task_id}/review` (admin; approves/rejects extra-review tasks)
- `POST /bookings/{booking_id}/lifecycle` (provider; `on_the_way`, then `completed`)
- `POST /bookings/{booking_id}/location` (provider; active accepted booking only)
- `GET /bookings/{booking_id}/location` (booking customer/provider/admin)
- `POST /notifications/devices` and `DELETE /notifications/devices` (authenticated user)

The client must periodically send provider coordinates while the booking is
accepted/on_the_way and poll the customer location endpoint. The backend does not create
a map UI or background GPS process. Completing a booking prevents further updates and
clears stored location points for that booking.

## Important implementation notes

- Personal Errands tasks are created as `pending_review`; admin approval changes them to
  `pending`, making them eligible for the existing dispatch flow.
- The safety gate is a conservative keyword-based first layer, not a complete legal or
  safety classifier. Manual review remains necessary.
- Provider ID documents are stored privately on the server filesystem. Configure durable,
  access-controlled storage for any hosted deployment.
- `REQUIRE_PROVIDER_ID_DOCUMENT` defaults to `false` to preserve existing tests and local
  workflows. Set it to `true` to enforce ID review before admin provider approval.
- F2/F3 algorithm implementations and simulator code are not modified.


## Booking state flow

`proposed -> accepted -> on_the_way -> completed`, or `proposed -> declined`.
Only the assigned provider can advance the state. Location updates are accepted only in
`accepted` and `on_the_way`; completion clears stored location points.

## Category and review behavior

The seed script adds missing rows only; it does not overwrite existing names, durations,
active flags, or review settings. Document delivery and Personal Errands are marked for
extra review. Personal Errands are blocked from matching until an admin approves the task.
