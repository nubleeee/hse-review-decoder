from typing import Annotated

from fastapi import APIRouter, Depends

from review_decoder.dependencies import Service, get_classifier
from review_decoder.domain.schemas import HealthResponse, ServiceInfo
from review_decoder.services.ml import ReviewClassifier

router = APIRouter(tags=["Service"])


@router.get("/info")
async def get_info(
    classifier: Annotated[ReviewClassifier, Depends(get_classifier)],
) -> ServiceInfo:
    return ServiceInfo(
        threshold_class_0=classifier.threshold,
        name="Review-Decoder",
        description="Predicting clothing recommendations from customer reviews.",
        model="TF-IDF + Logistic Regression",
    )


@router.get("/health", responses={503: {"description": "Database unavailable"}})
async def get_health(service: Service) -> HealthResponse:
    await service.check_database()
    return HealthResponse(status="ok")
