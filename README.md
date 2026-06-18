# CyberWissen CIAM Onboarding Flow

A production-hardened, full-stack implementation of the CyberWissen CIAM onboarding flow.

## Stack

- **Frontend:** React 18 + Vite + TypeScript (no Next.js), served in production by nginx
- **Backend:** Python + FastAPI (async), SQLAlchemy 2.0 (async) over SQLite/Postgres
- **API:** Versioned, validated, OpenAPI-documented, consistent response envelope
- **Domain:** CIAM customer onboarding workflow

## Production-readiness highlights

Security
- **Session-ownership tokens** — `POST /start` issues a signed, time-limited token bound to a single `onboarding_id`. Every subsequent step requires it, which closes the IDOR hole where any caller could mutate any workflow.
- **Admin API key** — operational endpoints (list, audit) require `X-Admin-Api-Key` (constant-time comparison).
- **Ordered state machine** — steps cannot be skipped, replayed, or run out of order.
- **PII encryption at rest** — identity document numbers are Fernet-encrypted; only a masked last-4 is retained in clear. PII is never echoed back in responses.
- **Strict input validation** — typed enums, regex (email, E.164 phone, ISO country, document formats), `extra="forbid"`, and request body-size limits.
- **Security headers** — CSP, `X-Frame-Options`, `X-Content-Type-Options`, `Referrer-Policy`, `Permissions-Policy`, HSTS (in production).
- **Rate limiting** — per-client fixed-window limits, stricter on `/start`.
- **Hardened CORS** — explicit origins/methods/headers (no wildcards in production).
- **Secret hygiene** — the app refuses to boot in `production` with default/weak `SECRET_KEY`/`ADMIN_API_KEY` or wildcard CORS.

Reliability & operability
- **Persistent storage** with an async repository layer (SQLite by default, Postgres via one env var).
- **Structured JSON logging** with request-scoped correlation IDs and per-request access logs.
- **Append-only audit trail** for identity/consent/access actions.
- **Global exception handlers** so every error returns the consistent envelope (no stack-trace leakage).
- **Liveness (`/health`) and readiness (`/health/ready`)** probes.
- **Hardened containers** — multi-stage builds, non-root users, healthchecks; gunicorn + uvicorn workers (backend), nginx (frontend).
- **CI** — lint + tests + image builds on every push/PR. **24 backend tests** cover the happy path, auth/IDOR, state machine, validation, and PII masking.

## Project structure

```txt
cyberwissen-ciam-onboarding/
  backend/
    app/
      api/v1/endpoints/   # onboarding + admin routes
      api/deps.py         # auth + DB-session dependencies
      core/               # config, security, crypto, logging, middleware, exceptions, rate_limit
      db/                 # async engine, session, declarative base
      models/             # SQLAlchemy ORM (Onboarding, AuditLog)
      repositories/       # data-access layer
      schemas/            # Pydantic request/response models + state machine
      services/           # business logic
      utils/
    tests/                # pytest (httpx async)
    requirements.txt / requirements-dev.txt
    Dockerfile / .env.example / ruff.toml / pytest.ini
  frontend/
    src/
      components/         # Stepper, StatusPanel, ErrorBoundary
      lib/                # typed API client + client-side validation
      types/
    Dockerfile / nginx.conf / .env.example
  docs/
  docker-compose.yml
  .env.example
  .github/workflows/ci.yml
```

## Quick start (Docker)

```bash
cp .env.example .env          # then edit secrets (see below)
docker compose up --build
```

- Frontend: <http://localhost:3000>
- Backend:  <http://localhost:8000>
- API docs: <http://localhost:8000/docs> (disabled automatically when `APP_ENV=production`)

The frontend container reverse-proxies `/api` to the backend, so the browser talks to a single origin (no CORS in the browser).

### Generating production secrets

```bash
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Set `APP_ENV=production`, a strong `SECRET_KEY` and `ADMIN_API_KEY`, and a real `CORS_ORIGINS` in `.env`. The backend will refuse to start in production with insecure defaults.

## Run backend locally

```bash
cd backend
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
uvicorn app.main:app --reload --port 8000
pytest            # run the test suite
ruff check app tests
```

## Run frontend locally

```bash
cd frontend
npm install
npm run dev       # http://localhost:3000 (talks to http://localhost:8000/api/v1)
npm run build     # typecheck + production build
```

## Authentication model

| Caller            | Credential                                   | Endpoints                                  |
| ----------------- | -------------------------------------------- | ------------------------------------------ |
| Onboarding client | `Authorization: Bearer <session_token>`      | all `/onboarding/{id}/...` step + status   |
| Operations/admin  | `X-Admin-Api-Key: <key>`                     | `/admin/onboarding`, `/admin/.../audit`    |

The session token is returned by `POST /api/v1/onboarding/start` and is bound to that workflow only.

## CIAM onboarding flow

1. Start onboarding → receive `onboarding_id` + `session_token`
2. Submit user profile (validated + persisted)
3. Verify identity (document encrypted at rest)
4. Capture consent (terms + privacy mandatory)
5. Configure MFA (destination validated per method)
6. Assign application access (`ACCESS_ASSIGNED`)
7. Review all submitted data (`GET /summary`)
8. Complete onboarding (`POST /complete` → `COMPLETED`)
9. Completion page → **Start New Onboarding** resets the flow

Steps are enforced in order on the backend (out-of-order calls return `409`
with step-specific guidance) and the frontend locks unreached steps, treating
backend status as the source of truth.

See [docs/api-design.md](docs/api-design.md) for the full API contract and [SECURITY.md](SECURITY.md) for the security posture and remaining production hardening (KMS, Alembic migrations, distributed rate limiting, real IDV/MFA providers).
