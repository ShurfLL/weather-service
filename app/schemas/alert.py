"""Alert and notification schemas."""

from datetime import datetime

from pydantic import BaseModel, model_validator


class AlertRuleCreate(BaseModel):
    """Create alert rule; at least one threshold required."""

    location_id: int
    min_temp_c: float | None = None
    max_temp_c: float | None = None
    enabled: bool = True

    @model_validator(mode="after")
    def check_threshold(self) -> "AlertRuleCreate":
        if self.min_temp_c is None and self.max_temp_c is None:
            raise ValueError("At least one of min_temp_c or max_temp_c must be set")
        if (
            self.min_temp_c is not None
            and self.max_temp_c is not None
            and self.min_temp_c > self.max_temp_c
        ):
            raise ValueError("min_temp_c cannot be greater than max_temp_c")
        return self


class AlertRuleUpdate(BaseModel):
    """Patch alert rule."""

    min_temp_c: float | None = None
    max_temp_c: float | None = None
    enabled: bool | None = None


class AlertRuleRead(BaseModel):
    """Alert rule response."""

    id: int
    user_id: int
    location_id: int
    min_temp_c: float | None
    max_temp_c: float | None
    enabled: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class AlertEventRead(BaseModel):
    """Notification event."""

    id: int
    rule_id: int
    message: str
    is_read: bool
    created_at: datetime

    model_config = {"from_attributes": True}
