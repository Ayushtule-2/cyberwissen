# API Design

## Base URL

```txt
/api/v1
```

## Response Format

```json
{
  "success": true,
  "message": "Operation completed successfully",
  "data": {},
  "errors": null,
  "correlationId": "request-correlation-id"
}
```

## Endpoints

### Health Check

```http
GET /health
```

### Start Onboarding

```http
POST /api/v1/onboarding/start
```

### Submit User Profile

```http
POST /api/v1/onboarding/{onboarding_id}/profile
```

### Verify Identity

```http
POST /api/v1/onboarding/{onboarding_id}/identity/verify
```

### Capture Consent

```http
POST /api/v1/onboarding/{onboarding_id}/consent
```

### Configure MFA

```http
POST /api/v1/onboarding/{onboarding_id}/mfa
```

### Assign Application Access

```http
POST /api/v1/onboarding/{onboarding_id}/access
```

### Get Onboarding Status

```http
GET /api/v1/onboarding/{onboarding_id}/status
```
