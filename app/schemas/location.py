"""Location schemas."""

from datetime import datetime

from pydantic import BaseModel, Field


class LocationCreate(BaseModel):
    """Create location."""

    name: str = Field(min_length=1, max_length=255)
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)


class LocationUpdate(BaseModel):
    """Partial update."""

    name: str | None = Field(default=None, min_length=1, max_length=255)
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)


class LocationRead(BaseModel):
    """Location response."""

    id: int
    user_id: int
    name: str
    latitude: float
    longitude: float
    created_at: datetime

    model_config = {"from_attributes": True}
