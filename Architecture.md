# Fixora --- As-Built Architecture

**Version:** 0.8.0\
**Status:** As-built architecture baseline; implementation snapshot
dated 6 December 2026\
**Repository:** `ashnausmani1011/Fixora` --- branch `main`\
**Latest recorded checkpoint:** `8268ff0` ---
`Complete Fixora UI enhancements and backend safety fixes`

> This document records implementation and evidence available at the 6
> December 2026 checkpoint. It does not retroactively change the formal
> approval record for Architecture v0.7.5. "Verified" refers to the
> specific repository, test, build, or demonstration evidence recorded
> here, not a guarantee for every production workload.

## 1. Document status and change from v0.7.5

The original v0.7.5 document was a pre-implementation plan. Statements
such as "No code has been written," "NOT APPROVED," and "No coding
starts until approval" described that historical draft and are no longer
current.

The repository now contains a modular FastAPI backend, React/TypeScript
frontend, SQLAlchemy database models and migrations, F2/F3 matching
integration, assistant services, provider and booking workflows,
notifications, tracking, simulation/evaluation code, and tests.

The original v0.7.5 approval remains historical and unchanged: -
Approved architecture: `Architecture v0.7.5` - Approval date: 10
November 2026 - Historical SHA-256:
`C09FF78C843CBE756364A5AB2F1E3F53EB066BBD96D88EC1019961386A40A25B` -
Historical tag: `architecture-v0.7.5-approved` - Approval-record commit:
`1f00a85`

Version 0.8.0 is an as-built documentation update, not a claim that
v0.7.5 was re-approved or that v0.8.0 has received a separate formal
approval.

### Status vocabulary

  -----------------------------------------------------------------------
  Label                               Meaning
  ----------------------------------- -----------------------------------
  Implemented                         Corresponding code is present in
                                      the inspected repository.

  Verified                            A specific test, build, API check,
                                      or demo is recorded as successful.

  Partial                             Some functionality exists, but full
                                      planned scope or evidence is
                                      incomplete.

  Pending                             Not confirmed as complete at the
                                      checkpoint.

  Historical                          Earlier approved decision, plan, or
                                      result retained for traceability.
  -----------------------------------------------------------------------

## 2. Product purpose and boundary

Fixora is a student capstone prototype for coordinating everyday
errands by connecting customers with service providers. It combines: 1.
A conversational assistant for structuring task requests. 2. Explainable
provider ranking (F2). 3. Joint provider assignment and route scheduling
(F3). 4. Customer, provider, and administrator workflows for onboarding,
matching, booking, and status updates. 5. A reproducible simulator and
experiment suite for evaluating matching and scheduling methods.

Fixora is a technical prototype and applied study. Synthetic
simulation results do not establish real-world demand, commercial
viability, or guaranteed field performance.

### User roles

-   **Customer:** registers, submits tasks, views task/matching
    information, and follows booking status.
-   **Provider:** registers, supplies profile/skills/availability
    information, reviews bookings, and updates booking progress.
-   **Admin:** reviews provider onboarding/identity information, manages
    operational records, views dashboard/analytics information, and
    accesses matching runs.

### Scope boundaries

The current implementation includes role-based workflows, provider
onboarding and approval, task and booking management, matching
integration, assistant functionality, notification-device registration,
and booking-location tracking.

Do not represent the following as fully implemented without separate
evidence: payment processing, real-world background checks,
production-grade live road routing/traffic optimisation, native mobile
applications, guaranteed provider acceptance behaviour, or
commercial-scale performance. Provider approval is an application review
workflow, not a background check.

## 3. System context and architecture style

Fixora uses a **modular monolith**: one FastAPI backend with separated
API, service, algorithm, authentication, database, and simulator
modules, plus a separate React frontend.

