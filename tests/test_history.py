from datetime import UTC, datetime, timedelta

import jwt
import pytest
from alembic.config import Config
from fastapi.testclient import TestClient

from review_decoder.config import get_settings
from review_decoder.main import app


def test_history_after_restart(database: Config) -> None:
    with TestClient(app) as client:
        for category in ("Dresses", "Tops", "Dresses"):
            body = {"text": "Great fit!", "category": category}
            assert client.post("/forward", json=body).status_code == 200
    with TestClient(app) as client:
        rows = client.get("/history").json()
        assert len(rows) == 3
        assert client.get("/stats").json()["total"] == 0
        assert client.get("/history?limit=1&offset=1").json() == rows[1:2]
        assert client.get("/history?category=Dresses").json() == rows[::2]
        assert client.get("/history?category=Other").json() == []
        for param in ("limit=0", "limit=101", "offset=-1"):
            assert client.get(f"/history?{param}").status_code == 422


def test_login_and_deletion(client: TestClient) -> None:
    assert client.post("/forward", json={"text": "Excellent!"}).status_code == 200
    login = {"username": "tester", "password": "test-password"}
    for field in ("username", "password"):
        response = client.post("/token", data={**login, field: "wrong"})
        assert response.status_code == 401
        assert response.headers["WWW-Authenticate"] == "Bearer"

    assert client.delete("/history").status_code == 401
    settings = get_settings()
    secret = settings.jwt_secret.get_secret_value()
    now = datetime.now(UTC)
    expired = jwt.encode({"sub": "tester", "exp": now - timedelta(minutes=1)}, secret)
    other = jwt.encode({"sub": "other", "exp": now + timedelta(minutes=1)}, secret)
    missing_exp = jwt.encode({"sub": "tester"}, secret)
    for token, status in [
        ("invalid", 401),
        (expired, 401),
        (missing_exp, 401),
        (other, 403),
    ]:
        headers = {"Authorization": f"Bearer {token}"}
        assert client.delete("/history", headers=headers).status_code == status
    assert len(client.get("/history").json()) == 1

    response = client.post("/token", data=login)
    assert response.status_code == 200
    assert response.json()["token_type"] == "bearer"
    headers = {"Authorization": f"Bearer {response.json()['access_token']}"}
    response = client.delete("/history", headers=headers)
    assert response.status_code == 204
    assert response.content == b""
    assert client.get("/history").json() == []
    assert client.get("/stats").json()["successful"] == 1


def test_rollback_after_insert(
    client: TestClient, monkeypatch: "pytest.MonkeyPatch"
) -> None:
    from sqlalchemy.exc import SQLAlchemyError

    from review_decoder.domain.models import Prediction
    from review_decoder.repositories.prediction_repository import PredictionRepository

    original_add = PredictionRepository.add

    async def fail_after_flush(repo: PredictionRepository, row: Prediction) -> None:
        await original_add(repo, row)
        assert row.id is not None
        raise SQLAlchemyError("Simulated failure after INSERT")

    with monkeypatch.context() as patch:
        patch.setattr(PredictionRepository, "add", fail_after_flush)
        response = client.post("/forward", json={"text": "Too small."})
        assert response.status_code == 503

    assert client.get("/history").json() == []
    assert client.post("/forward", json={"text": "Perfect fit!"}).status_code == 200
    assert len(client.get("/history").json()) == 1
