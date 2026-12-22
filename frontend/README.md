# CareerTwin AI — Frontend

React 19 + TypeScript + Vite web application for the CareerTwin AI multi-agent career simulation platform.

## Tech Stack

- **Framework:** React 19 + TypeScript (`strict` mode via `tsc -b`)
- **Build Tool:** Vite 8 (`vite.config.ts` proxies `/api` to the FastAPI backend)
- **Routing:** React Router (`createBrowserRouter` with lazy-loaded feature routes)
- **Data Fetching:** TanStack React Query + Axios (`src/services/api/client.ts`)
- **Forms & Validation:** React Hook Form + Zod
- **Styling:** Tailwind CSS with custom CareerTwin design tokens (`src/index.css`)
- **Linting & E2E:** Oxlint (`npm run lint`) and Playwright (`npm run test:e2e`)

## Directory Structure

```text
frontend/
├── e2e/                     # Playwright end-to-end tests
├── public/                  # Static assets
├── src/
│   ├── app/router.tsx       # Route table & ProtectedRoute wrapper
│   ├── components/
│   │   ├── common/          # Badge, Button, Card, Input, Progress, Textarea
│   │   ├── feedback/        # Toast notification provider (Toaster)
│   │   └── layout/          # AppShell, Header, Sidebar
│   ├── features/
│   │   ├── ats/             # ATS Job Match against job descriptions
│   │   ├── auth/            # Landing, SignIn, SignUp, ForgotPassword, NotFound
│   │   ├── career-twin/     # Career Twin simulation & gap analysis
│   │   ├── company-research/# Company Match & interview loop research
│   │   ├── dashboard/       # Main career intelligence dashboard
│   │   ├── future-skills/   # Future skills & trend signals
│   │   ├── interviews/      # Studio, Config, Live Interview Room, Results
│   │   ├── onboarding/      # Career Goals, Profile, Resume Import, Review
│   │   ├── project-audit/   # GitHub repository & portfolio auditing
│   │   ├── reports/         # Report Library & Career Report Detail
│   │   ├── resume/          # Resume Intelligence upload & full breakdown
│   │   ├── roadmap/         # Time-boxed learning roadmap
│   │   └── settings/        # Profile, Privacy & Data, General settings
│   ├── hooks/
│   │   ├── useAuth.tsx      # JWT authentication context & session lifecycle
│   │   └── useSessionContext.ts # Active CareerTwin session_id persistence
│   ├── services/api/        # Typed Axios client for /api/v1
│   └── types/api.ts         # TypeScript contracts mirroring FastAPI schemas
├── index.html
├── package.json
└── vite.config.ts
```

## Quick Start

```bash
cd frontend
npm ci
npm run dev
```

Vite serves the application at `http://localhost:3000` and proxies `/api` requests to `http://localhost:8000` by default.

### Environment Variables

| Variable | Default | Purpose |
| --- | --- | --- |
| `VITE_API_PROXY_TARGET` | `http://localhost:8000` | Backend URL for Vite dev-server `/api` proxy |
| `VITE_API_BASE_URL` | `/api/v1` | Base URL used by the Axios API client |

## Available Scripts

| Command | Purpose |
| --- | --- |
| `npm run dev` | Start Vite development server on port 3000 |
| `npm run build` | Type-check (`tsc -b`) and build production bundle (`dist/`) |
| `npm run preview` | Preview the production build locally |
| `npm run lint` | Run Oxlint across `src/` |
| `npm run test:e2e` | Run Playwright E2E suite against an isolated API + Vite server |
