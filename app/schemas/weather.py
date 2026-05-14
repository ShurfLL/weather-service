"""Weather reading schemas."""

from datetime import datetime

from pydantic import BaseModel


class WeatherReadingRead(BaseModel):
    """Single weather snapshot."""

    id: int
    location_id: int
    recorded_at: datetime
    temperature_c: float
    precipitation_mm: float

    model_config = {"from_attributes": True}


class WeatherSyncResult(BaseModel):
    """Response after sync."""

    reading: WeatherReadingRead
