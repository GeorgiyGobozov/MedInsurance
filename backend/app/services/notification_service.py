"""Notification business logic.

Notifications are written inside the same transaction as the claim transition that caused
them, so a rolled-back action never leaves a message behind.
"""

from __future__ import annotations

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError, PermissionDeniedError
from app.models.claim import Claim
from app.models.enums import RoleCode
from app.models.notification import Notification
from app.models.user import User


def notify_user(
    db: Session,
    user_id: int,
    *,
    title: str,
    message: str,
    claim: Claim | None = None,
    kind: str = "claim",
) -> Notification:
    """Add a notification for a single user.

    Args:
        db: Database session.
        user_id: Recipient identifier.
        title: Short notification title.
        message: Full text.
        claim: Optional related claim.
        kind: Notification category used by the UI icon.

    Returns:
        Added (not yet committed) notification.
    """
    notification = Notification(
        user_id=user_id,
        claim_id=claim.id if claim is not None else None,
        kind=kind,
        title=title,
        message=message,
        is_read=False,
    )
    db.add(notification)
    return notification


def notify_role(
    db: Session,
    role: RoleCode,
    *,
    title: str,
    message: str,
    claim: Claim | None = None,
    kind: str = "claim",
    exclude_user_id: int | None = None,
) -> list[Notification]:
    """Add a notification for every active user with the given role.

    Args:
        db: Database session.
        role: Recipient role.
        title: Short notification title.
        message: Full text.
        claim: Optional related claim.
        kind: Notification category.
        exclude_user_id: User to skip (usually the actor).

    Returns:
        Added notifications.
    """
    recipients = db.scalars(
        select(User).where(User.role == role, User.is_active.is_(True))
    ).all()
    created: list[Notification] = []
    for user in recipients:
        if exclude_user_id is not None and user.id == exclude_user_id:
            continue
        created.append(
            notify_user(
                db,
                user.id,
                title=title,
                message=message,
                claim=claim,
                kind=kind,
            )
        )
    return created


def list_notifications(
    db: Session,
    user: User,
    *,
    limit: int = 20,
    only_unread: bool = False,
) -> list[Notification]:
    """Return the latest notifications of the current user.

    Args:
        db: Database session.
        user: Authenticated user.
        limit: Maximum number of rows.
        only_unread: Return unread notifications only.

    Returns:
        Notifications ordered newest first.
    """
    statement = select(Notification).where(Notification.user_id == user.id)
    if only_unread:
        statement = statement.where(Notification.is_read.is_(False))
    statement = statement.order_by(Notification.id.desc()).limit(limit)
    return list(db.scalars(statement).all())


def unread_count(db: Session, user: User) -> int:
    """Return the number of unread notifications of a user."""
    return int(
        db.scalar(
            select(func.count(Notification.id)).where(
                Notification.user_id == user.id,
                Notification.is_read.is_(False),
            )
        )
        or 0
    )


def mark_read(db: Session, notification_id: int, user: User) -> Notification:
    """Mark one notification as read.

    Args:
        db: Database session.
        notification_id: Notification identifier.
        user: Authenticated user.

    Returns:
        Updated notification.

    Raises:
        NotFoundError: If the notification does not exist.
        PermissionDeniedError: If it belongs to another user.
    """
    notification = db.get(Notification, notification_id)
    if notification is None:
        raise NotFoundError("Уведомление не найдено")
    if notification.user_id != user.id:
        raise PermissionDeniedError("Нет доступа к уведомлению")
    notification.is_read = True
    db.commit()
    db.refresh(notification)
    return notification


def mark_all_read(db: Session, user: User) -> int:
    """Mark every notification of the user as read.

    Returns:
        Number of updated rows.
    """
    result = db.execute(
        update(Notification)
        .where(Notification.user_id == user.id, Notification.is_read.is_(False))
        .values(is_read=True)
    )
    db.commit()
    return int(result.rowcount or 0)
