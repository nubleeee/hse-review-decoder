from typing import Annotated

import jwt
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.ext.asyncio import AsyncSession

from review_decoder.config import Settings, get_settings
from review_decoder.database import get_session
from review_decoder.services.auth_service import ALGORITHM
from review_decoder.services.ml import ReviewClassifier
from review_decoder.services.prediction_service import PredictionService
from review_decoder.unit_of_work import UnitOfWork

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")


async def get_current_user(
    token: Annotated[str, Depends(oauth2_scheme)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> str:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )

    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret.get_secret_value(),
            algorithms=[ALGORITHM],
            options={"require": ["sub", "exp"]},
        )
    except jwt.InvalidTokenError as exc:
        raise credentials_exception from exc

    username = payload["sub"]

    if not isinstance(username, str) or not username:
        raise credentials_exception

    if username != settings.admin_user:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not enough permissions",
        )

    return username


async def get_classifier(request: Request) -> ReviewClassifier:
    classifier: ReviewClassifier = request.app.state.classifier
    return classifier


async def get_uow(session: Annotated[AsyncSession, Depends(get_session)]) -> UnitOfWork:
    return UnitOfWork(session)


async def get_prediction_service(
    uow: Annotated[UnitOfWork, Depends(get_uow)],
    classifier: Annotated[ReviewClassifier, Depends(get_classifier)],
) -> PredictionService:
    return PredictionService(uow, classifier)


Service = Annotated[PredictionService, Depends(get_prediction_service)]
