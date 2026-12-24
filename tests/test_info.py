from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient


def test_get_info(client: TestClient) -> None:
    response = client.get("/info")
    assert response.status_code == 200
    assert response.json() == {
        "threshold_class_0": 0.47839099810555913,
        "name": "Review-Decoder",
        "description": "Predicting clothing recommendations from customer reviews.",
        "model": "TF-IDF + Logistic Regression",
    }


def test_get_health(client: TestClient) -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_docs(client: TestClient) -> None:
    assert client.get("/docs").status_code == 200
    paths = client.get("/openapi.json").json()["paths"]
    assert paths["/history"]["delete"]["security"]
    assert client.get("/unknown").status_code == 404


def test_missing_table(client: TestClient, database: Config) -> None:
    command.downgrade(database, "base")
    assert client.get("/health").status_code == 503
    assert client.get("/history").status_code == 503
    response = client.post("/forward", json={"text": "Great!"})
    assert response.status_code == 503
    assert response.json() == {"detail": "Database unavailable"}
    assert client.get("/stats").json()["errors"] == 1
    command.upgrade(database, "head")
    command.check(database)
    assert client.get("/health").status_code == 200
    assert client.get("/history").json() == []


def test_prediction_schema(client: TestClient) -> None:
    schemas = client.get("/openapi.json").json()["components"]["schemas"]
    result = schemas["PredictionResponse"]
    assert set(result["required"]) == {"prediction", "probability"}
    fields = result["properties"]
    assert set(fields) == {"prediction", "probability"}
    assert fields["prediction"]["type"] == "integer"
    assert fields["prediction"]["enum"] == [0, 1]
    assert fields["probability"]["minimum"] == 0
    assert fields["probability"]["maximum"] == 1
