# Security Posture

This document summarizes the security controls implemented in this prototype and
the work required to take it fully to production.

## Implemented controls

### Authentication & authorization
- **Session-ownership tokens.** `POST /api/v1/onboarding/start` issues a signed,
  time-limited (`SESSION_TTL_SECONDS`) token bound to a single `onboarding_id`
  (`itsdangerous.URLSafeTimedSerializer`). All subsequent step/status calls require
  it via `Authorization: Bearer`. A token for workflow A cannot act on workflow B
  → **IDOR is prevented** (covered by `test_token_bound_to_owner_blocks_idor`).
- **Admin API key** (`X-Admin-Api-Key`) gates operational endpoints, compared with
  `secrets.compare_digest` (constant time).

### Data protection
- **PII encrypted at rest.** Identity document numbers are encrypted with Fernet
  (AES-128-CBC + HMAC). Only a masked last-4 is stored in clear.
- **No PII in responses or logs.** Step responses return only workflow status;
  admin summaries return masked email and last-4 only.

### Input handling
- Typed enums for `customer_type`, `source_system`, `document_type`, `mfa.method`.
- Regex validation: email, E.164 phone, ISO-3166 country, per-type document formats.
- `extra="forbid"` rejects unexpected fields (mass-assignment protection).
- Request body-size ceiling (`MAX_REQUEST_BODY_BYTES`) → HTTP 413.

### Transport & headers
- CSP (`default-src 'none'` for API; SPA-scoped policy on the frontend),
  `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, `Referrer-Policy`,
  `Permissions-Policy`, `Cross-Origin-Opener-Policy`, and HSTS in production.
- Explicit CORS allow-lists; wildcards rejected in production.
- Client-supplied `x-correlation-id` is validated before reuse (log-injection guard).

### Abuse & resilience
- Per-client fixed-window rate limiting, with a stricter rule for `POST /start`.
- Global exception handlers return the consistent envelope and never leak stack
  traces; full detail is logged server-side with the correlation ID.

### Workflow integrity
- Ordered state machine: steps cannot be skipped, reordered, or replayed (HTTP 409).
- Mandatory terms + privacy consent enforced server-side.
- Append-only audit trail (`audit_log`) for every state transition.

### Operational hygiene
- Refuses to boot in `APP_ENV=production` with default/short secrets or wildcard CORS.
- Containers run as non-root with healthchecks; secrets are injected via env, never baked.
- `.gitignore` / `.dockerignore` keep `.env`, virtualenvs, and DB files out of VCS/images.

## Remaining hardening for full production

| Area | Recommendation |
| ---- | -------------- |
| Key management | Move `SECRET_KEY` / Fernet key to a KMS or secrets manager; support key rotation. |
| Identity (IDV) | Replace the simulated `VERIFIED` result with a real IDV provider integration. |
| MFA | Integrate a real OTP/authenticator provider; verify possession, don't just store the destination. |
| Migrations | Adopt Alembic instead of `create_all` for schema evolution. |
| Rate limiting | Back the limiter with Redis so limits are shared across instances. |
| TLS | Terminate TLS at the ingress/load balancer; enforce HTTPS end-to-end. |
| AuthN at the edge | Front the API with OIDC/OAuth2 (JWT validation) for authenticated user contexts. |
| Observability | Ship logs/metrics/traces to a backend (OpenTelemetry); alert on error rate & latency. |
| Dependency & image scanning | Run SCA + base-image CVE scans in CI; pin base images by digest and patch regularly. |
| Data lifecycle | Define PII retention/erasure (GDPR/DPDP) and encrypt the database volume. |

## Reporting

For a real deployment, document a private disclosure channel here
(e.g. `security@cyberwissen.example`) and an SLA for triage.
