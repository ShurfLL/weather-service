"""Notification events for the current user."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import db_session, get_current_user
from app.core.exceptions import NotFoundError
from app.db.models import AlertEvent, AlertRule, User
from app.schemas.alert import AlertEventRead

router = APIRouter(prefix="/notifications", tags=["notifications"])


@router.get("", response_model=list[AlertEventRead])
async def list_notifications(
    unread_only: bool = Query(default=False),
    current: User = Depends(get_current_user),
    session: AsyncSession = Depends(db_session),
) -> list[AlertEvent]:
    q = (
        select(AlertEvent)
        .join(AlertRule, AlertEvent.rule_id == AlertRule.id)
        .where(AlertRule.user_id == current.id)
        .order_by(AlertEvent.created_at.desc())
    )
    if unread_only:
        q = q.where(AlertEvent.is_read.is_(False))
    result = await session.execute(q)
    return list(result.scalars().all())


@router.patch("/{event_id}/read", response_model=AlertEventRead)
async def mark_notification_read(
    event_id: int,
    current: User = Depends(get_current_user),
    session: AsyncSession = Depends(db_session),
) -> AlertEvent:
    result = await session.execute(
        select(AlertEvent)
        .join(AlertRule, AlertEvent.rule_id == AlertRule.id)
        .where(AlertEvent.id == event_id, AlertRule.user_id == current.id)
    )
    event = result.scalar_one_or_none()
    if event is None:
        raise NotFoundError("Notification not found")
    event.is_read = True
    await session.commit()
    await session.refresh(event)
    return event
