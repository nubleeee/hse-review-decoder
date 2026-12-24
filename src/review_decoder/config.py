from functools import lru_cache
from pathlib import Path

from pwdlib.hashers.argon2 import Argon2Hasher
from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class DatabaseSettings(BaseSettings):
    database_url: str = Field(default="sqlite+aiosqlite:///reviews.db", min_length=1)

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8-sig",
        extra="ignore",
        hide_input_in_errors=True,
    )


class Settings(DatabaseSettings):
    model_path: Path = Path("models/final_model.joblib")
    jwt_secret: SecretStr = Field(min_length=32)
    jwt_expire_minutes: int = Field(default=30, gt=0)
    admin_user: str = Field(min_length=1)
    admin_password_hash: SecretStr = Field(min_length=1)

    @field_validator("admin_password_hash")
    @classmethod
    def validate_hash(cls, value: SecretStr) -> SecretStr:
        if not Argon2Hasher.identify(value.get_secret_value()):
            raise ValueError("ADMIN_PASSWORD_HASH must be an Argon2 hash")
        return value


@lru_cache
def get_settings() -> Settings:
    return Settings()
