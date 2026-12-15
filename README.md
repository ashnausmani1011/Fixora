# Fixora — Har Kaam, Ek App

**Anything, Done For You.**

Fixora is an AI-powered personal assistance and service-booking platform that helps customers create service requests, discover suitable providers, and manage bookings through an intelligent workflow.

Customers can choose from available service categories or describe their requirements in natural language. The platform assists with understanding requests, collecting task details, recommending service categories, matching providers, and managing bookings.

Fixora also includes a reproducible simulation and experimentation system to evaluate task allocation performance using matching algorithms and measurable metrics.

---

## Key Features

### 1. User Management and Authentication
- Customer, Provider, and Admin roles.
- User registration and login.
- Role-based access control.
- Protected dashboards for different user roles.

### 2. AI-Assisted Task Creation
- Conversational AI assistant for service requests.
- Natural-language task requirement collection.
- Service category recommendations.
- Task creation and management.
- Photo-assisted service diagnosis.

### 3. Provider Management
- Provider registration and profile creation.
- Admin verification and approval.
- Provider skills and experience management.
- Weekly availability scheduling.
- Service radius and location configuration.

### 4. Intelligent Task Matching
- F2 and F3 matching algorithms.
- Provider and task feasibility evaluation.
- Geographic distance calculations.
- Travel-time calculations.
- Provider skill and availability checks.
- Matching performance metrics.

### 5. Booking Management
- Booking generation after successful matching.
- Provider booking acceptance.
- Customer and provider booking dashboards.
- Booking lifecycle tracking:
  - Matched
  - Accepted
  - On the way
  - Arrived
  - In progress
  - Completed
- Booking status updates and notifications.
- Service cost recording and customer receipt generation.

### 6. Location and Tracking
- Map-based location selection.
- Provider and customer location support.
- Booking tracking.
- Geographic provider matching.

### 7. Pricing and Billing
- Service charge recording.
- Discount calculation.
- GST calculation.
- Customer receipt with price breakdown.
- Demo payment flow.

### 8. Simulation and Experimentation
- Reproducible synthetic customer, provider, and task generation.
- Fixed random seeds for repeatable experiments.
- Assignment performance evaluation.
- Travel-time and workload metrics.
- Algorithm comparison and feasibility testing.

---

## Technology Stack

### Backend
- Python
- FastAPI
- Pydantic
- SQLAlchemy
- PostgreSQL
- Alembic
- NumPy
- SciPy

### Frontend
- React
- TypeScript
- Vite
- CSS
- Leaflet

### Database and Infrastructure
- PostgreSQL
- Neon PostgreSQL
- Docker
- Docker Compose

### Development and Testing
- pytest
- Ruff
- uv
- Git
- GitHub
- npm

---

## Project Structure

```text
Fixora/
|
|-- src/
|   |-- fixora/
|       |-- algorithms/
|       |-- api/
|       |   |-- routes/
|       |-- database/
|       |-- services/
|       |-- simulator/
|
|-- tests/
|
|-- frontend/
|   |-- src/
|   |-- public/
|   |-- package.json
|
|-- scripts/
|-- docker-compose.yml
|-- .env.example
|-- pyproject.toml
|-- uv.lock
|-- README.md
```

---

## Prerequisites

Install the following tools before running Fixora:

- Python 3.14 (as specified in the project configuration)
- Node.js and npm
- PostgreSQL or a configured Neon PostgreSQL database
- uv
- Git

---

## Installation and Setup

### 1. Clone the Repository

```bash
git clone https://github.com/ashnausmani1011/Fixora.git
cd Fixora
```

### 2. Configure Environment Variables

Create your local environment file using the example:

```powershell
Copy-Item .env.example .env
```

Configure the required values in `.env`, including the database connection and any required AI service credentials.

Never commit `.env` or private API keys to GitHub.

### 3. Backend Setup

Install backend dependencies:

```bash
uv sync
```

Run the required database migrations according to the project's migration configuration.

Seed the service category catalogue:

```powershell
uv run python scripts/seed_service_categories.py
```

Start the backend:

```bash
uv run python scripts/run_backend.py
```

Backend API:

```text
http://localhost:8000
```

Interactive API documentation:

```text
http://localhost:8000/docs
```

### 4. Frontend Setup

Open another terminal:

```bash
cd frontend
npm install
```

Configure the frontend API base URL.

For local development using the Vite proxy:

```env
VITE_API_BASE_URL=/api
```

Start the frontend:

```bash
npm run dev
```

Frontend:

```text
http://localhost:5173
```

---

## Mobile Access During Local Development

Fixora can be accessed from a mobile phone connected to the same Wi-Fi network as the development computer.

1. Start the backend on the computer.
2. Start the frontend using `npm run dev`.
3. Find the Network URL displayed by Vite.
4. Open that Network URL in the mobile browser.
5. If Windows Firewall prompts for permission, allow Node.js on private networks.

The backend must also be reachable from the mobile device, and the frontend API configuration must point to an address accessible from that device.

**Important:** Local network access requires the development computer to remain switched on.

