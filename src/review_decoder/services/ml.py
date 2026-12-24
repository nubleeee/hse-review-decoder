from pathlib import Path

import joblib
from sklearn.pipeline import Pipeline

from review_decoder.domain.schemas import PredictionRequest, PredictionResponse


class ReviewClassifier:
    def __init__(self, model_path: Path) -> None:
        saved = joblib.load(model_path)
        self.model: Pipeline = saved["model"]
        self.threshold = float(saved["threshold"])

        if list(self.model.classes_) != [0, 1]:
            raise ValueError("Expected model classes [0, 1]")

        if not 0 <= self.threshold <= 1:
            raise ValueError("Expected a threshold between 0 and 1")

    def predict(self, data: PredictionRequest) -> PredictionResponse:
        text = f"{data.title} {data.text}".strip()
        prob_0, prob_1 = self.model.predict_proba([text])[0]

        return PredictionResponse(
            prediction=0 if prob_0 >= self.threshold else 1,
            probability=float(prob_1),
        )
