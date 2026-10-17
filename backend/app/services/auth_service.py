"""Authentication and user registration business logic."""

from __future__ import annotations

from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import (
    EmailAlreadyExistsError,
    InvalidCredentialsError,
    PermissionDeniedError,
    RoleSelectionForbiddenError,
)
from app.core.security import create_access_token, hash_password, verify_password
from app.models.enums import RoleCode
from app.models.user import User
from app.schemas.user import TokenResponse, UserCreate, UserRead


def get_user_by_email(db: Session, email: str) -> User | None:
    """Fetch a user by email, case-insensitively.

    Args:
        db: Database session.
        email: Email address to look up.

    Returns:
        Matching user or ``None``.
    """
    statement = select(User).where(func.lower(User.email) == email.strip().lower())
    return db.scalar(statement)


def get_user_by_id(db: Session, user_id: int) -> User | None:
    """Fetch a user by primary key.

    Args:
        db: Database session.
        user_id: User identifier.

    Returns:
        Matching user or ``None``.
    """
    return db.get(User, user_id)


def register_user(db: Session, payload: UserCreate) -> User:
    """Register a new account.

    Args:
        db: Database session.
        payload: Validated registration data.

    Returns:
        Persisted user.

    Raises:
        RoleSelectionForbiddenError: If public role selection is disabled and a role is given.
        EmailAlreadyExistsError: If the email is already registered.
    """
    if not settings.allow_public_role_selection and payload.role is not RoleCode.PATIENT:
        raise RoleSelectionForbiddenError(
            "Самостоятельная регистрация доступна только с ролью patient",
        )

    email = payload.email.strip().lower()
    if get_user_by_email(db, email) is not None:
        raise EmailAlreadyExistsError("Пользователь с таким email уже существует")

    user = User(
        email=email,
        full_name=payload.full_name,
        hashed_password=hash_password(payload.password),
        role=payload.role,
        is_active=True,
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError as exc:
        # Two concurrent registrations may pass the check above; the unique index is the
        # final authority, so map it back to a domain error instead of a 500.
        db.rollback()
        raise EmailAlreadyExistsError("Пользователь с таким email уже существует") from exc
    db.refresh(user)
    return user


def create_user_by_admin(db: Session, payload: UserCreate) -> User:
    """Create an account of any role on behalf of the administrator.

    Args:
        db: Database session.
        payload: Validated user data.

    Returns:
        Persisted user.

    Raises:
        EmailAlreadyExistsError: If the email is already registered.
    """
    email = payload.email.strip().lower()
    if get_user_by_email(db, email) is not None:
        raise EmailAlreadyExistsError("Пользователь с таким email уже существует")
    user = User(
        email=email,
        full_name=payload.full_name,
        hashed_password=hash_password(payload.password),
        role=payload.role,
        is_active=True,
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise EmailAlreadyExistsError("Пользователь с таким email уже существует") from exc
    db.refresh(user)
    return user


def authenticate_user(db: Session, email: str, password: str) -> User:
    """Verify credentials and return the matching user.

    Args:
        db: Database session.
        email: Login email.
        password: Plaintext password.

    Returns:
        Authenticated user.

    Raises:
        InvalidCredentialsError: If the email is unknown or the password is wrong.
        PermissionDeniedError: If the account is disabled.
    """
    user = get_user_by_email(db, email)
    if user is None or not verify_password(password, user.hashed_password):
        raise InvalidCredentialsError("Неверный email или пароль")
    if not user.is_active:
        raise PermissionDeniedError("Учётная запись отключена")
    return user


def set_user_active(db: Session, user: User, is_active: bool) -> User:
    """Enable or disable an account.

    Args:
        db: Database session.
        user: User to update.
        is_active: New state.

    Returns:
        Updated user.
    """
    user.is_active = is_active
    db.commit()
    db.refresh(user)
    return user


def list_users(
    db: Session,
    *,
    page: int = 1,
    size: int = 20,
    role: RoleCode | None = None,
    search: str | None = None,
) -> tuple[list[User], int]:
    """Return a page of users for the administrator's directory.

    Args:
        db: Database session.
        page: 1-based page number.
        size: Page size.
        role: Optional role filter.
        search: Case-insensitive substring of email or full name.

    Returns:
        Tuple of ``(items, total)``.
    """
    filters = []
    if role is not None:
        filters.append(User.role == role)
    if search:
        pattern = f"%{search.strip().lower()}%"
        filters.append(
            or_(
                func.lower(User.email).like(pattern),
                func.lower(User.full_name).like(pattern),
            )
        )

    count_statement = select(func.count(User.id)).where(*filters)
    statement = (
        select(User)
        .where(*filters)
        .order_by(User.id.asc())
        .offset((page - 1) * size)
        .limit(size)
    )
    total = db.scalar(count_statement) or 0
    return list(db.scalars(statement).all()), total


def build_token_response(user: User) -> TokenResponse:
    """Issue a JWT access token for a user.

    Args:
        user: Authenticated user.

    Returns:
        Token response with embedded user profile.
    """
    token = create_access_token(subject=user.id, role=user.role.value)
    return TokenResponse(
        access_token=token,
        expires_in=settings.access_token_expire_minutes * 60,
        user=UserRead.model_validate(user),
    )