``` text
Customer / Provider / Admin
          |
          v
React + TypeScript + Vite frontend
          | API requests / Bearer token
          v
FastAPI application
  ├── API routes + Pydantic schemas
  ├── Authentication + role dependencies
  ├── Application services
  │     ├── assistant and task extraction
  │     ├── provider onboarding and availability
  │     ├── matching and booking lifecycle
  │     ├── location tracking and notifications
  │     └── provider/admin operations
  ├── Algorithms
  │     ├── F2 provider scoring
  │     ├── F3 route insertion and joint solver
  │     ├── objective evaluation and feasibility
  │     └── baselines and exact small-instance reference
  └── SQLAlchemy database models
          |
          v
    PostgreSQL (Neon in recorded project setup)

External integrations: Groq API; Firebase Admin
Offline evaluation: simulator + experiment runners + metrics
```

### Architectural principles

-   API routes handle HTTP contracts and delegate application work to
    services.
-   Services coordinate business rules, persistence, algorithms, and
    external integrations.
-   Algorithm modules separate scoring/scheduling logic from HTTP
    handling.
-   The simulator provides reproducible synthetic-instance generation
    and evaluation.
-   SQLAlchemy models and Alembic migrations manage persistence/schema
    evolution.
-   External AI output is untrusted and must be validated before
    affecting application state.
-   Authentication uses password hashing and signed tokens; routes use
    role-oriented dependencies.
-   This is a prototype modular monolith, not a distributed microservice
    architecture.

## 4. Technology stack

Versions are taken from the provided `pyproject.toml` and
`frontend/package.json` at the review checkpoint. Dependency ranges
remain ranges where the manifests use ranges.

### Backend

  -----------------------------------------------------------------------------
  Area                     Technology                   Role
  ------------------------ ---------------------------- -----------------------
  Language                 Python `>=3.14,<3.15`        Backend and algorithms

  API                      FastAPI `0.162.0`            HTTP API

  Validation               Pydantic `2.14.2`            Request/response
                                                        validation

  ASGI server              Uvicorn `0.54.0`             Application server

  ORM                      SQLAlchemy `2.1.8`           Database
                                                        mapping/queries

  Migrations               Alembic `1.20.1`             Schema migrations

  PostgreSQL drivers       `psycopg[binary] 3.3.8`,     PostgreSQL connectivity
                           `psycopg2-binary 2.9.13`

  AI provider              `groq>=1.7.0`                LLM API integration

  Numerical/optimisation   NumPy `2.5.4`, SciPy         Numerical and solver
                           `1.18.1`                     support

  Authentication           `argon2-cffi 25.1.0`,        Password hashing and
                           `PyJWT 2.15.1`               JWT

  Notifications            `firebase-admin>=6.5.0`      Firebase integration

  Configuration            `python-dotenv 1.2.4`        Environment
                                                        configuration

  Upload support           `python-multipart>=0.0.33`   Multipart/form uploads

  Testing/lint             pytest `9.2.0`, Ruff         Tests and static checks
                           `0.17.3`

  Packaging                uv build backend             Python packaging
  -----------------------------------------------------------------------------

`streamlit>=1.67.0` is listed in backend dependencies. Its presence in
the manifest alone does not establish that it is an active user-facing
interface.

### Frontend

  -----------------------------------------------------------------------
  Area                    Technology              Role
  ----------------------- ----------------------- -----------------------
  Language                TypeScript `~6.0.3`     Frontend application

  UI framework            React / React DOM       Component UI
                          `^19.3.1`

  Build tool              Vite `^8.3.6`           Development and
                                                  production build

  UI components           Material UI `^9.5.0`    UI components

  Styling                 Emotion React / Styled  MUI styling

  3D visuals              Three.js `^0.187.0`,    3D components
                          React Three Fiber
                          `^9.8.2`, Drei
                          `^10.7.9`

  Mapping                 Leaflet `^1.9.4`, React Map/location UI
                          Leaflet `^5.0.0`

  Icons                   lucide-react `^1.74.0`, Icons
                          MUI icons

  Motion                  motion `^14.14.0`       UI motion

  Quality                 ESLint `^10.14.0`,      Linting/type checks
                          TypeScript ESLint
  -----------------------------------------------------------------------

### Configuration and secrets

