"""Bootstrap admin user and optional demo locations on startup."""

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.security import get_password_hash
from app.db.models import Location, User
from app.db.session import get_session_factory


async def ensure_admin_and_demo_data(settings: Settings) -> None:
    """Create admin from env and demo locations if configured and user has none."""
    if not settings.admin_email or not settings.admin_password:
        return

    factory = get_session_factory()
    async with factory() as session:
        user = await _get_user_by_email(session, settings.admin_email)
        if user is None:
            user = User(
                email=settings.admin_email,
                hashed_password=get_password_hash(settings.admin_password),
            )
            session.add(user)
            await session.flush()

        loc_count = await session.scalar(
            select(func.count())  # pylint: disable=not-callable
            .select_from(Location)
            .where(Location.user_id == user.id)
        )
        if loc_count and loc_count > 0:
            await session.commit()
            return

        await _insert_demo_locations(session, user)
        await session.commit()


async def _get_user_by_email(session: AsyncSession, email: str) -> User | None:
    result = await session.execute(select(User).where(User.email == email))
    return result.scalar_one_or_none()


async def _insert_demo_locations(session: AsyncSession, user: User) -> None:
    """Two sample locations only (no weather readings, rules, or notifications)."""
    session.add_all(
        [
            Location(
                user_id=user.id,
                name="Москва",
                latitude=55.7558,
                longitude=37.6173,
            ),
            Location(
                user_id=user.id,
                name="Санкт-Петербург",
                latitude=59.9343,
                longitude=30.3351,
            ),
        ]
    )
