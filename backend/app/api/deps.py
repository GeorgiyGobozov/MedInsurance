"""Reusable FastAPI dependencies: database session, current user, role guard."""

from __future__ import annotations

from collections.abc import Callable

from fastapi import Depends
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.core.exceptions import InvalidTokenError, PermissionDeniedError
from app.core.security import decode_access_token
from app.db.session import get_db
from app.models.enums import RoleCode
from app.models.user import User

# ``auto_error=False`` keeps missing tokens inside the domain error handler so every 401
# response (missing, malformed, expired) has the same JSON body.
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login", auto_error=False)


def get_current_user(
    token: str | None = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> User:
    """Resolve the authenticated user from the ``Authorization: Bearer`` header.

    Args:
        token: Raw JWT extracted by :class:`OAuth2PasswordBearer`.
        db: Database session.

    Returns:
        Active user referenced by the token.

    Raises:
        InvalidTokenError: If the token is missing, invalid, expired or the user is gone.
        PermissionDeniedError: If the account is disabled.
    """
    if not token:
        raise InvalidTokenError("Требуется авторизация: отсутствует Bearer-токен")

    payload = decode_access_token(token)
    try:
        user_id = int(payload["sub"])
    except (KeyError, TypeError, ValueError) as exc:
        raise InvalidTokenError("Некорректный субъект токена") from exc

    user = db.get(User, user_id)
    if user is None:
        raise InvalidTokenError("Пользователь из токена не найден")
    if not user.is_active:
        raise PermissionDeniedError("Учётная запись отключена")
    return user


def require_role(*roles: RoleCode) -> Callable[..., User]:
    """Build a dependency that allows only the given roles.

    Args:
        *roles: Roles permitted to call the endpoint.

    Returns:
        FastAPI dependency returning the current user.

    Raises:
        ValueError: If no roles are supplied (a guard without roles would always fail).
    """
    if not roles:
        raise ValueError("require_role требует хотя бы одну роль")

    allowed: frozenset[RoleCode] = frozenset(roles)
    allowed_titles: str = ", ".join(sorted(role.value for role in allowed))

    def dependency(current_user: User = Depends(get_current_user)) -> User:
        """Check that the current user has one of the allowed roles."""
        if current_user.role not in allowed:
            raise PermissionDeniedError(
                f"Недостаточно прав: действие доступно ролям {allowed_titles}",
            )
        return current_user

    dependency.allowed_roles = allowed  # type: ignore[attr-defined]
    dependency.__doc__ = f"Разрешает доступ только ролям: {allowed_titles}."
    return dependency
