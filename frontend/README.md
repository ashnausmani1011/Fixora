# Fixora — Har Kaam, Ek App

Fixora is the customer, provider, and admin web app, built with React, TypeScript, and Vite.

## Prerequisites

- Node.js 24
- npm
- Fixora backend running locally

## Installation

From the project root:

```powershell
cd frontend
npm ci
```

## Environment Configuration

The frontend uses Vite's same-origin `/api` proxy to reach the backend on port `8000`. The local `frontend/.env.local` should contain:

```env
VITE_API_BASE_URL=/api
```

Keep local environment files private. Do not commit secrets.

## Run Development Server

```powershell
npm run dev
```

Open the local URL printed by Vite, normally `http://localhost:5173`.
Vite also prints a Network URL. Open that URL from a phone on the same Wi-Fi
to use Fixora on mobile; allow Node.js through Windows Firewall on private
networks if Windows asks.

## Available Scripts

| Command | Purpose |
|---|---|
| `npm run dev` | Start the Vite development server |
| `npm run build` | Run TypeScript checks and create a production build |
| `npm run lint` | Run ESLint |
| `npm run preview` | Preview the production build locally |

## Backend

The frontend communicates with the FastAPI backend through the `/api` proxy.
Start the backend separately on port `8000` before using API-dependent features.
The proxy avoids hard-coded `localhost` addresses in the browser, so the same
build can work from another device on the local network. Access from unrelated
networks requires deploying the frontend and API to public HTTPS hosting.

## Docker

For the complete application using Docker Compose, refer to the root project README.
