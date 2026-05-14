"""Unit tests for alert evaluation logic."""

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import Settings
from app.db.base import Base
from app.db.models import AlertRule, Location, User, WeatherReading
from app.services import alert_service


@pytest.mark.asyncio
async def test_alert_max_threshold(monkeypatch):
    monkeypatch.setenv("SECRET_KEY", "x" * 32)
    monkeypatch.setenv("DATABASE_URL", "sqlite+aiosqlite:///:memory:")
    monkeypatch.setenv("ADMIN_EMAIL", "")
    monkeypatch.setenv("ADMIN_PASSWORD", "")
    from app.core.config import clear_settings_cache

    clear_settings_cache()
    settings = Settings()  # type: ignore[call-arg]
    engine = create_async_engine(settings.database_url)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    factory = async_sessionmaker(engine, expire_on_commit=False)
    async with factory() as session:
        user = User(email="t@t.com", hashed_password="x")
        session.add(user)
        await session.flush()
        loc = Location(user_id=user.id, name="L", latitude=0.0, longitude=0.0)
        session.add(loc)
        await session.flush()
        rule = AlertRule(
            user_id=user.id,
            location_id=loc.id,
            min_temp_c=None,
            max_temp_c=10.0,
            enabled=True,
        )
        session.add(rule)
        await session.flush()
        reading = WeatherReading(
            location_id=loc.id,
            temperature_c=25.0,
            precipitation_mm=0.0,
        )
        session.add(reading)
        await session.flush()
        events = await alert_service.create_events_for_reading(
            session, user, reading, loc
        )
        assert len(events) == 1
        assert "above maximum" in events[0].message.lower()
    await engine.dispose()
    clear_settings_cache()
