# Fixora photo-first UI patch

Replace the following files in the existing project:
- `frontend/src/App.tsx`
- `frontend/src/App.css`

The sample photo catalog uses photographic image URLs (not SVGs or illustrations) selected by service title. The existing `/assistant/diagnose-photo` API and existing booking flow are retained. `ServiceSpecificFlow` remains the source of category-specific additional fields.

Note: the backend currently returns confidence as `low | medium | high`, not a numeric probability. The UI maps those labels to a visual percentage indicator (40/70/90) for presentation; these values are not calibrated AI probabilities. If a true percentage is required, the backend response contract must be extended by the backend owner.
