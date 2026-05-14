"""Favorite locations CRUD."""

from fastapi import APIRouter, Depends, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import db_session, get_current_user
from app.core.exceptions import ForbiddenError, NotFoundError
from app.db.models import Location, User
from app.schemas.location import LocationCreate, LocationRead, LocationUpdate

router = APIRouter(prefix="/locations", tags=["locations"])


@router.get("", response_model=list[LocationRead])
async def list_locations(
    current: User = Depends(get_current_user),
    session: AsyncSession = Depends(db_session),
) -> list[Location]:
    result = await session.execute(
        select(Location).where(Location.user_id == current.id).order_by(Location.id)
    )
    return list(result.scalars().all())


@router.post("", response_model=LocationRead, status_code=status.HTTP_201_CREATED)
async def create_location(
    body: LocationCreate,
    current: User = Depends(get_current_user),
    session: AsyncSession = Depends(db_session),
) -> Location:
    loc = Location(
        user_id=current.id,
        name=body.name,
        latitude=body.latitude,
        longitude=body.longitude,
    )
    session.add(loc)
    await session.commit()
    await session.refresh(loc)
    return loc


async def _get_owned_location(
    session: AsyncSession, user: User, location_id: int
) -> Location:
    result = await session.execute(select(Location).where(Location.id == location_id))
    loc = result.scalar_one_or_none()
    if loc is None:
        raise NotFoundError("Location not found")
    if loc.user_id != user.id:
        raise ForbiddenError("Not your location")
    return loc


@router.get("/{location_id}", response_model=LocationRead)
async def get_location(
    location_id: int,
    current: User = Depends(get_current_user),
    session: AsyncSession = Depends(db_session),
) -> Location:
    return await _get_owned_location(session, current, location_id)


@router.patch("/{location_id}", response_model=LocationRead)
async def update_location(
    location_id: int,
    body: LocationUpdate,
    current: User = Depends(get_current_user),
    session: AsyncSession = Depends(db_session),
) -> Location:
    loc = await _get_owned_location(session, current, location_id)
    data = body.model_dump(exclude_unset=True)
    for key, val in data.items():
        setattr(loc, key, val)
    await session.commit()
    await session.refresh(loc)
    return loc


@router.delete("/{location_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_location(
    location_id: int,
    current: User = Depends(get_current_user),
    session: AsyncSession = Depends(db_session),
) -> None:
    loc = await _get_owned_location(session, current, location_id)
    await session.delete(loc)
    await session.commit()
