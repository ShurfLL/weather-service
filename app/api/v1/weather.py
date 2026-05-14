"""Weather sync and reading history."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import db_session, get_current_user, get_weather_client
from app.db.models import User
from app.integrations.weather_client import WeatherClient
from app.schemas.weather import WeatherReadingRead, WeatherSyncResult
from app.services import weather_service

router = APIRouter(prefix="/locations", tags=["weather"])


@router.post("/{location_id}/sync", response_model=WeatherSyncResult)
async def sync_weather(
    location_id: int,
    current: User = Depends(get_current_user),
    session: AsyncSession = Depends(db_session),
    client: WeatherClient = Depends(get_weather_client),
):
    reading = await weather_service.sync_location_for_user(
        session, current, location_id, client
    )
    return WeatherSyncResult(reading=reading)


@router.get("/{location_id}/readings", response_model=list[WeatherReadingRead])
async def list_readings(
    location_id: int,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    current: User = Depends(get_current_user),
    session: AsyncSession = Depends(db_session),
):
    rows = await weather_service.list_readings_for_location(
        session, current, location_id, limit=limit, offset=offset
    )
    return rows
