from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, status

from review_decoder.dependencies import Service, get_current_user
from review_decoder.domain.schemas import (
    HistoryItem,
    PredictionRequest,
    PredictionResponse,
    StatsResponse,
)
from review_decoder.services.stats_service import get_stats

router = APIRouter(tags=["Predictions"])


@router.post(
    "/forward",
    summary="Predict a recommendation and save the result",
    responses={
        400: {"description": "Input contains a null character"},
        503: {"description": "Could not save the prediction"},
    },
)
async def forward(
    data: PredictionRequest,
    service: Service,
) -> PredictionResponse:
    if any("\x00" in s for s in (data.text, data.title, data.category or "")):
        raise HTTPException(400, "Input must not contain null characters")
    return await service.forward(data)


@router.get(
    "/history",
    summary="List saved predictions",
    responses={503: {"description": "Database unavailable"}},
)
async def history(
    service: Service,
    limit: Annotated[int, Query(ge=1, le=100)] = 100,
    offset: Annotated[int, Query(ge=0)] = 0,
    category: Annotated[str | None, Query(min_length=1, max_length=100)] = None,
) -> list[HistoryItem]:
    return await service.history(limit, offset, category)


@router.delete(
    "/history",
    summary="Delete all saved predictions",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(get_current_user)],
    responses={
        401: {"description": "Missing, invalid or expired token"},
        403: {"description": "Administrator privileges required"},
        503: {"description": "Database unavailable"},
    },
)
async def delete_history(service: Service) -> Response:
    await service.clear_history()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/stats", summary="POST /forward counts and latency percentiles in ms")
async def stats(request: Request) -> StatsResponse:
    return get_stats(request.app.state.calls)