The repository contains `.env.example` and `.env.feature-batch.example`.
Real credentials must remain outside tracked source files. The recorded
6 December checklist still calls for a final `.env.example` and
committed-secret review; this document does not mark that check
complete.

## 5. Backend architecture

Backend source root: `src/fixora/`.

### Application entry point

`src/fixora/main.py` exposes the FastAPI application and a
health-check endpoint. API routers are grouped by domain under
`src/fixora/api/routes/`; request and response contracts are defined
in API schema modules.

### API route domains

  -----------------------------------------------------------------------
  Route module                        Observed responsibilities
  ----------------------------------- -----------------------------------
  `auth.py`                           Registration, login, token

  `users.py`                          Current-user retrieval and profile
                                      update

  `assistant.py`                      Assistant requests

  `tasks.py`                          Task retrieval and creation

  `matching.py`                       Matching execution and run
                                      retrieval

  `bookings.py`                       Booking operations and retrieval

  `booking_lifecycle.py`              Booking lifecycle transitions

  `providers.py`                      Provider registration

  `provider_availability.py`          Availability
                                      retrieval/update/deletion

  `provider_identity.py`              Identity-document submission

  `provider_skills.py`                Provider skill operations

  `admin.py`                          Admin dashboard, users, providers,
                                      tasks, matching runs, analytics,
                                      review operations

  `notifications.py`                  Device-token registration/deletion

  `tracking.py`                       Booking location update/retrieval
  -----------------------------------------------------------------------

This inventory is based on route decorators inspected during review.
Exact endpoint payloads and all permission rules should be taken from
the route/schema implementation when preparing a full API reference.

### Application services

The service layer includes assistant category/conversation/task/time
services, Groq client integration, task/category services, provider
registration/approval/availability/skills services, matching
orchestration, booking lifecycle/status/response services,
identity-document handling, location tracking, Firebase notification
service, and simulator adapter.

## 6. Matching and scheduling architecture

F2 and F3 are deterministic application algorithms, not LLMs. The LLM
supports language-facing task intake; it does not replace scoring or
route optimisation.

### F2 --- explainable provider ranking

The inspected `src/fixora/algorithms/f2.py` contains: - Skill score -
Proximity score - Availability score - Rating score - Workload score -
`_calculate_score(...)` - `evaluate_f2(...)`

The historical approved design records these initial weights:

  Component        Initial weight
  -------------- ----------------
  Skill                      0.20
  Proximity                  0.20
  Availability               0.25
  Rating                     0.20
  Workload                   0.15

These are hand-set initial weights, not universally optimal values.
Sensitivity analysis remains a limitation.

The 12 November F2 evaluation record reports 25 tasks, 5 providers, 30
reproducible seeds, and comparisons with Random, Nearest, and
Highest-rated baselines. Mean assignment rate: F2 92.80%, Random 90.53%,
Nearest 91.07%, Highest-rated 89.73%. F2 had the highest assignment rate
and lowest workload Gini; Nearest had lower mean travel in that selected
scenario. These are scenario-specific simulator findings.

### F3 --- joint assignment and route scheduling

Inspected source modules:

  -----------------------------------------------------------------------
  Module                              Observed implementation surface
  ----------------------------------- -----------------------------------
  `f3.py`                             `ScheduledVisit`, `RouteState`,
                                      `InsertionCheck`, route-state
                                      construction, insertion
                                      feasibility, task insertion

  `f3_objective.py`                   Objective normalizers/breakdown,
                                      provider-fit, travel/eligibility
                                      helpers, normalizer computation,
                                      objective evaluation

  `f3_solver.py`                      Solver result/explanation
                                      structures, option generation,
                                      route validation, local search,
                                      explanation construction,
                                      `solve_f3(...)`

  `f3_evaluator.py`                   F3 evaluation entry point

  `f3_baselines.py`, `b1.py`,         Baseline modules
  `b2.py`, `b3.py`

  `tier_a.py`                         Exact small-instance reference
                                      method
  -----------------------------------------------------------------------

