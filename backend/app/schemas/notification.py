"""Notification schemas."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class NotificationRead(BaseModel):
    """Notification returned to the SPA."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    claim_id: int | None = None
    kind: str
    title: str
    message: str
    is_read: bool
    created_at: datetime


class NotificationSummary(BaseModel):
    """Unread counter used by the header bell."""

    unread: int
