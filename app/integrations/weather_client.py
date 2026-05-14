"""HTTP client for Open-Meteo current weather."""

from __future__ import annotations

import json
from dataclasses import dataclass

import httpx

from app.core.config import Settings


@dataclass
class CurrentWeatherData:
    """Parsed current conditions."""

    temperature_c: float
    precipitation_mm: float
    raw_json: str


class WeatherClient:
    """Fetches current weather from Open-Meteo API."""

    def __init__(
        self,
        settings: Settings,
        client: httpx.AsyncClient | None = None,
    ) -> None:
        self._settings = settings
        self._client = client

    async def fetch_current(
        self, latitude: float, longitude: float
    ) -> CurrentWeatherData:
        """GET forecast API and parse current block."""
        url = f"{self._settings.weather_api_base_url.rstrip('/')}/forecast"
        params = {
            "latitude": latitude,
            "longitude": longitude,
            "current": "temperature_2m,precipitation",
        }
        if self._client is not None:
            response = await self._client.get(url, params=params)
        else:
            async with httpx.AsyncClient(timeout=20.0) as client:
                response = await client.get(url, params=params)
        response.raise_for_status()
        payload = response.json()
        current = payload.get("current") or {}
        temp = float(current.get("temperature_2m", 0.0))
        precip = float(current.get("precipitation", 0.0) or 0.0)
        raw = json.dumps(payload, ensure_ascii=False)
        return CurrentWeatherData(
            temperature_c=temp, precipitation_mm=precip, raw_json=raw
        )
