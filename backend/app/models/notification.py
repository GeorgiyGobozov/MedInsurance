"""In-app notifications delivered when a claim changes state."""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import Boolean, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin

if TYPE_CHECKING:  # pragma: no cover - typing only
    from app.models.claim import Claim
    from app.models.user import User


class Notification(TimestampMixin, Base):
    """A short message addressed to a single user.

    Notifications are intentionally stored in the database instead of being pushed over a
    socket: the SPA polls the unread counter every 30 seconds, which keeps the MVP deployable
    with a single backend container and no extra infrastructure.
    """

    __tablename__ = "notifications"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    claim_id: Mapped[int | None] = mapped_column(
        ForeignKey("claims.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    kind: Mapped[str] = mapped_column(String(40), nullable=False, default="claim")
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    is_read: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)

    user: Mapped["User"] = relationship(back_populates="notifications")
    claim: Mapped["Claim | None"] = relationship(back_populates="notifications")

    def __repr__(self) -> str:  # pragma: no cover - debugging helper
        return f"<Notification {self.id} user={self.user_id} read={self.is_read}>"


__all__ = ["Notification"]
