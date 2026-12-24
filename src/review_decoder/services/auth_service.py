from datetime import UTC, datetime, timedelta

import jwt
from pwdlib import PasswordHash

from review_decoder.config import Settings

ALGORITHM = "HS256"

password_hash = PasswordHash.recommended()


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return password_hash.verify(plain_password, hashed_password)


def authenticate_user(username: str, password: str, settings: Settings) -> bool:
    hashed_password = settings.admin_password_hash.get_secret_value()
    password_valid = verify_password(password, hashed_password)

    return username == settings.admin_user and password_valid


def create_access_token(settings: Settings) -> str:
    expire = datetime.now(UTC) + timedelta(minutes=settings.jwt_expire_minutes)

    to_encode = {
        "sub": settings.admin_user,
        "exp": expire,
    }

    return jwt.encode(
        to_encode,
        settings.jwt_secret.get_secret_value(),
        algorithm=ALGORITHM,
    )
