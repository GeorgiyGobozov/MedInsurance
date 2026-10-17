"""Password hashing and JWT helpers."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

import jwt
from passlib.context import CryptContext

from app.core.config import settings
from app.core.exceptions import InvalidTokenError

# bcrypt truncates passwords beyond 72 bytes, so we reject longer input during validation
# instead of silently accepting a weaker secret.
PASSWORD_HASHER: CryptContext = CryptContext(schemes=["bcrypt"], deprecated="auto")
BCRYPT_MAX_BYTES: int = 72


def hash_password(password: str) -> str:
    """Hash a plaintext password with bcrypt.

    Args:
        password: Plaintext password.

    Returns:
        Bcrypt hash suitable for storage in ``users.hashed_password``.
    """
    return PASSWORD_HASHER.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Check a plaintext password against a stored bcrypt hash.

    Args:
        plain_password: Password supplied by the user.
        hashed_password: Hash stored in the database.

    Returns:
        ``True`` when the password matches.
    """
    try:
        return PASSWORD_HASHER.verify(plain_password, hashed_password)
    except (ValueError, TypeError):
        # A corrupted hash must behave like a wrong password, not like a server error.
        return False


def create_access_token(subject: str | int, role: str, expires_minutes: int | None = None) -> str:
    """Create a signed JWT access token.

    Args:
        subject: User identifier encoded into ``sub``.
        role: Role code encoded into a custom ``role`` claim.
        expires_minutes: Optional override of the configured token lifetime.

    Returns:
        Encoded JWT string.
    """
    lifetime = timedelta(minutes=expires_minutes or settings.access_token_expire_minutes)
    now = datetime.now(timezone.utc)
    payload: dict[str, Any] = {
        "sub": str(subject),
        "role": role,
        "iat": int(now.timestamp()),
        "exp": int((now + lifetime).timestamp()),
        "type": "access",
    }
    return jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


def decode_access_token(token: str) -> dict[str, Any]:
    """Decode and validate a JWT access token.

    Args:
        token: Encoded JWT string.

    Returns:
        Decoded payload.

    Raises:
        InvalidTokenError: If the token is expired, malformed or of the wrong type.
    """
    try:
        payload: dict[str, Any] = jwt.decode(
            token,
            settings.jwt_secret_key,
            algorithms=[settings.jwt_algorithm],
        )
    except jwt.ExpiredSignatureError as exc:
        raise InvalidTokenError("Срок действия токена истёк") from exc
    except jwt.InvalidTokenError as exc:
        raise InvalidTokenError("Некорректный токен авторизации") from exc

    if payload.get("type") != "access" or not payload.get("sub"):
        raise InvalidTokenError("Некорректный токен авторизации")
    return payload