For access without keeping the computer running, deploy the frontend and backend to public cloud hosting.

---

## Production Deployment

Fixora is intended to be deployed with separately hosted frontend and backend services.

A production deployment should include:

- A publicly accessible frontend.
- A continuously hosted backend API.
- A hosted PostgreSQL database.
- HTTPS for frontend and backend communication.
- Correct production API base URL.
- Backend CORS configuration for the deployed frontend domain.
- Environment variables configured securely on the hosting platform.

### Deployment Configuration

Before deployment, configure the following:

| Configuration | Purpose |
|---|---|
| DATABASE_URL | Hosted PostgreSQL connection |
| GROQ_API_KEY | AI service access, if required |
| FIXORA_ADMIN_SETUP_CODE | Initial administrator setup, if enabled |
| Frontend API URL | Production backend API address |
| CORS origins | Allow the deployed frontend domain |

Do not place backend secrets in frontend environment variables.

The deployed frontend and backend must both be available over HTTPS.

**Production deployment:** Fixora frontend and backend are hosted separately.

- Frontend: https://fixora-1-f23p.onrender.com
- Backend API: https://fixora-production-77879133.up.railway.app
- API Documentation: https://fixora-production-77879133.up.railway.app/docs

---

## Running with Docker

The project includes Docker Compose configuration for running application services.

Create the local environment file:

```powershell
Copy-Item .env.example .env
```

Configure the required database and AI service credentials in `.env`.

Start the services:

```bash
docker compose up --build
```

To stop the services:

```bash
docker compose down
```

Keep all credentials and private configuration files outside Git version control.

---

## Local Demo Mode

Fixora includes a local demo mode for classroom demonstrations when the hosted database is unavailable.

Run the backend in demo mode from PowerShell:

```powershell
$env:FIXORA_LOCAL_DEMO = "1"
uv run python scripts/run_backend.py
```

This mode uses a local SQLite database file named:

```text
fixora-demo.sqlite3
```

The local demo database allows multiple role accounts to share booking data when they connect to the same running backend.

Demo records remain on the local computer and do not automatically synchronize with the hosted Neon database.

---

## Live Classroom Demonstration

Fixora supports a three-device demonstration workflow:

### Device 1 — Customer
- Login as a customer.
- Create a service request.
- View matching providers.
- Make and track a booking.

### Device 2 — Provider
- Login as a provider.
- Receive the booking request.
- Accept the booking.
- Update the booking lifecycle.
- Record the service charge and complete the task.

### Device 3 — Admin
- Login as an administrator.
- View booking activity.
- Monitor provider and booking information.

All three devices must connect to the same backend and database for shared real-time booking updates.

See `LIVE_DEMO_UPDATE.md` for additional classroom demonstration instructions, if available in the repository.

---

## Testing and Quality Checks

### Run Backend Tests

```bash
uv run pytest
```

Alternatively, using the project virtual environment:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

### Run Ruff Checks

```bash
uv run ruff check .
```

### Build the Frontend

```bash
cd frontend
npm run build
```

### Latest Verification Results

| Test | Result |
|---|---|
| Backend automated tests | 392 passed |
| Backend test warnings | 0 |
| Python compilation | Successful |
| Frontend TypeScript build | Successful |
| Vite production build | Successful |

These are the latest locally verified results. Production deployment and live multi-device verification must be tested separately.

---

## Matching Algorithms

Fixora implements F2 and F3 matching approaches to evaluate and assign suitable service providers to customer requests.

The matching workflow considers:

- Provider skills and experience.
- Provider availability.
- Geographic distance.
- Service radius.
- Task requirements.
- Assignment feasibility.

### Performance Evaluation Metrics

- Total tasks.
- Assigned and unassigned tasks.
- Assignment rate.
- Total travel minutes.
- Total mismatch.
- Workload imbalance.

The simulation and experimentation system helps evaluate matching approaches using reproducible test scenarios.

---

## Successful End-to-End Workflow

The application workflow includes:

1. Customer creates a service request.
2. Provider registers on the platform.
3. Admin reviews and approves the provider.
4. Provider configures skills and availability.
5. Matching identifies suitable providers.
6. A booking is generated.
7. Provider accepts the booking.
8. Provider updates the task to On the way.
9. Provider completes the service.
10. Completion status is reflected in the relevant dashboards.
11. Customer can view the service cost breakdown and receipt.

---

## Security Notes

- Never commit `.env` files.
- Never publish API keys, passwords, database credentials, or private keys.
- Use HTTPS for production communication.
- Configure production CORS origins explicitly.
- Keep administrator setup codes private.
- Use secure production credentials.

---

## Repository

GitHub:

https://github.com/ashnausmani1011/Fixora

---

## Project Purpose

Fixora aims to make personal assistance and local service booking more accessible and efficient through AI-assisted task creation, intelligent provider recommendations, automated task allocation, geographic feasibility checks, and streamlined booking management.

The platform combines practical service management with algorithmic experimentation to evaluate and improve service-provider allocation.

---

**Fixora — Har Kaam, Ek App.**
