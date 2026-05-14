"""FastAPI dependencies."""

from collections.abc import AsyncGenerator

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.core.exceptions import UnauthorizedError
from app.core.security import decode_access_token
from app.db.models import User
from app.db.session import get_session
from app.integrations.weather_client import WeatherClient

bearer_scheme = HTTPBearer(auto_error=False)


async def db_session() -> AsyncGenerator[AsyncSession, None]:
    """Database session dependency."""
    async for session in get_session():
        yield session


def settings_dep() -> Settings:
    return get_settings()


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    session: AsyncSession = Depends(db_session),
) -> User:
    """Resolve JWT to User or 401."""
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise UnauthorizedError()
    token = credentials.credentials
    try:
        payload = decode_access_token(token)
        sub = payload.get("sub")
        if sub is None:
            raise UnauthorizedError()
        user_id = int(sub)
    except (JWTError, ValueError, TypeError) as exc:
        raise UnauthorizedError() from exc

    result = await session.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if user is None:
        raise UnauthorizedError()
    return user


def get_weather_client(settings: Settings = Depends(settings_dep)) -> WeatherClient:
    """Default weather client (no injected httpx; tests may override)."""
    return WeatherClient(settings, client=None)
