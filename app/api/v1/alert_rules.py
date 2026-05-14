"""Alert rules CRUD."""

from fastapi import APIRouter, Depends, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import db_session, get_current_user
from app.api.v1.locations import _get_owned_location
from app.core.exceptions import NotFoundError
from app.db.models import AlertRule, User
from app.schemas.alert import AlertRuleCreate, AlertRuleRead, AlertRuleUpdate

router = APIRouter(prefix="/alert-rules", tags=["alert-rules"])


@router.get("", response_model=list[AlertRuleRead])
async def list_rules(
    current: User = Depends(get_current_user),
    session: AsyncSession = Depends(db_session),
) -> list[AlertRule]:
    result = await session.execute(
        select(AlertRule)
        .where(AlertRule.user_id == current.id)
        .order_by(AlertRule.id)
    )
    return list(result.scalars().all())


@router.post("", response_model=AlertRuleRead, status_code=status.HTTP_201_CREATED)
async def create_rule(
    body: AlertRuleCreate,
    current: User = Depends(get_current_user),
    session: AsyncSession = Depends(db_session),
) -> AlertRule:
    await _get_owned_location(session, current, body.location_id)
    rule = AlertRule(
        user_id=current.id,
        location_id=body.location_id,
        min_temp_c=body.min_temp_c,
        max_temp_c=body.max_temp_c,
        enabled=body.enabled,
    )
    session.add(rule)
    await session.commit()
    await session.refresh(rule)
    return rule


async def _get_owned_rule(
    session: AsyncSession, user: User, rule_id: int
) -> AlertRule:
    result = await session.execute(
        select(AlertRule).where(AlertRule.id == rule_id, AlertRule.user_id == user.id)
    )
    rule = result.scalar_one_or_none()
    if rule is None:
        raise NotFoundError("Alert rule not found")
    return rule


@router.get("/{rule_id}", response_model=AlertRuleRead)
async def get_rule(
    rule_id: int,
    current: User = Depends(get_current_user),
    session: AsyncSession = Depends(db_session),
) -> AlertRule:
    return await _get_owned_rule(session, current, rule_id)


@router.patch("/{rule_id}", response_model=AlertRuleRead)
async def update_rule(
    rule_id: int,
    body: AlertRuleUpdate,
    current: User = Depends(get_current_user),
    session: AsyncSession = Depends(db_session),
) -> AlertRule:
    rule = await _get_owned_rule(session, current, rule_id)
    data = body.model_dump(exclude_unset=True)
    for key, val in data.items():
        setattr(rule, key, val)
    await session.commit()
    await session.refresh(rule)
    return rule


@router.delete("/{rule_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_rule(
    rule_id: int,
    current: User = Depends(get_current_user),
    session: AsyncSession = Depends(db_session),
) -> None:
    rule = await _get_owned_rule(session, current, rule_id)
    await session.delete(rule)
    await session.commit()
