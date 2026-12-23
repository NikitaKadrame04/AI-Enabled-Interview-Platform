from datetime import datetime, timedelta, timezone

import bcrypt
import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.models import User

ALGORITHM = "HS256"
MAX_PASSWORD_BYTES = 72  # bcrypt only uses the first 72 bytes, so we refuse longer ones


class PasswordTooLongError(ValueError):
    """The password is longer than bcrypt can handle."""


class InvalidTokenError(Exception):
    """The token is expired, tampered with or malformed."""


def hash_password(plain: str) -> str:
    """Turn a password into a salted bcrypt hash. Never store the plain password."""
    data = plain.encode("utf-8")
    if len(data) > MAX_PASSWORD_BYTES:
        raise PasswordTooLongError("Password must be at most 72 bytes")
    return bcrypt.hashpw(data, bcrypt.gensalt()).decode("utf-8")


def verify_password(plain: str, hashed: str) -> bool:
    """True if the password matches the hash. Never raises."""
    data = plain.encode("utf-8")
    if len(data) > MAX_PASSWORD_BYTES:
        return False
    try:
        return bcrypt.checkpw(data, hashed.encode("utf-8"))
    except ValueError:  # the stored hash is malformed
        return False


def create_access_token(user_id: int, expires_minutes: int | None = None) -> str:
    """Create a signed token that identifies one user until it expires."""
    settings = get_settings()
    minutes = settings.access_token_expire_minutes if expires_minutes is None else expires_minutes
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),  # the standard says "sub" must be a string
        "iat": now,
        "exp": now + timedelta(minutes=minutes),
    }
    return jwt.encode(payload, settings.secret_key, algorithm=ALGORITHM)


def decode_access_token(token: str) -> int:
    """Return the user id inside a valid token. Any problem raises InvalidTokenError."""
    try:
        payload = jwt.decode(
            token,
            get_settings().secret_key,
            algorithms=[ALGORITHM],
            options={"require": ["sub", "exp", "iat"]},
        )
        return int(payload["sub"])
    except (jwt.PyJWTError, ValueError, KeyError, TypeError):
        # One generic message: do not reveal why the token failed.
        raise InvalidTokenError("Invalid or expired token") from None


bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    """FastAPI dependency. Add `current_user: User = Depends(get_current_user)` to any
    endpoint that needs a logged-in user. Returns 401 if the token is missing or invalid."""
    unauthorized = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Not authenticated",
        headers={"WWW-Authenticate": "Bearer"},
    )
    if credentials is None:
        raise unauthorized
    try:
        user_id = decode_access_token(credentials.credentials)
    except InvalidTokenError:
        raise unauthorized from None
    user = db.get(User, user_id)
    if user is None:  # the account was deleted after the token was issued
        raise unauthorized
    return user