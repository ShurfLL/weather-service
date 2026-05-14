"""Alert evaluation after new weather readings."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import AlertEvent, AlertRule, Location, User, WeatherReading


async def create_events_for_reading(
    session: AsyncSession,
    user: User,
    reading: WeatherReading,
    location: Location,
) -> list[AlertEvent]:
    """Insert alert events when thresholds match."""
    rules_result = await session.execute(
        select(AlertRule).where(
            AlertRule.location_id == location.id,
            AlertRule.user_id == user.id,
            AlertRule.enabled.is_(True),
        )
    )
    rules = list(rules_result.scalars().all())
    created: list[AlertEvent] = []
    temp = reading.temperature_c
    for rule in rules:
        message: str | None = None
        if rule.min_temp_c is not None and temp < rule.min_temp_c:
            message = (
                f"Temperature {temp:.1f}°C is below minimum {rule.min_temp_c:.1f}°C "
                f"at location «{location.name}»"
            )
        elif rule.max_temp_c is not None and temp > rule.max_temp_c:
            message = (
                f"Temperature {temp:.1f}°C is above maximum {rule.max_temp_c:.1f}°C "
                f"at location «{location.name}»"
            )
        if message:
            event = AlertEvent(rule_id=rule.id, message=message)
            session.add(event)
            created.append(event)
    await session.flush()
    return created
