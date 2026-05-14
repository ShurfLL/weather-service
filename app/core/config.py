"""Application configuration from environment."""

from functools import lru_cache
from typing import Annotated

from pydantic import BeforeValidator, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


def _empty_str_to_none(value: object) -> object:
    if value == "":
        return None
    return value


OptionalNonEmptyStr = Annotated[str | None, BeforeValidator(_empty_str_to_none)]


class Settings(BaseSettings):
    """Runtime settings loaded from .env."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    secret_key: str
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60
    database_url: str
    weather_api_base_url: str = "https://api.open-meteo.com/v1"

    # If both set, startup creates admin (when missing) and demo locations
    # when that user has no locations yet.
    admin_email: OptionalNonEmptyStr = Field(
        default=None,
        description="Admin login (email); pair with admin_password",
    )
    admin_password: OptionalNonEmptyStr = Field(
        default=None,
        description=(
            "Пароль администратора для сидирования "
            "(длина не ограничена; в продакшене используйте сложный пароль)"
        ),
    )


@lru_cache
def get_settings() -> Settings:
    """Cached settings singleton."""
    return Settings()


def clear_settings_cache() -> None:
    """Clear settings cache (for tests)."""
    get_settings.cache_clear()
