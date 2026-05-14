"""Tests for alert rules and notifications."""

from fastapi.testclient import TestClient


def test_alert_rules_crud(client: TestClient, auth_headers: dict[str, str]) -> None:
    loc = client.post(
        "/api/v1/locations",
        headers=auth_headers,
        json={"name": "X", "latitude": 1.0, "longitude": 2.0},
    ).json()
    lid = loc["id"]

    bad = client.post(
        "/api/v1/alert-rules",
        headers=auth_headers,
        json={"location_id": lid},
    )
    assert bad.status_code == 422

    created = client.post(
        "/api/v1/alert-rules",
        headers=auth_headers,
        json={"location_id": lid, "max_temp_c": 40.0},
    )
    assert created.status_code == 201
    rid = created.json()["id"]

    listed = client.get("/api/v1/alert-rules", headers=auth_headers)
    assert len(listed.json()) == 1

    one = client.get(f"/api/v1/alert-rules/{rid}", headers=auth_headers)
    assert one.status_code == 200

    patched = client.patch(
        f"/api/v1/alert-rules/{rid}",
        headers=auth_headers,
        json={"enabled": False},
    )
    assert patched.json()["enabled"] is False

    client.delete(f"/api/v1/alert-rules/{rid}", headers=auth_headers)
    assert client.get("/api/v1/alert-rules", headers=auth_headers).json() == []


def test_notifications_mark_read(client: TestClient, auth_headers: dict[str, str]) -> None:
    loc = client.post(
        "/api/v1/locations",
        headers=auth_headers,
        json={"name": "Y", "latitude": 10.0, "longitude": 20.0},
    ).json()
    lid = loc["id"]
    client.post(
        "/api/v1/alert-rules",
        headers=auth_headers,
        json={"location_id": lid, "min_temp_c": 50.0},
    )
    client.post(f"/api/v1/locations/{lid}/sync", headers=auth_headers)
    unread = client.get(
        "/api/v1/notifications", headers=auth_headers, params={"unread_only": True}
    )
    assert len(unread.json()) >= 1
    eid = unread.json()[0]["id"]
    read = client.patch(f"/api/v1/notifications/{eid}/read", headers=auth_headers)
    assert read.json()["is_read"] is True
