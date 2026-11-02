"""In-app notification endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.notification import Notification
from app.models.user import User
from app.schemas.common import MessageResponse
from app.schemas.notification import NotificationRead, NotificationSummary
from app.services import notification_service

router = APIRouter(prefix="/notifications", tags=["Уведомления"])


@router.get("", response_model=list[NotificationRead], summary="Мои уведомления")
def list_notifications(
    limit: int = Query(default=20, ge=1, le=100),
    unread_only: bool = Query(default=False),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[Notification]:
    """Return the latest notifications of the current user."""
    return notification_service.list_notifications(
        db,
        current_user,
        limit=limit,
        only_unread=unread_only,
    )


@router.get("/summary", response_model=NotificationSummary, summary="Количество непрочитанных")
def summary(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> NotificationSummary:
    """Return the unread counter for the header bell."""
    return NotificationSummary(unread=notification_service.unread_count(db, current_user))


@router.post("/{notification_id}/read", response_model=NotificationRead, summary="Отметить прочитанным")
def mark_read(
    notification_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Notification:
    """Mark a single notification as read."""
    return notification_service.mark_read(db, notification_id, current_user)


@router.post("/read-all", response_model=MessageResponse, summary="Отметить все прочитанными")
def mark_all_read(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> MessageResponse:
    """Mark every notification of the current user as read."""
    updated = notification_service.mark_all_read(db, current_user)
    return MessageResponse(detail=f"Прочитано уведомлений: {updated}")
