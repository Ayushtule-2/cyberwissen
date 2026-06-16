# Architecture Review Notes

## Position

The client-provided architecture should not be reduced or replaced. This project assumes the provided architecture is the baseline and adds an implementation-ready API and frontend layer.

## Backend Architecture

The backend is divided into:

- API route layer
- Pydantic schema layer
- Service/business logic layer
- Core configuration layer
- Middleware and utility layer

## Frontend Architecture

The frontend is divided into:

- React application entry point
- Reusable components
- Typed API client
- Shared TypeScript types

## Security Recommendations

- Use OIDC/OAuth2 for CIAM integration.
- Validate JWT tokens at API gateway or FastAPI middleware layer.
- Add role-based access checks for admin APIs.
- Encrypt sensitive identity verification data.
- Store consent and access assignment events as audit records.
- Add rate limiting for onboarding APIs.

## Performance Recommendations

- Use async FastAPI endpoints.
- Avoid blocking I/O in route handlers.
- Use database connection pooling.
- Use Redis for temporary workflow/session state.
- Use background workers for long-running verification tasks.

## Observability Recommendations

- Add correlation ID per request.
- Add structured JSON logging.
- Track API latency and error rate.
- Add audit logging for all identity and consent actions.