The inspected `_local_search(...)` code explores: - Reinsertion of
unassigned tasks into feasible route positions. - Relocation of a task
to another position/provider route. - Swapping tasks between different
provider routes. - Objective comparison and acceptance of improving
candidates until the time budget expires or no improving move is found.

The inspected function inventory does not show a named regret-2
function. This as-built document therefore does **not** claim regret-2
construction is implemented. The original design's proposed regret
insertion remains a design-history item unless source verification
establishes otherwise.

F3 is a heuristic. The recorded Tier A comparison matched the exact
objective pair in 6 of 10 tested 7-task/3-provider cases. It is not
guaranteed to find the global optimum.

### Matching orchestration and persistence

`src/fixora/services/matching_service.py` includes functions for: -
Running F2 and F3 matching. - Saving algorithm-run records. - Creating
booking records and marking tasks matched. - Persisting F2 and F3
bookings. - Calculating F2/F3 metrics. - Building F2/F3 result
summaries. - Executing matching workflows.

The service layer orchestrates the algorithm call and application
persistence.

### F3 research results and limitations

The progress record reports: - **High load:** 25 tasks / 5 providers /
30 paired seeds. F3 achieved a better lexicographic objective on 28/30
seeds; mean travel was approximately 20.3% lower and mean unassigned
tasks approximately 1.10 lower than B3. - **Low load:** 8 tasks / 5
providers / 30 paired seeds. Both methods assigned all tasks; F3 used
51.7 fewer travel minutes on average. - **H3:** mismatch weights 0.5 and
1.0 compared on identical high-load instances. Mean provider fit
improved, but no overall objective improvement was established. - **Tier
A:** 7 tasks / 3 providers / 10 seeds; F3 matched the exact objective
pair in 6 cases. - Statistical close-out: paired bootstrap percentile
confidence intervals (5,000 resamples), Cohen's dz, and two-sided
Wilcoxon signed-rank tests are recorded in `results/f3_closeout.json`.

Statistical limitations: - No multiple-comparison correction was
applied. - Wilcoxon tests exclude zero paired differences; non-zero
sample counts differ by metric. - Bootstrap intervals are percentile
intervals, not BCa intervals. - Results apply to selected scenarios and
tested seeds. - Statistical significance is not practical importance or
generalisation. - Changing mismatch weight changes the objective
definition; J_rest values across such variants are not directly
comparable as if the objective were unchanged. - H2 predicted a low-load
tie; the observed result favoured F3, so the tie hypothesis was not
supported.

## 7. Database architecture

The database layer is implemented under `src/fixora/database/` using
SQLAlchemy models.

  Model                        Purpose inferred from model name and inspected foreign keys
  ---------------------------- -------------------------------------------------------------
  `User`                       Account and role identity
  `Provider`                   Provider profile linked to a user
  `ProviderSkill`              Provider-to-service-category skill link
  `ProviderAvailability`       Provider availability
  `ServiceCategory`            Service catalogue
  `Task`                       Customer task
  `Booking`                    Provider assignment/booking
  `BookingEvent`               Booking event history
  `BookingLocation`            Booking location updates
  `ProviderIdentityDocument`   Provider identity-document metadata
  `AssistantConversation`      Assistant conversation persistence
  `LLMCall`                    LLM call record
  `AlgorithmRun`               Matching/algorithm execution record
  `DeviceToken`                Notification device token

`Base` is the SQLAlchemy declarative base, not an application entity.
`enums.py` defines `UserRole`, `PreferredLanguage`, `AssistantIntent`,
`ProviderVerificationStatus`, and `DataSource`.

### Observed foreign-key relationships

-   Provider → User (`providers.user_id` → `users.id`).
-   Task → User and ServiceCategory.
-   ProviderSkill → Provider and ServiceCategory.
-   ProviderAvailability → Provider.
-   Booking → Task and Provider.
-   BookingEvent → Booking and User.
-   BookingLocation → Booking and Provider.
-   ProviderIdentityDocument → Provider and optional reviewer User.
-   AssistantConversation → User.
-   LLMCall → Task.
-   DeviceToken → User.

