# Fixora Provider SOS → Admin Alerts

This update adds a provider emergency SOS workflow:

- Provider dashboard has an **SOS** action.
- Provider enters an emergency reason; browser GPS is requested optionally. If permission is denied or unavailable, the alert is still sent without coordinates.
- Backend persists the alert in `sos_alerts` before returning success.
- Authenticated Admin users can view alert history, open the provider location in Google Maps (when coordinates exist), acknowledge, and resolve alerts.
- Socket.IO emits `sos:new` to `role:admin` and `sos:updated` to Admins and the originating Provider.
- API authorization is role-restricted: only Providers can create alerts and only Admins can list or update them.

## Apply to the existing project

1. Make a backup or commit your current project first.
2. Extract this ZIP into a **new folder** and compare/merge it with your working project. The archive contains the complete project source from the supplied latest ZIP, plus the SOS changes; it is not a database backup.
3. Keep your existing `.env` and credentials. Do not replace them with `.env.example`.
4. From the project root, run the migration:

   ```powershell
   uv run alembic upgrade head
   ```

5. Restart the backend and frontend using your normal Fixora commands.
6. Sign in as a Provider on one device and an Admin on another. Send a test SOS and verify it appears in **SOS Alerts**. Test Acknowledge and Resolve.

## New database migration

`aa12bb34cc56_create_sos_alerts.py` creates only the `sos_alerts` table and its indexes. It does not reset or delete existing tables or records.

## Validation performed here

- Python source and migration files passed `compileall` syntax compilation.
- Frontend production build and full backend test suite were **not run** in this environment because project dependencies were not available locally and dependency installation timed out.
- Run `uv run pytest` and `npm.cmd run build` in your Windows project before the live demo.

## Important operational note

SOS is an emergency notification inside Fixora, not a substitute for local emergency services. For a real deployment, add an operational response procedure and test the admin device's notification/network availability.
