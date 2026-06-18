# syntax=docker/dockerfile:1

# --- Builder: install dependencies into an isolated prefix ----------------- #
FROM python:3.12-slim AS builder

ENV PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /install
COPY requirements.txt .
RUN pip install --prefix=/install/prefix -r requirements.txt

# --- Runtime: minimal, non-root ------------------------------------------- #
FROM python:3.12-slim AS runtime

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    APP_ENV=production

# Create an unprivileged user and a writable data dir for the SQLite file.
RUN groupadd --system app && useradd --system --gid app --create-home app \
    && mkdir -p /data && chown app:app /data

COPY --from=builder /install/prefix /usr/local
WORKDIR /app
COPY --chown=app:app . .

USER app
EXPOSE 8000

# Default DB lives on the writable volume; override DATABASE_URL for Postgres.
ENV DATABASE_URL=sqlite+aiosqlite:////data/ciam_onboarding.db

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/health').status==200 else 1)"

# Gunicorn manages multiple Uvicorn workers for production concurrency.
CMD ["gunicorn", "app.main:app", \
     "-k", "uvicorn.workers.UvicornWorker", \
     "-b", "0.0.0.0:8000", \
     "--workers", "2", \
     "--timeout", "60", \
     "--access-logfile", "-", \
     "--error-logfile", "-"]