Some foreign keys explicitly specify `ON DELETE CASCADE`; do not
generalise that behaviour to every relationship.

The repository contains Alembic configuration and `migrations/`. A
previously recorded migration
`929caac267cd_add_service_category_recommendation_` added `description`
and `keywords` columns to service categories. The full deployed schema,
constraints, indexes, and migration head should be checked against the
target database before production deployment. This is a source-level
model inventory, not a live database introspection dump.

## 8. Assistant and external integrations

### Conversational assistant

Assistant modules include category recognition/recommendation,
conversation persistence, task detail extraction/task creation,
time-expression handling, and Groq client integration. The assistant
participates in task intake. Model output must be validated and handled
by deterministic application code before persistence.

Exact prompt text, extraction schema, fallback coverage, supported
languages, and accuracy should be checked from the current
service/schema code before making detailed performance claims.

### Notifications

The backend contains a Firebase notification service and notification
APIs for device-token registration/deletion. Their presence does not
prove delivery reliability or successful push delivery on every device.

### Location and mapping

The backend contains booking location update/retrieval routes and a
location tracking service. The frontend manifest includes Leaflet and
React Leaflet, and frontend source includes `LocationPicker.tsx`. This
establishes mapping/location components, not road-network routing or
live traffic optimisation.

### Visual components

Unused standalone orb and service 3D components were removed because no
live screen imported them. They are not part of the current user-facing
workflow. The removed Virtual Office feature is not part of the current
architecture baseline and must not be reintroduced as an active feature.
The current production build splits map code into its own chunk; unused
3D libraries and their vendor chunk are no longer shipped.

## 9. Frontend architecture

The frontend is a Vite React TypeScript application under `frontend/`.

Inspected source includes `App.tsx`, `main.tsx`, `api.ts`, `AuthScreen.tsx`,
`ProviderDashboard.tsx`, `LocationPicker.tsx`, and CSS for application,
authentication, and global styling.

The frontend represents customer, provider, and admin workflows. The API
client includes authentication, assistant/task, booking, matching,
provider availability, and admin operations. Token handling observed
during review uses `sessionStorage` and Bearer authorization headers.
Browser session storage is accessible to scripts executing in the same
origin; review XSS exposure before describing the authentication design
as production hardened.

## 10. Security and privacy baseline

The project includes Argon2 password hashing, JWT handling,
role-oriented route dependencies, environment-based configuration, and
provider identity-document workflows.

Continued-development requirements: - Never commit API keys, database
credentials, Firebase service-account secrets, or signing secrets. -
Keep `.env` excluded from Git; use empty placeholders in example
files. - Verify role access for customer, provider, and admin
endpoints. - Treat assistant input and model output as untrusted. -
Restrict identity-document contents to authorised review workflows. -
Limit location data to what the booking workflow needs. - Before a
real-user pilot, conduct privacy/legal review and obtain appropriate
consent. - Review token storage and XSS exposure.

The recorded 6 December checklist still includes a final
secrets/configuration review; it is not marked complete here.

## 11. Testing, build, and demonstration evidence

### Recorded automated verification --- 6 December 2026

  Check                       Result
  --------------------------- ---------------
  Backend pytest suite        390 passed
  Test execution time         58.10 seconds
  Frontend TypeScript build   Passed
  Vite production build       Successful
  Git working tree            Clean
  GitHub synchronization      Up to date
  Branch                      `main`
  Commit                      `8268ff0`

These are recorded checkpoint results and should be rerun after code
changes.

### Recorded end-to-end demonstration

The progress record reports a complete booking workflow on 6 December
2026:

  Field              Demonstration value
  ------------------ ---------------------
  Customer           SRK
  Provider           Anam
  Service category   Personal Errands
  Location           Colaba, Mumbai
  Planning date      7 December 2026
  Scheduled time     10:00 AM
  Duration           60 minutes

Recorded F3 response: 1 total task, 1 assigned, 0 unassigned, 100%
assignment rate, 1 travel minute, and 1 booking.

