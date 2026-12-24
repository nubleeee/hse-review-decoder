from asyncio import to_thread
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm

from review_decoder.config import Settings, get_settings
from review_decoder.domain.schemas import Token
from review_decoder.services.auth_service import authenticate_user, create_access_token

router = APIRouter(tags=["Auth"])


@router.post("/token", responses={401: {"description": "Incorrect credentials"}})
async def login_for_access_token(
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
    settings: Annotated[Settings, Depends(get_settings)],
) -> Token:
    authenticated = await to_thread(
        authenticate_user,
        form_data.username,
        form_data.password,
        settings,
    )

    if not authenticated:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    access_token = create_access_token(settings)

    return Token(access_token=access_token, token_type="bearer")
