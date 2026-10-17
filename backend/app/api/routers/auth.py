"""Authentication endpoints: registration, login, current profile."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_role
from app.db.session import get_db
from app.models.enums import RoleCode
from app.models.user import User
from app.schemas.common import Page
from app.schemas.user import TokenResponse, UserCreate, UserRead
from pydantic import BaseModel
from app.services import auth_service

router = APIRouter(prefix="/auth", tags=["Аутентификация"])


@router.post(
    "/register",
    response_model=UserRead,
    status_code=status.HTTP_201_CREATED,
    summary="Регистрация пользователя",
    responses={409: {"description": "Email уже занят"}},
)
def register(payload: UserCreate, db: Session = Depends(get_db)) -> User:
    """Register a new account.

    Args:
        payload: Email, password, full name and role.
        db: Database session.

    Returns:
        Created user without the password hash.
    """
    return auth_service.register_user(db, payload)


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Вход по email и паролю (JWT)",
    responses={401: {"description": "Неверный email или пароль"}},
)
def login(
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
    db: Session = Depends(get_db),
) -> TokenResponse:
    """Authenticate a user and issue a JWT access token.

    The endpoint accepts ``application/x-www-form-urlencoded`` data (``username`` = email,
    ``password``) so the Swagger "Authorize" button works out of the box.

    Args:
        form_data: OAuth2 password form.
        db: Database session.

    Returns:
        Access token, its lifetime and the authenticated profile.
    """
    user = auth_service.authenticate_user(db, form_data.username, form_data.password)
    return auth_service.build_token_response(user)


@router.get(
    "/users",
    response_model=Page[UserRead],
    summary="Справочник пользователей (admin)",
    responses={403: {"description": "Недостаточно прав"}},
)
def list_users(
    page: int = Query(default=1, ge=1),
    size: int = Query(default=50, ge=1, le=100),
    role_filter: RoleCode | None = Query(default=None, alias="role"),
    search: str | None = Query(default=None, description="Поиск по email или ФИО"),
    db: Session = Depends(get_db),
    _: User = Depends(require_role(RoleCode.ADMIN)),
) -> Page[UserRead]:
    """Return the user directory used to attach policies to patients.

    Args:
        page: 1-based page number.
        size: Page size.
        role_filter: Optional role filter.
        search: Substring of email or full name.
        db: Database session.

    Returns:
        Page of users without password hashes.
    """
    items, total = auth_service.list_users(
        db,
        page=page,
        size=size,
        role=role_filter,
        search=search,
    )
    return Page[UserRead].build(
        [UserRead.model_validate(user) for user in items],
        total=total,
        page=page,
        size=size,
    )


class UserActiveUpdate(BaseModel):
    """Toggle request for an account."""

    is_active: bool


@router.post(
    "/users",
    response_model=UserRead,
    status_code=status.HTTP_201_CREATED,
    summary="Создать пользователя (admin)",
    responses={409: {"description": "Email уже занят"}},
)
def create_user(
    payload: UserCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_role(RoleCode.ADMIN)),
) -> User:
    """Create an account of any role on behalf of the administrator."""
    return auth_service.create_user_by_admin(db, payload)


@router.patch(
    "/users/{user_id}/active",
    response_model=UserRead,
    summary="Включить или отключить пользователя (admin)",
)
def update_user_active(
    user_id: int,
    payload: UserActiveUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_role(RoleCode.ADMIN)),
) -> User:
    """Toggle the ``is_active`` flag of an account."""
    user = auth_service.get_user_by_id(db, user_id)
    if user is None:
        from app.core.exceptions import NotFoundError

        raise NotFoundError("Пользователь не найден")
    return auth_service.set_user_active(db, user, payload.is_active)


@router.get("/me", response_model=UserRead, summary="Текущий пользователь")
def read_current_user(current_user: User = Depends(get_current_user)) -> User:
    """Return the profile of the authenticated user.

    Args:
        current_user: User resolved from the Bearer token.

    Returns:
        Current user profile.
    """
    return current_user
