"""Async SQLAlchemy engine and session."""

from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.core.config import Settings, get_settings
from app.db import models  # noqa: F401  pylint: disable=unused-import
from app.db.base import Base

_engine: AsyncEngine | None = None
_session_factory: async_sessionmaker[AsyncSession] | None = None


def _build_engine(settings: Settings) -> AsyncEngine:
    return create_async_engine(settings.database_url, echo=False)


def init_engine(settings: Settings | None = None) -> None:
    """Initialize global engine from settings (idempotent)."""
    global _engine, _session_factory  # pylint: disable=global-statement
    cfg = settings or get_settings()
    if _engine is None:
        _engine = _build_engine(cfg)
        _session_factory = async_sessionmaker(
            _engine,
            class_=AsyncSession,
            expire_on_commit=False,
            autoflush=False,
        )


def get_engine() -> AsyncEngine:
    """Return async engine (must call init_engine first)."""
    if _engine is None:
        raise RuntimeError("Database engine not initialized")
    return _engine


def get_session_factory() -> async_sessionmaker[AsyncSession]:
    """Return async session factory (initializes engine if needed)."""
    if _session_factory is None:
        init_engine()
    assert _session_factory is not None
    return _session_factory


async def get_session() -> AsyncGenerator[AsyncSession, None]:
    """Dependency: yield async DB session."""
    factory = get_session_factory()
    async with factory() as session:
        yield session


async def create_tables() -> None:
    """Create all tables (dev / tests)."""
    if _engine is None:
        init_engine()
    assert _engine is not None
    async with _engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def drop_tables() -> None:
    """Drop all tables (tests only)."""
    if _engine is None:
        return
    async with _engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


async def dispose_engine() -> None:
    """Dispose async engine."""
    global _engine, _session_factory  # pylint: disable=global-statement
    if _engine is not None:
        await _engine.dispose()
    _engine = None
    _session_factory = None


def reset_engine_sync() -> None:
    """Clear factory references without async dispose (use before new init_engine)."""
    global _engine, _session_factory  # pylint: disable=global-statement
    _engine = None
    _session_factory = None