The provider accepted the booking, moved it to "On the way," and
completed it. The Provider Workspace showed one completed booking, zero
awaiting response, and zero accepted. The customer dashboard reflected
the matched task.

This demonstrates the selected scenario only; it is not a guarantee for
every provider, task, route, or load.

### Known frontend warning

The production build succeeded. Vite warned that some generated
JavaScript chunks exceeded 500 kB after minification. Code splitting and
bundle optimisation are possible improvements, not blockers to the
recorded successful build.

## 12. Research claim boundaries

Detailed experiment outputs remain in: - `results/f2_evaluation.json` -
`results/f3_evaluation.json` - `results/f3_closeout.json` - Tier A
benchmark outputs under `results/` and `benchmarks/`

The simulator uses synthetic data and fixed seeds. Results apply to the
stated parameterisation, selected loads, and tested seeds. They must not
be presented as real-world marketplace outcomes.

Permitted framing: an applied, reproducible study of
workforce-scheduling-style joint matching and scheduling adapted to a
consumer errand marketplace, with explainable assignments and a
language-model front end, evaluated against decoupled baselines. Do not
claim an original or first-of-its-kind algorithm without a systematic
literature review.

## 13. Known limitations and future work

### Research limitations

-   F2 weights are hand-set; sensitivity analysis remains deferred.
-   F2 explanation checks establish score-component consistency, not
    broad semantic faithfulness.
-   Provider acceptance/cancellation behaviour is not simulated.
-   F3 experiments cover selected low/high-load operating points, not a
    full sensitivity grid.
-   F3 is a heuristic and does not guarantee exact optimality.
-   H2's expected low-load tie was not observed.
-   H3 does not establish an overall objective improvement from
    increasing mismatch weight.
-   No multiple-comparison correction was applied in supplementary
    statistical analysis.
-   Synthetic data does not establish real-world demand or operational
    performance.
-   Errand workflows and travel calculations use the simplifications
    documented in the original design.

### Submission follow-ups recorded on 6 December

-   Review and update the public README.
-   Verify `.env.example` and ensure no real credentials are committed.
-   Verify Docker Compose configuration and setup instructions.
-   Capture final application screenshots.
-   Prepare the final demonstration video.
-   Review presentation and submission materials.
-   Confirm the final GitHub repository state.

Other possible improvements: optimise frontend bundle splitting; review
token storage/security; rerun tests/build after code changes; verify
Firebase notification delivery and external-service configuration in the
intended demo environment.

## 14. Viva-ready architecture summary

**Why a modular monolith?** It keeps deployment and debugging manageable
for a student capstone while maintaining boundaries between API,
services, algorithms, and persistence.

**Why is the LLM not the matching algorithm?** The LLM helps interpret
natural-language requests. F2 and F3 use explicit scoring, feasibility,
and optimisation logic that can be tested reproducibly.

**F2 versus F3?** F2 ranks eligible providers for a task. F3 jointly
assigns tasks to providers and constructs provider routes/schedules.

**How does F3 improve a solution?** The inspected solver contains
local-search moves for unassigned-task insertion, relocation, and
cross-route swaps, with route validation and objective comparison.

**Does F3 guarantee optimality?** No. It is a heuristic. The recorded
exact comparison matched the Tier A objective pair in 6/10 small tested
cases.

**What was demonstrated end to end?** One recorded customer task was
matched through F3, booked by a provider, accepted, moved to "On the
way," and completed, with dashboard updates.

**Main limitations?** Synthetic scenarios, selected loads/seeds,
hand-set F2 weights, no simulated provider acceptance/cancellation
behaviour, heuristic non-optimality, and incomplete final submission
checks.

## Appendix A. Reviewed repository map

