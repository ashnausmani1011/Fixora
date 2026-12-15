# Fixora patch notes — 24/7 dispatch

This patch preserves the existing frontend and the `FixoraShowcase` photo-first snapshot.

## What changed
- Live dispatch defaults to `FIXORA_24_7_DISPATCH=true`: provider roster hours are not used as a filter for demo matching.
- Approved, non-synthetic providers must still have a matching service skill, be within their service radius, and have no overlapping active booking.
- Legacy catalogue labels with clear equivalent skills can fall back to canonical skills (for example Cleaning -> Deep Cleaning, Delivery -> Parcel Delivery).
- Set `FIXORA_24_7_DISPATCH=false` to enforce saved provider availability schedules.

## Important deployment limitation
24/7 matching means the dispatch engine can offer jobs at any hour; it cannot guarantee a real human provider is on call. Keep provider approval, service skills, radius, and overlapping-booking checks. Categories with no qualified provider still need a provider account/skill. Do not mark unqualified providers as available.

## Existing feature status from the supplied source
- Photo diagnosis route and Groq vision integration already exist; this patch does not replace them with Gemini.
- Voice assistant flow already exists in the frontend/backend.
- Emergency pricing already has an emergency surcharge in the pricing service.
- A completed-job digital warranty + QR re-visit workflow is not present in the supplied source and is not represented as complete in this patch. It needs a persisted warranty record, completion trigger, QR/token endpoint, and customer UI.

## Deploy
1. Review this patch in the source tree.
2. Run backend tests and frontend build locally.
3. Push the updated source to GitHub; deploy the backend on Railway and frontend on Render.
4. For Railway, `FIXORA_24_7_DISPATCH` can be omitted (defaults true) or explicitly set to `true`.
5. Run `scripts/seed_demo_providers.py` once against the intended demo database if the demo provider accounts/skills are not already seeded. This script creates/updates demo accounts; review its credentials before using them outside a demo.

No `.env`, API keys, private keys, virtual environments, node_modules, or build output are included in this archive.
