"""Tests for locations and weather sync."""

import httpx
from fastapi.testclient import TestClient

from app.api.deps import get_weather_client
from app.core.config import clear_settings_cache
from app.db.session import reset_engine_sync
from app.integrations.weather_client import WeatherClient
from app.main import create_app


def test_locations_crud(client: TestClient, auth_headers: dict[str, str]) -> None:
    loc = client.post(
        "/api/v1/locations",
        headers=auth_headers,
        json={"name": "Home", "latitude": 55.75, "longitude": 37.62},
    )
    assert loc.status_code == 201
    lid = loc.json()["id"]

    listed = client.get("/api/v1/locations", headers=auth_headers)
    assert len(listed.json()) == 1

    one = client.get(f"/api/v1/locations/{lid}", headers=auth_headers)
    assert one.json()["name"] == "Home"

    patched = client.patch(
        f"/api/v1/locations/{lid}",
        headers=auth_headers,
        json={"name": "Moscow"},
    )
    assert patched.json()["name"] == "Moscow"

    sync = client.post(f"/api/v1/locations/{lid}/sync", headers=auth_headers)
    assert sync.status_code == 200
    reading = sync.json()["reading"]
    assert reading["temperature_c"] == 12.3

    readings = client.get(
        f"/api/v1/locations/{lid}/readings", headers=auth_headers
    )
    assert len(readings.json()) == 1

    deleted = client.delete(f"/api/v1/locations/{lid}", headers=auth_headers)
    assert deleted.status_code == 204


def test_location_not_found(client: TestClient, auth_headers: dict[str, str]) -> None:
    r = client.get("/api/v1/locations/999", headers=auth_headers)
    assert r.status_code == 404


def test_sync_triggers_alert(
    tmp_path, monkeypatch
) -> None:
    """Custom client returns cold temperature; min threshold fires alert."""
    db_path = tmp_path / "a.sqlite3"
    monkeypatch.setenv("SECRET_KEY", "unit-test-secret-key-32bytes-minimum!")
    monkeypatch.setenv("DATABASE_URL", f"sqlite+aiosqlite:///{db_path}")
    monkeypatch.setenv("JWT_ALGORITHM", "HS256")
    monkeypatch.setenv("ACCESS_TOKEN_EXPIRE_MINUTES", "120")
    monkeypatch.setenv("WEATHER_API_BASE_URL", "https://api.test")
    monkeypatch.setenv("ADMIN_EMAIL", "")
    monkeypatch.setenv("ADMIN_PASSWORD", "")
    clear_settings_cache()
    reset_engine_sync()

    def cold_handler(request: httpx.Request) -> httpx.Response:
        _ = request
        return httpx.Response(
            200,
            json={"current": {"temperature_2m": -5.0, "precipitation": 0.0}},
        )

    transport = httpx.MockTransport(cold_handler)

    def cold_weather() -> WeatherClient:
        from app.core.config import get_settings

        settings = get_settings()
        http = httpx.AsyncClient(transport=transport)
        return WeatherClient(settings, client=http)

    app = create_app()
    app.dependency_overrides[get_weather_client] = cold_weather
    with TestClient(app, raise_server_exceptions=True) as tc:
        tc.post(
            "/api/v1/auth/register",
            json={"email": "u2@x.com", "password": "password123"},
        )
        tok = tc.post(
            "/api/v1/auth/login",
            json={"email": "u2@x.com", "password": "password123"},
        ).json()["access_token"]
        h = {"Authorization": f"Bearer {tok}"}
        loc = tc.post(
            "/api/v1/locations",
            headers=h,
            json={"name": "Cold", "latitude": 70.0, "longitude": 30.0},
        ).json()
        lid = loc["id"]
        tc.post(
            "/api/v1/alert-rules",
            headers=h,
            json={"location_id": lid, "min_temp_c": 0.0},
        )
        tc.post(f"/api/v1/locations/{lid}/sync", headers=h)
        notes = tc.get("/api/v1/notifications", headers=h)
        assert len(notes.json()) >= 1
        assert "below minimum" in notes.json()[0]["message"].lower()
    app.dependency_overrides.clear()
    clear_settings_cache()
    reset_engine_sync()
