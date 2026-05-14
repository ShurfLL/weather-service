"""Pydantic schemas for auth and users."""

from datetime import datetime

from pydantic import BaseModel, EmailStr, Field


class UserRegister(BaseModel):
    """Register request body."""

    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class UserLogin(BaseModel):
    """JSON login body."""

    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    """JWT access token response."""

    access_token: str
    token_type: str = "bearer"


class UserRead(BaseModel):
    """Public user fields."""

    id: int
    email: EmailStr
    created_at: datetime

    model_config = {"from_attributes": True}
