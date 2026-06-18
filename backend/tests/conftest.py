"""Pytest fixtures. Environment is configured BEFORE the app is imported."""

import os
import pathlib
import tempfile

# --- Test environment (must be set before any app import) ------------------ #
_DB_FILE = pathlib.Path(tempfile.gettempdir()) / "ciam_onboarding_test.db"
os.environ.setdefault("APP_ENV", "test")
os.environ.setdefault("SECRET_KEY", "test-secret-key-for-ciam-onboarding-0123456789")
os.environ.setdefault("ADMIN_API_KEY", "test-admin-api-key-for-ciam-onboarding-0123456789")
os.environ.setdefault("DATABASE_URL", f"sqlite+aiosqlite:///{_DB_FILE.as_posix()}")
os.environ.setdefault("RATE_LIMIT_ENABLED", "false")

import pytest  # noqa: E402
import pytest_asyncio  # noqa: E402
from httpx import ASGITransport, AsyncClient  # noqa: E402

ADMIN_KEY = os.environ["ADMIN_API_KEY"]


@pytest_asyncio.fixture
async def client():
    from app.db.base import Base
    from app.db.session import engine
    from app.main import app

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


@pytest.fixture(scope="session", autouse=True)
def _cleanup_db_file():
    yield
    try:
        _DB_FILE.unlink(missing_ok=True)
    except OSError:
        pass


async def start_onboarding(client: AsyncClient):
    """Helper: start a workflow and return (onboarding_id, auth_headers)."""
    resp = await client.post(
        "/api/v1/onboarding/start",
        json={"customer_type": "INDIVIDUAL", "source_system": "WEB_PORTAL"},
    )
    assert resp.status_code == 201, resp.text
    data = resp.json()["data"]
    headers = {"Authorization": f"Bearer {data['session_token']}"}
    return data["onboarding_id"], headers
