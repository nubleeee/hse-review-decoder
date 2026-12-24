from fastapi.concurrency import run_in_threadpool

from review_decoder.domain.schemas import (
    HistoryItem,
    PredictionRequest,
    PredictionResponse,
)
from review_decoder.factories.prediction_factory import PredictionFactory
from review_decoder.services.ml import ReviewClassifier
from review_decoder.unit_of_work import UnitOfWork


class PredictionService:
    def __init__(self, uow: UnitOfWork, classifier: ReviewClassifier) -> None:
        self.uow = uow
        self.classifier = classifier

    async def forward(self, review: PredictionRequest) -> PredictionResponse:
        result = await run_in_threadpool(self.classifier.predict, review)
        prediction = PredictionFactory.create_from_dto(review, result)
        async with self.uow as uow:
            await uow.predictions.add(prediction)
            await uow.commit()
        return result

    async def history(
        self, limit: int, offset: int, category: str | None
    ) -> list[HistoryItem]:
        async with self.uow as uow:
            rows = await uow.predictions.list_history(limit, offset, category)
            return [HistoryItem.model_validate(row) for row in rows]

    async def clear_history(self) -> None:
        async with self.uow as uow:
            await uow.predictions.delete_all()
            await uow.commit()

    async def check_database(self) -> None:
        async with self.uow as uow:
            await uow.predictions.check()
