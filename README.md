# CyberWissen CIAM Onboarding Flow

This project is a full-stack starter implementation for the CyberWissen CIAM onboarding assessment.

## Stack

- Frontend: React using Vite
- Backend: Python using FastAPI
- API Design: Async FastAPI endpoints, validation, OpenAPI docs, consistent response format
- Domain: CIAM onboarding flow

## Important Note

This project uses only React for the frontend. It does not use Next.js.

## Project Structure

```txt
cyberwissen-ciam-onboarding/
  backend/
    app/
      api/v1/endpoints/
      core/
      models/
      schemas/
      services/
      utils/
    requirements.txt
    Dockerfile
    .env.example

  frontend/
    src/
      components/
      lib/
      types/
      App.tsx
      main.tsx
      index.css
    package.json
    vite.config.ts
    Dockerfile
    .env.example

  docs/
    architecture-review.md
    api-design.md
    assessment-response.md

  docker-compose.yml
```

## Run with Docker

```bash
docker compose up --build
```

Backend:

```txt
http://localhost:8000
```

Swagger/OpenAPI:

```txt
http://localhost:8000/docs
```

Frontend:

```txt
http://localhost:3000
```

## Run Backend Locally

```bash
cd backend
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

## Run Frontend Locally

```bash
cd frontend
npm install
npm run dev
```

## CIAM Onboarding Flow

1. Start onboarding
2. Submit user profile
3. Verify identity
4. Capture consent
5. Configure MFA
6. Assign application access
7. Track onboarding status
