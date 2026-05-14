"""FastAPI application entrypoint."""

from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.v1.health import router as health_router
from app.api.v1.router import api_router
from app.core.config import get_settings
from app.core.error_handlers import register_exception_handlers
from app.db.seed import ensure_admin_and_demo_data
from app.db.session import create_tables, dispose_engine, init_engine


@asynccontextmanager
async def lifespan(_app: FastAPI):
    settings = get_settings()
    init_engine(settings)
    await create_tables()
    await ensure_admin_and_demo_data(settings)
    yield
    await dispose_engine()


def create_app() -> FastAPI:
    application = FastAPI(
        title="Weather Service",
        version="0.1.0",
        lifespan=lifespan,
    )
    register_exception_handlers(application)
    application.include_router(api_router)
    application.include_router(health_router)
    return application


app = create_app()
