"""Business logic for weather sync."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ForbiddenError, NotFoundError
from app.db.models import Location, User, WeatherReading
from app.integrations.weather_client import WeatherClient
from app.services import alert_service


async def sync_location_for_user(
    session: AsyncSession,
    user: User,
    location_id: int,
    weather_client: WeatherClient,
) -> WeatherReading:
    """Fetch external weather, persist reading, evaluate alert rules."""
    result = await session.execute(
        select(Location).where(Location.id == location_id)
    )
    location = result.scalar_one_or_none()
    if location is None:
        raise NotFoundError("Location not found")
    if location.user_id != user.id:
        raise ForbiddenError("Not your location")

    data = await weather_client.fetch_current(location.latitude, location.longitude)
    reading = WeatherReading(
        location_id=location.id,
        temperature_c=data.temperature_c,
        precipitation_mm=data.precipitation_mm,
        raw_payload=data.raw_json,
    )
    session.add(reading)
    await session.flush()
    await alert_service.create_events_for_reading(session, user, reading, location)
    await session.commit()
    await session.refresh(reading)
    return reading


async def list_readings_for_location(
    session: AsyncSession,
    user: User,
    location_id: int,
    limit: int = 50,
    offset: int = 0,
) -> list[WeatherReading]:
    """Paginated history for user's location."""
    result = await session.execute(
        select(Location).where(Location.id == location_id)
    )
    location = result.scalar_one_or_none()
    if location is None:
        raise NotFoundError("Location not found")
    if location.user_id != user.id:
        raise ForbiddenError("Not your location")

    q = (
        select(WeatherReading)
        .where(WeatherReading.location_id == location_id)
        .order_by(WeatherReading.recorded_at.desc())
        .limit(limit)
        .offset(offset)
    )
    rows = await session.execute(q)
    return list(rows.scalars().all())