``` text
Fixora/
├── src/fixora/
│   ├── main.py
│   ├── algorithms/
│   │   ├── f2.py
│   │   ├── f2_baselines.py
│   │   ├── f3.py
│   │   ├── f3_evaluator.py
│   │   ├── f3_objective.py
│   │   ├── f3_solver.py
│   │   ├── b1.py
│   │   ├── b2.py
│   │   ├── b3.py
│   │   ├── tier_a.py
│   │   └── feasibility.py
│   ├── api/routes/
│   ├── auth/
│   ├── database/
│   ├── services/
│   └── simulator/
├── frontend/src/
├── migrations/
├── benchmarks/
├── results/
├── scripts/
├── tests/
├── pyproject.toml
├── uv.lock
├── alembic.ini
├── Architecture.md
├── PROGRESS.md
└── README.md
```

This is a reviewed subset, not an exhaustive listing.

## Appendix B. Evidence used

-   Original `Architecture v0.7.5`, including its formal approval record
    and historical decisions.
-   `PROGRESS.md`, including F2/F3 experiments, statistical close-out,
    December 6 implementation status, end-to-end demonstration,
    test/build results, and pending submission checks.
-   `pyproject.toml` and `frontend/package.json`.
-   Inspected source inventories under `src/fixora/algorithms/`,
    `api/routes/`, `database/`, `services/`, and `frontend/src/`.
-   Function declarations in `f2.py`, `f3.py`, `f3_objective.py`,
    `f3_solver.py`, and `matching_service.py`.
-   Foreign-key declarations in database model files.

Where this evidence does not establish runtime behaviour or a complete
security/deployment property, the document uses qualified wording.

---

# Architecture v0.8.1 — Implementation Update

**Update date:** 13 December 2026  
**Status:** Implementation update; production deployment pending  
**Previous baseline:** Architecture v0.8.0

> This section records changes verified after the 6 December 2026
> architecture checkpoint. It supplements the existing as-built
> architecture and does not replace historical research results,
> architecture approval records, or previous implementation evidence.

## 1. Latest Backend Architecture Update

### FastAPI Application Lifecycle

The application startup and shutdown management in
`src/fixora/main.py` has been migrated from deprecated FastAPI
`@app.on_event` handlers to the modern lifespan mechanism.

The lifespan handler manages the following operations:

**Application startup**
- Synchronizes the Fixora service category catalogue.
- Starts the background provider offer-expiry worker.

**Application shutdown**
- Cancels the background offer-expiry worker.
- Awaits cancellation safely.
- Clears the worker task reference.

The existing application startup and shutdown responsibilities have
been preserved.

### Backend Verification

| Verification | Latest result |
|---|---|
| Backend automated tests | 392 passed |
| Test failures | 0 |
| Deprecation warnings | 0 |
| Python compilation | Successful |
| FastAPI lifespan migration | Successful |

Test execution time: 86.37 seconds.

These results refer to the local verification run on 13 December 2026.

## 2. Frontend Production Build Update

The React, TypeScript and Vite frontend completed a successful production
build.

| Verification | Result |
|---|---|
| TypeScript compilation | Successful |
| Vite production build | Successful |
| Modules transformed | 2,210 |
| Build time | 3.80 seconds |

Generated production assets include the application bundle and a
separate map vendor bundle.

This verifies the local production build, not a deployed production
environment.

## 3. Pricing and Receipt Architecture

The customer-facing receipt displays a service charge, discount,
GST calculation and total payable amount.

Example of the visually verified receipt:

| Component | Amount |
|---|---:|
| Service charge | ₹1,200.00 |
| Discount | ₹0.00 |
| GST (18%) | ₹216.00 |
| Total payable | ₹1,416.00 |

Calculation:

Service charge + GST = Total payable.

The provider-entered service charge is the base amount. GST is calculated
for the customer-facing receipt.

The demonstrated receipt is labelled as a demo receipt and not a tax
invoice. The receipt display and GST calculation have been visually
verified.

**Outstanding verification:** A fresh end-to-end booking must confirm
that the provider-entered base amount persists correctly in the database
and that the customer receipt reflects the same base amount with GST
applied exactly once.

## 4. Booking and Provider Selection Verification

The customer booking interface and provider-selection workflow were
examined during the latest verification session.

The customer bookings API was observed responding successfully.
However, the inspected response did not establish that the newly created
booking had the expected `waiting_customer_choice` status.

