from unittest.mock import Mock, patch

import pytest
from fastapi.testclient import TestClient

from review_decoder.domain.schemas import PredictionRequest
from review_decoder.main import app
from review_decoder.services.ml import ReviewClassifier
from review_decoder.services.stats_service import get_stats


def test_forward(client: TestClient) -> None:
    classifier = app.state.classifier
    data = {"title": " Perfect fit ", "text": " I love this dress! "}
    response = client.post("/forward", json=data)
    assert response.status_code == 200
    result = response.json()
    assert result == {"prediction": 1, "probability": pytest.approx(0.99976837)}
    assert type(result["prediction"]) is int
    data["category"] = "Dresses"
    assert client.post("/forward", json=data).json() == result
    assert app.state.classifier is classifier

    rows = client.get("/history").json()
    assert len(rows) == 2
    assert set(rows[0]) == {
        "id",
        "created_at",
        "title",
        "text",
        "category",
        "prediction",
        "probability",
    }
    assert rows[0]["id"] > rows[1]["id"]
    assert rows[0]["created_at"]
    assert rows[0]["title"] == "Perfect fit"
    assert rows[0]["text"] == "I love this dress!"
    assert rows[0]["category"] == "Dresses"
    assert rows[1]["category"] is None
    for key, value in result.items():
        assert rows[0][key] == value


def test_forward_without_title(client: TestClient) -> None:
    review = {"text": "Horrible fit. Poor quality. I had to return it."}
    response = client.post("/forward", json=review)
    assert response.status_code == 200
    assert response.json()["prediction"] == 0
    assert response.json()["probability"] == pytest.approx(0.00015071, abs=1e-8)
    assert client.get("/history").json()[0]["title"] == ""


def test_validation(client: TestClient) -> None:
    for body in [
        {},
        {"title": "Nice dress"},
        {"text": ""},
        {"text": "  \t\n"},
        {"text": 12},
        {"text": "a" * 501},
        {"text": "OK", "title": "a" * 101},
        {"text": "OK", "category": "a" * 101},
        {"text": "OK", "category": "   "},
        {"text": "OK", "extra": 1},
    ]:
        assert client.post("/forward", json=body).status_code == 422
    for field in ("title", "text", "category"):
        body = {"text": "Nice!", field: "bad\x00input"}
        assert client.post("/forward", json=body).status_code == 400
    assert client.get("/history").json() == []
    valid = {"text": "a" * 500, "title": "t" * 100, "category": "c" * 100}
    assert client.post("/forward", json=valid).status_code == 200


def test_threshold_and_preprocessing(client: TestClient) -> None:
    service: ReviewClassifier = app.state.classifier
    model = Mock()
    review = PredictionRequest(title=" Too small ", text=" Can't wear it. ")
    with patch.object(service, "model", model):
        model.predict_proba.return_value = [[service.threshold, 1 - service.threshold]]
        assert service.predict(review).prediction == 0
        model.predict_proba.assert_called_once_with(["Too small Can't wear it."])
        model.predict_proba.return_value = [[0.47, 0.53]]
        assert service.predict(review).prediction == 1


def test_stats(client: TestClient) -> None:
    assert client.get("/stats").json() == {
        "total": 0,
        "successful": 0,
        "errors": 0,
        "p50_ms": None,
        "p95_ms": None,
        "p99_ms": None,
    }
    assert client.post("/forward", json={"text": "Good!"}).status_code == 200
    assert client.post("/forward", json={"text": ""}).status_code == 422
    stats = client.get("/stats").json()
    assert stats["total"] == 2
    assert stats["successful"] == stats["errors"] == 1
    assert 0 < stats["p50_ms"] <= stats["p95_ms"] <= stats["p99_ms"]
    values = get_stats([(10.0, True), (20.0, True), (30.0, False)])
    assert values.p50_ms == 20
    assert values.p95_ms == pytest.approx(29)
    assert values.p99_ms == pytest.approx(29.8)


def test_override_classifier(client: TestClient) -> None:
    from review_decoder.dependencies import get_classifier
    from review_decoder.domain.schemas import PredictionResponse

    classifier = Mock(spec=ReviewClassifier)
    classifier.predict.return_value = PredictionResponse(prediction=0, probability=0.52)
    with patch.dict(app.dependency_overrides, {get_classifier: lambda: classifier}):
        response = client.post("/forward", json={"text": "Just testing."})
    assert response.status_code == 200
    assert response.json()["prediction"] == 0
    classifier.predict.assert_called_once()
    assert client.get("/history").json()[0]["probability"] == 0.52
