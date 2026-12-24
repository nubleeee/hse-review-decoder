from collections.abc import Iterator
from pathlib import Path
from secrets import token_hex

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient

from review_decoder.config import get_settings
from review_decoder.main import app
from review_decoder.services.auth_service import password_hash


@pytest.fixture(scope="session")
def admin_hash() -> str:
    return password_hash.hash("test-password")


@pytest.fixture
def database(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, admin_hash: str
) -> Config:
    monkeypatch.setenv("DATABASE_URL", f"sqlite+aiosqlite:///{tmp_path / 'test.db'}")
    monkeypatch.setenv("MODEL_PATH", "models/final_model.joblib")
    monkeypatch.setenv("JWT_SECRET", token_hex(32))
    monkeypatch.setenv("JWT_EXPIRE_MINUTES", "30")
    monkeypatch.setenv("ADMIN_USER", "tester")
    monkeypatch.setenv("ADMIN_PASSWORD_HASH", admin_hash)
    get_settings.cache_clear()
    config = Config("alembic.ini")
    command.upgrade(config, "head")
    return config


@pytest.fixture
def client(database: Config) -> Iterator[TestClient]:
    with TestClient(app) as test_client:
        yield test_client
