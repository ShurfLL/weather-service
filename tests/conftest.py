"""Pytest fixtures."""

import httpx
import pytest
from fastapi.testclient import TestClient

from app.api.deps import get_weather_client
from app.core.config import clear_settings_cache
from app.db.session import reset_engine_sync
from app.integrations.weather_client import WeatherClient
from app.main import create_app


@pytest.fixture
def client(tmp_path, monkeypatch):
    """ASGI TestClient with isolated SQLite file."""
    db_path = tmp_path / "test.sqlite3"
    monkeypatch.setenv("SECRET_KEY", "unit-test-secret-key-32bytes-minimum!")
    monkeypatch.setenv("DATABASE_URL", f"sqlite+aiosqlite:///{db_path}")
    monkeypatch.setenv("JWT_ALGORITHM", "HS256")
    monkeypatch.setenv("ACCESS_TOKEN_EXPIRE_MINUTES", "120")
    monkeypatch.setenv("WEATHER_API_BASE_URL", "https://api.test")
    monkeypatch.setenv("ADMIN_EMAIL", "")
    monkeypatch.setenv("ADMIN_PASSWORD", "")
    clear_settings_cache()
    reset_engine_sync()

    def _mock_open_meteo() -> WeatherClient:
        from app.core.config import get_settings

        settings = get_settings()

        def handler(request: httpx.Request) -> httpx.Response:
            _ = request
            return httpx.Response(
                200,
                json={
                    "current": {
                        "temperature_2m": 12.3,
                        "precipitation": 0.5,
                    }
                },
            )

        transport = httpx.MockTransport(handler)
        http = httpx.AsyncClient(transport=transport)
        return WeatherClient(settings, client=http)

    app = create_app()
    app.dependency_overrides[get_weather_client] = _mock_open_meteo
    with TestClient(app, raise_server_exceptions=True) as test_client:
        yield test_client
    app.dependency_overrides.clear()
    clear_settings_cache()
    reset_engine_sync()


@pytest.fixture
def auth_headers(client: TestClient) -> dict[str, str]:
    """Register, login, return Authorization header."""
    client.post(
        "/api/v1/auth/register",
        json={"email": "user@example.com", "password": "password123"},
    )
    res = client.post(
        "/api/v1/auth/login",
        json={"email": "user@example.com", "password": "password123"},
    )
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}
