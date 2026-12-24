from review_decoder.domain.models import Prediction
from review_decoder.domain.schemas import PredictionRequest, PredictionResponse


class PredictionFactory:
    @staticmethod
    def create_from_dto(
        review: PredictionRequest, result: PredictionResponse
    ) -> Prediction:
        return Prediction(
            title=review.title,
            text=review.text,
            category=review.category,
            prediction=result.prediction,
            probability=result.probability,
        )
