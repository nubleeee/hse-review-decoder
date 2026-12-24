from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class ServiceInfo(BaseModel):
    name: str
    description: str
    model: str
    threshold_class_0: float = Field(ge=0, le=1)


class HealthResponse(BaseModel):
    status: Literal["ok"]


class PredictionRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    title: str = Field(default="", max_length=100, examples=["Perfect fit"])
    text: str = Field(min_length=1, max_length=500, examples=["I love this dress!"])
    category: str | None = Field(
        default=None,
        min_length=1,
        max_length=100,
        examples=["Dresses"],
    )


class PredictionResponse(BaseModel):
    prediction: Literal[0, 1]
    probability: float = Field(ge=0, le=1)


class HistoryItem(PredictionResponse):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime
    title: str
    text: str
    category: str | None


class Token(BaseModel):
    access_token: str
    token_type: Literal["bearer"]


class StatsResponse(BaseModel):
    total: int
    successful: int
    errors: int
    p50_ms: float | None
    p95_ms: float | None
    p99_ms: float | None