The provider-selection workflow therefore remains subject to
end-to-end verification.

No claim of complete production-ready provider matching is made from
this inspection alone.

## 5. Production Deployment Architecture — Pending

The intended production deployment consists of:

- React/Vite frontend hosted on a public cloud platform.
- FastAPI backend hosted on a public cloud platform.
- Hosted PostgreSQL database using the existing configured database
  infrastructure.
- HTTPS communication between frontend and backend.
- Production API base URL configuration.
- Restricted CORS configuration for the deployed frontend origin.
- Secure hosting-platform environment variables.

The deployment must preserve the existing modular monolith architecture.
No new application services or feature modules are required for this
deployment objective.

### Production configuration requirements

| Configuration | Purpose |
|---|---|
| DATABASE_URL | Hosted PostgreSQL connection |
| GROQ_API_KEY | AI integration, when enabled |
| FIXORA_ADMIN_SETUP_CODE | Initial administrator setup, when enabled |
| Frontend API base URL | Production backend address |
| CORS origins | Allowed frontend origins |
| HTTPS | Secure production communication |

All private credentials must remain outside Git-tracked source files.

### Deployment status

| Component | Status |
|---|---|
| Local backend verification | Successful |
| Local frontend production build | Successful |
| GitHub production repository setup | Pending |
| Backend cloud deployment | Pending |
| Frontend cloud deployment | Pending |
| Hosted database connectivity verification | Pending |
| Production HTTPS verification | Pending |
| Public mobile access verification | Pending |

Production URLs will be recorded after successful deployment:

- Frontend URL: Pending
- Backend API URL: Pending
- API documentation URL: Pending

## 6. Mobile Access Architecture

The application is intended to be accessible through a mobile browser
without requiring the development laptop to remain switched on.

This requires both frontend and backend to be deployed and reachable
through public hosting.

The following workflows must be verified after deployment:

1. Customer login from a mobile device.
2. Customer service request creation.
3. Provider login from a separate mobile device.
4. Provider booking acceptance and status updates.
5. Admin dashboard access from another device.
6. Shared booking data and real-time updates across devices.

Local Vite Network URL access is a development/demo arrangement and
requires the host computer and backend to remain running. It is not a
substitute for cloud deployment.

## 7. Security and Deployment Considerations

Before publishing the repository and deploying the application:

- Review `.env` and all secret/configuration files.
- Ensure real API keys and database credentials are not committed.
- Verify `.gitignore` coverage.
- Configure production CORS origins.
- Configure production database credentials securely.
- Use HTTPS for public application endpoints.
- Verify role-based access for Customer, Provider and Admin.
- Keep administrator setup credentials private.

The latest local test and build results do not constitute a complete
production security audit.

## 8. Updated Architecture Scope

The existing architecture remains a modular monolith consisting of:

- React and TypeScript frontend.
- FastAPI backend.
- SQLAlchemy database layer.
- PostgreSQL persistence.
- F2 and F3 matching algorithms.
- AI-assisted task intake.
- Provider management and booking lifecycle services.
- Simulator and reproducible experimentation framework.

No architectural redesign or additional feature modules are planned
during the final submission phase.

The remaining scope is restricted to:

1. Fresh booking and final amount verification.
2. GitHub repository setup and secure source synchronization.
3. Backend and frontend cloud deployment.
4. Production database and environment configuration.
5. Multi-device mobile verification.

## 9. Latest Architecture Verification Summary

| Area | Status |
|---|---|
| Backend tests | 392 passed |
| FastAPI lifespan migration | Verified |
| Python compilation | Verified |
| Frontend TypeScript build | Successful |
| Frontend production build | Successful |
| GST receipt calculation display | Visually verified |
| Fresh final amount database persistence | Pending |
| Fresh provider-selection workflow | Pending |
| Production cloud deployment | Pending |
| Laptop-independent mobile access | Pending |

**Architecture v0.8.1 is an implementation and verification update.
It is not a separate formal architecture approval or a declaration
that production deployment has been completed.**

