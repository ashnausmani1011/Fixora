# Fixora Multi-Provider + Audio Calling Update

This package is based on the latest uploaded Fixora project ZIP and retains the existing SOS implementation.

## Included
- Idempotent demo-provider seeding script (`scripts/seed_demo_providers.py`).
- Seven additional provider accounts plus Ankit profile/skills setup.
- Demo providers are approved and given all currently active service categories.
- Customer shortlist expanded from 3 to up to 50 matching providers.
- Provider response window changed to 10 minutes.
- When a customer selects one provider, other shortlist rows are marked `not_selected`; they become eligible for a later offer batch if the selected provider expires/declines.
- Provider booking response now includes `customer_id`.
- Authenticated Socket.IO WebRTC signalling events for invite/accept/reject/offer/answer/ICE/end.
- Reusable phone-style audio call UI on active customer and provider bookings.

## Demo accounts
New accounts created by the seed script:
- anam@gmail.com / anam1011
- ayesha@gmail.com / ayesha1011
- rahul@gmail.com / rahul1011
- sana@gmail.com / sana1011
- arjun@gmail.com / arjun1011
- priya@gmail.com / priya1011
- zoya@gmail.com / zoya1011

Ankit (`ankit@gmail.com`) is included so his provider profile can be approved and all active service skills added. If his account already exists, its current password is intentionally not changed. For newly created accounts the password follows the requested `<lowercase-name>1011` pattern.

These are local demo credentials only. Do not use them in production.

## Apply
1. Back up the existing project.
2. Copy the included files into the matching paths, preserving `.env` and existing database data.
3. From project root run:
   `uv run python scripts/seed_demo_providers.py`
4. Restart backend and frontend.
5. Run frontend build: `cd frontend; npm.cmd run build`
6. Test with separate customer and provider browser sessions.

No new database migration is required.

## Audio call notes
- Browser microphone permission is requested only when a user starts or answers a call.
- Microphone access requires HTTPS or localhost. A phone opened through a plain LAN `http://192.168...` URL may block microphone access; use the HTTPS tunnel for phone testing.
- This includes a public STUN server for connectivity checks. Reliable calls across restrictive mobile/carrier NATs may require a TURN server; configure a trusted TURN service for production.
- Both users must be online with the relevant booking active (accepted/on-the-way/arrived/in-progress).
- Browser/device notification and ringtone behaviour is not included; this is in-app audio calling.

## Verification
Python source files are syntax-checked in this environment. Run the full project tests and frontend production build on the Windows machine before the live demo. Real cross-network audio quality still needs a two-device test.
